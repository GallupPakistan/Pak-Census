"""01. Population & Age–Sex — Clear, meaningful demographic insights."""

import streamlit as st
from components.topbar import render_topbar
from components.cards import kpi_card, warning_banner
from utils.db import run_query
from utils.labels import PROVINCE_LABELS
from ui.theme import YEAR_COLORS, SEX_COLORS
from charts.common import bar_chart, line_chart, donut_chart, chart_box

render_topbar(
    title="Population & Age–Sex Structure",
    subtitle="Age groups, youth share, working-age population, and gender balance across 1973, 1981 & 1998",
)

# 1. KPI Cards (All 3 Years)
kpi_df = run_query("""
    SELECT
        YEAR,
        100.0 * SUM(CASE WHEN AGE < 15 THEN PERWT ELSE 0 END) / SUM(PERWT) AS youth_pct,
        100.0 * SUM(CASE WHEN AGE BETWEEN 15 AND 64 THEN PERWT ELSE 0 END) / SUM(PERWT) AS work_pct,
        100.0 * SUM(CASE WHEN AGE >= 65 THEN PERWT ELSE 0 END) / SUM(PERWT) AS old_pct,
        100.0 * SUM(CASE WHEN SEX = 1 THEN PERWT ELSE 0 END)
            / NULLIF(SUM(CASE WHEN SEX = 2 THEN PERWT ELSE 0 END), 0) AS sex_ratio,
        SUM(AGE * PERWT) / SUM(PERWT) AS mean_age
    FROM census
    WHERE AGE < 999
    GROUP BY YEAR
    ORDER BY YEAR
""")

y73 = kpi_df[kpi_df["YEAR"] == 1973].iloc[0]
y81 = kpi_df[kpi_df["YEAR"] == 1981].iloc[0]
y98 = kpi_df[kpi_df["YEAR"] == 1998].iloc[0]

c1, c2, c3, c4, c5 = st.columns(5)
with c1:
    kpi_card("Children 0–14 (73→98)", f"{y73['youth_pct']:.1f}% → {y98['youth_pct']:.1f}%", f"1981: {y81['youth_pct']:.1f}%")
with c2:
    kpi_card("Working Age 15–64", f"{y73['work_pct']:.1f}% → {y98['work_pct']:.1f}%", f"1981: {y81['work_pct']:.1f}%")
with c3:
    kpi_card("Seniors 65+ (73→98)", f"{y73['old_pct']:.1f}% → {y98['old_pct']:.1f}%", f"1981: {y81['old_pct']:.1f}%")
with c4:
    kpi_card("Sex Ratio (M / 100 F)", f"{y73['sex_ratio']:.0f} → {y98['sex_ratio']:.0f}", f"1981: {y81['sex_ratio']:.0f}")
with c5:
    kpi_card("Mean Age (73→98)", f"{y73['mean_age']:.1f} → {y98['mean_age']:.1f} yrs", f"1981: {y81['mean_age']:.1f} yrs")

st.markdown("<br>", unsafe_allow_html=True)

sel_yr = st.radio(
    "Filter Snapshot Charts by Census Year",
    ["All Years", 1998, 1981, 1973],
    horizontal=True,
)
snap_label = "All Years (1973–1998)" if sel_yr == "All Years" else str(sel_yr)
age_where = "WHERE AGE < 999" if sel_yr == "All Years" else f"WHERE YEAR = {sel_yr} AND AGE < 999"
sex_where = "" if sel_yr == "All Years" else f"WHERE YEAR = {sel_yr}"

# Row 1: Age Group x Gender + Gender Split Donut
col1, col2 = st.columns(2)

with col1:
    ag_df = run_query(f"""
        SELECT
            CASE
                WHEN AGE < 15 THEN '0–14'
                WHEN AGE < 25 THEN '15–24'
                WHEN AGE < 45 THEN '25–44'
                WHEN AGE < 65 THEN '45–64'
                ELSE '65+'
            END AS age_group,
            CASE
                WHEN AGE < 15 THEN 1
                WHEN AGE < 25 THEN 2
                WHEN AGE < 45 THEN 3
                WHEN AGE < 65 THEN 4
                ELSE 5
            END AS ord,
            CASE WHEN SEX = 1 THEN 'Male' ELSE 'Female' END AS Sex,
            SUM(PERWT) / 1e6 AS pop_m
        FROM census
        {age_where}
        GROUP BY age_group, ord, Sex
        ORDER BY ord, Sex
    """)
    fig1 = bar_chart(ag_df, x="age_group", y="pop_m", color="Sex", color_discrete_map=SEX_COLORS)
    fig1.update_layout(xaxis_title="Age Group", yaxis_title="Population (Millions)")
    chart_box(fig1, f"Population by Age Group & Gender ({snap_label})")

with col2:
    g_df = run_query(f"""
        SELECT CASE WHEN SEX = 1 THEN 'Male' ELSE 'Female' END AS Sex, SUM(PERWT) / 1e6 AS pop_m
        FROM census
        {sex_where}
        GROUP BY Sex
    """)
    fig2 = donut_chart(g_df, names="Sex", values="pop_m", color_discrete_map=SEX_COLORS)
    chart_box(fig2, f"Overall Gender Split ({snap_label})")

# Row 2: Children vs Working Age vs Seniors + Youth Bulge (15-29) by Province
col3, col4 = st.columns(2)

with col3:
    dep_df = run_query("""
        SELECT YEAR,
               CASE
                   WHEN AGE < 15 THEN '0–14 (Children)'
                   WHEN AGE < 65 THEN '15–64 (Working Age)'
                   ELSE '65+ (Seniors)'
               END AS band,
               SUM(PERWT) AS pop
        FROM census
        WHERE AGE < 999
        GROUP BY YEAR, band
        ORDER BY YEAR, band
    """)
    dep_df["Share (%)"] = dep_df.groupby("YEAR")["pop"].transform(lambda s: 100.0 * s / s.sum())
    dep_df["Year"] = dep_df["YEAR"].astype(str)
    fig3 = bar_chart(dep_df, x="Year", y="Share (%)", color="band", barmode="stack")
    fig3.update_layout(xaxis_title="Census Year", yaxis_title="Share of Population (%)")
    chart_box(fig3, "Children vs Working Age vs Seniors (1973–1998)")

with col4:
    yb_df = run_query("""
        SELECT YEAR, GEOLEV1,
               100.0 * SUM(CASE WHEN AGE BETWEEN 15 AND 29 THEN PERWT ELSE 0 END) / SUM(PERWT) AS youth_bulge
        FROM census
        WHERE AGE < 999
        GROUP BY YEAR, GEOLEV1
        ORDER BY YEAR, GEOLEV1
    """)
    yb_df["Province"] = yb_df["GEOLEV1"].map(PROVINCE_LABELS)
    yb_df["Year"] = yb_df["YEAR"].astype(str)
    fig4 = bar_chart(
        yb_df, x="Province", y="youth_bulge", color="Year",
        color_discrete_map={str(k): v for k, v in YEAR_COLORS.items()},
    )
    fig4.update_layout(xaxis_title="", yaxis_title="Youth 15–29 (%)")
    chart_box(fig4, "Youth Share (Age 15–29) by Province")

# Row 3: Average Age by Province + Sex Ratio by Province
col5, col6 = st.columns(2)

with col5:
    ma_prov = run_query("""
        SELECT YEAR, GEOLEV1, SUM(AGE * PERWT) / SUM(PERWT) AS mean_age
        FROM census
        WHERE AGE < 999
        GROUP BY YEAR, GEOLEV1
        ORDER BY YEAR, GEOLEV1
    """)
    ma_prov["Province"] = ma_prov["GEOLEV1"].map(PROVINCE_LABELS)
    fig5 = line_chart(ma_prov, x="YEAR", y="mean_age", color="Province")
    fig5.update_layout(xaxis_title="Census Year", xaxis_type="category", yaxis_title="Average Age (Years)")
    chart_box(fig5, "Average Age Trend by Province (1973–1998)")

with col6:
    sr_prov = run_query("""
        SELECT YEAR, GEOLEV1,
               100.0 * SUM(CASE WHEN SEX = 1 THEN PERWT ELSE 0 END)
                   / NULLIF(SUM(CASE WHEN SEX = 2 THEN PERWT ELSE 0 END), 0) AS sex_ratio
        FROM census
        GROUP BY YEAR, GEOLEV1
        ORDER BY YEAR, GEOLEV1
    """)
    sr_prov["Province"] = sr_prov["GEOLEV1"].map(PROVINCE_LABELS)
    sr_prov["Year"] = sr_prov["YEAR"].astype(str)
    fig6 = bar_chart(
        sr_prov, x="Province", y="sex_ratio", color="Year",
        color_discrete_map={str(k): v for k, v in YEAR_COLORS.items()},
    )
    fig6.update_layout(xaxis_title="", yaxis_title="Males per 100 Females")
    chart_box(fig6, "Gender Balance: Males per 100 Females")

warning_banner(
    "<b>1981 Age Note:</b> 14,377 rows in 1981 have <code>AGE = 999</code> (missing) and are excluded from all age-based calculations."
)
