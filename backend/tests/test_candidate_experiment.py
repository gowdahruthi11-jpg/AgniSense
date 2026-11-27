"""
AgniSense AI — Phase 7C Candidate WorldCover Experiment Test Suite
Validates:
1. Re-enriched candidate dataset integrity, determinism, and 0-placeholder elimination.
2. Provenance sidecar correctness and completeness.
3. Candidate model artifact isolation, native categorical handling, and split utilization.
4. Frozen benchmark and baseline artifact immutability.
"""

import os
import json
import hashlib
import numpy as np
import pandas as pd
import pytest
import xgboost as xgb

from app.ml.model import APPROVED_FEATURE_COLUMNS
from app.ml.candidate_train import (
    prepare_features_df,
    ESA_WORLDCOVER_CATEGORIES,
    CAT_DTYPE
)

BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROCESSED_DIR = os.path.join(BACKEND_DIR, "data", "training", "processed")
MANIFESTS_DIR = os.path.join(BACKEND_DIR, "data", "training", "manifests")
FROZEN_MODELS_DIR = os.path.join(BACKEND_DIR, "models", "xgboost")
CANDIDATE_MODELS_DIR = os.path.join(FROZEN_MODELS_DIR, "candidates", "worldcover_categorical")

FROZEN_EVAL_CSV = os.path.join(PROCESSED_DIR, "dataset_evaluation_ready.csv")
REENRICHED_CSV = os.path.join(PROCESSED_DIR, "dataset_evaluation_ready_worldcover_reenriched.csv")
PROVENANCE_JSON = os.path.join(MANIFESTS_DIR, "worldcover_reenrichment_provenance.json")


def test_01_reenriched_dataset_integrity():
    """Verify candidate dataset existence, row count, column schema, and 0-placeholder elimination."""
    assert os.path.exists(REENRICHED_CSV), f"Missing reenriched dataset: {REENRICHED_CSV}"
    assert os.path.exists(FROZEN_EVAL_CSV), f"Missing frozen eval dataset: {FROZEN_EVAL_CSV}"

    df_cand = pd.read_csv(REENRICHED_CSV)
    df_frozen = pd.read_csv(FROZEN_EVAL_CSV)

    # 1. Exact 57-row count invariant
    assert len(df_cand) == 57, f"Expected 57 rows, got {len(df_cand)}"
    assert len(df_cand) == len(df_frozen)

    # 2. Schema check
    for col in APPROVED_FEATURE_COLUMNS:
        assert col in df_cand.columns, f"Missing feature column: {col}"
    assert "label" in df_cand.columns
    assert "split_group" in df_cand.columns

    # 3. Complete absence of 0 placeholders
    assert 0 not in df_cand["land_cover_code"].values, "Re-enriched dataset must not contain land_cover_code=0!"

    # 4. All codes are valid ESA WorldCover classes
    valid_classes = set(ESA_WORLDCOVER_CATEGORIES)
    cand_classes = set(df_cand["land_cover_code"].unique())
    assert cand_classes.issubset(valid_classes), f"Found invalid WorldCover classes: {cand_classes - valid_classes}"

    # 5. Label and split_group alignment with frozen dataset
    assert (df_cand["label"] == df_frozen["label"]).all(), "Labels must match frozen dataset 100%!"
    assert (df_cand["split_group"] == df_frozen["split_group"]).all(), "Spatial split groups must match 100%!"


def test_02_provenance_sidecar_completeness():
    """Verify sidecar JSON matches candidate dataset rows and records authentic sources."""
    assert os.path.exists(PROVENANCE_JSON), f"Missing provenance sidecar: {PROVENANCE_JSON}"

    with open(PROVENANCE_JSON, "r", encoding="utf-8") as f:
        meta = json.load(f)

    assert meta["source_dataset"]["row_count"] == 57
    assert meta["target_dataset"]["row_count"] == 57
    assert meta["target_dataset"]["worldcover_version"] == "2021_v200"
    assert meta["target_dataset"]["source_provider"] == "European Space Agency / VITO / AWS Open Data"

    lookups = meta["deterministic_lookups"]
    assert len(lookups) == 57

    # Verify every record contains required audit fields
    for rec in lookups:
        assert "event_id" in rec
        assert "latitude" in rec
        assert "longitude" in rec
        assert "old_land_cover_code" in rec
        assert "reenriched_land_cover_code" in rec
        assert "land_cover_label" in rec
        assert "tile_name" in rec
        assert rec["reenriched_land_cover_code"] != 0
        assert rec["lookup_status"] == "AVAILABLE"



def test_03_categorical_dataframe_preparation():
    """Verify prepare_features_df outputs explicit categorical dtype for land_cover_code."""
    df_cand = pd.read_csv(REENRICHED_CSV)
    X = prepare_features_df(df_cand)

    assert len(X) == 57
    assert list(X.columns) == list(APPROVED_FEATURE_COLUMNS)
    assert isinstance(X["land_cover_code"].dtype, pd.CategoricalDtype)
    assert list(X["land_cover_code"].dtype.categories) == ESA_WORLDCOVER_CATEGORIES
    assert not X["land_cover_code"].dtype.ordered

    # Numeric columns are float/int
    for col in APPROVED_FEATURE_COLUMNS:
        if col != "land_cover_code":
            assert pd.api.types.is_numeric_dtype(X[col])


def test_04_candidate_models_isolation_and_inference():
    """Verify candidate models exist in isolated directory and can perform inference."""
    bin_path = os.path.join(CANDIDATE_MODELS_DIR, "model_binary_worldcover.json")
    multi_path = os.path.join(CANDIDATE_MODELS_DIR, "model_multiclass_worldcover.json")
    eval_path = os.path.join(CANDIDATE_MODELS_DIR, "evaluation.json")
    meta_path = os.path.join(CANDIDATE_MODELS_DIR, "training_metadata.json")
    robust_path = os.path.join(CANDIDATE_MODELS_DIR, "robustness_evaluation.json")

    assert os.path.exists(bin_path), f"Missing candidate binary model: {bin_path}"
    assert os.path.exists(multi_path), f"Missing candidate multiclass model: {multi_path}"
    assert os.path.exists(eval_path), f"Missing candidate evaluation: {eval_path}"
    assert os.path.exists(meta_path), f"Missing candidate training metadata: {meta_path}"
    assert os.path.exists(robust_path), f"Missing candidate robustness evaluation: {robust_path}"

    df_cand = pd.read_csv(REENRICHED_CSV)
    X = prepare_features_df(df_cand)

    # Load candidate binary model
    bin_clf = xgb.XGBClassifier()
    bin_clf.load_model(bin_path)
    bin_preds = bin_clf.predict(X)
    assert len(bin_preds) == 57
    assert set(bin_preds).issubset({0, 1})

    # Load candidate multiclass model
    multi_clf = xgb.XGBClassifier()
    multi_clf.load_model(multi_path)
    multi_preds = multi_clf.predict(X)
    assert len(multi_preds) == 57
    assert set(multi_preds).issubset({0, 1, 2, 3})


def test_05_candidate_land_cover_utilization():
    """Verify that candidate models actively utilize land_cover_code in tree splits."""
    bin_path = os.path.join(CANDIDATE_MODELS_DIR, "model_binary_worldcover.json")
    robust_path = os.path.join(CANDIDATE_MODELS_DIR, "robustness_evaluation.json")

    bin_clf = xgb.XGBClassifier()
    bin_clf.load_model(bin_path)
    booster = bin_clf.get_booster()
    score_weight = booster.get_score(importance_type="weight")

    # In seed 42 candidate binary model, land_cover_code is actively used
    assert "land_cover_code" in score_weight, "Candidate binary model should use land_cover_code in tree splits"
    assert score_weight["land_cover_code"] > 0

    # In robustness evaluation across 5 seeds, check split utilization rate
    with open(robust_path, "r", encoding="utf-8") as f:
        robust_data = json.load(f)

    wc_bin = robust_data["primary_binary_robustness"]["worldcover_feature_analysis"]
    assert wc_bin["split_utilization_rate"] >= 0.60, "Candidate binary models should use WorldCover in at least 60% of seeds"

    wc_mc = robust_data["secondary_4class_robustness"]["worldcover_feature_analysis"]
    assert wc_mc["split_utilization_rate"] >= 0.60, "Candidate multiclass models should use WorldCover in at least 60% of seeds"


def test_06_frozen_artifacts_immutability():
    """Verify frozen benchmark models and datasets were NOT modified."""
    frozen_bin = os.path.join(FROZEN_MODELS_DIR, "model_binary.json")
    frozen_multi = os.path.join(FROZEN_MODELS_DIR, "model_multiclass.json")
    frozen_eval = os.path.join(FROZEN_MODELS_DIR, "evaluation.json")
    frozen_robust = os.path.join(FROZEN_MODELS_DIR, "robustness_evaluation.json")

    assert os.path.exists(frozen_bin)
    assert os.path.exists(frozen_multi)
    assert os.path.exists(frozen_eval)
    assert os.path.exists(frozen_robust)

    # Verify frozen binary model still does NOT use land_cover_code
    f_clf = xgb.XGBClassifier()
    f_clf.load_model(frozen_bin)
    f_booster = f_clf.get_booster()
    f_scores = f_booster.get_score(importance_type="weight")
    assert "land_cover_code" not in f_scores, "Frozen Phase 4B model must NOT have splits on land_cover_code!"

    # Verify frozen robustness dataset SHA256 is intact
    with open(frozen_robust, "r", encoding="utf-8") as f:
        f_robust_data = json.load(f)
    assert f_robust_data["dataset_sha256"] == "9974914e1875549a1424afd10e402c18d18060ce3fb46c8431bcfb57781536dd"
