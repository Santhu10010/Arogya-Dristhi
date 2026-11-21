"""Fail-closed preflight checks for a future approved personal-risk cohort."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml


REQUIRED_COHORT_FIELDS = (
    "name",
    "source_url",
    "access_approval_reference",
    "data_dictionary_path",
    "baseline_period",
    "follow_up_period",
    "intended_population",
)
REQUIRED_TARGET_FIELDS = (
    "baseline_diabetes_exclusion",
    "incident_outcome_definition",
    "outcome_date_field",
    "outcome_free_follow_up_definition",
)


def validate_data_contract(path: Path = Path("training/diabetes_personal_risk/data_contract.yaml")) -> list[str]:
    """Return blocking errors; never infer missing provenance or clinical labels."""
    contract: dict[str, Any] = yaml.safe_load(path.read_text(encoding="utf-8"))
    errors: list[str] = []
    for section, fields in (("cohort", REQUIRED_COHORT_FIELDS), ("target", REQUIRED_TARGET_FIELDS)):
        values = contract.get(section, {})
        for field in fields:
            if not values.get(field):
                errors.append(f"{section}.{field} must be documented before training.")
    prohibited = set(contract.get("predictors", {}).get("prohibited", []))
    required_prohibited = {"prior_diabetes_diagnosis", "diabetes_medication", "post_baseline_measurement"}
    missing_prohibitions = required_prohibited.difference(prohibited)
    if missing_prohibitions:
        errors.append(f"Missing required leakage prohibitions: {sorted(missing_prohibitions)}")
    return errors


if __name__ == "__main__":
    blockers = validate_data_contract()
    if blockers:
        print("Personal-risk training is blocked:")
        print("\n".join(f"- {blocker}" for blocker in blockers))
        raise SystemExit(1)
    print("Preflight passed. Training may proceed only under the documented approval.")
