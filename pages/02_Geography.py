"""02. Geography — Province & Division (GEOLEV2) population, urbanization, and growth."""

import streamlit as st
import plotly.express as px
from components.topbar import render_topbar
from components.cards import kpi_card, caveat_banner
from utils.db import run_query
from utils.labels import PROVINCE_LABELS, DIVISION_LABELS
from ui.theme import YEAR_COLORS
from charts.common import bar_chart, line_chart, chart_box

render_topbar(
    title="Geography: Provinces & Divisions",
    subtitle="Weighted population, urban share, and 1981→1998 growth across 4 provinces and 12 harmonized divisions",
)

# 1. KPI Cards
kpi_df = run_query("""
    SELECT
        GEOLEV1,
        SUM(CASE WHEN YEAR = 1973 THEN PERWT ELSE 0 END) / 1e6 AS p73,
        SUM(CASE WHEN YEAR = 1981 THEN PERWT ELSE 0 END) / 1e6 AS p81,
        SUM(CASE WHEN YEAR = 1998 THEN PERWT ELSE 0 END) / 1e6 AS p98,
        100.0 * SUM(CASE WHEN YEAR = 1998 AND URBAN = 2 THEN PERWT ELSE 0 END)
            / NULLIF(SUM(CASE WHEN YEAR = 1998 THEN PERWT ELSE 0 END), 0) AS urb98
    FROM census
    GROUP BY GEOLEV1
    ORDER BY p98 DESC
""")
kpi_df["Province"] = kpi_df["GEOLEV1"].map(PROVINCE_LABELS)
top_prov = kpi_df.iloc[0]
urb_prov = kpi_df.sort_values("urb98", ascending=False).iloc[0]

c1, c2, c3, c4, c5 = st.columns(5)
with c1:
    kpi_card("Largest Province", top_prov["Province"].split(" ")[0], f"1998: {top_prov['p98']:.1f}M (73: {top_prov['p73']:.1f}M)")
with c2:
    kpi_card("Most Urbanized (1998)", urb_prov["Province"], f"{urb_prov['urb98']:.1f}% Urban")
with c3:
    kpi_card("Provinces Covered", "4 Provinces", "Islamabad merged in Punjab")
with c4:
    kpi_card("Divisions Covered", "12 Divisions", "Harmonized 1973–1998")
with c5:
    kpi_card("Largest Division (98)", "Lahore / Gujr. / Multan", "Central & South Punjab")

st.markdown("<br>", unsafe_allow_html=True)

# Global Year Selector
sel_yr = st.radio(
    "Filter Snapshot Charts by Census Year",
    ["All Years", 1998, 1981, 1973],
    horizontal=True,
)
snap_label = "All Years (1973–1998)" if sel_yr == "All Years" else str(sel_yr)
yr_where = "" if sel_yr == "All Years" else f"WHERE YEAR = {sel_yr}"

# Queries
prov_df = run_query("""
    SELECT YEAR, GEOLEV1, SUM(PERWT) / 1e6 AS pop_m,
           100.0 * SUM(CASE WHEN URBAN = 2 THEN PERWT ELSE 0 END) / SUM(PERWT) AS urban_pct,
           100.0 * SUM(CASE WHEN LIT = 2 THEN PERWT ELSE 0 END)
               / NULLIF(SUM(CASE WHEN LIT IN (1, 2) THEN PERWT ELSE 0 END), 0) AS lit_pct
    FROM census
    GROUP BY YEAR, GEOLEV1
    ORDER BY YEAR, pop_m DESC
""")
prov_df["Province"] = prov_df["GEOLEV1"].map(PROVINCE_LABELS)
prov_df["Year"] = prov_df["YEAR"].astype(str)

snap_prov = run_query(f"""
    SELECT GEOLEV1, SUM(PERWT) / 1e6 AS pop_m
    FROM census
    {yr_where}
    GROUP BY GEOLEV1
""")
snap_prov["Province"] = snap_prov["GEOLEV1"].map(PROVINCE_LABELS)

div_df = run_query(f"""
    SELECT GEOLEV1, GEOLEV2, SUM(PERWT) / 1e6 AS pop_m,
           100.0 * SUM(CASE WHEN URBAN = 2 THEN PERWT ELSE 0 END) / SUM(PERWT) AS urban_pct
    FROM census
    {yr_where}
    GROUP BY GEOLEV1, GEOLEV2
    ORDER BY pop_m ASC
""")
div_df["Province"] = div_df["GEOLEV1"].map(PROVINCE_LABELS)
div_df["Division"] = div_df["GEOLEV2"].map(DIVISION_LABELS)

# Row 1: Province Bar + Province Treemap
col1, col2 = st.columns(2)

with col1:
    fig1 = bar_chart(
        prov_df, x="Province", y="pop_m", color="Year",
        color_discrete_map={str(k): v for k, v in YEAR_COLORS.items()},
    )
    fig1.update_layout(xaxis_title="", yaxis_title="Population (Millions)")
    chart_box(fig1, "Weighted Population by Province & Year")

with col2:
    fig2 = px.treemap(
        snap_prov,
        path=["Province"],
        values="pop_m",
        color="pop_m",
        color_continuous_scale="Greens",
    )
    fig2.update_traces(textinfo="label+percent root")
    chart_box(fig2, f"Province Population Share ({snap_label})")

# Row 2: Division Population + Urbanization Trend by Province
col3, col4 = st.columns(2)

with col3:
    fig3 = bar_chart(
        div_df, x="pop_m", y="Division", color="Province",
        orientation="h", height=460,
    )
    fig3.update_layout(xaxis_title="Population (Millions)", yaxis_title="")
    chart_box(fig3, f"Population by Division ({snap_label})")

with col4:
    fig4 = line_chart(
        prov_df, x="YEAR", y="urban_pct", color="Province", height=460,
    )
    fig4.update_layout(xaxis_title="Census Year", xaxis_type="category", yaxis_title="Urban Share (%)")
    chart_box(fig4, "Urbanization Trend (%) by Province (1973–1998)")

# Row 3: Division Urban % + Province Literacy %
col5, col6 = st.columns(2)

with col5:
    div_urb = div_df.sort_values("urban_pct", ascending=True)
    fig5 = bar_chart(
        div_urb, x="urban_pct", y="Division", color="Province",
        orientation="h", height=460,
    )
    fig5.update_layout(xaxis_title="Urban Share (%)", yaxis_title="")
    chart_box(fig5, f"Urbanization Rate (%) by Division ({snap_label})")

with col6:
    fig6 = bar_chart(
        prov_df, x="Province", y="lit_pct", color="Year", height=460,
        color_discrete_map={str(k): v for k, v in YEAR_COLORS.items()},
    )
    fig6.update_layout(xaxis_title="", yaxis_title="Literacy Rate (%)")
    chart_box(fig6, "Literacy Rate (%) by Province & Year")

# Division Ranking & Growth Table
st.subheader("Division Ranking & Growth (1981 → 1998)")
rank_df = run_query("""
    SELECT
        GEOLEV2,
        SUM(CASE WHEN YEAR = 1981 THEN PERWT ELSE 0 END) / 1e6 AS pop_1981,
        SUM(CASE WHEN YEAR = 1998 THEN PERWT ELSE 0 END) / 1e6 AS pop_1998,
        100.0 * SUM(CASE WHEN YEAR = 1998 AND URBAN = 2 THEN PERWT ELSE 0 END)
            / NULLIF(SUM(CASE WHEN YEAR = 1998 THEN PERWT ELSE 0 END), 0) AS urban_1998
    FROM census
    GROUP BY GEOLEV2
    ORDER BY pop_1998 DESC
""")
rank_df["Division"] = rank_df["GEOLEV2"].map(DIVISION_LABELS)
rank_df["Growth (%)"] = 100.0 * (rank_df["pop_1998"] - rank_df["pop_1981"]) / rank_df["pop_1981"]
show_rank = rank_df[["Division", "pop_1981", "pop_1998", "Growth (%)", "urban_1998"]].copy()
show_rank.columns = ["Division", "1981 Pop (M)", "1998 Pop (M)", "Growth 81→98 (%)", "1998 Urban (%)"]
st.dataframe(
    show_rank.style.format(
        {"1981 Pop (M)": "{:.2f}", "1998 Pop (M)": "{:.2f}", "Growth 81→98 (%)": "{:.1f}%", "1998 Urban (%)": "{:.1f}%"}
    ),
    use_container_width=True,
    hide_index=True,
)

caveat_banner(
    "<b>Geographic Coverage:</b> FATA, Gilgit-Baltistan, and AJK are excluded from this IPUMS extract. "
    "Islamabad is merged into Punjab (<code>GEOLEV1 = 586003</code>)."
)
