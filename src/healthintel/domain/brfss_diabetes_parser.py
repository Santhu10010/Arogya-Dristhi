"""Public BRFSS parser for the proposed all-adult diabetes-status demo.

The label is self-reported clinician-diagnosed diabetes at the survey, not
future onset or a clinical diagnosis.  This module is offline-only until the
artifact, evaluation, and manifest review are complete.
"""

from __future__ import annotations

import io
import urllib.request
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd


BRFSS_XPT_URLS = {
    2023: "https://www.cdc.gov/brfss/annual_data/2023/files/LLCP2023XPT.zip",
    2024: "https://www.cdc.gov/brfss/annual_data/2024/files/LLCP2024XPT.zip",
    2025: "https://www.cdc.gov/brfss/annual_data/2025/files/LLCP2025XPT.zip",
}

FEATURE_COLUMNS = [
    "age_group",
    "recorded_sex",
    "bmi_category",
    "current_smoker",
    "leisure_time_activity",
]
ENHANCED_FEATURE_COLUMNS = [
    "age_group",
    "recorded_sex",
    "bmi",
    "current_smoker",
    "leisure_time_activity",
    "general_health",
    "physical_unhealthy_days",
    "mental_unhealthy_days",
]
# The 2024 public BRFSS file removed BPHIGH6.  Retain only fields present in
# both the 2023 development and 2024 time-separated evaluation datasets.
RAW_COLUMNS = [
    "DIABETE4", "_AGEG5YR", "_SEX", "_BMI5CAT", "_BMI5", "_RFSMOK3", "EXERANY2",
    "GENHLTH", "PHYSHLTH", "MENTHLTH", "_LLCPWT",
]


def download_brfss_xpt(year: int, cache_dir: Path = Path("data/raw/diabetes_brfss")) -> Path:
    """Download and extract a CDC BRFSS SAS transport file after ZIP validation."""
    if year not in BRFSS_XPT_URLS:
        raise ValueError(f"Unsupported BRFSS year: {year}")
    cache_dir.mkdir(parents=True, exist_ok=True)
    xpt_path = cache_dir / f"LLCP{year}.XPT"
    if xpt_path.exists() and xpt_path.stat().st_size > 0:
        return xpt_path

    manual_zip = cache_dir / f"LLCP{year}XPT.zip"
    if manual_zip.exists() and zipfile.is_zipfile(manual_zip):
        with zipfile.ZipFile(manual_zip) as archive:
            names = [name for name in archive.namelist() if name.rstrip().lower().endswith(".xpt")]
            if len(names) != 1:
                raise ValueError(f"Expected exactly one XPT file in {manual_zip.name}.")
            with archive.open(names[0]) as source, xpt_path.open("wb") as destination:
                destination.write(source.read())
        return xpt_path

    request = urllib.request.Request(
        BRFSS_XPT_URLS[year], headers={"User-Agent": "Mozilla/5.0 ArogyaDrishti-academic-demo"}
    )
    try:
        with urllib.request.urlopen(request, timeout=180) as response:
            content = response.read()
    except Exception as error:
        raise FileNotFoundError(
            f"CDC blocked the automated BRFSS {year} download ({error}). Download "
            f"{BRFSS_XPT_URLS[year]} in a browser and place the ZIP at {manual_zip}."
        ) from error
    if not zipfile.is_zipfile(io.BytesIO(content)):
        raise ValueError(f"CDC BRFSS {year} download was not a valid ZIP archive.")
    with zipfile.ZipFile(io.BytesIO(content)) as archive:
        names = [name for name in archive.namelist() if name.rstrip().lower().endswith(".xpt")]
        if len(names) != 1:
            raise ValueError(f"Expected exactly one XPT file in CDC BRFSS {year} archive.")
        with archive.open(names[0]) as source, xpt_path.open("wb") as destination:
            destination.write(source.read())
    return xpt_path


def _normalise_chunk(chunk: pd.DataFrame) -> pd.DataFrame:
    """Construct the frozen no-leakage feature table from one XPT chunk."""
    absent = set(RAW_COLUMNS).difference(chunk.columns)
    if absent:
        raise ValueError(f"BRFSS file is missing required fields: {sorted(absent)}")
    raw = chunk[RAW_COLUMNS].apply(pd.to_numeric, errors="coerce")
    label = raw["DIABETE4"].map({1: 1.0, 3: 0.0})

    output = pd.DataFrame(index=raw.index)
    output["age_group"] = raw["_AGEG5YR"].where(raw["_AGEG5YR"].between(1, 13))
    output["recorded_sex"] = raw["_SEX"].map({1: 1.0, 2: 0.0})
    output["bmi_category"] = raw["_BMI5CAT"].where(raw["_BMI5CAT"].between(1, 4))
    # BRFSS _BMI5 stores BMI multiplied by 100; 9999 is the missing code.
    output["bmi"] = (raw["_BMI5"] / 100).where(raw["_BMI5"].between(1_000, 9_998))
    # CDC _RFSMOK3: 1=no, 2=yes, 9=unknown/refused/missing.
    output["current_smoker"] = raw["_RFSMOK3"].map({1: 0.0, 2: 1.0})
    output["leisure_time_activity"] = raw["EXERANY2"].map({1: 1.0, 2: 0.0})
    # 1=excellent through 5=poor; 7/9 are unknown/refused.
    output["general_health"] = raw["GENHLTH"].where(raw["GENHLTH"].between(1, 5))
    # 88 means zero days; 77/99 are unknown/refused.
    for raw_name, output_name in [
        ("PHYSHLTH", "physical_unhealthy_days"),
        ("MENTHLTH", "mental_unhealthy_days"),
    ]:
        output[output_name] = raw[raw_name].where(raw[raw_name].between(1, 30))
        output.loc[raw[raw_name] == 88, output_name] = 0.0
    output["survey_weight"] = raw["_LLCPWT"].where(raw["_LLCPWT"] > 0)
    output["target"] = label
    return output.loc[output["target"].notna()].copy()


def parse_brfss_diabetes_data(
    year: int,
    cache_dir: Path = Path("data/raw/diabetes_brfss"),
    *,
    feature_set: str = "baseline",
    include_survey_weight: bool = False,
) -> pd.DataFrame:
    """Read one annual file using the baseline or explicitly enhanced schema."""
    feature_sets = {"baseline": FEATURE_COLUMNS, "enhanced": ENHANCED_FEATURE_COLUMNS}
    if feature_set not in feature_sets:
        raise ValueError(f"Unsupported BRFSS feature set: {feature_set}")
    xpt_path = download_brfss_xpt(year, cache_dir)
    chunks = pd.read_sas(xpt_path, format="xport", encoding="utf-8", chunksize=50_000)
    result = pd.concat((_normalise_chunk(chunk) for chunk in chunks), ignore_index=True)
    result["target"] = result["target"].astype(int)
    if result["target"].nunique() != 2:
        raise ValueError("BRFSS cohort does not contain both target classes.")
    columns = feature_sets[feature_set] + (["survey_weight"] if include_survey_weight else []) + ["target"]
    return result[columns]
