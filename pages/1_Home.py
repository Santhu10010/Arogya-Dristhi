"""Arogya Dristhi home and independent model-domain selection."""
import streamlit as st

from src.healthintel.services.model_registry import registry
from src.healthintel.ui.components import alert, badge


DOMAIN_PAGES = {
    "cardiovascular": ("pages/2_Cardiovascular.py", ":material/monitor_heart:"),
    "diabetes": ("pages/3_Diabetes.py", ":material/water_drop:"),
    "lifestyle": ("pages/4_Lifestyle.py", ":material/directions_walk:"),
}


def _render_domain_card(domain_key):
    module = registry.get_module(domain_key)
    if module is None:
        return

    page, icon = DOMAIN_PAGES[domain_key]
    available = module.is_available
    is_lifestyle_module = domain_key == "lifestyle"
    is_diabetes_learning_module = domain_key == "diabetes" and not available
    status_text = (
        "Sleep Habits Learning Module — In Progress"
        if is_lifestyle_module
        else "Diabetes Patterns Learning Module — In Review"
        if is_diabetes_learning_module
        else "Available for health-awareness learning"
        if available
        else "Temporarily unavailable"
    )
    status_variant = "warning" if is_lifestyle_module or not available else "success"

    with st.container(border=True):
        st.subheader(module.display_name, icon=icon)
        st.markdown(badge(status_text, variant=status_variant), unsafe_allow_html=True)
        st.write(module.ui_config.get("card_description", "Independent model module."))

        st.markdown(
            f"**What it looks at**  \n{module.ui_config.get('public_target_summary') or module.target.get('name') or 'Not documented'}"
        )
        st.caption(module.target.get("eligible_population") or "Study-group details are available in How this check was developed.")

        if is_lifestyle_module:
            st.caption("Learn what the module studies and why personal estimates are not available yet.")
        elif is_diabetes_learning_module:
            st.caption("Explore the study evidence and why it does not provide a personal diabetes score.")
        elif not available:
            alert(
                title="This check is temporarily unavailable",
                message=module.ui_config.get("unavailable_message", "This model is currently unavailable."),
                variant="warning",
            )

        st.page_link(page, label=module.ui_config.get("action_label", "Review model"), icon=icon)


def main():
    """Render the home page."""
    from src.healthintel.services.auth_service import require_authentication
    require_authentication()

    if not registry:
        st.error("The model registry could not load. Check the module configuration and try again.")
        return

    st.caption("HEALTH-AWARENESS INFORMATION · NOT A DIAGNOSIS")
    with st.container(border=True):
        intro, summary = st.columns([2, 1], vertical_alignment="center")
        with intro:
            st.title("Arogya Dristhi")
            st.write(
                "Explore separate health-awareness checks and learn what their results can—and cannot—tell you."
            )
        with summary:
            st.metric("Available health-awareness check", "1")
            st.metric("Learning modules in progress", "2")

    alert(
        title="Important: this is not medical advice",
        message=(
            "These checks do not diagnose, rule out, or confirm a health condition, and their scores are not personal probabilities. "
            "If you have symptoms, are worried about your health, or need a medical decision, speak with a qualified clinician."
        ),
        variant="warning",
    )

    st.header("Choose a health topic")
    st.write(
        "Each topic uses a separate model and study group. Their results are not combined into one overall health score."
    )

    columns = st.columns(3)
    for column, domain_key in zip(columns, DOMAIN_PAGES):
        with column:
            _render_domain_card(domain_key)

    st.subheader("How to use these checks")
    how_columns = st.columns(3)
    guidance = (
        (":material/visibility:", "Understand the topic", "Read what each check looks at and who it was studied on."),
        (":material/edit_note:", "Check every value", "Use the displayed units and ranges, then review your information before continuing."),
        (":material/analytics:", "Use results carefully", "Factor explanations describe model patterns, not causes or medical reasoning."),
    )
    for column, (icon, heading, body) in zip(how_columns, guidance):
        with column:
            with st.container(border=True):
                st.subheader(heading, icon=icon)
                st.write(body)

    alert(
        title="Privacy and data handling",
        message=(
            "User-entered health values and uploaded reports remain temporary in session memory by default. "
            "The local MVP does not persist personal health information."
        ),
        variant="info",
    )


if __name__ == "__main__":
    main()
