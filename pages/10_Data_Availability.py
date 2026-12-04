"""10. Data Availability — Variable × year coverage map, sample design and data notes."""

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from components.topbar import render_topbar
from components.cards import kpi_card, caveat_banner, year_filter_note, section_header
from utils.availability import get_availability_map, ALL_YEARS
from utils.db import run_query
from charts.common import bar_chart, chart_box, heatmap_chart, UNWEIGHTED, W_PERSON
from utils.official import IPUMS_CITATION, SOURCES
from utils.labels import PROVINCE_LABELS, URBAN_LABELS
from ui.theme import YEAR_COLORS

render_topbar(
    title="Methodology, Data & Disclaimer",
    subtitle="What each census collected, how the sample is weighted, how reliable it is, definitions, citation and disclaimer",
)
year_filter_note("none", "it describes the whole dataset (all years, provinces and areas).")

VAR_INFO = {
    "URBAN": ("Geography", "Urban / rural"),
    "GEOLEV1": ("Geography", "Province"),
    "GEOLEV2": ("Geography", "Division (12 harmonized)"),
    "AGE": ("Demography", "Age"),
    "SEX": ("Demography", "Sex"),
    "MARST": ("Demography", "Marital status"),
    "RELATE": ("Household", "Relation to head"),
    "HOUSEHOLD_STRUCTURE": ("Household", "Household grouping (size, headship)"),
    "RESIDENT": ("Household", "Residence status"),
    "LIT": ("Education", "Literacy"),
    "EDUCPK": ("Education", "Educational attainment"),
    "OWNERSHIPD": ("Housing", "Tenure (owned / rented)"),
    "ELECTRIC": ("Housing", "Electricity"),
    "WATSUP": ("Housing", "Water supply"),
    "FUELCOOK": ("Housing", "Cooking fuel"),
    "WALL": ("Housing", "Wall material"),
    "ROOF": ("Housing", "Roof material"),
    "ROOMS": ("Housing", "Number of rooms"),
    "KITCHEN": ("Housing", "Kitchen"),
    "BATH": ("Housing", "Bathroom"),
    "EMPSTAT": ("Work", "Employment status"),
    "LABFORCE": ("Work", "Labour force"),
    "CLASSWK": ("Work", "Class of worker"),
    "HRSWORK1": ("Work", "Hours worked"),
    "OCCISCO": ("Work", "Occupation (ISCO)"),
    "INDGEN": ("Work", "Industry"),
}
GROUP_ORDER = ["Geography", "Demography", "Household", "Education", "Housing", "Work"]

avail = get_availability_map()
rows = []
for var, yr_map in avail.items():
    grp, name = VAR_INFO.get(var, ("Other", var))
    rows.append({"Group": grp, "Variable": f"{name} ({var})", **{str(y): bool(yr_map.get(y)) for y in ALL_YEARS}})
av = pd.DataFrame(rows)
av["g"] = av["Group"].map({g: i for i, g in enumerate(GROUP_ORDER)}).fillna(99)
av = av.sort_values(["g", "Variable"]).drop(columns="g").reset_index(drop=True)

samp = run_query("""
    SELECT YEAR, COUNT(*) AS rows, SUM(PERWT) AS pop,
           MIN(PERWT) AS wmin, MAX(PERWT) AS wmax,
           SUM(CASE WHEN PERNUM = 1 THEN 1 ELSE 0 END) AS hh_rows
    FROM census GROUP BY YEAR ORDER BY YEAR
""")

all3 = int(av[[str(y) for y in ALL_YEARS]].all(axis=1).sum())
c1, c2, c3, c4 = st.columns(4)
with c1:
    kpi_card("Sample Records", f"{samp['rows'].sum():,.0f}", "Persons, all 3 years")
with c2:
    kpi_card("Variables Tracked", f"{len(av)}", f"{all3} available in all 3 years")
with c3:
    kpi_card("1998 Only", f"{int((av['1998'] & ~av['1973'] & ~av['1981']).sum())} variables", "Housing & residence")
with c4:
    kpi_card("1973 Only", f"{int((av['1973'] & ~av['1981'] & ~av['1998']).sum())} variables", "Work & occupation")

st.markdown("<br>", unsafe_allow_html=True)

section_header(1, "Coverage", "Which variables each census collected; sample vs population")
col1, col2 = st.columns([3, 2])

with col1:
    z = av[[str(y) for y in ALL_YEARS]].astype(int).values
    text = [["✓" if v else "—" for v in r] for r in z]
    fig = go.Figure(go.Heatmap(
        z=z, x=[str(y) for y in ALL_YEARS], y=[v.split(" (")[0] for v in av["Variable"]],
        customdata=[[f"{g} · {v}"] * len(ALL_YEARS) for g, v in zip(av["Group"], av["Variable"])],
        colorscale=[[0, "#F1F5F9"], [1, "#0B5D3B"]], showscale=False, xgap=3, ygap=3,
        text=text, texttemplate="%{text}", textfont=dict(size=13, color="#FFFFFF"),
        hovertemplate="%{customdata}<br>%{x}: %{text}<extra></extra>",
    ))
    fig.update_yaxes(autorange="reversed", type="category")
    fig.update_xaxes(type="category", side="top")
    fig.update_layout(height=max(420, 26 * len(av)), margin=dict(l=10, r=10, t=30, b=10))
    chart_box(fig, f"Only {all3} of {len(av)} variables can be compared across all three censuses", note="Variable coverage computed from the data")

with col2:
    samp["Year"] = samp["YEAR"].astype(str)
    samp["Sample (M rows)"] = samp["rows"] / 1e6
    samp["Population (M)"] = samp["pop"] / 1e6
    long = samp.melt(id_vars="Year", value_vars=["Sample (M rows)", "Population (M)"], var_name="Measure", value_name="Millions")
    fig2 = bar_chart(long, x="Year", y="Millions", color="Measure", barmode="group", height=360, label="M",
                     color_discrete_map={"Sample (M rows)": "#5FA8D3", "Population (M)": "#0B5D3B"})
    fig2.update_layout(xaxis_title="Census Year", yaxis_title="Millions", legend_title_text="")
    chart_box(fig2, "Person weights (PERWT) scale each sample up to the full population", note="Sample = unweighted rows; Population = weighted (PERWT)")

    samp["Sampling rate"] = 100.0 * samp["rows"] / samp["pop"]
    tbl = samp[["Year", "rows", "Population (M)", "Sampling rate", "wmin", "wmax"]].copy()
    tbl.columns = ["Year", "Sample rows", "Weighted pop (M)", "Sampling rate", "Min weight", "Max weight"]
    st.dataframe(
        tbl, hide_index=True, use_container_width=True,
        column_config={
            "Sample rows": st.column_config.NumberColumn(format="%d"),
            "Weighted pop (M)": st.column_config.NumberColumn(format="%.1f"),
            "Sampling rate": st.column_config.NumberColumn(format="%.1f%%"),
            "Min weight": st.column_config.NumberColumn(format="%.1f"),
            "Max weight": st.column_config.NumberColumn(format="%.1f"),
        },
    )

st.markdown("<br>", unsafe_allow_html=True)

# ── Row 2: sample rows by province + weight distribution 1981 ────────────────
section_header(2, "Sample design", "Sample size by province; spread of 1981 weights")
col3, col4 = st.columns(2)
with col3:
    sp = run_query("SELECT YEAR, GEOLEV1, COUNT(*) / 1e3 AS rows_k FROM census GROUP BY YEAR, GEOLEV1")
    sp["Province"] = sp["GEOLEV1"].map(PROVINCE_LABELS)
    sp["Year"] = sp["YEAR"].astype(str)
    fig = bar_chart(sp, x="Year", y="rows_k", color="Province", barmode="stack", label="K",
                    color_discrete_map={"Punjab & Islamabad": "#0B5D3B", "Sindh": "#1F8FC5", "KP (NWFP)": "#F2A03D", "Balochistan": "#8A94A6"})
    fig.update_layout(xaxis_title="Census Year", yaxis_title="Sample records (thousands)", legend_title_text="")
    chart_box(fig, "1998 has the largest sample: about 13.1 million person records", note=UNWEIGHTED)

with col4:
    wd = run_query("""
        SELECT CASE WHEN PERWT < 5 THEN '< 5' WHEN PERWT < 10 THEN '5–10' WHEN PERWT < 20 THEN '10–20'
                    WHEN PERWT < 50 THEN '20–50' WHEN PERWT < 100 THEN '50–100' ELSE '100+' END AS band,
               MIN(PERWT) AS lo, COUNT(*) AS n
        FROM census WHERE YEAR = 1981 GROUP BY band ORDER BY lo
    """)
    wd["Share of records (%)"] = 100.0 * wd["n"] / wd["n"].sum()
    fig = bar_chart(wd, x="band", y="Share of records (%)", label="pct", height=360)
    fig.update_traces(marker_color="#5FA8D3")
    fig.update_xaxes(categoryorder="array", categoryarray=wd["band"].tolist())
    fig.update_layout(xaxis_title="Person weight (PERWT) in 1981", yaxis_title="Share of 1981 records (%)", showlegend=False)
    chart_box(fig, "1981 weights vary widely: a few records stand for hundreds of people", note=UNWEIGHTED)

# ── Row 3: average 1981 weight by province & area + oversampling check ───────
section_header(3, "Weights and oversampling", "Average weights by area; how weighting corrects oversampled cities")
col5, col6 = st.columns(2)
with col5:
    aw = run_query("SELECT GEOLEV1, URBAN, AVG(PERWT) AS avg_w FROM census WHERE YEAR = 1981 GROUP BY GEOLEV1, URBAN")
    aw["Province"] = aw["GEOLEV1"].map(PROVINCE_LABELS)
    aw["Area"] = aw["URBAN"].map(URBAN_LABELS)
    fig = bar_chart(aw, x="Province", y="avg_w", color="Area", barmode="group", label="num",
                    color_discrete_map={"Rural": "#8A94A6", "Urban": "#0B5D3B"})
    fig.update_layout(xaxis_title="", yaxis_title="Average person weight, 1981", legend_title_text="")
    chart_box(fig, "Rural records in 1981 carry larger weights (each stands for more people)", note=UNWEIGHTED)

with col6:
    ov = run_query("""
        SELECT YEAR, 100.0 * AVG(CASE WHEN URBAN = 2 THEN 1.0 ELSE 0 END) AS unweighted,
               100.0 * SUM(CASE WHEN URBAN = 2 THEN PERWT ELSE 0 END) / SUM(PERWT) AS weighted
        FROM census GROUP BY YEAR ORDER BY YEAR
    """)
    ov["Year"] = ov["YEAR"].astype(str)
    ol = ov.melt(id_vars="Year", value_vars=["unweighted", "weighted"], var_name="Method", value_name="Urban share (%)")
    ol["Method"] = ol["Method"].map({"unweighted": "Raw sample rows", "weighted": "Weighted (PERWT)"})
    fig = bar_chart(ol, x="Year", y="Urban share (%)", color="Method", barmode="group", label="pct",
                    color_discrete_map={"Raw sample rows": "#CBD5E1", "Weighted (PERWT)": "#0B5D3B"})
    fig.update_layout(xaxis_title="Census Year", yaxis_title="Urban share (%)", legend_title_text="")
    r73 = ov.set_index("YEAR").loc[1973] if 1973 in ov["YEAR"].values else None
    t = "Urban share: raw rows vs weighted" if r73 is None else f"1973 oversampled cities: {r73['unweighted']:.0f}% of raw rows were urban, but the true (weighted) share was {r73['weighted']:.0f}%"
    chart_box(fig, t, note="Compares unweighted rows with PERWT-weighted estimates")

# ── Row 4: literacy weighted vs unweighted + households sample vs weighted ───
section_header(4, "Why weighting matters", "Weighted vs unweighted literacy; households in sample vs population")
col7, col8 = st.columns(2)
with col7:
    lw = run_query("""
        SELECT YEAR,
               100.0 * AVG(CASE WHEN LIT = 2 THEN 1.0 ELSE 0 END) AS unweighted,
               100.0 * SUM(CASE WHEN LIT = 2 THEN PERWT ELSE 0 END) / SUM(PERWT) AS weighted
        FROM census WHERE LIT IN (1, 2) AND AGE >= 10 AND AGE < 999 GROUP BY YEAR ORDER BY YEAR
    """)
    lw["Year"] = lw["YEAR"].astype(str)
    ll = lw.melt(id_vars="Year", value_vars=["unweighted", "weighted"], var_name="Method", value_name="Literacy (%)")
    ll["Method"] = ll["Method"].map({"unweighted": "Raw sample rows", "weighted": "Weighted (PERWT)"})
    fig = bar_chart(ll, x="Year", y="Literacy (%)", color="Method", barmode="group", label="pct",
                    color_discrete_map={"Raw sample rows": "#CBD5E1", "Weighted (PERWT)": "#0B5D3B"})
    fig.update_layout(xaxis_title="Census Year", yaxis_title="Literacy rate, age 10+ (%)", legend_title_text="")
    lw["gap"] = lw["unweighted"] - lw["weighted"]
    g = lw.sort_values("gap").iloc[-1]
    chart_box(fig, f"Why weights matter: unweighted {g['Year']} literacy would be overstated by {g['gap']:.1f} points", note="Compares unweighted rows with PERWT-weighted estimates")

with col8:
    hh = run_query("""
        SELECT YEAR, COUNT(*) / 1e6 AS sample_m, SUM(HHWT) / 1e6 AS weighted_m
        FROM census WHERE PERNUM = 1 AND HHWT > 0 AND YEAR IN (1973, 1998) GROUP BY YEAR ORDER BY YEAR
    """)
    hh["Year"] = hh["YEAR"].astype(str)
    hl = hh.melt(id_vars="Year", value_vars=["sample_m", "weighted_m"], var_name="Measure", value_name="Millions")
    hl["Measure"] = hl["Measure"].map({"sample_m": "Sample households", "weighted_m": "Weighted households (HHWT)"})
    fig = bar_chart(hl, x="Year", y="Millions", color="Measure", barmode="group", label="M2",
                    color_discrete_map={"Sample households": "#5FA8D3", "Weighted households (HHWT)": "#0B5D3B"})
    fig.update_layout(xaxis_title="Census Year (1981 has no households)", yaxis_title="Households (Millions)", legend_title_text="")
    chart_box(fig, "Household weights (HHWT) scale sampled households to all households", note="Sample = unweighted; weighted = HHWT")

# ── Row 5: unknown values + not-in-universe shares ───────────────────────────
section_header(5, "Data quality", "Unknown codes and records outside each indicator's universe")
col9, col10 = st.columns(2)
with col9:
    unk = run_query("""
        SELECT 'Age (999)' AS item, 100.0 * AVG(CASE WHEN AGE = 999 THEN 1.0 ELSE 0 END) AS pct FROM census WHERE YEAR = 1981
        UNION ALL SELECT 'Education (999), 1981', 100.0 * AVG(CASE WHEN EDUCPK = 999 THEN 1.0 ELSE 0 END) FROM census WHERE YEAR = 1981
        UNION ALL SELECT 'Relation to head (9), 1973', 100.0 * AVG(CASE WHEN RELATE = 9 THEN 1.0 ELSE 0 END) FROM census WHERE YEAR = 1973
        UNION ALL SELECT 'Occupation unknown (98), 1973', 100.0 * AVG(CASE WHEN OCCISCO = 98 THEN 1.0 ELSE 0 END) FROM census WHERE YEAR = 1973
        UNION ALL SELECT 'Industry unknown (999), 1973', 100.0 * AVG(CASE WHEN INDGEN = 999 THEN 1.0 ELSE 0 END) FROM census WHERE YEAR = 1973
        UNION ALL SELECT 'HH weight = 0, 1998', 100.0 * AVG(CASE WHEN HHWT = 0 THEN 1.0 ELSE 0 END) FROM census WHERE YEAR = 1998
    """)
    unk = unk.sort_values("pct")
    fig = bar_chart(unk, x="pct", y="item", orientation="h", label="pct2", height=360)
    fig.update_traces(marker_color="#E07A5F")
    fig.update_layout(xaxis_title="Share of that year's records (%)", yaxis_title="", showlegend=False)
    chart_box(fig, f"Unknown / unusable codes are rare (all under {unk['pct'].max() + 0.05:.1f}% of records)", note=UNWEIGHTED)

with col10:
    niu = run_query("""
        SELECT YEAR,
               100.0 * AVG(CASE WHEN LIT = 0 THEN 1.0 ELSE 0 END) AS "Literacy",
               100.0 * AVG(CASE WHEN EDUCPK = 0 THEN 1.0 ELSE 0 END) AS "Education",
               100.0 * AVG(CASE WHEN AGE < 15 THEN 1.0 ELSE 0 END) AS "Under 15 (excluded from marital)",
               100.0 * AVG(CASE WHEN AGE < 10 THEN 1.0 ELSE 0 END) AS "Under 10 (excluded from literacy)"
        FROM census GROUP BY YEAR
    """)
    niu["Year"] = niu["YEAR"].astype(str)
    nl = niu.melt(id_vars="Year", value_vars=[c for c in niu.columns if c not in ("YEAR", "Year")], var_name="Item", value_name="Share (%)")
    fig = heatmap_chart(nl, x="Year", y="Item", z="Share (%)", height=360, text_fmt=".1f")
    fig.update_layout(xaxis_title="Census Year", yaxis_title="", coloraxis_colorbar_title="% rows")
    chart_box(fig, "Share of records outside each indicator's universe (not asked / too young)", note=UNWEIGHTED)

caveat_banner(
    "<b>How to read the dashboard:</b> every indicator is weighted by PERWT (persons) or HHWT (households), never raw row counts. "
    "1981 weights are highly uneven (3.8 to 2,219), so 1981 estimates are less precise. 1981 has no household grouping, "
    "housing exists only for 1998 and work only for 1973. FATA, Gilgit-Baltistan and AJK are not in any sample; Islamabad is merged with Punjab. "
    "Source: IPUMS International, Minnesota Population Center."
)

# ── Definitions ──────────────────────────────────────────────────────────────
st.subheader("Definitions used throughout the dashboard")
st.markdown("""
| Indicator | Definition | Universe |
|---|---|---|
| Population | Sum of person weights (PERWT) | All persons |
| Literacy rate | Literate ÷ (literate + illiterate) | Age 10+ in every year |
| Marital status | Share of each status | Age 15+ in every year |
| Educational attainment, Matric+ | Highest level completed; Matric, Intermediate or Bachelor+ | Adults 25+ |
| Housing indicators | Share of households, weighted by HHWT | One record per household, 1998 only |
| Household size | Persons ÷ households (PERWT ÷ HHWT) | 1973 and 1998 (no households in 1981) |
| Labour force participation | In labour force ÷ population | Age 15+, 1973 only |
| Development score | Average of 8 indicators (0–100), see Province Scorecard | 1998 |
| Province | IPUMS harmonized province; Islamabad is included in Punjab | 4 provinces |
| 2017 & 2023 (official) | Sum of district counts ÷ sum of district bases from PBS district tables | 4 provinces + Islamabad; FATA in KP |
| Long-view charts (1973→2023) | Sample years weighted; 2017/2023 restricted to the sample's territory (Islamabad in Punjab, ex-FATA excluded) | Same territory in every year |
""")

# ── Official 2017 & 2023 census tables ───────────────────────────────────────
st.subheader("Official 2017 & 2023 census tables")
st.markdown("""
PBS has not released microdata for the 2017 (6th) or 2023 (7th) census, so these years come from PBS's **published district tables**
(137 districts in 2023, 135 in 2017). The tables were converted from PBS PDFs by public open-data projects
([2017](https://github.com/colincookman/pakistan_census), [2023](https://github.com/fahad-mirza/pakistan_census_2023_tables));
the 2017 housing tables (33, 35, 37) were re-read directly from the PBS PDFs because the converted versions were misaligned.
A duplicate Tando Muhammad Khan block in the 2023 Sindh tables was removed, and the 5–16 population for 15 districts missing from
2023 Table 13a was estimated from 5-year age groups (within ~1% where both exist).

**Checks against PBS headline figures:** population 207.68m (2017) and 241.49m (2023); literacy 58.92% and 60.65%;
female literacy 2023 52.84%; urban share 36.44% and 38.88%; out-of-school children 2023 25.37m (35.7%); households without a toilet 2023 12.9%
— all reproduced. Not comparable across 2017→2023: disability (new question set in 2023), drinking water inside/outside the home,
and lighting (solar listed separately only in 2023). The 2023 employment table is not yet included.
""")

# ── Citation & disclaimer ────────────────────────────────────────────────────
st.subheader("Citation & disclaimer")
st.markdown(f"""
**Data source (required citation).** {IPUMS_CITATION}

**Original data producer.** Population Census Organization / Pakistan Bureau of Statistics, Government of Pakistan
(1972 census round — Housing, Economic & Demographic Survey sample; 1981 and 1998 Population & Housing Censuses).

**Official figures.** 1972–2023 benchmark, "Then & Now" and "Census 2017 & 2023" figures are taken from published Pakistan Bureau of
Statistics tables and press releases (Pakistan Bureau of Statistics, 6th Population & Housing Census 2017 and 7th Population & Housing
Census 2023, district tables); each chart lists its source.

**Disclaimer (draft — edit as needed).** This dashboard presents Gallup Pakistan's analysis of harmonized census microdata samples
distributed by IPUMS-International. Estimates are weighted sample estimates and may differ from official census totals. The 1998 sample
matches published census tables closely; the 1973 and 1981 samples are less precise for some indicators (notably literacy and population totals),
and should be read as indicative. FATA, Gilgit-Baltistan and Azad Jammu & Kashmir are not covered by the samples. The views and interpretations
are those of Gallup Pakistan and do not represent IPUMS, the University of Minnesota or the Pakistan Bureau of Statistics. IPUMS-International
microdata are licensed for research use and may not be redistributed; only aggregated results are shown here.
""")
