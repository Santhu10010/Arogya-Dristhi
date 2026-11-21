"""
Arogya Dristhi: Educational health-awareness prototype.

Streamlit entry point with shared navigation, theme, configuration, and authentication guard.
Follows PRD.md, DESIGN.md, and ARCHITECTURE.md requirements.
"""
import streamlit as st

from config.settings import settings
from src.healthintel.ui.navigation import initialize_navigation
from src.healthintel.ui.theme import theme, initialize_theme
from src.healthintel.services.auth_service import require_authentication, clear_session_and_auth


def configure_page():
    """Configure Streamlit page settings from DESIGN.md and configuration."""
    st.set_page_config(
        page_title="Arogya Dristhi",
        page_icon="🫀",  # Heart emoji as placeholder
        layout="wide",
        initial_sidebar_state="collapsed",  # Use custom navigation instead
    )

    # Store current year for footer
    if "current_year" not in st.session_state:
        from datetime import datetime
        st.session_state.current_year = datetime.now().year


_INTRO_COMPLETED_KEY = "intro_completed"


def _should_redirect_to_intro(current_page_title: str) -> bool:
    """Return True if the user must be redirected to the Intro page.

    This applies when the user has not completed the intro in this session
    and is trying to access any page other than Intro itself.
    """
    if st.session_state.get(_INTRO_COMPLETED_KEY):
        return False
    return current_page_title != "Intro"


def main():
    """Main application entry point with required authentication guard."""
    configure_page()

    # Initialize the theme and register hidden built-in navigation before the
    # auth guard can stop the script. This prevents Streamlit's default sidebar
    # from appearing on the sign-in screen.
    initialize_theme()
    navigation = initialize_navigation()
    current_page = st.navigation(
        list(navigation.page_objects.values()),
        position="hidden",
    )
    # Determine if we're on the Intro page (after potential redirect).
    intro_active = current_page.title == "Intro"

    # The sign-in screen keeps the shared header so the app shell is visible
    # while the user signs in. The header is hidden only after authentication
    # when the one-time Intro screen is active.
    if not st.session_state.get("authenticated"):
        navigation.render_header(intro_active=False)

    # Authentication still blocks every model page.
    require_authentication()

    # After auth, enforce the one-time Intro gate: redirect to Intro if
    # the user hasn't completed it and is not already on the Intro page.
    # This also blocks direct URL access to other pages before the intro.
    if _should_redirect_to_intro(current_page.title):
        st.switch_page("pages/0_Intro.py")

    # Re-check intro_active after potential redirect (script restarts on switch_page).
    intro_active = current_page.title == "Intro"

    # Suppress custom header, navbar, and footer entirely on the Intro screen.
    if not intro_active:
        navigation.render_header(intro_active=False)

    current_page.run()

    if not intro_active:
        navigation.render_footer(intro_active=False)


if __name__ == "__main__":
    main()
