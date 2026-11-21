"""CDC/NCHS NHANES parser for the gated all-adult diabetes candidate.

This candidate is deliberately separate from the registered Pima module.  It
creates an *undiagnosed laboratory-defined diabetes* research label from NHANES
questionnaire and laboratory fields, while returning only non-laboratory model
inputs.  It is not an inference service and must not enable a public score.
"""

from __future__ import annotations

import urllib.request
from pathlib import Path
from typing import Dict

import numpy as np
import pandas as pd

from src.healthintel.domain.lifestyle_parser import verify_xpt_file


NHANES_2021_2023_URLS = {
    "DEMO": "https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2021/DataFiles/DEMO_L.xpt",
    "BMX": "https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2021/DataFiles/BMX_L.xpt",
    "BPXO": "https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2021/DataFiles/BPXO_L.xpt",
    "DIQ": "https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2021/DataFiles/DIQ_L.xpt",
    "FASTQX": "https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2021/DataFiles/FASTQX_L.xpt",
    "GHB": "https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2021/DataFiles/GHB_L.xpt",
    "GLU": "https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2021/DataFiles/GLU_L.xpt",
    "SMQ": "https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2021/DataFiles/SMQ_L.xpt",
    "PAQ": "https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2021/DataFiles/PAQ_L.xpt",
}

NHANES_2017_2020_URLS = {
    "DEMO": "https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2017/DataFiles/P_DEMO.XPT",
    "BMX": "https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2017/DataFiles/P_BMX.XPT",
    "BPXO": "https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2017/DataFiles/P_BPXO.XPT",
    "DIQ": "https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2017/DataFiles/P_DIQ.XPT",
    "FASTQX": "https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2017/DataFiles/P_FASTQX.XPT",
    "GHB": "https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2017/DataFiles/P_GHB.XPT",
    "GLU": "https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2017/DataFiles/P_GLU.XPT",
    "SMQ": "https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2017/DataFiles/P_SMQ.XPT",
    "PAQ": "https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2017/DataFiles/P_PAQ.XPT",
}

FEATURE_COLUMNS = [
    "age_years",
    "recorded_sex",
    "bmi",
    "waist_circumference_cm",
    "systolic_bp_mmhg",
    "diastolic_bp_mmhg",
    "current_smoker",
    "sedentary_minutes_day",
]

_PROHIBITED_INPUT_COLUMNS = {
    "SEQN",
    "DIQ010",
    "LBXGLU",
    "LBXGH",
    "PHAFSTHR",
    "prior_diabetes_diagnosis",
    "target",
}


def download_all_adult_diabetes_files(
    cache_dir: Path = Path("data/raw/diabetes_all_adult/nhanes_2021_2023"),
    urls: Dict[str, str] = NHANES_2021_2023_URLS,
) -> Dict[str, Path]:
    """Download the documented official XPT files, rejecting HTML/error pages."""
    cache_dir.mkdir(parents=True, exist_ok=True)
    paths: Dict[str, Path] = {}

    for key, url in urls.items():
        file_path = cache_dir / url.rsplit("/", 1)[-1]
        if file_path.exists() and verify_xpt_file(file_path):
            paths[key] = file_path
            continue

        request = urllib.request.Request(
            url, headers={"User-Agent": "ArogyaDrishti-research-parser"}
        )
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                content = response.read()
        except Exception as error:
            raise FileNotFoundError(f"Could not download official NHANES file {key}: {error}") from error

        if b"<html" in content[:512].lower() or b"<!doctype" in content[:512].lower():
            raise ValueError(f"NHANES download for {key} was HTML, not an XPT file.")

        temporary_path = cache_dir / f"{key}_temporary.XPT"
        temporary_path.write_bytes(content)
        if not verify_xpt_file(temporary_path):
            temporary_path.unlink(missing_ok=True)
            raise ValueError(f"NHANES download for {key} failed XPT validation.")
        temporary_path.replace(file_path)
        paths[key] = file_path

    return paths


def _read_xpt(path: Path) -> pd.DataFrame:
    # Pandas on the supported Python 3.14 environment does not recognise the
    # historical ``encoding="infer"`` value for XPORT files.  NHANES variable
    # names and categorical codes used here are ASCII-compatible.
    frame = pd.read_sas(path, format="xport", encoding="utf-8")
    if "SEQN" not in frame.columns:
        raise ValueError(f"NHANES file {path.name} does not contain SEQN.")
    frame["SEQN"] = pd.to_numeric(frame["SEQN"], errors="coerce")
    return frame


def _numeric(frame: pd.DataFrame, column: str) -> pd.Series:
    if column not in frame.columns:
        return pd.Series(np.nan, index=frame.index, dtype=float)
    return pd.to_numeric(frame[column], errors="coerce")


def _mean_valid(frame: pd.DataFrame, columns: list[str], minimum: float, maximum: float) -> pd.Series:
    values = pd.DataFrame({_column: _numeric(frame, _column) for _column in columns})
    return values.where(values.ge(minimum) & values.le(maximum)).mean(axis=1)


def _current_smoker(frame: pd.DataFrame) -> pd.Series:
    """Return 1=current smoker, 0=not current smoker, NaN=unknown/refused."""
    ever = _numeric(frame, "SMQ020").replace({7: np.nan, 9: np.nan})
    current = _numeric(frame, "SMQ040").replace({7: np.nan, 9: np.nan})
    result = pd.Series(np.nan, index=frame.index, dtype=float)
    result.loc[ever == 2] = 0.0
    result.loc[(ever == 1) & current.isin([1, 2])] = 1.0
    result.loc[(ever == 1) & (current == 3)] = 0.0
    return result


def parse_all_adult_diabetes_development_data(
    cache_dir: Path = Path("data/raw/diabetes_all_adult/nhanes_2021_2023"),
) -> pd.DataFrame:
    """Return the frozen development table for the gated all-adult candidate.

    Positive labels are adults who report no prior diabetes diagnosis and have
    fasting plasma glucose >=126 mg/dL or A1C >=6.5%.  Negatives must report no
    prior diagnosis and have both laboratory measurements below those cutoffs.
    Neither the questionnaire response nor any laboratory/label field is
    returned as a model input.
    """
    return _parse_all_adult_diabetes_data(
        download_all_adult_diabetes_files(cache_dir, NHANES_2021_2023_URLS)
    )


def parse_all_adult_diabetes_external_data(
    cache_dir: Path = Path("data/raw/diabetes_all_adult/nhanes_2017_2020"),
) -> pd.DataFrame:
    """Return the predeclared, separately downloaded 2017–March 2020 cohort."""
    return _parse_all_adult_diabetes_data(
        download_all_adult_diabetes_files(cache_dir, NHANES_2017_2020_URLS)
    )


def _parse_all_adult_diabetes_data(paths: Dict[str, Path]) -> pd.DataFrame:
    """Parse a harmonised NHANES cycle after its source files are validated."""
    frames = {key: _read_xpt(path) for key, path in paths.items()}

    data = frames["DEMO"]
    for key in ("BMX", "BPXO", "DIQ", "FASTQX", "GHB", "GLU", "SMQ", "PAQ"):
        data = data.merge(frames[key], on="SEQN", how="left", suffixes=("", f"_{key}"))

    age = _numeric(data, "RIDAGEYR")
    data = data.loc[age >= 20].copy()

    diagnosis = _numeric(data, "DIQ010").replace({7: np.nan, 9: np.nan})
    data["prior_diabetes_diagnosis"] = diagnosis.map({1: 1.0, 2: 0.0})
    fasting_hours = _numeric(data, "PHAFSTHR")
    fasting_glucose = _numeric(data, "LBXGLU").where(fasting_hours.between(8, 24))
    a1c = _numeric(data, "LBXGH")

    eligible = data["prior_diabetes_diagnosis"].eq(0)
    positive = eligible & ((fasting_glucose >= 126) | (a1c >= 6.5))
    negative = eligible & fasting_glucose.notna() & a1c.notna() & (fasting_glucose < 126) & (a1c < 6.5)
    data["target"] = np.where(positive, 1.0, np.where(negative, 0.0, np.nan))

    data["age_years"] = _numeric(data, "RIDAGEYR")
    sex = _numeric(data, "RIAGENDR")
    data["recorded_sex"] = sex.map({1: 1.0, 2: 0.0})
    data["bmi"] = _numeric(data, "BMXBMI").where(lambda value: value.between(10, 80))
    data["waist_circumference_cm"] = _numeric(data, "BMXWAIST").where(
        lambda value: value.between(30, 250)
    )
    data["systolic_bp_mmhg"] = _mean_valid(
        data, ["BPXOSY1", "BPXOSY2", "BPXOSY3"], 50, 300
    )
    data["diastolic_bp_mmhg"] = _mean_valid(
        data, ["BPXODI1", "BPXODI2", "BPXODI3"], 30, 200
    )
    data["current_smoker"] = _current_smoker(data)
    sedentary = _numeric(data, "PAD680")
    data["sedentary_minutes_day"] = sedentary.where(sedentary.between(0, 1_440))

    if _PROHIBITED_INPUT_COLUMNS.intersection(FEATURE_COLUMNS):
        raise ValueError("Leakage guard failed: a prohibited field appears in the feature schema.")

    model_data = data.loc[data["target"].notna(), FEATURE_COLUMNS + ["target"]].copy()
    model_data["target"] = model_data["target"].astype(int)
    if model_data.empty or model_data["target"].nunique() != 2:
        raise ValueError("The development cohort does not contain both target classes.")
    return model_data
