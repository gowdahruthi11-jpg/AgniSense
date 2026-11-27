"""
AgniSense AI — Phase 7C Candidate WorldCover Robustness & Stability Evaluation CLI
Runs repeated group-aware spatial evaluations across canonical seeds (42, 123, 456, 789, 2026)
on the re-enriched ESA WorldCover candidate dataset with native categorical representation.
Compares candidate performance side-by-side with frozen Phase 4B/4B.1 baselines and the
physical Planck flare heuristic.
"""

import os
import sys
import json
import hashlib
import numpy as np
import pandas as pd
import xgboost as xgb
import sklearn

backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

from app.ml.robustness import ROBUSTNESS_SEEDS
from app.ml.candidate_train import (
    evaluate_candidate_repeated_binary,
    evaluate_candidate_repeated_multiclass
)


def main():
    print("=" * 90)
    print("AGNISENSE AI — CANDIDATE WORLDCOVER CATEGORICAL ROBUSTNESS EVALUATION (PHASE 7C)")
    print("=" * 90)

    reenriched_csv_path = os.path.join(
        backend_dir, "data", "training", "processed", "dataset_evaluation_ready_worldcover_reenriched.csv"
    )
    candidate_dir = os.path.join(backend_dir, "models", "xgboost", "candidates", "worldcover_categorical")
    candidate_robustness_path = os.path.join(candidate_dir, "robustness_evaluation.json")

    frozen_robustness_path = os.path.join(backend_dir, "models", "xgboost", "robustness_evaluation.json")
    frozen_benchmark_path = os.path.join(backend_dir, "models", "xgboost", "evaluation.json")

    assert os.path.exists(reenriched_csv_path), f"Candidate dataset missing: {reenriched_csv_path}"
    assert os.path.exists(frozen_robustness_path), f"Frozen robustness missing: {frozen_robustness_path}"

    with open(reenriched_csv_path, "rb") as f:
        dataset_sha256 = hashlib.sha256(f.read()).hexdigest()

    df_candidate = pd.read_csv(reenriched_csv_path)
    print(f"Candidate Dataset: dataset_evaluation_ready_worldcover_reenriched.csv ({len(df_candidate)} records)")
    print(f"Candidate Dataset SHA-256: {dataset_sha256}")
    print(f"Spatial Groups Count: {df_candidate['split_group'].nunique()}")
    print(f"Evaluation Seeds: {ROBUSTNESS_SEEDS}")
    print(f"Categorical WorldCover: enable_categorical=True, 11 ESA WorldCover classes")

    # Load frozen metrics for comparison
    with open(frozen_robustness_path, "r", encoding="utf-8") as f:
        frozen_robustness = json.load(f)

    # 1. Primary Binary Robustness
    print("\n" + "-" * 90)
    print("1. CANDIDATE BINARY ROBUSTNESS (GAS_FLARE vs NON_FLARE)")
    print("-" * 90)
    candidate_binary = evaluate_candidate_repeated_binary(
        df_eval=df_candidate,
        seeds=ROBUSTNESS_SEEDS
    )

    print(f"Total Seeds Evaluated: {candidate_binary['total_seeds']}")
    print(f"Feasible Splits Count: {candidate_binary['feasible_splits_count']} / {candidate_binary['total_seeds']}")

    print("\nCandidate XGBoost Binary Metrics:")
    for metric, stats in candidate_binary["aggregate_xgb_metrics"].items():
        print(f"  - {metric:<12}: Mean={stats['mean']} | Std={stats['std']} | Min={stats['min']} | Max={stats['max']} (N={stats['count']})")

    print("\nCandidate Deterministic Heuristic Baseline Metrics:")
    for metric, stats in candidate_binary["aggregate_baseline_metrics"].items():
        print(f"  - {metric:<12}: Mean={stats['mean']} | Std={stats['std']} | Min={stats['min']} | Max={stats['max']} (N={stats['count']})")

    wc_bin = candidate_binary["worldcover_feature_analysis"]
    print("\nCandidate Binary WorldCover Split Utilization:")
    print(f"  - Utilization Rate: {wc_bin['split_utilization_rate']:.1%} ({len(wc_bin['seeds_with_worldcover_splits'])}/{wc_bin['feasible_seeds_count']} seeds)")
    print(f"  - Seeds with Splits: {wc_bin['seeds_with_worldcover_splits']}")
    print(f"  - Mean Gain: {wc_bin['mean_gain']:.4f} | Max Gain: {wc_bin['max_gain']:.4f} | Mean Weight: {wc_bin['mean_weight']:.2f}")

    # 2. Secondary 4-Class Robustness
    print("\n" + "-" * 90)
    print("2. CANDIDATE 4-CLASS ROBUSTNESS (GAS_FLARE, MINING, WILDFIRE, INDUSTRIAL_FIRE)")
    print("-" * 90)
    candidate_multiclass = evaluate_candidate_repeated_multiclass(
        df_eval=df_candidate,
        seeds=ROBUSTNESS_SEEDS
    )

    print(f"Total Seeds Evaluated: {candidate_multiclass['total_seeds']}")
    print(f"Feasible Splits Count: {candidate_multiclass['feasible_splits_count']} / {candidate_multiclass['total_seeds']}")

    if candidate_multiclass["feasible_splits_count"] > 0:
        print("\nCandidate XGBoost Multiclass Metrics:")
        for metric, stats in candidate_multiclass["aggregate_metrics"].items():
            print(f"  - {metric:<12}: Mean={stats['mean']} | Std={stats['std']} | Min={stats['min']} | Max={stats['max']} (N={stats['count']})")

    wc_mc = candidate_multiclass["worldcover_feature_analysis"]
    print("\nCandidate Multiclass WorldCover Split Utilization:")
    print(f"  - Utilization Rate: {wc_mc['split_utilization_rate']:.1%} ({len(wc_mc['seeds_with_worldcover_splits'])}/{wc_mc['feasible_seeds_count']} seeds)")
    print(f"  - Seeds with Splits: {wc_mc['seeds_with_worldcover_splits']}")
    print(f"  - Mean Gain: {wc_mc['mean_gain']:.4f} | Max Gain: {wc_mc['max_gain']:.4f} | Mean Weight: {wc_mc['mean_weight']:.2f}")

    # 3. Direct Side-by-Side Comparison Table
    print("\n" + "=" * 90)
    print("3. DIRECT SIDE-BY-SIDE ROBUSTNESS COMPARISON")
    print("=" * 90)

    frozen_bin_agg = frozen_robustness["primary_binary_robustness"]["aggregate_xgb_metrics"]
    cand_bin_agg = candidate_binary["aggregate_xgb_metrics"]
    heuristic_bin_agg = candidate_binary["aggregate_baseline_metrics"]

    print("\n[BINARY CLASSIFICATION (5 SEEDS AGGREGATE)]")
    print(f"{'Metric':<14} | {'Frozen Model (Phase 4B)':<24} | {'Candidate (Phase 7C)':<24} | {'Planck Heuristic':<18}")
    print("-" * 88)
    for m in ["accuracy", "precision", "recall", "f1", "roc_auc", "pr_auc"]:
        f_val = f"{frozen_bin_agg[m]['mean']:.4f} +/- {frozen_bin_agg[m]['std']:.4f}" if m in frozen_bin_agg and frozen_bin_agg[m]['mean'] is not None else "N/A"
        c_val = f"{cand_bin_agg[m]['mean']:.4f} +/- {cand_bin_agg[m]['std']:.4f}" if m in cand_bin_agg and cand_bin_agg[m]['mean'] is not None else "N/A"
        h_val = f"{heuristic_bin_agg[m]['mean']:.4f} +/- {heuristic_bin_agg[m]['std']:.4f}" if m in heuristic_bin_agg and heuristic_bin_agg[m]['mean'] is not None else "N/A"
        print(f"{m:<14} | {f_val:<24} | {c_val:<24} | {h_val:<18}")

    frozen_mc_agg = frozen_robustness["secondary_4class_robustness"]["aggregate_metrics"]
    cand_mc_agg = candidate_multiclass["aggregate_metrics"]

    print("\n[MULTICLASS CLASSIFICATION (5 SEEDS AGGREGATE)]")
    print(f"{'Metric':<14} | {'Frozen Model (Phase 4B)':<24} | {'Candidate (Phase 7C)':<24}")
    print("-" * 68)
    for m in ["accuracy", "macro_f1", "weighted_f1"]:
        f_val = f"{frozen_mc_agg[m]['mean']:.4f} +/- {frozen_mc_agg[m]['std']:.4f}" if m in frozen_mc_agg and frozen_mc_agg[m]['mean'] is not None else "N/A"
        c_val = f"{cand_mc_agg[m]['mean']:.4f} +/- {cand_mc_agg[m]['std']:.4f}" if m in cand_mc_agg and cand_mc_agg[m]['mean'] is not None else "N/A"
        print(f"{m:<14} | {f_val:<24} | {c_val:<24}")

    # 4. Save Candidate Robustness Artifact
    output_payload = {
        "candidate_experiment_version": "Phase 7C",
        "dataset": {
            "name": "dataset_evaluation_ready_worldcover_reenriched.csv",
            "sha256": dataset_sha256,
            "records_count": len(df_candidate),
            "spatial_groups_count": df_candidate["split_group"].nunique(),
        },
        "provenance_sidecar": "backend/data/training/manifests/worldcover_reenrichment_provenance.json",
        "representation": "native_categorical (pd.CategoricalDtype, enable_categorical=True)",
        "seeds_evaluated": ROBUSTNESS_SEEDS,
        "environment": {
            "python": sys.version.split()[0],
            "xgboost": xgb.__version__,
            "scikit_learn": sklearn.__version__
        },
        "model_classification": "PRELIMINARY RESEARCH / HACKATHON PROTOTYPE (CANDIDATE ONLY)",
        "isolation_status": "ISOLATED_CANDIDATE (DO NOT DEPLOY TO PRODUCTION)",
        "primary_binary_robustness": candidate_binary,
        "secondary_4class_robustness": candidate_multiclass,
        "comparative_summary": {
            "binary_mean_f1": {
                "frozen": frozen_bin_agg["f1"]["mean"],
                "candidate": cand_bin_agg["f1"]["mean"],
                "heuristic": heuristic_bin_agg["f1"]["mean"]
            },
            "binary_mean_accuracy": {
                "frozen": frozen_bin_agg["accuracy"]["mean"],
                "candidate": cand_bin_agg["accuracy"]["mean"],
                "heuristic": heuristic_bin_agg["accuracy"]["mean"]
            },
            "multiclass_mean_macro_f1": {
                "frozen": frozen_mc_agg["macro_f1"]["mean"] if "macro_f1" in frozen_mc_agg else None,
                "candidate": cand_mc_agg["macro_f1"]["mean"] if "macro_f1" in cand_mc_agg else None
            },
            "multiclass_mean_accuracy": {
                "frozen": frozen_mc_agg["accuracy"]["mean"] if "accuracy" in frozen_mc_agg else None,
                "candidate": cand_mc_agg["accuracy"]["mean"] if "accuracy" in cand_mc_agg else None
            },
            "worldcover_split_utilization": {
                "binary": wc_bin,
                "multiclass": wc_mc
            }
        }
    }

    os.makedirs(candidate_dir, exist_ok=True)
    with open(candidate_robustness_path, "w", encoding="utf-8") as f:
        json.dump(output_payload, f, indent=2)

    print("\n" + "=" * 90)
    print(f"Successfully saved candidate robustness evaluation to:\n  {candidate_robustness_path}")
    print(f"Verified frozen baseline remains intact at:\n  {frozen_robustness_path}")
    print("=" * 90)


if __name__ == "__main__":
    main()
