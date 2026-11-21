"""
Arogya Dristhi Shared Training and Evaluation Utilities.

Implements leakage-safe preprocessing, splitting, and evaluation metrics
following PRD section 8 and ARCHITECTURE.md.
"""
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    roc_auc_score,
    confusion_matrix,
    brier_score_loss,
)
from typing import Dict, Tuple, Any, Optional, List
from scipy import stats


def create_leakage_safe_split(
    X: pd.DataFrame,
    y: pd.Series,
    test_size: float = 0.2,
    val_size: float = 0.1,
    random_seed: int = 42,
) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.Series, pd.Series, pd.Series]:
    """
    Create stratified train, validation, and test splits before fitting transformers.
    Ensures no data leakage between splits.
    """
    # First split into train+val and test
    X_train_val, X_test, y_train_val, y_test = train_test_split(
        X, y, test_size=test_size, random_state=random_seed, stratify=y
    )

    # Adjust validation size relative to train+val
    adjusted_val_size = val_size / (1.0 - test_size)
    X_train, X_val, y_train, y_val = train_test_split(
        X_train_val, y_train_val, test_size=adjusted_val_size, random_state=random_seed, stratify=y_train_val
    )

    return X_train, X_val, X_test, y_train, y_val, y_test


def _bootstrap_ci(
    y_true: np.ndarray,
    y_pred: np.ndarray,
    y_prob: Optional[np.ndarray],
    metric_fn,
    n_bootstrap: int = 1000,
    confidence: float = 0.95,
    random_seed: int = 42,
) -> Dict[str, float]:
    """Compute bootstrap confidence interval for a metric."""
    np.random.seed(random_seed)
    n = len(y_true)
    scores = []

    for _ in range(n_bootstrap):
        indices = np.random.choice(n, n, replace=True)
        y_t = y_true[indices]
        y_p = y_pred[indices]
        y_pr = y_prob[indices] if y_prob is not None else None

        try:
            score = metric_fn(y_t, y_p, y_pr)
            if score is not None:
                scores.append(score)
        except Exception:
            continue

    if len(scores) < 10:
        return {"ci_lower": None, "ci_upper": None}

    alpha = (1 - confidence) / 2
    ci_lower = np.percentile(scores, alpha * 100)
    ci_upper = np.percentile(scores, (1 - alpha) * 100)

    return {"ci_lower": float(ci_lower), "ci_upper": float(ci_upper)}


def _metric_accuracy(y_true, y_pred, y_prob):
    return accuracy_score(y_true, y_pred)


def _metric_precision(y_true, y_pred, y_prob):
    return precision_score(y_true, y_pred, zero_division=0)


def _metric_recall(y_true, y_pred, y_prob):
    return recall_score(y_true, y_pred, zero_division=0)


def _metric_f1(y_true, y_pred, y_prob):
    return f1_score(y_true, y_pred, zero_division=0)


def _metric_roc_auc(y_true, y_pred, y_prob):
    if y_prob is not None:
        try:
            return roc_auc_score(y_true, y_prob)
        except ValueError:
            return None
    return None


def _metric_brier(y_true, y_pred, y_prob):
    if y_prob is not None:
        try:
            return brier_score_loss(y_true, y_prob)
        except ValueError:
            return None
    return None


def _metric_specificity(y_true, y_pred, y_prob):
    cm = confusion_matrix(y_true, y_pred)
    if cm.size == 4:
        tn, fp, fn, tp = cm.ravel()
        if (tn + fp) > 0:
            return tn / (tn + fp)
    return 0.0


def compute_evaluation_metrics(
    y_true: np.ndarray,
    y_pred: np.ndarray,
    y_prob: Optional[np.ndarray] = None,
    feature_groups: Optional[Dict[str, np.ndarray]] = None,
    compute_ci: bool = True,
) -> Dict[str, Any]:
    """
    Compute required evaluation metrics (PRD section 8.6).
    Returns accuracy, precision, recall, specificity, F1, ROC-AUC, confusion matrix, etc.
    Includes bootstrap confidence intervals where feasible.
    Subgroup analysis by feature_groups if provided.
    """
    cm = confusion_matrix(y_true, y_pred)
    tn, fp, fn, tp = cm.ravel() if cm.size == 4 else (0, 0, 0, 0)

    accuracy = accuracy_score(y_true, y_pred)
    precision = precision_score(y_true, y_pred, zero_division=0)
    recall = recall_score(y_true, y_pred, zero_division=0)  # sensitivity
    specificity = tn / (tn + fp) if (tn + fp) > 0 else 0.0
    f1 = f1_score(y_true, y_pred, zero_division=0)

    metrics = {
        "sample_count": int(len(y_true)),
        "confusion_matrix": {"tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)},
        "accuracy": float(accuracy),
        "precision": float(precision),
        "recall": float(recall),
        "sensitivity": float(recall),
        "specificity": float(specificity),
        "f1": float(f1),
    }

    if y_prob is not None:
        try:
            metrics["roc_auc"] = float(roc_auc_score(y_true, y_prob))
            metrics["brier_score"] = float(brier_score_loss(y_true, y_prob))
        except ValueError:
            metrics["roc_auc"] = None
            metrics["brier_score"] = None
    else:
        metrics["roc_auc"] = None
        metrics["brier_score"] = None

    # Add bootstrap confidence intervals for key metrics
    if compute_ci:
        ci_metrics = {
            "accuracy": _metric_accuracy,
            "precision": _metric_precision,
            "recall": _metric_recall,
            "f1": _metric_f1,
            "specificity": _metric_specificity,
        }
        if y_prob is not None:
            ci_metrics["roc_auc"] = _metric_roc_auc
            ci_metrics["brier_score"] = _metric_brier

        for metric_name, metric_fn in ci_metrics.items():
            if metrics.get(metric_name) is not None:
                ci = _bootstrap_ci(y_true, y_pred, y_prob, metric_fn)
                metrics[f"{metric_name}_ci"] = ci

    # Subgroup analysis if feature_groups provided
    if feature_groups:
        subgroups = {}
        for group_name, group_mask in feature_groups.items():
            if group_mask.sum() > 10:  # minimum subgroup size
                sub_y_true = y_true[group_mask]
                sub_y_pred = y_pred[group_mask]
                sub_y_prob = y_prob[group_mask] if y_prob is not None else None

                sub_metrics = compute_evaluation_metrics(
                    sub_y_true, sub_y_pred, sub_y_prob,
                    feature_groups=None, compute_ci=False
                )
                subgroups[group_name] = sub_metrics

        if subgroups:
            metrics["subgroup_analysis"] = subgroups

    return metrics
