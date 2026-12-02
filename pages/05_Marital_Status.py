"""05. Marital Status — Marital composition, youth never-married curve, and widowhood."""

import streamlit as st
from components.topbar import render_topbar
from components.cards import kpi_card
from utils.db import run_query
from utils.labels import MARST_LABELS, SEX_LABELS, PROVINCE_LABELS, URBAN_LABELS
from ui.theme import SEX_COLORS, YEAR_COLORS
from charts.common import bar_chart, line_chart, donut_chart, chart_box

render_topbar(
    title="Marital Status",
    subtitle="Marital composition, youth marriage patterns (15–29), and widowhood across 1973, 1981 & 1998",
)

# 1. KPI Cards
kpi_df = run_query("""
    SELECT
        YEAR,
        100.0 * SUM(CASE WHEN MARST = 1 THEN PERWT ELSE 0 END) / SUM(PERWT) AS never_pct,
        100.0 * SUM(CASE WHEN MARST = 2 THEN PERWT ELSE 0 END) / SUM(PERWT) AS married_pct,
        100.0 * SUM(CASE WHEN MARST = 4 THEN PERWT ELSE 0 END) / SUM(PERWT) AS widowed_pct,
        100.0 * SUM(CASE WHEN MARST = 3 THEN PERWT ELSE 0 END) / SUM(PERWT) AS divorced_pct
    FROM census
    WHERE MARST IN (1, 2, 3, 4)
    GROUP BY YEAR
    ORDER BY YEAR
""")

y73 = kpi_df[kpi_df["YEAR"] == 1973].iloc[0]
y81 = kpi_df[kpi_df["YEAR"] == 1981].iloc[0]
y98 = kpi_df[kpi_df["YEAR"] == 1998].iloc[0]

c1, c2, c3, c4, c5 = st.columns(5)
with c1:
    kpi_card("Never Married (73→98)", f"{y73['never_pct']:.1f}% → {y98['never_pct']:.1f}%", f"1981: {y81['never_pct']:.1f}%")
with c2:
    kpi_card("Married (73→98)", f"{y73['married_pct']:.1f}% → {y98['married_pct']:.1f}%", f"1981: {y81['married_pct']:.1f}%")
with c3:
    kpi_card("Widowed (73→98)", f"{y73['widowed_pct']:.1f}% → {y98['widowed_pct']:.1f}%", f"1981: {y81['widowed_pct']:.1f}%")
with c4:
    kpi_card("Separated / Divorced", f"{y73['divorced_pct']:.2f}% → {y98['divorced_pct']:.2f}%", f"1981: {y81['divorced_pct']:.2f}%")
with c5:
    kpi_card("1998 Married Share", f"{y98['married_pct']:.1f}%", "Of marital-universe pop")

st.markdown("<br>", unsafe_allow_html=True)

sel_yr = st.radio("Filter Snapshot Charts by Census Year", ["All Years", 1998, 1981, 1973], horizontal=True)
snap_label = "All Years (1973–1998)" if sel_yr == "All Years" else str(sel_yr)
yr_filter = "1=1" if sel_yr == "All Years" else f"YEAR = {sel_yr}"

# Row 1: Marital Composition (Stacked Bar) + Youth Never-Married Curve (Line)
col1, col2 = st.columns(2)

with col1:
    mar_yr = run_query("""
        SELECT YEAR, MARST, SUM(PERWT) AS pop
        FROM census
        WHERE MARST IN (1, 2, 3, 4)
        GROUP BY YEAR, MARST
        ORDER BY YEAR, MARST
    """)
    mar_yr["Status"] = mar_yr["MARST"].map(MARST_LABELS)
    mar_yr["Share (%)"] = mar_yr.groupby("YEAR")["pop"].transform(lambda s: 100.0 * s / s.sum())
    mar_yr["Year"] = mar_yr["YEAR"].astype(str)
    fig1 = bar_chart(mar_yr, x="Year", y="Share (%)", color="Status", barmode="stack")
    fig1.update_layout(xaxis_title="Census Year", yaxis_title="Share (%)")
    chart_box(fig1, "Marital Status Composition (1973–1998)")

with col2:
    youth_df = run_query(f"""
        SELECT AGE, SEX,
               100.0 * SUM(CASE WHEN MARST = 1 THEN PERWT ELSE 0 END) / SUM(PERWT) AS never_married_pct
        FROM census
        WHERE {yr_filter} AND AGE BETWEEN 15 AND 29 AND MARST IN (1, 2, 3, 4)
        GROUP BY AGE, SEX
        ORDER BY AGE, SEX
    """)
    youth_df["Sex"] = youth_df["SEX"].map(SEX_LABELS)
    fig2 = line_chart(youth_df, x="AGE", y="never_married_pct", color="Sex", color_discrete_map=SEX_COLORS)
    fig2.update_layout(xaxis_title="Age (Years)", yaxis_title="Never Married (%)")
    chart_box(fig2, f"Never Married (%) by Age 15–29 ({snap_label})")

# Row 2: Snapshot Donut + Widowed 60+ by Gender
col3, col4 = st.columns(2)

with col3:
    mar_snap = run_query(f"""
        SELECT MARST, SUM(PERWT) / 1e6 AS pop_m
        FROM census
        WHERE {yr_filter} AND MARST IN (1, 2, 3, 4)
        GROUP BY MARST
    """)
    mar_snap["Status"] = mar_snap["MARST"].map(MARST_LABELS)
    fig3 = donut_chart(mar_snap, names="Status", values="pop_m")
    chart_box(fig3, f"Marital Status Split ({snap_label})")

with col4:
    wid_df = run_query("""
        SELECT YEAR, SEX,
               100.0 * SUM(CASE WHEN MARST = 4 THEN PERWT ELSE 0 END) / SUM(PERWT) AS widowed_pct
        FROM census
        WHERE AGE >= 60 AND AGE < 999 AND MARST IN (1, 2, 3, 4)
        GROUP BY YEAR, SEX
        ORDER BY YEAR, SEX
    """)
    wid_df["Sex"] = wid_df["SEX"].map(SEX_LABELS)
    wid_df["Year"] = wid_df["YEAR"].astype(str)
    fig4 = bar_chart(wid_df, x="Year", y="widowed_pct", color="Sex", color_discrete_map=SEX_COLORS)
    fig4.update_layout(xaxis_title="Census Year", yaxis_title="Widowed (%)")
    chart_box(fig4, "Widowed Share (%) Among Age 60+")

# Row 3: Married % by Province + Marital Status by Urban/Rural
col5, col6 = st.columns(2)

with col5:
    mar_prov = run_query("""
        SELECT YEAR, GEOLEV1,
               100.0 * SUM(CASE WHEN MARST = 2 THEN PERWT ELSE 0 END) / SUM(PERWT) AS married_pct
        FROM census
        WHERE MARST IN (1, 2, 3, 4)
        GROUP BY YEAR, GEOLEV1
        ORDER BY YEAR, GEOLEV1
    """)
    mar_prov["Province"] = mar_prov["GEOLEV1"].map(PROVINCE_LABELS)
    fig5 = line_chart(mar_prov, x="YEAR", y="married_pct", color="Province")
    fig5.update_layout(xaxis_title="Census Year", xaxis_type="category", yaxis_title="Married (%)")
    chart_box(fig5, "Married Share (%) by Province (1973–1998)")

with col6:
    mar_urb = run_query(f"""
        SELECT URBAN, MARST, SUM(PERWT) AS pop
        FROM census
        WHERE {yr_filter} AND MARST IN (1, 2, 3, 4)
        GROUP BY URBAN, MARST
    """)
    mar_urb["Area"] = mar_urb["URBAN"].map(URBAN_LABELS)
    mar_urb["Status"] = mar_urb["MARST"].map(MARST_LABELS)
    mar_urb["Share (%)"] = mar_urb.groupby("URBAN")["pop"].transform(lambda s: 100.0 * s / s.sum())
    fig6 = bar_chart(mar_urb, x="Area", y="Share (%)", color="Status", barmode="stack")
    fig6.update_layout(xaxis_title="", yaxis_title="Share (%)")
    chart_box(fig6, f"Marital Status: Urban vs Rural ({snap_label})")
