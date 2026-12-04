"""06. Household & Family — 1973 & 1998 only (1981 has no household structure)."""

import streamlit as st
import pandas as pd
from components.topbar import render_topbar
from components.cards import kpi_card, warning_banner, year_filter_note, section_header
from utils.db import run_query
from utils.filters import get_filter_clauses
from utils.labels import PROVINCE_LABELS, RELATE_LABELS, SEX_LABELS
from utils.sql import rate
from ui.theme import PROV_COLORS, SEX_COLORS, YEAR_COLORS
from charts.common import bar_chart, stacked_share_bar, chart_box, W_HOUSEHOLD

render_topbar(
    title="Household & Family Structure",
    subtitle="Household size, headship, family composition, elderly and absent members (1973 & 1998)",
)
year_filter_note("fixed", "household data exists only for 1973 and 1998 (1981 has no household grouping), so both years are always shown side by side.")

warning_banner(
    "<b>1973 & 1998 Only (1981 Excluded):</b> In 1981 each person is recorded individually without household grouping, "
    "so household size and family structure are available for <b>1973 and 1998 only</b>."
)

flt = get_filter_clauses(allowed_years=[1973, 1998], required_vars=["HOUSEHOLD_STRUCTURE"], use_year=False)
BASE = f"WHERE YEAR IN (1973, 1998) AND HHWT > 0 {flt['and']}"

# Household-level table (one row per household) used by several charts
HH_CTE = f"""
    WITH hh AS (
        SELECT YEAR, SERIAL, ANY_VALUE(GEOLEV1) AS GEOLEV1, ANY_VALUE(HHWT) AS w, COUNT(*) AS n,
               SUM(CASE WHEN RELATE = 3 THEN 1 ELSE 0 END) AS kids,
               MAX(CASE WHEN AGE >= 65 AND AGE < 999 THEN 1 ELSE 0 END) AS has_elder,
               MAX(CASE WHEN RELATE = 1 THEN SEX END) AS head_sex,
               MAX(CASE WHEN RELATE = 1 THEN AGE END) AS head_age
        FROM census {BASE}
        GROUP BY YEAR, SERIAL
    )"""

kpi_df = run_query(f"""
    SELECT YEAR,
           SUM(PERWT) / NULLIF(SUM(CASE WHEN PERNUM = 1 THEN HHWT ELSE 0 END), 0) AS mean_hh,
           SUM(CASE WHEN PERNUM = 1 THEN HHWT ELSE 0 END) / 1e6 AS hh_m,
           {rate("SEX = 2", "RELATE = 1")} AS fem_head_pct,
           {rate("RELATE = 3", "TRUE")} AS child_pct
    FROM census {BASE}
    GROUP BY YEAR ORDER BY YEAR
""")
if kpi_df.empty:
    st.warning("No data matches the current sidebar filters.")
    st.stop()

y73 = kpi_df.iloc[0]
y98 = kpi_df.iloc[-1]
c1, c2, c3, c4, c5 = st.columns(5)
with c1:
    kpi_card("Mean HH Size (73→98)", f"{y73['mean_hh']:.1f} → {y98['mean_hh']:.1f}", "Persons per household")
with c2:
    kpi_card("Female Heads (73→98)", f"{y73['fem_head_pct']:.1f}% → {y98['fem_head_pct']:.1f}%", "Of all household heads")
with c3:
    kpi_card("Children Share (73→98)", f"{y73['child_pct']:.1f}% → {y98['child_pct']:.1f}%", "Relation: child of head")
with c4:
    kpi_card("Households (73→98)", f"{y73['hh_m']:.1f}M → {y98['hh_m']:.1f}M", "Weighted by HHWT")
with c5:
    kpi_card("Years Available", "1973 & 1998", "1981 excluded")

st.markdown("<br>", unsafe_allow_html=True)

# ── Row 1: mean size by province + households by province ─────────────────────
section_header(1, "Household size and number", "Persons per household and number of households, by province")
col1, col2 = st.columns(2)
with col1:
    hs = run_query(f"""
        SELECT YEAR, GEOLEV1, SUM(PERWT) / NULLIF(SUM(CASE WHEN PERNUM = 1 THEN HHWT ELSE 0 END), 0) AS hh_size
        FROM census {BASE} GROUP BY YEAR, GEOLEV1
    """)
    hs["Province"] = hs["GEOLEV1"].map(PROVINCE_LABELS)
    hs["Year"] = hs["YEAR"].astype(str)
    fig = bar_chart(hs, x="Province", y="hh_size", color="Year", barmode="group", color_discrete_map=YEAR_COLORS, label="num")
    fig.update_layout(xaxis_title="", yaxis_title="Persons per household")
    chart_box(fig, f"Average household size rose from {y73['mean_hh']:.1f} to {y98['mean_hh']:.1f} persons", note=W_HOUSEHOLD)

with col2:
    hc = run_query(f"""
        SELECT YEAR, GEOLEV1, SUM(CASE WHEN PERNUM = 1 THEN HHWT ELSE 0 END) / 1e6 AS hh_m
        FROM census {BASE} GROUP BY YEAR, GEOLEV1
    """)
    hc["Province"] = hc["GEOLEV1"].map(PROVINCE_LABELS)
    hc["Year"] = hc["YEAR"].astype(str)
    fig = bar_chart(hc, x="Province", y="hh_m", color="Year", barmode="group", color_discrete_map=YEAR_COLORS, label="M")
    fig.update_layout(xaxis_title="", yaxis_title="Households (Millions)")
    chart_box(fig, f"Pakistan had {y98['hh_m']:.1f}M households in 1998, up from {y73['hh_m']:.1f}M", note=W_HOUSEHOLD)

# ── Row 2: household size distribution + head's sex ───────────────────────────
section_header(2, "Household composition", "Distribution of household size; who heads households")
col3, col4 = st.columns(2)
with col3:
    sz = run_query(f"""{HH_CTE}
        SELECT YEAR, LEAST(n, 12) AS size, SUM(w) AS hh FROM hh GROUP BY YEAR, size ORDER BY YEAR, size
    """)
    sz["Share (%)"] = sz.groupby("YEAR")["hh"].transform(lambda s: 100.0 * s / s.sum())
    sz["Year"] = sz["YEAR"].astype(str)
    sz["Household size"] = sz["size"].map(lambda v: "12+" if v >= 12 else str(int(v)))
    fig = bar_chart(sz, x="Household size", y="Share (%)", color="Year", barmode="group", color_discrete_map=YEAR_COLORS, label="pct0")
    fig.update_xaxes(type="category", categoryorder="array", categoryarray=[str(i) for i in range(1, 12)] + ["12+"])
    fig.update_layout(xaxis_title="Persons in household", yaxis_title="Share of households (%)")
    big = sz[sz["size"] >= 8].groupby("Year")["Share (%)"].sum()
    chart_box(fig, f"Large households (8+ persons) grew from {big.get('1973', 0):.0f}% to {big.get('1998', 0):.0f}% of all households", note=W_HOUSEHOLD)

with col4:
    head = run_query(f"""
        SELECT YEAR, SEX, SUM(PERWT) AS pop FROM census {BASE} AND RELATE = 1 GROUP BY YEAR, SEX
    """)
    head["Sex"] = head["SEX"].map(SEX_LABELS)
    head["Year"] = head["YEAR"].astype(str)
    fig = stacked_share_bar(head, cat="Year", group="Sex", value="pop", color_discrete_map=SEX_COLORS, height=300)
    fig.update_layout(xaxis_title="Share of household heads (%)", yaxis_title="Census Year")
    chart_box(fig, f"Only {y98['fem_head_pct']:.1f}% of households were headed by a woman in 1998 ({y73['fem_head_pct']:.1f}% in 1973)")

# ── Row 3: relation to head + head age ────────────────────────────────────────
section_header(3, "Family structure", "Relationship to the head; age of household heads")
col5, col6 = st.columns(2)
with col5:
    rel = run_query(f"""
        SELECT YEAR, RELATE, SUM(PERWT) AS pop FROM census {BASE} AND RELATE IN (1, 2, 3, 4, 5) GROUP BY YEAR, RELATE
    """)
    rel["Relation"] = rel["RELATE"].map(RELATE_LABELS)
    rel["Year"] = rel["YEAR"].astype(str)
    fig = stacked_share_bar(rel, cat="Year", group="Relation", value="pop", order=["Head", "Spouse", "Child", "Other Relative", "Non-Relative"],
                            color_discrete_map={"Head": "#0B5D3B", "Spouse": "#10B981", "Child": "#A7F3D0", "Other Relative": "#5FA8D3", "Non-Relative": "#8A94A6"},
                            height=300)
    fig.update_layout(xaxis_title="Share of household members (%)", yaxis_title="Census Year")
    oth = rel[rel["RELATE"] == 4].set_index("Year")["pop"] / rel.groupby("Year")["pop"].sum() * 100
    chart_box(fig, f"Other relatives (extended family) rose from {oth.get('1973', 0):.0f}% to {oth.get('1998', 0):.0f}% of household members")

with col6:
    ha = run_query(f"""{HH_CTE}
        SELECT YEAR,
               CASE WHEN head_age < 30 THEN 'Under 30' WHEN head_age < 40 THEN '30–39' WHEN head_age < 50 THEN '40–49'
                    WHEN head_age < 60 THEN '50–59' ELSE '60+' END AS head_age_group,
               SUM(w) AS hh
        FROM hh WHERE head_age IS NOT NULL AND head_age < 999 GROUP BY YEAR, head_age_group
    """)
    ha["Share (%)"] = ha.groupby("YEAR")["hh"].transform(lambda s: 100.0 * s / s.sum())
    ha["Year"] = ha["YEAR"].astype(str)
    order = ["Under 30", "30–39", "40–49", "50–59", "60+"]
    fig = bar_chart(ha, x="head_age_group", y="Share (%)", color="Year", barmode="group", color_discrete_map=YEAR_COLORS, label="pct0")
    fig.update_xaxes(categoryorder="array", categoryarray=order)
    fig.update_layout(xaxis_title="Age of household head", yaxis_title="Share of households (%)")
    old = ha[ha["head_age_group"] == "60+"].set_index("Year")["Share (%)"]
    chart_box(fig, f"Households headed by someone aged 60+: {old.get('1973', 0):.0f}% (1973) vs {old.get('1998', 0):.0f}% (1998)", note=W_HOUSEHOLD)

# ── Row 4: female-headed by province + children per household ─────────────────
section_header(4, "Female heads and children", "Female-headed households; children per household")
col7, col8 = st.columns(2)
with col7:
    fh = run_query(f"""
        SELECT YEAR, GEOLEV1, {rate("SEX = 2", "RELATE = 1")} AS fem_head
        FROM census {BASE} GROUP BY YEAR, GEOLEV1
    """)
    fh["Province"] = fh["GEOLEV1"].map(PROVINCE_LABELS)
    fh["Year"] = fh["YEAR"].astype(str)
    fig = bar_chart(fh, x="Province", y="fem_head", color="Year", barmode="group", color_discrete_map=YEAR_COLORS, label="pct")
    fig.update_layout(xaxis_title="", yaxis_title="Female-headed households (%)")
    t = fh[fh["YEAR"] == 1998].sort_values("fem_head").iloc[-1] if (fh["YEAR"] == 1998).any() else fh.iloc[0]
    chart_box(fig, f"{t['Province']} had the highest share of female-headed households ({t['fem_head']:.1f}% in {t['Year']})")

with col8:
    kd = run_query(f"""{HH_CTE}
        SELECT YEAR, GEOLEV1, SUM(w * kids) / NULLIF(SUM(w), 0) AS kids_per_hh FROM hh GROUP BY YEAR, GEOLEV1
    """)
    kd["Province"] = kd["GEOLEV1"].map(PROVINCE_LABELS)
    kd["Year"] = kd["YEAR"].astype(str)
    fig = bar_chart(kd, x="Province", y="kids_per_hh", color="Year", barmode="group", color_discrete_map=YEAR_COLORS, label="num")
    fig.update_layout(xaxis_title="", yaxis_title="Children of the head per household")
    t = kd[kd["YEAR"] == kd["YEAR"].max()].sort_values("kids_per_hh").iloc[-1]
    chart_box(fig, f"{t['Province']} households had the most children ({t['kids_per_hh']:.1f} per household in {t['Year']})", note=W_HOUSEHOLD)

# ── Row 5: households with elderly + absent members (1998) ────────────────────
section_header(5, "Elderly and absent members", "Living with an elderly member; members away from home (1998)")
col9, col10 = st.columns(2)
with col9:
    el = run_query(f"""{HH_CTE}
        SELECT YEAR, GEOLEV1, 100.0 * SUM(w * has_elder) / NULLIF(SUM(w), 0) AS elder_pct FROM hh GROUP BY YEAR, GEOLEV1
    """)
    el["Province"] = el["GEOLEV1"].map(PROVINCE_LABELS)
    el["Year"] = el["YEAR"].astype(str)
    fig = bar_chart(el, x="Province", y="elder_pct", color="Year", barmode="group", color_discrete_map=YEAR_COLORS, label="pct0")
    fig.update_layout(xaxis_title="", yaxis_title="HH with a 65+ member (%)")
    chart_box(fig, "Share of households living with an elderly (65+) member", note=W_HOUSEHOLD)

with col10:
    ab = run_query(f"""
        SELECT GEOLEV1, {rate("RESIDENT = 2", "RESIDENT IN (1, 2, 3)")} AS absent_pct
        FROM census WHERE YEAR = 1998 {flt['and']} GROUP BY GEOLEV1
    """)
    ab["Province"] = ab["GEOLEV1"].map(PROVINCE_LABELS)
    ab = ab.sort_values("absent_pct")
    fig = bar_chart(ab, x="absent_pct", y="Province", orientation="h", label="pct", height=330)
    fig.update_traces(marker_color=[PROV_COLORS.get(p, "#64748B") for p in ab["Province"]])
    fig.update_layout(xaxis_title="Household members recorded as absent, 1998 (%)", yaxis_title="", showlegend=False)
    if not ab.empty:
        chart_box(fig, f"Absent members (e.g. working away) were most common in {ab.iloc[-1]['Province']} ({ab.iloc[-1]['absent_pct']:.1f}%, 1998)")

warning_banner(
    "⚠️ <b>Read 1973 vs 1998 household figures with care.</b> The 1973 sample is a household survey (HED) with a different design, "
    "and its household size (4.4) is well below what later censuses report (6.8 in 1998 officially; 6.4 in 2017; 6.3 in 2023). "
    "The jump to 1998 is partly a survey-design effect, not only real change. 1998 household figures match official tables; "
    "1998 records with household weight 0 (mostly institutional quarters) are excluded."
)
