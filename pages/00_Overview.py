"""00. Overview — National headline trends (each theme once; detail pages hold the breakdowns)."""

import streamlit as st
import pandas as pd
import plotly.express as px
from components.topbar import render_topbar
from components.cards import kpi_card, caveat_banner, warning_banner, year_filter_note, section_header
from utils.db import run_query
from utils.filters import get_filter_clauses
from utils.labels import PROVINCE_LABELS, URBAN_LABELS, MARST_LABELS, EDU_LEVEL_ORDER, EDU_LEVEL_SQL, EDU_VALID_SQL
from utils.sql import rate, LIT10, MAR15, ADULT25, BAND_SQL, BAND_ORDER
from ui.theme import PROV_COLORS, SEX_COLORS, URBAN_COLORS, YEAR_COLORS, BAND_COLORS, MARST_COLORS, EDU_COLORS
from charts.common import bar_chart, line_chart, stacked_share_bar, chart_box, W_PERSON
from utils import pbs
WP = W_PERSON + pbs.PLUS

render_topbar()
year_filter_note("snapshot", "the province share treemap")

flt = get_filter_clauses(use_year=False)
flt_snap = get_filter_clauses(use_year=True, snapshot=True)

kpi_df = run_query(f"""
    SELECT
        YEAR,
        SUM(PERWT) AS weighted_pop,
        {rate("URBAN = 2", "TRUE")} AS urban_pct,
        {rate("SEX = 1", "TRUE")} AS male_pct,
        {rate("LIT = 2", LIT10)} AS lit_pct,
        SUM(CASE WHEN AGE < 999 THEN AGE * PERWT ELSE 0 END)
            / NULLIF(SUM(CASE WHEN AGE < 999 THEN PERWT ELSE 0 END), 0) AS mean_age,
        100.0 * SUM(CASE WHEN SEX = 1 THEN PERWT ELSE 0 END) / NULLIF(SUM(CASE WHEN SEX = 2 THEN PERWT ELSE 0 END), 0) AS sex_ratio
    FROM census
    {flt['where']}
    GROUP BY YEAR
    ORDER BY YEAR
""")

if kpi_df.empty:
    st.warning("No data matches the current sidebar filters. Please select at least one province.")
    st.stop()

kpi_df["Year"] = kpi_df["YEAR"].astype(str)
y_first = kpi_df.iloc[0]
y_last = kpi_df.iloc[-1]
y_mid = kpi_df[kpi_df["YEAR"] == 1981].iloc[0] if 1981 in kpi_df["YEAR"].values else y_last
growth_pct = 100.0 * (y_last["weighted_pop"] - y_first["weighted_pop"]) / max(y_first["weighted_pop"], 1)

o_pop = pbs.off_count("pop", flt).set_index("Year")["value"]
o_lit = pbs.off_rate("lit10", flt).set_index("Year")["value"]
o_urb = pbs.off_basic("urban_pct", flt).set_index("Year")["value"]
o_sr = pbs.off_basic("sex_ratio", flt).set_index("Year")["value"]
c1, c2, c3, c4, c5 = st.columns(5)
with c1:
    kpi_card("Population (73 → 2023)", f"{y_first['weighted_pop']/1e6:.1f}M → {o_pop.get('2023', float('nan')):.1f}M",
             f"1998: {y_last['weighted_pop']/1e6:.1f}M · 2017: {o_pop.get('2017', float('nan')):.1f}M")
with c2:
    if flt["urban"] != "All":
        kpi_card("Urban Share (73 → 2023)", f"{flt['urban']} only", "Set Area to 'All' to see the urban share")
    else:
        kpi_card("Urban Share (73 → 2023)", f"{y_first['urban_pct']:.1f}% → {o_urb.get('2023', float('nan')):.1f}%", f"1998: {y_last['urban_pct']:.1f}%")
with c3:
    kpi_card("Sex ratio (73 → 2023)", f"{y_first['sex_ratio']:.0f} → {o_sr.get('2023', float('nan')):.0f}", f"Men per 100 women · 1998: {y_last['sex_ratio']:.0f}")
with c4:
    kpi_card("Literacy, age 10+ (73→2023)", f"{y_first['lit_pct']:.1f}% → {o_lit.get('2023', float('nan')):.1f}%", f"1998: {y_last['lit_pct']:.1f}% · 2017: {o_lit.get('2017', float('nan')):.1f}%")
with c5:
    kpi_card("Mean Age (73 → 98)", f"{y_first['mean_age']:.1f} → {y_last['mean_age']:.1f} yrs", f"1981: {y_mid['mean_age']:.1f} yrs")

st.markdown("<br>", unsafe_allow_html=True)

# ── Row 1: total population + growth rate per intercensal period ───────────────
section_header(1, "How many we are", "Total population and how fast it grew between censuses")
col1, col2 = st.columns(2)
with col1:
    kpi_df["pop_m"] = kpi_df["weighted_pop"] / 1e6
    pdf = pd.concat([kpi_df[["Year", "pop_m"]], o_pop.reset_index().rename(columns={"value": "pop_m"})], ignore_index=True)
    fig = bar_chart(pdf, x="Year", y="pop_m", label="M", height=360)
    fig.update_traces(marker_color=[YEAR_COLORS.get(y, "#0B5D3B") for y in pdf["Year"]])
    fig.update_layout(xaxis_title="Census Year", yaxis_title="Population (Millions)", showlegend=False)
    last_m = pdf["pop_m"].iloc[-1]
    chart_box(fig, f"Population grew about {last_m / (y_first['weighted_pop']/1e6):.1f}-fold: {y_first['weighted_pop']/1e6:.0f}M (1973) → {last_m:.0f}M ({pdf['Year'].iloc[-1]})", note=WP)

with col2:
    rows = []
    yrs = kpi_df.set_index("YEAR")["weighted_pop"]
    for a, b in [(1973, 1981), (1981, 1998), (1973, 1998)]:
        if a in yrs.index and b in yrs.index:
            rows.append({"Period": f"{a}–{b}", "Growth (% per year)": 100.0 * ((yrs[b] / yrs[a]) ** (1 / (b - a)) - 1)})
    rows = [r for r in rows if r["Period"] != "1973–1998"] + pbs.growth_periods(flt)
    gr = pd.DataFrame(rows)
    if not gr.empty:
        fig = bar_chart(gr, x="Period", y="Growth (% per year)", label="pa", height=360)
        fig.update_traces(marker_color=["#5FA8D3", "#0B5D3B", "#E0A526", "#B45309"][: len(gr)])
        fig.update_layout(xaxis_title="", yaxis_title="Average annual growth (%)", showlegend=False)
        chart_box(fig, f"Growth is still about {gr.iloc[-1]['Growth (% per year)']:.1f}% a year ({gr.iloc[-1]['Period']})", note=WP)
        st.caption("ℹ️ 1998–2017 and 2017–2023 use official PBS counts for the same districts at both ends (shown only when Area = All).")

# ── Row 2: provinces over time + province share (snapshot) ─────────────────────
section_header(2, "Where people live", "Province populations over time and each province's share")
col3, col4 = st.columns(2)
prov_df = run_query(f"""
    SELECT YEAR, GEOLEV1, SUM(PERWT) / 1e6 AS pop_m
    FROM census {flt['where']}
    GROUP BY YEAR, GEOLEV1 ORDER BY YEAR, GEOLEV1
""")
prov_df["Province"] = prov_df["GEOLEV1"].map(PROVINCE_LABELS)
prov_df["Year"] = prov_df["YEAR"].astype(str)
prov_df = pd.concat([prov_df, pbs.off_count("pop", flt, by="Province").rename(columns={"value": "pop_m"})], ignore_index=True)
with col3:
    fig = line_chart(prov_df, x="Year", y="pop_m", color="Province", color_discrete_map=PROV_COLORS, label="M")
    fig.update_layout(xaxis_title="Census Year", yaxis_title="Population (Millions)")
    _lp = prov_df.dropna(subset=["pop_m"])
    _lp = _lp[_lp["Year"] == _lp["Year"].max()].sort_values("pop_m", ascending=False)
    if len(_lp) > 1:
        top_p = _lp.iloc[0]
        chart_box(fig, district="Population by census year (millions)", title=f"{top_p['Province']} remained the largest province ({top_p['pop_m']:.1f}M in {top_p['Year']})", note=WP)
    else:
        chart_box(fig, "Population by census year", note=WP)

with col4:
    snap_prov = run_query(f"""
        SELECT GEOLEV1, SUM(PERWT) / 1e6 AS pop_m FROM census {flt_snap['where']} GROUP BY GEOLEV1
    """)
    snap_prov["Province"] = snap_prov["GEOLEV1"].map(PROVINCE_LABELS)
    fig = px.treemap(snap_prov, path=["Province"], values="pop_m", color="Province", color_discrete_map=PROV_COLORS, height=380)
    fig.update_traces(texttemplate="<b>%{label}</b><br>%{value:.1f}M<br>%{percentRoot:.1%}", textfont_size=13)
    snap_lbl = flt_snap["snap_label"]
    if len(snap_prov):
        top_s = snap_prov.sort_values("pop_m", ascending=False).iloc[0]
        share_s = 100.0 * top_s["pop_m"] / max(snap_prov["pop_m"].sum(), 1e-6)
        chart_box(fig, district="Population by census year", title=f"{top_s['Province']} held {share_s:.1f}% of the population in {snap_lbl}")
    else:
        st.info(f"No {snap_lbl} sample data for this selection.")

# ── Row 3: urban & rural population + literacy by sex ──────────────────────────
section_header(3, "Cities and literacy", "Urban and rural population; literacy of men and women")
col5, col6 = st.columns(2)
with col5:
    ur = run_query(f"""
        SELECT YEAR, URBAN, SUM(PERWT) / 1e6 AS pop_m FROM census {flt['where']} GROUP BY YEAR, URBAN
    """)
    ur["Area"] = ur["URBAN"].map(URBAN_LABELS)
    ur["Year"] = ur["YEAR"].astype(str)
    if flt["urban"] == "All":
        ur = pd.concat([ur, pbs.off_count("pop", flt, by="Area").rename(columns={"value": "pop_m"})], ignore_index=True)
    fig = bar_chart(ur, x="Year", y="pop_m", color="Area", barmode="stack", color_discrete_map=URBAN_COLORS, label="M")
    fig.update_layout(xaxis_title="Census Year", yaxis_title="Population (Millions)", legend_title_text="")
    ly = ur["Year"].max()
    u98 = ur[(ur["Year"] == ly) & (ur["Area"] == "Urban")]["pop_m"].sum()
    chart_box(fig, district="Urban and rural population by census year", title=f"Urban Pakistan reached {u98:.1f}M people by {ly}, but most people still live in rural areas", note=WP)

with col6:
    lit_trend = run_query(f"""
        SELECT YEAR, CASE WHEN SEX = 1 THEN 'Male' ELSE 'Female' END AS Sex, {rate("LIT = 2", LIT10)} AS lit_rate
        FROM census {flt['where']} GROUP BY YEAR, Sex ORDER BY YEAR, Sex
    """)
    lit_trend["Year"] = lit_trend["YEAR"].astype(str)
    lit_trend = pd.concat([lit_trend, pbs.off_rate("lit10", flt, by="Sex").rename(columns={"value": "lit_rate"})], ignore_index=True)
    fig = line_chart(lit_trend, x="Year", y="lit_rate", color="Sex", color_discrete_map=SEX_COLORS, label="pct")
    fig.update_layout(xaxis_title="Census Year", yaxis_title="Literacy rate, age 10+ (%)")
    ly = lit_trend["Year"].max()
    last = lit_trend[lit_trend["Year"] == ly].set_index("Sex")["lit_rate"]
    chart_box(fig, f"Literacy (10+) reached {last.get('Male', float('nan')):.1f}% for men vs {last.get('Female', float('nan')):.1f}% for women in {ly}", note=WP)
    warning_banner("⚠️ Trend caution: compared with official census tables, the 1981 sample <b>understates</b> literacy (23.3% vs official 26.2%) and the 1973 sample <b>overstates</b> it (26.7% vs 21.7% in the 1972 census). Officially, literacy rose steadily 21.7% → 26.2% → 43.9%. The 1998 sample matches the official figure (43.8% vs 43.9%). See the <i>Then &amp; Now</i> page.")

# ── Row 4: age structure + marital composition ─────────────────────────────────
section_header(4, "Age and marriage", "How young the population is and how marital status changed")
col7, col8 = st.columns(2)
with col7:
    bands = run_query(f"""
        SELECT YEAR, {BAND_SQL} AS band, SUM(PERWT) AS pop
        FROM census WHERE AGE < 999 {flt['and']} GROUP BY YEAR, band
    """)
    bands["Year"] = bands["YEAR"].astype(str)
    bands = pd.concat([bands, pbs.off_composition("age5:", flt, mapping=pbs.BAND_MAP).rename(columns={"cat": "band", "value": "pop"})], ignore_index=True)
    fig = stacked_share_bar(bands, cat="Year", group="band", value="pop", order=BAND_ORDER,
                            color_discrete_map=BAND_COLORS, orientation="v")
    fig.update_layout(xaxis_title="Census Year", yaxis_title="Share of population (%)")
    ch = bands[bands["band"] == BAND_ORDER[0]].set_index("Year")["pop"] / bands.groupby("Year")["pop"].sum() * 100
    chart_box(fig, district="Children under 15 by census year (%)", title=f"About {ch.mean():.0f}% of Pakistanis were children under 15 in every census, 1973–2023", note=WP)

with col8:
    mar = run_query(f"""
        SELECT YEAR, MARST, SUM(PERWT) AS pop FROM census WHERE {MAR15} {flt['and']} GROUP BY YEAR, MARST
    """)
    mar["Status"] = mar["MARST"].map(MARST_LABELS)
    mar["Year"] = mar["YEAR"].astype(str)
    mar = pd.concat([mar, pbs.off_composition("mar_", flt, mapping=pbs.MAR_MAP).rename(columns={"cat": "Status", "value": "pop"})], ignore_index=True)
    fig = stacked_share_bar(mar, cat="Year", group="Status", value="pop", order=list(MARST_LABELS.values()),
                            color_discrete_map=MARST_COLORS, orientation="v")
    fig.update_layout(xaxis_title="Census Year", yaxis_title="Share of population 15+ (%)")
    nm = mar[mar["Status"] == "Never Married"].groupby("Year")["pop"].sum() / mar.groupby("Year")["pop"].sum() * 100
    chart_box(fig, f"Never-married adults (15+) rose from {nm.iloc[0]:.0f}% ({nm.index[0]}) to {nm.iloc[-1]:.0f}% ({nm.index[-1]})", note=WP)

# ── Row 5: education attainment + sex ratio ────────────────────────────────────
section_header(5, "Education and sex balance", "Schooling of adults and the balance of men and women")
col9, col10 = st.columns(2)
with col9:
    edu = run_query(f"""
        SELECT YEAR, {EDU_LEVEL_SQL} AS level, SUM(PERWT) AS pop
        FROM census WHERE {ADULT25} AND {EDU_VALID_SQL} {flt['and']} GROUP BY YEAR, level
    """)
    edu["Year"] = edu["YEAR"].astype(str)
    edu = pd.concat([edu, pbs.off_composition("edu25:", flt, years=(2017,)).rename(columns={"cat": "level", "value": "pop"})], ignore_index=True)
    fig = stacked_share_bar(edu, cat="Year", group="level", value="pop", order=EDU_LEVEL_ORDER,
                            color_discrete_map=EDU_COLORS, orientation="v")
    fig.update_layout(xaxis_title="Census Year", yaxis_title="Share of adults 25+ (%)")
    no = edu[edu["level"] == EDU_LEVEL_ORDER[0]].set_index("Year")["pop"] / edu.groupby("Year")["pop"].sum() * 100
    chart_box(fig, f"Adults (25+) with no or incomplete primary schooling fell from {no.iloc[0]:.0f}% ({no.index[0]}) to {no.iloc[-1]:.0f}% ({no.index[-1]})", note=WP)
    st.caption("ℹ️ 2017 from PBS Table 15 (adults 25+). PBS has not published attainment levels for 2023.")

with col10:
    srd = pd.concat([kpi_df[["Year", "sex_ratio"]], o_sr.reset_index().rename(columns={"value": "sex_ratio"})], ignore_index=True)
    fig = bar_chart(srd, x="Year", y="sex_ratio", label="num", height=380)
    fig.update_traces(marker_color="#1F6F8B", texttemplate="%{y:.0f}")
    fig.add_hline(y=100, line_dash="dot", line_color="#94A3B8", annotation_text="Balance (100)", annotation_position="bottom right")
    fig.update_layout(xaxis_title="Census Year", yaxis_title="Males per 100 females", showlegend=False)
    chart_box(fig, f"Sex ratio moved toward balance: {y_first['sex_ratio']:.0f} (1973) → {srd['sex_ratio'].iloc[-1]:.0f} ({srd['Year'].iloc[-1]}) males per 100 females", note=WP)

caveat_banner(
    f"<b>Key Takeaways:</b> Population grew <b>+{growth_pct:.0f}%</b> from 1973 to 1998; "
    f"urban share rose from <b>{y_first['urban_pct']:.1f}%</b> to <b>{y_last['urban_pct']:.1f}%</b>; "
    f"literacy reached <b>{y_last['lit_pct']:.1f}%</b> in 1998. "
    "<i>All figures are weighted (PERWT). FATA, GB & AJK are excluded; Islamabad is merged with Punjab; "
    "literacy is for age 10+, marital status for 15+ and attainment for 25+ in every year.</i>"
)


# ── The long view: IPUMS 1973–1998 + official PBS 2017 & 2023 ────────────────
from components.longview import long_view, first_last
from utils import pbs as _pbs
from utils.sql import rate as _rate, LIT10 as _LIT10, HHROW as _HHROW

section_header(6, "Pakistan 1973 → 2023", "Sample estimates joined with the official 2017 and 2023 census tables")

_flt_all = get_filter_clauses(use_year=False)
_c1, _c2 = st.columns(2)
with _c1:
    long_view([
        {"name": "Literacy, 10+", "sql": _rate("LIT = 2", _LIT10), "pbs": "lit10"},
        {"name": "Under 15", "sql": _rate("AGE < 15", "AGE < 999"), "pbs": "age_u15"},
        {"name": "Urban share", "sql": _rate("URBAN = 2", "1 = 1"), "pbs": _pbs.urban_share},
    ], _flt_all, lambda d: (f"Literacy: " + "{:.1f}%".format(first_last(d, "Literacy, 10+")[0]) + " in " + first_last(d, "Literacy, 10+")[2] + " → " + "{:.1f}%".format(first_last(d, "Literacy, 10+")[1]) + " in " + first_last(d, "Literacy, 10+")[3]) if first_last(d, "Literacy, 10+")[0] is not None else "Literacy", caveat="Literacy definitions are the same (10+, can read and write); 1973/1981 sample literacy deviates from official tables (see Education page).")
with _c2:
    long_view([
        {"name": "Population (millions)", "sql": "SUM(PERWT) / 1e6", "pbs": _pbs.pop_m},
    ], _flt_all, lambda d: (f"Population: " + "{:.0f}m".format(first_last(d, "Population (millions)")[0]) + " in " + first_last(d, "Population (millions)")[2] + " → " + "{:.0f}m".format(first_last(d, "Population (millions)")[1]) + " in " + first_last(d, "Population (millions)")[3]) if first_last(d, "Population (millions)")[0] is not None else "Population", fmt="M", y_title="Million people",
       caveat="Covers the same territory in every year: four provinces with Islamabad, excluding FATA/ex-FATA, GB and AJK.")
