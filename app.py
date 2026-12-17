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
    "home": st.Page("pages/home.py", title="Home", icon=":material/home:", default=True),
    "exec": st.Page("pages/0_Executive_Summary.py", title="Executive Summary", icon=":material/summarize:"),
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
    "districts": st.Page("pages/14_District_Trends.py", title="District Trends 1973–2023", icon=":material/timeline:"),
    "dinsights": st.Page("pages/15_District_Insights.py", title="District Insights (who moved)", icon=":material/insights:"),
    "c23prof": st.Page("pages/16_C23_Region_Profile.py", title="Region Profile", icon=":material/location_on:"),
    "c23age": st.Page("pages/17_C23_Age_Marital.py", title="Age & Marital Status", icon=":material/elderly:"),
    "c23rel": st.Page("pages/18_C23_Religion_Language.py", title="Religion, Language & Nationality", icon=":material/translate:"),
    "c23edu": st.Page("pages/19_C23_Education.py", title="Literacy & Schooling", icon=":material/menu_book:"),
    "c23dis": st.Page("pages/20_C23_Disability.py", title="Disability", icon=":material/accessible:"),
    "c23home": st.Page("pages/21_C23_Housing.py", title="Homes", icon=":material/home_work:"),
    "c23fac": st.Page("pages/22_C23_Facilities.py", title="Facilities", icon=":material/water_drop:"),
    "c23wel": st.Page("pages/23_C23_Welfare_Index.py", title="Welfare Index", icon=":material/military_tech:"),
    "method": st.Page("pages/10_Data_Availability.py", title="Methodology & Disclaimer", icon=":material/fact_check:"),
}
pages = {
    "Start": [P["home"]],
    "Headlines": [P["exec"], P["overview"], P["thennow"], P["census"], P["districts"], P["dinsights"]],
    "Themes": [P["pop"], P["geo"], P["urban"], P["edu"], P["mar"], P["hh"], P["housing"], P["labour"]],
    "Comparisons": [P["cross"], P["score"]],
    "Census 2023 Detail (to tehsil)": [P["c23prof"], P["c23age"], P["c23rel"], P["c23edu"], P["c23dis"],
                                       P["c23home"], P["c23fac"], P["c23wel"]],
    "About": [P["method"]],
}

try:
    pg = st.navigation(pages, expanded=True)   # show every page (no "View more")
except TypeError:
    pg = st.navigation(pages)
render_sidebar_filters()
# District filter: the sidebar pages use it; the two district-table pages have their own selectors.
from utils import districts as _districts
_sel = _districts.selected()
_own = pg.url_path in (P["census"].url_path, P["districts"].url_path, P["dinsights"].url_path)
_c23 = pg.url_path in (P["c23prof"].url_path, P["c23age"].url_path, P["c23rel"].url_path, P["c23edu"].url_path, P["c23dis"].url_path,
                         P["c23home"].url_path, P["c23fac"].url_path, P["c23wel"].url_path)
_own = _own or _c23   # 2023 detail pages read the sidebar themselves (utils/c23.py)
_geo = pg.url_path in (P["home"].url_path, P["geo"].url_path, P["thennow"].url_path, P["score"].url_path)   # compare provinces/divisions: a single district is not meaningful there
st.session_state["_district_active"] = not (_own or _geo)
st.session_state["_pbs_scope"] = None if (_own or _geo or not _sel) else (_sel["pbs_district"] or "")
st.session_state["_district_banner"] = None if (_own or _geo or not _sel) else _sel
_teh = st.session_state.get("filter_tehsil", "All tehsils")
st.session_state["_pbs_tehsil"] = (_teh if (_sel and _sel.get("pbs_district") and not (_own or _geo)
                                          and _teh and _teh != "All tehsils") else None)
_yr = st.session_state.get("filter_year", "All Years")
if _sel and not (_own or _geo) and _yr != "All Years" and int(_yr) not in _sel["years"]:
    st.warning(f"**{_sel['district']}** has no {_yr} sample data (years with data: "
               f"{', '.join(str(y) for y in _sel['years'])}). Pick one of those years, or “All Years”, in the sidebar.")
    st.stop()
st.session_state["_district_err"] = None
try:
    pg.run()
except Exception as _e:  # with a single district some charts have too little data; keep what rendered and explain
    if not _sel or _own or type(_e).__name__ in ("StopException", "RerunException", "ScriptControlException"):
        raise
    import traceback as _tb
    st.session_state["_district_err"] = _tb.format_exc()
    st.info(f"The rest of this page cannot be drawn for **{_sel['district']}** alone: the sample has too few records "
            "for these charts. Choose “All districts” in the sidebar to see them, or open the District Trends page.")

# Footer on every page
from ui.brand import logo_img
st.markdown(
    f'<div class="app-footer">{logo_img()}<div><b>Gallup Pakistan — Pakistan Census Dashboard.</b> '
    "Analysis of IPUMS-International census microdata (1973, 1981, 1998; originally collected by the Pakistan Bureau of Statistics) "
    "with official PBS figures for 2017 and 2023. All sample figures are weighted. See <i>Methodology &amp; Disclaimer</i> for citation and limitations.</div></div>",
    unsafe_allow_html=True,
)
