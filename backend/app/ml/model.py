"""
AgniSense AI — XGBoost Classifier Architecture & Wrapper (Phase 4B)
Configures XGBClassifier with native missing-value handling, strict feature order,
target leakage guards, and native JSON model serialization.
"""

import os
from typing import List, Dict, Any, Optional, Tuple
import numpy as np
import pandas as pd
import xgboost as xgb
from .feature_schema import FORBIDDEN_LEAKAGE_COLUMNS, TargetLeakageError

# Approved Phase 4A Features with Valid Provenance (strictly excludes ndvi which is 100% missing)
APPROVED_FEATURE_COLUMNS: List[str] = [
    "latitude",
    "longitude",
    "frp",
    "bright_ti4",
    "bright_t31",           # Native XGBoost NaN handling (~19.4% missing)
    "bright_differential",  # Native XGBoost NaN handling (~19.4% missing)
    "confidence_encoded",
    "daynight_encoded",
    "facility_distance_km",
    "is_within_facility",
    "persistence_7d",       # Computed strictly t < T
    "persistence_30d",      # Computed strictly t < T
    "night_ratio",          # Computed strictly t < T
    "baseline_deviation",   # Computed strictly t < T
    "land_cover_code"
]


def verify_feature_matrix_cleanliness(columns: List[str]) -> None:
    """
    Enforces that zero downstream target decision variables or ground-truth labels
    can contaminate the feature matrix X. Raises TargetLeakageError on violation.
    """
    for col in columns:
        clean = col.strip().lower()
        if clean in FORBIDDEN_LEAKAGE_COLUMNS:
            raise TargetLeakageError(
                f"CRITICAL TARGET LEAKAGE: Column '{col}' is a forbidden target/decision variable! "
                f"It cannot enter the ML feature matrix X."
            )


class AgniSenseXGBClassifier:
    """
    Production wrapper around xgboost.XGBClassifier with reproducible configuration,
    native NaN handling, and auditable parameter tracking.
    """

    def __init__(
        self,
        experiment_type: str = "binary",  # "binary" or "multiclass"
        n_estimators: int = 60,
        max_depth: int = 3,
        learning_rate: float = 0.08,
        subsample: float = 0.85,
        colsample_bytree: float = 0.85,
        min_child_weight: int = 2,
        seed: int = 42,
        scale_pos_weight: Optional[float] = None,
        num_class: Optional[int] = None,
        feature_names: Optional[List[str]] = None
    ):
        self.experiment_type = experiment_type
        self.n_estimators = n_estimators
        self.max_depth = max_depth
        self.learning_rate = learning_rate
        self.subsample = subsample
        self.colsample_bytree = colsample_bytree
        self.min_child_weight = min_child_weight
        self.seed = seed
        self.scale_pos_weight = scale_pos_weight
        self.num_class = num_class

        self.feature_names = list(feature_names) if feature_names is not None else list(APPROVED_FEATURE_COLUMNS)
        self.label_mapping: Dict[str, int] = {}
        self.inverse_label_mapping: Dict[int, str] = {}

        # Configure XGBoost
        if experiment_type == "binary":
            self.model = xgb.XGBClassifier(
                n_estimators=n_estimators,
                max_depth=max_depth,
                learning_rate=learning_rate,
                subsample=subsample,
                colsample_bytree=colsample_bytree,
                min_child_weight=min_child_weight,
                scale_pos_weight=scale_pos_weight or 1.0,
                objective="binary:logistic",
                eval_metric="logloss",
                random_state=seed,
                missing=np.nan
            )
        elif experiment_type == "multiclass":
            self.model = xgb.XGBClassifier(
                n_estimators=n_estimators,
                max_depth=max_depth,
                learning_rate=learning_rate,
                subsample=subsample,
                colsample_bytree=colsample_bytree,
                min_child_weight=min_child_weight,
                objective="multi:softprob",
                eval_metric="mlogloss",
                num_class=num_class or 4,
                random_state=seed,
                missing=np.nan
            )
        else:
            raise ValueError(f"Unknown experiment_type: {experiment_type}")

    def fit(
        self,
        X_train: pd.DataFrame,
        y_train: np.ndarray,
        sample_weight: Optional[np.ndarray] = None
    ) -> "AgniSenseXGBClassifier":
        """Fits the XGBoost classifier on validated feature matrix."""
        # 1. Assert zero target leakage
        verify_feature_matrix_cleanliness(list(X_train.columns))

        # 2. Assert exact feature alignment
        assert list(X_train.columns) == self.feature_names, "Feature columns mismatch expected schema!"

        # 3. Fit model
        self.model.fit(
            X=X_train,
            y=y_train,
            sample_weight=sample_weight,
            verbose=False
        )
        return self

    def predict(self, X: pd.DataFrame) -> np.ndarray:
        """Predicts class labels for input feature matrix."""
        verify_feature_matrix_cleanliness(list(X.columns))
        X_aligned = X[self.feature_names]
        return self.model.predict(X_aligned)

    def predict_proba(self, X: pd.DataFrame) -> np.ndarray:
        """Predicts class probabilities for input feature matrix."""
        verify_feature_matrix_cleanliness(list(X.columns))
        X_aligned = X[self.feature_names]
        return self.model.predict_proba(X_aligned)

    def save_model(self, filepath: str) -> None:
        """Saves model in native XGBoost JSON format."""
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        self.model.save_model(filepath)

    def load_model(self, filepath: str) -> None:
        """Loads model from native XGBoost JSON format."""
        self.model.load_model(filepath)

    def get_hyperparameters(self) -> Dict[str, Any]:
        """Returns typed dictionary of active hyperparameters."""
        return {
            "experiment_type": self.experiment_type,
            "n_estimators": self.n_estimators,
            "max_depth": self.max_depth,
            "learning_rate": self.learning_rate,
            "subsample": self.subsample,
            "colsample_bytree": self.colsample_bytree,
            "min_child_weight": self.min_child_weight,
            "scale_pos_weight": self.scale_pos_weight,
            "seed": self.seed,
            "missing_value_strategy": "native_xgboost_nan"
        }
