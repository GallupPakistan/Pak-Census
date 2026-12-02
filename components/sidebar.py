"""Sidebar component with hero header, navigation only, and footer pill."""

import streamlit as st


def render_sidebar_chrome() -> None:
    """Render the top hero card and bottom status pill in the sidebar."""
    with st.sidebar:
        st.markdown(
            """
            <div class="sidebar-hero">
                <div class="eyebrow">IPUMS MICRODATA</div>
                <div class="title">Pakistan Census Dashboard</div>
                <div class="subtitle">1973 – 1998 Population & Housing</div>
            </div>
            """,
            unsafe_allow_html=True,
        )


def render_sidebar_footer() -> None:
    """Render the bottom record count pill in the sidebar."""
    with st.sidebar:
        st.markdown(
            """
            <div class="sidebar-footer-pill">
                22,988,414 Person Records (1973–1998)
            </div>
            """,
            unsafe_allow_html=True,
        )
