import pytest
from streamlit_app import illustrative_score_band, score_outcome_description, score_scale_explanation


@pytest.mark.parametrize(("value", "expected"), [
    (0.0, "Lower"), (0.3399, "Lower"),
    (0.34, "Middle"), (0.6699, "Middle"),
    (0.67, "Higher"), (1.0, "Higher"),
    (-0.01, None), (1.01, None), (float("nan"), None),
])
def test_illustrative_bands_use_consistent_boundaries(value, expected):
    label = illustrative_score_band(value)
    assert (label.split()[0] if label else None) == expected


def test_outcome_descriptions_distinguish_three_study_targets():
    assert "coronary" in score_outcome_description("cardiovascular")
    assert "self-reported existing" in score_outcome_description("diabetes")
    assert "self-rated general health" in score_outcome_description("lifestyle")
    assert score_outcome_description("unknown") is None


def test_score_explanation_describes_scale_only():
    assert "lower end" in score_scale_explanation(0.2)
    assert "middle part" in score_scale_explanation(0.5)
    assert "upper end" in score_scale_explanation(0.72)
    assert score_scale_explanation(float("nan")) is None
