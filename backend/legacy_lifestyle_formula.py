"""Transparent Python port of the legacy AI Studio Lifestyle formula.

This is deliberately isolated from artifact-backed inference.  It is a fixed,
deterministic logistic-style score reconstructed from the old TypeScript source,
not a newly trained or independently verified ML artifact.
"""
from __future__ import annotations

import math
from typing import Any


_FEATURES = {
    "age": (49.5503, 18.6003, 0.149809, None, 18, 80),
    "sex": (0.4844, 0.4998, 0.043345, None, 0, 1),
    "bmi": (29.8011, 7.3293, 0.2383, None, 12, 80),
    "sleep_hours_weekday": (7.6329, 1.6854, -0.051777, None, 2, 16),
    "moderate_min_week": (2.0281, 2.5149, -0.23682, "log1p", 0, 2000),
    "vigorous_min_week": (1.2988, 2.299, -0.219126, "log1p", 0, 2000),
    "sedentary_min_day": (333.8201, 203.245, -0.081381, None, 0, 1440),
    "current_smoker": (0.1688, 0.3746, 0.191271, None, 0, 1),
    "alcohol_drinks_week": (0.6582, 0.864, -0.055712, "log1p", 0, 50),
    "hours_worked_week": (21.9131, 22.0872, -0.331289, None, 0, 120),
}
_INTERCEPT = -1.251459


def _sigmoid(value: float) -> float:
    return 1 / (1 + math.exp(-value)) if value >= 0 else math.exp(value) / (1 + math.exp(value))


def run_legacy_lifestyle_formula(inputs: dict[str, Any]) -> dict[str, Any]:
    """Validate and evaluate the former TypeScript Lifestyle formula exactly."""
    values: dict[str, float] = {}
    contributions: list[dict[str, Any]] = []
    decision_value = _INTERCEPT
    for key, (mean, scale, coefficient, transform, minimum, maximum) in _FEATURES.items():
        if key not in inputs:
            raise ValueError(f"{key} is required")
        try:
            raw = float(inputs[key])
        except (TypeError, ValueError) as exc:
            raise ValueError(f"{key} must be numeric") from exc
        if not math.isfinite(raw) or raw < minimum or raw > maximum:
            raise ValueError(f"{key} must be between {minimum} and {maximum}")
        if key in {"sex", "current_smoker"} and raw not in {0, 1}:
            raise ValueError(f"{key} must be 0 or 1")
        transformed = math.log1p(raw) if transform == "log1p" else raw
        contribution = coefficient * ((transformed - mean) / scale)
        values[key] = raw
        decision_value += contribution
        contributions.append({
            "feature_key": key,
            "direction": "increased_model_output" if contribution > 0 else "decreased_model_output" if contribution < 0 else "neutral",
            "contribution": round(contribution, 4),
        })

    contributions.sort(key=lambda item: abs(item["contribution"]), reverse=True)
    return {
        "domain_key": "lifestyle",
        "model_version": "2.0.0-legacy-formula",
        "target_name": "Legacy self-rated-health demonstration target",
        "output": {
            "value": round(_sigmoid(decision_value), 4),
            "label": "Legacy deterministic demo formula score",
            "calibrated": False,
        },
        "values_used": values,
        "explanation": {
            "method": "Analytic formula contribution",
            "scope": "Fixed-formula contributions in standardized score space; not causal and not SHAP from a trained artifact.",
            "features": contributions,
        },
        "lime_explanation": {
            "method": "Unavailable",
            "scope": "LIME is not generated for the legacy deterministic formula.",
            "features": [],
        },
        "limitations": [
            "Fixed formula ported from the legacy TypeScript demo; it is not a newly trained or independently verified model artifact.",
            "The output is not a diagnosis, personal probability, future-risk estimate, or medical recommendation.",
        ],
    }
