"""08. Labour & Work — 1973 only."""

import streamlit as st
from components.topbar import render_topbar
from components.cards import kpi_card, caveat_banner
from utils.db import run_query
from utils.labels import SEX_LABELS, EMPSTAT_LABELS, CLASSWK_LABELS, OCCISCO_LABELS, INDGEN_LABELS, LABFORCE_LABELS
from ui.theme import SEX_COLORS
from charts.common import bar_chart, donut_chart, chart_box

render_topbar(
    title="Labour & Work (1973)",
    subtitle="Labor force participation, employment status, occupations, industries, and weekly hours",
)

caveat_banner("<b>1973 Only:</b> Employment, occupation, industry, and weekly hours are available exclusively in the 1973 census.")

# 1. KPI Cards (1973)
kpi_df = run_query("""
    SELECT
        100.0 * SUM(CASE WHEN LABFORCE = 2 THEN PERWT ELSE 0 END)
            / NULLIF(SUM(CASE WHEN LABFORCE IN (1, 2) THEN PERWT ELSE 0 END), 0) AS lf_pct,
        100.0 * SUM(CASE WHEN EMPSTAT = 1 THEN PERWT ELSE 0 END)
            / NULLIF(SUM(CASE WHEN EMPSTAT IN (1, 2, 3) THEN PERWT ELSE 0 END), 0) AS emp_pct,
        100.0 * SUM(CASE WHEN CLASSWK = 1 THEN PERWT ELSE 0 END)
            / NULLIF(SUM(CASE WHEN CLASSWK IN (1, 2, 3) THEN PERWT ELSE 0 END), 0) AS self_pct,
        SUM(CASE WHEN HRSWORK1 < 999 THEN HRSWORK1 * PERWT ELSE 0 END)
            / NULLIF(SUM(CASE WHEN HRSWORK1 < 999 THEN PERWT ELSE 0 END), 0) AS mean_hrs,
        100.0 * SUM(CASE WHEN INDGEN = 10 THEN PERWT ELSE 0 END)
            / NULLIF(SUM(CASE WHEN INDGEN > 0 AND INDGEN < 999 THEN PERWT ELSE 0 END), 0) AS agri_pct
    FROM census
    WHERE YEAR = 1973
""").iloc[0]

c1, c2, c3, c4, c5 = st.columns(5)
with c1:
    kpi_card("In Labor Force", f"{kpi_df['lf_pct']:.1f}%", "1973 working-age universe")
with c2:
    kpi_card("Employed Share", f"{kpi_df['emp_pct']:.1f}%", "Of active/inactive universe")
with c3:
    kpi_card("Self-Employed", f"{kpi_df['self_pct']:.1f}%", "Of all workers")
with c4:
    kpi_card("Agriculture Share", f"{kpi_df['agri_pct']:.1f}%", "Largest industry (1973)")
with c5:
    kpi_card("Mean Weekly Hours", f"{kpi_df['mean_hrs']:.1f} hrs", "Average hours worked")

st.markdown("<br>", unsafe_allow_html=True)

# Row 1: Employment Status by Gender + Class of Worker by Gender
col1, col2 = st.columns(2)

with col1:
    emp_df = run_query("""
        SELECT SEX, EMPSTAT, SUM(PERWT) AS pop
        FROM census
        WHERE YEAR = 1973 AND EMPSTAT IN (1, 2, 3)
        GROUP BY SEX, EMPSTAT
    """)
    emp_df["Sex"] = emp_df["SEX"].map(SEX_LABELS)
    emp_df["Status"] = emp_df["EMPSTAT"].map(EMPSTAT_LABELS)
    emp_df["Share (%)"] = emp_df.groupby("SEX")["pop"].transform(lambda s: 100.0 * s / s.sum())
    fig1 = bar_chart(emp_df, x="Sex", y="Share (%)", color="Status", barmode="stack")
    fig1.update_layout(xaxis_title="", yaxis_title="Share (%)")
    chart_box(fig1, "Employment Status (%) by Gender")

with col2:
    cls_df = run_query("""
        SELECT SEX, CLASSWK, SUM(PERWT) AS pop
        FROM census
        WHERE YEAR = 1973 AND CLASSWK IN (1, 2, 3)
        GROUP BY SEX, CLASSWK
    """)
    cls_df["Sex"] = cls_df["SEX"].map(SEX_LABELS)
    cls_df["Class"] = cls_df["CLASSWK"].map(CLASSWK_LABELS)
    cls_df["Share (%)"] = cls_df.groupby("SEX")["pop"].transform(lambda s: 100.0 * s / s.sum())
    fig2 = bar_chart(cls_df, x="Sex", y="Share (%)", color="Class", barmode="stack")
    fig2.update_layout(xaxis_title="", yaxis_title="Share (%)")
    chart_box(fig2, "Class of Worker (%) by Gender")

# Row 2: Top Occupations + Employment by Industry
col3, col4 = st.columns(2)

with col3:
    occ_df = run_query("""
        SELECT OCCISCO, SUM(PERWT) / 1e6 AS pop_m
        FROM census
        WHERE YEAR = 1973 AND OCCISCO BETWEEN 1 AND 9
        GROUP BY OCCISCO
        ORDER BY pop_m ASC
    """)
    occ_df["Occupation"] = occ_df["OCCISCO"].map(OCCISCO_LABELS)
    fig3 = bar_chart(occ_df, x="pop_m", y="Occupation", orientation="h", height=420)
    fig3.update_layout(showlegend=False, xaxis_title="Workers (Millions)", yaxis_title="")
    chart_box(fig3, "Workers by Occupation (Millions)")

with col4:
    ind_df = run_query("""
        SELECT INDGEN, SUM(PERWT) / 1e6 AS pop_m
        FROM census
        WHERE YEAR = 1973 AND INDGEN > 0 AND INDGEN < 999
        GROUP BY INDGEN
        ORDER BY pop_m ASC
    """)
    ind_df["Industry"] = ind_df["INDGEN"].map(INDGEN_LABELS)
    fig4 = bar_chart(ind_df, x="pop_m", y="Industry", orientation="h", height=420)
    fig4.update_layout(showlegend=False, xaxis_title="Workers (Millions)", yaxis_title="")
    chart_box(fig4, "Workers by Industry (Millions)")

# Row 3: Labor Force Donut + Mean Weekly Hours by Gender
col5, col6 = st.columns(2)

with col5:
    lf_df = run_query("""
        SELECT LABFORCE, SUM(PERWT) / 1e6 AS pop_m
        FROM census
        WHERE YEAR = 1973 AND LABFORCE IN (1, 2)
        GROUP BY LABFORCE
    """)
    lf_df["Status"] = lf_df["LABFORCE"].map(LABFORCE_LABELS)
    fig5 = donut_chart(lf_df, names="Status", values="pop_m")
    chart_box(fig5, "Labor Force Participation Split (1973)")

with col6:
    hrs_df = run_query("""
        SELECT SEX, SUM(HRSWORK1 * PERWT) / SUM(PERWT) AS mean_hrs
        FROM census
        WHERE YEAR = 1973 AND HRSWORK1 < 999
        GROUP BY SEX
    """)
    hrs_df["Sex"] = hrs_df["SEX"].map(SEX_LABELS)
    fig6 = bar_chart(hrs_df, x="Sex", y="mean_hrs", color="Sex", color_discrete_map=SEX_COLORS)
    fig6.update_layout(showlegend=False, xaxis_title="", yaxis_title="Mean Weekly Hours")
    chart_box(fig6, "Mean Weekly Hours Worked by Gender (1973)")
