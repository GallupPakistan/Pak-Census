"""Census 2023 detail — Facilities: electricity, cooking fuel, kitchen, drinking water, toilet and washroom."""

import streamlit as st
import pandas as pd
from components.topbar import render_topbar
from components.cards import kpi_card, section_header
from utils import c23
from charts.common import stacked_share_bar, chart_box

render_topbar(
    title="Facilities · Census 2023",
    subtitle="Light, cooking fuel, kitchen, drinking water, toilet and washroom in every home, down to tehsil",
    eyebrow="GALLUP PAKISTAN • CENSUS 2023 DETAIL • PBS TEHSIL TABLES",
    chips=["Census 2023", "Shares of households", "By tehsil"],
    foot=c23.NOTE,
)
c23.header_note()
s = c23.scope()
v = lambda ind, a=None: c23.value(ind, area=a)
f = lambda x: f"{x:.1f}%" if x is not None else "n/a"

GROUPS = {
    "Light": ("light:", ["Electricity", "Solar", "Other"], {"Electricity": "#0B5D3B", "Solar": "#E0A526", "Other": "#9CA3AF"}),
    "Cooking fuel": ("fuel:", ["Natural gas", "LPG / CNG", "Firewood", "Other"],
                     {"Natural gas": "#1F8FC5", "LPG / CNG": "#5FA8D3", "Firewood": "#B45309", "Other": "#9CA3AF"}),
    "Drinking water source": ("watersrc:", ["Tap", "Motor / hand pump", "Well", "Filter plant", "Bottled", "Other"],
                              {"Tap": "#1F8FC5", "Motor / hand pump": "#0B5D3B", "Well": "#B45309", "Filter plant": "#7C3AED",
                               "Bottled": "#5FA8D3", "Other": "#9CA3AF"}),
    "Toilet": ("toilet:", ["Flush", "Non-flush", "None"], {"Flush": "#0B5D3B", "Non-flush": "#E0A526", "None": "#B45309"}),
}
UNIT_PICK = {"Electricity for lighting": "light_elec", "Solar for lighting": "light_solar", "Gas or LPG for cooking": "fuel_gas",
             "Firewood for cooking": "fuel_wood", "No kitchen": "no_kitchen", "Separate kitchen": "kitchen_sep",
             "Tap water": "water_tap", "Water inside the home": "water_inside", "No toilet": "toilet_none",
             "Flush toilet": "toilet_flush", "Own washroom": "bath_sep", "No washroom": "bath_none"}

c = st.columns(6)
for col, (lab, ind, sub) in zip(c, [("Electricity", "light_elec", f"Solar {f(v('light_solar'))}"),
                                     ("Gas / LPG cooking", "fuel_gas", f"Firewood {f(v('fuel_wood'))}"),
                                     ("Separate kitchen", "kitchen_sep", f"No kitchen {f(v('no_kitchen'))}"),
                                     ("Water inside home", "water_inside", f"Tap {f(v('water_tap'))}"),
                                     ("Flush toilet", "toilet_flush", f"No toilet {f(v('toilet_none'))}"),
                                     ("Own washroom", "bath_sep", f"None {f(v('bath_none'))}")]):
    with col:
        kpi_card(lab, f(v(ind)), sub)

st.markdown("<br>", unsafe_allow_html=True)
c23.map_section({"Electricity for lighting (%)": ("light_elec", False, False), "Solar for lighting (%)": ("light_solar", False, False),
             "Gas or LPG for cooking (%)": ("fuel_gas", False, False), "Firewood for cooking (%)": ("fuel_wood", True, False),
             "Water inside the home (%)": ("water_inside", False, False), "Tap water (%)": ("water_tap", False, False),
             "No toilet (%)": ("toilet_none", True, False), "No kitchen (%)": ("no_kitchen", True, False)}, key="fac")


def comp_chart(prefix, order, colors, title):
    rows = []
    for a in ("Total", "Urban", "Rural"):
        for _, r in c23.composition(prefix, area=a).iterrows():
            rows.append({"Area": a, "Category": r.Category, "n": r.num})
        if prefix == "kitchen:":       # households with neither a separate kitchen nor 'no kitchen' share one
            hh = c23.count("households", area=a)
            done = sum(x["n"] for x in rows if x["Area"] == a)
            if hh and hh > done:
                rows.append({"Area": a, "Category": "Shared / other", "n": hh - done})
    d = pd.DataFrame(rows)
    if d.empty:
        return
    fig = stacked_share_bar(d, cat="Area", group="Category", value="n", order=order, color_discrete_map=colors, height=300)
    fig.update_yaxes(categoryorder="array", categoryarray=["Rural", "Urban", "Total"], title="")
    fig.update_xaxes(title="")
    chart_box(fig, title + " (% of households)")


section_header(1, "What homes have", f"{s['label']}, 2023: total, urban and rural")
col1, col2 = st.columns(2)
with col1:
    comp_chart("light:", GROUPS["Light"][1], GROUPS["Light"][2], f"Main source of light: {f(v('light_elec'))} electricity, {f(v('light_solar'))} solar")
    comp_chart("watersrc:", GROUPS["Drinking water source"][1], GROUPS["Drinking water source"][2], "Main source of drinking water")
with col2:
    comp_chart("fuel:", GROUPS["Cooking fuel"][1], GROUPS["Cooking fuel"][2], f"Main cooking fuel: {f(v('fuel_wood'))} firewood")
    comp_chart("toilet:", GROUPS["Toilet"][1], GROUPS["Toilet"][2], f"{f(v('toilet_none'))} of homes have no toilet")
col3, col4 = st.columns(2)
with col3:
    comp_chart("kitchen:", ["Separate kitchen", "Shared / other", "No kitchen"],
               {"Separate kitchen": "#0B5D3B", "Shared / other": "#E0A526", "No kitchen": "#B45309"}, "Kitchen")
with col4:
    comp_chart("waterloc:", ["Inside the home", "Outside the home"], {"Inside the home": "#0B5D3B", "Outside the home": "#B45309"},
               f"Drinking water inside the home: {f(v('water_inside'))}")

if s["level"] != "tehsil":
    section_header(2, f"{s['unit']}s compared", "Pick a facility")
    pick = st.selectbox("Facility", list(UNIT_PICK), key="c23_fac")
    d = c23.by_unit(UNIT_PICK[pick])
    fig, note = c23.unit_bar(d, x_title=f"{pick} (% of households)", color="#1F8FC5")
    hi, lo = c23.extremes(d)
    chart_box(fig, f"{pick}: highest {hi.Unit} ({hi.value:.0f}%), lowest {lo.Unit} ({lo.value:.0f}%){note}" if hi is not None else pick)
