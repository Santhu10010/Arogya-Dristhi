"""
Arogya Dristhi UI Theme System.

Applies DESIGN.md tokens to Streamlit components and provides theme-aware styling.
"""
from typing import Literal

import streamlit as st

from config.ui_tokens import (
    get_tokens,
    get_shadow as _get_shadow,
    get_border_color as _get_border_color,
    get_disabled_color as _get_disabled_color,
    get_status_background_color as _get_status_background_color,
    COLOR_OPACITY,
    CONTROL_HEIGHTS,
    BREAKPOINTS,
    ThemeName,
)


class Theme:
    """Theme manager for applying DESIGN.md tokens."""

    # Expose module-level constants so callers can reach them via
    # the global ``theme`` instance (e.g. ``theme.COLOR_OPACITY``).
    COLOR_OPACITY = COLOR_OPACITY
    CONTROL_HEIGHTS = CONTROL_HEIGHTS
    BREAKPOINTS = BREAKPOINTS

    def __init__(self, theme: ThemeName = "light"):
        self.theme = theme
        self.tokens = get_tokens(theme)

    @property
    def colors(self):
        return self.tokens["colors"]

    @property
    def typography(self):
        return self.tokens["typography"]

    @property
    def spacing(self):
        return self.tokens["spacing"]

    @property
    def shape(self):
        return self.tokens["shape"]

    @property
    def elevation(self):
        return self.tokens["elevation"]

    # ------------------------------------------------------------------
    # Proxy helpers: delegate to the module-level functions in
    # config.ui_tokens so that callers can write ``theme.get_shadow(…)``
    # instead of importing the functions separately.
    # ------------------------------------------------------------------

    @staticmethod
    def get_border_color(theme_name: ThemeName = "light") -> str:
        """Get border color with appropriate opacity for *theme_name*."""
        return _get_border_color(theme_name)

    @staticmethod
    def get_disabled_color(theme_name: ThemeName = "light") -> str:
        """Get disabled-state color with appropriate opacity."""
        return _get_disabled_color(theme_name)

    @staticmethod
    def get_shadow(level: int, theme_name: ThemeName = "light") -> str:
        """Get CSS box-shadow value for the given elevation level."""
        return _get_shadow(level, theme_name)

    @staticmethod
    def get_status_background_color(color: str) -> str:
        """Get a 10 % opacity background tint for status blocks."""
        return _get_status_background_color(color)

    def get_css(self) -> str:
        """Generate CSS styles based on the current theme."""
        colors = self.colors
        typography = self.typography
        spacing = self.spacing
        shape = self.shape

        # Generate CSS variables
        css_vars = []
        css_vars.append(f":root {{")
        css_vars.append(f"  --healthintel-theme: {self.theme};")

        # Color variables
        for name, value in colors.items():
            css_vars.append(f"  --healthintel-color-{name}: {value};")

        # Typography variables
        for name, config in typography.items():
            if isinstance(config, dict):
                for prop, value in config.items():
                    css_var_name = f"--healthintel-{name}-{prop.replace('_', '-')}"
                    css_vars.append(f"  {css_var_name}: {value};")
            else:
                css_var_name = f"--healthintel-{name.replace('_', '-')}"
                css_vars.append(f"  {css_var_name}: {config};")

        # Spacing variables
        for i, value in enumerate(spacing["scale"]):
            css_vars.append(f"  --healthintel-spacing-{i + 1}: {value}px;")
        css_vars.append(f"  --healthintel-spacing-default-gap: {spacing['default_gap']}px;")
        css_vars.append(f"  --healthintel-spacing-compact-gap: {spacing['compact_gap']}px;")
        css_vars.append(f"  --healthintel-spacing-label-gap: {spacing['label_gap']}px;")

        # Shape variables
        css_vars.append(f"  --healthintel-border-radius-input: {shape['border_radius_input']}px;")
        css_vars.append(f"  --healthintel-border-radius-card: {shape['border_radius_card']}px;")
        css_vars.append(f"  --healthintel-border-radius-panel: {shape['border_radius_panel']}px;")
        css_vars.append(f"  --healthintel-border-radius-pill: {shape['border_radius_pill']}px;")
        css_vars.append(f"  --healthintel-border-width: {shape['border_width']}px;")

        # Control heights
        for name, height in CONTROL_HEIGHTS.items():
            css_vars.append(f"  --healthintel-control-height-{name}: {height}px;")

        css_vars.append(f"  --healthintel-nav-css-version: 2026-11-20-v5;")
        css_vars.append(f"}}")

        # Component styles
        component_styles = []

        # Base styles
        component_styles.append(f"""
        /* Shared application chrome; all values come from DESIGN.md tokens. */
        .stApp,
        [data-testid="stAppViewContainer"] {{
            background-color: {colors['background']};
            color: {colors['text']};
        }}

        .block-container {{
            width: 100%;
            max-width: 1400px;
            padding-top: 24px;
            padding-bottom: 48px;
        }}

        [data-testid="stHeader"] {{
            background-color: {colors['background']};
        }}

        /* Bordered containers (st.container(border=True), stForm): Surface bg, token border, card radius.
       Streamlit adds data-test-wrap="false" to stVerticalBlock when border=True is used.
       This selector targets ONLY actual bordered containers, excluding navbar column internals. */

        /* Footer container (bordered) */
        [data-testid="stVerticalBlockBorderWrapper"]:has(a[href*="About-This-Model"]) {{
            background-color: {colors['surface']};
            border: 1px solid {_get_border_color(self.theme)};
            border-radius: var(--healthintel-border-radius-card);
        }}

        /* Card containers: stVerticalBlock with data-test-wrap="false" (Streamlit's marker for border=True).
           The keyed navbar is explicitly excluded. */
        [data-testid="stMainBlockContainer"] [data-testid="stVerticalBlock"][data-test-wrap="false"]:not(.st-key-main-navigation) {{
            background-color: {colors['surface']};
            border: 1px solid {_get_border_color(self.theme)};
            border-radius: var(--healthintel-border-radius-card);
        }}

        /* Hover for interactive bordered containers (cards, not navbar). */
        [data-testid="stMainBlockContainer"] [data-testid="stVerticalBlock"][data-test-wrap="false"]:not(.st-key-main-navigation):hover {{
            border-color: {colors['secondary']};
            box-shadow: {_get_shadow(1, self.theme)};
        }}

        [data-testid="stPageLink"] a {{
            border-radius: var(--healthintel-border-radius-input);
            min-height: var(--healthintel-control-height-standard);
            padding: 0 12px;
        }}

        [data-testid="stPageLink"] a[aria-current="page"] {{
            color: {colors['primary']};
            border-bottom: 3px solid {colors['primary']};
            font-weight: {typography['body_strong']['weight']};
        }}

        /* Keyed navbar: sticky as one complete brand-and-links unit. */
        .st-key-main-navigation {{
            position: sticky;
            top: 60px;  /* Below Streamlit header (60px) */
            z-index: 1000;
            background-color: {colors['surface']};
            display: flex;
            flex-direction: column;
            align-items: stretch;
            border: 1px solid {_get_border_color(self.theme)};
            border-radius: var(--healthintel-border-radius-card);
        }}

        /* Outer columns row (brand_col + links_col): fill full width, center vertically. */
        .st-key-main-navigation > [data-testid="stHorizontalBlock"] {{
            display: flex;
            width: 100%;
            align-items: center;
        }}

        /* Shared navbar: brand column. */
        .st-key-main-navigation [data-testid="stColumn"]:first-child {{
            flex: 0 0 auto;
            padding-right: 1rem;
        }}

        /* Brand row (logo + name): align horizontally within brand column. */
        .st-key-main-navigation [data-testid="stColumn"]:first-child [data-testid="stHorizontalBlock"] {{
            display: flex;
            align-items: center;
        }}

        /* Links column: grow to fill available width. */
        .st-key-main-navigation [data-testid="stColumn"]:last-child {{
            flex: 1 1 auto;
        }}

        /* Links row: fill the links column width and push links to right edge.
           The links row is nested: stColumn > stVerticalBlock > stLayoutWrapper > stHorizontalBlock. */
        .st-key-main-navigation [data-testid="stColumn"]:last-child [data-testid="stVerticalBlock"] [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"] {{
            display: flex;
            width: 100%;
            align-items: center;
            gap: var(--healthintel-spacing-3);
            justify-content: flex-end;
        }}

        [data-testid="stMetric"] {{
            background-color: {colors['surface']};
            border: 1px solid {_get_border_color(self.theme)};
            border-radius: var(--healthintel-border-radius-card);
            padding: var(--healthintel-spacing-4);
        }}

        .stButton > button,
        .stFormSubmitButton > button,
        [data-testid="stPageLink"] a {{
            min-height: var(--healthintel-control-height-standard);
            border-radius: var(--healthintel-border-radius-card);
            font-weight: {typography['body_strong']['weight']};
        }}

        .stButton > button[kind="primary"],
        .stFormSubmitButton > button[kind="primaryFormSubmit"] {{
            background-color: {colors['primary']};
            border-color: {colors['primary']};
            color: {colors['background']};
        }}

        [data-testid="stTextInputRootElement"],
        [data-testid="stNumberInputContainer"],
        [data-testid="stTextArea"] textarea,
        [data-testid="stSelectbox"] div:has(> input[role="combobox"]),
        [data-testid="stMultiSelect"] [role="combobox"] {{
            background-color: {colors['surface']} !important;
            border: 1px solid {_get_border_color(self.theme)} !important;
            color: {colors['text']} !important;
            min-height: var(--healthintel-control-height-standard);
            border-radius: var(--healthintel-border-radius-input);
        }}

        [data-testid="stTextInputField"],
        [data-testid="stNumberInputField"],
        [data-testid="stTextArea"] textarea,
        [data-testid="stSelectbox"] input[role="combobox"],
        [data-testid="stMultiSelect"] input {{
            color: {colors['text']};
        }}

        [data-testid="stTextInputRootElement"]:focus-within,
        [data-testid="stNumberInputContainer"]:focus-within,
        [data-testid="stTextArea"] textarea:focus,
        [data-testid="stSelectbox"] div:has(> input[role="combobox"]):focus-within,
        [data-testid="stMultiSelect"] [role="combobox"]:focus-within {{
            border-color: {colors['primary']} !important;
            outline: 3px solid {colors['primary']};
            outline-offset: 2px;
        }}

        [data-testid="stDataFrame"],
        [data-testid="stTable"] {{
            border: 1px solid {_get_border_color(self.theme)};
            border-radius: var(--healthintel-border-radius-card);
            overflow: hidden;
        }}

        @media (max-width: 599px) {{
            .block-container {{
                padding: 16px 16px 32px;
            }}
        }}

        .healthintel-app {{
            font-family: {typography['font_family_ui']};
            color: {colors['text']};
            background-color: {colors['background']};
        }}

        .healthintel-card {{
            background-color: {colors['surface']};
            border-radius: var(--healthintel-border-radius-card);
            border: var(--healthintel-border-width) solid {_get_border_color(self.theme)};
            padding: var(--healthintel-spacing-default-gap);
            margin-bottom: var(--healthintel-spacing-default-gap);
        }}

        .healthintel-card:hover {{
            box-shadow: {_get_shadow(1, self.theme)};
            border-color: {colors['secondary']};
        }}

        .healthintel-button-primary {{
            background-color: {colors['primary']};
            color: {colors['background']};
            border-radius: var(--healthintel-border-radius-card);
            padding: 0 var(--healthintel-spacing-4);
            height: var(--healthintel-control-height-standard);
            border: none;
            font-weight: {typography['body_strong']['weight']};
            cursor: pointer;
        }}

        .healthintel-button-primary:hover {{
            filter: brightness(0.9);
        }}

        .healthintel-button-primary:focus {{
            outline: 3px solid {colors['primary']};
            outline-offset: 2px;
        }}

        .healthintel-button-primary:disabled {{
            opacity: {COLOR_OPACITY['disabled'][self.theme]};
            cursor: not-allowed;
        }}

        .healthintel-status-success {{
            border-left: 4px solid {colors['success']};
            background-color: {_get_status_background_color(colors['success'])};
            padding: var(--healthintel-spacing-3) var(--healthintel-spacing-4);
            color: {colors['text']};
        }}

        .healthintel-status-warning {{
            border-left: 4px solid {colors['warning']};
            background-color: {_get_status_background_color(colors['warning'])};
            padding: var(--healthintel-spacing-3) var(--healthintel-spacing-4);
            color: {colors['text']};
        }}

        .healthintel-status-error {{
            border-left: 4px solid {colors['error']};
            background-color: {_get_status_background_color(colors['error'])};
            padding: var(--healthintel-spacing-3) var(--healthintel-spacing-4);
            color: {colors['text']};
        }}

        .healthintel-input {{
            background-color: {colors['surface']};
            color: {colors['text']};
            border: var(--healthintel-border-width) solid {_get_border_color(self.theme)};
            border-radius: var(--healthintel-border-radius-input);
            padding: 0 var(--healthintel-spacing-3);
            height: var(--healthintel-control-height-standard);
            font-family: {typography['font_family_ui']};
        }}

        .healthintel-input:hover {{
            border-color: {colors['secondary']};
        }}

        .healthintel-input:focus {{
            outline: 3px solid {colors['primary']};
            outline-offset: 2px;
            border-color: {colors['primary']};
        }}

        .healthintel-input:disabled {{
            background-color: {colors['surface']};
            color: {_get_disabled_color(self.theme)};
            border-color: {_get_disabled_color(self.theme)};
            cursor: not-allowed;
        }}
        """)

        return "\n".join(css_vars) + "\n".join(component_styles)

    def apply_to_streamlit(self):
        """Apply theme CSS to Streamlit."""
        css = self.get_css()
        st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)

    def get_spacing(self, index: int) -> str:
        """Get spacing value by index (1-based)."""
        if 1 <= index <= len(self.spacing["scale"]):
            return f"{self.spacing['scale'][index - 1]}px"
        raise ValueError(f"Spacing index must be between 1 and {len(self.spacing['scale'])}, got {index}")

    def get_typography_style(self, style_name: str) -> dict:
        """Get typography style configuration."""
        if style_name in self.typography and isinstance(self.typography[style_name], dict):
            return self.typography[style_name]
        raise ValueError(f"Unknown typography style: {style_name}")


def get_current_theme() -> ThemeName:
    """Get current theme based on settings and system preference."""
    from config.settings import settings

    theme_setting = settings.theme
    if theme_setting == "system":
        # Simplified system detection - in a real app, detect system preference
        return "light"
    return theme_setting


def initialize_theme():
    """Initialize and apply the theme to the Streamlit app."""
    global theme
    theme_name = get_current_theme()
    theme.theme = theme_name
    theme.tokens = get_tokens(theme_name)
    theme.apply_to_streamlit()
    return theme


# Keep imports side-effect free; app.py applies the theme after page config.
theme = Theme(get_current_theme())
