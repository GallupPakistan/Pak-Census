"""03. Urban–Rural — Urbanization trends and weighted vs unweighted comparison."""

import streamlit as st
from components.topbar import render_topbar
from components.cards import kpi_card, warning_banner
from utils.db import run_query
from utils.labels import PROVINCE_LABELS, URBAN_LABELS, SEX_LABELS
from ui.theme import URBAN_COLORS, YEAR_COLORS
from charts.common import bar_chart, line_chart, donut_chart, chart_box

render_topbar(
    title="Urban–Rural Dynamics",
    subtitle="Urbanization trajectory (1973–1998) across provinces, gender, and age groups",
)

# 1. KPI Cards (All 3 Years)
kpi_df = run_query("""
    SELECT
        YEAR,
        100.0 * SUM(CASE WHEN URBAN = 2 THEN PERWT ELSE 0 END) / SUM(PERWT) AS urban_pct,
        SUM(CASE WHEN URBAN = 2 THEN PERWT ELSE 0 END) / 1e6 AS urban_m,
        SUM(CASE WHEN URBAN = 1 THEN PERWT ELSE 0 END) / 1e6 AS rural_m
    FROM census
    GROUP BY YEAR
    ORDER BY YEAR
""")

y73 = kpi_df[kpi_df["YEAR"] == 1973].iloc[0]
y81 = kpi_df[kpi_df["YEAR"] == 1981].iloc[0]
y98 = kpi_df[kpi_df["YEAR"] == 1998].iloc[0]

c1, c2, c3, c4, c5 = st.columns(5)
with c1:
    kpi_card("Urban Share (73→98)", f"{y73['urban_pct']:.1f}% → {y98['urban_pct']:.1f}%", f"1981: {y81['urban_pct']:.1f}%")
with c2:
    kpi_card("Urban Pop (73→98)", f"{y73['urban_m']:.1f}M → {y98['urban_m']:.1f}M", f"1981: {y81['urban_m']:.1f}M")
with c3:
    kpi_card("Rural Pop (73→98)", f"{y73['rural_m']:.1f}M → {y98['rural_m']:.1f}M", f"1981: {y81['rural_m']:.1f}M")
with c4:
    kpi_card("1998 Rural Share", f"{100 - y98['urban_pct']:.1f}%", f"{y98['rural_m']:.1f}M people")
with c5:
    kpi_card("Urban Growth (73→98)", f"+{100*(y98['urban_m']-y73['urban_m'])/y73['urban_m']:.0f}%", "Weighted population")

st.markdown("<br>", unsafe_allow_html=True)

# Global Controls
col_ctrl1, col_ctrl2 = st.columns(2)
with col_ctrl1:
    sel_yr = st.radio("Filter Snapshot Charts by Census Year", ["All Years", 1998, 1981, 1973], horizontal=True)
with col_ctrl2:
    mode = st.radio("Weighting Mode", ["Weighted (True Population)", "Unweighted (Raw Sample Rows)"], horizontal=True)

weight_expr = "PERWT" if mode.startswith("Weighted") else "1.0"
snap_label = "All Years (1973–1998)" if sel_yr == "All Years" else str(sel_yr)
yr_where = "" if sel_yr == "All Years" else f"WHERE YEAR = {sel_yr}"

# Row 1: Urban vs Rural Share by Year (Stacked Bar) + Snapshot Donut
col1, col2 = st.columns(2)

with col1:
    urb_yr = run_query(f"""
        SELECT YEAR, URBAN, SUM({weight_expr}) AS val
        FROM census
        GROUP BY YEAR, URBAN
        ORDER BY YEAR, URBAN
    """)
    urb_yr["Area"] = urb_yr["URBAN"].map(URBAN_LABELS)
    urb_yr["Share (%)"] = urb_yr.groupby("YEAR")["val"].transform(lambda s: 100.0 * s / s.sum())
    urb_yr["Year"] = urb_yr["YEAR"].astype(str)
    fig1 = bar_chart(
        urb_yr, x="Year", y="Share (%)", color="Area",
        barmode="stack", color_discrete_map=URBAN_COLORS,
    )
    fig1.update_layout(xaxis_title="Census Year", yaxis_title="Share (%)")
    chart_box(fig1, f"Urban vs Rural Share (%) — {mode.split(' ')[0]}")

with col2:
    snap_urb = run_query(f"""
        SELECT URBAN, SUM({weight_expr}) / 1e6 AS val
        FROM census
        {yr_where}
        GROUP BY URBAN
    """)
    snap_urb["Area"] = snap_urb["URBAN"].map(URBAN_LABELS)
    fig2 = donut_chart(snap_urb, names="Area", values="val", color_discrete_map=URBAN_COLORS)
    chart_box(fig2, f"Urban vs Rural Split ({snap_label})")

# Row 2: Urban % by Province (Line) + Urban % by Gender (Grouped Bar)
col3, col4 = st.columns(2)

with col3:
    prov_urb = run_query(f"""
        SELECT YEAR, GEOLEV1,
               100.0 * SUM(CASE WHEN URBAN = 2 THEN {weight_expr} ELSE 0 END) / SUM({weight_expr}) AS urban_pct
        FROM census
        GROUP BY YEAR, GEOLEV1
        ORDER BY YEAR, GEOLEV1
    """)
    prov_urb["Province"] = prov_urb["GEOLEV1"].map(PROVINCE_LABELS)
    fig3 = line_chart(prov_urb, x="YEAR", y="urban_pct", color="Province")
    fig3.update_layout(xaxis_title="Census Year", xaxis_type="category", yaxis_title="Urban Share (%)")
    chart_box(fig3, "Urbanization Trend (%) by Province")

with col4:
    sex_urb = run_query(f"""
        SELECT YEAR, SEX,
               100.0 * SUM(CASE WHEN URBAN = 2 THEN {weight_expr} ELSE 0 END) / SUM({weight_expr}) AS urban_pct
        FROM census
        GROUP BY YEAR, SEX
        ORDER BY YEAR, SEX
    """)
    sex_urb["Sex"] = sex_urb["SEX"].map(SEX_LABELS)
    sex_urb["Year"] = sex_urb["YEAR"].astype(str)
    fig4 = bar_chart(sex_urb, x="Year", y="urban_pct", color="Sex")
    fig4.update_layout(xaxis_title="Census Year", yaxis_title="Urban Share (%)")
    chart_box(fig4, "Urban Share (%) by Gender")

# Row 3: Urban % by Age Group + Literacy Gap (Urban vs Rural)
col5, col6 = st.columns(2)

with col5:
    age_urb = run_query(f"""
        SELECT YEAR,
               CASE WHEN AGE < 15 THEN '0–14' WHEN AGE < 65 THEN '15–64' ELSE '65+' END AS age_band,
               100.0 * SUM(CASE WHEN URBAN = 2 THEN {weight_expr} ELSE 0 END) / SUM({weight_expr}) AS urban_pct
        FROM census
        WHERE AGE < 999
        GROUP BY YEAR, age_band
        ORDER BY YEAR, age_band
    """)
    age_urb["Year"] = age_urb["YEAR"].astype(str)
    fig5 = bar_chart(
        age_urb, x="age_band", y="urban_pct", color="Year",
        color_discrete_map={str(k): v for k, v in YEAR_COLORS.items()},
    )
    fig5.update_layout(xaxis_title="Age Group", yaxis_title="Urban Share (%)")
    chart_box(fig5, "Urban Share (%) by Age Group")

with col6:
    lit_urb = run_query("""
        SELECT YEAR, URBAN,
               100.0 * SUM(CASE WHEN LIT = 2 THEN PERWT ELSE 0 END)
                   / NULLIF(SUM(CASE WHEN LIT IN (1, 2) THEN PERWT ELSE 0 END), 0) AS lit_rate
        FROM census
        GROUP BY YEAR, URBAN
        ORDER BY YEAR, URBAN
    """)
    lit_urb["Area"] = lit_urb["URBAN"].map(URBAN_LABELS)
    fig6 = line_chart(lit_urb, x="YEAR", y="lit_rate", color="Area", color_discrete_map=URBAN_COLORS)
    fig6.update_layout(xaxis_title="Census Year", xaxis_type="category", yaxis_title="Literacy Rate (%)")
    chart_box(fig6, "Literacy Rate: Urban vs Rural (1973–1998)")

warning_banner(
    "<b>1973 Urban Oversample Note:</b> In 1973, urban areas were oversampled (~50% of raw sample rows). "
    "Using Weighted mode gives the true population urban share of <b>27.6%</b>."
)
