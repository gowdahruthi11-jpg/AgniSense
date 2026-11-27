"""
AgniSense AI — Machine Learning Training Pipeline (Phase 4B)
Orchestrates training, holdout evaluation, baseline benchmarking, and artifact serialization
for both Primary (Binary Flare) and Secondary (4-Class Multi-Class) experiments.
"""

import os
import json
import numpy as np
import pandas as pd
from typing import Dict, Any, Tuple
from .model import AgniSenseXGBClassifier, APPROVED_FEATURE_COLUMNS
from .splits import GroupedSpatialSplitter
from .evaluate import (
    evaluate_binary_predictions,
    evaluate_multiclass_predictions,
    evaluate_deterministic_flare_heuristic
)


def run_binary_training_experiment(
    df_eval: pd.DataFrame,
    output_dir: str,
    seed: int = 42
) -> Dict[str, Any]:
    """
    Runs the Primary Binary Experiment:
    Target: GAS_FLARE (1) vs NON_FLARE (0)
    NON_FLARE = MINING (15) + WILDFIRE (9) + INDUSTRIAL_FIRE (8) = 32 records
    """
    print("\n" + "=" * 80)
    print("RUNNING PRIMARY EXPERIMENT: BINARY GAS FLARE CLASSIFICATION")
    print("=" * 80)

    # 1. Define Binary Target
    df_bin = df_eval.copy()
    df_bin["target_binary"] = (df_bin["label"] == "GAS_FLARE").astype(int)

    pos_count = int((df_bin["target_binary"] == 1).sum())
    neg_count = int((df_bin["target_binary"] == 0).sum())
    print(f"Dataset Size: {len(df_bin)} records")
    print(f"  - GAS_FLARE (Positive): {pos_count}")
    print(f"  - NON_FLARE (Negative): {neg_count} (MINING + WILDFIRE + INDUSTRIAL_FIRE)")
    print(f"  - Class Balance Ratio : {neg_count / max(pos_count, 1):.2f}:1")

    # 2. Leak-Free Grouped Spatial Split
    splitter = GroupedSpatialSplitter(train_ratio=0.70, val_ratio=0.15, seed=seed)
    train_df, val_df, test_df, split_meta = splitter.split_dataframe(
        df=df_bin,
        group_col="split_group",
        label_col="target_binary"
    )

    print(f"\nSpatial Split (Zero Group Leakage Enforced):")
    print(f"  - Train Partition: {len(train_df)} samples ({len(split_meta['train_groups'])} spatial groups)")
    print(f"  - Val Partition  : {len(val_df)} samples ({len(split_meta['val_groups'])} spatial groups)")
    print(f"  - Test Partition : {len(test_df)} samples ({len(split_meta['test_groups'])} spatial groups)")

    # Assert disjointness
    assert not (set(split_meta['train_groups']) & set(split_meta['test_groups'])), "Leakage detected!"

    # 3. Format Features & Labels
    X_train = train_df[APPROVED_FEATURE_COLUMNS]
    y_train = train_df["target_binary"].to_numpy()
    X_test = test_df[APPROVED_FEATURE_COLUMNS]
    y_test = test_df["target_binary"].to_numpy()

    # Calculate scale_pos_weight strictly from training data
    train_pos = max(int(np.sum(y_train == 1)), 1)
    train_neg = max(int(np.sum(y_train == 0)), 1)
    scale_pos = train_neg / train_pos
    print(f"  - Training Scale Pos Weight: {scale_pos:.3f}")

    # 4. Train Model
    clf = AgniSenseXGBClassifier(
        experiment_type="binary",
        n_estimators=50,
        max_depth=3,
        learning_rate=0.08,
        subsample=0.85,
        colsample_bytree=0.85,
        min_child_weight=2,
        scale_pos_weight=scale_pos,
        seed=seed
    )
    clf.fit(X_train, y_train)

    # 5. Evaluate on Held-Out Test Split
    test_preds = clf.predict(X_test)
    test_probs = clf.predict_proba(X_test)[:, 1]

    xgb_metrics = evaluate_binary_predictions(
        y_true=y_test,
        y_pred=test_preds,
        y_prob=test_probs,
        pos_label_name="GAS_FLARE",
        neg_label_name="NON_FLARE"
    )

    # 6. Evaluate Deterministic Physical Baseline on the exact same test split
    baseline_metrics = evaluate_deterministic_flare_heuristic(
        df=test_df,
        y_true=y_test
    )

    print("\n--- TEST EVALUATION RESULTS (HELD-OUT PARTITION) ---")
    print(f"  XGBoost Accuracy:  {xgb_metrics['accuracy']:.4f} | F1: {xgb_metrics['f1']:.4f} | Recall: {xgb_metrics['recall']:.4f} | Precision: {xgb_metrics['precision']:.4f}")
    if xgb_metrics['roc_auc'] is not None:
        print(f"  XGBoost ROC-AUC:   {xgb_metrics['roc_auc']:.4f} | PR-AUC: {xgb_metrics['pr_auc']:.4f}")
    print(f"  Baseline Accuracy: {baseline_metrics['accuracy']:.4f} | F1: {baseline_metrics['f1']:.4f} | Recall: {baseline_metrics['recall']:.4f} | Precision: {baseline_metrics['precision']:.4f}")
    print(f"  Test Support:      {xgb_metrics['support']}")
    print(f"  Confusion Matrix:  {xgb_metrics['confusion_matrix']}")

    # 7. Save Artifacts
    model_path = os.path.join(output_dir, "model_binary.json")
    clf.save_model(model_path)
    print(f"Saved binary model artifact to: {model_path}")

    return {
        "experiment_name": "primary_binary_flare_classification",
        "model_artifact": model_path,
        "features": APPROVED_FEATURE_COLUMNS,
        "split_metadata": split_meta,
        "train_support": {"total": len(train_df), "positive": train_pos, "negative": train_neg},
        "test_support": xgb_metrics["support"],
        "xgboost_metrics": xgb_metrics,
        "baseline_metrics": baseline_metrics,
        "hyperparameters": clf.get_hyperparameters()
    }


def run_multiclass_training_experiment(
    df_eval: pd.DataFrame,
    output_dir: str,
    seed: int = 42
) -> Dict[str, Any]:
    """
    Runs the Secondary Experiment:
    Target: 4-Class Classification across GAS_FLARE, MINING, WILDFIRE, INDUSTRIAL_FIRE
    (57 evaluation-ready records).
    """
    print("\n" + "=" * 80)
    print("RUNNING SECONDARY EXPERIMENT: 4-CLASS MULTI-CLASSIFICATION (LIMITED DATA)")
    print("=" * 80)

    class_names = ["GAS_FLARE", "MINING", "WILDFIRE", "INDUSTRIAL_FIRE"]
    label_to_idx = {name: idx for idx, name in enumerate(class_names)}
    idx_to_label = {idx: name for idx, name in enumerate(class_names)}

    df_mc = df_eval[df_eval["label"].isin(class_names)].copy()
    df_mc["target_idx"] = df_mc["label"].map(label_to_idx)

    print(f"Dataset Size: {len(df_mc)} records across 4 verified classes:")
    for c_name in class_names:
        cnt = int((df_mc["label"] == c_name).sum())
        print(f"  - {c_name:<16}: {cnt:>2} records")

    # Split
    splitter = GroupedSpatialSplitter(train_ratio=0.70, val_ratio=0.15, seed=seed)
    train_df, val_df, test_df, split_meta = splitter.split_dataframe(
        df=df_mc,
        group_col="split_group",
        label_col="label"
    )

    print(f"\nSpatial Split (Zero Group Leakage Enforced):")
    print(f"  - Train Partition: {len(train_df)} samples ({len(split_meta['train_groups'])} spatial groups)")
    print(f"  - Val Partition  : {len(val_df)} samples ({len(split_meta['val_groups'])} spatial groups)")
    print(f"  - Test Partition : {len(test_df)} samples ({len(split_meta['test_groups'])} spatial groups)")

    X_train = train_df[APPROVED_FEATURE_COLUMNS]
    y_train = train_df["target_idx"].to_numpy()
    X_test = test_df[APPROVED_FEATURE_COLUMNS]
    y_test = test_df["target_idx"].to_numpy()

    # Calculate balanced sample weights strictly from training data
    classes, counts = np.unique(y_train, return_counts=True)
    class_weight_dict = {c: len(y_train) / (len(classes) * cnt) for c, cnt in zip(classes, counts)}
    sample_weights = np.array([class_weight_dict[y] for y in y_train])

    # Train Model with conservative regularization
    clf = AgniSenseXGBClassifier(
        experiment_type="multiclass",
        num_class=4,
        n_estimators=50,
        max_depth=3,
        learning_rate=0.08,
        subsample=0.85,
        colsample_bytree=0.85,
        min_child_weight=2,
        seed=seed
    )
    clf.fit(X_train, y_train, sample_weight=sample_weights)

    # Evaluate on held-out test split
    test_preds = clf.predict(X_test)
    mc_metrics = evaluate_multiclass_predictions(
        y_true=y_test,
        y_pred=test_preds,
        class_names=class_names
    )

    print("\n--- 4-CLASS TEST EVALUATION RESULTS (HELD-OUT PARTITION) ---")
    print(f"  Accuracy:    {mc_metrics['accuracy']:.4f}")
    print(f"  Macro F1:    {mc_metrics['macro_f1']:.4f}")
    print(f"  Weighted F1: {mc_metrics['weighted_f1']:.4f}")
    print("  Per-Class Metrics:")
    for c_name, m in mc_metrics["per_class"].items():
        print(f"    - {c_name:<16}: F1={m['f1']:.4f} | Recall={m['recall']:.4f} | Precision={m['precision']:.4f} | Support={m['support']}")
    print(f"  Confusion Matrix:\n    {mc_metrics['confusion_matrix']}")

    model_path = os.path.join(output_dir, "model_multiclass.json")
    clf.save_model(model_path)
    print(f"Saved 4-class model artifact to: {model_path}")

    return {
        "experiment_name": "secondary_4class_classification_limited_data",
        "model_artifact": model_path,
        "classes": class_names,
        "features": APPROVED_FEATURE_COLUMNS,
        "split_metadata": split_meta,
        "train_support": {idx_to_label[c]: int(cnt) for c, cnt in zip(classes, counts)},
        "test_support": {c_name: m["support"] for c_name, m in mc_metrics["per_class"].items()},
        "metrics": mc_metrics,
        "hyperparameters": clf.get_hyperparameters()
    }
