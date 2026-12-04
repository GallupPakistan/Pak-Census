PAKISTAN CENSUS DASHBOARD — Gallup Pakistan
=============================================

An interactive Streamlit dashboard that analyses Pakistan census microdata
(1973, 1981, 1998) from IPUMS-International and compares it with the
official PBS census figures for 2017 and 2023.


1. WHAT IS INSIDE
-----------------
15 pages, grouped in the sidebar:

HEADLINES
  - Executive Summary        Bottom line, 10 quotable findings, and a table of quotable numbers
  - Overview                 National headline trends 1973-1998
  - Then & Now (2017-2023)   Sample vs official census tables; official trends 1972-2023
  - Census 2017 & 2023       Official PBS tables: provinces, 137 districts, people and housing,
    (Districts)              district rankings and a downloadable district table

THEMES
  - Population & Age-Sex     Pyramid, dependency, sex ratio, youth, fertility signals
  - Geography                Division density map, growth, education and services by division
  - Urban-Rural              Urbanization, urban-rural gaps
  - Education & Literacy     Literacy by province, age and sex; attainment; graduates
  - Marital Status           Age at marriage, early marriage, widowhood, divorce (age 15+)
  - Household & Family       Household size, headship, family structure (1973 & 1998)
  - Housing & Amenities      Electricity, water, fuel, construction, crowding (1998 only)
  - Labour & Work            Participation, occupations, industries, hours (1973 only)

COMPARISONS
  - Cross-Year Comparison    How much changed between censuses
  - Province Scorecard       Development score, ranks, gender parity, regional gaps

ABOUT
  - Methodology & Disclaimer Data coverage, weights, data quality, definitions, citation

2017 and 2023 (official PBS census tables) appear inside the theme charts wherever PBS
published a comparable figure, and every theme page ends with a "long view" (1973 -> 2023).
Geography and Province Scorecard have a selector to switch the division/province charts
to 2017 or 2023; the population pyramid has its own year selector.

Every chart shows data labels, a source/weighting note, and a "CSV" button
to download its numbers. The camera icon on each chart saves it as a PNG.


2. HOW TO RUN (Windows, Anaconda Prompt)
----------------------------------------
  cd "C:\Users\DEV\Desktop\pak_census (2)\pak_census"
  pip install -r requirements.txt        (first time only)
  streamlit run app.py

The dashboard opens at http://localhost:8501
Stop it with Ctrl + C. After code changes, restart it and press
Ctrl + Shift + R in the browser.


3. SIDEBAR FILTERS
------------------
  Census Year   Applies only to single-year charts (the year is shown in the title).
                With "All Years", those charts show 1998. Trend charts always show all years.
  Province      KP (NWFP), Punjab & Islamabad, Sindh, Balochistan.
  Area          All / Urban / Rural.

A note under the banner on each page explains how the filters behave there.
Housing (1998 only), Labour (1973 only), Cross-Year, Then & Now, Scorecard,
Executive Summary and Methodology have fixed years by design.


4. DATA
-------
Sample microdata: data/pak_census_*.parquet (7 files, 22,988,414 person records, 39 columns)

  1973   1,453,332 records   HED survey sample from the 1972 census round
  1981   8,433,058 records   Population Census (no household grouping)
  1998  13,102,024 records   Population & Housing Census (10% sample)

Coverage: 4 provinces and 12 harmonized divisions. FATA, Gilgit-Baltistan
and AJK are not in the sample. Islamabad is included in Punjab.

Official figures (1972-2023) are stored in utils/official.py, with a source
link for every number (PBS tables, press releases and infographics).

Official 2017 and 2023 census tables: data_official/pbs_2017_2023.parquet (+ .csv)
  - Built by tools/build_official_tables.py from PBS district tables
    (2017: 135 districts, 2023: 137 districts), about 80 indicators:
    population, age, marital status, literacy, schooling, out-of-school children,
    work (2017), disability, religion, mother tongue and housing.
  - Each row is a district count with its base, so province and national values
    are sums of districts. Checked against PBS: population 207.68m / 241.49m,
    literacy 58.92% / 60.65%, out-of-school children 2023 25.37m.
  - These are published aggregates, so (unlike data/) they can be shared and pushed.
  - To rebuild: python tools/build_official_tables.py <pakistan_census repo> <pakistan_census_2023_tables repo>


5. METHOD (KEY RULES)
---------------------
  - All sample figures are weighted: PERWT for persons, HHWT for households.
    Raw row counts are never used as estimates.
  - Literacy: age 10+ in every year. Marital status: age 15+.
    Educational attainment: adults 25+.
  - Housing indicators are shares of households (one record per household, HHWT).
  - Development score (Scorecard): the average of 8 indicators from 1998, on a 0-100 scale.
  - Code labels follow the IPUMS-International harmonized codebook.

Data quality: the 1998 sample matches official 1998 census tables on 12 of 12
benchmark indicators (within 1.5 points). The 1973 and 1981 samples differ
from official tables on literacy and population totals, so use them for
broad direction only (see the Then & Now page).


6. FOLDER STRUCTURE
-------------------
  app.py              Entry point: page setup, navigation, footer
  pages/              15 dashboard pages
  charts/common.py    Chart builders (labels, cards, CSV download, division map)
  components/         Banner, sidebar, KPI cards, section headers, notes
  utils/db.py         DuckDB query layer over the parquet files
  utils/sql.py        Shared weighted formulas (literacy, marital, households)
  utils/labels.py     IPUMS code-to-label mappings
  utils/filters.py    Sidebar filter logic
  utils/official.py   Official PBS figures, sources and IPUMS citation
  utils/pbs.py        Loader and helpers for the official 2017/2023 district tables
  components/longview.py  "Long view" charts (sample 1973-1998 + PBS 2017/2023)
  tools/              Script that builds the official 2017/2023 table file
  data_official/      Official 2017/2023 indicators (public aggregates)
  ui/                 Theme, colours, CSS, Gallup logo helper
  assets/             Gallup logos, division boundaries (pk_divisions.geojson)
  data/               Parquet microdata (not for redistribution)
  CHANGES.md          Log of every change made to the dashboard


7. CITATION
-----------
Steven Ruggles, Lara Cleveland, Rodrigo Lovatón Dávila, Sula Sarkar,
Matthew Sobek, Derek Burk, Dan Ehrlich, Quinn Heimann, Jane Lee, Nate Merrill.
Integrated Public Use Microdata Series, International: Version 7.6 [dataset].
Minneapolis, MN: IPUMS, 2025. https://doi.org/10.18128/D020.V7.6
(Update the version number to match the one shown on your IPUMS extract.)

Original data producer: Population Census Organization / Pakistan Bureau of Statistics.
Official 1972-2023 figures: Pakistan Bureau of Statistics (www.pbs.gov.pk).


8. IMPORTANT NOTES
------------------
  - IPUMS microdata are licensed for research use and may not be redistributed.
    Do not push the data/ folder (or data.zip) to a public GitHub repository.
    For online deployment, use a version built on aggregated results only.
  - data.zip (109 MB) exceeds GitHub's 100 MB file limit. Keep it out of the repo.
  - Division boundaries on the maps are approximate (built from present-day
    district boundaries grouped into the 12 IPUMS divisions).
  - Charts that mix sample and official years keep the same territory in every year:
    Islamabad in Punjab, ex-FATA districts excluded from 2017/2023.
  - Districts are grouped into the 12 IPUMS divisions using assets/district_division.json.
  - Not comparable 2017 -> 2023: disability (new questions in 2023), drinking water
    inside/outside, and lighting (solar listed separately only in 2023).
  - The 2023 employment table is not yet included (2017 work data is).

Gallup Pakistan — Pakistan Census Dashboard
