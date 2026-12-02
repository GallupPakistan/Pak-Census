"""09. Cross-Year Comparison — Strictly comparable metrics across 1973, 1981 & 1998."""

import streamlit as st
from components.topbar import render_topbar
from components.cards import kpi_card, warning_banner
from utils.db import run_query
from utils.labels import PROVINCE_LABELS
from charts.common import bar_chart, line_chart, chart_box

render_topbar(
    title="Cross-Year Comparison (1973–1998)",
    subtitle="Side-by-side comparison of strictly comparable metrics across all three census years",
)

# 1. KPI Cards
kpi_df = run_query("""
    SELECT
        YEAR,
        SUM(PERWT) / 1e6 AS pop_m,
        100.0 * SUM(CASE WHEN URBAN = 2 THEN PERWT ELSE 0 END) / SUM(PERWT) AS urban_pct,
        100.0 * SUM(CASE WHEN LIT = 2 THEN PERWT ELSE 0 END)
            / NULLIF(SUM(CASE WHEN LIT IN (1, 2) THEN PERWT ELSE 0 END), 0) AS lit_pct,
        100.0 * SUM(CASE WHEN SEX = 1 THEN PERWT ELSE 0 END)
            / NULLIF(SUM(CASE WHEN SEX = 2 THEN PERWT ELSE 0 END), 0) AS sex_ratio,
        SUM(CASE WHEN AGE < 999 THEN AGE * PERWT ELSE 0 END)
            / NULLIF(SUM(CASE WHEN AGE < 999 THEN PERWT ELSE 0 END), 0) AS mean_age
    FROM census
    GROUP BY YEAR
    ORDER BY YEAR
""")

y73 = kpi_df[kpi_df["YEAR"] == 1973].iloc[0]
y81 = kpi_df[kpi_df["YEAR"] == 1981].iloc[0]
y98 = kpi_df[kpi_df["YEAR"] == 1998].iloc[0]

c1, c2, c3, c4, c5 = st.columns(5)
with c1:
    kpi_card("Population (73→98)", f"{y73['pop_m']:.1f}M → {y98['pop_m']:.1f}M", f"1981: {y81['pop_m']:.1f}M")
with c2:
    kpi_card("Urban Share (73→98)", f"{y73['urban_pct']:.1f}% → {y98['urban_pct']:.1f}%", f"1981: {y81['urban_pct']:.1f}%")
with c3:
    kpi_card("Literacy (73→98)", f"{y73['lit_pct']:.1f}% → {y98['lit_pct']:.1f}%", f"1981: {y81['lit_pct']:.1f}%")
with c4:
    kpi_card("Sex Ratio (73→98)", f"{y73['sex_ratio']:.0f} → {y98['sex_ratio']:.0f}", f"1981: {y81['sex_ratio']:.0f}")
with c5:
    kpi_card("Mean Age (73→98)", f"{y73['mean_age']:.1f} → {y98['mean_age']:.1f} yrs", f"1981: {y81['mean_age']:.1f} yrs")

st.markdown("<br>", unsafe_allow_html=True)

comp_df = run_query("""
    SELECT
        YEAR,
        GEOLEV1,
        SUM(PERWT) / 1e6 AS pop_m,
        100.0 * SUM(CASE WHEN URBAN = 2 THEN PERWT ELSE 0 END) / SUM(PERWT) AS urban_pct,
        100.0 * SUM(CASE WHEN LIT = 2 THEN PERWT ELSE 0 END)
            / NULLIF(SUM(CASE WHEN LIT IN (1, 2) THEN PERWT ELSE 0 END), 0) AS lit_pct,
        100.0 * SUM(CASE WHEN SEX = 1 THEN PERWT ELSE 0 END)
            / NULLIF(SUM(CASE WHEN SEX = 2 THEN PERWT ELSE 0 END), 0) AS sex_ratio
    FROM census
    GROUP BY YEAR, GEOLEV1
    ORDER BY YEAR, GEOLEV1
""")
comp_df["Province"] = comp_df["GEOLEV1"].map(PROVINCE_LABELS)

# Row 1: Urbanization Trend + Literacy Trend
col1, col2 = st.columns(2)

with col1:
    fig1 = line_chart(comp_df, x="YEAR", y="urban_pct", color="Province")
    fig1.update_layout(xaxis_title="Census Year", xaxis_type="category", yaxis_title="Urban Share (%)")
    chart_box(fig1, "Urbanization Trend (%) by Province")

with col2:
    fig2 = line_chart(comp_df, x="YEAR", y="lit_pct", color="Province")
    fig2.update_layout(xaxis_title="Census Year", xaxis_type="category", yaxis_title="Literacy Rate (%)")
    chart_box(fig2, "Literacy Rate Trend (%) by Province")

# Row 2: Sex Ratio Trend + Population by Province
col3, col4 = st.columns(2)

with col3:
    fig3 = line_chart(comp_df, x="YEAR", y="sex_ratio", color="Province")
    fig3.update_layout(xaxis_title="Census Year", xaxis_type="category", yaxis_title="Males per 100 Females")
    chart_box(fig3, "Sex Ratio Trend by Province")

with col4:
    comp_df["Year"] = comp_df["YEAR"].astype(str)
    fig4 = bar_chart(comp_df, x="Year", y="pop_m", color="Province", barmode="stack")
    fig4.update_layout(xaxis_title="Census Year", yaxis_title="Population (Millions)")
    chart_box(fig4, "Total Population by Province (1973–1998)")

warning_banner(
    "<b>What Cannot Be Compared Across All 3 Years:</b> Housing & Amenities (1998 only), "
    "Labour & Work (1973 only), and Household Size (not available in 1981)."
)
