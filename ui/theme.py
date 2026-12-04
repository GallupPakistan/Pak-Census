"""Centralized theme, fixed colour palettes, and Plotly template for Pakistan Census Dashboard."""

import plotly.io as pio
import plotly.graph_objects as go

COLORS = {
    "primary": "#0B5D3B",       # Deep Pakistan Green
    "primary_light": "#065F46", # Emerald 800
    "accent": "#10B981",        # Emerald 500
    "bg": "#F8FAFC",            # Slate 50
    "card": "#FFFFFF",          # Pure White
    "text": "#0F172A",          # Slate 900
    "muted": "#64748B",         # Slate 500
    "border": "#E2E8F0",        # Slate 200
}

# Fixed entity colour maps (never mix meanings across charts)
PROV_COLORS = {
    "Punjab & Islamabad": "#0B5D3B",
    "Sindh": "#1F8FC5",
    "KP (NWFP)": "#F2A03D",
    "Balochistan": "#8A94A6",
}

YEAR_COLORS = {
    "1973": "#B8C2CC",
    "1981": "#5FA8D3",
    "1998": "#0B5D3B",
    "2017": "#E0A526",   # official PBS tables (gold family = official figures)
    "2023": "#B45309",
}

# PBS (2017/2023) province names; same hues as PROV_COLORS, Islamabad shown separately.
PBS_PROV_COLORS = {
    "Punjab": "#0B5D3B",
    "Sindh": "#1F8FC5",
    "Khyber Pakhtunkhwa": "#F2A03D",
    "KP": "#F2A03D",
    "Balochistan": "#8A94A6",
    "Islamabad": "#7C3AED",
}

SEX_COLORS = {
    "Male": "#1F6F8B",
    "Female": "#E07A5F",
}

URBAN_COLORS = {
    "Rural": "#8A94A6",
    "Urban": "#0B5D3B",
}

EDU_COLORS = {
    "None / < Primary": "#CBD5E1",
    "Primary": "#A7F3D0",
    "Middle": "#6EE7B7",
    "Matric": "#34D399",
    "Intermediate": "#10B981",
    "Bachelor+": "#0B5D3B",
}


MARST_COLORS = {
    "Never Married": "#5FA8D3",
    "Married": "#0B5D3B",
    "Widowed": "#8A94A6",
    "Separated / Divorced": "#E07A5F",
}

BAND_COLORS = {
    "0–14 (Children)": "#A7F3D0",
    "15–64 (Working Age)": "#0B5D3B",
    "65+ (Seniors)": "#F2A03D",
}

# Neutral-to-green sequence for ordered categories (e.g. housing quality, rooms)
SEQ_GREENS = ["#E2E8F0", "#A7F3D0", "#6EE7B7", "#34D399", "#10B981", "#0B5D3B"]


def register_plotly_template() -> None:
    """Register a clean plotly_white-based template matching the dashboard theme."""
    base = pio.templates["plotly_white"]
    template = go.layout.Template(base)
    template.layout.font = dict(family="Inter, sans-serif", color=COLORS["text"], size=12)
    template.layout.paper_bgcolor = "rgba(0,0,0,0)"
    template.layout.plot_bgcolor = "rgba(0,0,0,0)"
    template.layout.margin = dict(l=20, r=20, t=30, b=50)
    template.layout.xaxis = dict(
        showgrid=False,
        linecolor=COLORS["border"],
        tickfont=dict(color=COLORS["muted"]),
    )
    template.layout.yaxis = dict(
        gridcolor="#EEF1F4",
        linecolor=COLORS["border"],
        tickfont=dict(color=COLORS["muted"]),
    )
    template.layout.legend = dict(
        bgcolor="rgba(255,255,255,0.9)",
        bordercolor=COLORS["border"],
        borderwidth=1,
        orientation="h",
        yanchor="top",
        y=-0.22,
        xanchor="center",
        x=0.5,
    )
    template.layout.hoverlabel = dict(
        bgcolor=COLORS["card"],
        bordercolor=COLORS["primary"],
        font=dict(color=COLORS["text"]),
    )
    pio.templates["pak_census"] = template
    pio.templates.default = "pak_census"
