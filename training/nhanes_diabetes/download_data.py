"""Download the public NHANES files used by the diabetes candidate.

Uses official CDC URLs and creates a checksum manifest. It never transforms,
trains on, or uploads participant data.
"""

from __future__ import annotations

import csv
import hashlib
from datetime import UTC, datetime
from pathlib import Path
from urllib.request import urlopen


PROJECT_ROOT = Path(__file__).resolve().parents[2]
RAW_ROOT = PROJECT_ROOT / "data" / "nhanes_diabetes" / "raw"
CDC_ROOT = "https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public"

FILES: dict[str, tuple[str, tuple[str, ...]]] = {
    "development_2021_2023": (
        "2021",
        ("DEMO_L", "BMX_L", "BPXO_L", "SMQ_L", "PAQ_L", "DIQ_L", "GHB_L", "GLU_L"),
    ),
    "external_2017_2020": (
        "2017",
        ("P_DEMO", "P_BMX", "P_BPXO", "P_SMQ", "P_PAQ", "P_DIQ", "P_GHB", "P_GLU"),
    ),
}


def _download(url: str, destination: Path) -> dict[str, str | int]:
    with urlopen(url, timeout=60) as response:
        content = response.read()
    destination.write_bytes(content)
    return {
        "url": url,
        "bytes": len(content),
        "sha256": hashlib.sha256(content).hexdigest(),
        "retrieved_utc": datetime.now(UTC).isoformat(),
    }


def main() -> None:
    RAW_ROOT.mkdir(parents=True, exist_ok=True)
    rows: list[dict[str, str | int]] = []
    for cohort, (year, stems) in FILES.items():
        cohort_dir = RAW_ROOT / cohort
        cohort_dir.mkdir(parents=True, exist_ok=True)
        for stem in stems:
            filename = f"{stem}.XPT"
            url = f"{CDC_ROOT}/{year}/DataFiles/{filename}"
            destination = cohort_dir / filename
            print(f"Downloading {url}")
            record = _download(url, destination)
            record.update({"cohort": cohort, "file": filename})
            rows.append(record)

    manifest_path = RAW_ROOT / "SHA256SUMS.tsv"
    with manifest_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=["cohort", "file", "url", "bytes", "sha256", "retrieved_utc"],
            delimiter="\t",
        )
        writer.writeheader()
        writer.writerows(rows)
    print(f"Recorded {len(rows)} file checksums in {manifest_path}")


if __name__ == "__main__":
    main()
