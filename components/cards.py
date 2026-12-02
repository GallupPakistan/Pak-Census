"""Reusable KPI cards and caveat/info banner components."""

import streamlit as st


def kpi_card(label: str, value: str, sub: str = "") -> None:
    """Render a styled KPI card."""
    sub_html = f'<div class="kpi-sub">{sub}</div>' if sub else ""
    st.markdown(
        f"""
        <div class="kpi-card">
            <div class="kpi-label">{label}</div>
            <div class="kpi-value">{value}</div>
            {sub_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def caveat_banner(text: str) -> None:
    """Render an emerald info/caveat banner."""
    st.markdown(f'<div class="caveat-banner">{text}</div>', unsafe_allow_html=True)


def warning_banner(text: str) -> None:
    """Render an amber warning banner."""
    st.markdown(f'<div class="warning-banner">{text}</div>', unsafe_allow_html=True)
