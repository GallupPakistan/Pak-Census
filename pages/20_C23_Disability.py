"""Census 2023 detail — Disability and functional limitation."""

import streamlit as st
import pandas as pd
from components.topbar import render_topbar
from components.cards import kpi_card, section_header
from utils import c23
from ui.theme import SEX_COLORS, URBAN_COLORS
from charts.common import bar_chart, chart_box

render_topbar(
    title="Disability · Census 2023",
    subtitle="People with a disability or a functional limitation, by type, sex and area, down to tehsil",
    eyebrow="GALLUP PAKISTAN • CENSUS 2023 DETAIL • PBS TEHSIL TABLES",
    chips=["Census 2023", "Six functional domains", "By tehsil"],
    foot=c23.NOTE,
)
c23.header_note()
s = c23.scope()
TYPES = ["Seeing", "Hearing", "Walking/Climbing", "Memorization/Focus", "Self care etc", "Communication"]
v = lambda ind, sx="All", a=None: c23.value(ind, sx, area=a)
c = st.columns(4)
with c[0]:
    kpi_card("People with a disability", f"{v('disab:Disability'):.1f}%" if v('disab:Disability') else "n/a",
             f"{c23.fmt_n(c23.count('disab:Disability'))} people")
with c[1]:
    kpi_card("With a functional limitation", f"{v('disab:Functional limitation'):.1f}%" if v('disab:Functional limitation') else "n/a",
             "Some difficulty in at least one domain")
with c[2]:
    kpi_card("Men / women with a disability", f"{v('disab:Disability', 'Male'):.1f}% / {v('disab:Disability', 'Female'):.1f}%"
             if v('disab:Disability', 'Male') else "n/a", "")
with c[3]:
    kpi_card("Urban / rural", f"{v('disab:Disability', a='Urban'):.1f}% / {v('disab:Disability', a='Rural'):.1f}%"
             if v('disab:Disability', a='Urban') and v('disab:Disability', a='Rural') else "n/a", "")

st.markdown("<br>", unsafe_allow_html=True)
c23.map_section({"People with a disability (%)": ("disab:Disability", True, False), "Functional limitation (%)": ("disab:Functional limitation", True, False),
             "Seeing (%)": ("disab:Seeing", True, False), "Hearing (%)": ("disab:Hearing", True, False),
             "Walking / climbing (%)": ("disab:Walking/Climbing", True, False)}, key="dis")
section_header(1, "Type of difficulty", f"{s['label']}, 2023")
col1, col2 = st.columns(2)
with col1:
    rows = [{"Type": t, "Sex": sx, "v": v(f"disab:{t}", sx)} for t in TYPES for sx in ("Male", "Female")]
    d = pd.DataFrame(rows).dropna()
    fig = bar_chart(d, x="v", y="Type", color="Sex", barmode="group", orientation="h",
                    color_discrete_map=SEX_COLORS, label="pct2", height=400)
    fig.update_xaxes(title="% of population")
    fig.update_yaxes(title="")
    top = d.groupby("Type").v.mean().idxmax() if len(d) else ""
    chart_box(fig, f"{top} is the most common difficulty" if top else "Type of difficulty")
with col2:
    rows = [{"Type": t, "Area": a, "v": v(f"disab:{t}", "All", a)} for t in TYPES for a in ("Urban", "Rural")]
    d = pd.DataFrame(rows).dropna()
    fig = bar_chart(d, x="v", y="Type", color="Area", barmode="group", orientation="h",
                    color_discrete_map=URBAN_COLORS, label="pct2", height=400)
    fig.update_xaxes(title="% of population")
    fig.update_yaxes(title="")
    chart_box(fig, "Urban vs rural")
if s["level"] != "tehsil":
    section_header(2, f"{s['unit']}s compared", "Share of people with a disability")
    col3, col4 = st.columns(2)
    with col3:
        d = c23.by_unit("disab:Disability")
        fig, note = c23.unit_bar(d, label="pct", x_title="People with a disability (%)", color="#7C3AED")
        hi, lo = c23.extremes(d)
        chart_box(fig, f"Highest: {hi.Unit} ({hi.value:.1f}%); lowest: {lo.Unit} ({lo.value:.1f}%){note}" if hi is not None else "")
    with col4:
        pick = st.selectbox("Type of difficulty", TYPES, key="c23_distype")
        d = c23.by_unit(f"disab:{pick}")
        fig, note = c23.unit_bar(d, label="pct2", x_title=f"{pick} (% of population)", color="#5FA8D3")
        hi, _ = c23.extremes(d)
        chart_box(fig, f"{pick}: highest in {hi.Unit} ({hi.value:.2f}%){note}" if hi is not None else "")
st.caption("ℹ️ PBS counts a person as having a disability if they have a lot of difficulty, or cannot do, at least one of the six "
           "activities; 'functional limitation' also counts some difficulty. Figures are shares of the whole population.")
