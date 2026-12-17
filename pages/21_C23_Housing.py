"""Census 2023 detail — Homes: housing type, rooms, ownership, housing units and building structures."""

import streamlit as st
import pandas as pd
from components.topbar import render_topbar
from components.cards import kpi_card, section_header
from utils import c23
from ui.theme import URBAN_COLORS
from charts.common import bar_chart, stacked_share_bar, chart_box

render_topbar(
    title="Homes · Census 2023",
    subtitle="Kacha and pakka homes, rooms, ownership, housing units and buildings, down to tehsil",
    eyebrow="GALLUP PAKISTAN • CENSUS 2023 DETAIL • PBS TEHSIL TABLES",
    chips=["Census 2023", "Households", "Housing units", "Building structures"],
    foot=c23.NOTE,
)
c23.header_note()
s = c23.scope()
v = lambda ind, a=None: c23.value(ind, area=a)
f = lambda x: f"{x:.1f}%" if x is not None else "n/a"


def comp_chart(prefix, title, order=None, colors=None, height=320):
    rows = []
    for a in ("Total", "Urban", "Rural"):
        for _, r in c23.composition(prefix, area=a).iterrows():
            rows.append({"Area": a, "Category": r.Category, "n": r.num})
    d = pd.DataFrame(rows)
    if d.empty:
        return
    fig = stacked_share_bar(d, cat="Area", group="Category", value="n", order=order, color_discrete_map=colors, height=height)
    fig.update_yaxes(categoryorder="array", categoryarray=["Rural", "Urban", "Total"], title="")
    fig.update_xaxes(title="")
    chart_box(fig, title + " (% of households)")


c = st.columns(5)
with c[0]:
    kpi_card("Pakka homes", f(v("hhtype:Pakka")), f"Kacha {f(v('hhtype:Kacha'))} · semi-pakka {f(v('hhtype:Semi Pakka'))}")
with c[1]:
    kpi_card("One-room homes", f(v("rooms:1 room")), f"4+ rooms {f(v('rooms:4+ rooms'))}")
with c[2]:
    kpi_card("Owned", f(v("tenure:Owned")), f"Rented {f(v('tenure:Rented'))} · rent free {f(v('tenure:Rent free'))}")
with c[3]:
    kpi_card("Owned by a woman", f(v("ownersex:Female")), "Share of all households")
with c[4]:
    kpi_card("Households", c23.fmt_n(c23.count("households")), f"{c23.fmt_n(c23.count('structures'))} building structures")

st.markdown("<br>", unsafe_allow_html=True)
c23.map_section({"Kacha homes (%)": ("hhtype:Kacha", True, False), "Pakka homes (%)": ("hhtype:Pakka", False, False),
             "One-room homes (%)": ("rooms:1 room", True, False), "Rented homes (%)": ("tenure:Rented", False, False),
             "Owned by a woman (%)": ("ownersex:Female", False, False)}, key="home")
section_header(1, "Type of home", f"Kacha, semi-pakka and pakka, {s['label']}")
col1, col2 = st.columns(2)
with col1:
    comp_chart("hhtype:", f"{f(v('hhtype:Kacha'))} of homes are kacha in {s['label']}", order=["Pakka", "Semi Pakka", "Kacha"],
               colors={"Pakka": "#0B5D3B", "Semi Pakka": "#E0A526", "Kacha": "#B45309"})
with col2:
    if s["level"] != "tehsil":
        d = c23.by_unit("hhtype:Kacha")
        fig, note = c23.unit_bar(d, x_title="Kacha homes (% of households)", color="#B45309")
        hi, lo = c23.extremes(d)
        chart_box(fig, f"Most kacha homes: {hi.Unit} ({hi.value:.0f}%); fewest: {lo.Unit} ({lo.value:.0f}%){note}" if hi is not None else "")

section_header(2, "Rooms and ownership", "How big homes are and who owns them")
col3, col4 = st.columns(2)
with col3:
    comp_chart("rooms:", "Number of rooms", order=["1 room", "2 rooms", "3 rooms", "4+ rooms"],
               colors={"1 room": "#B45309", "2 rooms": "#E0A526", "3 rooms": "#5FA8D3", "4+ rooms": "#0B5D3B"})
with col4:
    comp_chart("tenure:", "Ownership of the home", order=["Owned", "Rented", "Rent free", "Government", "Non-government", "Other"],
               colors={"Owned": "#0B5D3B", "Rented": "#1F8FC5", "Rent free": "#E0A526", "Government": "#7C3AED",
                       "Non-government": "#E07A5F", "Other": "#9CA3AF"})
if s["level"] != "tehsil":
    col5, col6 = st.columns(2)
    with col5:
        d = c23.by_unit("rooms:1 room")
        fig, note = c23.unit_bar(d, x_title="One-room homes (%)", color="#E0A526")
        hi, _ = c23.extremes(d)
        chart_box(fig, f"Most one-room homes: {hi.Unit} ({hi.value:.0f}%){note}" if hi is not None else "")
    with col6:
        d = c23.by_unit("tenure:Rented")
        fig, note = c23.unit_bar(d, x_title="Rented homes (%)", color="#1F8FC5")
        hi, _ = c23.extremes(d)
        chart_box(fig, f"Most renters: {hi.Unit} ({hi.value:.0f}%){note}" if hi is not None else "")

section_header(3, "Housing units and buildings", "Regular, institutional and homeless; type of building structure")
col7, col8 = st.columns(2)
with col7:
    comp = c23.composition("hutype:").set_index("Category")
    get = lambda k: comp.num.get(k, 0) if len(comp) else 0
    reg, ins, hom = get("Regular"), get("Institutional"), get("Homeless")
    st.markdown("**Housing units by type**")
    k1, k2, k3 = st.columns(3)
    with k1:
        kpi_card("Regular", c23.fmt_n(reg), "Ordinary homes")
    with k2:
        kpi_card("Institutional", c23.fmt_n(ins), f"{1000 * ins / reg:.2f} per 1,000 homes" if reg else "")
    with k3:
        kpi_card("Homeless", c23.fmt_n(hom), f"{1000 * hom / reg:.2f} per 1,000 homes" if reg else "")
    if s["level"] != "tehsil":
        d = c23.by_unit("hutype:Homeless")
        d["value"] = d.num
        fig, note = c23.unit_bar(d, label="int", x_title="Homeless housing units", color="#B45309")
        hi, _ = c23.extremes(d)
        chart_box(fig, f"Most homeless units: {hi.Unit} ({hi.value:,.0f}){note}" if hi is not None else "Homeless units")
with col8:
    comp = c23.composition("bldg:")
    if len(comp):
        d = comp.sort_values("share")
        fig = bar_chart(d, x="share", y="Category", orientation="h", label="pct", height=340)
        fig.update_traces(marker_color="#5FA8D3")
        fig.update_xaxes(title="% of building structures")
        fig.update_yaxes(title="")
        chart_box(fig, f"{c23.fmt_n(c23.count('structures'))} structures; "
                       f"{comp[comp.Category == 'Normal residential'].share.sum():.0f}% are ordinary homes")
