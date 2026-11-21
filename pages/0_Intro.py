"""Arogya Dristhi introductory animation screen.

Plays the branded logo animation once before the Home page.
Respects prefers-reduced-motion and provides a clear Continue action.
Does not replay after the user continues or skips.
"""
import base64
import os
import streamlit as st
from datetime import datetime

# Session state key for tracking whether the intro has been shown.
_INTRO_COMPLETED_KEY = "intro_completed"


def _project_root() -> str:
    """Return the project root directory from this page file's location."""
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _video_path() -> str:
    """Resolve the intro video path relative to the project root."""
    return os.path.join(_project_root(), "Creating_logo_intro_animation_bd12dfa6_1080p.mp4")


def _logo_path() -> str:
    """Resolve the logo path relative to the project root."""
    return os.path.join(_project_root(), "assets", "logo_symbol.png")


def _render_intro() -> None:
    """Render the centered intro video/fallback; the Continue button follows in normal flow."""
    video_path = _video_path()
    logo_path = _logo_path()

    # DESIGN.md tokens: Primary #176B67, Background #F4F7F8
    BG = "#F4F7F8"

    video_b64 = ""
    if os.path.exists(video_path):
        with open(video_path, "rb") as handle:
            video_b64 = base64.b64encode(handle.read()).decode("ascii")

    logo_src = ""
    if os.path.exists(logo_path):
        with open(logo_path, "rb") as handle:
            logo_src = "data:image/png;base64," + base64.b64encode(handle.read()).decode("ascii")

    # Centered, bounded intro media area within normal page flow.
    # Video scales to fit within max dimensions, static logo visible during load.
    st.html(f"""
    <style>
      .healthintel-intro-container {{
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        padding: 2rem 1rem;
        background: {BG};
      }}

      .healthintel-intro-media {{
        position: relative;
        width: 100%;
        max-width: 960px;
        aspect-ratio: 16 / 9;
        display: flex;
        align-items: center;
        justify-content: center;
        overflow: hidden;
        background: {BG};
      }}

      .healthintel-intro-video {{
        width: 100%;
        height: 100%;
        object-fit: contain;
        border: none;
        background: transparent;
        display: none;
      }}

      .healthintel-intro-fallback {{
        display: flex;
        align-items: center;
        justify-content: center;
        width: 100%;
        height: 100%;
      }}

      .healthintel-intro-fallback img {{
        max-width: 100%;
        max-height: 100%;
        height: auto;
        width: auto;
        object-fit: contain;
      }}

      @media (prefers-reduced-motion: reduce) {{
        .healthintel-intro-video {{ display: none !important; }}
        .healthintel-intro-fallback {{ display: flex !important; }}
      }}
    </style>
    <div class="healthintel-intro-container">
      <div class="healthintel-intro-media">
        {"<video class='healthintel-intro-video' muted playsinline preload='auto' onerror='showFallback()' onplaying='hideFallback()'><source src='data:video/mp4;base64," + video_b64 + "' type='video/mp4'></video>" if video_b64 else ""}
        <div class="healthintel-intro-fallback" id="healthintel-intro-fallback">
          {"<img src='" + logo_src + "' alt='Arogya Dristhi logo'>" if logo_src else ""}
        </div>
      </div>
    </div>
    <script>
      function showFallback() {{
        var fb = document.getElementById('healthintel-intro-fallback');
        var v = document.querySelector('.healthintel-intro-video');
        if (fb) fb.style.display = 'flex';
        if (v) v.style.display = 'none';
      }}
      function hideFallback() {{
        var fb = document.getElementById('healthintel-intro-fallback');
        if (fb) fb.style.display = 'none';
      }}
      (function() {{
        var v = document.querySelector('.healthintel-intro-video');
        var fb = document.getElementById('healthintel-intro-fallback');
        if (!v) return;
        var reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
        if (reduced) {{
          v.style.display = 'none';
          if (fb) fb.style.display = 'flex';
          return;
        }}
        if (fb) fb.style.display = 'flex';
        if (v) v.style.display = 'none';
        var startVideo = function() {{
          v.play().then(function() {{
            hideFallback();
            v.style.display = 'block';
          }}).catch(function() {{
            showFallback();
          }});
        }};
        var delayStart = setTimeout(function() {{
          startVideo();
          clearTimeout(delayStart);
        }}, 1500);
        ['click', 'keydown', 'scroll'].forEach(function(event) {{
          document.addEventListener(event, function() {{
            clearTimeout(delayStart);
            showFallback();
          }}, {{ once: true }});
        }});
      }})();
    </script>
    """, unsafe_allow_javascript=True)

    # Native Streamlit Continue button in normal document flow.
    if st.button("Continue to Arogya Dristhi", type="primary", width="stretch"):
        st.session_state[_INTRO_COMPLETED_KEY] = True
        st.switch_page("pages/1_Home.py")


def main():
    """Render the intro screen and handle navigation to Home."""
    from src.healthintel.services.auth_service import require_authentication
    require_authentication()

    # Store current year for footer
    if "current_year" not in st.session_state:
        st.session_state.current_year = datetime.now().year

    # If the intro has already been completed in this session, go straight to Home.
    if st.session_state.get(_INTRO_COMPLETED_KEY):
        st.switch_page("pages/1_Home.py")

    # Render the centered intro (video/fallback + Continue button).
    _render_intro()


if __name__ == "__main__":
    main()