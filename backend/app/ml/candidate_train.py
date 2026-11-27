"""
AgniSense AI — Candidate XGBoost Training Pipeline with Categorical WorldCover (Phase 7C)
Trains isolated candidate models on the re-enriched ESA WorldCover dataset using
native XGBoost categorical handling (enable_categorical=True) without modifying
frozen Phase 4B artifacts.
"""

import os
import json
import numpy as np
import pandas as pd
import xgboost as xgb
from typing import Dict, Any, Tuple, List, Optional
from .model import APPROVED_FEATURE_COLUMNS, verify_feature_matrix_cleanliness
from .splits import GroupedSpatialSplitter
from .evaluate import (
    evaluate_binary_predictions,
    evaluate_multiclass_predictions,
    evaluate_deterministic_flare_heuristic
)

ESA_WORLDCOVER_CATEGORIES: List[int] = [10, 20, 30, 40, 50, 60, 70, 80, 90, 95, 100]
CAT_DTYPE = pd.CategoricalDtype(categories=ESA_WORLDCOVER_CATEGORIES, ordered=False)


def prepare_features_df(df: pd.DataFrame) -> pd.DataFrame:
    """
    Extracts canonical 15 features and formats land_cover_code as an explicit
    unordered pandas categorical series for native XGBoost categorical tree splits.
    """
    X = df[APPROVED_FEATURE_COLUMNS].copy()
    verify_feature_matrix_cleanliness(list(X.columns))

    # Explicit unordered categorical encoding
    X["land_cover_code"] = X["land_cover_code"].astype(CAT_DTYPE)

    # Ensure numeric columns are floats/ints
    for col in APPROVED_FEATURE_COLUMNS:
        if col != "land_cover_code":
            X[col] = pd.to_numeric(X[col], errors="coerce")

    return X


def run_candidate_binary_experiment(
    df_eval: pd.DataFrame,
    output_dir: str,
    seed: int = 42
) -> Dict[str, Any]:
    """
    Runs candidate binary experiment: GAS_FLARE vs NON_FLARE with categorical WorldCover.
    """
    os.makedirs(output_dir, exist_ok=True)

    df_bin = df_eval.copy()
    df_bin["target_binary"] = (df_bin["label"] == "GAS_FLARE").astype(int)

    # Grouped spatial split
    splitter = GroupedSpatialSplitter(train_ratio=0.70, val_ratio=0.15, seed=seed)
    train_df, val_df, test_df, split_meta = splitter.split_dataframe(
        df=df_bin,
        group_col="split_group",
        label_col="target_binary"
    )

    X_train = prepare_features_df(train_df)
    y_train = train_df["target_binary"].to_numpy()
    X_val = prepare_features_df(val_df)
    y_val = val_df["target_binary"].to_numpy()
    X_test = prepare_features_df(test_df)
    y_test = test_df["target_binary"].to_numpy()

    # Identical scale_pos_weight
    train_pos = max(int(np.sum(y_train == 1)), 1)
    train_neg = max(int(np.sum(y_train == 0)), 1)
    scale_pos = train_neg / train_pos

    model = xgb.XGBClassifier(
        n_estimators=50,
        max_depth=3,
        learning_rate=0.08,
        subsample=0.85,
        colsample_bytree=0.85,
        min_child_weight=2,
        scale_pos_weight=scale_pos,
        objective="binary:logistic",
        eval_metric="logloss",
        random_state=seed,
        missing=np.nan,
        enable_categorical=True
    )

    model.fit(
        X_train, y_train,
        eval_set=[(X_val, y_val)],
        verbose=False
    )

    # Inference & evaluation
    y_pred = model.predict(X_test)
    y_prob = model.predict_proba(X_test)[:, 1]

    xgb_metrics = evaluate_binary_predictions(y_test, y_pred, y_prob)

    # Physical heuristic comparison
    baseline_metrics = evaluate_deterministic_flare_heuristic(test_df, y_true=y_test)

    # Save model
    model_path = os.path.join(output_dir, "model_binary_worldcover.json")
    model.save_model(model_path)

    # Extract feature importances
    booster = model.get_booster()
    score_gain = booster.get_score(importance_type="gain")
    score_weight = booster.get_score(importance_type="weight")

    return {
        "experiment_name": "candidate_binary_worldcover_categorical",
        "model_artifact": model_path,
        "features": list(APPROVED_FEATURE_COLUMNS),
        "split_metadata": split_meta,
        "train_support": {"total": len(train_df), "positive": train_pos, "negative": train_neg},
        "test_support": {"total": len(test_df), "positive": int(np.sum(y_test == 1)), "negative": int(np.sum(y_test == 0))},
        "hyperparameters": {
            "n_estimators": 50,
            "max_depth": 3,
            "learning_rate": 0.08,
            "subsample": 0.85,
            "colsample_bytree": 0.85,
            "min_child_weight": 2,
            "scale_pos_weight": scale_pos,
            "enable_categorical": True
        },
        "xgboost_metrics": xgb_metrics,
        "baseline_metrics": baseline_metrics,
        "feature_importance_gain": score_gain,
        "feature_importance_weight": score_weight,
        "worldcover_used_in_splits": "land_cover_code" in score_weight
    }


def run_candidate_multiclass_experiment(
    df_eval: pd.DataFrame,
    output_dir: str,
    seed: int = 42
) -> Dict[str, Any]:
    """
    Runs candidate 4-class multiclass experiment with categorical WorldCover.
    """
    os.makedirs(output_dir, exist_ok=True)

    class_names = ["GAS_FLARE", "INDUSTRIAL_FIRE", "MINING", "WILDFIRE"]
    label_map = {name: idx for idx, name in enumerate(class_names)}

    df_multi = df_eval[df_eval["label"].isin(class_names)].copy()
    df_multi["target_multi"] = df_multi["label"].map(label_map)

    splitter = GroupedSpatialSplitter(train_ratio=0.70, val_ratio=0.15, seed=seed)
    train_df, val_df, test_df, split_meta = splitter.split_dataframe(
        df=df_multi,
        group_col="split_group",
        label_col="target_multi"
    )

    X_train = prepare_features_df(train_df)
    y_train = train_df["target_multi"].to_numpy()
    X_val = prepare_features_df(val_df)
    y_val = val_df["target_multi"].to_numpy()
    X_test = prepare_features_df(test_df)
    y_test = test_df["target_multi"].to_numpy()

    model = xgb.XGBClassifier(
        n_estimators=60,
        max_depth=3,
        learning_rate=0.08,
        subsample=0.85,
        colsample_bytree=0.85,
        min_child_weight=2,
        objective="multi:softprob",
        eval_metric="mlogloss",
        num_class=4,
        random_state=seed,
        missing=np.nan,
        enable_categorical=True
    )

    model.fit(
        X_train, y_train,
        eval_set=[(X_val, y_val)],
        verbose=False
    )

    y_pred = model.predict(X_test)
    y_prob = model.predict_proba(X_test)

    metrics = evaluate_multiclass_predictions(y_test, y_pred, class_names)

    model_path = os.path.join(output_dir, "model_multiclass_worldcover.json")
    model.save_model(model_path)

    booster = model.get_booster()
    score_gain = booster.get_score(importance_type="gain")
    score_weight = booster.get_score(importance_type="weight")

    return {
        "experiment_name": "candidate_multiclass_worldcover_categorical",
        "model_artifact": model_path,
        "features": list(APPROVED_FEATURE_COLUMNS),
        "class_names": class_names,
        "split_metadata": split_meta,
        "train_support": {"total": len(train_df)},
        "test_support": {"total": len(test_df)},
        "hyperparameters": {
            "n_estimators": 60,
            "max_depth": 3,
            "learning_rate": 0.08,
            "subsample": 0.85,
            "colsample_bytree": 0.85,
            "min_child_weight": 2,
            "num_class": 4,
            "enable_categorical": True
        },
        "xgboost_metrics": metrics,
        "feature_importance_gain": score_gain,
        "feature_importance_weight": score_weight,
        "worldcover_used_in_splits": "land_cover_code" in score_weight
    }


def evaluate_candidate_repeated_binary(
    df_eval: pd.DataFrame,
    seeds: Optional[List[int]] = None
) -> Dict[str, Any]:
    """
    Executes repeated leak-free grouped spatial evaluations for Candidate Binary
    with native categorical WorldCover representation across multiple seeds.
    """
    from .robustness import ROBUSTNESS_SEEDS, compute_summary_stats

    seeds = seeds or ROBUSTNESS_SEEDS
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

        train_groups = set(split_meta["train_groups"])
        test_groups = set(split_meta["test_groups"])
        assert not (train_groups & test_groups), f"Spatial leakage detected in seed {seed}!"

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

        X_train = prepare_features_df(train_df)
        X_val = prepare_features_df(val_df)
        y_val = val_df["target_binary"].to_numpy()
        X_test = prepare_features_df(test_df)

        scale_pos = float(train_neg / max(train_pos, 1))

        model = xgb.XGBClassifier(
            n_estimators=50,
            max_depth=3,
            learning_rate=0.08,
            subsample=0.85,
            colsample_bytree=0.85,
            min_child_weight=2,
            scale_pos_weight=scale_pos,
            objective="binary:logistic",
            eval_metric="logloss",
            random_state=seed,
            missing=np.nan,
            enable_categorical=True
        )

        model.fit(
            X_train, y_train,
            eval_set=[(X_val, y_val)],
            verbose=False
        )

        test_preds = model.predict(X_test)
        test_probs = model.predict_proba(X_test)[:, 1]

        xgb_metrics = evaluate_binary_predictions(y_test, test_preds, test_probs)
        baseline_metrics = evaluate_deterministic_flare_heuristic(test_df, y_true=y_test)

        booster = model.get_booster()
        score_gain = booster.get_score(importance_type="gain")
        score_weight = booster.get_score(importance_type="weight")

        run_info["xgb_metrics"] = xgb_metrics
        run_info["baseline_metrics"] = baseline_metrics
        run_info["feature_importance_gain"] = score_gain
        run_info["feature_importance_weight"] = score_weight
        run_info["worldcover_used_in_splits"] = "land_cover_code" in score_weight
        run_info["worldcover_gain"] = score_gain.get("land_cover_code", 0.0)
        run_info["worldcover_weight"] = score_weight.get("land_cover_code", 0)

        runs.append(run_info)
        feasible_runs.append(run_info)

    agg_xgb = {}
    agg_baseline = {}
    for m_key in ["accuracy", "precision", "recall", "f1", "roc_auc", "pr_auc"]:
        vals = [r["xgb_metrics"][m_key] for r in feasible_runs if m_key in r["xgb_metrics"]]
        agg_xgb[m_key] = compute_summary_stats(vals)

    for m_key in ["accuracy", "precision", "recall", "f1"]:
        vals = [r["baseline_metrics"][m_key] for r in feasible_runs if m_key in r["baseline_metrics"]]
        agg_baseline[m_key] = compute_summary_stats(vals)

    worldcover_split_seeds = [r["seed"] for r in feasible_runs if r["worldcover_used_in_splits"]]

    return {
        "experiment_name": "candidate_binary_worldcover_robustness",
        "total_seeds": len(seeds),
        "feasible_splits_count": len(feasible_runs),
        "runs": runs,
        "aggregate_xgb_metrics": agg_xgb,
        "aggregate_baseline_metrics": agg_baseline,
        "worldcover_feature_analysis": {
            "feature": "land_cover_code",
            "feasible_seeds_count": len(feasible_runs),
            "seeds_with_worldcover_splits": worldcover_split_seeds,
            "split_utilization_rate": len(worldcover_split_seeds) / max(len(feasible_runs), 1),
            "mean_gain": float(np.mean([r["worldcover_gain"] for r in feasible_runs])) if feasible_runs else 0.0,
            "max_gain": float(np.max([r["worldcover_gain"] for r in feasible_runs])) if feasible_runs else 0.0,
            "mean_weight": float(np.mean([r["worldcover_weight"] for r in feasible_runs])) if feasible_runs else 0.0,
        }
    }


def evaluate_candidate_repeated_multiclass(
    df_eval: pd.DataFrame,
    seeds: Optional[List[int]] = None,
    class_names: Optional[List[str]] = None
) -> Dict[str, Any]:
    """
    Executes repeated leak-free grouped spatial evaluations for Candidate 4-Class Multiclass
    with native categorical WorldCover representation across multiple seeds.
    """
    from .robustness import ROBUSTNESS_SEEDS, compute_summary_stats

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

        missing_train = [c for c, cnt in train_support.items() if cnt == 0]
        missing_test = [c for c, cnt in test_support.items() if cnt == 0]

        if missing_train or missing_test:
            run_info["status"] = "SPLIT_NOT_FEASIBLE"
            run_info["infeasible_reason"] = (
                f"Missing class support (missing in train: {missing_train}, missing in test: {missing_test})."
            )
            runs.append(run_info)
            continue

        run_info["status"] = "FEASIBLE"

        # Balanced sample weights
        classes, counts = np.unique(y_train, return_counts=True)
        class_weight_dict = {c: len(y_train) / (len(classes) * cnt) for c, cnt in zip(classes, counts)}
        sample_weights = np.array([class_weight_dict[y] for y in y_train])

        X_train = prepare_features_df(train_df)
        X_val = prepare_features_df(val_df)
        y_val = val_df["target_idx"].to_numpy()
        X_test = prepare_features_df(test_df)

        model = xgb.XGBClassifier(
            n_estimators=50,
            max_depth=3,
            learning_rate=0.08,
            subsample=0.85,
            colsample_bytree=0.85,
            min_child_weight=2,
            objective="multi:softprob",
            eval_metric="mlogloss",
            num_class=len(class_names),
            random_state=seed,
            missing=np.nan,
            enable_categorical=True
        )

        model.fit(
            X_train, y_train,
            sample_weight=sample_weights,
            eval_set=[(X_val, y_val)],
            verbose=False
        )

        test_preds = model.predict(X_test)
        mc_metrics = evaluate_multiclass_predictions(
            y_true=y_test,
            y_pred=test_preds,
            class_names=class_names
        )

        booster = model.get_booster()
        score_gain = booster.get_score(importance_type="gain")
        score_weight = booster.get_score(importance_type="weight")

        run_info["metrics"] = mc_metrics
        run_info["feature_importance_gain"] = score_gain
        run_info["feature_importance_weight"] = score_weight
        run_info["worldcover_used_in_splits"] = "land_cover_code" in score_weight
        run_info["worldcover_gain"] = score_gain.get("land_cover_code", 0.0)
        run_info["worldcover_weight"] = score_weight.get("land_cover_code", 0)

        runs.append(run_info)
        feasible_runs.append(run_info)

    agg_metrics = {}
    if feasible_runs:
        for m_key in ["accuracy", "macro_f1", "weighted_f1"]:
            vals = [r["metrics"][m_key] for r in feasible_runs]
            agg_metrics[m_key] = compute_summary_stats(vals)

    worldcover_split_seeds = [r["seed"] for r in feasible_runs if r["worldcover_used_in_splits"]]

    return {
        "experiment_name": "candidate_multiclass_worldcover_robustness",
        "classes": class_names,
        "total_seeds": len(seeds),
        "feasible_splits_count": len(feasible_runs),
        "runs": runs,
        "aggregate_metrics": agg_metrics,
        "worldcover_feature_analysis": {
            "feature": "land_cover_code",
            "feasible_seeds_count": len(feasible_runs),
            "seeds_with_worldcover_splits": worldcover_split_seeds,
            "split_utilization_rate": len(worldcover_split_seeds) / max(len(feasible_runs), 1),
            "mean_gain": float(np.mean([r["worldcover_gain"] for r in feasible_runs])) if feasible_runs else 0.0,
            "max_gain": float(np.max([r["worldcover_gain"] for r in feasible_runs])) if feasible_runs else 0.0,
            "mean_weight": float(np.mean([r["worldcover_weight"] for r in feasible_runs])) if feasible_runs else 0.0,
        }
    }

