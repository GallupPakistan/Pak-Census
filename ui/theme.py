"""Centralized theme, color palette, and Plotly template for Pakistan Census Dashboard."""

import plotly.io as pio
import plotly.graph_objects as go

COLORS = {
    "primary": "#01411C",       # Deep Pakistan Green
    "primary_light": "#065F46", # Emerald 800
    "accent": "#10B981",        # Emerald 500
    "accent_soft": "#D1FAE5",   # Emerald 100
    "bg": "#F8FAFC",            # Slate 50
    "card": "#FFFFFF",          # Pure White
    "text": "#0F172A",          # Slate 900
    "muted": "#64748B",         # Slate 500
    "border": "#E2E8F0",        # Slate 200
    "warning_bg": "#FEF3C7",
    "warning_text": "#92400E",
    "info_bg": "#ECFDF5",
    "info_text": "#065F46",
}

PALETTE = [
    "#01411C",  # Deep Pakistan Green
    "#10B981",  # Emerald
    "#0284C7",  # Sky Blue
    "#F59E0B",  # Amber
    "#6366F1",  # Indigo
    "#EC4899",  # Pink
    "#14B8A6",  # Teal
    "#8B5CF6",  # Violet
]

YEAR_COLORS = {
    1973: "#64748B",
    1981: "#0284C7",
    1998: "#01411C",
}

SEX_COLORS = {
    "Male": "#01411C",
    "Female": "#10B981",
}

URBAN_COLORS = {
    "Rural": "#0284C7",
    "Urban": "#01411C",
}


def register_plotly_template() -> None:
    """Register a clean, consistent Plotly template matching the dashboard theme."""
    template = go.layout.Template(
        layout=go.Layout(
            font=dict(family="sans-serif", color=COLORS["text"], size=12),
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            colorway=PALETTE,
            margin=dict(l=20, r=20, t=55, b=55),
            xaxis=dict(
                showgrid=False,
                linecolor=COLORS["border"],
                tickfont=dict(color=COLORS["muted"]),
            ),
            yaxis=dict(
                gridcolor="#F1F5F9",
                linecolor=COLORS["border"],
                tickfont=dict(color=COLORS["muted"]),
            ),
            legend=dict(
                bgcolor="rgba(255,255,255,0.9)",
                bordercolor=COLORS["border"],
                borderwidth=1,
                orientation="h",
                yanchor="top",
                y=-0.28,
                xanchor="center",
                x=0.5,
            ),
            hoverlabel=dict(
                bgcolor=COLORS["card"],
                bordercolor=COLORS["primary"],
                font=dict(color=COLORS["text"]),
            ),
        )
    )
    pio.templates["pak_census"] = template
    pio.templates.default = "pak_census"
