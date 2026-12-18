"""11. Then & Now — how the sample compares with official census tables, and where Pakistan is in 2017/2023."""

import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from components.topbar import render_topbar
from components.cards import kpi_card, caveat_banner, warning_banner, year_filter_note, section_header
from utils.db import run_query
from utils.official import NATIONAL, PROVINCES, FACTS_2023, SOURCES, source_line
from utils.sql import rate, LIT10, HHROW
from ui.theme import PROV_COLORS, SEX_COLORS
from charts.common import bar_chart, line_chart, chart_box, OFFICIAL

render_topbar(
    title="Then & Now: Official Census Benchmarks (1972 – 2023)",
    subtitle="How the census sample compares with official PBS tables, and how Pakistan has changed through the 2017 and 2023 censuses",
)
from utils import districts as _dd
if _dd.selected():
    st.info(f"This page compares provinces, so the district filter ({_dd.selected()['district']}) "
            "is not applied here. Pages under Themes and the Census 2023 Detail pages use it.")
year_filter_note("none", "this page uses national and provincial official figures, plus national sample estimates for comparison.")

CY = {"1972": "#CBD5E1", "1973": "#B8C2CC", "1981": "#5FA8D3", "1998": "#0B5D3B", "2017": "#F2A03D", "2023": "#E07A5F"}
PROVS = ["Punjab", "Sindh", "KP (NWFP)", "Balochistan"]
PCOL = {"Punjab": PROV_COLORS["Punjab & Islamabad"], "Sindh": PROV_COLORS["Sindh"], "KP (NWFP)": PROV_COLORS["KP (NWFP)"], "Balochistan": PROV_COLORS["Balochistan"]}

# ── IPUMS national estimates used for the benchmark (no sidebar filters) ──────
ip = run_query(f"""
    SELECT YEAR,
           SUM(PERWT) / 1e6 AS pop_m,
           {rate("URBAN = 2", "TRUE")} AS urban,
           {rate("LIT = 2", LIT10)} AS lit,
           {rate("LIT = 2", LIT10 + " AND SEX = 1")} AS lit_m,
           {rate("LIT = 2", LIT10 + " AND SEX = 2")} AS lit_f,
           100.0 * SUM(CASE WHEN SEX = 1 THEN PERWT ELSE 0 END) / NULLIF(SUM(CASE WHEN SEX = 2 THEN PERWT ELSE 0 END), 0) AS sex_ratio,
           {rate("AGE < 15", "AGE < 999")} AS under15,
           SUM(CASE WHEN HHWT > 0 THEN PERWT ELSE 0 END) / NULLIF(SUM(CASE WHEN {HHROW} THEN HHWT ELSE 0 END), 0) AS hh_size,
           {rate("ELECTRIC = 1", HHROW + " AND ELECTRIC IN (1, 2)", w="HHWT")} AS elec,
           {rate("FUELCOOK = 30", HHROW + " AND FUELCOOK IN (30, 42, 51, 70)", w="HHWT")} AS gas_cook,
           {rate("FUELCOOK = 51", HHROW + " AND FUELCOOK IN (30, 42, 51, 70)", w="HHWT")} AS wood_cook,
           {rate("WATSUP IN (11, 14)", HHROW + " AND WATSUP IN (11, 14, 20)", w="HHWT")} AS piped_water
    FROM census GROUP BY YEAR ORDER BY YEAR
""").set_index("YEAR")
ip.loc[1981, "hh_size"] = float("nan")  # no household grouping in 1981

PAIRS = [(1973, 1972), (1981, 1981), (1998, 1998)]
IND = [
    ("Population (millions)†", "pop_m", "M"), ("Urban share (%)", "urban", "%"), ("Literacy 10+ (%)", "lit", "%"),
    ("Male literacy (%)", "lit_m", "%"), ("Female literacy (%)", "lit_f", "%"), ("Sex ratio (M per 100 F)", "sex_ratio", ""),
    ("Population under 15 (%)", "under15", "%"), ("Household size", "hh_size", ""), ("Electricity, households (%)", "elec", "%"),
    ("Gas for cooking (%)", "gas_cook", "%"), ("Wood for cooking (%)", "wood_cook", "%"), ("Piped water (%)", "piped_water", "%"),
]

rows = []
for label, key, unit in IND:
    for ys, yo in PAIRS:
        o = NATIONAL[yo].get(key)
        s = ip.loc[ys, key] if ys in ip.index else None
        if o is None or s is None or pd.isna(s):
            continue
        diff = s - o
        rel = abs(diff) / o * 100 if o else 0
        tol = 3.0 if key == "pop_m" else 1.5
        ok = (rel <= 5) if key == "pop_m" else (abs(diff) <= tol)
        rows.append({"Indicator": label, "Census": f"{yo}" if ys == yo else f"{yo} (sample {ys})",
                     "Sample estimate": round(float(s), 1), "Official (PBS)": o, "Difference": round(float(diff), 1),
                     "Agreement": "✅ Close" if ok else "⚠️ Differs"})
bench = pd.DataFrame(rows)
b98 = bench[bench["Census"] == "1998"]
n_ok98 = int((b98["Agreement"] == "✅ Close").sum())

c1, c2, c3, c4, c5 = st.columns(5)
with c1:
    kpi_card("1998 Sample vs Official", f"{n_ok98} of {len(b98)} match", "Within 1.5 points (≈5% for population)")
with c2:
    kpi_card("Population 2023 (official)", f"{NATIONAL[2023]['pop_m']:.1f}M", f"1998: {NATIONAL[1998]['pop_m']:.1f}M · growth {NATIONAL[2023]['growth']}%/yr")
with c3:
    kpi_card("Literacy 10+ (official)", f"{NATIONAL[1998]['lit']:.1f}% → {NATIONAL[2023]['lit']:.1f}%", "1998 → 2023")
with c4:
    kpi_card("Urban Share (official)", f"{NATIONAL[1998]['urban']:.1f}% → {NATIONAL[2023]['urban']:.1f}%", "1998 → 2023")
with c5:
    kpi_card("Out-of-School 5–16 (2023)", f"{FACTS_2023['out_of_school_5_16_m']:.1f}M", f"{FACTS_2023['out_of_school_5_16_pct']:.1f}% of children 5–16")

st.markdown("<br>", unsafe_allow_html=True)

# ── Benchmark table ──────────────────────────────────────────────────────────
st.subheader("How reliable is the sample? Sample estimates vs official census tables")
st.dataframe(bench, hide_index=True, use_container_width=True,
             column_config={"Official (PBS)": st.column_config.NumberColumn(format="%.2f"),
                            "Sample estimate": st.column_config.NumberColumn(format="%.1f"),
                            "Difference": st.column_config.NumberColumn(format="%+.1f")})
st.caption("† Official population totals include FATA (≈2.5–3.2M), which the sample excludes, so sample totals are expected to be lower. "
           "Sources: " + source_line("pbs72lit", "pbs81lit", "wiki_demog", "pbs98", "pbs98hh", "pbs98house"))
caveat_banner(
    f"<b>Verdict:</b> the <b>1998</b> sample reproduces the official census closely ({n_ok98} of {len(b98)} indicators within 1.5 points), "
    "so 1998 levels can be quoted with confidence. The <b>1973</b> (HED survey) and <b>1981</b> samples differ from the official tables on literacy "
    "and population size, so use them for broad direction only and quote official figures for those years."
)

# ── Row 1: 1998 benchmark chart + literacy official vs sample ─────────────────
section_header(1, "Sample vs official", "How the 1998 sample matches the census; literacy across all censuses")
col1, col2 = st.columns(2)
with col1:
    pct = b98[~b98["Indicator"].str.startswith(("Population (", "Sex ratio", "Household size"))]
    bl = pct.melt(id_vars="Indicator", value_vars=["Sample estimate", "Official (PBS)"], var_name="Source", value_name="Percent")
    fig = bar_chart(bl, x="Percent", y="Indicator", color="Source", barmode="group", orientation="h", label="pct", height=520,
                    color_discrete_map={"Sample estimate": "#0B5D3B", "Official (PBS)": "#CBD5E1"})
    fig.update_yaxes(categoryorder="array", categoryarray=pct["Indicator"].tolist()[::-1])
    fig.update_layout(xaxis_title="Percent", yaxis_title="", legend_title_text="")
    chart_box(fig, "In 1998 the sample and the official census agree almost point for point",
              note="Sample: weighted census sample estimate · Official: PBS 1998 census tables")

with col2:
    lo = pd.DataFrame([{"Year": str(y), "Literacy (%)": NATIONAL[y]["lit"], "Source": "Official census (PBS)"} for y in (1972, 1981, 1998, 2017, 2023)])
    ls = pd.DataFrame([{"Year": str(y), "Literacy (%)": ip.loc[y, "lit"], "Source": "census sample"} for y in (1973, 1981, 1998)])
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=lo["Year"], y=lo["Literacy (%)"], mode="lines+markers+text", name="Official census (PBS)",
                             text=[f"{v:.1f}%" for v in lo["Literacy (%)"]], textposition="top center", line=dict(color="#0B5D3B", width=3)))
    fig.add_trace(go.Scatter(x=ls["Year"], y=ls["Literacy (%)"], mode="markers+text", name="census sample",
                             text=[f"{v:.1f}%" for v in ls["Literacy (%)"]], textposition="bottom center",
                             marker=dict(color="#E07A5F", size=12, symbol="diamond")))
    fig.update_xaxes(type="category", categoryorder="array", categoryarray=["1972", "1973", "1981", "1998", "2017", "2023"])
    fig.update_layout(xaxis_title="Census year", yaxis_title="Literacy rate, age 10+ (%)", height=520,
                      legend=dict(orientation="h", yanchor="top", y=-0.2, xanchor="center", x=0.5))
    chart_box(fig, f"Officially, literacy has risen in every census, from {NATIONAL[1972]['lit']}% (1972) to {NATIONAL[2023]['lit']}% (2023)",
              note="Line: official PBS census tables · Diamonds: weighted census sample estimates")

# ── Row 2: population 1972→2023 + growth rate ────────────────────────────────
section_header(2, "Population growth 1972–2023", "Total population and annual growth rate")
col3, col4 = st.columns(2)
with col3:
    pp = pd.DataFrame([{"Year": str(y), "Population (M)": NATIONAL[y]["pop_m"]} for y in (1972, 1981, 1998, 2017, 2023)])
    fig = bar_chart(pp, x="Year", y="Population (M)", label="M")
    fig.update_traces(marker_color=[CY[y] for y in pp["Year"]])
    fig.update_layout(xaxis_title="Census year", yaxis_title="Population (Millions)", showlegend=False)
    chart_box(fig, f"Pakistan's population has almost quadrupled in 50 years: {NATIONAL[1972]['pop_m']:.0f}M → {NATIONAL[2023]['pop_m']:.0f}M", note=OFFICIAL)

with col4:
    gr = pd.DataFrame([{"Period": p_, "Growth (% per year)": NATIONAL[y]["growth"]} for p_, y in (("1981–1998", 1998), ("1998–2017", 2017), ("2017–2023", 2023))])
    fig = bar_chart(gr, x="Period", y="Growth (% per year)", label="pa")
    fig.update_traces(marker_color=["#0B5D3B", "#F2A03D", "#E07A5F"])
    fig.update_layout(xaxis_title="", yaxis_title="Average annual growth (%)", showlegend=False)
    chart_box(fig, f"Growth slowed to {NATIONAL[2017]['growth']}% but picked up again to {NATIONAL[2023]['growth']}% a year in 2017–2023", note=OFFICIAL)

# ── Row 3: urbanisation + literacy by sex ────────────────────────────────────
section_header(3, "Urbanization and literacy by sex", "Urban share and the gender gap in literacy")
col5, col6 = st.columns(2)
with col5:
    uu = pd.DataFrame([{"Year": str(y), "Urban share (%)": NATIONAL[y]["urban"]} for y in (1981, 1998, 2017, 2023)])
    fig = line_chart(uu, x="Year", y="Urban share (%)", label="pct")
    fig.update_traces(line_color="#0B5D3B")
    fig.update_layout(xaxis_title="Census year", yaxis_title="Urban share of population (%)", showlegend=False)
    chart_box(fig, f"Urban share rose from {NATIONAL[1981]['urban']}% to {NATIONAL[2023]['urban']}%; cities now grow {FACTS_2023['urban_growth']}%/yr vs {FACTS_2023['rural_growth']}% in villages", note=OFFICIAL)

with col6:
    lm = []
    for y in (1972, 1981, 1998, 2023):
        for sex, k in (("Male", "lit_m"), ("Female", "lit_f")):
            if NATIONAL[y].get(k) is not None:
                lm.append({"Year": str(y), "Sex": sex, "Literacy (%)": NATIONAL[y][k]})
    lm = pd.DataFrame(lm)
    fig = bar_chart(lm, x="Year", y="Literacy (%)", color="Sex", barmode="group", color_discrete_map=SEX_COLORS, label="pct")
    fig.update_layout(xaxis_title="Census year", yaxis_title="Literacy rate, age 10+ (%)", legend_title_text="")
    chart_box(fig, f"The gender gap is narrowing but still {NATIONAL[2023]['lit_m'] - NATIONAL[2023]['lit_f']:.0f} points in 2023 ({NATIONAL[2023]['lit_m']:.0f}% vs {NATIONAL[2023]['lit_f']:.0f}%)", note=OFFICIAL)

# ── Row 4: province population + province literacy ───────────────────────────
section_header(4, "Provinces: population and literacy", "1998, 2017 and 2023 official figures")
col7, col8 = st.columns(2)
with col7:
    pv = pd.DataFrame([{"Province": p_, "Year": str(y), "Population (M)": PROVINCES[y][p_]["pop_m"]} for y in (1998, 2017, 2023) for p_ in PROVS])
    fig = bar_chart(pv, x="Province", y="Population (M)", color="Year", barmode="group", color_discrete_map=CY, label="M")
    fig.update_layout(xaxis_title="", yaxis_title="Population (Millions)", legend_title_text="")
    chart_box(fig, f"Punjab alone has {PROVINCES[2023]['Punjab']['pop_m']:.0f}M people (2023); Balochistan grew fastest at {PROVINCES[2023]['Balochistan']['growth']}% a year", note=OFFICIAL)
    st.caption("KP 2017/2023 include merged FATA; Punjab excludes Islamabad. " + source_line("pbs98", "br17", "pbs23press"))

with col8:
    pl = pd.DataFrame([{"Province": p_, "Year": str(y), "Literacy (%)": PROVINCES[y][p_]["lit"]} for y in (1998, 2017, 2023) for p_ in PROVS if PROVINCES[y][p_].get("lit") is not None])
    fig = bar_chart(pl, x="Province", y="Literacy (%)", color="Year", barmode="group", color_discrete_map=CY, label="pct0")
    fig.update_layout(xaxis_title="", yaxis_title="Literacy rate, age 10+ (%)", legend_title_text="")
    chart_box(fig, f"Balochistan's literacy ({PROVINCES[2023]['Balochistan']['lit']:.0f}% in 2023) is still below Punjab's level in 1998 ({PROVINCES[1998]['Punjab']['lit']:.0f}%)", note=OFFICIAL)
    st.caption("2017 KP literacy excludes FATA (FATA: 36.1%). 2023 provincial literacy as published in PBS infographics (rounded). " + source_line("pbs98", "br17", "pbs23info"))

# ── Row 5: provincial urban share + household services ───────────────────────
section_header(5, "Provinces: urbanization; household services", "Urban share by province; electricity and cooking fuel")
col9, col10 = st.columns(2)
with col9:
    pu = pd.DataFrame([{"Province": p_, "Year": str(y), "Urban share (%)": PROVINCES[y][p_]["urban"]} for y in (1998, 2023) for p_ in PROVS])
    fig = bar_chart(pu, x="Province", y="Urban share (%)", color="Year", barmode="group", color_discrete_map=CY, label="pct0")
    fig.update_layout(xaxis_title="", yaxis_title="Urban share of population (%)", legend_title_text="")
    chart_box(fig, f"Sindh remains the most urban province ({PROVINCES[2023]['Sindh']['urban']:.0f}% in 2023); KP the least ({PROVINCES[2023]['KP (NWFP)']['urban']:.0f}%)", note=OFFICIAL)

with col10:
    sv = []
    for y, src in ((1998, "1998"), (2017, "2017"), (2023, "2023")):
        for lab, k in (("Electricity (lighting)", "elec"), ("Gas / LPG for cooking", "gas_cook"), ("Firewood for cooking", "wood_cook")):
            v = NATIONAL[y].get(k)
            if v is not None:
                sv.append({"Service": lab, "Year": src, "Households (%)": v})
    sv = pd.DataFrame(sv)
    fig = bar_chart(sv, x="Service", y="Households (%)", color="Year", barmode="group", color_discrete_map=CY, label="pct0")
    fig.update_layout(xaxis_title="", yaxis_title="Share of households (%)", legend_title_text="")
    chart_box(fig, f"Gas cooking doubled (20% → 42%) but more than half of homes still cook on firewood ({NATIONAL[2023]['wood_cook']:.0f}%) in 2023", note=OFFICIAL)
    st.caption(f"2023 electricity excludes the {FACTS_2023['solar_light_pct']}% of households lighting with solar panels. " + source_line("pbs98house", "dawn23", "pbs23house"))

# ── Row 6: household size ────────────────────────────────────────────────────
section_header(6, "Household size", "Average household size 1998–2023")
hs = pd.DataFrame([{"Area": "Pakistan", "Year": str(y), "Persons": NATIONAL[y]["hh_size"]} for y in (1998, 2017, 2023)] +
                  [{"Area": p_, "Year": "2023", "Persons": PROVINCES[2023][p_]["hh_size"]} for p_ in PROVS])
fig = bar_chart(hs, x="Area", y="Persons", color="Year", barmode="group", color_discrete_map=CY, label="num", height=340)
fig.update_layout(xaxis_title="", yaxis_title="Average household size (persons)", legend_title_text="")
chart_box(fig, f"Households are slowly getting smaller ({NATIONAL[1998]['hh_size']} → {NATIONAL[2023]['hh_size']}); KP's remain the largest ({PROVINCES[2023]['KP (NWFP)']['hh_size']})", note=OFFICIAL)

warning_banner(
    "<b>About these figures:</b> 1972–2023 values on this page are taken from published PBS tables and press releases (links under each chart), "
    "not computed from the census sample. Definitions and coverage changed between censuses (e.g. FATA merged into KP after 2017; the 2023 literacy "
    "definition was not published with the results), so small differences should not be over-interpreted."
)
