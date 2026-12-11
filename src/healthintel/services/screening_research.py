"""Authenticated fictional examples for the undiagnosed-condition research."""

from __future__ import annotations

import hashlib
import io
import logging
import math
from functools import cache

import joblib
import pandas as pd

from config.settings import settings

logger = logging.getLogger(__name__)

EXAMPLES = {
    "example-1": {
        "age_years": 38, "recorded_sex": 0, "bmi": 23.1, "waist_circumference_cm": 76.0,
        "systolic_bp_mmhg": 112.0, "diastolic_bp_mmhg": 72.0, "current_smoker": 0,
    },
    "example-2": {
        "age_years": 59, "recorded_sex": 1, "bmi": 32.0, "waist_circumference_cm": 108.0,
        "systolic_bp_mmhg": 142.0, "diastolic_bp_mmhg": 90.0, "current_smoker": 1,
    },
    "example-3": {
        "age_years": 48, "recorded_sex": 0, "bmi": 27.0, "waist_circumference_cm": 88.0,
        "systolic_bp_mmhg": 128.0, "diastolic_bp_mmhg": 82.0, "current_smoker": 0,
    },
}

REGISTERED_ARTIFACTS = {
    "diabetes": (
        "diabetes_nhanes/v0.3.0_exploratory/model_pipeline.joblib",
        "93fbf7b04e01d63cdcc686a8c8d9daab137ee04e2e1d9f11cbd6873bfdc04b28",
    ),
    "blood_pressure": (
        "blood_pressure_nhanes/v0.1.0_exploratory/model_pipeline.joblib",
        "5888efde82ac303a00a2a0ca14c7d9652bc4dc4baa1c96064171f35e840b48af",
    ),
}

RESULTS = (
    ("diabetes", "Diabetes", "Blood tests meet the study definition in an adult reporting no prior diagnosis.",
     "Ask a clinician whether routine diabetes screening is appropriate.",
     "https://www.uspreventiveservicestaskforce.org/uspstf/recommendation/screening-for-prediabetes-and-type-2-diabetes"),
    ("blood_pressure", "Blood pressure", "Elevated readings at a study exam in an adult reporting no prior diagnosis.",
     "Screening uses measured blood pressure and follow-up measurements when appropriate.",
     "https://www.uspreventiveservicestaskforce.org/uspstf/recommendation/hypertension-in-adults-screening"),
    ("sleep_apnea", "Sleep apnea", "An overnight sleep study meets the research definition in an adult reporting no prior diagnosis.",
     "A clinician can assess symptoms and decide whether a sleep study is appropriate.",
     "https://pubmed.ncbi.nlm.nih.gov/28162150/"),
    ("combined", "Combined", "At least one of the three study conditions is found in a person assessed for all three.",
     "Use the follow-up information for each condition.",
     None),
)

PENDING = {
    "sleep_apnea": "Training awaits verified sleep-study results with prior-diagnosis history.",
    "combined": "Training awaits records with verified results for all three conditions in the same participants.",
}


@cache
def load_candidate(key: str):
    relative_path, expected_sha256 = REGISTERED_ARTIFACTS[key]
    artifact = (settings.model_dir / relative_path).read_bytes()
    if hashlib.sha256(artifact).hexdigest() != expected_sha256:
        raise ValueError("The research candidate checksum does not match.")
    # Only deserialize the exact bytes of a registered, project-controlled artifact.
    return joblib.load(io.BytesIO(artifact))


def run_example(example_key: str) -> dict:
    profile = EXAMPLES[example_key]
    items = []
    for key, title, target, guidance, guidance_url in RESULTS:
        score = None
        if key in REGISTERED_ARTIFACTS:
            try:
                model = load_candidate(key)
                features = pd.DataFrame([{name: profile[name] for name in model.feature_names_in_}])
                value = float(model.predict_proba(features)[0, 1])
                if not math.isfinite(value) or not 0 <= value <= 1:
                    raise ValueError("Candidate returned a value outside the score range.")
                score = round(100 * value, 1)
            except (OSError, ValueError, TypeError, AttributeError, KeyError, ImportError):
                logger.warning("A registered research candidate was unavailable: %s", key)
        status = (
            "Fictional example only" if score is not None
            else PENDING.get(key, "The verified local candidate is unavailable.")
        )
        items.append({
            "key": key, "title": title, "target": target, "status": status,
            "research_score_percent": score, "guidance": guidance, "guidance_url": guidance_url,
        })
    return {
        "example_key": example_key,
        "profile": profile,
        "items": items,
    }
