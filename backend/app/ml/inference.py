"""
AgniSense AI — ML Inference Service (Phase 4D)
Singleton service loading saved Phase 4B XGBoost models and Phase 4C TreeSHAP explainers
from fixed application-controlled paths. Provides unified inference, explanation,
deterministic risk assessment, and anomaly evaluation.
"""

import os
import sys
from typing import Dict, Any, Optional, List, Tuple
import numpy as np
import pandas as pd
import xgboost as xgb
import shap

from .model import APPROVED_FEATURE_COLUMNS, verify_feature_matrix_cleanliness
from .shap_explainer import AgniSenseSHAPExplainer, MULTICLASS_ORDER
from ..schemas.ml import MLFeatureVector
from ..services.risk_engine import calculate_deterministic_risk
from ..services.anomaly_engine import evaluate_event_anomaly_from_baseline


class MLInferenceService:
    """
    Production-grade inference and explanation service.
    Loads model artifacts once at startup from fixed server paths.
    """

    def __init__(self, base_models_dir: Optional[str] = None):
        if base_models_dir is None:
            backend_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
            base_models_dir = os.path.join(backend_dir, "models", "xgboost")

        self.models_dir = base_models_dir
        self.binary_model_path = os.path.join(self.models_dir, "model_binary.json")
        self.multiclass_model_path = os.path.join(self.models_dir, "model_multiclass.json")

        self.feature_names = list(APPROVED_FEATURE_COLUMNS)
        self.binary_classes = ["NON_FLARE", "GAS_FLARE"]
        self.multiclass_classes = list(MULTICLASS_ORDER)

        self.binary_model: Optional[xgb.XGBClassifier] = None
        self.multiclass_model: Optional[xgb.XGBClassifier] = None
        self.binary_explainer: Optional[AgniSenseSHAPExplainer] = None
        self.multiclass_explainer: Optional[AgniSenseSHAPExplainer] = None

        self._load_artifacts()

    def _load_artifacts(self) -> None:
        """Loads models and explainers from fixed server paths."""
        if not os.path.exists(self.binary_model_path):
            raise FileNotFoundError(
                f"Missing binary XGBoost model artifact at: {self.binary_model_path}. "
                f"Please ensure Phase 4B model has been trained and saved."
            )
        if not os.path.exists(self.multiclass_model_path):
            raise FileNotFoundError(
                f"Missing multiclass XGBoost model artifact at: {self.multiclass_model_path}. "
                f"Please ensure Phase 4B model has been trained and saved."
            )

        # 1. Load Binary Model & Explainer
        self.binary_model = xgb.XGBClassifier()
        self.binary_model.load_model(self.binary_model_path)
        self.binary_explainer = AgniSenseSHAPExplainer(
            model_path=self.binary_model_path,
            experiment_type="binary",
            class_names=self.binary_classes
        )

        # 2. Load Multiclass Model & Explainer
        self.multiclass_model = xgb.XGBClassifier()
        self.multiclass_model.load_model(self.multiclass_model_path)
        self.multiclass_explainer = AgniSenseSHAPExplainer(
            model_path=self.multiclass_model_path,
            experiment_type="multiclass",
            class_names=self.multiclass_classes
        )

    def _prepare_feature_df(self, features: MLFeatureVector) -> pd.DataFrame:
        """Converts validated Pydantic feature vector to aligned 1-row DataFrame."""
        row_dict = features.to_dict()
        df = pd.DataFrame([row_dict], columns=self.feature_names)
        verify_feature_matrix_cleanliness(list(df.columns))
        return df.astype(float)

    # ========================================================================
    # INFERENCE METHODS
    # ========================================================================

    def predict_binary(self, features: MLFeatureVector) -> Dict[str, Any]:
        """Runs binary inference (GAS_FLARE vs NON_FLARE)."""
        df = self._prepare_feature_df(features)
        probs = self.binary_model.predict_proba(df)[0]
        pred_idx = int(self.binary_model.predict(df)[0])
        pred_label = self.binary_classes[pred_idx]
        flare_prob = float(probs[1])

        return {
            "predicted_class": pred_label,
            "probability": round(float(probs[pred_idx]), 4),
            "probabilities": {
                "NON_FLARE": round(float(probs[0]), 4),
                "GAS_FLARE": round(float(probs[1]), 4)
            }
        }

    def predict_multiclass(self, features: MLFeatureVector) -> Dict[str, Any]:
        """Runs 4-class multi-class inference."""
        df = self._prepare_feature_df(features)
        probs = self.multiclass_model.predict_proba(df)[0]
        pred_idx = int(self.multiclass_model.predict(df)[0])
        pred_label = self.multiclass_classes[pred_idx]

        prob_dict = {
            cls_name: round(float(probs[i]), 4)
            for i, cls_name in enumerate(self.multiclass_classes)
        }

        # Verify probabilities sum approximately to 1.0
        assert abs(sum(probs) - 1.0) < 1e-4, "Probabilities do not sum to 1.0!"

        return {
            "predicted_class": pred_label,
            "probability": round(float(probs[pred_idx]), 4),
            "probabilities": prob_dict
        }

    def explain(
        self,
        features: MLFeatureVector,
        model_type: str = "binary",
        event_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """Generates local TreeSHAP explanation."""
        df = self._prepare_feature_df(features)
        row = df.iloc[0]
        evt_id = event_id or "adhoc_event_vector"

        if model_type == "binary":
            return self.binary_explainer.generate_local_explanation(row, evt_id)
        elif model_type == "multiclass":
            return self.multiclass_explainer.generate_local_explanation(row, evt_id)
        else:
            raise ValueError(f"Unknown model_type '{model_type}'. Expected 'binary' or 'multiclass'.")

    def analyze(
        self,
        features: Optional[MLFeatureVector] = None,
        event_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Combined analysis endpoint:
          A. Multiclass XGBoost classification & probabilities
          B. TreeSHAP local explanation (Why this class?)
          C. Deterministic 0-100 operational risk score & factor contributions
          D. Deterministic baseline anomaly evaluation
        """
        # If event_id is supplied without features, attempt historical catalog lookup
        if features is None:
            if event_id is None:
                raise ValueError("Either 'features' or 'event_id' must be provided.")
            features, event_meta = self.lookup_event_features(event_id)
        else:
            event_meta = {"event_id": event_id or "adhoc_feature_vector", "source": "API_PAYLOAD"}

        # 1. ML Classification
        mc_pred = self.predict_multiclass(features)

        # 2. TreeSHAP Explanation
        shap_exp = self.explain(
            features=features,
            model_type="multiclass",
            event_id=event_meta.get("event_id", "event_analysis")
        )

        # 3. Deterministic Operational Risk Engine (Phase 2 Domain Logic)
        risk_res = calculate_deterministic_risk(
            frp=features.frp,
            baseline_deviation=features.baseline_deviation,
            facility_distance_km=features.facility_distance_km,
            persistence_7d=features.persistence_7d,
            classification_confidence=mc_pred["probability"]
        )

        # 4. Deterministic Anomaly Engine (Phase 2 Domain Logic)
        anomaly_res = evaluate_event_anomaly_from_baseline(
            baseline_deviation=features.baseline_deviation,
            frp=features.frp,
            facility_distance_km=features.facility_distance_km
        )

        return {
            "event": event_meta,
            "classification": {
                "model": "xgboost_multiclass",
                "predicted_class": mc_pred["predicted_class"],
                "probability": mc_pred["probability"],
                "probabilities": mc_pred["probabilities"]
            },
            "explanation": {
                "method": "TreeSHAP",
                "output_space": "raw_margin",
                "predicted_class": shap_exp["predicted_class"],
                "top_positive_features": shap_exp["top_positive_features"],
                "top_negative_features": shap_exp["top_negative_features"],
                "additivity_verified": shap_exp["additivity_verified"]
            },
            "risk": risk_res,
            "anomaly": anomaly_res,
            "model_status": "PRELIMINARY RESEARCH / HACKATHON PROTOTYPE",
            "data_mode": "REAL_INFERENCE"
        }

    def lookup_event_features(self, event_id: str) -> Tuple[MLFeatureVector, Dict[str, Any]]:
        """
        Retrieves event features from certified historical dataset.
        If required features are unavailable, raises ValueError detailing missing fields.
        DOES NOT fall back to synthetic demo values.
        """
        backend_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        eval_csv_path = os.path.join(backend_dir, "data", "training", "processed", "dataset_evaluation_ready.csv")

        if not os.path.exists(eval_csv_path):
            raise FileNotFoundError(f"Evaluation dataset unavailable: {eval_csv_path}")

        df = pd.read_csv(eval_csv_path)
        matching = df[df["event_id"] == event_id]

        if len(matching) == 0:
            raise ValueError(
                f"Event ID '{event_id}' not found in certified evaluation records. "
                f"Cannot build feature vector without valid satellite telemetry."
            )

        row = matching.iloc[0]

        # Verify all 15 features exist in row
        missing_feats = [f for f in self.feature_names if f not in row or (pd.isna(row[f]) and f not in ["bright_t31", "bright_differential"])]
        if missing_feats:
            raise ValueError(
                f"Cannot perform real inference on event '{event_id}'. "
                f"Missing required derived features: {missing_feats}."
            )

        vector = MLFeatureVector(
            latitude=float(row["latitude"]),
            longitude=float(row["longitude"]),
            frp=float(row["frp"]),
            bright_ti4=float(row["bright_ti4"]),
            bright_t31=float(row["bright_t31"]) if not pd.isna(row["bright_t31"]) else None,
            bright_differential=float(row["bright_differential"]) if not pd.isna(row["bright_differential"]) else None,
            confidence_encoded=int(row["confidence_encoded"]),
            daynight_encoded=int(row["daynight_encoded"]),
            facility_distance_km=float(row["facility_distance_km"]),
            is_within_facility=int(row["is_within_facility"]),
            persistence_7d=int(row["persistence_7d"]),
            persistence_30d=int(row["persistence_30d"]),
            night_ratio=float(row["night_ratio"]),
            baseline_deviation=float(row["baseline_deviation"]),
            land_cover_code=int(row["land_cover_code"])
        )

        meta = {
            "event_id": str(row["event_id"]),
            "source": str(row.get("source", "VIIRS")),
            "acq_datetime": str(row.get("acq_datetime", "")),
            "label_source": str(row.get("label_source", "REFERENCE_LABEL"))
        }

        return vector, meta

    def get_health_status(self) -> Dict[str, Any]:
        """Returns health and availability status of ML inference services."""
        return {
            "status": "healthy",
            "binary_model": "loaded" if self.binary_model is not None else "unavailable",
            "multiclass_model": "loaded" if self.multiclass_model is not None else "unavailable",
            "xgboost_version": xgb.__version__,
            "shap_version": shap.__version__,
            "feature_count": len(self.feature_names),
            "model_status": "PRELIMINARY RESEARCH / HACKATHON PROTOTYPE",
            "artifact_availability": {
                "model_binary.json": os.path.exists(self.binary_model_path),
                "model_multiclass.json": os.path.exists(self.multiclass_model_path)
            }
        }


# Global singleton instance (loaded once per process)
_inference_service: Optional[MLInferenceService] = None


def get_inference_service() -> MLInferenceService:
    """Returns the cached global MLInferenceService instance."""
    global _inference_service
    if _inference_service is None:
        _inference_service = MLInferenceService()
    return _inference_service
