"""03. Urban–Rural — how cities and villages differ, and how fast each grew."""

import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from components.topbar import render_topbar
from components.cards import kpi_card, warning_banner, year_filter_note, section_header
from utils.db import run_query
from utils.filters import get_filter_clauses
from utils.labels import PROVINCE_LABELS, URBAN_LABELS, MARST_LABELS
from utils.sql import rate, LIT10, MAR15, ADULT25, MATRIC_PLUS
from ui.theme import PROV_COLORS, URBAN_COLORS, MARST_COLORS
from charts.common import bar_chart, heatmap_chart, stacked_share_bar, chart_box, W_HOUSEHOLD

render_topbar(
    title="Urban–Rural Dynamics",
    subtitle="Urbanization by province, and how urban and rural Pakistan differ in growth, education, family and households",
)
year_filter_note("snapshot", "youth literacy and marital status by area")

flt = get_filter_clauses(use_year=False, use_urban=False)
flt_snap = get_filter_clauses(use_year=True, snapshot=True, use_urban=False)
snap_lbl = flt_snap["snap_label"]

kpi_df = run_query(f"""
    SELECT YEAR,
           {rate("URBAN = 2", "TRUE")} AS urban_pct,
           SUM(CASE WHEN URBAN = 2 THEN PERWT ELSE 0 END) / 1e6 AS urban_m,
           SUM(CASE WHEN URBAN = 1 THEN PERWT ELSE 0 END) / 1e6 AS rural_m
    FROM census {flt['where']} GROUP BY YEAR ORDER BY YEAR
""")
if kpi_df.empty:
    st.warning("No data matches the current sidebar filters.")
    st.stop()

y73 = kpi_df.iloc[0]
y98 = kpi_df.iloc[-1]
y81 = kpi_df[kpi_df["YEAR"] == 1981].iloc[0] if 1981 in kpi_df["YEAR"].values else y98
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
    kpi_card("Urban Growth (73→98)", f"+{100*(y98['urban_m']-y73['urban_m'])/max(y73['urban_m'], 0.1):.0f}%", "Weighted population")

st.markdown("<br>", unsafe_allow_html=True)

# ── Row 1: province slope + growth rate urban vs rural ────────────────────────
section_header(1, "Urbanization", "Which provinces urbanized fastest; urban vs rural growth")
col1, col2 = st.columns(2)
with col1:
    slope = run_query(f"""
        SELECT GEOLEV1,
               {rate("URBAN = 2", "YEAR = 1973")} AS u73,
               {rate("URBAN = 2", "YEAR = 1998")} AS u98
        FROM census {flt['where']} GROUP BY GEOLEV1
    """)
    slope["Province"] = slope["GEOLEV1"].map(PROVINCE_LABELS)
    fig = go.Figure()
    for _, r in slope.iterrows():
        fig.add_trace(go.Scatter(
            x=["1973", "1998"], y=[r["u73"], r["u98"]], mode="lines+markers+text", name=r["Province"],
            text=[f"{r['u73']:.1f}%", f"{r['u98']:.1f}%"], textposition=["middle left", "middle right"],
            line=dict(color=PROV_COLORS.get(r["Province"], "#64748B"), width=3), marker=dict(size=9),
        ))
    fig.update_layout(xaxis_title="Census Year", xaxis_type="category", yaxis_title="Urban share (%)", height=380)
    slope["gain"] = slope["u98"] - slope["u73"]
    g = slope.sort_values("gain").iloc[-1]
    chart_box(fig, f"{g['Province']} urbanized fastest (+{g['gain']:.1f} points, 1973 → 1998)")

with col2:
    yrs = kpi_df.set_index("YEAR")
    rows = []
    for a, b in [(1973, 1981), (1981, 1998)]:
        if a in yrs.index and b in yrs.index:
            for area, col in [("Urban", "urban_m"), ("Rural", "rural_m")]:
                rows.append({"Period": f"{a}–{b}", "Area": area,
                             "Growth (% per year)": 100.0 * ((yrs.loc[b, col] / yrs.loc[a, col]) ** (1 / (b - a)) - 1)})
    gr = pd.DataFrame(rows)
    if not gr.empty:
        fig = bar_chart(gr, x="Period", y="Growth (% per year)", color="Area", barmode="group",
                        color_discrete_map=URBAN_COLORS, label="pa")
        fig.update_layout(xaxis_title="", yaxis_title="Average annual growth (%)", legend_title_text="")
        pv = gr.pivot(index="Period", columns="Area", values="Growth (% per year)")
        allfaster = bool((pv["Urban"] > pv["Rural"]).all()) if {"Urban", "Rural"} <= set(pv.columns) else False
        t = "Cities grew faster than villages in every intercensal period" if allfaster else "Urban vs rural population growth by period"
        chart_box(fig, t)

# ── Row 2: literacy urban vs rural over time + urban share by age ─────────────
section_header(2, "Literacy and age", "The urban–rural literacy gap; which ages live in cities")
col3, col4 = st.columns(2)
with col3:
    lit = run_query(f"""
        SELECT YEAR, URBAN, {rate("LIT = 2", LIT10)} AS lit_rate
        FROM census {flt['where']} GROUP BY YEAR, URBAN ORDER BY YEAR, URBAN
    """)
    lit["Year"] = lit["YEAR"].astype(str)
    u = lit[lit["URBAN"] == 2]
    r = lit[lit["URBAN"] == 1]
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=u["Year"], y=u["lit_rate"], mode="lines+markers+text", name="Urban",
                             text=[f"{v:.1f}%" for v in u["lit_rate"]], textposition="top center",
                             line=dict(color=URBAN_COLORS["Urban"], width=3)))
    fig.add_trace(go.Scatter(x=r["Year"], y=r["lit_rate"], mode="lines+markers+text", name="Rural",
                             text=[f"{v:.1f}%" for v in r["lit_rate"]], textposition="bottom center",
                             fill="tonexty", fillcolor="rgba(11, 93, 59, 0.10)",
                             line=dict(color=URBAN_COLORS["Rural"], width=3)))
    fig.update_layout(xaxis_title="Census Year", xaxis_type="category", yaxis_title="Literacy rate, age 10+ (%)", height=380)
    gap = (u["lit_rate"].values - r["lit_rate"].values) if len(u) == len(r) else [float("nan")]
    chart_box(fig, f"Urban–rural literacy gap stayed around {gap[-1]:.0f} points (shaded)")

with col4:
    hm = run_query(f"""
        SELECT YEAR,
               CASE WHEN AGE < 15 THEN '0–14' WHEN AGE < 25 THEN '15–24' WHEN AGE < 45 THEN '25–44'
                    WHEN AGE < 65 THEN '45–64' ELSE '65+' END AS age_group,
               {rate("URBAN = 2", "TRUE")} AS urban_pct
        FROM census WHERE AGE < 999 {flt['and']} GROUP BY YEAR, age_group
    """)
    hm["Year"] = hm["YEAR"].astype(str)
    fig = heatmap_chart(hm, x="Year", y="age_group", z="urban_pct", text_fmt=".0f")
    fig.update_layout(xaxis_title="Census Year", yaxis_title="Age group", coloraxis_colorbar_title="Urban %")
    pk = hm[hm["YEAR"] == hm["YEAR"].max()].sort_values("urban_pct").iloc[-1]
    chart_box(fig, f"Young adults ({pk['age_group']}) were the most urban age group ({pk['urban_pct']:.0f}% in {pk['Year']})")

# ── Row 3: sex ratio + female literacy by province ────────────────────────────
section_header(3, "Men, women and young people", "Male surplus in cities; youth literacy by area and sex")
col5, col6 = st.columns(2)
with col5:
    sr = run_query(f"""
        SELECT YEAR, URBAN,
               100.0 * SUM(CASE WHEN SEX = 1 THEN PERWT ELSE 0 END) / NULLIF(SUM(CASE WHEN SEX = 2 THEN PERWT ELSE 0 END), 0) AS sex_ratio
        FROM census {flt['where']} GROUP BY YEAR, URBAN
    """)
    sr["Area"] = sr["URBAN"].map(URBAN_LABELS)
    sr["Year"] = sr["YEAR"].astype(str)
    fig = bar_chart(sr, x="Year", y="sex_ratio", color="Area", barmode="group", color_discrete_map=URBAN_COLORS, label="int")
    fig.add_hline(y=100, line_dash="dot", line_color="#94A3B8")
    fig.update_layout(xaxis_title="Census Year", yaxis_title="Males per 100 females", legend_title_text="")
    pv = sr.pivot(index="Year", columns="Area", values="sex_ratio")
    if {"Urban", "Rural"} <= set(pv.columns):
        last = pv.iloc[-1]
        t = f"Cities had a larger male surplus than villages ({last['Urban']:.0f} vs {last['Rural']:.0f} in {pv.index[-1]}), reflecting male migration to cities"
    else:
        t = "Sex ratio by area"
    chart_box(fig, t)

with col6:
    yl = run_query(f"""
        SELECT URBAN, SEX, {rate("LIT = 2", "LIT IN (1, 2) AND AGE BETWEEN 15 AND 24")} AS lit
        FROM census {flt_snap['where']} GROUP BY URBAN, SEX
    """)
    yl["Area"] = yl["URBAN"].map(URBAN_LABELS)
    yl["Sex"] = yl["SEX"].map({1: "Male", 2: "Female"})
    fig = bar_chart(yl, x="Area", y="lit", color="Sex", barmode="group", label="pct0",
                    color_discrete_map={"Male": "#1F6F8B", "Female": "#E07A5F"})
    fig.update_layout(xaxis_title="", yaxis_title=f"Youth 15–24 literacy, {snap_lbl} (%)", legend_title_text="")
    rf = yl[(yl["Area"] == "Rural") & (yl["Sex"] == "Female")]["lit"]
    uf = yl[(yl["Area"] == "Urban") & (yl["Sex"] == "Female")]["lit"]
    t = f"Young women (15–24): {uf.iloc[0]:.0f}% literate in cities vs {rf.iloc[0]:.0f}% in villages ({snap_lbl})" if len(rf) and len(uf) else "Youth literacy by area and sex"
    chart_box(fig, t)

# ── Row 4: Matric+ over time + marital status by area ─────────────────────────
section_header(4, "Education and marriage", "Matric+ adults and marital status, cities vs villages")
col7, col8 = st.columns(2)
with col7:
    mt = run_query(f"""
        SELECT YEAR, URBAN, {rate(MATRIC_PLUS, ADULT25 + " AND EDUCPK > 0 AND EDUCPK < 999")} AS matric_pct
        FROM census {flt['where']} GROUP BY YEAR, URBAN
    """)
    mt["Area"] = mt["URBAN"].map(URBAN_LABELS)
    mt["Year"] = mt["YEAR"].astype(str)
    fig = bar_chart(mt, x="Year", y="matric_pct", color="Area", barmode="group", color_discrete_map=URBAN_COLORS, label="pct")
    fig.update_layout(xaxis_title="Census Year", yaxis_title="Adults 25+ with Matric or higher (%)", legend_title_text="")
    last = mt[mt["YEAR"] == mt["YEAR"].max()].set_index("Area")["matric_pct"]
    chart_box(fig, f"Urban adults were ~{last.get('Urban', 0) / max(last.get('Rural', 1), 0.1):.0f}× as likely to have Matric+ as rural adults")

with col8:
    mar = run_query(f"""
        SELECT URBAN, MARST, SUM(PERWT) AS pop FROM census WHERE {MAR15} {flt_snap['and']} GROUP BY URBAN, MARST
    """)
    mar["Area"] = mar["URBAN"].map(URBAN_LABELS)
    mar["Status"] = mar["MARST"].map(MARST_LABELS)
    fig = stacked_share_bar(mar, cat="Area", group="Status", value="pop", order=list(MARST_LABELS.values()),
                            color_discrete_map=MARST_COLORS, height=300)
    fig.update_layout(xaxis_title="Share of population 15+ (%)", yaxis_title="")
    nm = mar[mar["MARST"] == 1].set_index("Area")["pop"] / mar.groupby("Area")["pop"].sum() * 100
    chart_box(fig, f"More adults stayed unmarried in cities ({nm.get('Urban', 0):.0f}%) than in villages ({nm.get('Rural', 0):.0f}%), {snap_lbl}")

# ── Row 5: urban population by province + household size ──────────────────────
section_header(5, "Urban population and households", "Urban population by province; household size by area")
col9, col10 = st.columns(2)
with col9:
    up = run_query(f"""
        SELECT YEAR, GEOLEV1, SUM(PERWT) / 1e6 AS urban_m FROM census
        WHERE URBAN = 2 {flt['and']} GROUP BY YEAR, GEOLEV1
    """)
    up["Province"] = up["GEOLEV1"].map(PROVINCE_LABELS)
    up["Year"] = up["YEAR"].astype(str)
    fig = bar_chart(up, x="Year", y="urban_m", color="Province", barmode="stack", color_discrete_map=PROV_COLORS, label="M")
    fig.update_layout(xaxis_title="Census Year", yaxis_title="Urban population (Millions)", legend_title_text="")
    tops = up[up["YEAR"] == up["YEAR"].max()].sort_values("urban_m").iloc[-1]
    chart_box(fig, f"{tops['Province']} held the largest urban population ({tops['urban_m']:.1f}M in {tops['Year']})")

with col10:
    hs = run_query(f"""
        SELECT YEAR, URBAN,
               SUM(PERWT) / NULLIF(SUM(CASE WHEN PERNUM = 1 THEN HHWT ELSE 0 END), 0) AS hh_size
        FROM census WHERE YEAR IN (1973, 1998) AND HHWT > 0 {flt['and']} GROUP BY YEAR, URBAN
    """)
    hs["Area"] = hs["URBAN"].map(URBAN_LABELS)
    hs["Year"] = hs["YEAR"].astype(str)
    fig = bar_chart(hs, x="Year", y="hh_size", color="Area", barmode="group", color_discrete_map=URBAN_COLORS, label="num")
    fig.update_layout(xaxis_title="Census Year (1981 has no household data)", yaxis_title="Persons per household", legend_title_text="")
    pv = hs.pivot(index="Year", columns="Area", values="hh_size")
    if {"Urban", "Rural"} <= set(pv.columns) and len(pv) >= 1:
        t = f"Households grew in both areas; urban homes averaged {pv['Urban'].iloc[-1]:.1f} people vs {pv['Rural'].iloc[-1]:.1f} rural in {pv.index[-1]}"
    else:
        t = "Mean household size by area"
    chart_box(fig, t, note=W_HOUSEHOLD)

warning_banner(
    "<b>1973 Urban Oversample Note:</b> In 1973, urban areas were oversampled (~50% of raw sample rows). "
    "All figures above are weighted (PERWT / HHWT), giving the true urban share of <b>27.6%</b> in 1973. "
    "This page ignores the sidebar 'Area' filter because it compares urban and rural directly."
)
