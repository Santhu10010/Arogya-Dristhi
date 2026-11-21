"""Tune BRFSS v0.2 only on the previously unused 2023 train/validation rows.

The 2023 held-out test and the 2024 annual data are deliberately not loaded
here. They were already used by v0.1 and may not guide this new candidate.
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path
from typing import Any

import joblib
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.healthintel.domain.brfss_diabetes_parser import ENHANCED_FEATURE_COLUMNS, parse_brfss_diabetes_data
from training.common import compute_evaluation_metrics, create_leakage_safe_split


RANDOM_SEED = 42
VERSION = "0.2.0-candidate"


def _metrics(pipeline: Pipeline, features, target) -> dict[str, Any]:
    scores = pipeline.predict_proba(features)[:, 1]
    # This threshold exists only for reproducible cohort reporting, never a UI decision.
    predicted = (scores >= 0.50).astype(int)
    return compute_evaluation_metrics(target.to_numpy(), predicted, scores, compute_ci=False)


def tune_v2_candidate(output_dir: Path = Path("artifacts/diabetes_brfss/v0.2.0_candidate")) -> dict[str, Any]:
    """Select v0.2 by validation ROC-AUC without touching spent evaluations."""
    source = parse_brfss_diabetes_data(2023, feature_set="enhanced", include_survey_weight=True)
    features = source[ENHANCED_FEATURE_COLUMNS]
    target = source["target"]
    x_train, x_validation, _x_spent_test, y_train, y_validation, _y_spent_test = create_leakage_safe_split(
        features, target, test_size=0.20, val_size=0.10, random_seed=RANDOM_SEED
    )
    candidates = {
        "logistic_regression_c_0_1": Pipeline([
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
            ("classifier", LogisticRegression(C=0.1, max_iter=2_000, random_state=RANDOM_SEED)),
        ]),
        "logistic_regression_c_1": Pipeline([
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
            ("classifier", LogisticRegression(C=1.0, max_iter=2_000, random_state=RANDOM_SEED)),
        ]),
        "random_forest_depth_4": Pipeline([
            ("imputer", SimpleImputer(strategy="median")),
            ("classifier", RandomForestClassifier(
                n_estimators=200, max_depth=4, min_samples_leaf=50, random_state=RANDOM_SEED,
                class_weight="balanced_subsample", n_jobs=-1,
            )),
        ]),
    }
    validation_results: dict[str, dict[str, Any]] = {}
    fitted: dict[str, Pipeline] = {}
    for name, pipeline in candidates.items():
        pipeline.fit(x_train, y_train)
        fitted[name] = pipeline
        validation_results[name] = _metrics(pipeline, x_validation, y_validation)

    selected_name = max(validation_results, key=lambda name: validation_results[name]["roc_auc"])
    selected = fitted[selected_name]
    # Refitting on the 80% development rows is allowed; the 20% spent test rows stay excluded.
    selected.fit(features.loc[x_train.index.union(x_validation.index)], target.loc[x_train.index.union(x_validation.index)])
    output_dir.mkdir(parents=True, exist_ok=True)
    artifact_path = output_dir / "model_pipeline.joblib"
    joblib.dump(selected, artifact_path)
    report = {
        "domain_key": "diabetes_brfss_candidate",
        "version": VERSION,
        "publication_status": "gated_research_candidate",
        "target": "Self-reported clinician-diagnosed diabetes status at interview",
        "input_contract": ENHANCED_FEATURE_COLUMNS,
        "development_data": "CDC BRFSS 2023 annual public-use file; original 80% train/validation portion only",
        "excluded_data": "Original 2023 held-out test and all 2024 data were not loaded for v0.2 tuning.",
        "selection_criterion": "Validation ROC-AUC among three predeclared candidates only.",
        "validation_results": validation_results,
        "selected_model": selected_name,
        "population_summary": {
            "unweighted_records": int(len(source)),
            "weighted_recorded_diabetes_prevalence": float(
                np.average(source["target"], weights=source["survey_weight"].fillna(0))
            ),
        },
        "artifact_sha256": hashlib.sha256(artifact_path.read_bytes()).hexdigest(),
        "next_required_evaluation": "Untouched BRFSS 2025 annual public-use file",
        "release_decision": "in_review_do_not_enable_in_ui",
    }
    (output_dir / "tuning_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


if __name__ == "__main__":
    result = tune_v2_candidate()
    selected = result["selected_model"]
    print(json.dumps({
        "selected_model": selected,
        "validation_roc_auc": result["validation_results"][selected]["roc_auc"],
        "release_decision": result["release_decision"],
    }, indent=2))
