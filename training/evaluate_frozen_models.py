"""Reproduce the Cleveland holdout and evaluate the frozen BRFSS model on 2025.

Run from the project root: python -m training.evaluate_frozen_models
Only versioned aggregate reports are written. Neither pipeline is fitted,
recalibrated, or saved by this script.
"""

import hashlib
import json
from io import BytesIO
from urllib.request import urlopen

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    brier_score_loss,
    confusion_matrix,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import train_test_split

from training.diabetes_brfss.older_years import ROOT, obtain, prepare

ARTIFACTS = ROOT / "artifacts"
REPORTS = ROOT / "model_cards" / "evidence"
CLEVELAND_URL = (
    "https://archive.ics.uci.edu/ml/machine-learning-databases/"
    "heart-disease/processed.cleveland.data"
)
CARDIOVASCULAR = ARTIFACTS / "cardiovascular" / "v1.0.0"
DIABETES = ARTIFACTS / "diabetes_brfss" / "v0.3.0_experimental"
DIABETES_SHA256 = "c5fac88deb8442e620d1f8b6f45271badb0977f1483ba711510ffffa09ae1782"


def frozen_pipeline(folder, expected_sha256):
    payload = (folder / "model_pipeline.joblib").read_bytes()
    if hashlib.sha256(payload).hexdigest() != expected_sha256:
        raise ValueError(f"Unexpected artifact checksum for {folder.name}")
    return joblib.load(BytesIO(payload))


def measure(y, scores):
    y, scores = np.asarray(y), np.asarray(scores)
    if not np.isfinite(scores).all() or not ((0 <= scores) & (scores <= 1)).all():
        raise ValueError("Expected finite scores between zero and one")
    classified = scores >= 0.5
    tn, fp, fn, tp = confusion_matrix(y, classified, labels=[0, 1]).ravel().tolist()
    edges = np.linspace(0, 1, 11)
    bins = []
    for index, (lower, upper) in enumerate(zip(edges[:-1], edges[1:])):
        inside = (scores >= lower) & (scores <= upper if index == 9 else scores < upper)
        bins.append({
            "lower": round(lower, 1),
            "upper": round(upper, 1),
            "count": int(inside.sum()),
            "mean_score": float(scores[inside].mean()) if inside.any() else None,
            "observed_fraction": float(y[inside].mean()) if inside.any() else None,
        })
    event_rate = float(y.mean())
    return {
        "sample_count": len(y),
        "positive_count": int(y.sum()),
        "threshold": 0.5,
        "accuracy": accuracy_score(y, classified),
        "precision": precision_score(y, classified, zero_division=0),
        "recall": recall_score(y, classified, zero_division=0),
        "specificity": tn / (tn + fp),
        "roc_auc": roc_auc_score(y, scores),
        "average_precision": average_precision_score(y, scores),
        "confusion_matrix": dict(tn=tn, fp=fp, fn=fn, tp=tp),
        "calibration_assessment": {
            "brier_score": brier_score_loss(y, scores),
            "constant_observed_fraction_brier": event_rate * (1 - event_rate),
            "mean_score": float(scores.mean()),
            "observed_fraction": event_rate,
            "equal_width_reliability_bins": bins,
            "recalibrated": False,
        },
    }


def verify_cleveland():
    original = json.loads((CARDIOVASCULAR / "evaluation_report.json").read_text(encoding="utf-8"))
    sha = original["artifact_sha256"]
    pipeline = frozen_pipeline(CARDIOVASCULAR, sha)
    with urlopen(CLEVELAND_URL, timeout=30) as response:
        raw = response.read()
    data = pd.read_csv(BytesIO(raw), header=None, na_values="?").dropna(how="all")
    data.columns = [*pipeline.feature_names_in_, "num"]
    x, y = data.drop(columns="num"), data["num"].gt(0)
    development, test = train_test_split(data.index, test_size=0.2, random_state=42, stratify=y)
    train, validation = train_test_split(
        development, test_size=0.125, random_state=42, stratify=y.loc[development]
    )
    background = pd.DataFrame(original["train_features_sample"])[x.columns]
    np.testing.assert_allclose(x.loc[train].to_numpy(), background.to_numpy(), equal_nan=True)
    measurements = {}
    for split, indices in (("validation", validation), ("test", test)):
        result = measure(y.loc[indices], pipeline.predict_proba(x.loc[indices])[:, 1])
        saved = original[f"{split}_metrics"]
        for key in ("sample_count", "confusion_matrix"):
            if result[key] != saved[key]:
                raise ValueError(f"Original Cleveland {split} {key} did not reproduce")
        np.testing.assert_allclose(
            [result["roc_auc"], result["calibration_assessment"]["brier_score"]],
            [saved["roc_auc"], saved["brier_score"]],
            rtol=0,
            atol=1e-12,
        )
        measurements[split] = result
    return {
        "artifact_sha256": sha,
        "source": {"url": CLEVELAND_URL, "sha256": hashlib.sha256(raw).hexdigest()},
        "protocol": "Reproduced original stratified seed-42 211/31/61 split and checked saved metrics.",
        "limitations": "Small single-center internal holdout; sparse bins; not clinical validation.",
        **measurements,
    }


def evaluate_brfss():
    pipeline = frozen_pipeline(DIABETES, DIABETES_SHA256)
    raw, source = obtain(2025)
    x, y = prepare(raw)
    return {
        "artifact_sha256": DIABETES_SHA256,
        "source": source,
        "source_records": len(raw),
        "protocol": "BRFSS 2025 evaluation of fixed BRFSS 2021–2022 pipeline at the unchanged 0.5 threshold.",
        "limitations": (
            "The 2025 cohort was previously evaluated for the v0.2 candidate. "
            "This is unweighted same-survey temporal evidence, not an independent clinical validation. "
            "The endpoint is self-reported prior diagnosis; the score is not a personal probability."
        ),
        "test": measure(y, pipeline.predict_proba(x[list(pipeline.feature_names_in_)])[:, 1]),
    }


def main():
    REPORTS.mkdir(parents=True, exist_ok=True)
    for filename, evaluate in (
        ("cardiovascular_v1.0.0_calibration.json", verify_cleveland),
        ("diabetes_v0.3.0_temporal_2025.json", evaluate_brfss),
    ):
        report = {"scikit_learn_version": sklearn.__version__, **evaluate()}
        path = REPORTS / filename
        path.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8")
        metrics = report["test"]
        print(
            f"{path.relative_to(ROOT)}: n={metrics['sample_count']}, "
            f"AUC={metrics['roc_auc']:.6f}, recall={metrics['recall']:.6f}, "
            f"Brier={metrics['calibration_assessment']['brier_score']:.6f}",
            flush=True,
        )


if __name__ == "__main__":
    main()
