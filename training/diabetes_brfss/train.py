"""Train the offline BRFSS all-adult diabetes-status academic-demo candidate.

This file never edits a manifest or exposes an artifact in the Streamlit app.
It trains only after the official BRFSS source ZIPs are available locally.
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.healthintel.domain.brfss_diabetes_parser import FEATURE_COLUMNS, parse_brfss_diabetes_data
from training.common import compute_evaluation_metrics, create_leakage_safe_split


VERSION = "0.1.0-candidate"
RANDOM_SEED = 42
THRESHOLD = 0.50


def _reliability_table(target: pd.Series, scores: np.ndarray, bins: int = 10) -> list[dict[str, Any]]:
    frame = pd.DataFrame({"target": target.to_numpy(), "score": scores})
    frame["bin"] = pd.cut(frame["score"], np.linspace(0, 1, bins + 1), include_lowest=True)
    summary = frame.groupby("bin", observed=False).agg(
        count=("target", "size"), mean_score=("score", "mean"), observed_rate=("target", "mean")
    )
    return [
        {
            "score_range": str(interval),
            "count": int(row["count"]),
            "mean_score": float(row["mean_score"]),
            "observed_rate": float(row["observed_rate"]),
        }
        for interval, row in summary.iterrows()
        if int(row["count"]) > 0
    ]


def _evaluate(pipeline: Pipeline, features: pd.DataFrame, target: pd.Series) -> dict[str, Any]:
    scores = pipeline.predict_proba(features)[:, 1]
    predictions = (scores >= THRESHOLD).astype(int)
    groups = {
        "age_18_44": features["age_group"].between(1, 5),
        "age_45_64": features["age_group"].between(6, 9),
        "age_65_plus": features["age_group"].between(10, 13),
        "recorded_sex_female": features["recorded_sex"] == 0,
        "recorded_sex_male": features["recorded_sex"] == 1,
    }
    # Full-sample bootstrap CIs are intentionally deferred: this candidate is
    # gated and no release decision is made by this script.
    metrics = compute_evaluation_metrics(
        target.to_numpy(), predictions, scores, feature_groups=groups, compute_ci=False
    )
    metrics["threshold"] = THRESHOLD
    metrics["reliability_table"] = _reliability_table(target, scores)
    return metrics


def train_brfss_candidate(
    output_dir: Path = Path("artifacts/diabetes_brfss/v0.1.0_candidate"),
) -> dict[str, Any]:
    """Train and report a gated candidate from frozen 2023/2024 BRFSS files."""
    development = parse_brfss_diabetes_data(2023)
    external = parse_brfss_diabetes_data(2024)
    x_train, x_validation, x_test, y_train, y_validation, y_test = create_leakage_safe_split(
        development[FEATURE_COLUMNS], development["target"], test_size=0.20, val_size=0.10,
        random_seed=RANDOM_SEED,
    )
    candidates = {
        "logistic_regression": Pipeline([
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
            ("classifier", LogisticRegression(max_iter=2_000, random_state=RANDOM_SEED)),
        ]),
        "random_forest_depth_4": Pipeline([
            ("imputer", SimpleImputer(strategy="median")),
            ("classifier", RandomForestClassifier(
                n_estimators=200, max_depth=4, min_samples_leaf=50,
                random_state=RANDOM_SEED, class_weight="balanced_subsample", n_jobs=-1,
            )),
        ]),
    }
    validation_results: dict[str, dict[str, Any]] = {}
    fitted: dict[str, Pipeline] = {}
    for name, pipeline in candidates.items():
        pipeline.fit(x_train, y_train)
        fitted[name] = pipeline
        validation_results[name] = _evaluate(pipeline, x_validation, y_validation)

    selected_name = max(validation_results, key=lambda name: validation_results[name]["roc_auc"])
    selected = fitted[selected_name]
    held_out_test = _evaluate(selected, x_test, y_test)
    external_evaluation = _evaluate(selected, external[FEATURE_COLUMNS], external["target"])

    output_dir.mkdir(parents=True, exist_ok=True)
    artifact_path = output_dir / "model_pipeline.joblib"
    joblib.dump(selected, artifact_path)
    artifact_sha256 = hashlib.sha256(artifact_path.read_bytes()).hexdigest()
    background_sample = x_train.sample(n=min(300, len(x_train)), random_state=RANDOM_SEED)
    report: dict[str, Any] = {
        "domain_key": "diabetes_brfss_candidate",
        "version": VERSION,
        "publication_status": "gated_research_candidate",
        "target": "Self-reported clinician-diagnosed diabetes status at interview",
        "target_definition": "DIABETE4=1 versus DIABETE4=3; pregnancy-only, borderline, and unknown responses excluded.",
        "input_contract": FEATURE_COLUMNS,
        "development_data": "CDC BRFSS 2023 annual public-use file",
        "external_data": "CDC BRFSS 2024 annual public-use file",
        "split_protocol": "Stratified 70/10/20 split in 2023; preprocessing fitted on training data only.",
        "selection_criterion": "Validation ROC-AUC among two predeclared candidates only.",
        "threshold_policy": "Fixed 0.50 descriptive threshold; not approved for personal classification.",
        "random_seed": RANDOM_SEED,
        "validation_results": validation_results,
        "selected_model": selected_name,
        "held_out_test": held_out_test,
        "external_evaluation": external_evaluation,
        "train_features_sample": background_sample.to_dict(orient="records"),
        "artifact_sha256": artifact_sha256,
        "calibration_status": "raw_scores_assessed_not_approved",
        "uncertainty_status": "full_sample_confidence_intervals_pending_review",
        "release_decision": "in_review_do_not_enable_in_ui",
    }
    (output_dir / "evaluation_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


if __name__ == "__main__":
    result = train_brfss_candidate()
    selected = result["selected_model"]
    print(json.dumps({
        "selected_model": selected,
        "validation_roc_auc": result["validation_results"][selected]["roc_auc"],
        "held_out_test_roc_auc": result["held_out_test"]["roc_auc"],
        "external_roc_auc": result["external_evaluation"]["roc_auc"],
        "release_decision": result["release_decision"],
    }, indent=2))
