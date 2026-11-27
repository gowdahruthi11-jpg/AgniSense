"""
Phase 4C Unit & Regression Tests: TreeSHAP Explainability, Additivity Checks & Local/Global Attribution.
"""

import os
import json
import pytest
import numpy as np
import pandas as pd

from app.ml.shap_explainer import (
    AgniSenseSHAPExplainer,
    SHAPAdditivityError,
    extract_representative_explanations,
    MULTICLASS_ORDER
)
from app.ml.model import APPROVED_FEATURE_COLUMNS


@pytest.fixture
def test_paths():
    backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    models_dir = os.path.join(backend_dir, "models", "xgboost")
    eval_csv = os.path.join(backend_dir, "data", "training", "processed", "dataset_evaluation_ready.csv")
    binary_model = os.path.join(models_dir, "model_binary.json")
    mc_model = os.path.join(models_dir, "model_multiclass.json")
    return {
        "eval_csv": eval_csv,
        "binary_model": binary_model,
        "mc_model": mc_model,
        "shap_dir": os.path.join(models_dir, "shap")
    }


def test_explainer_initialization_and_feature_order(test_paths):
    """Verify AgniSenseSHAPExplainer initializes cleanly with exact 15 approved features."""
    explainer = AgniSenseSHAPExplainer(
        model_path=test_paths["binary_model"],
        experiment_type="binary"
    )
    assert len(explainer.feature_names) == 15
    assert explainer.feature_names == list(APPROVED_FEATURE_COLUMNS)
    assert explainer.experiment_type == "binary"


def test_binary_shap_dimensions_and_additivity(test_paths):
    """Verify binary SHAP values have shape (N, 15) and satisfy exact mathematical additivity."""
    df = pd.read_csv(test_paths["eval_csv"])
    explainer = AgniSenseSHAPExplainer(
        model_path=test_paths["binary_model"],
        experiment_type="binary"
    )

    res = explainer.explain_dataset(df, tolerance=1e-4)

    assert "shap_values" in res
    assert res["shap_values"].shape == (len(df), 15)
    assert res["max_additivity_discrepancy"] < 1e-4


def test_multiclass_shap_dimensions_class_order_and_additivity(test_paths):
    """Verify multiclass SHAP values have shape (N, 15, 4) and satisfy exact additivity."""
    df = pd.read_csv(test_paths["eval_csv"])
    explainer = AgniSenseSHAPExplainer(
        model_path=test_paths["mc_model"],
        experiment_type="multiclass",
        class_names=MULTICLASS_ORDER
    )

    assert explainer.class_names == ["GAS_FLARE", "MINING", "WILDFIRE", "INDUSTRIAL_FIRE"]

    res = explainer.explain_dataset(df, tolerance=1e-4)

    assert "shap_values" in res
    assert res["shap_values"].shape == (len(df), 15, 4)
    assert res["max_additivity_discrepancy"] < 1e-4


def test_additivity_sanity_check_fails_on_violation(test_paths):
    """Verify that explain_dataset raises SHAPAdditivityError if tolerance is violated."""
    df = pd.read_csv(test_paths["eval_csv"])
    explainer = AgniSenseSHAPExplainer(
        model_path=test_paths["binary_model"],
        experiment_type="binary"
    )

    # An unrealistically tight tolerance of 1e-12 should fail on floating point noise
    with pytest.raises(SHAPAdditivityError, match="SHAP additivity violated"):
        explainer.explain_dataset(df, tolerance=1e-12)


def test_local_explanation_structure(test_paths):
    """Verify generate_local_explanation produces structured dictionary with correct keys."""
    df = pd.read_csv(test_paths["eval_csv"])
    row = df.iloc[0]

    explainer = AgniSenseSHAPExplainer(
        model_path=test_paths["binary_model"],
        experiment_type="binary"
    )

    local_exp = explainer.generate_local_explanation(
        row=row,
        event_id=str(row["event_id"])
    )

    assert local_exp["event_id"] == str(row["event_id"])
    assert local_exp["model_type"] == "binary_xgboost"
    assert "predicted_class" in local_exp
    assert "predicted_probability" in local_exp
    assert "base_value" in local_exp
    assert "shap_values" in local_exp
    assert len(local_exp["shap_values"]) == 15
    assert len(local_exp["absolute_shap_rank"]) == 15
    assert local_exp["additivity_verified"] is True
    assert "XGBoost Classification Contribution" in local_exp["explanation_scope"]


def test_missing_values_native_handling(test_paths):
    """Verify explainer processes NaNs in bright_t31 and bright_differential without error."""
    df = pd.read_csv(test_paths["eval_csv"]).copy()

    # Explicitly insert NaNs
    df.loc[0, "bright_t31"] = np.nan
    df.loc[0, "bright_differential"] = np.nan

    explainer = AgniSenseSHAPExplainer(
        model_path=test_paths["binary_model"],
        experiment_type="binary"
    )

    local_exp = explainer.generate_local_explanation(
        row=df.iloc[0],
        event_id=str(df.iloc[0]["event_id"])
    )

    assert local_exp["feature_values"]["bright_t31"] is None
    assert local_exp["feature_values"]["bright_differential"] is None
    assert isinstance(local_exp["shap_values"]["bright_t31"], float)


def test_global_importance_ranking(test_paths):
    """Verify calculate_global_importance ranks all 15 features in descending order of mean absolute SHAP."""
    df = pd.read_csv(test_paths["eval_csv"])
    explainer = AgniSenseSHAPExplainer(
        model_path=test_paths["binary_model"],
        experiment_type="binary"
    )

    global_res = explainer.calculate_global_importance(df)

    ranked = global_res["ranked_features"]
    assert len(ranked) == 15

    # Check strictly non-increasing order of mean_abs_shap
    for i in range(len(ranked) - 1):
        assert ranked[i]["mean_abs_shap"] >= ranked[i + 1]["mean_abs_shap"]
        assert ranked[i]["rank"] == i + 1


def test_representative_cases_extraction(test_paths):
    """Verify extract_representative_explanations extracts valid case studies without manufactured data."""
    df = pd.read_csv(test_paths["eval_csv"])
    bin_exp = AgniSenseSHAPExplainer(model_path=test_paths["binary_model"], experiment_type="binary")
    mc_exp = AgniSenseSHAPExplainer(model_path=test_paths["mc_model"], experiment_type="multiclass")

    rep_cases = extract_representative_explanations(
        df_eval=df,
        binary_explainer=bin_exp,
        multiclass_explainer=mc_exp
    )

    cases = rep_cases["cases"]
    assert "1_correct_gas_flare" in cases
    assert "2_incorrect_gas_flare_false_negative" in cases
    assert "3_correct_non_flare" in cases
    assert "representative_mining" in cases
    assert "representative_wildfire" in cases
    assert "representative_industrial_fire" in cases

    # Check true positive flare exists and was explained
    assert cases["1_correct_gas_flare"]["predicted_class"] == "GAS_FLARE"
    # Check false negative flare exists and was misclassified as NON_FLARE
    assert cases["2_incorrect_gas_flare_false_negative"]["predicted_class"] == "NON_FLARE"


def test_saved_json_artifacts_integrity(test_paths):
    """Verify saved SHAP artifacts in backend/models/xgboost/shap/ are valid JSON with expected keys."""
    shap_dir = test_paths["shap_dir"]
    bin_file = os.path.join(shap_dir, "binary_global_importance.json")
    mc_file = os.path.join(shap_dir, "multiclass_global_importance.json")
    rep_file = os.path.join(shap_dir, "representative_explanations.json")

    assert os.path.exists(bin_file), f"Missing: {bin_file}"
    assert os.path.exists(mc_file), f"Missing: {mc_file}"
    assert os.path.exists(rep_file), f"Missing: {rep_file}"

    with open(bin_file, "r", encoding="utf-8") as f:
        bin_data = json.load(f)
    with open(mc_file, "r", encoding="utf-8") as f:
        mc_data = json.load(f)
    with open(rep_file, "r", encoding="utf-8") as f:
        rep_data = json.load(f)

    assert len(bin_data["ranked_features"]) == 15
    assert len(mc_data["overall_ranked_features"]) == 15
    assert "1_correct_gas_flare" in rep_data["cases"]
