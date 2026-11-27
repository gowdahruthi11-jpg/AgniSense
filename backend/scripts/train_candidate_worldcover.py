"""
AgniSense AI — Train Candidate XGBoost Models with Categorical WorldCover (Phase 7C)
Executes primary binary and secondary multiclass candidate training on seed 42
using dataset_evaluation_ready_worldcover_reenriched.csv.
Saves candidate artifacts strictly into backend/models/xgboost/candidates/worldcover_categorical/
without touching frozen Phase 4B artifacts.
"""

import os
import sys
import json
import hashlib
import pandas as pd
import xgboost as xgb
import sklearn

backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

from app.ml.candidate_train import (
    run_candidate_binary_experiment,
    run_candidate_multiclass_experiment
)


def main():
    print("=" * 85)
    print("AGNISENSE AI — PHASE 7C CANDIDATE EXPERIMENT TRAINING (SEED 42)")
    print("=" * 85)

    data_path = os.path.join(backend_dir, "data", "training", "processed", "dataset_evaluation_ready_worldcover_reenriched.csv")
    output_dir = os.path.join(backend_dir, "models", "xgboost", "candidates", "worldcover_categorical")
    os.makedirs(output_dir, exist_ok=True)

    with open(data_path, "rb") as f:
        data_sha256 = hashlib.sha256(f.read()).hexdigest()

    df_eval = pd.read_csv(data_path)
    print(f"Dataset: dataset_evaluation_ready_worldcover_reenriched.csv ({len(df_eval)} rows)")
    print(f"Dataset SHA-256: {data_sha256}")
    print(f"Environment: Python {sys.version.split()[0]} | XGBoost {xgb.__version__} | scikit-learn {sklearn.__version__}")
    print(f"Output Directory: {output_dir}")

    seed = 42

    # 1. Run Binary Candidate Experiment
    print("\n--- Running Candidate Binary Flare Experiment ---")
    binary_res = run_candidate_binary_experiment(
        df_eval=df_eval,
        output_dir=output_dir,
        seed=seed
    )

    # 2. Run Multiclass Candidate Experiment
    print("\n--- Running Candidate 4-Class Experiment ---")
    multiclass_res = run_candidate_multiclass_experiment(
        df_eval=df_eval,
        output_dir=output_dir,
        seed=seed
    )

    # 3. Save Candidate Evaluation & Metadata
    eval_path = os.path.join(output_dir, "evaluation.json")
    meta_path = os.path.join(output_dir, "training_metadata.json")

    eval_data = {
        "candidate_experiment": "Phase 7C WorldCover Categorical Candidate",
        "dataset_name": "dataset_evaluation_ready_worldcover_reenriched.csv",
        "dataset_sha256": data_sha256,
        "seed": seed,
        "environment": {
            "python": sys.version.split()[0],
            "xgboost": xgb.__version__,
            "scikit_learn": sklearn.__version__
        },
        "binary_candidate": binary_res,
        "multiclass_candidate": multiclass_res
    }

    metadata = {
        "candidate_version": "candidate_worldcover_categorical_v1",
        "timestamp": "2026-09-12T15:00:00Z",
        "dataset_records": len(df_eval),
        "categorical_feature": "land_cover_code",
        "categorical_encoding": "pandas.CategoricalDtype(unordered) + enable_categorical=True",
        "binary_model_artifact": os.path.join(output_dir, "model_binary_worldcover.json"),
        "multiclass_model_artifact": os.path.join(output_dir, "model_multiclass_worldcover.json"),
        "binary_hyperparameters": binary_res["hyperparameters"],
        "multiclass_hyperparameters": multiclass_res["hyperparameters"],
        "worldcover_feature_usage": {
            "binary_used": binary_res["worldcover_used_in_splits"],
            "multiclass_used": multiclass_res["worldcover_used_in_splits"]
        }
    }

    with open(eval_path, "w", encoding="utf-8") as f:
        json.dump(eval_data, f, indent=2)

    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=2)

    print(f"\nSaved candidate evaluation to: {eval_path}")
    print(f"Saved candidate metadata to: {meta_path}")

    # Output Summary
    print("\n" + "=" * 85)
    print("CANDIDATE SEED 42 METRICS SUMMARY:")
    print("=" * 85)
    print("BINARY EXPERIMENT:")
    print(f"  - Candidate XGBoost F1 : {binary_res['xgboost_metrics']['f1']:.4f}")
    print(f"  - Accuracy             : {binary_res['xgboost_metrics']['accuracy']:.4f}")
    print(f"  - Precision            : {binary_res['xgboost_metrics']['precision']:.4f}")
    print(f"  - Recall               : {binary_res['xgboost_metrics']['recall']:.4f}")
    print(f"  - ROC-AUC              : {binary_res['xgboost_metrics']['roc_auc']:.4f}")
    print(f"  - PR-AUC               : {binary_res['xgboost_metrics']['pr_auc']:.4f}")
    print(f"  - Heuristic F1         : {binary_res['baseline_metrics']['f1']:.4f}")
    print(f"  - Land Cover Used?     : {binary_res['worldcover_used_in_splits']}")
    print("\nMULTICLASS EXPERIMENT:")
    print(f"  - Candidate Accuracy   : {multiclass_res['xgboost_metrics']['accuracy']:.4f}")
    print(f"  - Macro F1             : {multiclass_res['xgboost_metrics']['macro_f1']:.4f}")
    print(f"  - Weighted F1          : {multiclass_res['xgboost_metrics']['weighted_f1']:.4f}")
    print(f"  - Land Cover Used?     : {multiclass_res['worldcover_used_in_splits']}")


if __name__ == "__main__":
    main()
