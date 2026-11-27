"""
AgniSense AI — Phase 4C TreeSHAP Explainability CLI
Generates global and local TreeSHAP explanations for Phase 4B XGBoost models,
validates strict mathematical additivity, and exports structured JSON artifacts.
Explains MODEL CLASSIFICATION (not the deterministic 0-100 risk score).
"""

import os
import sys
import json
import hashlib
import numpy as np
import pandas as pd
import shap
import xgboost as xgb

# Add backend directory to path
backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

from app.ml.shap_explainer import (
    AgniSenseSHAPExplainer,
    extract_representative_explanations,
    MULTICLASS_ORDER
)
from app.ml.model import APPROVED_FEATURE_COLUMNS


def main():
    print("=" * 85)
    print("AGNISENSE AI — TREESHAP EXPLAINABILITY FOR XGBOOST (PHASE 4C)")
    print("=" * 85)

    eval_csv_path = os.path.join(backend_dir, "data", "training", "processed", "dataset_evaluation_ready.csv")
    models_dir = os.path.join(backend_dir, "models", "xgboost")
    binary_model_path = os.path.join(models_dir, "model_binary.json")
    multiclass_model_path = os.path.join(models_dir, "model_multiclass.json")
    shap_out_dir = os.path.join(models_dir, "shap")
    os.makedirs(shap_out_dir, exist_ok=True)

    assert os.path.exists(eval_csv_path), f"Missing dataset: {eval_csv_path}"
    assert os.path.exists(binary_model_path), f"Missing binary model: {binary_model_path}"
    assert os.path.exists(multiclass_model_path), f"Missing multiclass model: {multiclass_model_path}"

    with open(eval_csv_path, "rb") as f:
        dataset_sha256 = hashlib.sha256(f.read()).hexdigest()

    df_eval = pd.read_csv(eval_csv_path)

    print(f"Environment: Python {sys.version.split()[0]} | XGBoost {xgb.__version__} | SHAP {shap.__version__}")
    print(f"Evaluation Dataset: dataset_evaluation_ready.csv ({len(df_eval)} certified reference records)")
    print(f"Dataset SHA-256: {dataset_sha256}")
    print(f"Feature Count: {len(APPROVED_FEATURE_COLUMNS)} approved features")

    # 1. Initialize Explainers
    print("\nInitializing TreeSHAP Explainers on Phase 4B model artifacts...")
    binary_explainer = AgniSenseSHAPExplainer(
        model_path=binary_model_path,
        experiment_type="binary",
        class_names=["NON_FLARE", "GAS_FLARE"],
        model_version="1.0.0",
        dataset_version="2.0.0"
    )

    multiclass_explainer = AgniSenseSHAPExplainer(
        model_path=multiclass_model_path,
        experiment_type="multiclass",
        class_names=MULTICLASS_ORDER,
        model_version="1.0.0",
        dataset_version="2.0.0"
    )

    # 2. Additivity Sanity Check on Entire Dataset
    print("\nRunning mathematical additivity sanity checks across all 57 observations...")
    bin_exp = binary_explainer.explain_dataset(df_eval, tolerance=1e-4)
    print(f"  Binary TreeExplainer Max Additivity Discrepancy: {bin_exp['max_additivity_discrepancy']:.8e} (PASSED)")

    mc_exp = multiclass_explainer.explain_dataset(df_eval, tolerance=1e-4)
    print(f"  Multiclass TreeExplainer Max Additivity Discrepancy: {mc_exp['max_additivity_discrepancy']:.8e} (PASSED)")

    # 3. Compute Global Feature Importance
    print("\nComputing Binary Global Feature Importance (mean absolute SHAP)...")
    bin_global = binary_explainer.calculate_global_importance(df_eval)
    bin_global["dataset_sha256"] = dataset_sha256
    bin_global["shap_version"] = shap.__version__
    bin_global["xgboost_version"] = xgb.__version__

    print(f"  {'Rank':<5} | {'Feature':<25} | {'Mean Absolute SHAP':<20}")
    print("  " + "-" * 55)
    for item in bin_global["ranked_features"][:10]:
        print(f"  {item['rank']:<5} | {item['feature']:<25} | {item['mean_abs_shap']:<20.5f}")

    print("\nComputing Multiclass Global Feature Importance (mean absolute SHAP)...")
    mc_global = multiclass_explainer.calculate_global_importance(df_eval)
    mc_global["dataset_sha256"] = dataset_sha256
    mc_global["shap_version"] = shap.__version__
    mc_global["xgboost_version"] = xgb.__version__

    print(f"  {'Rank':<5} | {'Feature':<25} | {'Mean Absolute SHAP':<20}")
    print("  " + "-" * 55)
    for item in mc_global["overall_ranked_features"][:10]:
        print(f"  {item['rank']:<5} | {item['feature']:<25} | {item['mean_abs_shap']:<20.5f}")

    # 4. Extract Representative Case Studies
    print("\nExtracting representative case studies (TP, FN, TN, Mining, Wildfire, Industrial)...")
    representative = extract_representative_explanations(
        df_eval=df_eval,
        binary_explainer=binary_explainer,
        multiclass_explainer=multiclass_explainer
    )
    representative["dataset_sha256"] = dataset_sha256
    representative["shap_version"] = shap.__version__

    for case_key, case_data in representative["cases"].items():
        if "predicted_class" in case_data:
            print(f"  Case: {case_key}")
            print(f"    Event ID: {case_data['event_id']}")
            print(f"    Predicted: {case_data['predicted_class']} (p={case_data['predicted_probability']:.4f})")
            top_feats = [f"{item['feature']} ({item['shap_value']:+.3f})" for item in case_data.get("top_positive_features", [])[:3]]
            print(f"    Top Positive: {', '.join(top_feats)}")

    # 5. Export Artifacts
    bin_out_path = os.path.join(shap_out_dir, "binary_global_importance.json")
    mc_out_path = os.path.join(shap_out_dir, "multiclass_global_importance.json")
    rep_out_path = os.path.join(shap_out_dir, "representative_explanations.json")

    with open(bin_out_path, "w", encoding="utf-8") as f:
        json.dump(bin_global, f, indent=2)
    with open(mc_out_path, "w", encoding="utf-8") as f:
        json.dump(mc_global, f, indent=2)
    with open(rep_out_path, "w", encoding="utf-8") as f:
        json.dump(representative, f, indent=2)

    print("\n" + "=" * 85)
    print("Successfully exported SHAP explainability artifacts:")
    print(f"  - Binary Global:     {bin_out_path}")
    print(f"  - Multiclass Global: {mc_out_path}")
    print(f"  - Representative:    {rep_out_path}")
    print("=" * 85)


if __name__ == "__main__":
    main()
