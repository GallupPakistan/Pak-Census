"""Executive Summary — the 'so what': ten quotable findings, each with its number and source."""

import streamlit as st
import pandas as pd
from components.topbar import render_topbar
from components.cards import caveat_banner
from utils.db import run_query
from utils.labels import DIVISION_LABELS
from utils.sql import rate, LIT10, MAR15, HHROW
from utils.official import NATIONAL, PROVINCES, FACTS_2023, source_line

render_topbar(
    title="Executive Summary: Pakistan 1973 – 2023",
    subtitle="Ten findings from census microdata (1973–1998), set against the official 2017 and 2023 censuses",
    compact=False,
)

st.markdown(
    '<div class="filter-note">📅 <b>This page always shows national figures.</b> Sample findings use the 1998 census (which matches official tables on '
    '12 of 12 benchmark indicators); "now" figures are official PBS 2023 results.</div>',
    unsafe_allow_html=True,
)

# ── Numbers from the sample (national, weighted) ─────────────────────────────
s = run_query(f"""
    SELECT YEAR,
           {rate("AGE < 15", "AGE < 999")} AS under15,
           {rate("LIT = 2", LIT10 + " AND SEX = 1")} AS lit_m,
           {rate("LIT = 2", LIT10 + " AND SEX = 2")} AS lit_f,
           {rate("LIT = 2", LIT10 + " AND SEX = 2 AND URBAN = 1 AND GEOLEV1 = 586005")} AS lit_f_rural_bal,
           {rate("MARST IN (2, 3, 4)", MAR15 + " AND SEX = 2 AND AGE BETWEEN 20 AND 24")} AS f2024_ever,
           {rate("MARST IN (2, 3, 4)", MAR15 + " AND SEX = 2 AND AGE BETWEEN 20 AND 29 AND LIT = 2")} AS ever_lit,
           {rate("MARST IN (2, 3, 4)", MAR15 + " AND SEX = 2 AND AGE BETWEEN 20 AND 29 AND LIT = 1")} AS ever_illit,
           {rate("ROOMS <= 2", HHROW + " AND ROOMS BETWEEN 1 AND 6", w="HHWT")} AS rooms12
    FROM census GROUP BY YEAR ORDER BY YEAR
""").set_index("YEAR")
dl = run_query(f"""
    SELECT GEOLEV2, {rate("LIT = 2", LIT10)} AS lit FROM census WHERE YEAR = 1998 GROUP BY GEOLEV2 ORDER BY lit
""")
dl["Division"] = dl["GEOLEV2"].map(DIVISION_LABELS)
lo_div, hi_div = dl.iloc[0], dl.iloc[-1]
y98, y73 = s.loc[1998], s.loc[1973]
N, P = NATIONAL, PROVINCES

st.markdown(
    f'<div class="bottom-line"><b>Bottom line:</b> Pakistan has grown from {N[1972]["pop_m"]:.0f} million people in 1972 to '
    f'{N[2023]["pop_m"]:.0f} million in 2023 and is still growing at {N[2023]["growth"]}% a year. Literacy has improved steadily, '
    f'but in 2023 {FACTS_2023["out_of_school_5_16_m"]:.1f} million children aged 5–16 were out of school, women remain '
    f'{N[2023]["lit_m"] - N[2023]["lit_f"]:.0f} points behind men, and Balochistan lags the other provinces on almost every development measure.</div>',
    unsafe_allow_html=True,
)


def card(tag: str, stat: str, head: str, body: str, src: str) -> None:
    st.markdown(
        f'<div class="finding-card"><div class="finding-tag">{tag}</div><div class="finding-stat">{stat}</div>'
        f'<div class="finding-head">{head}</div><div class="finding-body">{body}</div>'
        f'<div class="finding-src">{src}</div></div>',
        unsafe_allow_html=True,
    )


A = '<span class="arrow">→</span>'
SAMPLE = "Source: Gallup Pakistan analysis of IPUMS-International census microdata (weighted)"
OFF = "Source: Pakistan Bureau of Statistics (official census tables)"

findings = [
    ("1 · Population", f"{N[1972]['pop_m']:.0f}M {A} {N[1998]['pop_m']:.0f}M {A} {N[2023]['pop_m']:.0f}M",
     "Pakistan's population has almost quadrupled in 50 years",
     f"Growth slowed to {N[2017]['growth']}% a year (1998–2017) but rose again to {N[2023]['growth']}% (2017–2023). "
     f"Balochistan is growing fastest ({P[2023]['Balochistan']['growth']}% a year).", OFF),
    ("2 · A young nation", f"{y98['under15']:.0f}% under 15",
     "Almost half of Pakistanis were children in 1998 — and still about 40% are",
     f"The 1998 sample (43%) matches the census exactly. In 2023, {FACTS_2023['under15_m']:.1f}M people were under 15 "
     f"(about {N[2023]['under15']:.0f}%), so schools, health and jobs face pressure for decades.", f"{SAMPLE} · {OFF}"),
    ("3 · Literacy", f"{N[1972]['lit']:.0f}% {A} {N[1998]['lit']:.0f}% {A} {N[2023]['lit']:.0f}%",
     "Literacy has nearly tripled, yet a third of school-age children are out of school",
     f"In 2023, {FACTS_2023['out_of_school_5_16_m']:.1f}M children aged 5–16 ({FACTS_2023['out_of_school_5_16_pct']:.0f}%) were not in school. "
     "The 1973 and 1981 samples misstate literacy, so official figures are used for the trend.", OFF),
    ("4 · Gender gap", f"{y98['lit_m']:.0f}% vs {y98['lit_f']:.0f}%",
     "Men were far more literate than women in 1998; the gap is narrowing slowly",
     f"By 2023 the gap was {N[2023]['lit_m']:.0f}% vs {N[2023]['lit_f']:.0f}%. In 1998, only {y98['lit_f_rural_bal']:.0f}% of rural women "
     "in Balochistan could read and write.", f"{SAMPLE} (1998) · {OFF} (2023)"),
    ("5 · Regional divide", f"{P[1998]['Balochistan']['lit']:.0f}% vs {P[1998]['Punjab']['lit']:.0f}%",
     "Balochistan's literacy in 2023 is still below Punjab's level 25 years earlier",
     f"Balochistan reached {P[2023]['Balochistan']['lit']:.0f}% in 2023 vs Punjab's {P[1998]['Punjab']['lit']:.0f}% in 1998. "
     f"At division level (1998), literacy ranged from {lo_div['lit']:.0f}% in {lo_div['Division']} to {hi_div['lit']:.0f}% in {hi_div['Division']}.",
     f"{OFF} · {SAMPLE}"),
    ("6 · Urbanization", f"{N[1981]['urban']:.0f}% {A} {N[1998]['urban']:.0f}% {A} {N[2023]['urban']:.0f}%",
     "Cities are growing twice as fast as villages",
     f"Urban population grew {FACTS_2023['urban_growth']}% a year in 2017–2023 vs {FACTS_2023['rural_growth']}% in rural areas. "
     f"Sindh is the most urban province ({P[2023]['Sindh']['urban']:.0f}%), KP the least ({P[2023]['KP (NWFP)']['urban']:.0f}%).", OFF),
    ("7 · Energy & services", f"Firewood: {N[1998]['wood_cook']:.0f}% {A} {N[2023]['wood_cook']:.0f}%",
     "More than half of homes still cook on firewood",
     f"Gas for cooking doubled ({N[1998]['gas_cook']:.0f}% → {N[2023]['gas_cook']:.0f}%) and grid electricity rose from {N[1998]['elec']:.0f}% to "
     f"{N[2023]['elec']:.0f}% of households, with another {FACTS_2023['solar_light_pct']:.0f}% now lighting with solar.", OFF),
    ("8 · Marriage", f"{y73['f2024_ever']:.0f}% {A} {y98['f2024_ever']:.0f}%",
     "Women were marrying later (women aged 20–24 ever married, 1973 → 1998) — literate women most of all",
     f"In 1998, {y98['ever_lit']:.0f}% of literate women aged 20–29 had married, compared with {y98['ever_illit']:.0f}% of illiterate women.",
     SAMPLE),
    ("9 · Crowded homes", f"{y98['rooms12']:.0f}% in 1–2 rooms",
     "Large families, small homes",
     f"The average household had {N[1998]['hh_size']} people in 1998 (sample and census agree) and {N[2023]['hh_size']} in 2023, "
     f"yet {y98['rooms12']:.0f}% of households lived in one or two rooms (1998).", f"{SAMPLE} · {OFF}"),
    ("10 · Data quality", "12 of 12",
     "The 1998 sample reproduces the official census",
     "On population, urban share, literacy (total, male, female), age structure, sex ratio, household size, electricity, cooking fuel and water, "
     "the 1998 sample is within 1.5 points of official tables. The 1973 and 1981 samples are less precise — see the Then & Now page.",
     "Benchmark: IPUMS sample vs PBS 1998 census tables"),
]

for i in range(0, len(findings), 2):
    cols = st.columns(2)
    for c, f in zip(cols, findings[i:i + 2]):
        with c:
            card(*f)

# ── What the districts show (1998 sample vs 2023 census, paired by name) ─────
from utils import district_insights as _di
try:
    H = _di.headline()
except Exception:
    H = None
if H:
    st.subheader("What the districts show")
    st.markdown(
        '<div class="filter-note">District findings compare the 1998 census sample with the 2023 census for the '
        f'{H["n_paired"]} districts that exist under the same name in both. Details, rankings and caveats are on the '
        '<b>District Insights</b> page.</div>', unsafe_allow_html=True)
    _top = ", ".join(f"{t['district']} ({t['y1998']:.0f}% {A} {t['y2023']:.0f}%)" for t in H["top"])
    _bot = ", ".join(f"{t['district']} ({t['y1998']:.0f}% {A} {t['y2023']:.0f}%)" for t in H["bottom"])
    dfind = [
        ("11 · Women's literacy", f"{H['fem20_1998']} {A} {H['fem20_2023']} districts",
         "Districts where fewer than 1 in 5 women can read have almost disappeared",
         f"In 1998, {H['fem20_1998']} of {H['fem20_1998_of']} districts had female literacy below 20%. "
         f"In 2023 only {H['fem20_2023']} of {H['fem20_2023_of']} did.", "District Insights page"),
        ("12 · The gap between districts", f"{H['gap_1998']:.0f} {A} {H['gap_2023']:.0f} points",
         "Every district moved up, but the gap between the best and worst did not close",
         f"The spread of literacy across districts was {H['std_1998']:.1f} points (standard deviation) in 1998 and "
         f"{H['std_2023']:.1f} in 2023. In 2023 literacy ranged from {H['low_2023_v']:.0f}% in {H['low_2023']} to "
         f"{H['high_2023_v']:.0f}% in {H['high_2023']}.", "District Insights page"),
        ("13 · Fastest and slowest", f"+{H['top'][0]['change']:.0f} vs +{H['bottom'][0]['change']:.0f} pts",
         "Literacy gains ranged from about 27 points to almost none",
         f"Biggest gains, 1998–2023: {_top}. Smallest: {_bot}. The typical district gained "
         f"{H['median_change']:.0f} points. Some small changes reflect redrawn boundaries.", "District Insights page"),
        ("14 · Light at home", f"{H['ele50_1998']} {A} {H['ele50_2023']} districts",
         "Solar, not only the grid, closed the lighting gap",
         f"In 1998, {H['ele50_1998']} of {H['ele50_1998_of']} districts had electricity in fewer than half of homes. "
         f"Counting solar, only {H['ele50_2023']} of {H['ele50_2023_of']} were below half in 2023; on grid electricity "
         "alone many Balochistan and KP districts still are.", "District Insights page"),
    ]
    for i in range(0, len(dfind), 2):
        cols = st.columns(2)
        for c, f in zip(cols, dfind[i:i + 2]):
            with c:
                card(*f)

# ── Quotable numbers table (with CSV download) ───────────────────────────────
st.subheader("Quotable numbers")
q = pd.DataFrame([
    {"Indicator": "Population (millions)", "1972": N[1972]["pop_m"], "1981": N[1981]["pop_m"], "1998": N[1998]["pop_m"], "2017": N[2017]["pop_m"], "2023": N[2023]["pop_m"], "Source": "PBS"},
    {"Indicator": "Annual growth rate (%)", "1972": None, "1981": None, "1998": N[1998]["growth"], "2017": N[2017]["growth"], "2023": N[2023]["growth"], "Source": "PBS"},
    {"Indicator": "Urban share (%)", "1972": None, "1981": N[1981]["urban"], "1998": N[1998]["urban"], "2017": N[2017]["urban"], "2023": N[2023]["urban"], "Source": "PBS"},
    {"Indicator": "Literacy 10+ (%)", "1972": N[1972]["lit"], "1981": N[1981]["lit"], "1998": N[1998]["lit"], "2017": N[2017]["lit"], "2023": N[2023]["lit"], "Source": "PBS"},
    {"Indicator": "Female literacy 10+ (%)", "1972": N[1972]["lit_f"], "1981": N[1981]["lit_f"], "1998": N[1998]["lit_f"], "2017": N[2017]["lit_f"], "2023": N[2023]["lit_f"], "Source": "PBS"},
    {"Indicator": "Household size (persons)", "1972": None, "1981": None, "1998": N[1998]["hh_size"], "2017": N[2017]["hh_size"], "2023": N[2023]["hh_size"], "Source": "PBS"},
    {"Indicator": "Households with electricity (%)", "1972": None, "1981": None, "1998": N[1998]["elec"], "2017": N[2017]["elec"], "2023": N[2023]["elec"], "Source": "PBS"},
    {"Indicator": "Firewood main cooking fuel (%)", "1972": None, "1981": None, "1998": N[1998]["wood_cook"], "2017": N[2017]["wood_cook"], "2023": N[2023]["wood_cook"], "Source": "PBS"},
    {"Indicator": "Women 20–24 ever married (%)", "1972": round(float(y73["f2024_ever"]), 1), "1981": round(float(s.loc[1981, "f2024_ever"]), 1), "1998": round(float(y98["f2024_ever"]), 1), "2017": None, "2023": None, "Source": "IPUMS sample (1972 col = 1973 sample)"},
])
st.dataframe(q, hide_index=True, use_container_width=True)
st.download_button("⬇ Download quotable numbers (CSV)", q.to_csv(index=False).encode("utf-8"), "pakistan_census_quotable_numbers.csv", "text/csv")
st.caption("Official sources: " + source_line("pbs72lit", "pbs81lit", "pbs98", "pbs98house", "dawn17", "pbs23t1", "pbs23info", "pbs23house"))

caveat_banner(
    "<b>How to cite:</b> Gallup Pakistan analysis of census microdata from IPUMS-International (Minnesota Population Center, University of Minnesota), "
    "originally collected by the Pakistan Bureau of Statistics; official 2017 and 2023 figures from PBS. Full citation and limitations are on the "
    "<i>Methodology &amp; Disclaimer</i> page."
)
