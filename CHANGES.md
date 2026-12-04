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


# Round 6 — Official 2017 & 2023 census data in every theme

PBS has not released 2017/2023 census microdata, so the official PBS district tables are used.

**New data:** `data_official/pbs_2017_2023.parquet` (+ CSV) — about 80 indicators for 135 districts (2017) and 137 districts (2023), by urban/rural and sex. Built by `tools/build_official_tables.py`.
- Sources: PBS district tables, converted from PDF by public open-data projects (2017: colincookman/pakistan_census; 2023: fahad-mirza/pakistan_census_2023_tables).
- Fixes during the build:
  - The 2017 housing tables 33, 35 and 37 were re-read from PBS's own PDFs because the converted CSVs were misaligned.
  - A duplicate Tando Muhammad Khan block in the 2023 Sindh tables was removed.
  - The Islamabad 2023 age-table column name was fixed.
  - The 5–16 population was estimated for 15 districts missing from Table 13a.
- Checked against PBS. All of these are reproduced:
  - Population: 207.68m (2017) and 241.49m (2023).
  - Literacy: 58.92% and 60.65%.
  - Female literacy 2023: 52.84%.
  - Urban share: 36.44% and 38.88%.
  - Out-of-school children 2023: 25.37m (35.7%).
  - Households with no toilet 2023: 12.9%.

**New page — Census 2017 & 2023 (Districts)** (under Headlines), with 16 charts:
- Population and growth by province.
- Age pyramid and age shares.
- Literacy by province and sex, and literacy change 2017→2023.
- Out-of-school children by sex.
- 2017 education levels.
- Marital status, mother tongue, religious minorities and disability (with a comparability warning).
- Housing change 2017→2023 and solar / no toilet / wood by province.
- District rankings for any indicator (highest/lowest).
- A district table with CSV download.
- Page filters: province, total/urban/rural, and an option to include ex-FATA districts.

**Every theme page now ends with "The long view, 1973 → 2023":** the weighted sample years (1973, 1981, 1998) joined with the official 2017 and 2023 values. Charts follow the sidebar province and area filters.
- For a like-for-like comparison, the 2017/2023 values cover the same territory as the sample: Islamabad is counted in Punjab and ex-FATA districts are excluded.
- Official points are drawn as diamonds on a gold band.
- Topics by page:
  - Overview: literacy, under-15 and urban share; population.
  - Population: age shares and sex ratio.
  - Geography: population and literacy by province.
  - Urban–Rural: urban share, and urban vs rural literacy.
  - Education: literacy by sex; never-schooled and out-of-school children.
  - Marriage: never married by sex; widowed and divorced women.
  - Household: household size.
  - Housing: electricity, gas and wood; ownership, one-room homes and bathrooms.
  - Labour: working by sex 1973→2017, and 2017 usual activity.

**Other changes**
- `utils/official.py`: filled the missing 2017 and 2023 figures (literacy by sex and area, under-15, fuels, tap water, province values). Corrected 2023 female literacy (52.84%, previously a rounded 54%) and the 2023 province literacy figures (exact values instead of rounded ones).
- Executive Summary quotable-numbers table now shows 2017 female literacy and firewood use.
- Methodology page: a new section on the official 2017/2023 tables, covering sources, fixes, checks and what is not comparable.
- Charts built only from PBS figures no longer show the IPUMS source line.

---



---

# Round 7 — 2017 & 2023 inside every chart

The official 2017 and 2023 census figures now appear inside the existing charts wherever PBS publishes a comparable number, not only in the separate "long view" section.

**New official indicators** (added to `tools/build_official_tables.py`):
- Literacy by age group: 2017 for all age groups; 2023 for ages 10–14 and 15–24.
- Attainment of adults 25+ and Matric+ adults 25+: 2017 only.
- Marital status by 5-year age group: 2017 and 2023.
- Relationship to the household head, and female household heads: 2017 and 2023.
- Usual activity by age group: 2017 only.
- Separate bathroom: 2017 and 2023.
- New file `assets/district_division.json` maps PBS districts to the 12 IPUMS divisions. The mapping was built by a spatial join with the division map; new districts were placed under the district they were split from.

**Charts updated, page by page:**
- **Overview:** KPIs now run 1973 → 2023. Updated charts:
  - Population bars and province lines.
  - Growth periods, now including 1998–2017 and 2017–2023.
  - Urban/rural population and literacy by sex.
  - Age bands and marital status.
  - Attainment (adds 2017) and sex ratio.
- **Population & Age-Sex:**
  - The pyramid now has a year selector covering 2017 and 2023.
  - KPIs extended to 2023, including approximate mean age.
  - Growth by age band adds 2017→23.
  - Dependency, sex ratio by province and by age, mean age, child share, youth, women 15–49 and the child–woman ratio all include 2017/2023.
- **Geography:** a new selector switches the division charts to 2017 or 2023. It covers the map, urban share, literacy, sex ratio, children, household size, electricity and growth. 2023 shows out-of-school children in place of Matric+. Population bars and the ranking table now include 2017 and 2023.
- **Urban–Rural:**
  - KPIs extended to 2023.
  - Province urbanization lines run to 2023.
  - Growth adds 2017–2023.
  - Urban/rural literacy, urban share by age, sex ratio by area, urban population by province and household size by area all include the new years.
- **Education:**
  - KPIs extended to 2023.
  - The province dumbbell now runs 1973 → 2023, with a 1998 marker.
  - Updated charts:
    - Female literacy heatmap.
    - Literacy by age (adds 2017).
    - Matric+ by province (adds 2017).
    - Number of literate people.
    - Graduates (adds 2017).
    - Literacy of children aged 10–14.
- **Marital Status:**
  - KPIs extended to 2023.
  - Married share by province, women 20–24 ever married, men 25–29 never married, divorce by sex and married women 15–49 all include the new years.
- **Household & Family:** KPIs extended to 2023. Household size and number of households by province, female heads (overall and by province), relationship to the head and children per household all include the new years.
- **Housing:**
  - The amenity ranking compares 1998, 2017 and 2023.
  - Urban–rural chart adds 2023 markers.
  - The province heatmap shows 1998 and 2023 side by side.
  - Fuel mix adds 2023, walls and roofs add 2017, and tenure adds 2017/2023.
  - Rooms adds 2023, split by urban and rural.
- **Labour:**
  - KPIs show 1973 → 2017.
  - Employment status by sex, participation by age, participation by province and unemployment by age add 2017.
- **Cross-Year Comparison:**
  - The scorecard now covers 1973 to 2023.
  - Updated charts:
    - Index chart.
    - Population added by period and growth by period, now including 1998–2017 and 2017–2023.
    - Density.
    - Gender gap.
    - Changes in province share.
    - Never-married change.
    - Population added by age band.
    - Matric+ adults added.
    - Urban/rural population added.
- **Province Scorecard:** a new selector switches the scorecard to 2023, using official data for provinces and divisions.

**Not available from PBS**, so these stay on the sample years:
- Hours worked, occupation, industry and class of worker.
- Crowding (persons per room) and the count of core services.
- Elderly or absent household members.
- 2023 attainment levels and the 2023 employment table.

---
