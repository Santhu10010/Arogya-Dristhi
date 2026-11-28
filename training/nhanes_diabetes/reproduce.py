"""Rebuild the candidate and print the generated artifact/report checksums."""

from __future__ import annotations

import hashlib
from pathlib import Path

from train import main


def checksum(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


if __name__ == "__main__":
    main()
    directory = Path(__file__).resolve().parents[2] / "artifacts" / "diabetes_nhanes" / "v0.2.0_candidate"
    for name in ("model_pipeline.joblib", "evaluation_report.json"):
        path = directory / name
        print(f"{name}\t{checksum(path)}")
