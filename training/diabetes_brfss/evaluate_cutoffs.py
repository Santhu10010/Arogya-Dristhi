"""Compare academic-demo cutoffs for the frozen React and Streamlit models."""

import argparse
import json
from pathlib import Path

import numpy as np
import sklearn
import yaml
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
    roc_curve,
)

from src.healthintel.domain.brfss_diabetes_parser import RAW_COLUMNS, _normalise_chunk
from training.diabetes_brfss.older_years import FEATURES, NEEDED, ROOT, obtain, prepare
from training.evaluate_frozen_models import frozen_pipeline

SELECTION_YEAR = 2024
EVALUATION_YEAR = 2025
SPECIFICITY_FLOOR = 0.90


def prepare_streamlit(raw):
    prepared = _normalise_chunk(raw)
    return prepared[FEATURES], prepared["target"].astype(int)


def select_cutoff(y, scores):
    false_positive_rate, _, thresholds = roc_curve(y, scores, drop_intermediate=False)
    # The lowest cutoff under the false-positive budget maximizes recall.
    allowed = np.flatnonzero((false_positive_rate <= 1 - SPECIFICITY_FLOOR + 1e-12) & np.isfinite(thresholds))
    if len(allowed) == 0:
        raise ValueError("No finite cutoff met the development specificity target")
    return float(thresholds[allowed[-1]])


def threshold_metrics(y, scores, cutoff):
    positive = scores >= cutoff
    tn, fp, fn, tp = confusion_matrix(y, positive, labels=[0, 1]).ravel().tolist()
    return {
        "cutoff": float(cutoff),
        "accuracy": accuracy_score(y, positive),
        "precision": precision_score(y, positive, zero_division=0),
        "recall": recall_score(y, positive),
        "specificity": tn / (tn + fp),
        "f1": f1_score(y, positive),
        "confusion_matrix": dict(tn=tn, fp=fp, fn=fn, tp=tp),
    }


def assess(y, scores, original_cutoff, development_cutoff):
    return {
        "n": len(y),
        "positive_count": int(y.sum()),
        "roc_auc": roc_auc_score(y, scores),
        "average_precision": average_precision_score(y, scores),
        "current": threshold_metrics(y, scores, original_cutoff),
        "comparison": threshold_metrics(y, scores, development_cutoff),
    }


def model_configuration(app_root):
    manifest = yaml.safe_load((app_root / "config/modules/diabetes.yaml").read_text(encoding="utf-8"))
    model = manifest["model"]
    folder = (app_root / "artifacts" / model["artifact_uri"]).parent
    return model, folder


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--streamlit-root", type=Path, required=True)
    args = parser.parse_args()
    datasets = {}
    required = tuple(dict.fromkeys([*NEEDED, *RAW_COLUMNS]))
    for year in (SELECTION_YEAR, EVALUATION_YEAR):
        raw, source = obtain(year, columns=required)
        datasets[year] = (raw, source)
    configurations = (
        ("React", ROOT),
        ("Streamlit", args.streamlit_root),
    )
    for edition, app_root in configurations:
        model, folder = model_configuration(app_root)
        if model["version"] == "0.3.0-experimental":
            preprocess = prepare
            reference_path = app_root / "model_cards/evidence/diabetes_v0.3.0_temporal_2025.json"
            reference_key = "test"
        elif model["version"] == "0.2.0-candidate":
            preprocess = prepare_streamlit
            reference_path = folder / "external_2025_evaluation.json"
            reference_key = "metrics"
        else:
            raise ValueError(f"{edition}: no verified preparation for {model['version']}")
        artifact_sha = model["artifact_sha256"]
        pipeline = frozen_pipeline(folder, artifact_sha)
        if list(pipeline.feature_names_in_) != FEATURES:
            raise ValueError(f"{edition} feature contract mismatch")
        original_cutoff = model["threshold_value"]
        dev_x, dev_y = preprocess(datasets[SELECTION_YEAR][0])
        dev_scores = pipeline.predict_proba(dev_x)[:, 1]
        comparison_cutoff = select_cutoff(dev_y, dev_scores)
        test_x, test_y = preprocess(datasets[EVALUATION_YEAR][0])
        test_scores = pipeline.predict_proba(test_x)[:, 1]
        development = assess(dev_y, dev_scores, original_cutoff, comparison_cutoff)
        evaluation = assess(test_y, test_scores, original_cutoff, comparison_cutoff)
        reference = json.loads(reference_path.read_text(encoding="utf-8"))
        expected = reference[reference_key]
        np.testing.assert_allclose(evaluation["roc_auc"], expected["roc_auc"], rtol=0, atol=1e-10)
        if evaluation["current"]["confusion_matrix"] != expected["confusion_matrix"]:
            raise ValueError(f"{edition} original 2025 confusion matrix did not reproduce")
        report = {
            "edition": edition,
            "model_version": model["version"],
            "artifact_sha256": artifact_sha,
            "scikit_learn_version": sklearn.__version__,
            "target": "Self-reported clinician-diagnosed diabetes status, DIABETE4 1 versus 3",
            "selection_cohort": {"year": SELECTION_YEAR, **datasets[SELECTION_YEAR][1]},
            "evaluation_cohort": {"year": EVALUATION_YEAR, **datasets[EVALUATION_YEAR][1]},
            "selection_rule": "On BRFSS 2024, choose the lowest finite score cutoff that yields at least 90% specificity. Apply frozen cutoff to BRFSS 2025.",
            "selection_specificity_floor": SPECIFICITY_FLOOR,
            "development": development,
            "evaluation": evaluation,
            "limitations": [
                "Unweighted survey results for an academic cutoff comparison.",
                "2025 was previously evaluated in this project; it was excluded from this cutoff selection.",
                "Survey-year shift can change achieved specificity.",
                "No artifact, score calibration, or application cutoff was changed. No screening or referral use is established.",
            ],
        }
        path = app_root / "model_cards/evidence/diabetes_cutoff_comparison.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8")
        print(f"{edition}: {path}", flush=True)
        print(json.dumps(evaluation, indent=2), flush=True)


if __name__ == "__main__":
    main()
