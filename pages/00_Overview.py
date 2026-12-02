"""00. Overview — Complete story of Pakistan Census (1973, 1981, 1998) in 10 seconds."""

import streamlit as st
import pandas as pd
import plotly.express as px
from components.topbar import render_topbar
from components.cards import kpi_card, caveat_banner
from utils.db import run_query
from utils.labels import PROVINCE_LABELS, URBAN_LABELS
from ui.theme import URBAN_COLORS, YEAR_COLORS
from charts.common import bar_chart, line_chart, donut_chart, area_chart, chart_box

render_topbar()

# 1. KPI Summary Query
kpi_df = run_query("""
    SELECT
        YEAR,
        COUNT(*) AS sample_rows,
        SUM(PERWT) AS weighted_pop,
        100.0 * SUM(CASE WHEN URBAN = 2 THEN PERWT ELSE 0 END) / SUM(PERWT) AS urban_pct,
        100.0 * SUM(CASE WHEN SEX = 1 THEN PERWT ELSE 0 END) / SUM(PERWT) AS male_pct,
        100.0 * SUM(CASE WHEN LIT = 2 THEN PERWT ELSE 0 END)
            / NULLIF(SUM(CASE WHEN LIT IN (1, 2) THEN PERWT ELSE 0 END), 0) AS lit_pct,
        SUM(CASE WHEN AGE < 999 THEN AGE * PERWT ELSE 0 END)
            / NULLIF(SUM(CASE WHEN AGE < 999 THEN PERWT ELSE 0 END), 0) AS mean_age
    FROM census
    GROUP BY YEAR
    ORDER BY YEAR
""")

y73 = kpi_df[kpi_df["YEAR"] == 1973].iloc[0]
y81 = kpi_df[kpi_df["YEAR"] == 1981].iloc[0]
y98 = kpi_df[kpi_df["YEAR"] == 1998].iloc[0]
growth_pct = 100.0 * (y98["weighted_pop"] - y73["weighted_pop"]) / y73["weighted_pop"]

c1, c2, c3, c4, c5 = st.columns(5)
with c1:
    kpi_card("Population (73 → 98)", f"{y73['weighted_pop']/1e6:.1f}M → {y98['weighted_pop']/1e6:.1f}M", f"1981: {y81['weighted_pop']/1e6:.1f}M · +{growth_pct:.0f}% growth")
with c2:
    kpi_card("Urban Share (73 → 98)", f"{y73['urban_pct']:.1f}% → {y98['urban_pct']:.1f}%", f"1981: {y81['urban_pct']:.1f}% · Weighted")
with c3:
    kpi_card("Male Share (73 → 98)", f"{y73['male_pct']:.1f}% → {y98['male_pct']:.1f}%", f"1981: {y81['male_pct']:.1f}%")
with c4:
    kpi_card("Literacy (73 → 98)", f"{y73['lit_pct']:.1f}% → {y98['lit_pct']:.1f}%", f"1981: {y81['lit_pct']:.1f}% · Age 5+ universe")
with c5:
    kpi_card("Mean Age (73 → 98)", f"{y73['mean_age']:.1f} → {y98['mean_age']:.1f} yrs", f"1981: {y81['mean_age']:.1f} yrs")

st.markdown("<br>", unsafe_allow_html=True)

sel_year = st.radio(
    "Filter Snapshot Charts by Census Year",
    ["All Years", 1998, 1981, 1973],
    horizontal=True,
)
snap_where = "" if sel_year == "All Years" else f"WHERE YEAR = {sel_year}"
snap_label = "All Years (1973–1998)" if sel_year == "All Years" else str(sel_year)

# 2. Population Trend + Year x Province
col_left, col_right = st.columns(2)

with col_left:
    trend_df = kpi_df.sort_values("YEAR").copy()
    trend_df["Pop (Millions)"] = trend_df["weighted_pop"] / 1e6
    trend_df["Year"] = trend_df["YEAR"].astype(str)
    pct_chg = trend_df["Pop (Millions)"].pct_change() * 100.0
    trend_df["Label"] = [
        f"{p:.1f}M" if pd.isna(g) else f"{p:.1f}M (+{g:.1f}%)"
        for p, g in zip(trend_df["Pop (Millions)"], pct_chg)
    ]
    fig_trend = px.bar(
        trend_df,
        x="Year",
        y="Pop (Millions)",
        color="Year",
        text="Label",
        color_discrete_map={str(k): v for k, v in YEAR_COLORS.items()},
        height=380,
    )
    fig_trend.update_traces(textposition="outside")
    fig_trend.update_layout(
        showlegend=False,
        xaxis_title="Census Year",
        xaxis_type="category",
        yaxis_title="Population (Millions)",
        yaxis_range=[0, trend_df["Pop (Millions)"].max() * 1.18],
    )
    chart_box(fig_trend, "Population Growth Trajectory (1973–1998)")

with col_right:
    prov_df = run_query("""
        SELECT YEAR, GEOLEV1, SUM(PERWT) / 1e6 AS pop_m
        FROM census
        GROUP BY YEAR, GEOLEV1
        ORDER BY YEAR, GEOLEV1
    """)
    prov_df["Province"] = prov_df["GEOLEV1"].map(PROVINCE_LABELS)
    prov_df["Year"] = prov_df["YEAR"].astype(str)
    fig_prov = bar_chart(
        prov_df,
        x="Year",
        y="pop_m",
        color="Province",
        title="Population by Province & Year (Millions)",
        barmode="stack",
    )
    chart_box(fig_prov, "Population by Province & Year (Millions)")

# 3. Urban vs Rural + Age-Sex Pyramid
col_u, col_p = st.columns(2)

with col_u:
    urb_df = run_query(f"""
        SELECT URBAN, SUM(PERWT) / 1e6 AS pop_m
        FROM census
        {snap_where}
        GROUP BY URBAN
    """)
    urb_df["Area"] = urb_df["URBAN"].map(URBAN_LABELS)
    fig_urb = donut_chart(urb_df, names="Area", values="pop_m", color_discrete_map=URBAN_COLORS)
    chart_box(fig_urb, f"Urban vs Rural Share ({snap_label})")

with col_p:
    age_where = "WHERE AGE < 999" if sel_year == "All Years" else f"WHERE YEAR = {sel_year} AND AGE < 999"
    age_sex_df = run_query(f"""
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
            END AS sort_order,
            CASE WHEN SEX = 1 THEN 'Male' ELSE 'Female' END AS Sex,
            SUM(PERWT) / 1e6 AS pop_m
        FROM census
        {age_where}
        GROUP BY age_group, sort_order, Sex
        ORDER BY sort_order, Sex
    """)
    fig_age = bar_chart(
        age_sex_df,
        x="age_group",
        y="pop_m",
        color="Sex",
        title="",
        barmode="group",
        color_discrete_map={"Male": "#01411C", "Female": "#10B981"},
    )
    fig_age.update_layout(xaxis_title="Age Group", yaxis_title="Population (Millions)")
    chart_box(fig_age, f"Population by Age Group & Gender ({snap_label})")

# 4. Literacy Trend & Province Share
col_l, col_s = st.columns(2)

with col_l:
    lit_trend = run_query("""
        SELECT YEAR,
               CASE WHEN SEX = 1 THEN 'Male' ELSE 'Female' END AS Sex,
               100.0 * SUM(CASE WHEN LIT = 2 THEN PERWT ELSE 0 END)
                   / NULLIF(SUM(CASE WHEN LIT IN (1, 2) THEN PERWT ELSE 0 END), 0) AS lit_rate
        FROM census
        GROUP BY YEAR, Sex
        ORDER BY YEAR, Sex
    """)
    fig_lit = line_chart(
        lit_trend,
        x="YEAR",
        y="lit_rate",
        color="Sex",
        title="",
        color_discrete_map={"Male": "#01411C", "Female": "#10B981"},
    )
    fig_lit.update_layout(xaxis_title="Census Year", yaxis_title="Literacy Rate (%)")
    chart_box(fig_lit, "Literacy Rate Trend by Gender (1973–1998)")

with col_s:
    p98 = prov_df[prov_df["YEAR"] == 1998].copy()
    fig_tree = px.treemap(
        p98,
        path=["Province"],
        values="pop_m",
        color="pop_m",
        color_continuous_scale="Greens",
    )
    fig_tree.update_traces(textinfo="label+percent root")
    chart_box(fig_tree, "Province Population Share (1998 Treemap)")

# 5. Age Bands & Sex Ratio
col_b, col_sr = st.columns(2)

with col_b:
    band_df = run_query("""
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
    band_df["Share (%)"] = band_df.groupby("YEAR")["pop"].transform(lambda s: 100.0 * s / s.sum())
    band_df["Year"] = band_df["YEAR"].astype(str)
    fig_band = bar_chart(band_df, x="Year", y="Share (%)", color="band", title="", barmode="stack")
    fig_band.update_layout(yaxis_title="Share (%)")
    chart_box(fig_band, "Age Structure: Children vs Working Age vs Seniors")

with col_sr:
    sr_df = run_query("""
        SELECT YEAR, GEOLEV1,
               100.0 * SUM(CASE WHEN SEX = 1 THEN PERWT ELSE 0 END)
                   / NULLIF(SUM(CASE WHEN SEX = 2 THEN PERWT ELSE 0 END), 0) AS sex_ratio
        FROM census
        GROUP BY YEAR, GEOLEV1
        ORDER BY YEAR, GEOLEV1
    """)
    sr_df["Province"] = sr_df["GEOLEV1"].map(PROVINCE_LABELS)
    sr_df["Year"] = sr_df["YEAR"].astype(str)
    fig_sr = bar_chart(
        sr_df,
        x="Province",
        y="sex_ratio",
        color="Year",
        title="",
        color_discrete_map={str(k): v for k, v in YEAR_COLORS.items()},
    )
    fig_sr.update_layout(xaxis_title="", yaxis_title="Males per 100 Females")
    chart_box(fig_sr, "Gender Balance: Males per 100 Females")

# 6. Marital Status & Mean Age by Province
col_m, col_ma = st.columns(2)

with col_m:
    mar_df = run_query("""
        SELECT YEAR,
               CASE MARST
                   WHEN 1 THEN 'Never Married'
                   WHEN 2 THEN 'Married'
                   WHEN 3 THEN 'Separated / Divorced'
                   WHEN 4 THEN 'Widowed'
               END AS status,
               SUM(PERWT) AS pop
        FROM census
        WHERE MARST IN (1, 2, 3, 4)
        GROUP BY YEAR, status
        ORDER BY YEAR, status
    """)
    mar_df["Share (%)"] = mar_df.groupby("YEAR")["pop"].transform(lambda s: 100.0 * s / s.sum())
    mar_df["Year"] = mar_df["YEAR"].astype(str)
    fig_mar = bar_chart(mar_df, x="Year", y="Share (%)", color="status", title="", barmode="stack")
    fig_mar.update_layout(yaxis_title="Share (%)")
    chart_box(fig_mar, "Marital Status Composition (1973–1998)")

with col_ma:
    ma_df = run_query("""
        SELECT YEAR, GEOLEV1, SUM(AGE * PERWT) / SUM(PERWT) AS mean_age
        FROM census
        WHERE AGE < 999
        GROUP BY YEAR, GEOLEV1
        ORDER BY YEAR, GEOLEV1
    """)
    ma_df["Province"] = ma_df["GEOLEV1"].map(PROVINCE_LABELS)
    ma_df["Year"] = ma_df["YEAR"].astype(str)
    fig_ma = bar_chart(
        ma_df,
        x="Province",
        y="mean_age",
        color="Year",
        title="",
        color_discrete_map={str(k): v for k, v in YEAR_COLORS.items()},
    )
    fig_ma.update_layout(xaxis_title="", yaxis_title="Mean Age (Years)")
    chart_box(fig_ma, "Average Age by Province (1973–1998)")

# 4. Coverage Strip & Sample vs Weighted Table
caveat_banner(
    "<b>Coverage & Data Notes:</b> FATA, Gilgit-Baltistan & AJK are not in this IPUMS extract. "
    "Islamabad is merged with Punjab (<code>GEOLEV1 = 586003</code>). "
    "Housing variables exist <b>only in 1998</b>; Labour/Work variables exist <b>only in 1973</b>; "
    "1981 has no household structure (<code>PERNUM = 1</code>)."
)

st.subheader("Sample Size vs Weighted Population")
tbl = kpi_df[["YEAR", "sample_rows", "weighted_pop", "urban_pct", "lit_pct"]].copy()
tbl.columns = ["Census Year", "Sample Rows", "Weighted Population", "Urban (%)", "Literacy (%)"]
tbl["Sample Rows"] = tbl["Sample Rows"].map("{:,.0f}".format)
tbl["Weighted Population"] = tbl["Weighted Population"].map("{:,.0f}".format)
tbl["Urban (%)"] = tbl["Urban (%)"].map("{:.1f}%".format)
tbl["Literacy (%)"] = tbl["Literacy (%)"].map("{:.1f}%".format)
st.dataframe(tbl, use_container_width=True, hide_index=True)
