"""Single entry point for Pakistan Census Dashboard."""

from pathlib import Path
import streamlit as st

from ui.theme import register_plotly_template
from components.sidebar import render_sidebar_chrome, render_sidebar_filters

from PIL import Image

_icon_path = Path(__file__).parent / "assets" / "gallup_g.png"
st.set_page_config(
    page_title="Pakistan Census Dashboard · Gallup Pakistan",
    page_icon=Image.open(_icon_path) if _icon_path.exists() else "🇵🇰",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Load centralized CSS
css_path = Path(__file__).parent / "ui" / "styles.css"
st.markdown(f"<style>{css_path.read_text(encoding='utf-8')}</style>", unsafe_allow_html=True)

# Register Plotly template
register_plotly_template()

# Sidebar hero card + navigation + global filters
render_sidebar_chrome()

P = {
    "exec": st.Page("pages/0_Executive_Summary.py", title="Executive Summary", icon=":material/summarize:", default=True),
    "overview": st.Page("pages/00_Overview.py", title="Overview", icon=":material/dashboard:"),
    "thennow": st.Page("pages/11_Then_and_Now.py", title="Then & Now (2017–2023)", icon=":material/history:"),
    "pop": st.Page("pages/01_Population_Age_Sex.py", title="Population & Age-Sex", icon=":material/groups:"),
    "geo": st.Page("pages/02_Geography.py", title="Geography", icon=":material/map:"),
    "urban": st.Page("pages/03_Urban_Rural.py", title="Urban–Rural", icon=":material/location_city:"),
    "edu": st.Page("pages/04_Education_Literacy.py", title="Education & Literacy", icon=":material/school:"),
    "mar": st.Page("pages/05_Marital_Status.py", title="Marital Status", icon=":material/favorite:"),
    "hh": st.Page("pages/06_Household_Family.py", title="Household & Family", icon=":material/home:"),
    "housing": st.Page("pages/07_Housing_Amenities.py", title="Housing & Amenities", icon=":material/electrical_services:"),
    "labour": st.Page("pages/08_Labour_Work.py", title="Labour & Work", icon=":material/work:"),
    "cross": st.Page("pages/09_Cross_Year.py", title="Cross-Year Comparison", icon=":material/compare_arrows:"),
    "score": st.Page("pages/12_Province_Scorecard.py", title="Province Scorecard", icon=":material/leaderboard:"),
    "census": st.Page("pages/13_Census_2017_2023.py", title="Census 2017 & 2023 (Districts)", icon=":material/table_view:"),
    "method": st.Page("pages/10_Data_Availability.py", title="Methodology & Disclaimer", icon=":material/fact_check:"),
}
pages = {
    "Headlines": [P["exec"], P["overview"], P["thennow"], P["census"]],
    "Themes": [P["pop"], P["geo"], P["urban"], P["edu"], P["mar"], P["hh"], P["housing"], P["labour"]],
    "Comparisons": [P["cross"], P["score"]],
    "About": [P["method"]],
}

try:
    pg = st.navigation(pages, expanded=True)   # show every page (no "View more")
except TypeError:
    pg = st.navigation(pages)
render_sidebar_filters()
pg.run()

# Footer on every page
from ui.brand import logo_img
st.markdown(
    f'<div class="app-footer">{logo_img()}<div><b>Gallup Pakistan — Pakistan Census Dashboard.</b> '
    "Analysis of IPUMS-International census microdata (1973, 1981, 1998; originally collected by the Pakistan Bureau of Statistics) "
    "with official PBS figures for 2017 and 2023. All sample figures are weighted. See <i>Methodology &amp; Disclaimer</i> for citation and limitations.</div></div>",
    unsafe_allow_html=True,
)
