"""Census 2023 detail — Literacy, school attendance and enrolment."""

import streamlit as st
import pandas as pd
from components.topbar import render_topbar
from components.cards import kpi_card, section_header
from utils import c23
from ui.theme import SEX_COLORS, URBAN_COLORS
from charts.common import bar_chart, chart_box

render_topbar(
    title="Literacy, School Attendance & Enrolment · Census 2023",
    subtitle="Who can read, which children have been to school, and at what level they are enrolled",
    eyebrow="GALLUP PAKISTAN • CENSUS 2023 DETAIL • PBS TEHSIL TABLES",
    chips=["Census 2023", "Literacy 10+", "Children 5–16", "By tehsil"],
    foot=c23.NOTE,
)
c23.header_note()
s = c23.scope()

v = lambda ind, sx="All", a=None: c23.value(ind, sx, area=a)
f = lambda x: f"{x:.1f}%" if x is not None else "n/a"
c = st.columns(5)
with c[0]:
    kpi_card("Literacy, age 10+", f(v("lit10")), f"Men {f(v('lit10', 'Male'))} · Women {f(v('lit10', 'Female'))}")
with c[1]:
    kpi_card("Youth literacy 15–24", f(v("litage:15–24")), f"Women {f(v('litage:15–24', 'Female'))}")
with c[2]:
    kpi_card("Ever attended school (5–16)", f(v("ever_attended516")), f"Girls {f(v('ever_attended516', 'Female'))}")
with c[3]:
    kpi_card("Out of school (5–16)", f(v("oosc516")), f"{c23.fmt_n(c23.count('oosc_n'))} children")
with c[4]:
    kpi_card("Enrolled now (5–16)", f(v("enrolled516")), "Share of children 5–16 in school")

st.markdown("<br>", unsafe_allow_html=True)
c23.map_section({"Literacy, age 10+ (%)": ("lit10", False, False), "Female literacy, age 10+ (%)": ("lit10", False, False, "Female"),
             "Youth literacy 15–24 (%)": ("litage:15–24", False, False), "Out-of-school children 5–16 (%)": ("oosc516", True, False),
             "Girls out of school 5–16 (%)": ("oosc516", True, False, "Female"), "Ever attended school 5–16 (%)": ("ever_attended516", False, False),
             "Never attended school, 5+ (%)": ("never_school5", True, False)}, key="edu")
section_header(1, "Literacy", f"{s['label']}, 2023")
col1, col2 = st.columns(2)
with col1:
    rows = []
    for lab, ind in [("Age 10+", "lit10"), ("Age 10–14", "litage:10–14"), ("Age 15–24", "litage:15–24")]:
        for a in ("Total", "Urban", "Rural"):
            for sx in ("Male", "Female"):
                x = v(ind, sx, a)
                if x is not None:
                    rows.append({"Group": f"{lab} · {a}", "Sex": sx, "v": x})
    d = pd.DataFrame(rows)
    fig = bar_chart(d, x="v", y="Group", color="Sex", barmode="group", orientation="h",
                    color_discrete_map=SEX_COLORS, label="pct", height=460)
    fig.update_xaxes(title="Literate (%)")
    fig.update_yaxes(title="", autorange="reversed")
    gap = (v("lit10", "Male") or 0) - (v("lit10", "Female") or 0)
    chart_box(fig, f"Women are {gap:.0f} points behind men on literacy (10+)")
with col2:
    if s["level"] != "tehsil":
        d = c23.by_unit("lit10")
        fig, note = c23.unit_bar(d, x_title="Literacy, age 10+ (%)")
        hi, lo = c23.extremes(d)
        chart_box(fig, f"Highest: {hi.Unit} ({hi.value:.0f}%); lowest: {lo.Unit} ({lo.value:.0f}%){note}" if hi is not None else "")
if s["level"] != "tehsil":
    col3, col4 = st.columns(2)
    with col3:
        m, w = c23.by_unit("lit10", "Male").set_index("Unit").value, c23.by_unit("lit10", "Female").set_index("Unit").value
        d = (m - w).rename("value").reset_index()
        fig, note = c23.unit_bar(d, label="pp", x_title="Men minus women, literacy 10+ (points)", color="#E07A5F")
        hi, lo = c23.extremes(d)
        chart_box(fig, f"Widest gender gap: {hi.Unit} ({hi.value:.0f} points){note}" if hi is not None else "")
    with col4:
        d = c23.by_unit("lit10", "Female")
        fig, note = c23.unit_bar(d, x_title="Female literacy, age 10+ (%)", color="#E07A5F")
        hi, lo = c23.extremes(d)
        chart_box(fig, f"Female literacy ranges from {lo.value:.0f}% ({lo.Unit}) to {hi.value:.0f}% ({hi.Unit}){note}" if hi is not None else "")

section_header(2, "School attendance, children 5–16", "Ever attended, out of school, never attended")
col5, col6 = st.columns(2)
with col5:
    rows = []
    for lab, ind in [("Ever attended school", "ever_attended516"), ("Out of school now", "oosc516"), ("Enrolled now", "enrolled516")]:
        for sx in ("Male", "Female"):
            for a in ("Urban", "Rural"):
                x = v(ind, sx, a)
                if x is not None:
                    rows.append({"Indicator": f"{lab} · {a}", "Sex": sx, "v": x})
    d = pd.DataFrame(rows)
    fig = bar_chart(d, x="v", y="Indicator", color="Sex", barmode="group", orientation="h",
                    color_discrete_map=SEX_COLORS, label="pct", height=420)
    fig.update_xaxes(title="% of children 5–16")
    fig.update_yaxes(title="", autorange="reversed")
    chart_box(fig, f"Rural girls: {f(v('oosc516', 'Female', 'Rural'))} out of school")
with col6:
    if s["level"] != "tehsil":
        d = c23.by_unit("oosc516")
        fig, note = c23.unit_bar(d, x_title="Out-of-school children 5–16 (%)", color="#B45309")
        hi, lo = c23.extremes(d)
        chart_box(fig, f"Most children out of school: {hi.Unit} ({hi.value:.0f}%){note}" if hi is not None else "")

section_header(3, "Enrolment by level", "Children 5–16 currently enrolled, by the level they are in")
col7, col8 = st.columns(2)
LV = ["Primary", "Middle", "Matric", "Intermediate", "Graduation+"]
with col7:
    rows = []
    for lv in LV:
        for sx in ("Male", "Female"):
            x = v(f"enrol:{lv}", sx)
            if x is not None:
                rows.append({"Level": lv, "Sex": sx, "v": x})
    d = pd.DataFrame(rows)
    fig = bar_chart(d, x="Level", y="v", color="Sex", barmode="group", color_discrete_map=SEX_COLORS, label="pct", height=380)
    fig.update_xaxes(categoryorder="array", categoryarray=LV, title="")
    fig.update_yaxes(title="% of children 5–16")
    chart_box(fig, "Enrolment falls sharply after primary")
with col8:
    rows = []
    for lv in LV:
        for a in ("Urban", "Rural"):
            x = v(f"enrol:{lv}", "All", a)
            if x is not None:
                rows.append({"Level": lv, "Area": a, "v": x})
    d = pd.DataFrame(rows)
    fig = bar_chart(d, x="Level", y="v", color="Area", barmode="group", color_discrete_map=URBAN_COLORS, label="pct", height=380)
    fig.update_xaxes(categoryorder="array", categoryarray=LV, title="")
    fig.update_yaxes(title="% of children 5–16")
    chart_box(fig, "Enrolment by level, urban vs rural")
