"""
AgniSense AI — Real Event Analyzer Pipeline (Phase 6)
Orchestrates end-to-end incident intelligence for a certified real thermal event:
Real FIRMS Event -> Context Feature Construction -> Validated 15-Feature Vector ->
XGBoost Inference -> TreeSHAP Explanation -> Deterministic Risk Engine -> Anomaly Engine.

Guarantees 100% isolation of real inference from synthetic demo fixtures.
"""

import os
import logging
from datetime import datetime, timezone
from typing import Dict, Any, Optional, List
import pandas as pd
from sqlalchemy.orm import Session

from .feature_builder import FeatureBuilder
from .inference import get_inference_service, MLInferenceService
from ..models.thermal_event import ThermalEvent
from ..models.facility import Facility
from ..services.risk_engine import calculate_deterministic_risk
from ..services.anomaly_engine import calculate_historical_anomaly
from ..services.worldcover import get_worldcover_service, compute_worldcover_tile_name, ESA_WORLDCOVER_CLASSES
from ..schemas.ml import RealEventAnalysisResponse

logger = logging.getLogger(__name__)

# Verified industrial facility spatial catalog (EPSG:4326)
CERTIFIED_FACILITY_CATALOG: List[Dict[str, Any]] = [
    {
        "id": "FAC_NARMADA",
        "name": "Narmada Petrochemical Complex",
        "latitude": 21.7142,
        "longitude": 72.5824,
        "facility_type": "PETROCHEMICAL_COMPLEX",
        "baseline_mean": 12.4
    },
    {
        "id": "FAC_JAMNAGAR",
        "name": "Jamnagar Mega Refinery & Petrochemicals",
        "latitude": 22.3562,
        "longitude": 69.8642,
        "facility_type": "REFINERY",
        "baseline_mean": 42.0
    },
    {
        "id": "FAC_HAZIRA",
        "name": "Hazira LNG Terminal & Port Industrial Complex",
        "latitude": 21.1084,
        "longitude": 72.6421,
        "facility_type": "LNG_TERMINAL",
        "baseline_mean": 8.5
    },
    {
        "id": "FAC_ANKLESHWAR",
        "name": "Ankleshwar Chemical & Pharmaceutical Estate",
        "latitude": 21.6284,
        "longitude": 73.0142,
        "facility_type": "CHEMICAL_ESTATE",
        "baseline_mean": 15.2
    },
    {
        "id": "FAC_TROMBAY",
        "name": "Trombay Refinery & Fertilizer Complex",
        "latitude": 19.0125,
        "longitude": 72.9015,
        "facility_type": "REFINERY_FERTILIZER",
        "baseline_mean": 18.0
    },
    {
        "id": "FAC_TALCHER",
        "name": "Talcher Coal Mining & Thermal Power Complex",
        "latitude": 20.9500,
        "longitude": 85.2167,
        "facility_type": "COAL_MINING",
        "baseline_mean": 25.0
    }
]


class RealEventAnalyzer:
    """
    Executes certified real event ML feature construction and inference.
    """

    def __init__(self, service: Optional[MLInferenceService] = None):
        self.inference_service = service or get_inference_service()

    def _load_certified_historical_records(self) -> List[Dict[str, Any]]:
        """Loads certified historical FIRMS records from dataset_all.csv if present."""
        backend_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        dataset_csv = os.path.join(backend_dir, "data", "training", "processed", "dataset_all.csv")

        if not os.path.exists(dataset_csv):
            dataset_csv = os.path.join(backend_dir, "data", "training", "processed", "dataset_evaluation_ready.csv")

        if not os.path.exists(dataset_csv):
            return []

        try:
            df = pd.read_csv(dataset_csv)
            records = []
            for _, row in df.iterrows():
                dt_val = row.get("acq_datetime")
                if pd.notna(dt_val):
                    try:
                        parsed_dt = datetime.fromisoformat(str(dt_val).replace("Z", "+00:00"))
                    except ValueError:
                        parsed_dt = None
                else:
                    parsed_dt = None

                records.append({
                    "id": str(row.get("event_id", "")),
                    "event_id": str(row.get("event_id", "")),
                    "source": str(row.get("source", "NASA_FIRMS")),
                    "source_event_id": str(row.get("source_event_id", row.get("event_id", ""))),
                    "latitude": float(row["latitude"]),
                    "longitude": float(row["longitude"]),
                    "acq_datetime": parsed_dt,
                    "satellite": str(row.get("satellite", "VIIRS")),
                    "instrument": str(row.get("instrument", "VIIRS")),
                    "confidence": str(row.get("confidence", "nominal")),
                    "bright_ti4": float(row["bright_ti4"]),
                    "bright_t31": float(row["bright_t31"]) if pd.notna(row.get("bright_t31")) else None,
                    "frp": float(row["frp"]),
                    "daynight": str(row.get("daynight", "D")).upper(),
                    "facility_id": row.get("facility_id") if pd.notna(row.get("facility_id")) else None,
                })
            return records
        except Exception as exc:
            logger.warning(f"Could not load certified historical dataset: {exc}")
            return []

    def load_thermal_event(self, event_id: str, db: Optional[Session] = None) -> Dict[str, Any]:
        """
        Retrieves real thermal event from PostGIS database or certified observation catalog.
        DOES NOT fall back to synthetic demo records.
        """
        # 1. Query PostGIS / database if active
        if db is not None:
            try:
                db_event = (
                    db.query(ThermalEvent)
                    .filter((ThermalEvent.id == event_id) | (ThermalEvent.source_event_id == event_id))
                    .first()
                )
                if db_event is not None:
                    return FeatureBuilder.extract_raw_event_fields(db_event)
            except Exception as exc:
                logger.warning(f"Database query failed for event '{event_id}': {exc}")

        # 2. Check certified observation records (67 real NASA FIRMS observations)
        historical = self._load_certified_historical_records()
        for item in historical:
            if item.get("id") == event_id or item.get("source_event_id") == event_id or item.get("event_id") == event_id:
                return item

        raise ValueError(
            f"Thermal event '{event_id}' not found in database or certified observation records. "
            f"Cannot perform real inference on uncataloged event."
        )

    def analyze_event(
        self,
        event_id: str,
        model_type: str = "multiclass",
        db: Optional[Session] = None,
        worldcover_lookup: Optional[Any] = None
    ) -> Dict[str, Any]:
        """
        Full incident intelligence pipeline for a certified real thermal event.
        """
        clean_model_type = model_type.strip().lower()
        if clean_model_type not in ("binary", "multiclass"):
            raise ValueError(f"Invalid model_type '{model_type}'. Expected 'binary' or 'multiclass'.")

        # 1. Load real event
        event_data = self.load_thermal_event(event_id, db=db)

        # 2. Load historical reference records for temporal features
        historical_records = self._load_certified_historical_records()

        # 3. Build real 15-feature vector with provenance using real WorldCover lookup
        wc_service = get_worldcover_service()
        wc_fn = worldcover_lookup if worldcover_lookup is not None else wc_service.lookup

        vector, feature_values, provenance = FeatureBuilder.build(
            event=event_data,
            db=db,
            facility_catalog=CERTIFIED_FACILITY_CATALOG,
            historical_events=historical_records,
            worldcover_lookup=wc_fn
        )

        # 4. Run ML Inference (XGBoost)
        if clean_model_type == "binary":
            pred = self.inference_service.predict_binary(vector)
            model_name = "xgboost_binary"
        else:
            pred = self.inference_service.predict_multiclass(vector)
            model_name = "xgboost_multiclass"

        # 5. Run TreeSHAP Explanation
        shap_res = self.inference_service.explain(
            features=vector,
            model_type=clean_model_type,
            event_id=event_id
        )

        # 6. Run Deterministic Physical Risk Engine
        risk_res = calculate_deterministic_risk(
            frp=vector.frp,
            baseline_deviation=vector.baseline_deviation,
            facility_distance_km=vector.facility_distance_km,
            persistence_7d=vector.persistence_7d,
            classification_confidence=pred["probability"]
        )

        # 7. Run Historical Anomaly Engine
        base_prov = next((p for p in provenance if p.feature == "baseline_deviation"), None)
        baseline_avail = bool(base_prov.available) if base_prov is not None else False
        baseline_status_str = "AVAILABLE" if baseline_avail else "INSUFFICIENT_HISTORY"

        anomaly_res = calculate_historical_anomaly(
            baseline_deviation=vector.baseline_deviation,
            facility_distance_km=vector.facility_distance_km,
            baseline_available=baseline_avail,
            baseline_status=baseline_status_str
        )

        # 8. Assemble WorldCover contextual metadata
        wc_prov = next((p for p in provenance if p.feature == "land_cover_code"), None)
        wc_code = vector.land_cover_code
        if wc_code is not None:
            wc_label = ESA_WORLDCOVER_CLASSES.get(wc_code, f"Class {wc_code}")
            worldcover_ctx = {
                "available": True,
                "class_code": wc_code,
                "class_label": wc_label,
                "dataset_version": "2021_v200",
                "resolution_m": 10,
                "source": "ESA_WORLDCOVER",
                "lookup_status": "AVAILABLE",
                "tile_name": compute_worldcover_tile_name(float(event_data["latitude"]), float(event_data["longitude"])),
                "note": wc_prov.note if wc_prov else None
            }
        else:
            worldcover_ctx = {
                "available": False,
                "class_code": None,
                "class_label": None,
                "dataset_version": "2021_v200",
                "resolution_m": 10,
                "source": "ESA_WORLDCOVER",
                "lookup_status": "UNAVAILABLE",
                "tile_name": None,
                "note": wc_prov.note if wc_prov else "WorldCover lookup unavailable."
            }

        # Format acquisition timestamp string
        acq_dt = event_data.get("acq_datetime")
        if isinstance(acq_dt, datetime):
            acq_str = acq_dt.isoformat()
        else:
            acq_str = str(acq_dt or "UNKNOWN")

        # Assemble standardized Phase 6 response
        return {
            "event": {
                "event_id": event_id,
                "source": str(event_data.get("source", "NASA_FIRMS")),
                "source_event_id": str(event_data.get("source_event_id", event_id)),
                "acq_datetime": acq_str,
                "latitude": float(event_data["latitude"]),
                "longitude": float(event_data["longitude"]),
                "satellite": str(event_data.get("satellite", "VIIRS")),
                "instrument": str(event_data.get("instrument", "VIIRS")),
            },
            "features": {
                "values": feature_values,
                "provenance": [p.model_dump() for p in provenance]
            },
            "classification": {
                "model": model_name,
                "predicted_class": pred["predicted_class"],
                "probability": pred["probability"],
                "probabilities": pred["probabilities"]
            },
            "explanation": {
                "method": "TreeSHAP",
                "output_space": "raw_margin",
                "predicted_class": shap_res["predicted_class"],
                "top_positive_features": shap_res["top_positive_features"],
                "top_negative_features": shap_res["top_negative_features"],
                "additivity_verified": shap_res["additivity_verified"]
            },
            "risk": risk_res,
            "anomaly": anomaly_res,
            "worldcover": worldcover_ctx,
            "data_mode": "REAL",
            "model_status": "PRELIMINARY RESEARCH / HACKATHON PROTOTYPE",
            "scientific_disclaimer": (
                "XGBoost is a preliminary research/hackathon prototype trained on small-sample spatial evaluations. "
                "Classification probability != Risk score != SHAP attribution != Anomaly score. "
                "ESA WorldCover provides supporting land-cover surface context, not fire ground truth."
            )
        }


_analyzer_instance: Optional[RealEventAnalyzer] = None


def get_real_event_analyzer() -> RealEventAnalyzer:
    """Returns singleton instance of RealEventAnalyzer."""
    global _analyzer_instance
    if _analyzer_instance is None:
        _analyzer_instance = RealEventAnalyzer()
    return _analyzer_instance
