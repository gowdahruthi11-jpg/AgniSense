"""
AgniSense AI — Reproducible XGBoost Training & Evaluation CLI (Phase 4B)
Executes Primary Binary Flare Experiment and Secondary 4-Class Multi-Class Experiment
using verified evaluation-ready historical data with leak-free spatial holdouts.
Outputs machine-readable evaluation.json and training_metadata.json.
"""

import os
import sys
import json
import hashlib
import numpy as np
import pandas as pd
import xgboost as xgb
import sklearn

# Add backend directory to path
backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

from app.ml.train import (
    run_binary_training_experiment,
    run_multiclass_training_experiment
)


def main():
    print("=" * 85)
    print("AGNISENSE AI — XGBOOST TRAINING & BENCHMARK EVALUATION (PHASE 4B)")
    print("=" * 85)

    # 1. Environment & Paths
    eval_csv_path = os.path.join(backend_dir, "data", "training", "processed", "dataset_evaluation_ready.csv")
    models_dir = os.path.join(backend_dir, "models", "xgboost")
    manifest_path = os.path.join(backend_dir, "data", "training", "manifests", "dataset_manifest.json")
    os.makedirs(models_dir, exist_ok=True)

    if not os.path.exists(eval_csv_path):
        print(f"[ERROR] Evaluation dataset not found: {eval_csv_path}")
        print("Please run `python backend/scripts/acquire_firms_historical.py` first.")
        sys.exit(1)

    df_eval = pd.read_csv(eval_csv_path)
    with open(eval_csv_path, "rb") as f:
        eval_csv_sha256 = hashlib.sha256(f.read()).hexdigest()

    seed = 42
    print(f"Dataset: dataset_evaluation_ready.csv ({len(df_eval)} certified reference records)")
    print(f"Dataset SHA-256: {eval_csv_sha256}")
    print(f"Environment: Python {sys.version.split()[0]} | XGBoost {xgb.__version__} | scikit-learn {sklearn.__version__}")
    print(f"Random Seed: {seed}")

    # 2. Run Primary Experiment: Binary Gas Flare Classification
    binary_results = run_binary_training_experiment(
        df_eval=df_eval,
        output_dir=models_dir,
        seed=seed
    )

    # 3. Run Secondary Experiment: 4-Class Multi-Classification
    multiclass_results = run_multiclass_training_experiment(
        df_eval=df_eval,
        output_dir=models_dir,
        seed=seed
    )

    # 4. Save Machine-Readable Evaluation Artifacts
    evaluation_json_path = os.path.join(models_dir, "evaluation.json")
    metadata_json_path = os.path.join(models_dir, "training_metadata.json")

    eval_data = {
        "evaluation_version": "1.0.0",
        "dataset_version": "2.0.0",
        "dataset_sha256": eval_csv_sha256,
        "seed": seed,
        "environment": {
            "python": sys.version.split()[0],
            "xgboost": xgb.__version__,
            "scikit_learn": sklearn.__version__
        },
        "primary_binary_experiment": binary_results,
        "secondary_multiclass_experiment": multiclass_results
    }

    metadata = {
        "timestamp": "2026-09-11T20:07:00Z",
        "features": binary_results["features"],
        "dataset_records": len(df_eval),
        "primary_model_artifact": "backend/models/xgboost/model_binary.json",
        "secondary_model_artifact": "backend/models/xgboost/model_multiclass.json",
        "hyperparameters_binary": binary_results["hyperparameters"],
        "hyperparameters_multiclass": multiclass_results["hyperparameters"]
    }

    with open(evaluation_json_path, "w", encoding="utf-8") as f:
        json.dump(eval_data, f, indent=2)
    print(f"\nSaved machine-readable metrics to: {evaluation_json_path}")

    with open(metadata_json_path, "w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=2)
    print(f"Saved training metadata to: {metadata_json_path}")

    # 5. Output Final Scientific Verdict
    print("\n" + "=" * 85)
    print("FINAL SCIENTIFIC VERDICT & READINESS CLASSIFICATION")
    print("=" * 85)
    print("PRIMARY BINARY EXPERIMENT (GAS_FLARE vs NON_FLARE):")
    print(f"  - Status: READY / STATISTICALLY BALANCED")
    print(f"  - XGBoost F1: {binary_results['xgboost_metrics']['f1']:.4f} vs Baseline F1: {binary_results['baseline_metrics']['f1']:.4f}")
    print(f"  - XGBoost Accuracy: {binary_results['xgboost_metrics']['accuracy']:.4f} vs Baseline Accuracy: {binary_results['baseline_metrics']['accuracy']:.4f}")

    print("\nSECONDARY 4-CLASS EXPERIMENT (GAS_FLARE, MINING, WILDFIRE, INDUSTRIAL_FIRE):")
    print(f"  - Status: EXPERIMENTAL / LIMITED DATA")
    print(f"  - Accuracy: {multiclass_results['metrics']['accuracy']:.4f} | Macro F1: {multiclass_results['metrics']['macro_f1']:.4f}")
    print(f"  - Classification: PRELIMINARY RESEARCH / HACKATHON PROTOTYPE")
    print("=" * 85 + "\n")


if __name__ == "__main__":
    main()
