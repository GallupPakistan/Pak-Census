# Dashboard Review — What Was Changed

Every page was run against the full data (22,988,414 rows) with different filters (each year, a single province, urban only). All pages load without errors.

## Errors in the numbers (fixed)

| Page | Problem | Fix |
|---|---|---|
| Labour & Work | The page **crashed**. Industry codes 111/114/120 were mislabelled or missing, so the treemap broke. | Industry labels corrected to IPUMS codes (111 Business & Real Estate, 112 Education, 113 Health, 114 Other Services, 120 Private Household). |
| Housing | **Kitchen and bathroom labels were wrong.** Code 10 is "No kitchen", not "Exclusive". Bath code 1 is "No bathroom", not "Yes". Roof code 13 is "Cement / sheet metal", not "Tile". | Labels corrected against IPUMS codebook. |
| Housing | Percentages were "% of people", but housing indicators are normally "% of households". | Now uses one record per household weighted by **HHWT**. |
| Marital Status | Marital status included children (in 1973 every age, in 1998 age 10+, in 1981 age 15+). This made "Never married ≈ 57–61%" mostly children, and the years were not comparable. | All marital figures now use **age 15+** in every year (never married: 24.6% → 31.2%). |
| Education | Attainment included 5-year-olds, so "None" was inflated. 1981 has no "< Primary" category, so the comparison was not like-for-like. | Attainment is now for **adults 25+**. "None" and "< Primary" are combined in every year. |
| Household | Household size per province was **unweighted** (raw counts). The KPI included people living in households with weight 0. | Both are now weighted (PERWT / HHWT) and exclude HHWT = 0. |
| Overview, Population, Geography, Education, Marital | With "All Years" selected, some "snapshot" charts **added 1973 + 1981 + 1998 together** (division population, province treemap, education by sex). | Snapshot charts now use the latest year (1998) when "All Years" is selected, and the title shows the year. |
| Population pyramid | Ages 80–99 produced four separate "80+" rows. | Grouped into a single 80+ bar. Axis ticks now also work for small selections. |
| Education, Marital, Household | Horizontal year bars still showed the **1973 / 1989 / 1997 axis bug**. | Year axis is now categorical in every chart. |
| Geography | "Largest division 42.3M" was hard-coded. The actual value is **44.1M**. | Calculated live from the data. |
| Cross-Year | Title said "literacy grew fastest". The data shows **population grew fastest** (index 217 vs literacy 164). | Title is now calculated from the data. |
| Overview | Note said "1981 literacy uses age 5+" but the code uses age 10+. | Note corrected. |
| Several | Titles like "Men led at every education level" and "Almost half under 15" were not true for all filters. | Titles now come from the data. |

## New visuals

- **Geography:** a Pakistan **division map** (12 IPUMS divisions; FATA, GB and AJK shown in grey) with a metric switch (population, urban %, literacy %, growth per year). Includes a ranking bar chart and an extended ranking table (1973/1981/1998 population, share, growth % per year, literacy). The map works without internet.
- **Housing:** 8 amenities, persons-per-room KPI, a composition chart (wall/roof/fuel/water/kitchen/bath/tenure by province), a rooms distribution and a crowding chart.
- **Household:** household size distribution (1973 vs 1998).
- **Labour:** participation by age & sex, and women's share in each occupation.
- **Marital:** "Women 20–24 ever married" KPI.
- **Data Availability** (previously table only): coverage matrix, sample vs weighted population chart, sampling rate and weight range.

## Files
- Changed: `utils/labels.py`, `utils/filters.py`, `utils/availability.py`, `ui/theme.py`, `charts/common.py`, all `pages/*.py` except `03_Urban_Rural.py`.
- New: `assets/pk_divisions.geojson` (division boundaries, approximate, built from geoBoundaries district shapes).

---

# Round 2 — 10+ visuals per page, data labels, weighting notes

- **Data labels on every chart:** % for shares/rates, M/K for counts, plain numbers for ratios and averages. Heatmap cells show values. Stacked bars hide labels that don't fit.
- **Weighting note under every chart:** "Weighted estimate · person weight (PERWT)", "household weight (HHWT)" or "Unweighted · raw sample records" (data-quality charts only).
- **10–11 charts per page (112 in total)**, each making a different point. Repeated stories were removed. For example, province literacy previously appeared on 4 pages, urbanization by province on 3 and sex ratio by province on 2; each now appears once.
- **Overview** = national headline trends only. Detail pages show breakdowns (province, division, sex, age, urban/rural). **Cross-Year** = size of change (population added, growth, density, gender gap, shifts).
- Titles are calculated from the data (e.g. "Married share fell most in Sindh; it rose slightly in Balochistan"), so they stay correct when filters change.
- New file `utils/sql.py` holds shared weighted formulas (literacy 10+, marital 15+, attainment 25+, households) so every page calculates indicators the same way.
- `assets/pk_divisions.geojson` now includes approximate division areas, used for the density map.

---

# Round 3 — CEO / donor-ready version

**New pages**
- **Executive Summary** (now the first page): bottom line + 10 quotable findings, each with its number and source, plus a "Quotable numbers" table (CSV download).
- **Then & Now (2017–2023):** IPUMS sample vs official PBS census tables (benchmark table), and official 1972–2023 trends (population, growth, urbanisation, literacy by sex, provinces, services, household size). Every chart links its PBS source.
- **Province Scorecard:** a transparent 0–100 development score (8 indicators, 1998), rank heatmap, gap to national average, gender parity index (1973–2023), division score map and ranking, inequality ratios, and official 2023 gaps.

**Credibility**
- Benchmark result: the 1998 sample matches official census tables on **12 of 12** indicators (within 1.5 points). 1973 and 1981 differ on literacy and population, so warnings now appear on literacy trend charts. Officially, literacy rose steadily: 21.7% → 26.2% → 43.9%.
- "1973" is labelled as the HED survey sample from the 1972 census round; coverage (excl. FATA, GB, AJK) is stated in the banner on every page.
- Household page warns that the 1973 household size is a survey-design effect.
- Every chart shows "Source: Gallup Pakistan analysis of IPUMS-International census microdata" plus its weighting. Official charts are marked as PBS figures.
- The Methodology & Disclaimer page (formerly Data Availability) holds definitions, the IPUMS citation, PBS credit and a draft disclaimer.

**Usability**
- A ⬇ CSV button under every chart downloads its numbers. Plotly's camera icon already saves the chart as a PNG.
- The sidebar is grouped into Headlines / Themes / Comparisons / About, and every page is visible.

**New files:** `utils/official.py` (official figures + sources + citation), `pages/0_Executive_Summary.py`, `pages/11_Then_and_Now.py`, `pages/12_Province_Scorecard.py`.

---

# Round 4 — Design & branding

- **Gallup Pakistan logo** appears in the banner, the sidebar, the footer and the browser tab icon (files: `assets/gallup_logo.png`, `assets/gallup_g.png`). The white background was removed so the logo sits cleanly on the green.
- **Colour scheme:** Pakistan green with Gallup gold as the accent (taken from the logo); a soft green-grey page background; white rounded cards with soft shadows.
- **Slim banner** on inner pages; the large banner appears only on the Executive Summary.
- **Numbered section headers** (01, 02, …) with a one-line description above each row of charts on every page.
- **Chart cards:** each title now sits inside its card with a gold marker; charts use white backgrounds and consistent margins.
- **KPI cards:** equal height, a green→gold side accent, and an automatic ▲/▼ change pill for "1973 → 1998" values.
- **Font:** Inter. Also styled banners, notes, the CSV button and tables, plus a branded footer on every page.
- **Mobile:** the banner stacks neatly on narrow screens.
- New file: `ui/brand.py` (logo helper).
