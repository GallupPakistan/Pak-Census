"""06. Household & Family — 1973 & 1998 only (1981 has no household structure)."""

import streamlit as st
from components.topbar import render_topbar
from components.cards import kpi_card, warning_banner
from utils.db import run_query
from utils.labels import PROVINCE_LABELS, RELATE_LABELS, RESIDENT_LABELS, SEX_LABELS, URBAN_LABELS
from ui.theme import SEX_COLORS, URBAN_COLORS, YEAR_COLORS
from charts.common import bar_chart, donut_chart, chart_box

render_topbar(
    title="Household & Family Structure",
    subtitle="Household size, relation to head, and residential status (1973 & 1998 only)",
)

warning_banner(
    "<b>1981 Not Available:</b> In 1981, each person is recorded individually without household grouping, so household size and family structure "
    "are shown for <b>1973 and 1998 only</b>."
)

# 1. KPI Cards
kpi_df = run_query("""
    SELECT
        YEAR,
        COUNT(*) * 1.0 / COUNT(DISTINCT SERIAL) AS mean_hh,
        100.0 * SUM(CASE WHEN RELATE = 1 AND SEX = 2 THEN PERWT ELSE 0 END)
            / NULLIF(SUM(CASE WHEN RELATE = 1 THEN PERWT ELSE 0 END), 0) AS fem_head_pct,
        100.0 * SUM(CASE WHEN RELATE = 3 THEN PERWT ELSE 0 END) / SUM(PERWT) AS child_pct
    FROM census
    WHERE YEAR IN (1973, 1998)
    GROUP BY YEAR
    ORDER BY YEAR
""")

y73 = kpi_df[kpi_df["YEAR"] == 1973].iloc[0]
y98 = kpi_df[kpi_df["YEAR"] == 1998].iloc[0]

c1, c2, c3, c4, c5 = st.columns(5)
with c1:
    kpi_card("Mean HH Size (73→98)", f"{y73['mean_hh']:.1f} → {y98['mean_hh']:.1f}", "Persons per household")
with c2:
    kpi_card("Female Heads (73→98)", f"{y73['fem_head_pct']:.1f}% → {y98['fem_head_pct']:.1f}%", "Of all household heads")
with c3:
    kpi_card("Children Share (73→98)", f"{y73['child_pct']:.1f}% → {y98['child_pct']:.1f}%", "Relation: Child of head")
with c4:
    kpi_card("1998 Mean HH Size", f"{y98['mean_hh']:.1f} persons", "Across all 4 provinces")
with c5:
    kpi_card("Years Available", "1973 & 1998", "1981 excluded")

st.markdown("<br>", unsafe_allow_html=True)

sel_yr = st.radio("Filter Snapshot Charts by Census Year", ["1973 & 1998", 1998, 1973], horizontal=True)
snap_label = "1973 & 1998" if sel_yr == "1973 & 1998" else str(sel_yr)
yr_filter = "YEAR IN (1973, 1998)" if sel_yr == "1973 & 1998" else f"YEAR = {sel_yr}"

# Row 1: Mean Household Size by Province + Relation to Head
col1, col2 = st.columns(2)

with col1:
    hh_df = run_query("""
        SELECT YEAR, GEOLEV1,
               COUNT(*) * 1.0 / COUNT(DISTINCT SERIAL) AS mean_hh_size
        FROM census
        WHERE YEAR IN (1973, 1998)
        GROUP BY YEAR, GEOLEV1
        ORDER BY YEAR, GEOLEV1
    """)
    hh_df["Province"] = hh_df["GEOLEV1"].map(PROVINCE_LABELS)
    hh_df["Year"] = hh_df["YEAR"].astype(str)
    fig1 = bar_chart(
        hh_df, x="Province", y="mean_hh_size", color="Year",
        color_discrete_map={str(k): v for k, v in YEAR_COLORS.items()},
    )
    fig1.update_layout(xaxis_title="", yaxis_title="Persons per Household")
    chart_box(fig1, "Mean Household Size by Province (1973 vs 1998)")

with col2:
    rel_df = run_query("""
        SELECT YEAR, RELATE, SUM(PERWT) AS pop
        FROM census
        WHERE YEAR IN (1973, 1998) AND RELATE IN (1, 2, 3, 4, 5)
        GROUP BY YEAR, RELATE
        ORDER BY YEAR, RELATE
    """)
    rel_df["Relation"] = rel_df["RELATE"].map(RELATE_LABELS)
    rel_df["Share (%)"] = rel_df.groupby("YEAR")["pop"].transform(lambda s: 100.0 * s / s.sum())
    rel_df["Year"] = rel_df["YEAR"].astype(str)
    fig2 = bar_chart(rel_df, x="Year", y="Share (%)", color="Relation", barmode="stack")
    fig2.update_layout(xaxis_title="Census Year", yaxis_title="Share (%)")
    chart_box(fig2, "Relation to Household Head (1973 vs 1998)")

# Row 2: Mean HH Size Urban vs Rural + Household Heads by Gender
col3, col4 = st.columns(2)

with col3:
    hh_urb = run_query("""
        SELECT YEAR, URBAN, COUNT(*) * 1.0 / COUNT(DISTINCT SERIAL) AS mean_hh_size
        FROM census
        WHERE YEAR IN (1973, 1998)
        GROUP BY YEAR, URBAN
        ORDER BY YEAR, URBAN
    """)
    hh_urb["Area"] = hh_urb["URBAN"].map(URBAN_LABELS)
    hh_urb["Year"] = hh_urb["YEAR"].astype(str)
    fig3 = bar_chart(hh_urb, x="Year", y="mean_hh_size", color="Area", color_discrete_map=URBAN_COLORS)
    fig3.update_layout(xaxis_title="Census Year", yaxis_title="Persons per Household")
    chart_box(fig3, "Mean Household Size: Urban vs Rural")

with col4:
    head_sex = run_query(f"""
        SELECT SEX, SUM(PERWT) / 1e6 AS pop_m
        FROM census
        WHERE {yr_filter} AND RELATE = 1
        GROUP BY SEX
    """)
    head_sex["Sex"] = head_sex["SEX"].map(SEX_LABELS)
    fig4 = donut_chart(head_sex, names="Sex", values="pop_m", color_discrete_map=SEX_COLORS)
    chart_box(fig4, f"Household Heads by Gender ({snap_label})")

# Row 3: 1998 Residential Status + Relation Split Donut
col5, col6 = st.columns(2)

with col5:
    res_df = run_query("""
        SELECT RESIDENT, SUM(PERWT) / 1e6 AS pop_m
        FROM census
        WHERE YEAR = 1998 AND RESIDENT IN (1, 2, 3)
        GROUP BY RESIDENT
        ORDER BY RESIDENT
    """)
    res_df["Status"] = res_df["RESIDENT"].map(RESIDENT_LABELS)
    fig5 = bar_chart(res_df, x="Status", y="pop_m")
    fig5.update_layout(showlegend=False, xaxis_title="", yaxis_title="Population (Millions)")
    chart_box(fig5, "1998 Residential Status (Millions)")

with col6:
    rel_snap = run_query(f"""
        SELECT RELATE, SUM(PERWT) / 1e6 AS pop_m
        FROM census
        WHERE {yr_filter} AND RELATE IN (1, 2, 3, 4, 5)
        GROUP BY RELATE
    """)
    rel_snap["Relation"] = rel_snap["RELATE"].map(RELATE_LABELS)
    fig6 = donut_chart(rel_snap, names="Relation", values="pop_m")
    chart_box(fig6, f"Household Composition ({snap_label})")
