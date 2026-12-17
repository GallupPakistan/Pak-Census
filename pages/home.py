"""Home — a card for every page, grouped as in the sidebar, so visitors can jump straight to what they need."""

import streamlit as st
from components.topbar import render_topbar

render_topbar(
    title="Pakistan Census Dashboard",
    subtitle="Five censuses, 1973 to 2023, from Pakistan down to district and tehsil. Pick a page to begin.",
    eyebrow="GALLUP PAKISTAN • DIGITAL ANALYTICS",
    chips=["Censuses 1973 · 1981 · 1998 · 2017 · 2023", "241.5M people in 2023", "136 districts · 591 tehsils",
           "24 pages"],
)

# (page file, title, icon, one-line description, years, lowest level)
SECTIONS = [
    ("Headlines", "The big picture in a few minutes", [
        ("pages/0_Executive_Summary.py", "Executive Summary", "📌", "Ten findings on how Pakistan changed, each with its number.", "1973–2023", "Pakistan"),
        ("pages/00_Overview.py", "Overview", "📊", "Population, growth, urbanisation and literacy at a glance.", "1973–2023", "District"),
        ("pages/11_Then_and_Now.py", "Then & Now", "⏳", "What changed between the 2017 and 2023 censuses.", "2017–2023", "Province"),
        ("pages/13_Census_2017_2023.py", "Census 2017 & 2023", "🗂️", "Official district tables for the two latest censuses.", "2017, 2023", "District"),
        ("pages/14_District_Trends.py", "District Trends", "📈", "One district over fifty years, indicator by indicator.", "1973–2023", "District"),
        ("pages/15_District_Insights.py", "District Insights", "💡", "Which districts moved fastest, and which were left behind.", "1973–2023", "District"),
    ]),
    ("Themes", "One subject per page, for any province or district", [
        ("pages/01_Population_Age_Sex.py", "Population & Age-Sex", "👥", "Age pyramids, sex ratio, children and the elderly.", "1973–2023", "District"),
        ("pages/02_Geography.py", "Geography", "🗺️", "Provinces and divisions side by side, with maps.", "1973–2023", "Division"),
        ("pages/03_Urban_Rural.py", "Urban–Rural", "🏙️", "How fast towns grew and how city and village differ.", "1973–2023", "District"),
        ("pages/04_Education_Literacy.py", "Education & Literacy", "🎓", "Literacy, schooling and the gender gap.", "1973–2023", "District"),
        ("pages/05_Marital_Status.py", "Marital Status", "💍", "Who marries, and how early.", "1973–2023", "District"),
        ("pages/06_Household_Family.py", "Household & Family", "🏠", "Household size, heads of household and family make-up.", "1973–2023", "District"),
        ("pages/07_Housing_Amenities.py", "Housing & Amenities", "💡", "Walls, roofs, electricity, water and toilets.", "1973–2023", "District"),
        ("pages/08_Labour_Work.py", "Labour & Work", "💼", "Who works, in what, and how women's work compares.", "1973–2017", "District"),
    ]),
    ("Comparisons", "Set censuses and provinces against each other", [
        ("pages/09_Cross_Year.py", "Cross-Year Comparison", "🔁", "Growth, density and gaps between census years.", "1973–2023", "District"),
        ("pages/12_Province_Scorecard.py", "Province Scorecard", "🏆", "Provinces ranked on the main indicators.", "1998–2023", "Province"),
    ]),
    ("Census 2023 Detail", "Every 2023 table, down to tehsil, with maps", [
        ("pages/16_C23_Region_Profile.py", "Region Profile", "📍", "Population, growth, density and urban share.", "2023", "Tehsil"),
        ("pages/17_C23_Age_Marital.py", "Age & Marital Status", "🧓", "Age groups, pyramid and marriage by age.", "2023", "Tehsil"),
        ("pages/18_C23_Religion_Language.py", "Religion, Language & Nationality", "🗣️", "Faiths, mother tongues and nationalities.", "2023", "Tehsil"),
        ("pages/19_C23_Education.py", "Literacy & Schooling", "📚", "Literacy, school attendance and out-of-school children.", "2023", "Tehsil"),
        ("pages/20_C23_Disability.py", "Disability", "♿", "Disability by type, sex and area.", "2023", "Tehsil"),
        ("pages/21_C23_Housing.py", "Homes", "🧱", "Pakka and kacha homes, rooms, ownership and renting.", "2023", "Tehsil"),
        ("pages/22_C23_Facilities.py", "Facilities", "🚰", "Lighting, cooking fuel, water, toilets and kitchens.", "2023", "Tehsil"),
        ("pages/23_C23_Welfare_Index.py", "Welfare Index", "🥇", "Nine indicators in one 0–100 score; every area ranked.", "2023", "Tehsil"),
    ]),
    ("About", "Where the numbers come from", [
        ("pages/10_Data_Availability.py", "Methodology & Disclaimer", "✅", "Sources, definitions, limits and how to cite.", "", ""),
    ]),
]

st.markdown(
    '<div class="filter-note">💡 <b>Tip:</b> the sidebar filters (province, district, tehsil, year, urban/rural) carry over '
    "to every page you open from here.</div>",
    unsafe_allow_html=True,
)

for s_i, (section, blurb, cards) in enumerate(SECTIONS):
    st.markdown(f'<div class="home-sec"><span class="home-sec-title">{section}</span>'
                f'<span class="home-sec-desc">{blurb}</span></div>', unsafe_allow_html=True)
    cols = st.columns(4)
    for c_i, (path, title, icon, desc, years, level) in enumerate(cards):
        tags = "".join(f'<span class="home-tag">{t}</span>' for t in (years, ("National" if level == "Pakistan" else f"{level} level") if level else "") if t)
        with cols[c_i % 4]:
            with st.container(border=True, key=f"home_card_{s_i}_{c_i}"):
                st.markdown(f'<div class="home-icon">{icon}</div><div class="home-title">{title}</div>'
                            f'<div class="home-desc">{desc}</div><div class="home-tags">{tags}</div>',
                            unsafe_allow_html=True)
                st.page_link(path, label="Open page →")
