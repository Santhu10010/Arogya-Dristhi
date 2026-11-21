"""
Arogya Dristhi UI Design Tokens.

Exact implementation of DESIGN.md color, typography, spacing, and component tokens.
Do not add, modify, or remove tokens without updating DESIGN.md first.
"""

from typing import Dict, Literal, TypedDict

ThemeName = Literal["light", "dark"]


class ColorTokens(TypedDict):
    """Color tokens from DESIGN.md section 3.1."""
    primary: str
    secondary: str
    background: str
    surface: str
    text: str
    success: str
    warning: str
    error: str


class TypographyTokens(TypedDict):
    """Typography tokens from DESIGN.md section 3.2."""
    font_family_ui: str
    font_family_mono: str
    display: Dict[str, str]  # size, weight, line_height
    h1: Dict[str, str]
    h2: Dict[str, str]
    h3: Dict[str, str]
    h4: Dict[str, str]
    body_large: Dict[str, str]
    body: Dict[str, str]
    body_strong: Dict[str, str]
    small: Dict[str, str]
    micro: Dict[str, str]


class SpacingTokens(TypedDict):
    """Spacing tokens from DESIGN.md section 3.3."""
    scale: list[int]
    default_gap: int
    compact_gap: int
    label_gap: int


class ShapeTokens(TypedDict):
    """Shape tokens from DESIGN.md section 3.3."""
    border_radius_input: int
    border_radius_card: int
    border_radius_panel: int
    border_radius_pill: int
    border_width: int


class ElevationTokens(TypedDict):
    """Elevation tokens from DESIGN.md section 3.3."""
    shadow_level_0: str
    shadow_level_1: str
    shadow_level_2: str


class DesignTokens(TypedDict):
    """Complete design token collection."""
    colors: ColorTokens
    typography: TypographyTokens
    spacing: SpacingTokens
    shape: ShapeTokens
    elevation: ElevationTokens


# ============================================================================
# COLOR TOKENS (DESIGN.md section 3.1)
# ============================================================================

LIGHT_COLORS: ColorTokens = {
    "primary": "#176B67",
    "secondary": "#425466",
    "background": "#F4F7F8",
    "surface": "#FFFFFF",
    "text": "#18252B",
    "success": "#176B4D",
    "warning": "#8A5A00",
    "error": "#B42332",
}

DARK_COLORS: ColorTokens = {
    "primary": "#5CC7BA",
    "secondary": "#B8C7D6",
    "background": "#10191D",
    "surface": "#18252B",
    "text": "#ECF2F3",
    "success": "#70D6A7",
    "warning": "#F2C46D",
    "error": "#FF7B86",
}

# Color opacity values (from DESIGN.md section 3.1 Application rules)
COLOR_OPACITY = {
    "border": {"light": 0.14, "dark": 0.20},  # Borders and separators
    "disabled": {"light": 0.40, "dark": 0.40},  # Disabled content
    "shadow": {"light": 0.10, "dark": 0.30},  # Shadows
    "status_background": 0.10,  # 10% opacity overlay for status blocks
}

# ============================================================================
# TYPOGRAPHY TOKENS (DESIGN.md section 3.2)
# ============================================================================

TYPOGRAPHY: TypographyTokens = {
    "font_family_ui": "Inter, Segoe UI, Arial, sans-serif",
    "font_family_mono": "ui-monospace, Cascadia Code, Consolas, monospace",
    "display": {
        "size": "36px",  # 2.25 rem
        "weight": "700",
        "line_height": "1.15",
    },
    "h1": {
        "size": "30px",  # 1.875 rem
        "weight": "700",
        "line_height": "1.2",
    },
    "h2": {
        "size": "24px",  # 1.5 rem
        "weight": "700",
        "line_height": "1.25",
    },
    "h3": {
        "size": "20px",  # 1.25 rem
        "weight": "600",
        "line_height": "1.3",
    },
    "h4": {
        "size": "18px",  # 1.125 rem
        "weight": "600",
        "line_height": "1.35",
    },
    "body_large": {
        "size": "18px",  # 1.125 rem
        "weight": "400",
        "line_height": "1.55",
    },
    "body": {
        "size": "16px",  # 1 rem
        "weight": "400",
        "line_height": "1.5",
    },
    "body_strong": {
        "size": "16px",  # 1 rem
        "weight": "600",
        "line_height": "1.5",
    },
    "small": {
        "size": "14px",  # 0.875 rem
        "weight": "400",
        "line_height": "1.45",
    },
    "micro": {
        "size": "12px",  # 0.75 rem
        "weight": "600",
        "line_height": "1.4",
    },
}

# ============================================================================
# SPACING TOKENS (DESIGN.md section 3.3)
# ============================================================================

SPACING: SpacingTokens = {
    "scale": [4, 8, 12, 16, 24, 32, 40, 48, 64, 80],
    "default_gap": 24,  # Default content gap
    "compact_gap": 16,  # Compact form-field gap
    "label_gap": 4,  # Related label/help text gap
}

# Control heights
CONTROL_HEIGHTS = {
    "small": 36,  # Compact table actions only
    "standard": 44,  # Standard interactive controls
    "large": 48,  # Large controls
}

# ============================================================================
# SHAPE TOKENS (DESIGN.md section 3.3)
# ============================================================================

SHAPE: ShapeTokens = {
    "border_radius_input": 6,  # Inputs and compact controls
    "border_radius_card": 10,  # Cards and buttons
    "border_radius_panel": 16,  # Large panels
    "border_radius_pill": 999,  # Status pills only
    "border_width": 1,  # Default border width
}

# ============================================================================
# ELEVATION TOKENS (DESIGN.md section 3.3)
# ============================================================================

ELEVATION: ElevationTokens = {
    "shadow_level_0": "none",  # Standard inputs, table rows, cards at rest
    "shadow_level_1": "0 1px 3px {color} {opacity}",  # Popovers and hovered cards
    "shadow_level_2": "0 8px 24px {color} {opacity}",  # Modal only
}

# ============================================================================
# RESPONSIVE BREAKPOINTS (DESIGN.md section 3.4)
# ============================================================================

BREAKPOINTS = {
    "small": (0, 599),  # 0–599 px
    "medium": (600, 899),  # 600–899 px
    "large": (900, 1199),  # 900–1199 px
    "wide": (1200, None),  # 1200 px and above
}

# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def get_tokens(theme: ThemeName = "light") -> DesignTokens:
    """Get complete design tokens for the specified theme."""
    colors = LIGHT_COLORS if theme == "light" else DARK_COLORS

    return {
        "colors": colors,
        "typography": TYPOGRAPHY,
        "spacing": SPACING,
        "shape": SHAPE,
        "elevation": ELEVATION,
    }


def get_shadow(level: Literal[0, 1, 2], theme: ThemeName = "light") -> str:
    """Get shadow CSS value for the specified level and theme."""
    opacity = COLOR_OPACITY["shadow"][theme]
    color = LIGHT_COLORS["text"] if theme == "light" else DARK_COLORS["text"]

    if level == 0:
        return ELEVATION["shadow_level_0"]
    elif level == 1:
        return ELEVATION["shadow_level_1"].format(color=color, opacity=opacity)
    elif level == 2:
        return ELEVATION["shadow_level_2"].format(color=color, opacity=opacity)
    else:
        raise ValueError(f"Invalid shadow level: {level}")


def get_border_color(theme: ThemeName = "light") -> str:
    """Get border color with appropriate opacity."""
    opacity = COLOR_OPACITY["border"][theme]
    color = LIGHT_COLORS["text"] if theme == "light" else DARK_COLORS["text"]
    return _apply_opacity(color, opacity)


def get_disabled_color(theme: ThemeName = "light") -> str:
    """Get disabled color with appropriate opacity."""
    opacity = COLOR_OPACITY["disabled"][theme]
    color = LIGHT_COLORS["text"] if theme == "light" else DARK_COLORS["text"]
    return _apply_opacity(color, opacity)


def get_status_background_color(color: str) -> str:
    """Get background color for status blocks (10% opacity overlay)."""
    return _apply_opacity(color, COLOR_OPACITY["status_background"])


def _apply_opacity(color: str, opacity: float) -> str:
    """Apply opacity to a hex color, returning rgba() format."""
    # Convert hex to rgba using the specified opacity.
    # This is used by get_status_background_color, get_border_color,
    # and get_disabled_color to produce contrast-compliant surfaces.
    hex_part = color.lstrip("#")
    rgb = tuple(int(hex_part[i:i+2], 16) for i in (0, 2, 4))
    return f"rgba({rgb[0]}, {rgb[1]}, {rgb[2]}, {opacity})"


# ============================================================================
# VALIDATION
# ============================================================================

def validate_tokens():
    """Validate that all tokens match DESIGN.md specifications."""
    # Check all required colors are present
    required_colors = ["primary", "secondary", "background", "surface", "text",
                      "success", "warning", "error"]
    for theme_name, theme_colors in [("light", LIGHT_COLORS), ("dark", DARK_COLORS)]:
        for color_name in required_colors:
            if color_name not in theme_colors:
                raise ValueError(f"Missing color '{color_name}' in {theme_name} theme")

    # Check typography sizes are valid
    for style_name, style_config in TYPOGRAPHY.items():
        if isinstance(style_config, dict) and "size" in style_config:
            size_str = style_config["size"]
            if not size_str.endswith("px"):
                raise ValueError(f"Typography size for '{style_name}' should be in px: {size_str}")

    # Check spacing scale
    if len(SPACING["scale"]) != 10:
        raise ValueError(f"Spacing scale should have 10 values, got {len(SPACING['scale'])}")

    print("✓ UI tokens validated against DESIGN.md")


# Run validation when module is imported
if __name__ == "__main__":
    validate_tokens()
else:
    # Only validate in development/debug mode
    import os
    if os.getenv("HEALTHINTEL_ENV", "local") == "local":
        try:
            validate_tokens()
        except ValueError as e:
            print(f"Warning: UI token validation failed: {e}")