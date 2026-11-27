"""
Phase 4B.1 Unit & Regression Tests: XGBoost Robustness, Stability & Feature Ablation.
"""

import os
import json
import pytest
import numpy as np
import pandas as pd

from app.ml.robustness import (
    compute_summary_stats,
    evaluate_repeated_binary,
    evaluate_repeated_multiclass,
    run_diagnostic_ablation_study,
    ROBUSTNESS_SEEDS,
    FIRMS_CORE_FEATURES,
    CONTEXT_FEATURES
)
from app.ml.splits import GroupedSpatialSplitter
from app.ml.model import APPROVED_FEATURE_COLUMNS


def test_summary_stats_computation():
    """Verify compute_summary_stats behaves correctly for empty, single, and multiple inputs."""
    # Empty
    empty_stats = compute_summary_stats([])
    assert empty_stats["count"] == 0
    assert empty_stats["mean"] is None

    # Single value
    single_stats = compute_summary_stats([0.85])
    assert single_stats["count"] == 1
    assert single_stats["mean"] == 0.85
    assert single_stats["std"] == 0.0

    # Multiple values
    multi_stats = compute_summary_stats([0.80, 0.90, 1.00])
    assert multi_stats["count"] == 3
    assert multi_stats["mean"] == 0.90
    assert multi_stats["min"] == 0.80
    assert multi_stats["max"] == 1.00
    assert round(multi_stats["std"], 2) == 0.10


def test_repeated_split_determinism_and_disjointness():
    """Verify that GroupedSpatialSplitter is deterministic per seed and guarantees disjoint groups."""
    backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    eval_csv_path = os.path.join(backend_dir, "data", "training", "processed", "dataset_evaluation_ready.csv")
    df_eval = pd.read_csv(eval_csv_path)

    for seed in ROBUSTNESS_SEEDS:
        splitter = GroupedSpatialSplitter(train_ratio=0.70, val_ratio=0.15, seed=seed)
        train_df, val_df, test_df, meta = splitter.split_dataframe(df_eval, group_col="split_group")

        train_groups = set(meta["train_groups"])
        val_groups = set(meta["val_groups"])
        test_groups = set(meta["test_groups"])

        # Disjointness check
        assert len(train_groups.intersection(val_groups)) == 0
        assert len(train_groups.intersection(test_groups)) == 0
        assert len(val_groups.intersection(test_groups)) == 0

        # Determinism check
        train_df2, val_df2, test_df2, meta2 = splitter.split_dataframe(df_eval, group_col="split_group")
        assert meta["train_groups"] == meta2["train_groups"]
        assert meta["test_groups"] == meta2["test_groups"]


def test_infeasible_split_handling():
    """Verify that evaluate_repeated_multiclass gracefully marks infeasible splits instead of crashing or fabricating."""
    # Create artificial dataset where one class exists in only ONE single spatial group
    df_mock = pd.DataFrame({
        "label": ["GAS_FLARE", "GAS_FLARE", "MINING", "MINING", "RARE_CLASS"],
        "split_group": ["GRP_A", "GRP_B", "GRP_C", "GRP_D", "GRP_E"]
    })
    for col in APPROVED_FEATURE_COLUMNS:
        df_mock[col] = 1.0

    result = evaluate_repeated_multiclass(
        df_eval=df_mock,
        seeds=[42],
        class_names=["GAS_FLARE", "MINING", "RARE_CLASS"]
    )

    assert result["total_seeds"] == 1
    # RARE_CLASS only has 1 group, so it cannot be in both train and test partitions
    assert result["feasible_splits_count"] == 0
    assert result["runs"][0]["status"] == "SPLIT_NOT_FEASIBLE"
    assert "Missing class support" in result["runs"][0]["infeasible_reason"]


def test_feature_ablation_subsets_integrity():
    """Verify feature ablation subsets are non-empty and strictly subsets of APPROVED_FEATURE_COLUMNS."""
    assert len(FIRMS_CORE_FEATURES) == 6
    assert len(CONTEXT_FEATURES) == 7
    assert set(FIRMS_CORE_FEATURES).issubset(set(APPROVED_FEATURE_COLUMNS))
    assert set(CONTEXT_FEATURES).issubset(set(APPROVED_FEATURE_COLUMNS))
    # Disjoint subsets
    assert len(set(FIRMS_CORE_FEATURES).intersection(set(CONTEXT_FEATURES))) == 0


def test_robustness_artifact_schema_and_benchmark_preservation():
    """Verify robustness_evaluation.json exists, is valid JSON, and benchmark_v1 is preserved."""
    backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    models_dir = os.path.join(backend_dir, "models", "xgboost")
    robustness_path = os.path.join(models_dir, "robustness_evaluation.json")
    benchmark_path = os.path.join(models_dir, "evaluation.json")

    assert os.path.exists(robustness_path), f"Missing: {robustness_path}"
    assert os.path.exists(benchmark_path), f"Missing: {benchmark_path}"

    with open(robustness_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    assert "robustness_study_version" in data
    assert "benchmark_reference" in data
    assert "primary_binary_robustness" in data
    assert "secondary_4class_robustness" in data
    assert "feature_ablation_study" in data
    assert data["model_classification"] == "PRELIMINARY RESEARCH / HACKATHON PROTOTYPE"

    # Verify original benchmark remains frozen with seed 42 and binary/multiclass experiments
    with open(benchmark_path, "r", encoding="utf-8") as f:
        bench_data = json.load(f)

    assert bench_data["seed"] == 42
    assert "primary_binary_experiment" in bench_data
    assert "secondary_multiclass_experiment" in bench_data
