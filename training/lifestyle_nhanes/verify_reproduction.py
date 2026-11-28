"""Rebuild Lifestyle in an isolated directory and compare with the registered run."""

import argparse
import hashlib
import json
import platform
import tempfile
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import sklearn

from training.lifestyle_nhanes import train_candidate as training

EXPECTED_SHA256 = "f80ba1b94b56a4fb08a3aeb4fab228a9f672d9d3c6c5b889cce9b951bb6c8a0e"


def read_report(path):
    return json.loads(path.read_text(encoding="utf-8"))


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def require_equal(actual, expected, label):
    if actual != expected:
        raise ValueError(f"Reproduction mismatch: {label}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fresh-sources", action="store_true", help="Download CDC inputs without using the local cache.")
    parser.add_argument("--report", type=Path, help="Optional path for the aggregate verification output.")
    args = parser.parse_args()
    registered_dir = training.OUTPUT
    expected = read_report(registered_dir / "evaluation_report.json")
    observed_versions = {
        "python": platform.python_version(), "sklearn": sklearn.__version__,
        "pandas": pd.__version__, "numpy": np.__version__, "joblib": joblib.__version__,
    }
    require_equal(observed_versions, expected["versions"], f"software versions; use {expected['versions']}")
    require_equal(expected["artifact_sha256"], EXPECTED_SHA256, "registered report artifact checksum")
    require_equal(sha256(registered_dir / "model_pipeline.joblib"), EXPECTED_SHA256, "registered artifact checksum")
    require_equal(sha256(registered_dir / "split_definitions.json"), expected["split_sha256"], "registered split checksum")

    with tempfile.TemporaryDirectory(prefix="arogya-lifestyle-rebuild-") as tmp:
        training.OUTPUT = Path(tmp) / "candidate"
        if args.fresh_sources:
            training.ROOT = Path(tmp)
            training.RAW = training.ROOT / "data"
        training.main()
        actual = read_report(training.OUTPUT / "evaluation_report.json")
        for key in ("threshold", "source_files", "cohort_flow", "split_sha256", "split_counts", "features", "selected"):
            require_equal(actual[key], expected[key], key)
        scores = {}
        for split in ("internal_test", "historical_evaluation", "historical_complete_case"):
            metric_keys = ("roc_auc", "average_precision", "accuracy", "precision", "recall", "specificity", "f1", "brier_score")
            for key in ("n", "positive", "confusion_matrix"):
                require_equal(actual[split][key], expected[split][key], f"{split}.{key}")
            for key in metric_keys:
                np.testing.assert_allclose(actual[split][key], expected[split][key], rtol=0, atol=1e-10)
            observed_bins, expected_bins = actual[split]["reliability_bins"], expected[split]["reliability_bins"]
            require_equal(len(observed_bins), len(expected_bins), f"{split}.reliability_bins length")
            for observed_bin, expected_bin in zip(observed_bins, expected_bins):
                for key in ("lower", "upper", "count"):
                    require_equal(observed_bin[key], expected_bin[key], f"{split}.reliability_bins.{key}")
                for key in ("mean_score", "observed_rate"):
                    np.testing.assert_allclose(observed_bin[key], expected_bin[key], rtol=0, atol=1e-10)
            scores[split] = {key: actual[split][key] for key in ("n", *metric_keys)}
        # Serialization hashes can vary by runtime even when split and results agree.
        result = {
            "status": "rebuild_matched_registered_metrics",
            "counts_as_independent_review": False,
            "source_mode": "fresh_cdc_download" if args.fresh_sources else "local_cache_with_source_checksum_comparison",
            "versions": observed_versions,
            "registered_artifact_sha256": EXPECTED_SHA256,
            "rebuilt_artifact_sha256": actual["artifact_sha256"],
            "split_sha256": actual["split_sha256"],
            "selected": actual["selected"],
            "metrics": scores,
        }
    if args.report:
        with args.report.open("x", encoding="utf-8") as out:
            out.write(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
