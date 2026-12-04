"""01. Population & Age–Sex — age structure, sex balance, dependency and fertility proxies."""

import streamlit as st
import pandas as pd
from components.topbar import render_topbar
from components.cards import kpi_card, warning_banner, year_filter_note, section_header
from utils.db import run_query
from utils.filters import get_filter_clauses
from utils.labels import PROVINCE_LABELS, SEX_LABELS
from utils.sql import AGE5_SQL, AGE5_ORDER_SQL, AGE_GROUP_SQL, AGE_GROUP_ORDER, BAND_SQL, BAND_ORDER
from ui.theme import PROV_COLORS, SEX_COLORS, YEAR_COLORS
from charts.common import bar_chart, line_chart, population_pyramid, chart_box

render_topbar(
    title="Population & Age–Sex Structure",
    subtitle="Population pyramid, dependency, sex balance and child-to-woman ratio across 1973, 1981 & 1998",
)
year_filter_note("snapshot", "the population pyramid")

flt = get_filter_clauses(use_year=False)
flt_snap = get_filter_clauses(use_year=True, snapshot=True)
AGEW = f"WHERE AGE < 999 {flt['and']}"

kpi_df = run_query(f"""
    SELECT
        YEAR,
        100.0 * SUM(CASE WHEN AGE < 15 THEN PERWT ELSE 0 END) / NULLIF(SUM(PERWT), 0) AS youth_pct,
        100.0 * SUM(CASE WHEN AGE BETWEEN 15 AND 64 THEN PERWT ELSE 0 END) / NULLIF(SUM(PERWT), 0) AS work_pct,
        100.0 * SUM(CASE WHEN AGE >= 65 THEN PERWT ELSE 0 END) / NULLIF(SUM(PERWT), 0) AS old_pct,
        100.0 * SUM(CASE WHEN SEX = 1 THEN PERWT ELSE 0 END)
            / NULLIF(SUM(CASE WHEN SEX = 2 THEN PERWT ELSE 0 END), 0) AS sex_ratio,
        SUM(AGE * PERWT) / NULLIF(SUM(PERWT), 0) AS mean_age,
        SUM(CASE WHEN AGE BETWEEN 15 AND 24 AND SEX = 1 THEN PERWT ELSE 0 END) / 1e6 AS youth_m_male,
        SUM(CASE WHEN AGE BETWEEN 15 AND 24 AND SEX = 2 THEN PERWT ELSE 0 END) / 1e6 AS youth_m_female,
        SUM(CASE WHEN AGE BETWEEN 15 AND 49 AND SEX = 2 THEN PERWT ELSE 0 END) / 1e6 AS women1549_m
    FROM census {AGEW}
    GROUP BY YEAR ORDER BY YEAR
""")

if kpi_df.empty:
    st.warning("No data matches the current sidebar filters.")
    st.stop()

kpi_df["Year"] = kpi_df["YEAR"].astype(str)
y73 = kpi_df.iloc[0]
y98 = kpi_df.iloc[-1]
y81 = kpi_df[kpi_df["YEAR"] == 1981].iloc[0] if 1981 in kpi_df["YEAR"].values else y98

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

# ── Row 1: pyramid (snapshot) + age distribution compared across years ─────────
section_header(1, "Age structure", "Population pyramid and which age groups grew fastest (1973 → 1998)")
col1, col2 = st.columns(2)
with col1:
    pyr_yr = flt_snap["selected_years"][0]
    pyr_df = run_query(f"""
        SELECT {AGE5_SQL} AS age_group, {AGE5_ORDER_SQL} AS age_order,
               SUM(CASE WHEN SEX = 1 THEN PERWT ELSE 0 END) / 1e6 AS Male,
               SUM(CASE WHEN SEX = 2 THEN PERWT ELSE 0 END) / 1e6 AS Female
        FROM census WHERE YEAR = {pyr_yr} AND AGE < 999 {flt['and']}
        GROUP BY age_group, age_order ORDER BY age_order
    """)
    fig = population_pyramid(pyr_df, height=480)
    yrow = kpi_df[kpi_df["YEAR"] == pyr_yr]
    yshare = yrow["youth_pct"].iloc[0] if not yrow.empty else float("nan")
    chart_box(fig, f"{yshare:.0f}% of the population was under 15 in {pyr_yr} (millions per 5-year group)")

with col2:
    gb = run_query(f"""
        SELECT SEX, {BAND_SQL} AS band,
               SUM(CASE WHEN YEAR = 1973 THEN PERWT ELSE 0 END) AS p73,
               SUM(CASE WHEN YEAR = 1998 THEN PERWT ELSE 0 END) AS p98
        FROM census {AGEW} GROUP BY SEX, band
    """)
    gb["Sex"] = gb["SEX"].map(SEX_LABELS)
    gb["Growth (% p.a.)"] = 100.0 * ((gb["p98"] / gb["p73"].where(gb["p73"] > 0)) ** (1 / 25) - 1)
    fig = bar_chart(gb, x="band", y="Growth (% p.a.)", color="Sex", barmode="group", color_discrete_map=SEX_COLORS, height=480, label="pa")
    fig.update_xaxes(categoryorder="array", categoryarray=BAND_ORDER)
    fig.update_layout(xaxis_title="Age band", yaxis_title="Average annual growth 1973→98 (%)", legend_title_text="")
    f = gb.sort_values("Growth (% p.a.)").iloc[-1]
    chart_box(fig, f"Fastest-growing group 1973→98: {f['Sex'].lower()}s aged {f['band'].split(' ')[0]} ({f['Growth (% p.a.)']:.2f}% a year)")

# ── Row 2: dependency ratio + sex ratio by province ───────────────────────────
section_header(2, "Dependency and sex balance", "Dependents per working-age person; men per 100 women by province")
col3, col4 = st.columns(2)
with col3:
    dr = kpi_df[["Year", "youth_pct", "old_pct", "work_pct"]].copy()
    dr["Child dependency"] = 100.0 * dr["youth_pct"] / dr["work_pct"]
    dr["Old-age dependency"] = 100.0 * dr["old_pct"] / dr["work_pct"]
    drl = dr.melt(id_vars="Year", value_vars=["Child dependency", "Old-age dependency"], var_name="Type", value_name="Per 100 workers")
    fig = bar_chart(drl, x="Year", y="Per 100 workers", color="Type", barmode="stack", label="num",
                    color_discrete_map={"Child dependency": "#A7F3D0", "Old-age dependency": "#F2A03D"})
    tot = dr.set_index("Year")[["Child dependency", "Old-age dependency"]].sum(axis=1)
    fig.add_scatter(x=tot.index, y=tot.values, mode="text", text=[f"<b>{v:.0f}</b>" for v in tot.values],
                    textposition="top center", showlegend=False, hoverinfo="skip")
    fig.update_layout(xaxis_title="Census Year", yaxis_title="Dependents per 100 aged 15–64", legend_title_text="")
    chart_box(fig, f"Every 100 working-age people supported about {tot.iloc[-1]:.0f} dependents in {tot.index[-1]}, mostly children")

with col4:
    sr_prov = run_query(f"""
        SELECT YEAR, GEOLEV1,
               100.0 * SUM(CASE WHEN SEX = 1 THEN PERWT ELSE 0 END) / NULLIF(SUM(CASE WHEN SEX = 2 THEN PERWT ELSE 0 END), 0) AS sex_ratio
        FROM census {flt['where']} GROUP BY YEAR, GEOLEV1 ORDER BY YEAR, GEOLEV1
    """)
    sr_prov["Province"] = sr_prov["GEOLEV1"].map(PROVINCE_LABELS)
    sr_prov["Year"] = sr_prov["YEAR"].astype(str)
    fig = line_chart(sr_prov, x="Year", y="sex_ratio", color="Province", color_discrete_map=PROV_COLORS, label="num")
    fig.update_traces(texttemplate="%{y:.0f}")
    fig.update_layout(xaxis_title="Census Year", yaxis_title="Males per 100 females")
    hi = sr_prov[sr_prov["YEAR"] == sr_prov["YEAR"].max()].sort_values("sex_ratio").iloc[-1]
    chart_box(fig, f"{hi['Province']} had the most males per 100 females ({hi['sex_ratio']:.0f}) in {hi['Year']}")

# ── Row 3: sex ratio by age + mean age by province ────────────────────────────
section_header(3, "Age patterns", "Sex ratio across ages; how young each province is")
col5, col6 = st.columns(2)
with col5:
    sra = run_query(f"""
        SELECT YEAR, {AGE_GROUP_SQL} AS age_group,
               100.0 * SUM(CASE WHEN SEX = 1 THEN PERWT ELSE 0 END) / NULLIF(SUM(CASE WHEN SEX = 2 THEN PERWT ELSE 0 END), 0) AS sex_ratio
        FROM census {AGEW} GROUP BY YEAR, age_group
    """)
    sra["Year"] = sra["YEAR"].astype(str)
    sra["o"] = sra["age_group"].map({a: i for i, a in enumerate(AGE_GROUP_ORDER)})
    sra = sra.sort_values(["Year", "o"])
    fig = line_chart(sra, x="age_group", y="sex_ratio", color="Year", color_discrete_map=YEAR_COLORS, label="num")
    fig.update_traces(texttemplate="%{y:.0f}")
    fig.update_xaxes(categoryorder="array", categoryarray=AGE_GROUP_ORDER)
    fig.add_hline(y=100, line_dash="dot", line_color="#94A3B8")
    fig.update_layout(xaxis_title="Age group", yaxis_title="Males per 100 females")
    pk = sra[sra["Year"] == sra["Year"].max()].sort_values("sex_ratio").iloc[-1]
    chart_box(fig, f"The male surplus peaked at ages {pk['age_group']} ({pk['sex_ratio']:.0f} men per 100 women in {pk['Year']})")

with col6:
    ma = run_query(f"""
        SELECT YEAR, GEOLEV1, SUM(AGE * PERWT) / NULLIF(SUM(PERWT), 0) AS mean_age
        FROM census {AGEW} GROUP BY YEAR, GEOLEV1
    """)
    ma["Province"] = ma["GEOLEV1"].map(PROVINCE_LABELS)
    ma["Year"] = ma["YEAR"].astype(str)
    fig = bar_chart(ma, x="Province", y="mean_age", color="Year", barmode="group", color_discrete_map=YEAR_COLORS, label="num")
    fig.update_layout(xaxis_title="", yaxis_title="Mean age (years)")
    young = ma[ma["YEAR"] == ma["YEAR"].max()].sort_values("mean_age").iloc[0]
    chart_box(fig, f"{young['Province']} had the youngest population (mean age {young['mean_age']:.1f} in {young['Year']})")

# ── Row 4: child share by province + youth (15–24) population ─────────────────
section_header(4, "Children and youth", "Share of children by province; young people aged 15–24")
col7, col8 = st.columns(2)
with col7:
    cs = run_query(f"""
        SELECT YEAR, GEOLEV1, 100.0 * SUM(CASE WHEN AGE < 15 THEN PERWT ELSE 0 END) / NULLIF(SUM(PERWT), 0) AS child_pct
        FROM census {AGEW} GROUP BY YEAR, GEOLEV1
    """)
    cs["Province"] = cs["GEOLEV1"].map(PROVINCE_LABELS)
    cs["Year"] = cs["YEAR"].astype(str)
    fig = bar_chart(cs, x="Province", y="child_pct", color="Year", barmode="group", color_discrete_map=YEAR_COLORS, label="pct0")
    fig.update_layout(xaxis_title="", yaxis_title="Children 0–14 (% of population)")
    top = cs[cs["YEAR"] == cs["YEAR"].max()].sort_values("child_pct").iloc[-1]
    chart_box(fig, f"{top['Province']} had the highest share of children ({top['child_pct']:.0f}% in {top['Year']})")

with col8:
    yl = kpi_df.melt(id_vars="Year", value_vars=["youth_m_male", "youth_m_female"], var_name="Sex", value_name="Millions")
    yl["Sex"] = yl["Sex"].map({"youth_m_male": "Male", "youth_m_female": "Female"})
    fig = bar_chart(yl, x="Year", y="Millions", color="Sex", barmode="group", color_discrete_map=SEX_COLORS, label="M")
    fig.update_layout(xaxis_title="Census Year", yaxis_title="Young people aged 15–24 (Millions)")
    ytot = kpi_df["youth_m_male"] + kpi_df["youth_m_female"]
    chart_box(fig, f"Young people aged 15–24 grew from {ytot.iloc[0]:.1f}M to {ytot.iloc[-1]:.1f}M")

# ── Row 5: women of reproductive age + child–woman ratio ──────────────────────
section_header(5, "Fertility signals", "Women of reproductive age and children per woman")
col9, col10 = st.columns(2)
with col9:
    fig = bar_chart(kpi_df, x="Year", y="women1549_m", label="M")
    fig.update_traces(marker_color=SEX_COLORS["Female"])
    fig.update_layout(xaxis_title="Census Year", yaxis_title="Women aged 15–49 (Millions)", showlegend=False)
    chart_box(fig, f"Women of reproductive age (15–49): {y73['women1549_m']:.1f}M → {y98['women1549_m']:.1f}M")

with col10:
    cwr = run_query(f"""
        SELECT YEAR, GEOLEV1,
               1000.0 * SUM(CASE WHEN AGE <= 4 THEN PERWT ELSE 0 END)
                   / NULLIF(SUM(CASE WHEN SEX = 2 AND AGE BETWEEN 15 AND 49 THEN PERWT ELSE 0 END), 0) AS cwr
        FROM census {AGEW} GROUP BY YEAR, GEOLEV1
    """)
    cwr["Province"] = cwr["GEOLEV1"].map(PROVINCE_LABELS)
    cwr["Year"] = cwr["YEAR"].astype(str)
    fig = bar_chart(cwr, x="Province", y="cwr", color="Year", barmode="group", color_discrete_map=YEAR_COLORS, label="int")
    fig.update_layout(xaxis_title="", yaxis_title="Children 0–4 per 1,000 women")
    hi = cwr[cwr["YEAR"] == cwr["YEAR"].max()].sort_values("cwr").iloc[-1]
    chart_box(fig, f"Child–woman ratio (a fertility signal) was highest in {hi['Province']} ({hi['cwr']:.0f} in {hi['Year']})")

warning_banner(
    "<b>1981 Age Note:</b> 14,377 rows in 1981 have <code>AGE = 999</code> (missing) and are excluded from all age-based calculations."
)
