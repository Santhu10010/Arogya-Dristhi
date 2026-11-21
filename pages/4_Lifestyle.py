"""
Lifestyle Domain Page — Research Definition in Progress.

Per PRD.md §6.3, when a defensible lifestyle target, suitable labeled data,
and evaluation are not available/validated, the module MUST be shown as
"research definition in progress" and display NO numeric lifestyle risk score.
"""
import streamlit as st

from src.healthintel.ui.components import alert, render_domain_header
from src.healthintel.services.model_registry import registry


def main():
    """Render the public, educational lifestyle in-progress page."""
    from src.healthintel.services.auth_service import require_authentication
    require_authentication()

    module = registry.get_module("lifestyle")
    if not module:
        st.error("Lifestyle module configuration not found.")
        return

    render_domain_header(
        module,
        icon=":material/directions_walk:",
        status_text="Sleep Habits Learning Module — In Progress",
        status_variant="warning",
    )

    alert(
        title="Personal sleep estimates are not available yet",
        message=(
            "This learning module explains the sleep topic being studied. It does not provide a personal health score, "
            "prediction, or probability."
        ),
        variant="warning",
    )

    st.write(
        "This module explains a sleep topic under study: self-reported usual weekday or workday sleep under seven hours. "
        "Its current evidence is not strong enough to support a personal estimate."
    )

    st.subheader("What this learning module studies")
    col1, col2 = st.columns(2)
    with col1:
        st.markdown(f"**Sleep topic:**  \n{module.ui_config.get('public_target_summary', 'Sleep habits under study')}")
        st.caption(module.ui_config.get("public_target_summary", ""))
    with col2:
        st.markdown(
            f"**Study information:**  \n{module.manifest.get('dataset', {}).get('dataset_name', 'NHANES 2021-2023')}"
        )
        st.caption("Technical dataset details are available in How this module was developed.")

    st.subheader("Why there is no personal score")
    with st.container(border=True):
        st.write(
            "The sleep topic and study information are documented, but the current model evidence is not strong "
            "enough for a responsible personal estimate."
        )
        st.caption("Technical evidence details are available below for people who want to read more.")

    st.markdown("---")
    st.page_link(
        "pages/5_About_This_Model.py",
        label="How this module was developed",
        icon=":material/description:",
    )


if __name__ == "__main__":
    main()
