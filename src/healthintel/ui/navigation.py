"""Shared Streamlit app navigation and public safety footer."""

import os
import streamlit as st


class Navigation:
    """Build the shared top navigation and public safety footer."""

    # All routable pages, including the one-time Intro screen (default page).
    PAGES = (
        ("Intro", "pages/0_Intro.py", ":material/play_circle:"),
        ("Home", "pages/1_Home.py", ":material/home:"),
        ("Cardiovascular", "pages/2_Cardiovascular.py", ":material/monitor_heart:"),
        ("Diabetes", "pages/3_Diabetes.py", ":material/water_drop:"),
        ("Lifestyle", "pages/4_Lifestyle.py", ":material/directions_walk:"),
        ("About This Model", "pages/5_About_This_Model.py", ":material/analytics:"),
    )

    # Pages shown in the persistent header navbar (excludes the transient Intro).
    NAVBAR_PAGES = (
        ("Home", "pages/1_Home.py", ":material/home:"),
        ("Cardiovascular", "pages/2_Cardiovascular.py", ":material/monitor_heart:"),
        ("Diabetes", "pages/3_Diabetes.py", ":material/water_drop:"),
        ("Lifestyle", "pages/4_Lifestyle.py", ":material/directions_walk:"),
        ("About This Model", "pages/5_About_This_Model.py", ":material/analytics:"),
    )

    # Logo asset paths (derived from project root Arogya Dristhi logo.png)
    _LOGO_SYMBOL = os.path.join(os.path.dirname(__file__), "..", "..", "..", "assets", "logo_navbar.png")

    def __init__(self) -> None:
        self.page_objects = {
            label: st.Page(
                path,
                title=label,
                icon=icon,
                url_path=label.lower().replace(" ", "-"),
                default=index == 0,
            )
            for index, (label, path, icon) in enumerate(self.PAGES)
        }

    def render_header(self, intro_active: bool = False) -> None:
        """Show a compact notice, brand, and responsive horizontal navigation.

        Args:
            intro_active: If True, hide the navbar links so the Intro screen
                cannot be bypassed without completing it. The Continue button
                on the Intro page remains the way to proceed.
        """
        st.caption(
            "HEALTH-AWARENESS INFORMATION - NOT A DIAGNOSIS",
            help="Outputs describe model behavior and limitations; they are not medical advice.",
        )
        # The key creates a stable CSS hook for the sticky navbar. It avoids
        # coupling the layout to Streamlit's generated nesting structure.
        with st.container(border=True, key="main-navigation"):
            # Brand area: logo beside "Arogya Dristhi" on one row.
            brand_col, links_col = st.columns([1, 4], vertical_alignment="center")
            with brand_col:
                if os.path.exists(self._LOGO_SYMBOL):
                    # Logo beside brand name on the same row.
                    logo_col, name_col = st.columns([0.3, 0.7], vertical_alignment="center")
                    with logo_col:
                        st.image(self._LOGO_SYMBOL, width=28)
                    with name_col:
                        st.markdown(
                            '<span style="font-family: var(--healthintel-font-family-ui);'
                            'font-size: var(--healthintel-body-large-size);'
                            'font-weight: var(--healthintel-body-large-weight);'
                            'line-height: var(--healthintel-body-large-line-height);'
                            'color: var(--healthintel-color-text);">Arogya Dristhi</span>',
                            unsafe_allow_html=True,
                        )
                else:
                    st.markdown(
                        '<span style="font-family: var(--healthintel-font-family-ui);'
                        'font-size: var(--healthintel-body-large-size);'
                        'font-weight: var(--healthintel-body-large-weight);'
                        'line-height: var(--healthintel-body-large-line-height);'
                        'color: var(--healthintel-color-text);">'
                        ':material/monitor_heart: Arogya Dristhi</span>',
                        unsafe_allow_html=True,
                    )
            with links_col:
                if not intro_active:
                    # Navigation links on the same row as the brand.
                    with st.container(horizontal=True, wrap=True, vertical_alignment="center"):
                        for label, _, icon in self.NAVBAR_PAGES:
                            st.page_link(
                                self.page_objects[label],
                                label=label,
                                icon=icon,
                                width="content",
                            )

    def render_footer(self, intro_active: bool = False) -> None:
        """Show the persistent academic-use notice and model-information link.

        Args:
            intro_active: If True, hide the "Model information" link so the Intro
                screen cannot be bypassed via the footer.
        """
        with st.container(border=True):
            left, right = st.columns([3, 1], vertical_alignment="center")
            with left:
                st.markdown("**Educational health-awareness notice**")
                st.caption(
                    "This tool does not diagnose, treat, or rule out health conditions. Scores are not personal probabilities. "
                    "Health inputs remain temporary in session memory by default."
                )
            with right:
                if not intro_active:
                    st.page_link(
                        self.page_objects["About This Model"],
                        label="How this works",
                        icon=":material/analytics:",
                        width="stretch",
                    )
        st.caption(f"Arogya Dristhi Health-Awareness Tool | {st.session_state.get('current_year', 2026)}")


def initialize_navigation() -> Navigation:
    """Create the shared navigation instance."""
    return Navigation()
