"""
Cardiovascular Domain Page & Prediction Workflow.

Implements manual entry form, structured report upload, validation,
pre-prediction review, prediction execution, SHAP explanation, and result display
following DESIGN.md sections 5.4, 5.7, 5.8 and PLAN.md C4/C7 & Phase 5 (R1-R5).
"""
import streamlit as st
import pandas as pd

from src.healthintel.ui.components import (
    card, alert, feature_input_help, feature_input_label,
    render_domain_header, render_workflow_steps, render_contribution_chart,
    render_evaluation_snapshot, render_lime_contribution_chart, prediction_output_display,
    render_validation_summary,
)
from src.healthintel.services.model_registry import registry
from src.healthintel.domain.cardiovascular import cardiovascular_schema
from src.healthintel.services.prediction import prediction_service
from src.healthintel.services.report_parser import report_parser_service


CARDIO_CATEGORY_LABELS = {
    "sex": {0: "Female", 1: "Male"},
    "cp": {1: "Typical angina", 2: "Atypical angina", 3: "Non-anginal pain", 4: "Asymptomatic"},
    "fbs": {0: "No", 1: "Yes"},
    "restecg": {0: "Normal", 1: "ST-T wave abnormality", 2: "Left ventricular hypertrophy"},
    "exang": {0: "No", 1: "Yes"},
    "slope": {1: "Upsloping", 2: "Flat", 3: "Downsloping"},
    "thal": {3: "Normal", 6: "Fixed defect", 7: "Reversible defect"},
}


def _category_label(feature_key, value):
    return CARDIO_CATEGORY_LABELS.get(feature_key, {}).get(value, str(value))


def _input_summary(inputs):
    return pd.DataFrame([
        {
            "Feature": cardiovascular_schema.get_feature(key)["display_label"],
            "Value": _category_label(key, value) if key in CARDIO_CATEGORY_LABELS else value,
            "Unit": cardiovascular_schema.get_feature(key).get("unit", ""),
        }
        for key, value in inputs.items()
    ])


def main():
    """Render cardiovascular prediction workflow."""
    from src.healthintel.services.auth_service import require_authentication
    require_authentication()

    module = registry.get_module("cardiovascular")
    if not module:
        st.error("Cardiovascular module not found.")
        return

    render_domain_header(
        module,
        icon=":material/monitor_heart:",
        status_text="Available for health-awareness learning" if module.is_available else "This check is unavailable",
        status_variant="success" if module.is_available else "warning",
    )
    if not module.is_available:
        alert(
            title="Cardiovascular estimation is unavailable",
            message=module.ui_config.get("unavailable_message", "The verified model artifact is unavailable."),
            variant="warning",
        )
        return

    # Non-diagnostic notice
    alert(
        title="This check does not diagnose heart disease",
        message="It compares the values you enter with patterns from a specific Cleveland Clinic study group. "
                "It cannot confirm, rule out, or diagnose a condition and does not provide treatment advice.",
        variant="warning",
    )

    # Initialize workflow session state
    if "cv_step" not in st.session_state:
        st.session_state.cv_step = "form"  # 'form', 'report_review', 'review', 'result'
    if "cv_inputs" not in st.session_state:
        st.session_state.cv_inputs = {}
    if "cv_result" not in st.session_state:
        st.session_state.cv_result = None
    if "cv_report_confirmed" not in st.session_state:
        st.session_state.cv_report_confirmed = False
    inputs_df = _input_summary(st.session_state.cv_inputs)

    # Input method selection (Manual vs Report Upload)
    st.subheader("Choose how to enter information")
    input_mode = st.segmented_control(
        "Input method",
        options=["Enter manually", "Upload a supported report"],
        default="Enter manually",
        key="cv_input_method",
        width="stretch",
    )
    render_workflow_steps(st.session_state.cv_step)

    # ----------------------------------------------------
    # REPORT UPLOAD MODE
    # ----------------------------------------------------
    if st.session_state.cv_step == "form" and "Upload a supported report" in input_mode:
        st.subheader("Upload a supported structured report")
        st.write(
            "Upload a structured CSV or JSON report. Extracted values are only candidates: "
            "review and confirm them before they are used. Processing stays local and the report is not retained."
        )

        uploaded_file = st.file_uploader("Choose structured report file (.csv or .json)", type=["csv", "json"])

        if uploaded_file is not None:
            file_bytes = uploaded_file.getvalue()
            candidates, parse_errors = report_parser_service.parse_uploaded_file(file_bytes, uploaded_file.name, "cardiovascular")

            if parse_errors:
                for err in parse_errors:
                    st.error(err)

            if candidates:
                st.success(f"Successfully extracted {len(candidates)} candidate values from report.")
                st.markdown("#### Review and Confirm Extracted Candidate Values")
                st.markdown("Review or edit every extracted value before confirming it for the estimation flow.")

                confirmed_candidates = {}
                with st.form("report_confirm_form"):
                    for k, v in candidates.items():
                        feat_def = cardiovascular_schema.get_feature(k)
                        if feat_def:
                            label = feat_def["display_label"]
                            if feat_def["data_type"] == "integer":
                                confirmed_candidates[k] = st.number_input(label, value=int(v), step=1)
                            elif feat_def["data_type"] == "number":
                                confirmed_candidates[k] = st.number_input(label, value=float(v), step=0.1)
                            else:
                                confirmed_candidates[k] = st.text_input(label, value=str(v))

                    agree_confirm = st.checkbox("I have reviewed these extracted values and confirm they are correct for estimation.")
                    submit_report = st.form_submit_button("Proceed with Confirmed Values")

                    if submit_report:
                        if not agree_confirm:
                            st.error("You must explicitly confirm the extracted values before proceeding.")
                        else:
                            errors = cardiovascular_schema.validate_inputs(confirmed_candidates)
                            if errors:
                                render_validation_summary(errors, cardiovascular_schema)
                            else:
                                st.session_state.cv_inputs = confirmed_candidates
                                st.session_state.cv_report_confirmed = True
                                st.session_state.cv_step = "review"
                                st.rerun()

        if st.button("Clear Upload & Reset"):
            st.session_state.cv_inputs = {}
            st.session_state.cv_report_confirmed = False
            st.session_state.cv_step = "form"
            st.rerun()

        return

    # ----------------------------------------------------
    # STEP 1: MANUAL INPUT FORM
    # ----------------------------------------------------
    if st.session_state.cv_step == "form":
        form_column, context_column = st.columns([1.55, 1], vertical_alignment="top")
        with form_column:
            st.subheader("Enter the supported values")
            st.caption("Fields marked * are required. Enter a value within the displayed range; choose a category for every selector.")

            with st.form("cardio_form"):
                sorted_features = cardiovascular_schema.get_sorted_features()
                form_values = {}

                col1, col2 = st.columns(2)

                for idx, feature in enumerate(sorted_features):
                    target_col = col1 if idx % 2 == 0 else col2
                    key = feature["feature_key"]
                    label = feature_input_label(feature)
                    stored_val = st.session_state.cv_inputs.get(key)

                    with target_col:
                        if feature["data_type"] == "integer":
                            min_v = int(feature.get("minimum_value", 0))
                            max_v = int(feature.get("maximum_value", 300))
                            default_val = int(stored_val) if stored_val is not None else None
                            form_values[key] = st.number_input(
                                label,
                                min_value=min_v,
                                max_value=max_v,
                                value=default_val,
                                step=1,
                                help=feature_input_help(feature)
                            )
                        elif feature["data_type"] == "number":
                            min_v = float(feature.get("minimum_value", 0.0))
                            max_v = float(feature.get("maximum_value", 10.0))
                            default_val = float(stored_val) if stored_val is not None else None
                            form_values[key] = st.number_input(
                                label,
                                min_value=min_v,
                                max_value=max_v,
                                value=default_val,
                                step=0.1,
                                help=feature_input_help(feature)
                            )
                        elif feature["data_type"] == "category":
                            allowed = feature.get("allowed_values", [0, 1])
                            default_idx = allowed.index(stored_val) if stored_val in allowed else None
                            form_values[key] = st.selectbox(
                                label,
                                options=allowed,
                                index=default_idx,
                                placeholder="Choose an option",
                                format_func=lambda value, feature_key=key: _category_label(feature_key, value),
                                help=feature_input_help(feature),
                            )

                submitted = st.form_submit_button("Review values", type="primary", icon=":material/arrow_forward:")
                if submitted:
                    errors = cardiovascular_schema.validate_inputs(form_values)
                    if errors:
                        render_validation_summary(errors, cardiovascular_schema)
                    else:
                        st.session_state.cv_inputs = form_values
                        st.session_state.cv_step = "review"
                        st.rerun()

        # ----------------------------------------------------
        with context_column:
            render_evaluation_snapshot(module)

    # STEP 2: PRE-PREDICTION REVIEW
    # ----------------------------------------------------
    elif st.session_state.cv_step == "review":
        st.subheader("Review before estimating")
        card(
            title="Values to be used",
            content="Review your entered values below before generating the model estimate.",
        )

        inputs_df = _input_summary(st.session_state.cv_inputs)
        st.dataframe(inputs_df, hide_index=True)

        with st.container(horizontal=True, wrap=True, vertical_alignment="center"):
            if st.button("Edit information", icon=":material/edit:"):
                st.session_state.cv_step = "form"
                st.rerun()
            if st.button("View model score", type="primary"):
                try:
                    result = prediction_service.predict("cardiovascular", st.session_state.cv_inputs)
                    st.session_state.cv_result = result
                    st.session_state.cv_step = "result"
                    st.rerun()
                except Exception as e:
                    st.error(f"Prediction error: {e}")

    # ----------------------------------------------------
    # STEP 3: RESULT PRESENTATION
    # ----------------------------------------------------
    elif st.session_state.cv_step == "result":
        res = st.session_state.cv_result
        if not res:
            st.session_state.cv_step = "form"
            st.rerun()

        st.subheader("Your model score and factor explanation")

        output = res["output"]
        output_label, output_display, output_note = prediction_output_display(output)

        expl = res["explanation"]
        expl_df = pd.DataFrame(expl["features"])
        expl_df["Feature Name"] = expl_df["feature_key"].apply(lambda k: cardiovascular_schema.get_feature(k)["display_label"])
        expl_df["Direction"] = expl_df["direction"].map({
            "increased_model_output": "Higher model output",
            "decreased_model_output": "Lower model output",
        }).fillna("Not available")

        score_column, analysis_column = st.columns([0.8, 1.2], vertical_alignment="top")
        with score_column:
            with st.container(border=True):
                st.metric(output_label, output_display)
                st.markdown(f"**Target:** {res['target_name']}")
                st.caption(output_note)
            with st.expander("Review values used"):
                st.dataframe(inputs_df, hide_index=True)

        with analysis_column:
            with st.container(border=True):
                st.subheader("Factors that influenced this score")
                st.caption("These factors show how this model used your information. They do not show medical causes.")
                render_contribution_chart(expl_df, feature_column="Feature Name")
                with st.expander("View exact contributions"):
                    st.dataframe(
                        expl_df[["Feature Name", "Direction", "contribution"]].rename(
                            columns={"contribution": "Contribution"}
                        ),
                        hide_index=True,
                    )

        lime_expl = res.get("lime_explanation", {})
        with st.expander("Technical explanation details"):
            st.caption(lime_expl.get("scope", "Approximate model explanation for technical review; not causal."))
            if lime_expl.get("features") and "error" not in lime_expl:
                lime_df = pd.DataFrame(lime_expl["features"])
                lime_df["Feature Name"] = lime_df["feature_key"].apply(lambda k: cardiovascular_schema.get_feature(k)["display_label"])
                render_lime_contribution_chart(lime_df, feature_column="Feature Name")
                st.dataframe(
                    lime_df[["Feature Name", "direction", "contribution"]].rename(
                        columns={"direction": "Direction", "contribution": "Local surrogate weight"}
                    ),
                    hide_index=True,
                )
            else:
                st.info("LIME is unavailable for this estimate. The primary SHAP explanation is shown above.")

        alert(
            title="Model Limitations & Non-Diagnostic Notice",
            message="\n".join([f"• {lim}" for lim in res["limitations"]]),
            variant="warning",
        )

        if st.button("Start New Estimate"):
            st.session_state.cv_inputs = {}
            st.session_state.cv_result = None
            st.session_state.cv_step = "form"
            st.rerun()


if __name__ == "__main__":
    main()
