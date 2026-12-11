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


GUIDANCE_EXAMPLES = (
    {"age": 38, "bmi": 23.1, "systolic": 112, "diastolic": 72},
    {"age": 59, "bmi": 32.0, "systolic": 142, "diastolic": 90, "diabetes_family_history": True},
    {"age": 48, "bmi": 27.0, "systolic": 128, "diastolic": 82, "sleep_symptoms": True},
)
GUIDANCE_FIELDS = (
    "adult_scope_confirmed", "age", "bmi", "systolic", "diastolic",
    "emergency_symptoms", "diabetes_symptoms", "diabetes_family_history",
    "known_diabetes", "repeat_very_high_reading", "sleep_symptoms",
)


def load_guidance_example(domain, flow, example):
    """Replace every form field and remove any previous result."""
    defaults = {key: False for key in GUIDANCE_FIELDS}
    defaults.update(age=None, bmi=None, systolic=None, diastolic=None)
    defaults.update(example)
    defaults["adult_scope_confirmed"] = True
    for key, value in defaults.items():
        st.session_state[f"{domain}_guidance_{key}"] = value
    flow.pop("screening_guidance_result", None)
    flow["screening_guidance_example"] = True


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


def screening_guidance(domain, flow):
    st.header("What to do next", anchor="model-follow-up")
    st.write(
        "Check possible next steps for diabetes, blood pressure, and sleep symptoms "
        "using published U.S. screening guidance."
    )
    st.warning(
        "New chest pain, severe trouble breathing, or sudden weakness, vision changes, or "
        "trouble speaking can be urgent. Call your local emergency number now if any of "
        "these are happening."
    )
    with st.expander("Answer screening questions"):
        st.caption("Fictional examples for demonstration only. Review and edit every answer before submitting.")
        with st.container(horizontal=True):
            for number, example in enumerate(GUIDANCE_EXAMPLES, 1):
                st.button(f"Demo Data {number}", key=f"{domain}_guidance_demo_{number}",
                          on_click=load_guidance_example, args=(domain, flow, example))
        if flow.get("screening_guidance_example"):
            st.info("Fictional demo answers loaded. These are not your personal answers.")
        with st.form(f"{domain}_screening_guidance"):
            adult = st.checkbox("I am 18 or older and am neither pregnant nor recently postpartum.", key=f"{domain}_guidance_adult_scope_confirmed")
            fields = st.columns(2)
            with fields[0]:
                age = st.number_input("Age (optional)", min_value=18, max_value=120, value=None, key=f"{domain}_guidance_age")
                systolic = st.number_input(
                    "Systolic blood pressure (optional, mmHg)", min_value=30, max_value=400, value=None, key=f"{domain}_guidance_systolic"
                )
            with fields[1]:
                bmi = st.number_input(
                    "BMI (optional)", min_value=8.0, max_value=120.0, value=None, step=0.1, key=f"{domain}_guidance_bmi"
                )
                diastolic = st.number_input(
                    "Diastolic blood pressure (optional, mmHg)", min_value=15, max_value=300, value=None, key=f"{domain}_guidance_diastolic"
                )
            st.caption("Use both numbers from the same measurement. Select any statements that apply.")
            answers = {
                "adult_scope_confirmed": adult,
                "age": age,
                "bmi": bmi,
                "systolic": systolic,
                "diastolic": diastolic,
                "emergency_symptoms": st.checkbox("I have one of the urgent warning signs listed above.", key=f"{domain}_guidance_emergency_symptoms"),
                "diabetes_symptoms": st.checkbox(
                    "I have unusual thirst, frequent urination, or unexplained weight loss.", key=f"{domain}_guidance_diabetes_symptoms"
                ),
                "diabetes_family_history": st.checkbox("I have a family history of diabetes.", key=f"{domain}_guidance_diabetes_family_history"),
                "known_diabetes": st.checkbox("A clinician has already diagnosed me with diabetes.", key=f"{domain}_guidance_known_diabetes"),
                "repeat_very_high_reading": st.checkbox(
                    "My entered blood pressure is still above 180 systolic or 120 diastolic "
                    "after rechecking at least a minute later.", key=f"{domain}_guidance_repeat_very_high_reading"
                ),
                "sleep_symptoms": st.checkbox(
                    "I frequently snore loudly, gasp or stop breathing in my sleep, "
                    "or feel excessively sleepy during the day.", key=f"{domain}_guidance_sleep_symptoms"
                ),
            }
            submitted = st.form_submit_button("See next steps", type="primary")
        if submitted:
            flow.pop("screening_guidance_result", None)
            if not adult:
                st.error("This check is for adults outside pregnancy and the recent postpartum period.")
            else:
                try:
                    flow["screening_guidance_result"] = request("/api/v1/screening-guidance", answers)
                except ApiError as exc:
                    st.error(str(exc))
        if not (result := flow.get("screening_guidance_result")):
            return
        st.caption("Based on the last submitted answers" + (" — fictional demo." if flow.get("screening_guidance_example") else "."))
        combined = result["combined"]
        st.subheader(f'Combined next step · {combined["title"]}')
        if combined["priority"] in {"emergency", "contact_now"}:
            st.error(combined["detail"])
        elif combined["priority"] in {"prompt", "recheck_now"}:
            st.warning(combined["detail"])
        else:
            st.info(combined["detail"])
        for item in result["items"]:
            with st.container(border=True):
                st.subheader(item["condition"])
                st.markdown(f'**{item["title"]}**')
                st.write(item["detail"])
                st.link_button(f'{item["condition"]} guidance source', item["source_url"])


def screening_research(domain, flow):
    st.header("Screening research")
    st.write("Compare experimental model scores for fictional profiles and see what testing each model studies.")
    selected = None
    with st.container(horizontal=True):
        for number in range(1, 4):
            if st.button(f"Run example {number}", key=f"{domain}_screening_research_{number}"):
                selected = number
    if selected:
        flow.pop("screening_example", None)
        example = f"example-{selected}"
        with st.spinner("Running the research example…"):
            flow["screening_example"] = request(f"/api/v1/screening-research/{example}")
    if not (result := flow.get("screening_example")):
        return

    profile = result["profile"]
    sex = "Male" if profile["recorded_sex"] else "Female"
    smoking = "Current smoker" if profile["current_smoker"] else "Not a current smoker"
    st.caption(
        f'Fictional profile · Age {profile["age_years"]} · {sex} · BMI {profile["bmi"]} · '
        f'Waist {profile["waist_circumference_cm"]:g} cm · '
        f'BP {profile["systolic_bp_mmhg"]:g}/{profile["diastolic_bp_mmhg"]:g} mmHg · {smoking}'
    )
    for item in result["items"]:
        with st.container(border=True):
            st.subheader(item["title"])
            st.write(item["target"])
            if item["research_score_percent"] is not None:
                st.metric("Experimental score", f'{item["research_score_percent"]:g}%')
            st.caption(item["status"])
            st.write(item["guidance"])
            if item["guidance_url"]:
                st.link_button(
                    f'Read {item["title"].lower()} screening guidance',
                    item["guidance_url"],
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


def input_table(values, features):
    st.dataframe([
        {"Feature": features[key]["display_label"], "Value": value_label(key, value), "Unit": features[key]["unit"]}
        for key, value in values.items()
    ], hide_index=True)


def illustrative_score_band(value):
    """Display-only grouping; these bounds are not model or clinical thresholds."""
    if not isinstance(value, (int, float)) or not 0 <= value <= 1:
        return None
    if value < 0.34:
        return "Lower score band (0% to below 34%)"
    if value < 0.67:
        return "Middle score band (34% to below 67%)"
    return "Higher score band (67% to 100%)"


def score_outcome_description(domain):
    """Describe the positive outcome without interpreting the score as risk."""
    return {
        "cardiovascular": "This score relates to recorded significant coronary artery narrowing in the Cleveland study.",
        "diabetes": "This score relates to self-reported existing clinician-diagnosed diabetes in the BRFSS survey, not future diabetes.",
        "lifestyle": "This score relates to fair or poor self-rated general health in the NHANES survey, not a disease diagnosis.",
    }.get(domain)


def score_scale_explanation(value):
    """Describe only the numeric position in the arbitrary display scale."""
    if illustrative_score_band(value) is None:
        return None
    if value < 0.34:
        return "For these inputs, the model's output is toward the lower end of its scale."
    if value < 0.67:
        return "For these inputs, the model's output is in the middle part of its scale."
    return "For these inputs, the model's output is toward the upper end of its scale."


def show_model_estimates(combined=None):
    st.header("Model scores and health context")
    st.caption(
        "Scores use a 0–100% experimental scale. Each study comparison describes "
        "where the score falls in that model’s reference group."
    )
    models = (
        ("cardiovascular", "Cardiovascular"),
        ("diabetes", "Diabetes"),
        ("lifestyle", "Lifestyle"),
    )
    columns = st.columns(4, border=True)
    for column, (domain, name) in zip(columns[:3], models, strict=True):
        with column:
            st.subheader(name)
            estimate = st.session_state.get(f"{domain}_flow", {}).get("result")
            if estimate is None:
                st.caption("No estimate yet")
                st.button(
                    f"Run {name} estimate", key=f"overview_open_{domain}",
                    on_click=select_page, args=(name,),
                )
                continue
            if description := score_outcome_description(domain):
                st.markdown("**Study outcome**")
                st.caption(description)
            st.metric("Experimental model score", f'{estimate["output"]["value"]:.2%}')
            band = illustrative_score_band(estimate["output"]["value"])
            if band:
                st.caption(f"Illustrative only: {band}")
                st.caption(score_scale_explanation(estimate["output"]["value"]))
                st.caption("Arbitrary display range; not health risk, probability, or diagnosis.")
            comparison = estimate.get("study_comparison")
            target = comparison["target_summary"] if comparison else estimate["target_name"]
            st.markdown(f"**Health context** · {target}")
            st.caption(comparison["band_label"] if comparison else "Study comparison unavailable")
    with columns[3]:
        st.subheader("Combined")
        st.markdown("**Prediction score pending**")
        st.caption("Training requires verified test results for all three conditions in the same participants.")
        if combined:
            st.markdown(f'**Combined next step** · {combined["title"]}')
        label = "Review screening guidance" if combined else "Check combined follow-up"
        st.markdown(f"[{label}](#model-follow-up)")


def show_result(result, features):
    comparison = result.get("study_comparison")
    with st.container(border=True):
        score = result["output"]["value"]
        band = illustrative_score_band(score)
        st.markdown("**Study outcome**")
        st.write(score_outcome_description(result.get("domain_key")) or result["target_name"])
        if band:
            st.metric("Experimental model score", f"{score:.2%}")
            st.write(f"**Illustrative score band:** {band}")
            st.write(score_scale_explanation(score))
            st.caption("This score is not a diagnosis or a personal probability.")
            st.caption("These ranges are arbitrary display groupings, not validated health-risk categories, probabilities, diagnoses, or clinical thresholds.")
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


def assessment(module):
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
        overview = st.container()
        show_result(flow["result"], features)
        screening_guidance(domain, flow)
        with overview:
            show_model_estimates(flow.get("screening_guidance_result", {}).get("combined"))
        screening_research(domain, flow)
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
        render_form(domain, features, flow)


def render_form(domain, features, flow):
    initial = flow.get("draft", {})
    st.caption("Load fictional demo data to replace the form values. You can edit them before reviewing.")
    with st.container(horizontal=True):
        for number, preset in enumerate(DEMO_INPUTS[domain], start=1):
            if st.button(f"Demo Data {number}", key=f"{domain}_demo_{number}"):
                initial = preset
                flow.update(draft=preset.copy(), demo_revision=flow.get("demo_revision", 0) + 1)
    # A new widget key lets the preset replace a previously entered draft.
    prefix = f"{domain}_manual_field_{flow.get('demo_revision', 0)}"
    with st.form(f"{domain}_inputs"):
        st.subheader("Enter values")
        columns = st.columns(2)
        inputs = {}
        for index, (key, feature) in enumerate(features.items()):
            with columns[index % 2]:
                value = input_field(feature, initial.get(key), prefix)
            if value is not None:
                inputs[key] = value
        submitted = st.form_submit_button("Review values", type="primary")
    if submitted:
        schema = ModuleSchema(domain, list(features.values()))
        errors = schema.validate_inputs(inputs)
        for messages in errors.values():
            for message in messages:
                st.error(message)
        if not errors:
            flow["inputs"] = inputs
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
        assessment(modules[page])


try:
    main()
except ApiError as exc:
    st.error(str(exc))
    st.button("Retry")
