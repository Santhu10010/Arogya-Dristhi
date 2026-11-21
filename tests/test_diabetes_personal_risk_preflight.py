from pathlib import Path

from training.diabetes_personal_risk.preflight import validate_data_contract


def test_personal_risk_contract_fails_closed_until_approved_data_is_documented():
    errors = validate_data_contract(Path("training/diabetes_personal_risk/data_contract.yaml"))
    assert errors
    assert any("access_approval_reference" in error for error in errors)
    assert any("incident_outcome_definition" in error for error in errors)
