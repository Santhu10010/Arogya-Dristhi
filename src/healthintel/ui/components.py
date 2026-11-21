"""
Arogya Dristhi Shared UI Components.

Reusable cards, alerts, status badges, buttons, and form components
following DESIGN.md section 6 specifications.
"""
from typing import Optional, Literal, List, Dict, Any
from textwrap import dedent
from html import escape

import streamlit as st

from src.healthintel.ui.theme import theme


def render_domain_header(module, *, icon: str, status_text: str, status_variant: str = "success") -> None:
    """Render a plain-language model identity, scope, and safety notice."""
    st.page_link("pages/1_Home.py", label="Home", icon=":material/arrow_back:", width="content")
    st.title(module.display_name, icon=icon)
    with st.container(horizontal=True, wrap=True, vertical_alignment="center"):
        st.markdown(badge(status_text, variant=status_variant), unsafe_allow_html=True)
        st.caption("Health-awareness information only | Not a diagnosis")

    with st.container(border=True):
        target, population = st.columns([1.2, 1], vertical_alignment="center")
        with target:
            st.caption("What this check looks at")
            st.write(
                module.ui_config.get("public_target_summary")
                or module.target.get("name")
                or "Not documented"
            )
        with population:
            st.caption("Who this check was studied on")
            st.write(module.target.get("eligible_population") or "See the model documentation.")


def render_workflow_steps(current_step: str) -> None:
    """Show the current position in the input, review, estimate workflow."""
    steps = (
        ("form", "Enter information", ":material/edit_note:"),
        ("review", "Review values", ":material/fact_check:"),
        ("result", "View model score", ":material/analytics:"),
    )
    current_index = next((i for i, step in enumerate(steps) if step[0] == current_step), 0)
    with st.container(border=True):
        st.caption("ESTIMATE WORKFLOW")
        columns = st.columns(3)
        for index, (column, (_, label, icon)) in enumerate(zip(columns, steps)):
            with column:
                state = "Complete" if index < current_index else "Current" if index == current_index else "Next"
                variant = "success" if index < current_index else "warning" if index == current_index else "neutral"
                st.markdown(f"{icon} **{index + 1}. {label}**")
                st.markdown(badge(state, variant=variant), unsafe_allow_html=True)


def render_evaluation_snapshot(module) -> None:
    """Show a public-facing scope reminder beside a form.

    Technical metrics remain available on the About This Model page rather than
    competing with the safety information people need before entering values.
    """
    with st.container(border=True):
        st.subheader("Before you continue", icon=":material/info:")
        st.write(
            "This tool compares the information you enter with patterns from a specific study group. "
            "It cannot diagnose, rule out, or confirm a health condition."
        )
        st.caption(
            "If you have symptoms, are worried about your health, or need a medical decision, "
            "speak with a qualified clinician."
        )
        st.page_link("pages/5_About_This_Model.py", label="How this check was developed", icon=":material/analytics:")


def render_contribution_chart(frame, *, feature_column: str, value_column: str = "contribution") -> None:
    """Show signed local feature contributions as a native horizontal bar chart."""
    chart = frame[[feature_column, value_column]].copy()
    chart[value_column] = chart[value_column].astype(float)
    chart = chart.sort_values(value_column, key=lambda values: values.abs(), ascending=True)
    st.bar_chart(chart, x=feature_column, y=value_column, horizontal=True,
                 color=theme.colors["primary"], x_label="Influence on this model score", y_label="")


def render_lime_contribution_chart(frame, *, feature_column: str, value_column: str = "contribution") -> None:
    """Show signed LIME surrogate weights without implying causality."""
    chart = frame[[feature_column, value_column]].copy()
    chart[value_column] = chart[value_column].astype(float)
    chart = chart.sort_values(value_column, key=lambda values: values.abs(), ascending=True)
    st.bar_chart(
        chart,
        x=feature_column,
        y=value_column,
        horizontal=True,
        color=theme.colors["secondary"],
        x_label="Approximate influence on this model score",
        y_label="",
    )


def prediction_output_display(output: Dict[str, Any]) -> tuple[str, str, str]:
    """Format model output without implying calibration the model has not earned."""
    value = float(output["value"])
    if output.get("calibrated", False):
        return (
            "Model probability",
            f"{value * 100:.1f}%",
            "Calibration was evaluated and documented for this model output.",
        )
    if 0.0 <= value <= 1.0:
        return (
            "Scaled model score (not probability)",
            f"{value * 100:.1f}%",
            "Scaled from the model's 0–1 output for display. This percentage is uncalibrated and is not a probability.",
        )
    return (
        "Uncalibrated model score",
        f"{value:.4f}",
        "This uncalibrated model score is not a personal probability or diagnosis.",
    )


def feature_input_label(feature: Dict[str, Any]) -> str:
    """Build a visible input label with its unit and required marker."""
    unit = f" ({feature['unit']})" if feature.get("unit") else ""
    required = " *" if feature.get("required", False) else ""
    return f"{feature['display_label']}{unit}{required}"


def feature_input_help(feature: Dict[str, Any]) -> str:
    """Include documented bounds in field help without inventing defaults."""
    description = feature.get("description", "")
    minimum, maximum = feature.get("minimum_value"), feature.get("maximum_value")
    if minimum is not None and maximum is not None:
        unit = f" {feature['unit']}" if feature.get("unit") else ""
        return f"{description} Accepted range: {minimum} to {maximum}{unit}.".strip()
    return description


def render_validation_summary(errors: Dict[str, Any], schema) -> None:
    """Show actionable validation feedback using display labels, not schema keys."""
    st.error("Some values need attention before you can continue.")
    with st.container(border=True):
        st.markdown("**Complete or correct these fields**")
        for feature_key, messages in errors.items():
            feature = schema.get_feature(feature_key)
            label = feature.get("display_label", feature_key) if feature else feature_key
            if isinstance(messages, str):
                messages = [messages]
            guidance = [
                "Enter a value." if "required" in str(message).lower() else str(message)
                for message in messages
            ]
            st.markdown(f"- **{label}:** {'; '.join(guidance)}")


def _render_html(markup: str) -> None:
    """Render an HTML block after removing Python indentation."""
    st.markdown(dedent(markup).strip(), unsafe_allow_html=True)


# ============================================================================
# COMPONENT: CARD
# ============================================================================

def card(
    title: str,
    content: Any,
    *,
    status: Optional[Literal["success", "warning", "error"]] = None,
    action_label: Optional[str] = None,
    action_url: Optional[str] = None,
    action_disabled: bool = False,
    interactive: bool = False,
    border_color: Optional[str] = None,
    background_color: Optional[str] = None,
    padding: Optional[str] = None,
    margin_bottom: Optional[str] = None,
) -> None:
    """
    Render a card component following DESIGN.md section 6.3.

    Args:
        title: Card title (H3 per DESIGN.md)
        content: Card content (text, markdown, or components)
        status: Optional status for left border and icon
        action_label: Optional action button label
        action_url: Optional URL or query parameter for action
        action_disabled: Whether the action is disabled
        interactive: Whether the whole card is interactive
        border_color: Custom border color (overrides default)
        background_color: Custom background color (overrides default)
        padding: Custom padding (overrides default 24px/16px on small screens)
        margin_bottom: Custom margin bottom (overrides default spacing)
    """
    colors = theme.colors
    shape = theme.shape
    spacing = theme.spacing

    # Determine border color based on status
    if border_color is None:
        if status == "success":
            border_color = colors["success"]
        elif status == "warning":
            border_color = colors["warning"]
        elif status == "error":
            border_color = colors["error"]
        elif status == "info":
            border_color = colors["primary"]
        else:
            border_color = theme.get_border_color(theme.theme)

    # Determine background color
    if background_color is None:
        if status:
            # Status blocks use 10% opacity overlay of the status color
            status_color = {
                "success": colors["success"],
                "warning": colors["warning"],
                "error": colors["error"],
                "info": colors["primary"],
            }[status]
            background_color = theme.get_status_background_color(status_color)
        else:
            background_color = colors["surface"]

    # Default padding and margin
    if padding is None:
        padding = f"{theme.get_spacing(6)} {theme.get_spacing(6)}"
        # DESIGN.md: 16px padding on small screens
        padding_small = f"{theme.get_spacing(4)} {theme.get_spacing(4)}"
    else:
        padding_small = padding

    if margin_bottom is None:
        margin_bottom = theme.get_spacing(6)

    # Keep the wrapper and its children in one Streamlit container. Separate
    # Markdown calls cannot share an HTML parent element.
    with st.container(border=True):
        icon = {"success": ":material/check_circle:",
                "warning": ":material/warning:",
                "error": ":material/error:"}.get(status, "")
        st.subheader(f"{icon} {title}" if icon else title)
        if isinstance(content, str):
            normalized_content = dedent(content).strip()
            if normalized_content.startswith("<"):
                st.html(normalized_content)
            else:
                st.markdown(normalized_content)
        elif callable(content):
            content()
        if action_label:
            button(action_label, variant="primary", url=action_url,
                   disabled=action_disabled)


# ============================================================================
# COMPONENT: BUTTON
# ============================================================================

def button(
    label: str,
    *,
    variant: Literal["primary", "secondary", "tertiary", "destructive"] = "primary",
    url: Optional[str] = None,
    disabled: bool = False,
    loading: bool = False,
    icon: Optional[str] = None,
    style: Optional[str] = None,
    onclick: Optional[str] = None,
) -> None:
    """
    Render a button component following DESIGN.md section 6.1.

    Args:
        label: Button label text
        variant: Button variant (primary, secondary, tertiary, destructive)
        url: Optional URL or query parameter for navigation
        disabled: Whether the button is disabled
        loading: Whether the button shows loading state
        icon: Optional icon to display before label
        style: Additional inline CSS styles
        onclick: Optional JavaScript onclick handler
    """
    colors = theme.colors
    shape = theme.shape
    typography = theme.typography
    spacing = theme.spacing

    # Determine button colors based on variant
    if variant == "primary":
        background_color = colors["primary"]
        text_color = colors["background"]
        border_color = "transparent"
        hover_background = colors["primary"]  # Would be darkened in CSS
    elif variant == "secondary":
        background_color = colors["surface"]
        text_color = colors["text"]
        border_color = theme.get_border_color(theme.theme)
        hover_background = colors["background"]
    elif variant == "tertiary":
        background_color = "transparent"
        text_color = colors["text"]
        border_color = "transparent"
        hover_background = "transparent"
    elif variant == "destructive":
        background_color = colors["error"]
        text_color = colors["background"]
        border_color = "transparent"
        hover_background = colors["error"]  # Would be darkened in CSS
    else:
        raise ValueError(f"Invalid button variant: {variant}")

    if disabled:
        text_color = theme.get_disabled_color(theme.theme)
        border_color = theme.get_disabled_color(theme.theme)
        background_color = colors["surface"] if variant in ["secondary", "tertiary"] else background_color
        opacity = theme.COLOR_OPACITY["disabled"][theme.theme]
    else:
        opacity = 1

    # Button CSS
    button_css = f"""
    <style>
    .healthintel-button {{
        background-color: {background_color};
        color: {text_color};
        border: {shape['border_width']}px solid {border_color};
        border-radius: {shape['border_radius_card']}px;
        padding: 0 {theme.get_spacing(4)};
        height: {theme.CONTROL_HEIGHTS['standard']}px;
        font-family: {typography['font_family_ui']};
        font-size: {typography['body']['size']};
        font-weight: {typography['body_strong']['weight']};
        line-height: {typography['body_strong']['line_height']};
        cursor: pointer;
        display: inline-flex;
        align-items: center;
        justify-content: center;
        gap: {icon and theme.get_spacing(2) or '0'};
        text-decoration: none;
        opacity: {opacity};
        transition: all 0.2s ease;
        min-width: 44px;
        min-height: 44px;
        {style or ''}
    }}

    .healthintel-button:not(:disabled):hover {{
        filter: brightness(0.9);
        {f'text-decoration: underline;' if variant == 'tertiary' else ''}
    }}

    .healthintel-button:focus {{
        outline: 3px solid {colors['primary']};
        outline-offset: 2px;
    }}

    .healthintel-button:disabled {{
        cursor: not-allowed;
    }}

    .healthintel-button-loading {{
        position: relative;
        color: transparent;
    }}

    .healthintel-button-loading::after {{
        content: '';
        position: absolute;
        width: 16px;
        height: 16px;
        border: 2px solid {text_color};
        border-radius: 50%;
        border-top-color: transparent;
        animation: healthintel-spin 1s linear infinite;
    }}

    @keyframes healthintel-spin {{
        to {{ transform: rotate(360deg); }}
    }}
    </style>
    """

    _render_html(button_css)

    # Determine button content
    if loading:
        button_class = "healthintel-button healthintel-button-loading"
        aria_label = f"{label} (loading)"
        content = ""
    else:
        button_class = "healthintel-button"
        aria_label = label
        content = f"{icon + ' ' if icon else ''}{label}"

    # Determine HTML tag and attributes
    if url and not disabled and not loading:
        tag = "a"
        href_attr = f'href="{url}"'
        onclick_attr = f'onclick="{onclick}"' if onclick else ""
        button_html = f'<{tag} class="{button_class}" {href_attr} {onclick_attr} aria-label="{aria_label}" {f"aria-disabled=\"true\"" if disabled else ""}>{content}</{tag}>'
        page_paths = {
            "Home": "pages/1_Home.py",
            "Cardiovascular": "pages/2_Cardiovascular.py",
            "Diabetes": "pages/3_Diabetes.py",
            "Lifestyle": "pages/4_Lifestyle.py",
            "About_This_Model": "pages/5_About_This_Model.py",
        }
        page_name = url.partition("=")[2] if url.startswith("?page=") else None
        page_path = page_paths.get(page_name)
        if page_path:
            st.page_link(page_path, label=label, icon=icon, width="content")
        else:
            st.link_button(label, url, type="secondary", icon=icon, width="content")
    else:
        # Use Streamlit native button for non-URL buttons so it functions correctly inside containers without raw html issues
        if st.button(label, disabled=disabled or loading, key=f"btn_{hash(label + str(url)) % 100000}"):
            if onclick:
                # onclick behavior if needed
                pass


# ============================================================================
# COMPONENT: ALERT
# ============================================================================

def alert(
    title: str,
    message: str,
    *,
    variant: Literal["success", "warning", "error", "info"] = "info",
    dismissible: bool = False,
) -> None:
    """
    Render an alert panel following DESIGN.md section 6.8.

    Args:
        title: Alert title
        message: Alert message content
        variant: Alert type (success, warning, error, info)
        dismissible: Whether the alert can be dismissed
    """
    colors = theme.colors
    spacing = theme.spacing

    # Map variant to color
    variant_colors = {
        "success": colors["success"],
        "warning": colors["warning"],
        "error": colors["error"],
        "info": colors["primary"],
    }
    border_color = variant_colors[variant]
    background_color = theme.get_status_background_color(border_color)

    # Generate unique ID for dismissible alerts
    alert_id = f"alert_{hash(title + message) % 10000}" if dismissible else None

    # Alert CSS
    alert_css = f"""
    <style>
    .healthintel-alert {{
        border-left: 4px solid {border_color};
        background-color: {background_color};
        padding: {theme.get_spacing(3)} {theme.get_spacing(4)};
        margin-bottom: {theme.get_spacing(4)};
        border-radius: 0 {theme.shape['border_radius_input']}px {theme.shape['border_radius_input']}px 0;
        position: relative;
    }}

    .healthintel-alert-title {{
        font-size: {theme.typography['body_strong']['size']};
        font-weight: {theme.typography['body_strong']['weight']};
        line-height: {theme.typography['body_strong']['line_height']};
        color: {colors['text']};
        margin: 0 0 {theme.get_spacing(1)} 0;
        display: flex;
        align-items: center;
        gap: {theme.get_spacing(2)};
    }}

    .healthintel-alert-message {{
        font-size: {theme.typography['body']['size']};
        line-height: {theme.typography['body']['line_height']};
        color: {colors['text']};
        margin: 0;
    }}

    .healthintel-alert-dismiss {{
        position: absolute;
        top: {theme.get_spacing(3)};
        right: {theme.get_spacing(3)};
        background: none;
        border: none;
        color: {colors['text']};
        cursor: pointer;
        padding: {theme.get_spacing(1)};
        border-radius: {theme.shape['border_radius_input']}px;
        min-width: 44px;
        min-height: 44px;
        display: flex;
        align-items: center;
        justify-content: center;
    }}

    .healthintel-alert-dismiss:hover {{
        background-color: rgba(0, 0, 0, 0.1);
    }}
    </style>
    """

    _render_html(alert_css)

    # Variant icons
    variant_icons = {
        "success": "✅",
        "warning": "⚠️",
        "error": "❌",
        "info": "ℹ️",
    }
    icon = variant_icons[variant]

    # Dismiss button HTML
    dismiss_button = ""
    dismiss_script = ""
    if dismissible and alert_id:
        dismiss_button = f"""
        <button class="healthintel-alert-dismiss"
                onclick="document.getElementById('{alert_id}').style.display='none'"
                aria-label="Dismiss alert">
            ✕
        </button>
        """

    # Alert HTML
    safe_title = escape(title)
    safe_message = escape(message).replace("\n", "<br>")
    alert_html = f"""
    <div class="healthintel-alert" id="{alert_id or ''}" role="alert">
        <h4 class="healthintel-alert-title">
            {icon} {safe_title}
        </h4>
        <div class="healthintel-alert-message">
            {safe_message}
        </div>
        {dismiss_button}
    </div>
    """

    # Render alert markup directly; Markdown can misparse the closing </div>
    # when the message contains multiple lines, exposing it as visible text.
    st.html(dedent(alert_html).strip())


# ============================================================================
# COMPONENT: STATUS BADGE
# ============================================================================

def badge(
    text: str,
    variant: Literal["success", "warning", "error", "neutral"] = "neutral",
) -> str:
    """
    Render a status badge following DESIGN.md section 6.8 and return HTML string with inline styles.

    Args:
        text: Badge text
        variant: Badge variant (success, warning, error, neutral)

    Returns:
        HTML string for the badge
    """
    colors = theme.colors
    shape = theme.shape
    typography = theme.typography

    # Map variant to color
    variant_colors = {
        "success": colors["success"],
        "warning": colors["warning"],
        "error": colors["error"],
        "neutral": colors["secondary"],
    }
    background_color = variant_colors[variant]
    text_color = colors["background"] if variant != "neutral" else colors["text"]

    return (
        f'<span style="background-color: {background_color}; color: {text_color}; '
        f"border-radius: {shape['border_radius_pill']}px; "
        f"padding: {theme.get_spacing(2)} {theme.get_spacing(3)}; "
        f"font-size: {typography['small']['size']}; "
        f"font-weight: {typography['small']['weight']}; "
        f"line-height: {typography['small']['line_height']}; "
        f'display: inline-block; white-space: nowrap;">{text}</span>'
    )


# ============================================================================
# COMPONENT: PROGRESS INDICATOR
# ============================================================================

def progress(
    label: str,
    value: Optional[float] = None,
    *,
    indeterminate: bool = False,
) -> None:
    """
    Render a progress indicator following DESIGN.md section 6.9.

    Args:
        label: Progress label text (required per DESIGN.md)
        value: Progress value between 0 and 1 (for determinate progress)
        indeterminate: Whether to show indeterminate progress
    """
    colors = theme.colors
    spacing = theme.spacing
    typography = theme.typography

    if value is not None and not (0 <= value <= 1):
        raise ValueError("Progress value must be between 0 and 1")

    # Progress CSS
    progress_css = f"""
    <style>
    .healthintel-progress {{
        margin-bottom: {theme.get_spacing(4)};
    }}

    .healthintel-progress-label {{
        font-size: {typography['body']['size']};
        line-height: {typography['body']['line_height']};
        color: {colors['text']};
        margin-bottom: {theme.get_spacing(2)};
    }}

    .healthintel-progress-bar {{
        background-color: {colors['surface']};
        border-radius: {theme.shape['border_radius_pill']}px;
        height: 8px;
        overflow: hidden;
        position: relative;
    }}

    .healthintel-progress-fill {{
        background-color: {colors['primary']};
        height: 100%;
        border-radius: {theme.shape['border_radius_pill']}px;
        transition: width 0.3s ease;
    }}

    .healthintel-progress-indeterminate {{
        background-color: {colors['surface']};
        border-radius: {theme.shape['border_radius_pill']}px;
        height: 8px;
        overflow: hidden;
        position: relative;
    }}

    .healthintel-progress-indeterminate::before {{
        content: '';
        position: absolute;
        top: 0;
        left: -100%;
        width: 100%;
        height: 100%;
        background-color: {colors['primary']};
        animation: healthintel-progress-indeterminate 2s linear infinite;
        border-radius: {theme.shape['border_radius_pill']}px;
    }}

    @keyframes healthintel-progress-indeterminate {{
        0% {{ left: -100%; }}
        100% {{ left: 100%; }}
    }}

    @media (prefers-reduced-motion: reduce) {{
        .healthintel-progress-indeterminate::before {{
            animation: none;
            width: 100%;
            left: 0;
        }}
    }}
    </style>
    """

    st.markdown(progress_css, unsafe_allow_html=True)

    # Progress HTML
    if indeterminate:
        progress_html = f"""
        <div class="healthintel-progress">
            <div class="healthintel-progress-label">{label}</div>
            <div class="healthintel-progress-indeterminate" role="progressbar" aria-label="{label}"></div>
        </div>
        """
    else:
        width = f"{value * 100}%" if value is not None else "0%"
        progress_html = f"""
        <div class="healthintel-progress">
            <div class="healthintel-progress-label">{label}</div>
            <div class="healthintel-progress-bar" role="progressbar" aria-label="{label}" aria-valuenow="{value * 100 if value else 0}" aria-valuemin="0" aria-valuemax="100">
                <div class="healthintel-progress-fill" style="width: {width};"></div>
            </div>
        </div>
        """

    st.markdown(progress_html, unsafe_allow_html=True)


# ============================================================================
# COMPONENT DEMO (for testing)
# ============================================================================

def demo_components():
    """Demonstrate all components for testing and development."""
    st.markdown("## UI Components Demo")

    # Cards
    st.markdown("### Cards")
    card(
        title="Default Card",
        content="This is a standard card with default styling.",
        margin_bottom=theme.get_spacing(4),
    )

    card(
        title="Success Card",
        content="This card shows a success status with green left border.",
        status="success",
        action_label="View Details",
        margin_bottom=theme.get_spacing(4),
    )

    card(
        title="Warning Card",
        content="This card shows a warning status for review needed.",
        status="warning",
        action_label="Review",
        action_disabled=True,
        margin_bottom=theme.get_spacing(4),
    )

    card(
        title="Error Card",
        content="This card shows an error status for invalid input.",
        status="error",
        action_label="Fix Issue",
        margin_bottom=theme.get_spacing(4),
    )

    # Buttons
    st.markdown("### Buttons")
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        button("Primary", variant="primary")
    with col2:
        button("Secondary", variant="secondary")
    with col3:
        button("Tertiary", variant="tertiary")
    with col4:
        button("Destructive", variant="destructive")

    st.markdown("---")
    col1, col2, col3 = st.columns(3)
    with col1:
        button("Disabled", variant="primary", disabled=True)
    with col2:
        button("With Icon", variant="primary", icon="📊")
    with col3:
        button("Loading", variant="primary", loading=True)

    # Alerts
    st.markdown("### Alerts")
    alert(
        title="Success Alert",
        message="Action completed successfully.",
        variant="success",
    )
    alert(
        title="Warning Alert",
        message="Please review the extracted values before proceeding.",
        variant="warning",
        dismissible=True,
    )
    alert(
        title="Error Alert",
        message="Invalid input detected. Please correct the highlighted fields.",
        variant="error",
    )
    alert(
        title="Information Alert",
        message="This is an informational message about the model's limitations.",
        variant="info",
    )

    # Badges
    st.markdown("### Status Badges")
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        badge("Active", variant="success")
    with col2:
        badge("In Review", variant="warning")
    with col3:
        badge("Blocked", variant="error")
    with col4:
        badge("Neutral", variant="neutral")

    # Progress Indicators
    st.markdown("### Progress Indicators")
    progress("Determinate Progress", value=0.65)
    progress("Indeterminate Progress", indeterminate=True)

    st.markdown("---")
    st.markdown("*All components follow DESIGN.md specifications*")
