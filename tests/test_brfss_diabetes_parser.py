import pandas as pd
import pytest

from src.healthintel.domain.brfss_diabetes_parser import (
    ENHANCED_FEATURE_COLUMNS,
    FEATURE_COLUMNS,
    _normalise_chunk,
    parse_brfss_diabetes_data,
)


def test_brfss_parser_excludes_pregnancy_only_and_borderline_diabetes_labels():
    source = pd.DataFrame({
        "DIABETE4": [1, 3, 2, 4], "_AGEG5YR": [5, 5, 5, 5], "_SEX": [1, 2, 1, 2],
        "_BMI5CAT": [3, 3, 3, 3], "_BMI5": [2450, 2450, 2450, 2450],
        "_RFSMOK3": [2, 1, 2, 1], "EXERANY2": [1, 2, 1, 2],
        "GENHLTH": [2, 3, 2, 3], "PHYSHLTH": [88, 5, 88, 5],
        "MENTHLTH": [1, 88, 1, 88], "_LLCPWT": [100.0, 200.0, 100.0, 200.0],
    })
    result = _normalise_chunk(source)
    assert result["target"].tolist() == [1.0, 0.0]
    assert set(FEATURE_COLUMNS).issubset(result.columns)
    assert set(ENHANCED_FEATURE_COLUMNS).issubset(result.columns)
    assert result["physical_unhealthy_days"].tolist() == [0.0, 5.0]
    assert result["mental_unhealthy_days"].tolist() == [1.0, 0.0]


def test_brfss_parser_rejects_unknown_feature_schema():
    with pytest.raises(ValueError, match="Unsupported BRFSS feature set"):
        parse_brfss_diabetes_data(2023, feature_set="invented")
