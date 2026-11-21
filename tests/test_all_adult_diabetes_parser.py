"""Focused safety tests for the gated all-adult diabetes candidate parser."""

import pandas as pd

from src.healthintel.domain.all_adult_diabetes_parser import (
    FEATURE_COLUMNS,
    _PROHIBITED_INPUT_COLUMNS,
    _current_smoker,
    _mean_valid,
)


def test_candidate_feature_schema_excludes_label_and_laboratory_fields():
    """Laboratory values and diagnosis answers define the label, never an input."""
    assert not _PROHIBITED_INPUT_COLUMNS.intersection(FEATURE_COLUMNS)
    assert "glucose" not in FEATURE_COLUMNS
    assert "a1c" not in FEATURE_COLUMNS


def test_current_smoker_keeps_unknown_answers_missing():
    frame = pd.DataFrame({"SMQ020": [2, 1, 1, 7], "SMQ040": [9, 1, 3, 1]})
    result = _current_smoker(frame)
    assert result.iloc[:3].tolist() == [0.0, 1.0, 0.0]
    assert pd.isna(result.iloc[3])


def test_blood_pressure_mean_drops_out_of_range_readings():
    frame = pd.DataFrame({"BPXSY1": [120, 999], "BPXSY2": [130, 110]})
    result = _mean_valid(frame, ["BPXSY1", "BPXSY2"], 50, 300)
    assert result.tolist() == [125.0, 110.0]


