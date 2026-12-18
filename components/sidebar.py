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
        from utils import districts
        opts = districts.options(st.session_state.get("filter_provinces"))
        if st.session_state.get("filter_district") not in opts:
            st.session_state["filter_district"] = districts.ALL
        st.selectbox(
            "District",
            opts,
            key="filter_district",
            help="Every chart on the sample pages shows only this district (1973–1998), and the 2017/2023 bars "
                 "show the PBS district with the same name. Census years with data are in brackets.",
        )
        sel = districts.selected()
        if sel and sel.get("pbs_district"):
            from utils import pbs
            t_opts = ["All tehsils"] + pbs.tehsils(sel["pbs_district"])
            if st.session_state.get("filter_tehsil") not in t_opts:
                st.session_state["filter_tehsil"] = "All tehsils"
            if len(t_opts) > 2:
                st.selectbox(
                    "Tehsil (2023 only)",
                    t_opts,
                    key="filter_tehsil",
                    help="2023 census figures for one tehsil. The 1973–1998 samples have no tehsil, so those charts "
                         "stay at district level; 2017 is not shown for a tehsil.",
                )
        else:
            st.session_state["filter_tehsil"] = "All tehsils"
        st.radio(
            "Area",
            ["All", "Urban", "Rural"],
            index=0,
            horizontal=True,
            key="filter_urban",
        )
