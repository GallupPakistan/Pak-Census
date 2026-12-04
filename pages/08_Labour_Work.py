"""08. Labour & Work — 1973 Snapshot (the only census with work variables)."""

import streamlit as st
import pandas as pd
import plotly.express as px
from components.topbar import render_topbar
from components.cards import kpi_card, caveat_banner, year_filter_note, section_header
from utils.db import run_query
from utils.filters import get_filter_clauses
from utils.labels import SEX_LABELS, EMPSTAT_LABELS, CLASSWK_LABELS, OCCISCO_LABELS, INDGEN_LABELS, PROVINCE_LABELS, URBAN_LABELS
from utils.sql import rate
from ui.theme import SEX_COLORS, URBAN_COLORS
from charts.common import bar_chart, line_chart, stacked_share_bar, chart_box

render_topbar(
    title="Labour & Work (1973)",
    subtitle="1973 Snapshot: labour force participation, employment, occupations, industries and hours",
)
year_filter_note("fixed", "work questions were asked only in the 1973 census, so every chart shows 1973.")
caveat_banner("<b>1973 Snapshot:</b> Employment, occupation, industry and hours were collected only in the 1973 census.")

flt = get_filter_clauses(allowed_years=[1973], use_year=False)
B = f"WHERE YEAR = 1973 {flt['and']}"
LF = "LABFORCE IN (1, 2)"
EMP = "EMPSTAT IN (1, 2)"

kpi_df = run_query(f"""
    SELECT {rate("LABFORCE = 2", LF + " AND SEX = 1")} AS lfpr_m,
           {rate("LABFORCE = 2", LF + " AND SEX = 2")} AS lfpr_f,
           {rate("EMPSTAT = 2", EMP)} AS unemp_pct,
           SUM(CASE WHEN HRSWORK1 < 999 THEN HRSWORK1 * PERWT ELSE 0 END) / NULLIF(SUM(CASE WHEN HRSWORK1 < 999 THEN PERWT ELSE 0 END), 0) AS mean_hrs,
           {rate("INDGEN = 10", "INDGEN > 0 AND INDGEN < 998")} AS agri_pct
    FROM census {B}
""")
if kpi_df.empty or pd.isna(kpi_df.iloc[0]["lfpr_m"]):
    st.warning("No data matches the current sidebar filters.")
    st.stop()
k = kpi_df.iloc[0]

c1, c2, c3, c4, c5 = st.columns(5)
with c1:
    kpi_card("Male LFPR (15+)", f"{k['lfpr_m']:.1f}%", "In labour force, 1973")
with c2:
    kpi_card("Female LFPR (15+)", f"{k['lfpr_f']:.1f}%", "In labour force, 1973")
with c3:
    kpi_card("Unemployment Rate", f"{k['unemp_pct']:.1f}%", "Of labour force aged 10+")
with c4:
    kpi_card("Mean Weekly Hours", f"{k['mean_hrs']:.1f} hrs", "Workers reporting hours")
with c5:
    kpi_card("Agriculture Share", f"{k['agri_pct']:.1f}%", "Of workers with known industry")

st.markdown("<br>", unsafe_allow_html=True)

# ── Row 1: employment status by sex + class of worker by sex ─────────────────
section_header(1, "Who works", "Employment status and type of work, men vs women")
col1, col2 = st.columns(2)
with col1:
    emp = run_query(f"SELECT SEX, EMPSTAT, SUM(PERWT) AS pop FROM census {B} AND EMPSTAT IN (1, 2, 3) GROUP BY SEX, EMPSTAT")
    emp["Sex"] = emp["SEX"].map(SEX_LABELS)
    emp["Status"] = emp["EMPSTAT"].map(EMPSTAT_LABELS)
    fig = stacked_share_bar(emp, cat="Sex", group="Status", value="pop", order=["Employed", "Unemployed", "Inactive"],
                            color_discrete_map={"Employed": "#0B5D3B", "Unemployed": "#E07A5F", "Inactive": "#CBD5E1"}, height=300)
    fig.update_layout(xaxis_title="Share of population aged 10+ (%)", yaxis_title="")
    chart_box(fig, f"Female labour force participation ({k['lfpr_f']:.1f}%) was far below male ({k['lfpr_m']:.1f}%)")

with col2:
    cls = run_query(f"SELECT SEX, CLASSWK, SUM(PERWT) AS pop FROM census {B} AND CLASSWK IN (1, 2, 3) GROUP BY SEX, CLASSWK")
    cls["Sex"] = cls["SEX"].map(SEX_LABELS)
    cls["Class"] = cls["CLASSWK"].map(CLASSWK_LABELS)
    fig = stacked_share_bar(cls, cat="Sex", group="Class", value="pop", order=["Self-Employed", "Wage / Salaried", "Unpaid Family"],
                            color_discrete_map={"Self-Employed": "#0B5D3B", "Wage / Salaried": "#5FA8D3", "Unpaid Family": "#F2A03D"}, height=300)
    fig.update_layout(xaxis_title="Share of workers (%)", yaxis_title="")
    se = cls.groupby("Class")["pop"].sum()
    se_pct = 100.0 * (se.get("Self-Employed", 0) + se.get("Unpaid Family", 0)) / max(se.sum(), 1)
    chart_box(fig, f"{se_pct:.0f}% of workers were self-employed or unpaid family helpers")

# ── Row 2: occupations + industry treemap ────────────────────────────────────
section_header(2, "Occupations and industries", "What people did for a living in 1973")
col3, col4 = st.columns(2)
with col3:
    occ = run_query(f"SELECT OCCISCO, SUM(PERWT) / 1e6 AS pop_m FROM census {B} AND OCCISCO BETWEEN 1 AND 11 GROUP BY OCCISCO")
    occ["Occupation"] = occ["OCCISCO"].map(OCCISCO_LABELS)
    occ = occ.sort_values("pop_m")
    fig = bar_chart(occ, x="pop_m", y="Occupation", orientation="h", height=420, label="M2")
    fig.update_traces(marker_color="#0B5D3B")
    fig.update_layout(xaxis_title="Workers (Millions)", yaxis_title="", showlegend=False)
    chart_box(fig, f"{occ.iloc[-1]['Occupation']} was the largest occupation ({occ.iloc[-1]['pop_m']:.1f}M workers)")

with col4:
    ind = run_query(f"SELECT INDGEN, SUM(PERWT) / 1e6 AS pop_m FROM census {B} AND INDGEN > 0 AND INDGEN < 998 GROUP BY INDGEN")
    ind["Industry"] = ind["INDGEN"].map(INDGEN_LABELS).fillna("Other")
    fig = px.treemap(ind, path=["Industry"], values="pop_m", color="pop_m", color_continuous_scale="Greens", height=420)
    fig.update_traces(texttemplate="<b>%{label}</b><br>%{value:.2f}M · %{percentRoot:.0%}")
    fig.update_layout(coloraxis_showscale=False)
    chart_box(fig, f"Agriculture employed {k['agri_pct']:.1f}% of workers in 1973")

# ── Row 3: LFPR by age & sex + LFPR by province & sex ────────────────────────
section_header(3, "Labour force participation", "By age and by province, men vs women")
col5, col6 = st.columns(2)
with col5:
    la = run_query(f"""
        SELECT SEX,
               CASE WHEN AGE < 20 THEN '15–19' WHEN AGE < 25 THEN '20–24' WHEN AGE < 35 THEN '25–34'
                    WHEN AGE < 45 THEN '35–44' WHEN AGE < 55 THEN '45–54' WHEN AGE < 65 THEN '55–64' ELSE '65+' END AS age_group,
               {rate("LABFORCE = 2", LF)} AS lfpr
        FROM census {B} AND AGE >= 15 AND AGE < 999 GROUP BY SEX, age_group ORDER BY age_group
    """)
    la["Sex"] = la["SEX"].map(SEX_LABELS)
    fig = line_chart(la.sort_values(["Sex", "age_group"]), x="age_group", y="lfpr", color="Sex", color_discrete_map=SEX_COLORS, label="pct0")
    fig.update_layout(xaxis_title="Age group", yaxis_title="In labour force (%)", yaxis_range=[0, 110])
    pk = la[la["Sex"] == "Male"].sort_values("lfpr").iloc[-1]
    chart_box(fig, f"Male participation peaked at {pk['lfpr']:.0f}% (age {pk['age_group']}); female stayed low at every age")

with col6:
    lp = run_query(f"SELECT GEOLEV1, SEX, {rate('LABFORCE = 2', LF)} AS lfpr FROM census {B} GROUP BY GEOLEV1, SEX")
    lp["Province"] = lp["GEOLEV1"].map(PROVINCE_LABELS)
    lp["Sex"] = lp["SEX"].map(SEX_LABELS)
    fig = bar_chart(lp, x="Province", y="lfpr", color="Sex", barmode="group", color_discrete_map=SEX_COLORS, label="pct0")
    fig.update_layout(xaxis_title="", yaxis_title="Labour force participation, 15+ (%)", legend_title_text="")
    fl = lp[lp["Sex"] == "Female"].sort_values("lfpr")
    chart_box(fig, f"Female participation ranged from {fl.iloc[0]['lfpr']:.1f}% ({fl.iloc[0]['Province']}) to {fl.iloc[-1]['lfpr']:.1f}% ({fl.iloc[-1]['Province']})")

# ── Row 4: unemployment by age + hours worked by sex ─────────────────────────
section_header(4, "Unemployment and hours", "Who was unemployed; how long people worked")
col7, col8 = st.columns(2)
with col7:
    ua = run_query(f"""
        SELECT CASE WHEN AGE < 15 THEN '10–14' WHEN AGE < 20 THEN '15–19' WHEN AGE < 25 THEN '20–24'
                    WHEN AGE < 35 THEN '25–34' WHEN AGE < 50 THEN '35–49' ELSE '50+' END AS age_group,
               {rate("EMPSTAT = 2", EMP)} AS unemp
        FROM census {B} AND AGE >= 10 AND AGE < 999 GROUP BY age_group ORDER BY age_group
    """)
    fig = bar_chart(ua, x="age_group", y="unemp", label="pct")
    fig.update_traces(marker_color="#E07A5F")
    fig.update_layout(xaxis_title="Age group", yaxis_title="Unemployment rate (%)", showlegend=False)
    hi = ua.sort_values("unemp").iloc[-1]
    chart_box(fig, f"Unemployment was highest among young people aged {hi['age_group']} ({hi['unemp']:.1f}%)")

with col8:
    hrs = run_query(f"""
        SELECT SEX,
               CASE WHEN HRSWORK1 < 35 THEN 'Under 35 hrs' WHEN HRSWORK1 <= 48 THEN '35–48 hrs'
                    WHEN HRSWORK1 <= 60 THEN '49–60 hrs' ELSE 'Over 60 hrs' END AS band,
               SUM(PERWT) AS pop
        FROM census {B} AND HRSWORK1 BETWEEN 1 AND 998 GROUP BY SEX, band
    """)
    hrs["Sex"] = hrs["SEX"].map(SEX_LABELS)
    order = ["Under 35 hrs", "35–48 hrs", "49–60 hrs", "Over 60 hrs"]
    fig = stacked_share_bar(hrs, cat="Sex", group="band", value="pop", order=order,
                            color_discrete_map=dict(zip(order, ["#A7F3D0", "#34D399", "#0B5D3B", "#F2A03D"])), height=300)
    fig.update_layout(xaxis_title="Share of workers (%)", yaxis_title="")
    long_m = hrs[(hrs["Sex"] == "Male") & (hrs["band"].isin(order[2:]))]["pop"].sum() / max(hrs[hrs["Sex"] == "Male"]["pop"].sum(), 1) * 100
    chart_box(fig, f"{long_m:.0f}% of male workers put in more than 48 hours a week")

# ── Row 5: industry mix by area + women's share by occupation ────────────────
section_header(5, "Sectors and women at work", "Sector mix in cities vs villages; women's share by occupation")
col9, col10 = st.columns(2)
with col9:
    im = run_query(f"""
        SELECT URBAN,
               CASE WHEN INDGEN = 10 THEN 'Agriculture' WHEN INDGEN IN (20, 30, 40, 50) THEN 'Industry & Construction'
                    WHEN INDGEN IN (60, 70, 80) THEN 'Trade, Transport & Hotels' ELSE 'Services' END AS sector,
               SUM(PERWT) AS pop
        FROM census {B} AND INDGEN > 0 AND INDGEN < 998 GROUP BY URBAN, sector
    """)
    im["Area"] = im["URBAN"].map(URBAN_LABELS)
    order = ["Agriculture", "Industry & Construction", "Trade, Transport & Hotels", "Services"]
    fig = stacked_share_bar(im, cat="Area", group="sector", value="pop", order=order,
                            color_discrete_map=dict(zip(order, ["#B45309", "#5FA8D3", "#F2A03D", "#0B5D3B"])), height=300)
    fig.update_layout(xaxis_title="Share of workers (%)", yaxis_title="")
    ag = im[im["sector"] == "Agriculture"].groupby("Area")["pop"].sum() / im.groupby("Area")["pop"].sum() * 100
    chart_box(fig, f"Agriculture employed {ag.get('Rural', 0):.0f}% of rural workers but only {ag.get('Urban', 0):.0f}% of urban workers")

with col10:
    os_ = run_query(f"""
        SELECT OCCISCO, SUM(PERWT) / 1e6 AS total_m, {rate("SEX = 2", "TRUE")} AS female_pct
        FROM census {B} AND OCCISCO BETWEEN 1 AND 11 GROUP BY OCCISCO
    """)
    os_["Occupation"] = os_["OCCISCO"].map(OCCISCO_LABELS)
    os_ = os_.sort_values("female_pct")
    fig = bar_chart(os_, x="female_pct", y="Occupation", orientation="h", label="pct", height=420)
    fig.update_traces(marker_color=SEX_COLORS["Female"])
    fig.update_layout(xaxis_title="Women as share of workers (%)", yaxis_title="", showlegend=False)
    chart_box(fig, f"Women were most represented among {os_.iloc[-1]['Occupation'].lower()} ({os_.iloc[-1]['female_pct']:.0f}% of workers)")

# ── Row 6: literacy of workers by occupation ─────────────────────────────────
section_header(6, "Skills", "Literacy of workers by occupation")
ol = run_query(f"""
    SELECT OCCISCO, {rate("LIT = 2", "LIT IN (1, 2)")} AS lit FROM census {B} AND OCCISCO BETWEEN 1 AND 11 GROUP BY OCCISCO
""")
ol["Occupation"] = ol["OCCISCO"].map(OCCISCO_LABELS)
ol = ol.sort_values("lit")
fig = bar_chart(ol, x="lit", y="Occupation", orientation="h", label="pct0", height=400)
fig.update_traces(marker_color="#5FA8D3")
fig.update_layout(xaxis_title="Literate workers (%)", yaxis_title="", showlegend=False)
chart_box(fig, f"Literacy ranged from {ol.iloc[0]['lit']:.0f}% among {ol.iloc[0]['Occupation'].lower()} to {ol.iloc[-1]['lit']:.0f}% among {ol.iloc[-1]['Occupation'].lower()}")

st.caption("LFPR uses the 1973 labour-force universe (age 15+); employment status and unemployment use age 10+. "
           "Industry and occupation exclude unknown/not-in-universe codes.")
