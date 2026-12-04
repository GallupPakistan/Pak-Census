"""Sidebar component with hero header, navigation, and global filters."""

import streamlit as st
from utils.labels import PROVINCE_LABELS
from ui.brand import logo_img


def render_sidebar_chrome() -> None:
    """Render the top hero card and global filters in the sidebar."""
    with st.sidebar:
        st.markdown(
            f"""
            <div class="sidebar-hero">
                {logo_img()}
                <div class="title">Pakistan Census Dashboard</div>
                <div class="subtitle">Census microdata 1973 – 1998 · with official 2017 &amp; 2023 context</div>
            </div>
            """,
            unsafe_allow_html=True,
        )


def render_sidebar_filters() -> None:
    """Render global Year, Province, and Urban/Rural filters in the sidebar."""
    with st.sidebar:
        st.markdown("---")
        st.markdown('<div class="sidebar-filter-title">Filters</div>', unsafe_allow_html=True)
        st.selectbox(
            "Census Year",
            ["All Years", "1998", "1981", "1973"],
            index=0,
            key="filter_year",
        )
        st.multiselect(
            "Province",
            list(PROVINCE_LABELS.values()),
            default=list(PROVINCE_LABELS.values()),
            key="filter_provinces",
        )
        st.radio(
            "Area",
            ["All", "Urban", "Rural"],
            index=0,
            horizontal=True,
            key="filter_urban",
        )
