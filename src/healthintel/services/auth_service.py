"""
Supabase Authentication service for Arogya Dristhi.

Provides secure email/password sign-in via Supabase Auth Python client.
Validates the signed-in user session server-side using Supabase's get_user(jwt).
Enforces identity-only authentication, clears session state on logout/expiry/failure,
and strictly ensures no health data, inputs, reports, predictions, or explanations are sent to Supabase.
"""
import os
import logging
from typing import Optional, Dict, Any
import streamlit as st
from supabase import create_client, Client
from supabase_auth.errors import AuthApiError

logger = logging.getLogger("healthintel.auth")


def _get_supabase_client() -> Optional[Client]:
    """Create and return Supabase client using project URL and publishable key."""
    supabase_url = os.getenv("SUPABASE_URL")
    supabase_key = os.getenv("SUPABASE_PUBLISHABLE_KEY") or os.getenv("SUPABASE_ANON_KEY")

    if not supabase_url or not supabase_key:
        return None

    return create_client(supabase_url, supabase_key)


def verify_session(access_token: str) -> Optional[Dict[str, Any]]:
    """
    Verify Supabase access token server-side using Supabase Auth's get_user(jwt).
    Distinguishes confirmed invalid/expired tokens from temporary network/service failures.
    Returns user data if valid, raises or signals transient errors distinctly.
    """
    if not access_token:
        return None

    # Check if mock mode is active for tests
    if os.getenv("MOCK_SUPABASE") == "true" or os.getenv("HEALTHINTEL_ENV") == "test":
        if access_token.startswith("mock_valid_token_"):
            return {"id": "mock_user_123", "email": "researcher@example.com", "user_metadata": {}}
        return None

    client = _get_supabase_client()
    if not client:
        logger.error("Supabase client not configured")
        return None

    try:
        response = client.auth.get_user(access_token)
        if response and response.user:
            return {
                "id": response.user.id,
                "email": response.user.email,
                "user_metadata": response.user.user_metadata or {}
            }
        return None
    except Exception as e:
        err_str = str(e).lower()
        if any(token_err in err_str for token_err in ["expired", "invalid jwt", "unauthorized", "invalid format"]):
            logger.warning(f"Session token expired or invalid: {e}")
            return None
        logger.error(f"Transient session verification failure: {e}")
        raise RuntimeError("Transient network or service error during session verification.") from e


def sign_in_with_email_password(email: str, password: str) -> Dict[str, Any]:
    """
    Authenticate user via Supabase Auth email/password sign-in.
    Sends email and password over HTTPS to Supabase Auth.
    Returns access_token and user data on success.
    Never retains password in session state.
    """
    # Check mock mode for tests
    if os.getenv("MOCK_SUPABASE") == "true" or os.getenv("HEALTHINTEL_ENV") == "test":
        if email == "valid@example.com" and password == "correctpassword":
            return {
                "access_token": "mock_valid_token_123",
                "user": {"id": "mock_user_123", "email": email}
            }
        else:
            raise AuthApiError({"message": "Invalid login credentials"}, 400)

    client = _get_supabase_client()
    if not client:
        raise ValueError("Supabase is not configured (SUPABASE_URL and SUPABASE_PUBLISHABLE_KEY required).")

    try:
        response = client.auth.sign_in_with_password({
            "email": email,
            "password": password
        })
        if response.session and response.user:
            return {
                "access_token": response.session.access_token,
                "user": {"id": response.user.id, "email": response.user.email}
            }
        raise AuthApiError({"message": "No session returned"}, 400)
    except AuthApiError as e:
        # Re-raise with message for error handling
        raise
    except Exception as e:
        logger.error(f"Sign-in error: {e}")
        raise AuthApiError({"message": "Authentication failed"}, 500)


def clear_session_and_auth():
    """
    Purge all authentication credentials and health workflow session state.
    Called on logout, token expiry, or auth failure.
    """
    keys_to_clear = [
        "authenticated", "user_email", "access_token", "user_id",
        "ls_step", "ls_inputs", "ls_result",
        "cv_step", "cv_inputs", "cv_result",
        "db_step", "db_inputs", "db_result"
    ]
    for key in list(st.session_state.keys()):
        if key in keys_to_clear or key.startswith("ls_") or key.startswith("cv_") or key.startswith("db_"):
            del st.session_state[key]
    st.session_state.authenticated = False


def render_auth_wall() -> bool:
    """Render a two-column sign-in and data-handling view."""
    login_column, details_column = st.columns([1.45, 1], vertical_alignment="top")

    # Logo path (derived from project root Arogya Dristhi logo.png)
    logo_path = os.path.join(os.path.dirname(__file__), "..", "..", "..", "assets", "logo_navbar.png")

    with login_column:
        with st.container(border=True):
            if os.path.exists(logo_path):
                st.image(logo_path, width=56)
            st.caption("PRIVATE LOCAL ACCESS")
            st.title("Sign in", icon=":material/lock_person:")
            st.write("Sign in to open Arogya Dristhi's health-awareness learning tools.")

            with st.form("healthintel_signin_form"):
                email = st.text_input("Email address", placeholder="you@example.com")
                password = st.text_input("Password", type="password")
                submit = st.form_submit_button("Sign in", type="primary", width="stretch")

                if submit:
                    if not email or not password:
                        st.error("Please enter both your email address and password.")
                        return False
                    try:
                        result = sign_in_with_email_password(email, password)
                        access_token = result.get("access_token")
                        user = result.get("user")
                        verified_user = verify_session(access_token)
                        if verified_user:
                            st.session_state.authenticated = True
                            st.session_state.user_email = user.get("email")
                            st.session_state.access_token = access_token
                            st.session_state.user_id = user.get("id")
                            st.success("Sign-in successful. Loading the application...")
                            st.rerun()
                        clear_session_and_auth()
                        st.error("Sign-in failed: the server could not verify the session.")
                        return False
                    except AuthApiError as error:
                        clear_session_and_auth()
                        error_text = str(error)
                        if "Invalid login credentials" in error_text or "Invalid email or password" in error_text:
                            st.error("Sign-in failed: invalid email or password.")
                        else:
                            st.error("Sign-in failed. Check your credentials and network connection.")
                        return False
                    except Exception:
                        clear_session_and_auth()
                        st.error("Sign-in failed. Check your credentials and network connection.")
                        return False

    with details_column:
        with st.container(border=True):
            st.subheader("Data isolation", icon=":material/shield_lock:")
            st.write(
                "Supabase Auth verifies identity only. Health inputs, uploaded reports, "
                "predictions, and explanations are not sent to Supabase."
            )
            st.caption("Credentials are transmitted to Supabase Auth over HTTPS for sign-in.")

        with st.container(border=True):
            st.subheader("Use results carefully", icon=":material/analytics:")
            st.write(
                "Each check has its own study group and limitations. Model scores are for health awareness; "
                "they are not diagnoses or treatment advice."
            )

    return False

def require_authentication():
    """
    Guard function called at the start of every page.
    Verifies stored access token server-side via Supabase get_user.
    If expired or invalid, clears state and shows auth wall.
    Handles transient network errors gracefully without destroying valid user sessions.
    """
    if "authenticated" not in st.session_state:
        st.session_state.authenticated = False

    if not st.session_state.authenticated:
        render_auth_wall()
        st.stop()

    access_token = st.session_state.get("access_token")
    if not access_token:
        clear_session_and_auth()
        st.warning("No access token found. Please sign in again.")
        render_auth_wall()
        st.stop()

    try:
        session_data = verify_session(access_token)
        if not session_data:
            clear_session_and_auth()
            st.warning("Your session has expired or token verification failed. Please sign in again.")
            render_auth_wall()
            st.stop()
    except Exception as e:
        st.warning("Temporary network or service error verifying your session. Please check your connection and retry.")
        if st.button("Retry Session Verification"):
            st.rerun()
        st.stop()
