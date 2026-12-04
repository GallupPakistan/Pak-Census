"""Official census figures published by the Pakistan Bureau of Statistics (PBS).

2017 and 2023 values not in the original sources are recomputed from PBS district tables (see utils/pbs.py,
tools/build_official_tables.py); they reproduce PBS's published totals (population, literacy) exactly.

Used for (1) benchmarking the IPUMS sample estimates and (2) the "Then & Now" view (2017, 2023).
Every figure carries a source key; see SOURCES. Coverage notes:
- 1972/1981/1998 national totals include FATA; this dashboard's IPUMS sample excludes FATA, GB and AJK.
- 2017/2023 exclude AJK and GB; FATA is merged into Khyber Pakhtunkhwa from 2017 onwards.
- Literacy = population aged 10+ able to read and write (PBS definition).
"""

SOURCES = {
    "pbs98": ("PBS — Demographic Indicators, 1998 Census",
              "https://www.pbs.gov.pk/sites/default/files/tables/population/DEMOGRAPHIC%20INDICATORS%20-%201998%20CENSUS.pdf"),
    "pbs98hh": ("PBS — Population by sex, sex ratio, household size and growth rate (1998)",
                "https://www.pbs.gov.pk/sites/default/files/tables/population/POPULATION%20BY%20SEX%2C%20SEX%20RATIO%2C%20AVERAGE%20HOUSEHOLD%2C%20SIZE%20AND%20GROWTH%20RATE.pdf"),
    "pbs98house": ("PBS — Housing units by source of drinking water, lighting and cooking fuel (1998)",
                   "https://www.pbs.gov.pk/sites/default/files/tables/housing/HOUSING%20UNITS%20BY%20SOURCE%20OF%20DRINKING%20WATER%2C%20LIGHTING%20AND%20COOKING%20FUEL.pdf"),
    "pbs72lit": ("PBS Statistical Yearbook 2014, Table 16.19 — Literacy, 1972 Census",
                 "https://www.pbs.gov.pk/sites/default/files/other/yearbooks//yearbook2014/16-19.pdf"),
    "pbs81lit": ("PBS Statistical Yearbook 2014, Table 16.18 — Literacy, 1981 Census",
                 "https://www.pbs.gov.pk/sites/default/files/other/yearbooks//yearbook2014/16-18.pdf"),
    "pbs23press": ("PBS — Press release, 7th Population & Housing Census 2023",
                   "https://www.pbs.gov.pk/sites/default/files/population/2023/Press%20Release.pdf"),
    "pbs23t1": ("PBS — Census 2023, Table 1 (area, population, sex ratio, urban, household size, growth)",
                "https://www.pbs.gov.pk/sites/default/files/population/2023/tables/table_1_national.pdf"),
    "pbs23info": ("PBS — Census 2023 infographics (national & provincial)",
                  "https://www.pbs.gov.pk/sites/default/files/population/2023/material/pakistan_census_data.pdf"),
    "pbs23house": ("PBS — Census 2023 housing infographic",
                   "https://www.pbs.gov.pk/sites/default/files/population/2023/material/pakistan_housing_data.pdf"),
    "dawn17": ("Dawn — 2017 census final results (PBS), 19 May 2021", "https://www.dawn.com/news/1624375"),
    "br17": ("Business Recorder — Census 2017 final results (PBS)", "https://www.brecorder.com/news/40093343"),
    "wiki_demog": ("Demographics of Pakistan — Wikipedia (citing PBS) — 1981 urban share",
                   "https://en.wikipedia.org/wiki/Demographics_of_Pakistan"),
    "dawn23": ("Dawn — Census 2023 detailed results (PBS), 19 Jul 2024", "https://www.dawn.com/news/1846604"),
}

# National headline figures (Pakistan, official). None = not available / not verified.
NATIONAL = {
    1972: dict(pop_m=65.31, growth=None, urban=None, lit=21.7, lit_m=30.2, lit_f=11.6, lit_urban=41.5, lit_rural=14.3,
               sex_ratio=None, hh_size=None, under15=None, elec=None, gas_cook=None, wood_cook=None, piped_water=None),
    1981: dict(pop_m=84.25, growth=None, urban=28.2, lit=26.2, lit_m=35.1, lit_f=16.0, lit_urban=47.1, lit_rural=17.3,
               sex_ratio=None, hh_size=None, under15=None, elec=None, gas_cook=None, wood_cook=None, piped_water=None),
    1998: dict(pop_m=132.35, growth=2.69, urban=32.50, lit=43.92, lit_m=54.81, lit_f=32.02, lit_urban=None, lit_rural=None,
               sex_ratio=108.5, hh_size=6.8, under15=43.40, elec=70.46, gas_cook=20.19, wood_cook=68.83, piped_water=32.26),
    2017: dict(pop_m=207.68, growth=2.40, urban=36.44, lit=58.92, lit_m=67.79, lit_f=49.69, lit_urban=73.23, lit_rural=50.05,
               sex_ratio=None, hh_size=6.39, under15=40.31, elec=88.89, gas_cook=38.77, wood_cook=58.49, piped_water=36.44),
    2023: dict(pop_m=241.49, growth=2.55, urban=38.88, lit=60.65, lit_m=68.00, lit_f=52.84, lit_urban=74.09, lit_rural=51.56,
               sex_ratio=106.12, hh_size=6.3, under15=40.64, elec=84.03, gas_cook=42.03, wood_cook=52.72, piped_water=32.30),
}
NATIONAL_SOURCES = {1972: "pbs72lit", 1981: "pbs81lit", 1998: "pbs98", 2017: "dawn17", 2023: "pbs23t1"}

# Province figures. Keys use the dashboard's province labels; Punjab excludes Islamabad (ICT shown separately).
PROVINCES = {
    1998: {
        "Punjab": dict(pop_m=73.62, urban=31.27, lit=46.56, lit_f=35.10, lit_m=57.20, sex_ratio=107.2, growth=2.64, under15=42.52),
        "Sindh": dict(pop_m=30.44, urban=48.75, lit=45.29, lit_f=34.78, lit_m=54.50, sex_ratio=112.2, growth=2.80, under15=42.76),
        "KP (NWFP)": dict(pop_m=17.74, urban=16.87, lit=35.41, lit_f=18.82, lit_m=51.39, sex_ratio=105.0, growth=2.82, under15=47.20),
        "Balochistan": dict(pop_m=6.57, urban=23.90, lit=24.83, lit_f=14.09, lit_m=34.03, sex_ratio=114.6, growth=2.47, under15=46.67),
        "Islamabad": dict(pop_m=0.81, urban=65.70, lit=72.88, lit_f=62.39, lit_m=80.64, sex_ratio=117.0, growth=5.19, under15=37.90),
    },
    2017: {
        "Punjab": dict(pop_m=109.99, urban=36.86, lit=64.01, lit_m=71.17, lit_f=56.67, under15=38.00),
        "Sindh": dict(pop_m=47.85, urban=51.89, lit=54.57, lit_m=62.52, lit_f=45.95, under15=40.76),
        "KP (NWFP)": dict(pop_m=35.50, urban=16.55, lit=51.67, lit_m=67.49, lit_f=35.73, under15=44.30),  # incl. FATA (merged)
        "Balochistan": dict(pop_m=12.34, urban=27.62, lit=43.58, lit_m=54.15, lit_f=31.89, under15=48.69),
        "Islamabad": dict(pop_m=2.00, urban=50.37, lit=81.49, lit_m=86.55, lit_f=75.83, under15=33.87),
    },
    2023: {
        "Punjab": dict(pop_m=127.69, urban=40.71, lit=66.25, lit_m=71.98, lit_f=60.19, sex_ratio=105.18, hh_size=6.4, growth=2.53, under15=38.21),
        "Sindh": dict(pop_m=55.70, urban=53.97, lit=57.54, lit_m=64.23, lit_f=50.21, sex_ratio=108.76, hh_size=5.6, growth=2.57, under15=41.78),
        "KP (NWFP)": dict(pop_m=40.86, urban=15.01, lit=51.09, lit_m=64.57, lit_f=37.15, sex_ratio=104.18, hh_size=6.9, growth=2.38, under15=43.45),
        "Balochistan": dict(pop_m=14.89, urban=30.96, lit=42.01, lit_m=50.50, lit_f=32.80, sex_ratio=109.02, hh_size=6.4, growth=3.20, under15=49.66),
        "Islamabad": dict(pop_m=2.36, urban=46.91, lit=83.97, sex_ratio=111.81, hh_size=5.7, growth=2.80),
    },
}
PROVINCE_SOURCES = {1998: "pbs98", 2017: "br17", 2023: "pbs23t1"}

# Extra 2023 facts used in the Executive Summary (all PBS 2023)
FACTS_2023 = dict(
    out_of_school_5_16_m=25.37, out_of_school_5_16_pct=35.60,   # pbs23info
    under15_m=97.53,                                             # pbs23info (reported in press coverage)
    solar_light_pct=7.74, no_toilet_pct=12.86, pakka_pct=67.0,   # pbs23house
    urban_growth=3.67, rural_growth=1.88,                        # pbs23t1
)

IPUMS_CITATION = (
    "Steven Ruggles, Lara Cleveland, Rodrigo Lovatón Dávila, Sula Sarkar, Matthew Sobek, Derek Burk, Dan Ehrlich, "
    "Quinn Heimann, Jane Lee, Nate Merrill. Integrated Public Use Microdata Series, International: Version 7.6 [dataset]. "
    "Minneapolis, MN: IPUMS, 2025. https://doi.org/10.18128/D020.V7.6"
)


def source_line(*keys: str) -> str:
    return " · ".join(f"[{SOURCES[k][0]}]({SOURCES[k][1]})" for k in keys if k in SOURCES)
