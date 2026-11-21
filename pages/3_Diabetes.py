"""All-adult diabetes data learning module.

The BRFSS candidate is deliberately not a personal assessment: its endpoint is
recorded diabetes status at interview and its external evidence does not support
individual classification. No health information is collected on this page.
"""

import streamlit as st

from src.healthintel.services.model_registry import registry
from src.healthintel.ui.components import alert, render_domain_header


def _evidence_card(title: str, body: str) -> None:
    """Render one plain-language evidence card using the shared surface style."""
    with st.container(border=True):
        st.subheader(title)
        st.write(body)


def main() -> None:
    """Render the public BRFSS diabetes-patterns learning page."""
    from src.healthintel.services.auth_service import require_authentication

    require_authentication()
    module = registry.get_module("diabetes")
    if not module:
        st.error("Diabetes learning module configuration not found.")
        return

    render_domain_header(
        module,
        icon=":material/water_drop:",
        status_text="Diabetes Patterns Learning Module — In Review",
        status_variant="warning",
    )
    alert(
        title="Personal diabetes estimates are not available",
        message=(
            "This module explains patterns found in a U.S. adult survey. It does not collect your health information, "
            "calculate your risk, diagnose diabetes, or replace clinical testing."
        ),
        variant="warning",
    )
    st.write(
        "The model study looked at how common survey responses were associated with a participant reporting "
        "that a clinician had already diagnosed diabetes. That is different from predicting who will develop diabetes."
    )

    st.subheader("What the study examined")
    study, inputs = st.columns(2, vertical_alignment="top")
    with study:
        _evidence_card(
            "Who was included",
            "Adults in the U.S. Behavioral Risk Factor Surveillance System (BRFSS), a telephone survey. "
            "The source data includes the recorded female and male categories; it does not represent every adult equally.",
        )
    with inputs:
        _evidence_card(
            "Information used in the study",
            "Age group, recorded sex, BMI, smoking status, leisure-time activity, self-rated health, and days of "
            "poor physical or mental health. These describe survey patterns; they do not prove causes.",
        )

    st.subheader("What the evaluation found")
    evidence, meaning = st.columns(2, vertical_alignment="top")
    with evidence:
        with st.container(border=True):
            st.metric("Ability to separate groups in a new survey", "0.785")
            st.caption("ROC-AUC on 342,539 adults in the untouched 2025 BRFSS evaluation dataset.")
            st.caption("This is a study-level performance measure, not your chance of having diabetes.")
    with meaning:
        _evidence_card(
            "Why no personal score is shown",
            "At the study's fixed reporting threshold, the model identified only about 10 of every 100 people with "
            "a recorded diabetes status. That is not reliable enough for a personal health check.",
        )

    st.subheader("How to use this learning module")
    first, second, third = st.columns(3, vertical_alignment="top")
    with first:
        _evidence_card("1. Learn the difference", "A model score, a diagnosis, and a future-risk prediction are different things.")
    with second:
        _evidence_card("2. Read the limits", "Survey data are self-reported and cross-sectional, so they cannot establish what will happen to an individual.")
    with third:
        _evidence_card("3. Use clinical testing when needed", "Only qualified clinicians and appropriate tests can assess or diagnose diabetes.")

    with st.expander("Technical evidence for academic review"):
        st.markdown(
            "- 2025 external ROC-AUC: **0.785** (95% CI: **0.783–0.787**)  \n"
            "- Recorded-female ROC-AUC: **0.78**; recorded-male ROC-AUC: **0.79**  \n"
            "- The model remains **in review** and is intentionally not connected to a personal-input form."
        )
    st.page_link("pages/5_About_This_Model.py", label="Read the model information", icon=":material/description:")


if __name__ == "__main__":
    main()
