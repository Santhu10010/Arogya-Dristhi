"""One-time external evaluation of the frozen BRFSS v0.2 candidate on 2025."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import joblib

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.healthintel.domain.brfss_diabetes_parser import ENHANCED_FEATURE_COLUMNS, parse_brfss_diabetes_data
from training.common import compute_evaluation_metrics


def evaluate_2025(
    candidate_dir: Path = Path("artifacts/diabetes_brfss/v0.2.0_candidate"),
) -> dict:
    """Evaluate once; this must never be used for model or threshold selection."""
    artifact = candidate_dir / "model_pipeline.joblib"
    if not artifact.exists():
        raise FileNotFoundError("Train the v0.2 candidate before evaluating 2025.")
    source = parse_brfss_diabetes_data(2025, feature_set="enhanced", include_survey_weight=True)
    model = joblib.load(artifact)
    scores = model.predict_proba(source[ENHANCED_FEATURE_COLUMNS])[:, 1]
    predictions = (scores >= 0.50).astype(int)
    groups = {
        "age_18_44": source["age_group"].between(1, 5),
        "age_45_64": source["age_group"].between(6, 9),
        "age_65_plus": source["age_group"].between(10, 13),
        "recorded_sex_female": source["recorded_sex"] == 0,
        "recorded_sex_male": source["recorded_sex"] == 1,
    }
    metrics = compute_evaluation_metrics(
        source["target"].to_numpy(), predictions, scores,
        feature_groups=groups, compute_ci=True,
    )
    report = {
        "dataset": "CDC BRFSS 2025 annual public-use file",
        "model_selection_note": "This dataset was not used for training, tuning, or threshold selection.",
        "metrics": metrics,
        "release_decision": "human_review_required_do_not_enable_in_ui",
    }
    (candidate_dir / "external_2025_evaluation.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


if __name__ == "__main__":
    print(json.dumps(evaluate_2025(), indent=2))
