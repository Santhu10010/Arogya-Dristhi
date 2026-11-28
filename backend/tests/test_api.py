import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.main import app
from src.healthintel.services.model_registry import registry


client = TestClient(app)


def auth_headers():
    response = client.post("/api/auth/signin", json={"email": "demo@example.test", "password": "demo-access"})
    assert response.status_code == 200
    return {"Authorization": f"Bearer {response.json()['accessToken']}"}


def test_all_three_verified_experimental_modules_are_available():
    response = client.get("/api/v1/domains", headers=auth_headers())
    assert response.status_code == 200
    modules = {item["domain_key"]: item for item in response.json()["items"]}
    assert set(modules) == {"cardiovascular", "diabetes", "lifestyle"}
    assert all(item["is_available"] for item in modules.values())
    assert all(item["model"]["probability_calibrated"] is False for item in modules.values())
    lifestyle = modules["lifestyle"]
    assert lifestyle["model_version"] == "3.0.0-experimental"
    assert lifestyle["model"]["threshold_value"] is None
    assert lifestyle["evidence_checklist"]["model_trained_and_evaluated"]
    assert not lifestyle["evidence_checklist"]["independent_reproduction_completed"]


def test_python_backed_predictions_use_experimental_score_labels():
    headers = auth_headers()
    samples = {
        "cardiovascular": {"age": 54, "sex": 1, "cp": 3, "trestbps": 132, "chol": 245, "fbs": 0, "restecg": 0, "thalach": 150, "exang": 0, "oldpeak": 1.0, "slope": 2, "ca": 0, "thal": 3},
        "diabetes": {"age_group": 8, "recorded_sex": 0, "bmi": 29.4, "current_smoker": 0, "leisure_time_activity": 1, "general_health": 3, "physical_unhealthy_days": 2, "mental_unhealthy_days": 1},
        "lifestyle": {"age": 52, "sex": 0, "bmi": 27.4, "sleep_hours_weekday": 7.0, "moderate_min_week": 120, "vigorous_min_week": 30, "sedentary_min_day": 360, "current_smoker": 0, "alcohol_drinks_week": 2, "hours_worked_week": 40},
    }
    for domain, inputs in samples.items():
        response = client.post(f"/api/v1/domains/{domain}/predictions", headers=headers, json={"inputs": inputs})
        assert response.status_code == 200, response.text
        result = response.json()
        assert result["output"]["label"] == "Experimental academic-demo model score"
        assert result["output"]["calibrated"] is False
        comparison = result["study_comparison"]
        assert 0 <= comparison["percent"] <= 100
        assert comparison["sample_count"] == {"cardiovascular": 61, "diabetes": 342539, "lifestyle": 8956}[domain]
        assert comparison["band_label"] and comparison["cohort_label"]
        assert result["explanation"]["features"]
        if domain == "lifestyle":
            assert result["model_version"] == "3.0.0-experimental"
            assert result["explanation"]["method"] == "SHAP"
            assert result["lime_explanation"]["method"] == "LIME"
            for explanation in ("explanation", "lime_explanation"):
                assert {item["feature_key"] for item in result[explanation]["features"]} == set(inputs)


def test_frozen_model_evidence_matches_versioned_reports():
    response = client.get("/api/v1/domains", headers=auth_headers())
    assert response.status_code == 200
    modules = {item["domain_key"]: item for item in response.json()["items"]}
    reports = Path(__file__).resolve().parents[2] / "model_cards" / "evidence"
    for domain, index, stage, report_path in (
        ("cardiovascular", 0, "internal_test", "cardiovascular_v1.0.0_calibration.json"),
        ("diabetes", 1, "temporal_test", "diabetes_v0.3.0_temporal_2025.json"),
        ("diabetes", 2, "external_test", "diabetes_v0.3.0_external_nhanes_2005_2006.json"),
    ):
        module = modules[domain]
        report = json.loads((reports / report_path).read_text(encoding="utf-8"))
        assert module["model"]["artifact_sha256"] == report["artifact_sha256"]
        assert module["model"]["probability_calibrated"] is False
        assert module["evidence_checklist"]["calibration_assessed"] is True
        evaluation = module["evaluations"][index]
        assert evaluation["evaluation_stage"] == stage
        assert evaluation["sample_count"] == report["test"]["sample_count"]
        metrics = {metric["metric_key"]: metric["metric_value"] for metric in evaluation["metrics"]}
        assert metrics["brier_score"] == pytest.approx(report["test"]["calibration_assessment"]["brier_score"])
        if domain == "diabetes":
            for key in ("roc_auc", "recall", "specificity"):
                assert metrics[key] == pytest.approx(report["test"][key])
        if stage == "external_test":
            assert evaluation["confusion_matrix"] == report["test"]["confusion_matrix"]
    diabetes = modules["diabetes"]
    assert diabetes["evaluations"][0]["evaluation_stage"] == "exploratory_test"
    assert diabetes["evidence_checklist"]["external_evaluation_completed"] is True


def test_invalid_input_is_rejected():
    response = client.post(
        "/api/v1/domains/diabetes/predictions",
        headers=auth_headers(),
        json={"inputs": {"age_group": 8}},
    )
    assert response.status_code == 422
    assert response.json()["code"] == "INPUT_VALIDATION_FAILED"


def test_hash_mismatch_fails_closed():
    module = registry.get_module("lifestyle")
    assert module is not None
    previous = module.manifest["model"]["artifact_sha256"]
    module.manifest["model"]["artifact_sha256"] = "0" * 64
    try:
        response = client.post(
            "/api/v1/domains/lifestyle/predictions",
            headers=auth_headers(),
            json={"inputs": {"age": 52, "sex": 0, "bmi": 27.4, "sleep_hours_weekday": 7.0, "moderate_min_week": 120, "vigorous_min_week": 30, "sedentary_min_day": 360, "current_smoker": 0, "alcohol_drinks_week": 2, "hours_worked_week": 40}},
        )
        assert response.status_code == 409
        assert response.json()["code"] == "EXPERIMENTAL_ARTIFACT_UNAVAILABLE"
    finally:
        module.manifest["model"]["artifact_sha256"] = previous


def test_structured_report_extraction_is_local_and_requires_auth():
    response = client.post("/api/v1/domains/diabetes/report-extractions", json={"fileName": "inputs.csv", "content": "feature_key,value\nage_group,8\n"})
    assert response.status_code == 401
    response = client.post(
        "/api/v1/domains/diabetes/report-extractions",
        headers=auth_headers(),
        json={"fileName": "inputs.csv", "content": "feature_key,value\nage_group,8\n"},
    )
    assert response.status_code == 200
    assert response.json()["candidates"]["age_group"] == 8
