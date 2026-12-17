"""Census 2023 detail — Age and marital status."""

import streamlit as st
import pandas as pd
from components.topbar import render_topbar
from components.cards import kpi_card, section_header
from utils import c23
from ui.theme import SEX_COLORS
from charts.common import bar_chart, line_chart, population_pyramid, stacked_share_bar, chart_box

render_topbar(
    title="Age & Marital Status · Census 2023",
    subtitle="Age groups and marriage by sex, for Pakistan, a province, a district or a tehsil",
    eyebrow="GALLUP PAKISTAN • CENSUS 2023 DETAIL • PBS TEHSIL TABLES",
    chips=["Census 2023", "Age groups by tehsil", "Five-year ages and marriage by district"],
    foot=c23.NOTE,
)
c23.header_note()
s = c23.scope()
if s["tehsil"]:
    st.caption(f"ℹ️ Five-year age groups and marital status are published by district only, so the pyramid and the "
               f"marriage charts show {s['district']}; the age-group bars show tehsil {s['tehsil']}.")

AG = ["Under 1", "Under 5", "Under 10", "Under 15", "5–24", "15–49", "15–64", "18–60", "18+", "60+", "65+"]
c = st.columns(5)
for col, (lab, ind) in zip(c, [("Children under 15", "agegrp:Under 15"), ("Under 5", "agegrp:Under 5"),
                               ("Working age 15–64", "agegrp:15–64"), ("Adults 18+", "agegrp:18+"), ("Seniors 60+", "agegrp:60+")]):
    with col:
        v, n = c23.value(ind), c23.count(ind)
        kpi_card(lab, f"{v:.1f}%" if v is not None else "n/a", f"{c23.fmt_n(n)} people")

st.markdown("<br>", unsafe_allow_html=True)
c23.map_section({"Children under 15 (%)": ("agegrp:Under 15", True, False), "Under 5 (%)": ("agegrp:Under 5", True, False),
             "Aged 60+ (%)": ("agegrp:60+", False, False), "Adults 18+ (%)": ("agegrp:18+", False, False)}, key="age")
section_header(1, "Age structure", f"{s['label']}, 2023")
col1, col2 = st.columns(2)
with col1:
    rows = []
    for sx in ("Male", "Female"):
        comp = c23.composition("age5:", sx, district_only=True)
        for _, r in comp.iterrows():
            rows.append({"age_group": r.Category, "Sex": sx, "m": r.num / 1e6})
    pyr = pd.DataFrame(rows)
    if len(pyr):
        pyr = pyr.pivot(index="age_group", columns="Sex", values="m").reset_index().sort_values("age_group")
        pyr["age_group"] = pyr.age_group.str.replace("-", "–")
        fig = population_pyramid(pyr, age_col="age_group", male_col="Male", female_col="Female", height=460)
        chart_box(fig, f"Population pyramid, {s['district'] or s['label']}")
with col2:
    rows = []
    for g in AG:
        for sx in ("Male", "Female"):
            v = c23.value(f"agegrp:{g}", sx)
            if v is not None:
                rows.append({"Age group": g, "Sex": sx, "v": v})
    d = pd.DataFrame(rows)
    fig = bar_chart(d, x="v", y="Age group", color="Sex", barmode="group", orientation="h",
                    color_discrete_map=SEX_COLORS, label="pct", height=460)
    fig.update_yaxes(categoryorder="array", categoryarray=AG[::-1], title="")
    fig.update_xaxes(title="% of all people of that sex")
    chart_box(fig, "Selected age groups (as published by PBS; groups overlap)")

if s["level"] != "tehsil":
    col3, col4 = st.columns(2)
    with col3:
        d = c23.by_unit("agegrp:Under 15")
        fig, note = c23.unit_bar(d, x_title="Children under 15 (% of population)")
        hi, lo = c23.extremes(d)
        chart_box(fig, f"Youngest: {hi.Unit} ({hi.value:.0f}% under 15); oldest: {lo.Unit} ({lo.value:.0f}%){note}" if hi is not None else "")
    with col4:
        d = c23.by_unit("agegrp:60+")
        fig, note = c23.unit_bar(d, x_title="People aged 60+ (%)", color="#5FA8D3")
        hi, lo = c23.extremes(d)
        chart_box(fig, f"Most seniors: {hi.Unit} ({hi.value:.1f}% aged 60+){note}" if hi is not None else "")

section_header(2, "Marital status", f"People aged 15 and over, {s['district'] or s['label']}")
MAR = {"mar_never": "Never married", "mar_married": "Married", "mar_widowed": "Widowed", "mar_divorced": "Divorced / separated"}
c = st.columns(4)
for col, (ind, lab) in zip(c, MAR.items()):
    with col:
        m_, f_ = c23.value(ind, "Male"), c23.value(ind, "Female")
        kpi_card(lab, f"{c23.value(ind):.1f}%" if c23.value(ind) is not None else "n/a",
                 f"Men {m_:.1f}% · Women {f_:.1f}%" if m_ is not None else "")
col5, col6 = st.columns(2)
with col5:
    rows = []
    for ind, lab in MAR.items():
        for sx in ("Male", "Female"):
            v = c23.count(ind, sx)
            if v:
                rows.append({"Sex": sx, "Status": lab, "n": v})
    d = pd.DataFrame(rows)
    fig = stacked_share_bar(d, cat="Sex", group="Status", value="n", order=list(MAR.values()), height=300,
                            color_discrete_map={"Never married": "#5FA8D3", "Married": "#0B5D3B", "Widowed": "#B45309",
                                                "Divorced / separated": "#E07A5F"})
    chart_box(fig, "Marital status of men and women aged 15+")
with col6:
    d = c23.composition("marage:", "Female", district_only=True)
    if len(d):
        d["age"] = d.Category.str.split(":").str[0]
        d["st"] = d.Category.str.split(":").str[1]
        g = d.pivot_table(index="age", columns="st", values="num", aggfunc="sum")
        g = (100 * g.div(g.sum(axis=1), axis=0)).reset_index()
        rows = []
        for sx in ("Male", "Female"):
            dd = c23.composition("marage:", sx, district_only=True)
            dd["age"] = dd.Category.str.split(":").str[0]
            dd["st"] = dd.Category.str.split(":").str[1]
            p = dd.pivot_table(index="age", columns="st", values="num", aggfunc="sum")
            p = 100 * p.get("married", 0) / p.sum(axis=1)
            for a, v in p.items():
                rows.append({"Age": a, "Sex": sx, "v": v})
        d = pd.DataFrame(rows).sort_values("Age")
        fig = line_chart(d, x="Age", y="v", color="Sex", color_discrete_map=SEX_COLORS, label="pct0", height=360)
        fig.update_yaxes(title="Married (%)", range=[0, 105])
        fig.update_xaxes(title="Age group")
        f2024 = d[(d.Sex == "Female") & (d.Age == "20-24")].v
        chart_box(fig, f"{f2024.iloc[0]:.0f}% of women aged 20–24 are married" if len(f2024) else "Share married by age")
