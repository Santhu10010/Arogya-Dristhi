"""Compare an experimental output with verified aggregate study counts."""

import json
from functools import cache

from config.settings import settings

TARGET_SUMMARIES = {
    "cardiovascular": "Significant narrowing of a heart artery in the Cleveland study.",
    "diabetes": "Diabetes that adults in the survey said a clinician had already diagnosed.",
    "lifestyle": "Whether adults in the survey rated their current health as fair or poor.",
}


@cache
def study_references():
    path = settings.base_dir / "config" / "study_comparisons.json"
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def compare_with_study(domain, artifact_sha256, score):
    """Return the rounded share of grouped study scores at or below this output."""
    references = study_references()
    reference = references.get(domain) if isinstance(references, dict) else None
    if not isinstance(reference, dict) or reference.get("artifact_sha256") != artifact_sha256:
        return None
    if not 0 <= score <= 1:
        return None
    counts = reference.get("counts")
    total = reference.get("sample_count")
    cohort = reference.get("cohort_label")
    if (
        not isinstance(counts, list) or len(counts) != 1001
        or any(type(count) is not int or count < 0 for count in counts)
        or type(total) is not int or total <= 0 or sum(counts) != total
        or not isinstance(cohort, str) or not cohort
    ):
        return None
    score_bin = int(score * 1000 + 0.5)
    fraction = sum(counts[:score_bin + 1]) / total
    percent = round(fraction * 100)
    if percent < 34:
        band = "Toward the lower end of study scores"
    elif percent < 67:
        band = "Near the middle of study scores"
    else:
        band = "Toward the higher end of study scores"
    return {
        "percent": percent,
        "band_label": band,
        "cohort_label": cohort,
        "sample_count": total,
        "target_summary": TARGET_SUMMARIES[domain],
    }
