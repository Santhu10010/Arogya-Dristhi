"""Native Streamlit client for the local Arogya Dristhi API."""

import json
import os
from pathlib import Path

import httpx
import streamlit as st

from src.healthintel.domain.schemas import ModuleSchema

ROOT = Path(__file__).resolve().parent
DEMO_INPUTS = json.loads((ROOT / "config" / "demo_inputs.json").read_text(encoding="utf-8"))
API = "http://127.0.0.1:" + os.environ.get("AROGYA_API_PORT", "8000")
NOTICE = (
    "Scores are uncalibrated academic demonstrations. They do not diagnose conditions, "
    "estimate personal probability or future risk, or guide treatment."
)
CATEGORY_LABELS = {
    "sex": {0: "Female", 1: "Male"},
    "cp": {1: "Typical angina", 2: "Atypical angina", 3: "Non-anginal pain", 4: "Asymptomatic"},
    "fbs": {0: "No (≤120 mg/dL)", 1: "Yes (>120 mg/dL)"},
    "restecg": {0: "Normal", 1: "ST-T wave abnormality", 2: "Left ventricular hypertrophy"},
    "exang": {0: "No", 1: "Yes"},
    "slope": {1: "Upsloping", 2: "Flat", 3: "Downsloping"},
    "thal": {3: "Normal", 6: "Fixed defect", 7: "Reversible defect"},
    "current_smoker": {0: "Not current smoker", 1: "Current smoker"},
    "recorded_sex": {0: "Female", 1: "Male"},
    "leisure_time_activity": {0: "No", 1: "Yes"},
    "general_health": {1: "Excellent", 2: "Very good", 3: "Good", 4: "Fair", 5: "Poor"},
    "age_group": {1: "18–24", 2: "25–29", 3: "30–34", 4: "35–39", 5: "40–44", 6: "45–49", 7: "50–54", 8: "55–59", 9: "60–64", 10: "65–69", 11: "70–74", 12: "75–79", 13: "80 or older"},
}


class ApiError(Exception):
    pass


def request(path, payload=None):
    token = st.session_state.get("token")
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    try:
        with httpx.Client(base_url=API, timeout=90, trust_env=False) as client:
            response = client.request(
                "GET" if payload is None else "POST", path, json=payload, headers=headers
            )
        body = response.json()
    except (httpx.HTTPError, ValueError) as exc:
        raise ApiError("The local API is unavailable. Check that the demo launcher is running.") from exc
    if response.status_code == 401 and token:
        st.session_state.clear()
        st.session_state.intro_seen = True
        st.session_state.sign_in_notice = "Your local session ended. Sign in again."
        st.rerun()
    if response.is_error:
        detail = body.get("detail")
        raise ApiError(detail if isinstance(detail, str) else "The local API could not complete this request.")
    return body


def sign_in():
    st.image(str(ROOT / "assets/logo_horizontal.png"), width=240)
    if not st.session_state.get("intro_seen"):
        st.title("Explore how health models work")
        st.write("Arogya Dristhi has three independent demonstrations for cardiovascular, diabetes, and lifestyle inputs.")
        st.warning(NOTICE)
        if st.button("Continue to sign in", type="primary"):
            st.session_state.intro_seen = True
            st.rerun()
        return
    st.title("Sign in to Arogya Dristhi")
    st.caption("Your demo session, inputs, and results are temporary.")
    if notice := st.session_state.pop("sign_in_notice", None):
        st.info(notice)
    with st.form("signin", clear_on_submit=True):
        email = st.text_input("Email")
        password = st.text_input("Demo access password", type="password")
        submitted = st.form_submit_button("Sign in", type="primary")
    if submitted:
        try:
            session = request("/api/auth/signin", {"email": email, "password": password})
        except ApiError as exc:
            st.error(str(exc))
        else:
            st.session_state.token = session["accessToken"]
            st.session_state.email = session["user"]["email"]
            st.rerun()


def home(modules):
    st.title("Arogya Dristhi")
    st.write("Explore how independent health-model demonstrations turn inputs into scores.")
    st.warning(NOTICE)
    for module in modules:
        with st.container(border=True):
            st.subheader(module["display_name"])
            st.write(module["ui"]["card_description"])
            st.caption(f'Version {module["model_version"] or "unavailable"} · {module["model_status"]}')
            st.button(
                module["ui"]["action_label"], key=f'open_{module["domain_key"]}',
                on_click=select_page, args=(module["display_name"],),
            )


def select_page(page):
    st.session_state.page = page


def evidence(module):
    target, dataset, model = (module[key] for key in ("target", "dataset", "model"))
    st.subheader("Intended use and cohort")
    st.write(target["definition"], target["intended_use"], target["eligible_population"])
    st.subheader("Dataset and model")
    st.write(f'**{dataset["dataset_name"]}** · {dataset["source_name"]} · {dataset["dataset_version"]}')
    st.write(dataset["cohort_description"])
    for key in ("access_notes", "provenance_notes"):
        if dataset.get(key):
            st.caption(dataset[key])
    st.write(f'**{model["algorithm_name"]}** · {model["version"]}')
    st.write(model["preprocessing_summary"])
    if model.get("calibration_summary"):
        st.caption(model["calibration_summary"])
    with st.expander("Feature schema"):
        st.dataframe([
            {"Field": f["feature_key"], "Label": f["display_label"], "Unit": f["unit"],
             "Required": f["required"], "Description": f["description"]}
            for f in module["features"]
        ], hide_index=True)
    st.subheader("Evaluation and release")
    if not module["evaluations"]:
        st.info("No verified evaluation metrics are recorded for this demonstration.")
    for evaluation in module["evaluations"]:
        st.write(evaluation.get("evaluation_label") or evaluation.get("evaluation_stage") or "Evaluation")
        if evaluation.get("split_description"):
            st.caption(evaluation["split_description"])
        metrics = evaluation.get("metrics") or [
            {"metric_key": key, "metric_value": evaluation[key]}
            for key in ("accuracy", "precision", "recall", "specificity", "f1", "roc_auc", "brier_score")
            if key in evaluation
        ]
        if metrics:
            rows = [{"Metric": item["metric_key"].replace("_", " ").upper(), "Value": item["metric_value"]}
                    for item in metrics]
            st.bar_chart(rows, x="Metric", y="Value", horizontal=True)
            st.dataframe(rows, hide_index=True)
        with st.expander("Evaluation details"):
            st.json({key: value for key, value in evaluation.items() if key != "metrics"}, expanded=False)
    st.write(module.get("review_rationale") or module["release_decision"])
    with st.expander("Evidence checklist"):
        gate = module.get("evidence_gate") or {}
        if gate.get("blocking_reason"):
            st.write(gate["blocking_reason"])
        for requirement in gate.get("requirements", []):
            st.write(f"• {requirement}")
        st.dataframe([
            {"Requirement": key.replace("_", " ").capitalize(), "Complete": value}
            for key, value in module["evidence_checklist"].items()
        ], hide_index=True)
    for limitation in module["limitations"]:
        st.write(f"• {limitation}")


def value_label(key, value):
    return CATEGORY_LABELS.get(key, {}).get(value, str(value))


def input_field(feature, initial, prefix):
    key = feature["feature_key"]
    label = feature["display_label"]
    if feature["unit"]:
        label += f' ({feature["unit"]})'
    if feature["required"]:
        label += " *"
    options = feature["allowed_values"]
    if options:
        return st.selectbox(
            label, options, index=options.index(initial) if initial in options else None,
            format_func=lambda value: value_label(key, value), help=feature["description"],
            key=f"{prefix}_{key}",
        )
    number_type = int if feature["data_type"] == "integer" else float
    minimum, maximum = feature["minimum_value"], feature["maximum_value"]
    return st.number_input(
        label, min_value=number_type(minimum) if minimum is not None else None,
        max_value=number_type(maximum) if maximum is not None else None,
        value=number_type(initial) if initial is not None else None,
        step=1 if number_type is int else 0.01, help=feature["description"], key=f"{prefix}_{key}",
    )


def clear_assessment(domain):
    for key in list(st.session_state):
        if key.startswith(f"{domain}_"):
            del st.session_state[key]


def report_candidates(endpoint, prefix, max_upload_mb, flow):
    st.caption("Upload a structured CSV with feature_key,value headers or a JSON object keyed by feature name.")
    uploaded = st.file_uploader(
        "Structured report", type=["csv", "json"], max_upload_size=max_upload_mb,
        key=f"{prefix}_file", on_change=clear_extraction, args=(prefix, flow),
    )
    if st.button("Extract report values", disabled=uploaded is None, key=f"{prefix}_extract"):
        clear_extraction(prefix, flow)
        try:
            with st.spinner("Extracting values locally…"):
                extracted = request(endpoint, {"fileName": uploaded.name, "content": uploaded.getvalue().decode("utf-8")})
        except UnicodeDecodeError:
            st.error("Use a UTF-8 CSV or JSON file.")
        else:
            for error in extracted["errors"]:
                st.error(error)
            if extracted["candidates"]:
                st.session_state[f"{prefix}_candidates"] = extracted["candidates"]
            elif not extracted["errors"]:
                st.warning("The file contains no supported values.")
    return st.session_state.get(f"{prefix}_candidates")


def clear_extraction(prefix, flow):
    # New uploads must not inherit edits or confirmation from the prior file.
    if flow.get("draft_mode") == "Upload a report":
        flow.pop("draft", None)
        flow.pop("draft_mode", None)
    for key in list(st.session_state):
        if key == f"{prefix}_candidates" or key.startswith(f"{prefix}_field_"):
            del st.session_state[key]


def input_table(values, features):
    st.dataframe([
        {"Feature": features[key]["display_label"], "Value": value_label(key, value), "Unit": features[key]["unit"]}
        for key, value in values.items()
    ], hide_index=True)


def show_result(result, features):
    comparison = result.get("study_comparison")
    with st.container(border=True):
        if comparison:
            st.subheader(comparison["band_label"])
            st.metric("Study comparison", f'{comparison["percent"]}%')
            st.write(
                "Approximate share of model scores at or below this result in the "
                f'{comparison["cohort_label"]} ({comparison["sample_count"]:,} records).'
            )
        else:
            st.subheader("Study comparison unavailable")
        st.markdown("**What the model studied**")
        st.write(comparison["target_summary"] if comparison else result["target_name"])
        influences = sorted(
            (
                item for item in result["explanation"]["features"]
                if item["direction"] != "neutral" and item["contribution"] != 0
            ),
            key=lambda item: abs(item["contribution"]),
            reverse=True,
        )[:3]
        if influences:
            st.markdown("**What influenced this result**")
            for item in influences:
                label = features[item["feature_key"]]["display_label"]
                direction = "higher" if item["direction"] == "increased_model_output" else "lower"
                st.markdown(f"- {label} pushed the model score {direction}.")
        st.caption("This is a comparison of model outputs. It does not estimate your chance of having or developing a condition.")
        with st.expander("Technical details"):
            st.write(f'Experimental model score: {result["output"]["value"]:.4f}.')
            st.caption(f'Model version {result["model_version"]}')
            if comparison:
                st.write("The comparison uses scores grouped in steps of 0.001 and rounds the percentage to a whole number.")
    st.warning(NOTICE)
    for key in ("explanation", "lime_explanation"):
        explanation = result.get(key)
        if not explanation:
            continue
        with st.expander(explanation["method"]):
            st.caption(explanation["scope"])
            rows = [
                {"Feature": features[item["feature_key"]]["display_label"],
                 "Contribution": item["contribution"],
                 "Direction": item["direction"].replace("_", " ").capitalize()}
                for item in explanation["features"]
            ]
            if rows:
                st.bar_chart(rows, x="Feature", y="Contribution", horizontal=True)
                st.dataframe(rows, hide_index=True)
            else:
                st.info("Feature contributions are unavailable for this explanation.")
    with st.expander("Values used"):
        input_table(result["values_used"], features)
    for limitation in result["limitations"]:
        st.write(f"• {limitation}")


def assessment(module, max_upload_mb):
    domain = module["domain_key"]
    endpoint = f"/api/v1/domains/{domain}"
    st.title(module["display_name"])
    st.write(module["ui"]["public_target_summary"])
    st.warning(NOTICE)
    if domain == "diabetes":
        st.warning("The Diabetes model misses most recorded cases at its study cutoff. Use it only as an academic demonstration.")
    if not module["is_available"]:
        st.info(module["ui"]["unavailable_message"])
        return
    if domain == "lifestyle":
        st.info(module["ui"]["evidence_gate_explanation"])
    features = {f["feature_key"]: f for f in sorted(module["features"], key=lambda f: f["display_order"])}
    flow = st.session_state.setdefault(f"{domain}_flow", {})
    if "result" in flow:
        show_result(flow["result"], features)
        st.button("Start over", on_click=clear_assessment, args=(domain,))
    elif "inputs" in flow:
        st.subheader("Review values")
        input_table(flow["inputs"], features)
        acknowledged = st.checkbox("I understand this is an academic demonstration.", key=f"{domain}_ack")
        if st.button("Run demonstration", type="primary", disabled=not acknowledged):
            with st.spinner("Running the local demonstration…"):
                flow["result"] = request(f"{endpoint}/predictions", {"inputs": flow["inputs"]})
            st.rerun()
        if st.button("Edit values"):
            flow["draft"] = flow.pop("inputs")
            st.session_state.pop(f"{domain}_ack", None)
            st.rerun()
    else:
        modes = ["Manual entry"] if domain == "lifestyle" else ["Manual entry", "Upload a report"]
        mode = st.segmented_control(
            "Input method", modes, default=flow.get("draft_mode", modes[0]), selection_mode="single",
            required=True, key=f"{domain}_method",
        )
        if mode == "Upload a report":
            initial = report_candidates(f"{endpoint}/report-extractions", f"{domain}_report", max_upload_mb, flow)
            if initial is None and not (flow.get("draft_mode") == mode and "draft" in flow):
                return
        else:
            initial = {}
        if flow.get("draft_mode") == mode:
            initial = flow.get("draft") or initial
        render_form(domain, mode, features, initial or {}, flow)


def render_form(domain, mode, features, initial, flow):
    report = mode == "Upload a report"
    prefix = f"{domain}_{'report' if report else 'manual'}_field"
    if not report:
        st.caption("Load fictional demo data to replace the form values. You can edit them before reviewing.")
        with st.container(horizontal=True):
            for number, preset in enumerate(DEMO_INPUTS[domain], start=1):
                if st.button(f"Demo Data {number}", key=f"{domain}_demo_{number}"):
                    initial = preset
                    flow.update(draft=preset.copy(), draft_mode=mode, demo_revision=flow.get("demo_revision", 0) + 1)
        # A new widget key lets the preset replace a previously entered draft.
        prefix = f"{prefix}_{flow.get('demo_revision', 0)}"
    with st.form(f"{domain}_inputs"):
        st.subheader("Review extracted values" if report else "Enter values")
        columns = st.columns(2)
        inputs = {}
        for index, (key, feature) in enumerate(features.items()):
            with columns[index % 2]:
                value = input_field(feature, initial.get(key), prefix)
            if value is not None:
                inputs[key] = value
        confirmed = not report or st.checkbox("I reviewed and confirmed the extracted values.", key=f"{prefix}_confirmed")
        submitted = st.form_submit_button("Review values", type="primary")
    if submitted:
        schema = ModuleSchema(domain, list(features.values()))
        errors = schema.validate_inputs(inputs)
        if not confirmed:
            st.error("Confirm the extracted values before continuing.")
        for messages in errors.values():
            for message in messages:
                st.error(message)
        if confirmed and not errors:
            flow.update(inputs=inputs, draft_mode=mode)
            st.rerun()
    st.button("Clear assessment", on_click=clear_assessment, args=(domain,))


def main():
    st.set_page_config(page_title="Arogya Dristhi", page_icon=":material/health_and_safety:", layout="wide")
    if not st.session_state.get("token"):
        sign_in()
        return
    with st.sidebar:
        st.image(str(ROOT / "assets/logo_horizontal.png"), width=190)
        st.caption(st.session_state.email)
        if st.button("Sign out"):
            try:
                request("/api/auth/signout", {})
            finally:
                st.session_state.clear()
                st.session_state.intro_seen = True
                st.rerun()
    response = request("/api/v1/domains")
    modules = {module["display_name"]: module for module in response["items"]}
    page = st.sidebar.radio("Navigation", ["Home", *modules, "Model evidence"], key="page")
    if page == "Home":
        home(modules.values())
    elif page == "Model evidence":
        st.title("Model evidence")
        name = st.selectbox("Module", list(modules))
        evidence(modules[name])
    else:
        assessment(modules[page], response["max_upload_mb"])


try:
    main()
except ApiError as exc:
    st.error(str(exc))
    st.button("Retry")
