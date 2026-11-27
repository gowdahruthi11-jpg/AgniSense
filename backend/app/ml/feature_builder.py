"""
AgniSense AI — Feature Builder Service (Phase 6)
Transforms raw/ingested NASA FIRMS thermal events and PostGIS context into the exact,
canonical, leakage-safe 15-feature ML vector with complete provenance auditability.

Strictly adheres to:
1. Canonical 15-feature schema in exact order.
2. Temporal look-ahead prevention (t < T strictly enforced).
3. Zero feature fabrication: no arbitrary default distances or synthetic land cover codes.
4. Comprehensive provenance tracking for every feature.
5. Anti-leakage verification rejecting downstream target/decision variables.
"""

import math
import logging
from datetime import datetime, timezone
from typing import Dict, Any, Optional, List, Tuple, Union
from sqlalchemy.orm import Session
from sqlalchemy import text

from .feature_schema import (
    FORBIDDEN_LEAKAGE_COLUMNS,
    TargetLeakageError,
    FeatureValidationError,
)
from ..schemas.ml import MLFeatureVector, FeatureProvenanceItem
from ..models.thermal_event import ThermalEvent
from ..models.facility import Facility

logger = logging.getLogger(__name__)

# Canonical approved 15-feature column order strictly enforced across all phases
APPROVED_FEATURE_COLUMNS: List[str] = [
    "latitude",
    "longitude",
    "frp",
    "bright_ti4",
    "bright_t31",
    "bright_differential",
    "confidence_encoded",
    "daynight_encoded",
    "facility_distance_km",
    "is_within_facility",
    "persistence_7d",
    "persistence_30d",
    "night_ratio",
    "baseline_deviation",
    "land_cover_code",
]


def calculate_haversine_distance_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Computes great-circle distance between two coordinates in kilometers."""
    R = 6371.0
    d_lat = math.radians(lat2 - lat1)
    d_lon = math.radians(lon2 - lon1)
    a = (
        math.sin(d_lat / 2.0) ** 2
        + math.cos(math.radians(lat1))
        * math.cos(math.radians(lat2))
        * math.sin(d_lon / 2.0) ** 2
    )
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))
    return round(R * c, 3)


class FeatureBuilder:
    """
    Dedicated builder constructing the certified 15-feature ML vector from real thermal events.
    Enforces strict provenance classification and leakage protection.
    """

    @classmethod
    def extract_raw_event_fields(cls, event: Union[ThermalEvent, Dict[str, Any]]) -> Dict[str, Any]:
        """Extracts and normalizes raw event fields from model or dictionary."""
        if isinstance(event, ThermalEvent):
            cls.verify_no_target_leakage(event.__dict__)
            return {
                "id": str(event.id),
                "source": str(event.source),
                "source_event_id": str(event.source_event_id),
                "latitude": float(event.latitude),
                "longitude": float(event.longitude),
                "acq_datetime": event.acq_datetime,
                "satellite": str(event.satellite),
                "instrument": str(event.instrument),
                "confidence": str(event.confidence),
                "bright_ti4": float(event.bright_ti4),
                "bright_t31": float(event.bright_t31) if event.bright_t31 is not None else None,
                "frp": float(event.frp),
                "daynight": str(event.daynight).upper(),
            }
        elif isinstance(event, dict):
            cls.verify_no_target_leakage(event)
            acq_dt = event.get("acq_datetime")
            if isinstance(acq_dt, str):
                try:
                    acq_dt = datetime.fromisoformat(acq_dt.replace("Z", "+00:00"))
                except ValueError:
                    pass

            return {
                "id": str(event.get("id", event.get("event_id", "untracked_event"))),
                "source": str(event.get("source", "NASA_FIRMS")),
                "source_event_id": str(event.get("source_event_id", event.get("id", "unknown_source_id"))),
                "latitude": float(event["latitude"]),
                "longitude": float(event["longitude"]),
                "acq_datetime": acq_dt,
                "satellite": str(event.get("satellite", "VIIRS")),
                "instrument": str(event.get("instrument", "VIIRS")),
                "confidence": str(event.get("confidence", "nominal")),
                "bright_ti4": float(event["bright_ti4"]),
                "bright_t31": float(event["bright_t31"]) if event.get("bright_t31") is not None else None,
                "frp": float(event["frp"]),
                "daynight": str(event.get("daynight", "D")).upper(),
            }
        else:
            raise TypeError(f"Unsupported event type: {type(event)}. Expected ThermalEvent or dict.")

    @classmethod
    def verify_no_target_leakage(cls, raw_fields: Dict[str, Any]) -> None:
        """Verifies that no downstream target or decision variable contaminates the input."""
        for key in raw_fields.keys():
            normalized = str(key).strip().lower()
            if normalized in FORBIDDEN_LEAKAGE_COLUMNS:
                raise TargetLeakageError(
                    f"CRITICAL TARGET LEAKAGE: Field '{key}' is a forbidden downstream target or decision "
                    f"variable. Cannot construct real ML features from contaminated input."
                )

    @classmethod
    def compute_facility_proximity(
        cls,
        lat: float,
        lon: float,
        db: Optional[Session] = None,
        facility_catalog: Optional[List[Dict[str, Any]]] = None
    ) -> Tuple[Optional[float], Optional[int], Optional[str], Optional[str]]:
        """
        Computes distance to nearest industrial facility using PostGIS or registered facilities catalog.
        Returns: (distance_km, is_within_facility, nearest_facility_id, nearest_facility_name)
        Returns (None, None, None, None) if no facility data is available (never fabricates defaults).
        """
        candidates: List[Dict[str, Any]] = []

        # 1. Query PostGIS / database if active
        if db is not None:
            try:
                facs = db.query(Facility).all()
                if facs:
                    for f in facs:
                        candidates.append({
                            "id": str(f.id),
                            "name": str(f.name),
                            "latitude": float(f.latitude),
                            "longitude": float(f.longitude),
                        })
            except Exception as exc:
                logger.warning(f"Failed to query facilities from database: {exc}")

        # 2. Use passed facility catalog if database returned empty
        if not candidates and facility_catalog:
            candidates = facility_catalog

        if not candidates:
            # Genuinely unavailable: return None
            return None, None, None, None

        min_dist = float("inf")
        nearest_fac = None

        for fac in candidates:
            fac_lat = fac.get("latitude")
            fac_lon = fac.get("longitude")
            if fac_lat is None or fac_lon is None:
                continue
            dist = calculate_haversine_distance_km(lat, lon, float(fac_lat), float(fac_lon))
            if dist < min_dist:
                min_dist = dist
                nearest_fac = fac

        if nearest_fac is None or min_dist == float("inf"):
            return None, None, None, None

        min_dist_rounded = round(min_dist, 3)
        is_within = 1 if min_dist_rounded <= 0.5 else 0
        return min_dist_rounded, is_within, nearest_fac.get("id"), nearest_fac.get("name")

    @classmethod
    def compute_temporal_features(
        cls,
        lat: float,
        lon: float,
        event_dt: datetime,
        frp: float,
        facility_id: Optional[str] = None,
        db: Optional[Session] = None,
        historical_events: Optional[List[Dict[str, Any]]] = None
    ) -> Tuple[int, int, float, float, Dict[str, Any]]:
        """
        Computes 7d persistence, 30d persistence, night ratio, and baseline deviation
        strictly from historical observations prior to acquisition time (t < T).
        """
        prior_observations: List[Dict[str, Any]] = []

        # 1. Query PostGIS database for prior events within spatial bounds
        if db is not None:
            try:
                query = db.query(ThermalEvent).filter(ThermalEvent.acq_datetime < event_dt)
                items = query.all()
                for item in items:
                    prior_observations.append({
                        "latitude": float(item.latitude),
                        "longitude": float(item.longitude),
                        "acq_datetime": item.acq_datetime,
                        "frp": float(item.frp),
                        "daynight": str(item.daynight).upper(),
                    })
            except Exception as exc:
                logger.warning(f"Could not query historical events from DB: {exc}")

        # 2. Use provided historical events if database returned empty
        if not prior_observations and historical_events:
            for item in historical_events:
                item_dt = item.get("acq_datetime")
                if isinstance(item_dt, str):
                    try:
                        item_dt = datetime.fromisoformat(item_dt.replace("Z", "+00:00"))
                    except ValueError:
                        item_dt = None

                if item_dt and item_dt < event_dt:
                    prior_observations.append({
                        "latitude": float(item["latitude"]),
                        "longitude": float(item["longitude"]),
                        "acq_datetime": item_dt,
                        "frp": float(item.get("frp", 0.0)),
                        "daynight": str(item.get("daynight", "D")).upper(),
                        "facility_id": item.get("facility_id", item.get("nearest_facility_id")),
                    })

        # Calculate leak-free persistence within 1.0 km radius
        p7_dates = set()
        p30_dates = set()
        total_prior_30d = 0
        night_prior_30d = 0
        facility_prior_frps: List[float] = []

        for prev in prior_observations:
            prev_dt = prev["acq_datetime"]
            # Strict temporal guard
            if prev_dt >= event_dt:
                continue

            dist = calculate_haversine_distance_km(lat, lon, prev["latitude"], prev["longitude"])
            if dist <= 1.0:
                delta_days = (event_dt - prev_dt).total_seconds() / 86400.0
                if 0.0 <= delta_days <= 30.0:
                    p30_dates.add(prev_dt.strftime("%Y-%m-%d"))
                    total_prior_30d += 1
                    if prev.get("daynight") == "N":
                        night_prior_30d += 1

                    if delta_days <= 7.0:
                        p7_dates.add(prev_dt.strftime("%Y-%m-%d"))

            # Facility baseline history
            if facility_id and prev.get("facility_id") == facility_id:
                facility_prior_frps.append(float(prev.get("frp", 0.0)))

        persistence_7d = min(7, len(p7_dates))
        persistence_30d = min(30, len(p30_dates))
        night_ratio = round(night_prior_30d / total_prior_30d, 3) if total_prior_30d > 0 else 0.0

        # Baseline deviation: event FRP vs historical mean of facility
        if facility_prior_frps and len(facility_prior_frps) > 0:
            hist_mean = sum(facility_prior_frps) / len(facility_prior_frps)
            baseline_deviation = max(0.0, round(frp / max(hist_mean, 1e-4), 2))
            has_facility_baseline = True
        else:
            # Baseline parity when no historical baseline exists for facility
            baseline_deviation = 1.0
            has_facility_baseline = False

        meta = {
            "total_prior_in_30d": total_prior_30d,
            "has_facility_baseline": has_facility_baseline,
            "facility_prior_observations_count": len(facility_prior_frps),
        }

        return persistence_7d, persistence_30d, night_ratio, baseline_deviation, meta

    @classmethod
    def build(
        cls,
        event: Union[ThermalEvent, Dict[str, Any]],
        db: Optional[Session] = None,
        facility_catalog: Optional[List[Dict[str, Any]]] = None,
        historical_events: Optional[List[Dict[str, Any]]] = None,
        worldcover_lookup: Optional[Any] = None
    ) -> Tuple[MLFeatureVector, Dict[str, Optional[Any]], List[FeatureProvenanceItem]]:
        """
        Main factory method constructing certified 15-feature ML vector and provenance records.
        Returns: (vector, feature_dict, provenance)
        """
        # 1. Extract and sanitize raw event fields
        raw = cls.extract_raw_event_fields(event)
        cls.verify_no_target_leakage(raw)

        lat = raw["latitude"]
        lon = raw["longitude"]
        frp = raw["frp"]
        ti4 = raw["bright_ti4"]
        t31 = raw["bright_t31"]
        conf_str = raw["confidence"].lower()
        daynight = raw["daynight"]
        acq_dt = raw.get("acq_datetime")
        source_name = raw.get("source", "NASA_FIRMS")

        # 2. Derive physical brightness differential (ONLY if both exist, else None)
        if ti4 is not None and t31 is not None:
            bright_diff = round(ti4 - t31, 2)
            bright_diff_available = True
        else:
            bright_diff = None
            bright_diff_available = False

        # 3. Categorical encoding
        if conf_str in ("high", "h"):
            conf_enc = 2
        elif conf_str in ("low", "l"):
            conf_enc = 0
        else:
            conf_enc = 1

        daynight_enc = 1 if daynight == "N" else 0

        # 4. Facility proximity
        fac_dist, is_within, fac_id, fac_name = cls.compute_facility_proximity(
            lat, lon, db=db, facility_catalog=facility_catalog
        )

        # 5. Temporal recurrence signals strictly with t < T
        if acq_dt is None:
            # Fallback for dateless events: default unobserved temporal context
            p7, p30, nr, base_dev = 0, 0, 0.0, 1.0
            temporal_meta = {"total_prior_in_30d": 0, "has_facility_baseline": False, "facility_prior_observations_count": 0}
        else:
            p7, p30, nr, base_dev, temporal_meta = cls.compute_temporal_features(
                lat=lat,
                lon=lon,
                event_dt=acq_dt,
                frp=frp,
                facility_id=fac_id,
                db=db,
                historical_events=historical_events
            )

        # 6. ESA WorldCover: authoritative 10m raster point extraction (or unavailable fallback)
        land_cover_code: Optional[int] = None
        wc_note: Optional[str] = None
        if worldcover_lookup and callable(worldcover_lookup):
            try:
                wc_res = worldcover_lookup(lat, lon)
                if isinstance(wc_res, dict):
                    raw_code = wc_res.get("land_cover_code")
                    land_cover_code = int(raw_code) if raw_code is not None else None
                    wc_note = wc_res.get("note")
                elif wc_res is not None:
                    land_cover_code = int(wc_res)
                    wc_note = f"ESA WorldCover 10m class code {land_cover_code}"
            except Exception as exc:
                logger.warning(f"WorldCover lookup failed: {exc}")
                land_cover_code = None
                wc_note = f"WorldCover lookup failed: {exc}"

        # Assemble canonical 15-feature dictionary
        feature_dict: Dict[str, Optional[Any]] = {
            "latitude": lat,
            "longitude": lon,
            "frp": frp,
            "bright_ti4": ti4,
            "bright_t31": t31,
            "bright_differential": bright_diff,
            "confidence_encoded": conf_enc,
            "daynight_encoded": daynight_enc,
            "facility_distance_km": fac_dist,
            "is_within_facility": is_within,
            "persistence_7d": p7,
            "persistence_30d": p30,
            "night_ratio": nr,
            "baseline_deviation": base_dev,
            "land_cover_code": land_cover_code,
        }

        # Build comprehensive feature provenance audit records
        provenance: List[FeatureProvenanceItem] = [
            FeatureProvenanceItem(
                feature="latitude",
                value=lat,
                source=source_name,
                provenance_type="DIRECT_SOURCE",
                derived=False,
                available=True,
                note="WGS84 decimal latitude from satellite observation"
            ),
            FeatureProvenanceItem(
                feature="longitude",
                value=lon,
                source=source_name,
                provenance_type="DIRECT_SOURCE",
                derived=False,
                available=True,
                note="WGS84 decimal longitude from satellite observation"
            ),
            FeatureProvenanceItem(
                feature="frp",
                value=frp,
                source=source_name,
                provenance_type="DIRECT_SOURCE",
                derived=False,
                available=True,
                note="Fire Radiative Power (MW) from VIIRS 375m sensor"
            ),
            FeatureProvenanceItem(
                feature="bright_ti4",
                value=ti4,
                source=source_name,
                provenance_type="DIRECT_SOURCE",
                derived=False,
                available=True,
                note="VIIRS I-4 (3.74–3.96 µm) brightness temperature (Kelvin)"
            ),
            FeatureProvenanceItem(
                feature="bright_t31",
                value=t31,
                source=source_name,
                provenance_type="DIRECT_SOURCE" if t31 is not None else "UNAVAILABLE",
                derived=False,
                available=t31 is not None,
                note="VIIRS I-5 / M-13 (11.0–12.0 µm) brightness temperature (Kelvin)" if t31 is not None else "Sensor channel omitted or invalid in feed; native NaN used"
            ),
            FeatureProvenanceItem(
                feature="bright_differential",
                value=bright_diff,
                source=source_name,
                provenance_type="DERIVED_FROM_SOURCE" if bright_diff_available else "UNAVAILABLE",
                derived=True,
                available=bright_diff_available,
                note="Calculated as bright_ti4 - bright_t31" if bright_diff_available else "Cannot compute differential: bright_t31 is unavailable"
            ),
            FeatureProvenanceItem(
                feature="confidence_encoded",
                value=conf_enc,
                source=source_name,
                provenance_type="DERIVED_FROM_SOURCE",
                derived=True,
                available=True,
                note=f"Encoded ordinal confidence from '{raw['confidence']}': 0=low, 1=nominal, 2=high"
            ),
            FeatureProvenanceItem(
                feature="daynight_encoded",
                value=daynight_enc,
                source=source_name,
                provenance_type="DERIVED_FROM_SOURCE",
                derived=True,
                available=True,
                note=f"Encoded solar regime from '{daynight}': 0=Day, 1=Night"
            ),
            FeatureProvenanceItem(
                feature="facility_distance_km",
                value=fac_dist,
                source="POSTGIS_SPATIAL" if fac_dist is not None else "FACILITY_CATALOG",
                provenance_type="POSTGIS_SPATIAL" if fac_dist is not None else "UNAVAILABLE",
                derived=True,
                available=fac_dist is not None,
                note=f"Distance to nearest facility '{fac_name}' ({fac_id})" if fac_dist is not None else "No registered industrial facilities in spatial database"
            ),
            FeatureProvenanceItem(
                feature="is_within_facility",
                value=is_within,
                source="POSTGIS_SPATIAL" if is_within is not None else "FACILITY_CATALOG",
                provenance_type="POSTGIS_SPATIAL" if is_within is not None else "UNAVAILABLE",
                derived=True,
                available=is_within is not None,
                note="Operational proximity flag: 1 if facility_distance_km <= 0.5 km, else 0. Does NOT represent geometric polygon containment." if is_within is not None else "Unavailable: no facility data for proximity check"
            ),
            FeatureProvenanceItem(
                feature="persistence_7d",
                value=p7,
                source="HISTORICAL_FIRMS",
                provenance_type="HISTORICAL_TEMPORAL",
                derived=True,
                available=True,
                note="Count of prior unique pass dates within 1km over past 7 days strictly before acquisition time (t < T)"
            ),
            FeatureProvenanceItem(
                feature="persistence_30d",
                value=p30,
                source="HISTORICAL_FIRMS",
                provenance_type="HISTORICAL_TEMPORAL",
                derived=True,
                available=True,
                note="Count of prior unique pass dates within 1km over past 30 days strictly before acquisition time (t < T)"
            ),
            FeatureProvenanceItem(
                feature="night_ratio",
                value=nr,
                source="HISTORICAL_FIRMS",
                provenance_type="HISTORICAL_TEMPORAL",
                derived=True,
                available=True,
                note=f"Night passes / total prior passes ({temporal_meta['total_prior_in_30d']} passes in 30d window, t < T)"
            ),
            FeatureProvenanceItem(
                feature="baseline_deviation",
                value=base_dev,
                source="HISTORICAL_FACILITY_BASELINE",
                provenance_type="HISTORICAL_TEMPORAL" if temporal_meta['has_facility_baseline'] else "UNAVAILABLE",
                derived=True,
                available=bool(temporal_meta['has_facility_baseline']),
                note=(
                    f"FRP / facility baseline mean ({temporal_meta['facility_prior_observations_count']} prior observations, t < T)"
                    if temporal_meta['has_facility_baseline']
                    else "Compatibility fallback (1.0x) due to insufficient history (baseline_status='INSUFFICIENT_HISTORY'); does NOT represent genuine historical parity"
                )
            ),
            FeatureProvenanceItem(
                feature="land_cover_code",
                value=land_cover_code,
                source="ESA_WORLDCOVER",
                provenance_type="WORLDCOVER" if land_cover_code is not None else "UNAVAILABLE",
                derived=False,
                available=land_cover_code is not None,
                note=(
                    wc_note or f"ESA WorldCover 10m grid classification (Code {land_cover_code})"
                    if land_cover_code is not None
                    else (wc_note or "WorldCover lookup unavailable; native NaN used for XGBoost inference")
                )
            ),
        ]

        # Construct validated Pydantic model
        vector = MLFeatureVector(
            latitude=lat,
            longitude=lon,
            frp=frp,
            bright_ti4=ti4,
            bright_t31=t31,
            bright_differential=bright_diff,
            confidence_encoded=conf_enc,
            daynight_encoded=daynight_enc,
            facility_distance_km=fac_dist,
            is_within_facility=is_within,
            persistence_7d=p7,
            persistence_30d=p30,
            night_ratio=nr,
            baseline_deviation=base_dev,
            land_cover_code=land_cover_code,
        )

        return vector, feature_dict, provenance
