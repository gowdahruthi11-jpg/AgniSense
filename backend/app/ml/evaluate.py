"""
AgniSense AI — Model Evaluation & Baseline Benchmarking Engine (Phase 4B)
Calculates holdout test metrics (Accuracy, Precision, Recall, F1, ROC-AUC, PR-AUC, Confusion Matrix)
strictly from held-out predictions with mandatory support counts.
Implements an independent deterministic physical heuristic baseline for head-to-head comparison.
"""

from typing import List, Dict, Any, Optional, Tuple
import numpy as np
import pandas as pd
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    roc_auc_score,
    average_precision_score,
    confusion_matrix,
    classification_report
)


def evaluate_binary_predictions(
    y_true: np.ndarray,
    y_pred: np.ndarray,
    y_prob: Optional[np.ndarray] = None,
    pos_label_name: str = "GAS_FLARE",
    neg_label_name: str = "NON_FLARE"
) -> Dict[str, Any]:
    """
    Computes comprehensive evaluation metrics for binary classification on held-out test set.
    """
    support_total = len(y_true)
    support_pos = int(np.sum(y_true == 1))
    support_neg = int(np.sum(y_true == 0))

    acc = float(accuracy_score(y_true, y_pred))
    prec = float(precision_score(y_true, y_pred, zero_division=0))
    rec = float(recall_score(y_true, y_pred, zero_division=0))
    f1 = float(f1_score(y_true, y_pred, zero_division=0))

    cm = confusion_matrix(y_true, y_pred).tolist()

    roc_auc = None
    pr_auc = None
    if y_prob is not None and support_pos > 0 and support_neg > 0:
        try:
            roc_auc = float(roc_auc_score(y_true, y_prob))
            pr_auc = float(average_precision_score(y_true, y_prob))
        except Exception:
            roc_auc = None
            pr_auc = None

    return {
        "accuracy": round(acc, 4),
        "precision": round(prec, 4),
        "recall": round(rec, 4),
        "f1": round(f1, 4),
        "roc_auc": round(roc_auc, 4) if roc_auc is not None else None,
        "pr_auc": round(pr_auc, 4) if pr_auc is not None else None,
        "confusion_matrix": cm,
        "confusion_matrix_labels": [neg_label_name, pos_label_name],
        "support": {
            "total": support_total,
            pos_label_name: support_pos,
            neg_label_name: support_neg
        },
        "statistical_stability_note": (
            "Robust sample balance" if support_pos >= 5 and support_neg >= 5
            else "Small sample size: metrics have wide confidence intervals"
        )
    }


def evaluate_multiclass_predictions(
    y_true: np.ndarray,
    y_pred: np.ndarray,
    class_names: List[str]
) -> Dict[str, Any]:
    """
    Computes macro, weighted, and per-class metrics for multi-class classification on held-out test set.
    """
    acc = float(accuracy_score(y_true, y_pred))
    macro_f1 = float(f1_score(y_true, y_pred, average="macro", zero_division=0))
    weighted_f1 = float(f1_score(y_true, y_pred, average="weighted", zero_division=0))

    cm = confusion_matrix(y_true, y_pred, labels=list(range(len(class_names)))).tolist()

    per_class = {}
    for idx, c_name in enumerate(class_names):
        c_true = (y_true == idx).astype(int)
        c_pred = (y_pred == idx).astype(int)
        supp = int(np.sum(c_true))
        c_prec = float(precision_score(c_true, c_pred, zero_division=0))
        c_rec = float(recall_score(c_true, c_pred, zero_division=0))
        c_f1 = float(f1_score(c_true, c_pred, zero_division=0))
        per_class[c_name] = {
            "precision": round(c_prec, 4),
            "recall": round(c_rec, 4),
            "f1": round(c_f1, 4),
            "support": supp
        }

    return {
        "accuracy": round(acc, 4),
        "macro_f1": round(macro_f1, 4),
        "weighted_f1": round(weighted_f1, 4),
        "per_class": per_class,
        "confusion_matrix": cm,
        "class_labels": class_names,
        "total_support": len(y_true)
    }


def evaluate_deterministic_flare_heuristic(
    df: pd.DataFrame,
    y_true: np.ndarray
) -> Dict[str, Any]:
    """
    Independent baseline benchmark: evaluates an unlearned, deterministic physical heuristic
    on the EXACT same held-out test split.
    Rule: Predict GAS_FLARE = 1 iff:
      - night pass (daynight_encoded == 1)
      - industrial facility proximity <= 1.0 km
      - high combustion temperature (bright_ti4 >= 350.0 K)
    """
    y_pred = []
    for _, row in df.iterrows():
        is_night = (row.get("daynight_encoded", 0) == 1)
        is_near_fac = (float(row.get("facility_distance_km", 99.0)) <= 1.0)
        is_hot = (float(row.get("bright_ti4", 0.0)) >= 350.0)

        if is_night and is_near_fac and is_hot:
            y_pred.append(1)
        else:
            y_pred.append(0)

    y_pred_arr = np.array(y_pred)
    metrics = evaluate_binary_predictions(
        y_true=y_true,
        y_pred=y_pred_arr,
        pos_label_name="GAS_FLARE",
        neg_label_name="NON_FLARE"
    )
    metrics["baseline_name"] = "Deterministic_Physical_Planck_Heuristic"
    metrics["rule_description"] = "daynight==1 AND facility_distance_km<=1.0 AND bright_ti4>=350.0K"
    return metrics


def assert_verified_labels_only(labels_or_df: Any) -> None:
    """
    Enforces the core architectural rule:
    Model accuracy is reported ONLY on verified labels (verified_labels table: DIRECT_GROUND_TRUTH, REFERENCE_LABEL),
    NEVER on weak labels (WEAK_LABEL) or synthetic fixtures (DEMO_SYNTHETIC).
    Raises ValueError if any weak or unverified label is detected.
    """
    if isinstance(labels_or_df, pd.DataFrame):
        if "label_type" in labels_or_df.columns:
            types = set(labels_or_df["label_type"].dropna().unique())
            if "WEAK_LABEL" in types:
                raise ValueError(
                    "ACCURACY AUDIT VIOLATION: Model accuracy must NEVER be reported on weak labels (WEAK_LABEL). "
                    "Only verified_labels (DIRECT_GROUND_TRUTH, REFERENCE_LABEL) are permitted."
                )
            if "DEMO_SYNTHETIC" in types:
                raise ValueError(
                    "ACCURACY AUDIT VIOLATION: Model accuracy must NEVER be reported on synthetic demo labels (DEMO_SYNTHETIC)."
                )
            invalid = types - {"DIRECT_GROUND_TRUTH", "REFERENCE_LABEL"}
            if invalid:
                raise ValueError(
                    f"ACCURACY AUDIT VIOLATION: Unverified label types detected in evaluation: {invalid}"
                )
    elif isinstance(labels_or_df, (list, tuple)):
        for item in labels_or_df:
            l_type = getattr(item, "label_type", None) or (item.get("label_type") if isinstance(item, dict) else None)
            if l_type == "WEAK_LABEL":
                raise ValueError(
                    "ACCURACY AUDIT VIOLATION: Model accuracy must NEVER be reported on weak labels (WEAK_LABEL)."
                )
            if l_type == "DEMO_SYNTHETIC":
                raise ValueError(
                    "ACCURACY AUDIT VIOLATION: Model accuracy must NEVER be reported on synthetic demo labels (DEMO_SYNTHETIC)."
                )

