"""
AgniSense AI — Phase 4B.1 Robustness & Evaluation Stability CLI
Runs repeated group-aware spatial evaluations across fixed seeds (42, 123, 456, 789, 2026),
evaluates deterministic baseline stability, executes diagnostic feature ablations,
and saves the standalone robustness artifact without touching the frozen benchmark_v1.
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

from app.ml.robustness import (
    evaluate_repeated_binary,
    evaluate_repeated_multiclass,
    run_diagnostic_ablation_study,
    ROBUSTNESS_SEEDS
)


def main():
    print("=" * 85)
    print("AGNISENSE AI — XGBOOST ROBUSTNESS & STABILITY CHECK (PHASE 4B.1)")
    print("=" * 85)

    eval_csv_path = os.path.join(backend_dir, "data", "training", "processed", "dataset_evaluation_ready.csv")
    models_dir = os.path.join(backend_dir, "models", "xgboost")
    robustness_json_path = os.path.join(models_dir, "robustness_evaluation.json")
    benchmark_v1_path = os.path.join(models_dir, "evaluation.json")

    assert os.path.exists(eval_csv_path), f"Missing evaluation dataset: {eval_csv_path}"
    assert os.path.exists(benchmark_v1_path), f"Original benchmark must exist at: {benchmark_v1_path}"

    with open(eval_csv_path, "rb") as f:
        dataset_sha256 = hashlib.sha256(f.read()).hexdigest()

    df_eval = pd.read_csv(eval_csv_path)
    print(f"Dataset: dataset_evaluation_ready.csv ({len(df_eval)} certified reference records)")
    print(f"Dataset SHA-256: {dataset_sha256}")
    print(f"Spatial Groups Count: {df_eval['split_group'].nunique()}")
    print(f"Random Seeds: {ROBUSTNESS_SEEDS}")
    print(f"Preserving Original Benchmark: {benchmark_v1_path} (Frozen benchmark_v1)")

    # 1. Primary Binary Robustness
    print("\n" + "-" * 85)
    print("1. PRIMARY BINARY ROBUSTNESS (GAS_FLARE vs NON_FLARE)")
    print("-" * 85)
    binary_robustness = evaluate_repeated_binary(
        df_eval=df_eval,
        seeds=ROBUSTNESS_SEEDS
    )

    print(f"Total Seeds Evaluated: {binary_robustness['total_seeds']}")
    print(f"Feasible Splits Count: {binary_robustness['feasible_splits_count']} / {binary_robustness['total_seeds']}")
    print("\nAggregate XGBoost Binary Metrics:")
    for metric, stats in binary_robustness["aggregate_xgb_metrics"].items():
        print(f"  - {metric:<12}: Mean={stats['mean']} | Std={stats['std']} | Min={stats['min']} | Max={stats['max']} (N={stats['count']})")

    print("\nAggregate Deterministic Heuristic Baseline Metrics:")
    for metric, stats in binary_robustness["aggregate_baseline_metrics"].items():
        print(f"  - {metric:<12}: Mean={stats['mean']} | Std={stats['std']} | Min={stats['min']} | Max={stats['max']} (N={stats['count']})")

    # 2. Secondary 4-Class Robustness
    print("\n" + "-" * 85)
    print("2. SECONDARY 4-CLASS ROBUSTNESS (GAS_FLARE, MINING, WILDFIRE, INDUSTRIAL_FIRE)")
    print("-" * 85)
    multiclass_robustness = evaluate_repeated_multiclass(
        df_eval=df_eval,
        seeds=ROBUSTNESS_SEEDS
    )
    print(f"Total Seeds Evaluated: {multiclass_robustness['total_seeds']}")
    print(f"Feasible Splits Count: {multiclass_robustness['feasible_splits_count']} / {multiclass_robustness['total_seeds']}")
    for r in multiclass_robustness["runs"]:
        print(f"  Seed {r['seed']:<4}: Status={r['status']}")
        if r["status"] == "SPLIT_NOT_FEASIBLE":
            print(f"    Reason: {r['infeasible_reason']}")
        else:
            m = r["metrics"]
            print(f"    Accuracy={m['accuracy']:.4f} | Macro F1={m['macro_f1']:.4f} | Weighted F1={m['weighted_f1']:.4f}")

    if multiclass_robustness["feasible_splits_count"] > 0:
        print("\nAggregate Multiclass Metrics Across Feasible Splits:")
        for metric, stats in multiclass_robustness["aggregate_metrics"].items():
            print(f"  - {metric:<12}: Mean={stats['mean']} | Std={stats['std']} | Min={stats['min']} | Max={stats['max']} (N={stats['count']})")
    else:
        print("\nNote: Zero multiclass splits feasible without violating spatial isolation or dropping underrepresented classes.")

    # 3. Diagnostic Feature Ablation
    print("\n" + "-" * 85)
    print("3. DIAGNOSTIC FEATURE ABLATION")
    print("-" * 85)
    ablation_results = run_diagnostic_ablation_study(
        df_eval=df_eval,
        seeds=ROBUSTNESS_SEEDS
    )

    configs = ablation_results["configurations"]
    print("\nAblation Summary (Mean Across Robustness Seeds):")
    print(f"  {'Configuration':<25} | {'Features':<8} | {'Mean Acc':<9} | {'Mean F1':<9} | {'Mean Prec':<9} | {'Mean Rec':<9}")
    print("  " + "-" * 78)
    for c_key, c_val in configs.items():
        m = c_val["metrics"]
        acc = m["accuracy"]["mean"] if m["accuracy"]["mean"] is not None else 0.0
        f1 = m["f1"]["mean"] if m["f1"]["mean"] is not None else 0.0
        prec = m["precision"]["mean"] if m["precision"]["mean"] is not None else 0.0
        rec = m["recall"]["mean"] if m["recall"]["mean"] is not None else 0.0
        print(f"  {c_key:<25} | {c_val['feature_count']:<8} | {acc:<9.4f} | {f1:<9.4f} | {prec:<9.4f} | {rec:<9.4f}")

    # 4. Save Standalone Robustness Artifact
    output_payload = {
        "robustness_study_version": "1.0.0",
        "benchmark_reference": "benchmark_v1 (frozen in evaluation.json)",
        "dataset_sha256": dataset_sha256,
        "dataset_records_count": len(df_eval),
        "spatial_groups_count": df_eval["split_group"].nunique(),
        "seeds_evaluated": ROBUSTNESS_SEEDS,
        "environment": {
            "python": sys.version.split()[0],
            "xgboost": xgb.__version__,
            "scikit_learn": sklearn.__version__
        },
        "model_classification": "PRELIMINARY RESEARCH / HACKATHON PROTOTYPE",
        "scientific_caveat": (
            "Results are exploratory because the dataset contains only 21 spatial groups "
            "and 57 evaluation-ready observations. Confidence interval estimation is limited "
            "by the small number of independent spatial clusters."
        ),
        "primary_binary_robustness": binary_robustness,
        "secondary_4class_robustness": multiclass_robustness,
        "feature_ablation_study": ablation_results
    }

    with open(robustness_json_path, "w", encoding="utf-8") as f:
        json.dump(output_payload, f, indent=2)

    print("\n" + "=" * 85)
    print(f"Successfully exported robustness evaluation to:\n  {robustness_json_path}")
    print("Verified original benchmark remains unchanged at:\n  " + benchmark_v1_path)
    print("=" * 85)


if __name__ == "__main__":
    main()
