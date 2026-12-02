"""Single entry point for Pakistan Census Dashboard."""

from pathlib import Path
import streamlit as st

from ui.theme import register_plotly_template
from components.sidebar import render_sidebar_chrome, render_sidebar_footer

st.set_page_config(
    page_title="Pakistan Census Dashboard",
    page_icon="🇵🇰",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Load centralized CSS
css_path = Path(__file__).parent / "ui" / "styles.css"
st.markdown(f"<style>{css_path.read_text(encoding='utf-8')}</style>", unsafe_allow_html=True)

# Register Plotly template
register_plotly_template()

# Sidebar hero card (navigation only, no filters)
render_sidebar_chrome()

pages = [
    st.Page("pages/00_Overview.py", title="Overview", icon=":material/dashboard:", default=True),
    st.Page("pages/01_Population_Age_Sex.py", title="Population & Age-Sex", icon=":material/groups:"),
    st.Page("pages/02_Geography.py", title="Geography", icon=":material/map:"),
    st.Page("pages/03_Urban_Rural.py", title="Urban–Rural", icon=":material/location_city:"),
    st.Page("pages/04_Education_Literacy.py", title="Education & Literacy", icon=":material/school:"),
    st.Page("pages/05_Marital_Status.py", title="Marital Status", icon=":material/favorite:"),
    st.Page("pages/06_Household_Family.py", title="Household & Family", icon=":material/home:"),
    st.Page("pages/07_Housing_Amenities.py", title="Housing & Amenities", icon=":material/electrical_services:"),
    st.Page("pages/08_Labour_Work.py", title="Labour & Work", icon=":material/work:"),
    st.Page("pages/09_Cross_Year.py", title="Cross-Year Comparison", icon=":material/compare_arrows:"),
]

pg = st.navigation(pages)
pg.run()
