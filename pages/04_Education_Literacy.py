"""04. Education & Literacy — Literacy trends, gender/urban gaps, and educational attainment."""

import streamlit as st
from components.topbar import render_topbar
from components.cards import kpi_card, caveat_banner
from utils.db import run_query
from utils.labels import PROVINCE_LABELS, SEX_LABELS, URBAN_LABELS
from ui.theme import SEX_COLORS, URBAN_COLORS, YEAR_COLORS
from charts.common import bar_chart, line_chart, donut_chart, chart_box

render_topbar(
    title="Education & Literacy",
    subtitle="Literacy rates and educational attainment across 1973, 1981 & 1998",
)

# 1. KPI Cards (All 3 Years, Age 5+ Universe)
kpi_df = run_query("""
    SELECT
        YEAR,
        100.0 * SUM(CASE WHEN LIT = 2 THEN PERWT ELSE 0 END)
            / NULLIF(SUM(CASE WHEN LIT IN (1, 2) THEN PERWT ELSE 0 END), 0) AS overall_lit,
        100.0 * SUM(CASE WHEN LIT = 2 AND SEX = 1 THEN PERWT ELSE 0 END)
            / NULLIF(SUM(CASE WHEN LIT IN (1, 2) AND SEX = 1 THEN PERWT ELSE 0 END), 0) AS male_lit,
        100.0 * SUM(CASE WHEN LIT = 2 AND SEX = 2 THEN PERWT ELSE 0 END)
            / NULLIF(SUM(CASE WHEN LIT IN (1, 2) AND SEX = 2 THEN PERWT ELSE 0 END), 0) AS female_lit,
        100.0 * SUM(CASE WHEN LIT = 2 AND URBAN = 2 THEN PERWT ELSE 0 END)
            / NULLIF(SUM(CASE WHEN LIT IN (1, 2) AND URBAN = 2 THEN PERWT ELSE 0 END), 0) AS urban_lit,
        100.0 * SUM(CASE WHEN LIT = 2 AND URBAN = 1 THEN PERWT ELSE 0 END)
            / NULLIF(SUM(CASE WHEN LIT IN (1, 2) AND URBAN = 1 THEN PERWT ELSE 0 END), 0) AS rural_lit
    FROM census
    GROUP BY YEAR
    ORDER BY YEAR
""")

y73 = kpi_df[kpi_df["YEAR"] == 1973].iloc[0]
y81 = kpi_df[kpi_df["YEAR"] == 1981].iloc[0]
y98 = kpi_df[kpi_df["YEAR"] == 1998].iloc[0]

c1, c2, c3, c4, c5 = st.columns(5)
with c1:
    kpi_card("Overall Literacy (73→98)", f"{y73['overall_lit']:.1f}% → {y98['overall_lit']:.1f}%", f"1981: {y81['overall_lit']:.1f}%")
with c2:
    kpi_card("Male Literacy (73→98)", f"{y73['male_lit']:.1f}% → {y98['male_lit']:.1f}%", f"1981: {y81['male_lit']:.1f}%")
with c3:
    kpi_card("Female Literacy (73→98)", f"{y73['female_lit']:.1f}% → {y98['female_lit']:.1f}%", f"1981: {y81['female_lit']:.1f}%")
with c4:
    kpi_card("Urban Literacy (73→98)", f"{y73['urban_lit']:.1f}% → {y98['urban_lit']:.1f}%", f"1981: {y81['urban_lit']:.1f}%")
with c5:
    kpi_card("Rural Literacy (73→98)", f"{y73['rural_lit']:.1f}% → {y98['rural_lit']:.1f}%", f"1981: {y81['rural_lit']:.1f}%")

st.markdown("<br>", unsafe_allow_html=True)

# Global Controls
col_ctrl1, col_ctrl2 = st.columns(2)
with col_ctrl1:
    sel_yr = st.radio("Filter Snapshot Charts by Census Year", ["All Years", 1998, 1981, 1973], horizontal=True)
with col_ctrl2:
    age_univ = st.radio("Literacy Age Group", ["All (Age 5+)", "Adults (Age 15+)"], horizontal=True)

age_filter = "AGE >= 15 AND AGE < 999" if "15+" in age_univ else "1=1"
snap_label = "All Years (1973–1998)" if sel_yr == "All Years" else str(sel_yr)
yr_filter = "1=1" if sel_yr == "All Years" else f"YEAR = {sel_yr}"

# Row 1: Literacy by Gender (Line) + Literacy by Urban/Rural (Line)
col1, col2 = st.columns(2)

with col1:
    lit_sex = run_query(f"""
        SELECT YEAR, SEX,
               100.0 * SUM(CASE WHEN LIT = 2 THEN PERWT ELSE 0 END)
                   / NULLIF(SUM(CASE WHEN LIT IN (1, 2) THEN PERWT ELSE 0 END), 0) AS lit_rate
        FROM census
        WHERE {age_filter}
        GROUP BY YEAR, SEX
        ORDER BY YEAR, SEX
    """)
    lit_sex["Sex"] = lit_sex["SEX"].map(SEX_LABELS)
    fig1 = line_chart(lit_sex, x="YEAR", y="lit_rate", color="Sex", color_discrete_map=SEX_COLORS)
    fig1.update_layout(xaxis_title="Census Year", xaxis_type="category", yaxis_title="Literacy Rate (%)")
    chart_box(fig1, "Literacy Rate Trend by Gender")

with col2:
    lit_urb = run_query(f"""
        SELECT YEAR, URBAN,
               100.0 * SUM(CASE WHEN LIT = 2 THEN PERWT ELSE 0 END)
                   / NULLIF(SUM(CASE WHEN LIT IN (1, 2) THEN PERWT ELSE 0 END), 0) AS lit_rate
        FROM census
        WHERE {age_filter}
        GROUP BY YEAR, URBAN
        ORDER BY YEAR, URBAN
    """)
    lit_urb["Area"] = lit_urb["URBAN"].map(URBAN_LABELS)
    fig2 = line_chart(lit_urb, x="YEAR", y="lit_rate", color="Area", color_discrete_map=URBAN_COLORS)
    fig2.update_layout(xaxis_title="Census Year", xaxis_type="category", yaxis_title="Literacy Rate (%)")
    chart_box(fig2, "Literacy Rate Trend: Urban vs Rural")

# Row 2: Literacy by Province + Educational Attainment by Year
col3, col4 = st.columns(2)

with col3:
    lit_prov = run_query(f"""
        SELECT YEAR, GEOLEV1,
               100.0 * SUM(CASE WHEN LIT = 2 THEN PERWT ELSE 0 END)
                   / NULLIF(SUM(CASE WHEN LIT IN (1, 2) THEN PERWT ELSE 0 END), 0) AS lit_rate
        FROM census
        WHERE {age_filter}
        GROUP BY YEAR, GEOLEV1
        ORDER BY YEAR, GEOLEV1
    """)
    lit_prov["Province"] = lit_prov["GEOLEV1"].map(PROVINCE_LABELS)
    lit_prov["Year"] = lit_prov["YEAR"].astype(str)
    fig3 = bar_chart(
        lit_prov, x="Province", y="lit_rate", color="Year",
        color_discrete_map={str(k): v for k, v in YEAR_COLORS.items()},
    )
    fig3.update_layout(xaxis_title="", yaxis_title="Literacy Rate (%)")
    chart_box(fig3, "Literacy Rate (%) by Province & Year")

with col4:
    edu_df = run_query("""
        SELECT YEAR,
               CASE
                   WHEN EDUCPK = 100 THEN 'None'
                   WHEN EDUCPK IN (210, 220) THEN 'Primary'
                   WHEN EDUCPK = 230 THEN 'Middle'
                   WHEN EDUCPK = 310 THEN 'Matric'
                   WHEN EDUCPK = 320 THEN 'Intermediate'
                   WHEN EDUCPK >= 410 AND EDUCPK < 999 THEN 'Bachelor+'
                   ELSE 'Other'
               END AS level,
               SUM(PERWT) AS pop
        FROM census
        WHERE EDUCPK > 0 AND EDUCPK < 999
        GROUP BY YEAR, level
        ORDER BY YEAR
    """)
    edu_df["Share (%)"] = edu_df.groupby("YEAR")["pop"].transform(lambda s: 100.0 * s / s.sum())
    edu_df["Year"] = edu_df["YEAR"].astype(str)
    fig4 = bar_chart(edu_df, x="Year", y="Share (%)", color="level", barmode="stack")
    fig4.update_layout(xaxis_title="Census Year", yaxis_title="Share (%)")
    chart_box(fig4, "Educational Attainment Breakdown (1973–1998)")

# Row 3: Snapshot Literacy Donut + Snapshot Attainment by Gender
col5, col6 = st.columns(2)

with col5:
    lit_snap = run_query(f"""
        SELECT CASE WHEN LIT = 2 THEN 'Literate' ELSE 'Illiterate' END AS status,
               SUM(PERWT) / 1e6 AS pop_m
        FROM census
        WHERE LIT IN (1, 2) AND {age_filter} AND {yr_filter}
        GROUP BY status
    """)
    fig5 = donut_chart(
        lit_snap, names="status", values="pop_m",
        color_discrete_map={"Literate": "#01411C", "Illiterate": "#94A3B8"},
    )
    chart_box(fig5, f"Literate vs Illiterate Split ({snap_label})")

with col6:
    edu_sex = run_query(f"""
        SELECT SEX,
               CASE
                   WHEN EDUCPK = 100 THEN 'None'
                   WHEN EDUCPK IN (210, 220) THEN 'Primary'
                   WHEN EDUCPK = 230 THEN 'Middle'
                   WHEN EDUCPK = 310 THEN 'Matric'
                   WHEN EDUCPK = 320 THEN 'Intermediate'
                   WHEN EDUCPK >= 410 AND EDUCPK < 999 THEN 'Bachelor+'
                   ELSE 'Other'
               END AS level,
               SUM(PERWT) AS pop
        FROM census
        WHERE EDUCPK > 0 AND EDUCPK < 999 AND {yr_filter}
        GROUP BY SEX, level
    """)
    edu_sex["Sex"] = edu_sex["SEX"].map(SEX_LABELS)
    edu_sex["Share (%)"] = edu_sex.groupby("SEX")["pop"].transform(lambda s: 100.0 * s / s.sum())
    fig6 = bar_chart(edu_sex, x="Sex", y="Share (%)", color="level", barmode="stack")
    fig6.update_layout(xaxis_title="", yaxis_title="Share (%)")
    chart_box(fig6, f"Educational Attainment by Gender ({snap_label})")

caveat_banner(
    "<b>Note:</b> Children below school age (not in universe) are excluded from literacy percentages. "
    "In 1981, 'less than primary' is grouped under 'None'."
)
