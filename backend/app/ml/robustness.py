"""
AgniSense AI — Model Robustness & Evaluation Stability Engine (Phase 4B.1)
Performs repeated group-aware spatial evaluations across fixed seeds,
computes metric distributions (mean, std, min, max), evaluates physical baseline stability,
and executes diagnostic feature ablations without touching the frozen benchmark.
"""

from typing import List, Dict, Any, Optional, Tuple, Set
import numpy as np
import pandas as pd

from .model import AgniSenseXGBClassifier, APPROVED_FEATURE_COLUMNS, verify_feature_matrix_cleanliness
from .splits import GroupedSpatialSplitter
from .evaluate import (
    evaluate_binary_predictions,
    evaluate_multiclass_predictions,
    evaluate_deterministic_flare_heuristic
)

# Feature subsets for diagnostic ablation
FIRMS_CORE_FEATURES: List[str] = [
    "frp",
    "bright_ti4",
    "bright_t31",
    "bright_differential",
    "confidence_encoded",
    "daynight_encoded"
]

CONTEXT_FEATURES: List[str] = [
    "facility_distance_km",
    "is_within_facility",
    "persistence_7d",
    "persistence_30d",
    "night_ratio",
    "baseline_deviation",
    "land_cover_code"
]

ROBUSTNESS_SEEDS: List[int] = [42, 123, 456, 789, 2026]


def compute_summary_stats(values: List[float]) -> Dict[str, Any]:
    """Computes mean, standard deviation, min, and max for a list of metric values."""
    valid = [v for v in values if v is not None and not np.isnan(v)]
    if not valid:
        return {"count": 0, "mean": None, "std": None, "min": None, "max": None}
    arr = np.array(valid, dtype=float)
    return {
        "count": len(valid),
        "mean": round(float(np.mean(arr)), 4),
        "std": round(float(np.std(arr, ddof=1 if len(arr) > 1 else 0)), 4),
        "min": round(float(np.min(arr)), 4),
        "max": round(float(np.max(arr)), 4)
    }


def evaluate_repeated_binary(
    df_eval: pd.DataFrame,
    seeds: Optional[List[int]] = None,
    features: Optional[List[str]] = None,
    experiment_name: str = "primary_binary_robustness"
) -> Dict[str, Any]:
    """
    Executes repeated leak-free grouped spatial evaluations for Primary Binary (GAS_FLARE vs NON_FLARE).
    Preserves exact hyperparameters and compares against the deterministic physical heuristic.
    """
    seeds = seeds or ROBUSTNESS_SEEDS
    features = features or list(APPROVED_FEATURE_COLUMNS)

    df_bin = df_eval.copy()
    df_bin["target_binary"] = (df_bin["label"] == "GAS_FLARE").astype(int)

    runs = []
    feasible_runs = []

    for seed in seeds:
        splitter = GroupedSpatialSplitter(train_ratio=0.70, val_ratio=0.15, seed=seed)
        train_df, val_df, test_df, split_meta = splitter.split_dataframe(
            df=df_bin,
            group_col="split_group",
            label_col="target_binary"
        )

        # 1. Leakage check
        train_groups = set(split_meta["train_groups"])
        test_groups = set(split_meta["test_groups"])
        assert not (train_groups & test_groups), f"Spatial leakage detected in seed {seed}!"

        # 2. Feasibility check: both classes must exist in train and test
        y_train = train_df["target_binary"].to_numpy()
        y_test = test_df["target_binary"].to_numpy()

        train_pos = int(np.sum(y_train == 1))
        train_neg = int(np.sum(y_train == 0))
        test_pos = int(np.sum(y_test == 1))
        test_neg = int(np.sum(y_test == 0))

        run_info: Dict[str, Any] = {
            "seed": seed,
            "train_count": len(train_df),
            "val_count": len(val_df),
            "test_count": len(test_df),
            "train_groups": split_meta["train_groups"],
            "test_groups": split_meta["test_groups"],
            "support": {
                "train_pos": train_pos,
                "train_neg": train_neg,
                "test_pos": test_pos,
                "test_neg": test_neg,
                "test_total": len(test_df)
            }
        }

        if train_pos == 0 or train_neg == 0 or test_pos == 0 or test_neg == 0:
            run_info["status"] = "SPLIT_NOT_FEASIBLE"
            run_info["infeasible_reason"] = (
                f"Insufficient class balance (train pos={train_pos}, neg={train_neg}; "
                f"test pos={test_pos}, neg={test_neg})"
            )
            runs.append(run_info)
            continue

        run_info["status"] = "FEASIBLE"

        # 3. Model training with exact Phase 4B conservative hyperparameters
        scale_pos_weight = float(train_neg / max(train_pos, 1))
        clf = AgniSenseXGBClassifier(
            experiment_type="binary",
            n_estimators=60,
            max_depth=3,
            learning_rate=0.08,
            subsample=0.85,
            colsample_bytree=0.85,
            min_child_weight=2,
            scale_pos_weight=scale_pos_weight,
            feature_names=features,
            seed=seed
        )

        X_train = train_df[features]
        X_test = test_df[features]

        clf.fit(X_train, y_train)

        # 4. Predictions on held-out test partition
        test_preds = clf.predict(X_test)
        test_probs = clf.predict_proba(X_test)[:, 1]

        xgb_metrics = evaluate_binary_predictions(
            y_true=y_test,
            y_pred=test_preds,
            y_prob=test_probs,
            pos_label_name="GAS_FLARE",
            neg_label_name="NON_FLARE"
        )

        # 5. Deterministic Planck physical rule on exact same test partition
        baseline_metrics = evaluate_deterministic_flare_heuristic(
            df=test_df,
            y_true=y_test
        )

        run_info["xgb_metrics"] = xgb_metrics
        run_info["baseline_metrics"] = baseline_metrics
        runs.append(run_info)
        feasible_runs.append(run_info)

    # Aggregate metrics across feasible runs
    agg_xgb = {}
    agg_baseline = {}
    for m_key in ["accuracy", "precision", "recall", "f1", "roc_auc", "pr_auc"]:
        vals = [r["xgb_metrics"][m_key] for r in feasible_runs if m_key in r["xgb_metrics"]]
        agg_xgb[m_key] = compute_summary_stats(vals)

    for m_key in ["accuracy", "precision", "recall", "f1"]:
        vals = [r["baseline_metrics"][m_key] for r in feasible_runs if m_key in r["baseline_metrics"]]
        agg_baseline[m_key] = compute_summary_stats(vals)

    return {
        "experiment_name": experiment_name,
        "features": features,
        "total_seeds": len(seeds),
        "feasible_splits_count": len(feasible_runs),
        "runs": runs,
        "aggregate_xgb_metrics": agg_xgb,
        "aggregate_baseline_metrics": agg_baseline,
        "statistical_stability_note": (
            "Confidence interval estimation is limited by the small number of independent spatial groups (21 groups)."
        )
    }


def evaluate_repeated_multiclass(
    df_eval: pd.DataFrame,
    seeds: Optional[List[int]] = None,
    class_names: Optional[List[str]] = None
) -> Dict[str, Any]:
    """
    Executes repeated leak-free grouped spatial evaluations for Secondary 4-Class.
    Identifies if all 4 classes have support; records SPLIT_NOT_FEASIBLE if support is missing.
    """
    seeds = seeds or ROBUSTNESS_SEEDS
    class_names = class_names or ["GAS_FLARE", "MINING", "WILDFIRE", "INDUSTRIAL_FIRE"]
    label_to_idx = {c: i for i, c in enumerate(class_names)}

    df_mc = df_eval[df_eval["label"].isin(class_names)].copy()
    df_mc["target_idx"] = df_mc["label"].map(label_to_idx)

    runs = []
    feasible_runs = []

    for seed in seeds:
        splitter = GroupedSpatialSplitter(train_ratio=0.70, val_ratio=0.15, seed=seed)
        train_df, val_df, test_df, split_meta = splitter.split_dataframe(
            df=df_mc,
            group_col="split_group",
            label_col="label"
        )

        train_groups = set(split_meta["train_groups"])
        test_groups = set(split_meta["test_groups"])
        assert not (train_groups & test_groups), f"Spatial leakage detected in seed {seed}!"

        y_train = train_df["target_idx"].to_numpy()
        y_test = test_df["target_idx"].to_numpy()

        train_support = {c: int(np.sum(y_train == idx)) for idx, c in enumerate(class_names)}
        test_support = {c: int(np.sum(y_test == idx)) for idx, c in enumerate(class_names)}

        run_info: Dict[str, Any] = {
            "seed": seed,
            "train_count": len(train_df),
            "val_count": len(val_df),
            "test_count": len(test_df),
            "train_groups": split_meta["train_groups"],
            "test_groups": split_meta["test_groups"],
            "train_support": train_support,
            "test_support": test_support
        }

        # Check if every class is present in both train and test
        missing_train = [c for c, cnt in train_support.items() if cnt == 0]
        missing_test = [c for c, cnt in test_support.items() if cnt == 0]

        if missing_train or missing_test:
            run_info["status"] = "SPLIT_NOT_FEASIBLE"
            run_info["infeasible_reason"] = (
                f"Missing class support (missing in train: {missing_train}, missing in test: {missing_test}). "
                f"Cannot evaluate 4-class model without fabricating or dropping classes."
            )
            runs.append(run_info)
            continue

        run_info["status"] = "FEASIBLE"

        # Balanced weights from training partition
        classes, counts = np.unique(y_train, return_counts=True)
        class_weight_dict = {c: len(y_train) / (len(classes) * cnt) for c, cnt in zip(classes, counts)}
        sample_weights = np.array([class_weight_dict[y] for y in y_train])

        clf = AgniSenseXGBClassifier(
            experiment_type="multiclass",
            num_class=len(class_names),
            n_estimators=50,
            max_depth=3,
            learning_rate=0.08,
            subsample=0.85,
            colsample_bytree=0.85,
            min_child_weight=2,
            seed=seed
        )

        X_train = train_df[APPROVED_FEATURE_COLUMNS]
        X_test = test_df[APPROVED_FEATURE_COLUMNS]
        clf.fit(X_train, y_train, sample_weight=sample_weights)

        test_preds = clf.predict(X_test)
        mc_metrics = evaluate_multiclass_predictions(
            y_true=y_test,
            y_pred=test_preds,
            class_names=class_names
        )

        run_info["metrics"] = mc_metrics
        runs.append(run_info)
        feasible_runs.append(run_info)

    # Aggregation
    agg_metrics = {}
    if feasible_runs:
        for m_key in ["accuracy", "macro_f1", "weighted_f1"]:
            vals = [r["metrics"][m_key] for r in feasible_runs]
            agg_metrics[m_key] = compute_summary_stats(vals)
    else:
        agg_metrics = {
            "note": "Zero 4-class splits were feasible because some minor classes (e.g. WILDFIRE N=9, INDUSTRIAL_FIRE N=8) could not populate both train and test across all spatial groupings without group overlap."
        }

    return {
        "experiment_name": "secondary_4class_robustness",
        "classes": class_names,
        "total_seeds": len(seeds),
        "feasible_splits_count": len(feasible_runs),
        "runs": runs,
        "aggregate_metrics": agg_metrics
    }


def run_diagnostic_ablation_study(
    df_eval: pd.DataFrame,
    seeds: Optional[List[int]] = None
) -> Dict[str, Any]:
    """
    Executes diagnostic feature ablation across repeated seeds comparing:
      A. Full approved feature set (15 features)
      B. Core FIRMS-only features (6 features)
      C. Context features (7 features)
    """
    seeds = seeds or ROBUSTNESS_SEEDS

    print("\nExecuting Feature Ablation A: Full Approved Features (15)...")
    res_full = evaluate_repeated_binary(
        df_eval=df_eval,
        seeds=seeds,
        features=list(APPROVED_FEATURE_COLUMNS),
        experiment_name="ablation_full_approved_features"
    )

    print("Executing Feature Ablation B: Core FIRMS-only Satellite Features (6)...")
    res_firms = evaluate_repeated_binary(
        df_eval=df_eval,
        seeds=seeds,
        features=list(FIRMS_CORE_FEATURES),
        experiment_name="ablation_firms_core_only"
    )

    print("Executing Feature Ablation C: Geospatial & Temporal Context Features (7)...")
    res_context = evaluate_repeated_binary(
        df_eval=df_eval,
        seeds=seeds,
        features=list(CONTEXT_FEATURES),
        experiment_name="ablation_context_only"
    )

    return {
        "study_name": "feature_ablation_diagnostic",
        "configurations": {
            "A_full_features": {
                "feature_count": len(APPROVED_FEATURE_COLUMNS),
                "features": list(APPROVED_FEATURE_COLUMNS),
                "metrics": res_full["aggregate_xgb_metrics"]
            },
            "B_firms_core_only": {
                "feature_count": len(FIRMS_CORE_FEATURES),
                "features": list(FIRMS_CORE_FEATURES),
                "metrics": res_firms["aggregate_xgb_metrics"]
            },
            "C_context_only": {
                "feature_count": len(CONTEXT_FEATURES),
                "features": list(CONTEXT_FEATURES),
                "metrics": res_context["aggregate_xgb_metrics"]
            }
        },
        "diagnostic_interpretation": (
            "Comparing Configurations A, B, and C reveals whether model separation stems primarily from "
            "direct satellite thermal radiometry (Planck/FRP/brightness temperatures) or if geospatial facility proximity "
            "and historical persistence context provide decisive discriminative value."
        )
    }
