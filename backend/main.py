"""FastAPI adapter for the Streamlit experimental-demo frontend.

The trusted Python registry and artifacts remain the only prediction source.
"""
from __future__ import annotations

import secrets
from pathlib import Path
from typing import Any

from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import ValidationError

from src.healthintel.services.model_registry import registry
from src.healthintel.services.prediction import prediction_service
from src.healthintel.services.screening_guidance import GuidanceInputs, recommend
from src.healthintel.services.screening_research import EXAMPLES, run_example

app = FastAPI(title="Arogya Drishti experimental demo API")
_sessions: dict[str, dict[str, str]] = {}


def problem(status: int, code: str, title: str, detail: str) -> HTTPException:
    return HTTPException(
        status_code=status,
        detail={"title": title, "detail": detail, "code": code},
    )


@app.exception_handler(HTTPException)
async def http_error(_: Request, exc: HTTPException) -> JSONResponse:
    body = exc.detail if isinstance(exc.detail, dict) else {"title": "Request failed", "detail": str(exc.detail)}
    body.setdefault("status", exc.status_code)
    return JSONResponse(body, status_code=exc.status_code, media_type="application/problem+json")


def require_session(authorization: str | None) -> dict[str, str]:
    token = authorization.removeprefix("Bearer ").strip() if authorization else ""
    user = _sessions.get(token)
    if not user:
        raise problem(401, "UNAUTHORIZED", "Authentication required", "Sign in to access the experimental demo.")
    return user


def module_payload(domain_key: str) -> dict[str, Any]:
    module = registry.get_module(domain_key)
    if not module:
        raise problem(404, "DOMAIN_NOT_FOUND", "Domain not found", f"Unknown domain '{domain_key}'.")
    manifest = module.manifest
    return {
        "domain_key": module.domain_key,
        "display_name": module.display_name,
        "status": module.status,
        "is_published": module.is_published,
        "is_available": module.is_available,
        "model_version": module.model_version,
        "model_status": module.model_status,
        "release_decision": module.release_decision,
        "review_rationale": manifest["release"].get("review_rationale"),
        "checklist_completion": module.get_checklist_completion(),
        "evidence_checklist": module.evidence_checklist,
        "target": module.target,
        "dataset": manifest["dataset"],
        "features": module.features,
        "schema_version": module.schema_version,
        "model": manifest["model"],
        "evaluations": manifest.get("evaluations", []),
        "evidence_gate": manifest.get("evidence_gate"),
        "limitations": module.limitations,
        "ui": manifest["ui"],
        "experimental_demo": True,
    }


@app.get("/api/health")
def health() -> dict[str, Any]:
    return {"status": "ok", "auth_mode": "local", "demo_only": True}


@app.get("/api/auth/config")
def auth_config() -> dict[str, str]:
    return {"auth_mode": "local"}


@app.post("/api/auth/signin")
async def sign_in(payload: dict[str, Any]) -> dict[str, Any]:
    email = str(payload.get("email", "")).strip()
    password = str(payload.get("password", ""))
    if not email or password != "demo-access":
        raise problem(401, "AUTHENTICATION_FAILED", "Sign-in failed", "Use a valid email and the local demo access password.")
    token = f"local_{secrets.token_urlsafe(24)}"
    user = {"id": f"local:{email}", "email": email, "mode": "local"}
    _sessions[token] = user
    return {"accessToken": token, "user": user}


@app.get("/api/auth/session")
def session(authorization: str | None = Header(default=None)) -> dict[str, Any]:
    return {"user": require_session(authorization)}


@app.post("/api/auth/signout")
def sign_out(authorization: str | None = Header(default=None)) -> dict[str, bool]:
    token = authorization.removeprefix("Bearer ").strip() if authorization else ""
    _sessions.pop(token, None)
    return {"ok": True}


@app.get("/api/v1/domains")
def domains(authorization: str | None = Header(default=None)) -> dict[str, Any]:
    require_session(authorization)
    return {"items": [module_payload(key) for key in ("cardiovascular", "diabetes", "lifestyle")]}


@app.get("/api/v1/domains/{domain_key}")
def domain(domain_key: str, authorization: str | None = Header(default=None)) -> dict[str, Any]:
    require_session(authorization)
    return module_payload(domain_key)


@app.post("/api/v1/domains/{domain_key}/predictions")
async def prediction(domain_key: str, payload: dict[str, Any], authorization: str | None = Header(default=None)) -> dict[str, Any]:
    require_session(authorization)
    module = registry.get_module(domain_key)
    if not module:
        raise problem(404, "DOMAIN_NOT_FOUND", "Domain not found", "Unknown health domain.")
    if not module.is_available:
        raise problem(409, "EXPERIMENTAL_ARTIFACT_UNAVAILABLE", "Experimental artifact unavailable", "The verified local artifact or its release contract is unavailable.")
    inputs = payload.get("inputs")
    if not isinstance(inputs, dict):
        raise problem(400, "MALFORMED_BODY", "Malformed request", "Expected an inputs object.")
    try:
        result = prediction_service.predict(domain_key, inputs)
    except (ValueError, FileNotFoundError) as exc:
        raise problem(422, "INPUT_VALIDATION_FAILED", "Prediction unavailable", str(exc)) from exc
    result["output"]["label"] = "Experimental academic-demo model score"
    result["output"]["calibrated"] = False
    return result


@app.get("/api/v1/screening-research/{example_key}")
def screening_research(example_key: str, authorization: str | None = Header(default=None)) -> dict:
    require_session(authorization)
    if example_key not in EXAMPLES:
        raise problem(404, "EXAMPLE_NOT_FOUND", "Example not found", "Choose a fictional research example.")
    return run_example(example_key)


@app.post("/api/v1/screening-guidance")
def screening_guidance(payload: dict[str, Any], authorization: str | None = Header(default=None)) -> dict:
    require_session(authorization)
    try:
        inputs = GuidanceInputs.model_validate(payload)
    except ValidationError as exc:
        errors = exc.errors(include_input=False, include_context=False, include_url=False)
        message = errors[0]["msg"].removeprefix("Value error, ")
        field = errors[0]["loc"]
        label = str(field[0]).replace("_", " ").capitalize() if field else ""
        detail = f"{label}. {message}" if label else message
        raise problem(422, "SCREENING_INPUT_INVALID", "Check the screening answers", detail) from exc
    return recommend(inputs)


_dist_dir = Path(__file__).resolve().parents[1] / "dist"
if _dist_dir.exists():
    app.mount("/", StaticFiles(directory=_dist_dir, html=True), name="spa")
