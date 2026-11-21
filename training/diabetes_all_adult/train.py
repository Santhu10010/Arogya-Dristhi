"""Offline training workflow for the gated all-adult diabetes candidate.

This script is deliberately independent of ``training/diabetes/train.py`` and
never updates the registered Pima artifact, any public manifest, or UI route.
It selects between two predeclared pipelines on a validation split, reports one
external NHANES evaluation, and saves an explicitly gated candidate artifact.
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path
from typing import Any, Dict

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

from src.healthintel.domain.all_adult_diabetes_parser import (
    FEATURE_COLUMNS,
    parse_all_adult_diabetes_development_data,
    parse_all_adult_diabetes_external_data,
)
from training.common import compute_evaluation_metrics, create_leakage_safe_split


VERSION = "0.1.0-candidate"
RANDOM_SEED = 42
THRESHOLD = 0.5


def _reliability_table(y_true: pd.Series, scores: np.ndarray, bins: int = 10) -> list[Dict[str, Any]]:
    """Return a descriptive reliability table; it is not a calibration claim."""
    frame = pd.DataFrame({"outcome": y_true.to_numpy(), "score": scores})
    frame["bin"] = pd.cut(frame["score"], bins=np.linspace(0, 1, bins + 1), include_lowest=True)
    summary = frame.groupby("bin", observed=False).agg(
        count=("outcome", "size"), mean_score=("score", "mean"), observed_rate=("outcome", "mean")
    )
    return [
        {
            "score_range": str(interval),
            "count": int(row["count"]),
            "mean_score": None if pd.isna(row["mean_score"]) else float(row["mean_score"]),
            "observed_rate": None if pd.isna(row["observed_rate"]) else float(row["observed_rate"]),
        }
        for interval, row in summary.iterrows()
    ]


def _evaluate(pipeline: Pipeline, features: pd.DataFrame, target: pd.Series) -> Dict[str, Any]:
    scores = pipeline.predict_proba(features)[:, 1]
    predictions = (scores >= THRESHOLD).astype(int)
    groups = {
        "age_20_39": (features["age_years"] >= 20) & (features["age_years"] <= 39),
        "age_40_59": (features["age_years"] >= 40) & (features["age_years"] <= 59),
        "age_60_plus": features["age_years"] >= 60,
        "recorded_sex_female": features["recorded_sex"] == 0,
        "recorded_sex_male": features["recorded_sex"] == 1,
    }
    metrics = compute_evaluation_metrics(
        target.to_numpy(), predictions, scores, feature_groups=groups, compute_ci=True
    )
    metrics["threshold"] = THRESHOLD
    metrics["reliability_table"] = _reliability_table(target, scores)
    return metrics


def train_all_adult_diabetes_candidate(
    output_dir: Path = Path("artifacts/diabetes_all_adult/v0.1.0_candidate"),
) -> Dict[str, Any]:
    """Train a non-published candidate and return its evidence report."""
    development = parse_all_adult_diabetes_development_data()
    external = parse_all_adult_diabetes_external_data()
    development_features = development[FEATURE_COLUMNS]
    development_target = development["target"]

    x_train, x_validation, x_test, y_train, y_validation, y_test = create_leakage_safe_split(
        development_features,
        development_target,
        test_size=0.20,
        val_size=0.10,
        random_seed=RANDOM_SEED,
    )

    candidates = {
        "logistic_regression": Pipeline(
            [
                ("imputer", SimpleImputer(strategy="median")),
                ("scaler", StandardScaler()),
                ("classifier", LogisticRegression(max_iter=2_000, random_state=RANDOM_SEED)),
            ]
        ),
        "random_forest_depth_4": Pipeline(
            [
                ("imputer", SimpleImputer(strategy="median")),
                (
                    "classifier",
                    RandomForestClassifier(
                        n_estimators=300,
                        max_depth=4,
                        min_samples_leaf=10,
                        random_state=RANDOM_SEED,
                        class_weight="balanced",
                    ),
                ),
            ]
        ),
    }

    validation_results: Dict[str, Dict[str, Any]] = {}
    fitted_candidates: Dict[str, Pipeline] = {}
    for name, pipeline in candidates.items():
        pipeline.fit(x_train, y_train)
        fitted_candidates[name] = pipeline
        validation_results[name] = _evaluate(pipeline, x_validation, y_validation)

    selected_name = max(
        validation_results,
        key=lambda name: validation_results[name].get("roc_auc") or float("-inf"),
    )
    selected_pipeline = fitted_candidates[selected_name]
    held_out_test = _evaluate(selected_pipeline, x_test, y_test)
    external_evaluation = _evaluate(selected_pipeline, external[FEATURE_COLUMNS], external["target"])

    output_dir.mkdir(parents=True, exist_ok=True)
    artifact_path = output_dir / "model_pipeline.joblib"
    joblib.dump(selected_pipeline, artifact_path)
    artifact_sha256 = hashlib.sha256(artifact_path.read_bytes()).hexdigest()

    report: Dict[str, Any] = {
        "domain_key": "diabetes_all_adult_candidate",
        "version": VERSION,
        "publication_status": "gated_research_candidate",
        "target": "Potential undiagnosed laboratory-defined diabetes status at examination",
        "target_definition": (
            "No reported prior diabetes diagnosis, with fasting plasma glucose >=126 mg/dL "
            "or A1C >=6.5%; negatives have no prior diagnosis and both measurements below cutoff."
        ),
        "input_contract": FEATURE_COLUMNS,
        "prohibited_input_categories": [
            "participant identifier",
            "diabetes questionnaire answer",
            "fasting plasma glucose",
            "A1C",
            "insulin",
            "derived label fields",
        ],
        "development_data": "CDC/NCHS NHANES August 2021–August 2023",
        "external_data": "CDC/NCHS NHANES 2017–March 2020 pre-pandemic",
        "split_protocol": "Stratified 70/10/20 development split; preprocessing fitted on train only.",
        "random_seed": RANDOM_SEED,
        "selection_criterion": "Validation ROC-AUC among two predeclared candidates only.",
        "threshold_policy": "Fixed 0.5 descriptive threshold; not approved for user-facing classification.",
        "validation_results": validation_results,
        "selected_model": selected_name,
        "held_out_test": held_out_test,
        "external_evaluation": external_evaluation,
        "calibration_status": "assessed_with_brier_and_reliability_table_not_approved",
        "artifact_sha256": artifact_sha256,
        "release_decision": "in_review_do_not_enable_in_ui",
    }
    (output_dir / "evaluation_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


if __name__ == "__main__":
    result = train_all_adult_diabetes_candidate()
    print(json.dumps({
        "selected_model": result["selected_model"],
        "validation_roc_auc": result["validation_results"][result["selected_model"]]["roc_auc"],
        "test_roc_auc": result["held_out_test"]["roc_auc"],
        "external_roc_auc": result["external_evaluation"]["roc_auc"],
        "release_decision": result["release_decision"],
    }, indent=2))
