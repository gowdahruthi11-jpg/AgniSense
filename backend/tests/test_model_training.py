"""
Phase 4B Unit & Regression Tests: XGBoost Training, Leakage Guard, Spatial Splits & Evaluation.
"""

import os
import json
import pytest
import numpy as np
import pandas as pd
from datetime import datetime, timezone

from app.ml.model import APPROVED_FEATURE_COLUMNS, AgniSenseXGBClassifier, verify_feature_matrix_cleanliness
from app.ml.feature_schema import FORBIDDEN_LEAKAGE_COLUMNS, TargetLeakageError
from app.ml.splits import GroupedSpatialSplitter, TemporalSplitter
from app.ml.evaluate import (
    evaluate_binary_predictions,
    evaluate_multiclass_predictions,
    evaluate_deterministic_flare_heuristic
)
from app.ml.train import (
    run_binary_training_experiment,
    run_multiclass_training_experiment
)


from app.ml.features import LABEL_RULE_COLUMNS
from app.models import VerifiedLabel


def test_leakage_guard_rejects_forbidden_columns():
    """Verify that verify_feature_matrix_cleanliness raises TargetLeakageError if forbidden/target columns exist."""
    clean_cols = list(APPROVED_FEATURE_COLUMNS)
    # Clean check passes without error
    verify_feature_matrix_cleanliness(clean_cols)

    # Check that forbidden columns and LABEL_RULE_COLUMNS raise TargetLeakageError
    for forbidden in ["risk_score", "is_anomaly", "classification", "label", "label_source", "predicted_class"] + LABEL_RULE_COLUMNS[:5]:
        bad_cols = clean_cols + [forbidden]
        with pytest.raises(TargetLeakageError):
            verify_feature_matrix_cleanliness(bad_cols)


def test_verified_labels_table_schema_constraints():
    """Verify VerifiedLabel model exists for the verified_labels table and enforces ground truth constraints."""
    assert VerifiedLabel.__tablename__ == "verified_labels"
    columns = {c.name for c in VerifiedLabel.__table__.columns}
    assert "source_event_id" in columns
    assert "label" in columns
    assert "label_type" in columns
    assert "label_source" in columns
    # Check that constraints exist
    constraints = [c.name for c in VerifiedLabel.__table__.constraints if hasattr(c, "name")]
    assert "chk_verified_labels_no_weak_labels" in constraints


def test_grouped_spatial_splitter_zero_overlap():
    """Verify that GroupedSpatialSplitter strictly prevents spatial cluster leakage across splits."""
    np.random.seed(42)
    records = []
    groups = [f"CLUSTER_{i}" for i in range(10)]
    for g in groups:
        count = np.random.randint(3, 7)
        for _ in range(count):
            records.append({
                "split_group": g,
                "label": "GAS_FLARE",
                "val": np.random.randn()
            })
    df = pd.DataFrame(records)

    splitter = GroupedSpatialSplitter(train_ratio=0.6, val_ratio=0.2, seed=42)
    train_df, val_df, test_df, meta = splitter.split_dataframe(df, group_col="split_group")

    train_groups = set(meta["train_groups"])
    val_groups = set(meta["val_groups"])
    test_groups = set(meta["test_groups"])

    # Assert completely disjoint cluster sets
    assert len(train_groups.intersection(val_groups)) == 0
    assert len(train_groups.intersection(test_groups)) == 0
    assert len(val_groups.intersection(test_groups)) == 0
    assert len(train_groups) + len(val_groups) + len(test_groups) == len(groups)


def test_xgboost_classifier_fit_predict_and_nan_handling():
    """Verify that AgniSenseXGBClassifier handles NaNs natively and fits/predicts correctly."""
    np.random.seed(42)
    n_samples = 30

    data = {feat: np.random.randn(n_samples) for feat in APPROVED_FEATURE_COLUMNS}
    # Introduce NaNs in bright_t31 and bright_differential
    data["bright_t31"][0:5] = np.nan
    data["bright_differential"][2:7] = np.nan

    X = pd.DataFrame(data)
    y = np.random.randint(0, 2, size=n_samples)

    clf = AgniSenseXGBClassifier(
        experiment_type="binary",
        max_depth=2,
        n_estimators=5,
        seed=42
    )

    clf.fit(X, y)
    preds = clf.predict(X)
    probs = clf.predict_proba(X)

    assert len(preds) == n_samples
    assert probs.shape == (n_samples, 2)
    assert np.all((probs >= 0.0) & (probs <= 1.0))
    assert np.allclose(probs.sum(axis=1), 1.0)


def test_model_serialization_and_deserialization(tmp_path):
    """Verify saving and loading model to native JSON preserves predictions exactly."""
    np.random.seed(123)
    n_samples = 25
    data = {feat: np.random.randn(n_samples) for feat in APPROVED_FEATURE_COLUMNS}
    X = pd.DataFrame(data)
    y = np.random.randint(0, 2, size=n_samples)

    clf = AgniSenseXGBClassifier(
        experiment_type="binary",
        max_depth=2,
        n_estimators=4,
        seed=123
    )
    clf.fit(X, y)
    orig_preds = clf.predict(X)
    orig_probs = clf.predict_proba(X)

    save_path = str(tmp_path / "test_model.json")
    clf.save_model(save_path)

    assert os.path.exists(save_path)

    new_clf = AgniSenseXGBClassifier(experiment_type="binary")
    new_clf.load_model(save_path)

    new_preds = new_clf.predict(X)
    new_probs = new_clf.predict_proba(X)

    np.testing.assert_array_equal(orig_preds, new_preds)
    np.testing.assert_allclose(orig_probs, new_probs, atol=1e-5)


def test_dataset_quarantines_synthetic_weak_and_conflicted():
    """Verify processed dataset_evaluation_ready.csv strictly excludes DEMO_SYNTHETIC, WEAK_LABEL, and CONFLICTED."""
    backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    eval_csv_path = os.path.join(backend_dir, "data", "training", "processed", "dataset_evaluation_ready.csv")

    assert os.path.exists(eval_csv_path)
    df_eval = pd.read_csv(eval_csv_path)

    assert len(df_eval) == 57

    # All clean records must be REFERENCE_LABEL
    assert set(df_eval["label_type"].unique()).issubset({"REFERENCE_LABEL", "DIRECT_GROUND_TRUTH"})

    # Ensure zero DEMO_SYNTHETIC
    assert "DEMO_SYNTHETIC" not in df_eval["label_type"].values
    assert "DEMO_SYNTHETIC" not in df_eval["label_source"].values

    # Ensure zero WEAK_LABEL, zero CONFLICTED, zero UNLABELED
    assert "WEAK_LABEL" not in df_eval["label_type"].values
    assert (df_eval["label_conflict"] == True).sum() == 0


def test_deterministic_flare_baseline_evaluation():
    """Verify the physical rule heuristic evaluator produces valid metrics and confusion matrix."""
    df_test = pd.DataFrame({
        "facility_distance_km": [0.2, 0.4, 15.0, 20.0],
        "daynight_encoded": [1, 0, 0, 1],
        "bright_ti4": [360.0, 310.0, 305.0, 312.0]
    })
    y_true = np.array([1, 0, 0, 0])

    metrics = evaluate_deterministic_flare_heuristic(df_test, y_true=y_true)

    assert "accuracy" in metrics
    assert "f1" in metrics
    assert "confusion_matrix" in metrics
    assert metrics["support"]["total"] == 4
    assert metrics["accuracy"] >= 0.0 and metrics["accuracy"] <= 1.0


def test_binary_and_multiclass_training_experiments(tmp_path):
    """Verify running both training experiments produces expected outputs and valid confusion matrices."""
    backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    eval_csv_path = os.path.join(backend_dir, "data", "training", "processed", "dataset_evaluation_ready.csv")
    df_eval = pd.read_csv(eval_csv_path)

    out_dir = str(tmp_path)
    bin_res = run_binary_training_experiment(df_eval=df_eval, output_dir=out_dir, seed=42)
    mc_res = run_multiclass_training_experiment(df_eval=df_eval, output_dir=out_dir, seed=42)

    assert "xgboost_metrics" in bin_res
    assert "baseline_metrics" in bin_res
    assert bin_res["xgboost_metrics"]["accuracy"] > 0.8
    assert os.path.exists(os.path.join(out_dir, "model_binary.json"))

    assert "metrics" in mc_res
    assert mc_res["metrics"]["accuracy"] > 0.8
    assert os.path.exists(os.path.join(out_dir, "model_multiclass.json"))
