"""Build aggregate score distributions for the three registered evaluation cohorts."""

import hashlib
import json
from io import BytesIO
from urllib.request import urlopen

import numpy as np
import pandas as pd
import yaml
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import train_test_split

from training.diabetes_brfss.older_years import ROOT, obtain, prepare
from training.evaluate_frozen_models import CLEVELAND_URL, frozen_pipeline
from training.lifestyle_nhanes.train_candidate import FEATURES as LIFESTYLE_FEATURES, cohort


def load_model(domain):
    manifest = yaml.safe_load((ROOT / "config/modules" / f"{domain}.yaml").read_text(encoding="utf-8"))
    model = manifest["model"]
    artifact_dir = (ROOT / "artifacts" / model["artifact_uri"]).parent
    checksum = model["artifact_sha256"]
    return frozen_pipeline(artifact_dir, checksum), checksum


def distribution(domain, label, pipeline, checksum, x, y, expected_auc, expected_n, source):
    scores = pipeline.predict_proba(x)[:, 1]
    np.testing.assert_allclose(roc_auc_score(y, scores), expected_auc, atol=1e-10, rtol=0)
    if len(scores) != expected_n or not np.isfinite(scores).all() or (scores < 0).any() or (scores > 1).any():
        raise ValueError(f"{domain}: unexpected reference cohort or scores")
    # Round to 0.001 before comparison. Only histogram counts are saved.
    bins = np.floor(scores * 1000 + 0.5).astype(int)
    return {
        "artifact_sha256": checksum,
        "cohort_label": label,
        "sample_count": len(scores),
        "source": source,
        "counts": np.bincount(bins, minlength=1001).tolist(),
    }


def cleveland_reference():
    pipeline, checksum = load_model("cardiovascular")
    report = json.loads((ROOT / "model_cards/evidence/cardiovascular_v1.0.0_calibration.json").read_text())
    with urlopen(CLEVELAND_URL, timeout=30) as response:
        raw = response.read()
    if hashlib.sha256(raw).hexdigest() != report["source"]["sha256"]:
        raise ValueError("Cleveland source checksum does not match the verified holdout")
    data = pd.read_csv(BytesIO(raw), header=None, na_values="?").dropna(how="all")
    data.columns = [*pipeline.feature_names_in_, "num"]
    labels = data.pop("num").gt(0)
    _, test = train_test_split(data.index, test_size=0.2, random_state=42, stratify=labels)
    return distribution(
        "cardiovascular", "Cleveland heart-disease study holdout", pipeline, checksum,
        data.loc[test], labels.loc[test], report["test"]["roc_auc"], report["test"]["sample_count"],
        report["source"],
    )


def brfss_reference():
    pipeline, checksum = load_model("diabetes")
    report = json.loads((ROOT / "model_cards/evidence/diabetes_v0.3.0_temporal_2025.json").read_text())
    raw, source = obtain(2025)
    if source != report["source"]:
        raise ValueError("BRFSS source checksum does not match the verified evaluation")
    x, y = prepare(raw)
    return distribution(
        "diabetes", "BRFSS 2025 adult survey", pipeline, checksum,
        x, y, report["test"]["roc_auc"], report["test"]["sample_count"], source,
    )


def lifestyle_reference():
    pipeline, checksum = load_model("lifestyle")
    report_path = ROOT / "artifacts/lifestyle/v3.0.0_candidate/evaluation_report.json"
    report = json.loads(report_path.read_text(encoding="utf-8"))
    participants, source, _ = cohort(2017)
    if source != report["source_files"]["historical"]:
        raise ValueError("NHANES source checksums do not match the verified historical evaluation")
    evaluation = report["historical_evaluation"]
    return distribution(
        "lifestyle", "NHANES 2017–March 2020 adult survey", pipeline, checksum,
        participants[LIFESTYLE_FEATURES], participants.target, evaluation["roc_auc"],
        evaluation["n"], source,
    )


def main():
    references = {
        "cardiovascular": cleveland_reference(),
        "diabetes": brfss_reference(),
        "lifestyle": lifestyle_reference(),
    }
    path = ROOT / "config/study_comparisons.json"
    path.write_text(json.dumps(references, separators=(",", ":"), ensure_ascii=False) + "\n", encoding="utf-8")
    for domain, reference in references.items():
        print(f"{domain}: verified {reference['sample_count']:,} scores in {reference['cohort_label']}", flush=True)


if __name__ == "__main__":
    main()
