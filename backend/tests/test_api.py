from fastapi.testclient import TestClient

from backend.main import app
from src.healthintel.services.model_registry import registry


client = TestClient(app)


def auth_headers():
    response = client.post("/api/auth/signin", json={"email": "demo@example.test", "password": "demo-access"})
    assert response.status_code == 200
    return {"Authorization": f"Bearer {response.json()['accessToken']}"}


def test_screening_research_accepts_fictional_examples_and_leaves_pending_scores_empty():
    path = "/api/v1/screening-research"
    assert client.get(f"{path}/example-1").status_code == 401
    headers = auth_headers()
    response = client.get(f"{path}/example-1", headers=headers)
    assert response.status_code == 200
    items = {item["key"]: item for item in response.json()["items"]}
    assert set(items) == {"diabetes", "blood_pressure", "sleep_apnea", "combined"}
    assert items["sleep_apnea"]["research_score_percent"] is None
    assert items["combined"]["research_score_percent"] is None
    third = client.get(f"{path}/example-3", headers=headers)
    assert third.status_code == 200
    assert third.json()["profile"]["age_years"] == 48
    assert next(item for item in third.json()["items"] if item["key"] == "combined")["research_score_percent"] is None
    assert client.get(f"{path}/custom", headers=headers).status_code == 404
    assert client.post(f"{path}/example-1", headers=headers, json={"age_years": 59}).status_code in (404, 405)


def test_guidance_returns_actions_independent_of_models():
    path = "/api/v1/screening-guidance"
    adult = {"adult_scope_confirmed": True}
    assert client.post(path, json=adult).status_code == 401
    headers = auth_headers()
    cases = [
        ({}, "routine"),
        ({"age": 35, "bmi": 25}, "appointment"),
        ({"sleep_symptoms": True}, "appointment"),
        ({"diabetes_symptoms": True, "sleep_symptoms": True}, "prompt"),
        ({"systolic": 181, "diastolic": 75}, "recheck_now"),
        ({"systolic": 170, "diastolic": 121, "repeat_very_high_reading": True}, "contact_now"),
        ({"systolic": 181, "diastolic": 75, "emergency_symptoms": True}, "emergency"),
    ]
    for answers, priority in cases:
        result = client.post(path, headers=headers, json={**adult, **answers})
        assert result.status_code == 200, result.text
        data = result.json()
        assert data["combined"]["priority"] == priority
        assert {item["key"] for item in data["items"]} == {"diabetes", "blood_pressure", "sleep_apnea"}
        assert all(item["title"] and item["source_url"] for item in data["items"])
    for answers in ({"adult_scope_confirmed": False}, {"systolic": 140}, {"model_score": 80}):
        result = client.post(path, headers=headers, json={**adult, **answers})
        assert result.status_code == 422
        assert result.json()["code"] == "SCREENING_INPUT_INVALID"


def test_all_three_verified_experimental_modules_are_available():
    response = client.get("/api/v1/domains", headers=auth_headers())
    assert response.status_code == 200
    modules = {item["domain_key"]: item for item in response.json()["items"]}
    assert set(modules) == {"cardiovascular", "diabetes", "lifestyle"}
    assert all(item["is_available"] for item in modules.values())
    assert all(item["model"]["probability_calibrated"] is False for item in modules.values())
    diabetes = modules["diabetes"]
    assert diabetes["model_version"] == "0.3.0-experimental"
    assert diabetes["release_decision"] == "approved"
    assert diabetes["is_published"] is True
    assert [item["evaluation_stage"] for item in diabetes["evaluations"]] == [
        "exploratory_test", "temporal_test", "external_test",
    ]
    lifestyle = modules["lifestyle"]
    assert lifestyle["model_version"] == "3.0.0-experimental"
    assert lifestyle["model"]["threshold_value"] is None
    assert lifestyle["evidence_checklist"]["model_trained_and_evaluated"]
    assert not lifestyle["evidence_checklist"]["independent_reproduction_completed"]


def test_python_backed_predictions_use_experimental_score_labels():
    headers = auth_headers()
    samples = {
        "cardiovascular": {"age": 54, "sex": 1, "cp": 3, "trestbps": 132, "chol": 245, "fbs": 0, "restecg": 0, "thalach": 150, "exang": 0, "oldpeak": 1.0, "slope": 2, "ca": 0, "thal": 3},
        "diabetes": {"age_group": 6, "recorded_sex": 1, "bmi": 31.4, "current_smoker": 0, "leisure_time_activity": 1, "general_health": 3, "physical_unhealthy_days": 2, "mental_unhealthy_days": 1},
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


def test_invalid_input_is_rejected():
    response = client.post(
        "/api/v1/domains/diabetes/predictions",
        headers=auth_headers(),
        json={"inputs": {"age_group": 1}},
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


def test_report_upload_is_not_exposed():
    paths = client.get("/openapi.json").json()["paths"]
    assert "/api/v1/domains/{domain_key}/report-extractions" not in paths
    headers = auth_headers()
    for domain in ("cardiovascular", "diabetes", "lifestyle"):
        response = client.post(f"/api/v1/domains/{domain}/report-extractions", headers=headers, json={})
        assert response.status_code in (404, 405)
