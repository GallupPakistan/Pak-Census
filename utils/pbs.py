"""Official PBS census tables for 2017 (6th census) and 2023 (7th census).

Source data: data_official/pbs_2017_2023.parquet, built by tools/build_official_tables.py from PBS's
district-wise tables. Each row is a district count (num) with its denominator (den), so any grouping
(national, province, district; total/rural/urban; sex) is computed as 100 * sum(num) / sum(den).
These are published aggregates, not microdata, and carry no IPUMS redistribution restriction.
"""

from __future__ import annotations

import os

import pandas as pd
import streamlit as st

PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data_official", "pbs_2017_2023.parquet")
YEARS = (2017, 2023)
PROVINCES = ["Punjab", "Sindh", "Khyber Pakhtunkhwa", "Balochistan", "Islamabad"]
PROV_SHORT = {"Khyber Pakhtunkhwa": "KP", "Punjab": "Punjab", "Sindh": "Sindh", "Balochistan": "Balochistan",
              "Islamabad": "Islamabad"}

# Dashboard (IPUMS) province labels -> PBS provinces covering the same territory.
IPUMS_TO_PBS = {
    "Punjab & Islamabad": ["Punjab", "Islamabad"],
    "Sindh": ["Sindh"],
    "KP (NWFP)": ["Khyber Pakhtunkhwa"],
    "Balochistan": ["Balochistan"],
}

SOURCE_2017 = ("PBS, 6th Population & Housing Census 2017 — district tables",
               "https://www.pbs.gov.pk/censusarchive/")
SOURCE_2023 = ("PBS, 7th Population & Housing Census 2023 — detailed results (district tables)",
               "https://www.pbs.gov.pk/census/")
NOTE = ("Official PBS census tables (2017, 2023), aggregated from district tables · percentages = "
        "sum of district counts ÷ sum of district bases")
LONG_NOTE = ("1973–1998: weighted census sample (PERWT) · 2017 & 2023: official PBS district tables, "
             "same territory (Islamabad in Punjab, ex-FATA districts excluded)")

LABELS = {
    "lit10": "Literacy rate, age 10+ (%)",
    "never_school5": "Never attended school, age 5+ (%)",
    "oosc516": "Out-of-school children, age 5–16 (%)",
    "primary_completed5": "Completed primary (highest), age 5+ (%)",
    "matric_plus5": "Matric or higher, age 5+ (%)",
    "age_u15": "Under 15 (%)", "age_15_64": "Age 15–64 (%)", "age_65p": "Age 65+ (%)",
    "mar_never": "Never married, 15+ (%)", "mar_married": "Married, 15+ (%)",
    "mar_widowed": "Widowed, 15+ (%)", "mar_divorced": "Divorced/separated, 15+ (%)",
    "act_working": "Working, age 10+ (%)", "act_seeking": "Seeking work, age 10+ (%)",
    "act_student": "Student, age 10+ (%)", "act_housekeeping": "Housekeeping, age 10+ (%)",
    "light_elec": "Electricity for lighting (%)", "light_solar": "Solar for lighting (%)",
    "fuel_gas": "Gas (incl. LPG) for cooking (%)", "fuel_wood": "Wood for cooking (%)",
    "water_tap": "Tap water as drinking source (%)", "water_inside": "Drinking water inside (%)",
    "water_improved": "Improved drinking water (%)",
    "toilet_none": "No toilet (%)", "toilet_flush": "Flush toilet (%)", "bath_none": "No bathroom (%)",
    "kitchen_sep": "Separate kitchen (%)", "hu_owned": "Owner-occupied (%)", "hu_rented": "Rented (%)",
    "rooms_1": "One-room homes (%)", "rooms_4p": "4+ room homes (%)",
    "pakka_unit": "Pakka housing units (%)", "kacha_unit": "Kacha housing units (%)",
    "wall_brick": "Baked-brick/block walls (%)", "roof_rcc": "RCC/RBC roof (%)",
    "owner_female": "Female-owned homes (%)",
}


@st.cache_data(show_spinner=False)
def load() -> pd.DataFrame:
    df = pd.read_parquet(PATH)
    return df


def available() -> bool:
    return os.path.exists(PATH)


TEHSIL_PATH = os.path.join(os.path.dirname(PATH), "pbs_2023_tehsil.parquet")


@st.cache_data(show_spinner=False)
def load_tehsil() -> pd.DataFrame:
    """2023 census by tehsil (tools/build_tehsil_2023.py). Rows with tehsil = None are district-only tables."""
    return pd.read_parquet(TEHSIL_PATH) if os.path.exists(TEHSIL_PATH) else pd.DataFrame()


def tehsils(district: str) -> list[str]:
    t = load_tehsil()
    if t.empty:
        return []
    return sorted(t[(t.district == district) & t.tehsil.notna()].tehsil.unique())


def scope_tehsil() -> str | None:
    """Tehsil picked in the sidebar (2023 only), set in app.py."""
    return st.session_state.get("_pbs_tehsil")


@st.cache_data(show_spinner=False)
def _tehsil_frame(district: str, tehsil: str) -> pd.DataFrame:
    """The district table's shape, but 2023 values for one tehsil. Indicators PBS publishes only by district
    (five-year age groups, marital status, relationship to head) keep the district's 2023 values."""
    t = load_tehsil()
    t = t[(t.district == district) & (t.tehsil == tehsil)].drop(columns=["tehsil", "unit"])
    d = load()
    d = d[(d.year == 2023) & (d.district == district) & ~d.indicator.isin(set(t.indicator))]
    return pd.concat([t, d], ignore_index=True)


def _base() -> pd.DataFrame:
    """Data behind every official helper: the district table, or one tehsil when the sidebar picks one."""
    if scope_tehsil() and scope_district():
        return _tehsil_frame(scope_district(), scope_tehsil())
    return load()


def scope_district() -> str | None:
    """PBS district picked in the sidebar, for the sidebar-driven pages only (set in app.py). '' = an old district
    with no 2017/2023 equivalent, so official rows are hidden rather than showing all of Pakistan."""
    return st.session_state.get("_pbs_scope")


def _subset(ind: str, years=YEARS, provinces=None, area="Total", sex="All", comparable=False, district=None):
    df = _base() if district is None else load()
    if district is None and scope_district() is not None:
        district = scope_district() or "__none__"
    d = df[(df.indicator == ind) & (df.year.isin(years)) & (df.area == area) & (df.sex == sex)]
    if provinces:
        d = d[d.province.isin(provinces)]
    if district:
        d = d[d.district == district]
    if comparable:
        d = d[~d.ex_fata]
    return d


def rate(ind: str, by: list[str] | None = None, **kw) -> pd.DataFrame:
    """Percentage 100*sum(num)/sum(den) by year (+ optional grouping columns). Districts lacking a base are dropped."""
    d = _subset(ind, **kw).dropna(subset=["den"])
    keys = ["year"] + (by or [])
    g = d.groupby(keys, as_index=False)[["num", "den"]].sum()
    g["value"] = 100 * g["num"] / g["den"]
    return g


def total(ind: str, by: list[str] | None = None, **kw) -> pd.DataFrame:
    d = _subset(ind, **kw)
    keys = ["year"] + (by or [])
    return d.groupby(keys, as_index=False)["num"].sum().rename(columns={"num": "value"})


def value(ind: str, year: int, **kw) -> float | None:
    r = rate(ind, **{**kw, "years": (year,)})
    return float(r["value"].iloc[0]) if len(r) else None


def count(ind: str, year: int, **kw) -> float | None:
    r = total(ind, **{**kw, "years": (year,)})
    return float(r["value"].iloc[0]) if len(r) else None


def basics(by: list[str] | None = None, **kw) -> pd.DataFrame:
    """Population, sex ratio, urban share, household size, density and growth for any grouping."""
    kw = {k: v for k, v in kw.items() if k not in ("area", "sex")}
    keys = ["year"] + (by or [])
    pop = total("pop", by, **kw).rename(columns={"value": "pop"})
    male = total("pop", by, sex="Male", **kw).rename(columns={"value": "male"})
    female = total("pop", by, sex="Female", **kw).rename(columns={"value": "female"})
    urban = total("pop", by, area="Urban", **kw).rename(columns={"value": "urban"})
    hh = total("households", by, **kw).rename(columns={"value": "hh"})
    km2 = total("area_km2", by, **kw).rename(columns={"value": "km2"})
    prev = total("pop_prev", by, **kw).rename(columns={"value": "prev"})
    out = pop
    for x in (male, female, urban, hh, km2, prev):
        out = out.merge(x, on=keys, how="left")
    out["sex_ratio"] = 100 * out["male"] / out["female"]
    out["urban_pct"] = 100 * out["urban"].fillna(0) / out["pop"]
    out["hh_size"] = out["pop"] / out["hh"]
    out["density"] = out["pop"] / out["km2"]
    gap = out["year"].map({2017: 19.0, 2023: 6.0})  # intercensal years: 1998->2017, 2017->2023
    out["growth"] = 100 * ((out["pop"] / out["prev"]) ** (1 / gap) - 1)
    return out


def map_provinces(ipums_labels: list[str] | None) -> list[str] | None:
    """Translate the sidebar's IPUMS province selection to PBS provinces (None = all)."""
    if not ipums_labels or len(ipums_labels) >= len(IPUMS_TO_PBS):
        return None
    out: list[str] = []
    for p in ipums_labels:
        out += IPUMS_TO_PBS.get(p, [])
    return out


def to_area(urban_label: str) -> str:
    return {"Urban": "Urban", "Rural": "Rural"}.get(urban_label, "Total")


def source_md() -> str:
    return (f"Sources: [{SOURCE_2017[0]}]({SOURCE_2017[1]}) · [{SOURCE_2023[0]}]({SOURCE_2023[1]}). "
            "District tables converted from PBS PDFs by public open-data projects "
            "([2017](https://github.com/colincookman/pakistan_census), "
            "[2023](https://github.com/fahad-mirza/pakistan_census_2023_tables)); "
            "2017 housing tables 33/35/37 re-read from the PBS PDFs. National totals checked against PBS "
            "(population 207.68m / 241.49m; literacy 58.92% / 60.65%).")


# ── Callables for long-view charts: (year, provinces, area) -> value ──────────────────────────────
def pop_m(year, provinces, area="Total"):
    v = count("pop", year, provinces=provinces, area=area, comparable=True)
    return v / 1e6 if v else None


def urban_share(year, provinces, area="Total"):
    tot = count("pop", year, provinces=provinces, comparable=True)
    urb = count("pop", year, provinces=provinces, area="Urban", comparable=True)
    return 100 * urb / tot if tot else None


def sex_ratio(year, provinces, area="Total"):
    m = count("pop", year, provinces=provinces, area=area, sex="Male", comparable=True)
    f = count("pop", year, provinces=provinces, area=area, sex="Female", comparable=True)
    return 100 * m / f if f else None


def hh_size(year, provinces, area="Total"):
    p = count("pop", year, provinces=provinces, area=area, comparable=True)
    h = count("households", year, provinces=provinces, area=area, comparable=True)
    return p / h if h else None


def pop_m_for(pbs_provinces):
    """Population (millions) of a fixed set of PBS provinces, ignoring the sidebar selection."""
    return lambda year, provinces, area="Total": pop_m(year, pbs_provinces, area)


def rate_for(ind, pbs_provinces, sex="All"):
    return lambda year, provinces, area="Total": value(ind, year, provinces=pbs_provinces, area=area, sex=sex,
                                                        comparable=True)


# ── Helpers to append official 2017/2023 values to existing sample charts ─────────────────────────
PBS_TO_IPUMS = {"Punjab": "Punjab & Islamabad", "Islamabad": "Punjab & Islamabad", "Sindh": "Sindh",
                "Khyber Pakhtunkhwa": "KP (NWFP)", "Balochistan": "Balochistan"}
PLUS = " · 2017 & 2023: official PBS census tables (same territory as the sample)"
AGE5_MAP = {"00-04": "00–04", "05-09": "05–09", "10-14": "10–14", "15-19": "15–19", "20-24": "20–24",
            "25-29": "25–29", "30-34": "30–34", "35-39": "35–39", "40-44": "40–44", "45-49": "45–49",
            "50-54": "50–54", "55-59": "55–59", "60-64": "60–64", "65-69": "65–69", "70-74": "70–74", "75+": "75+"}


def _flt_args(flt: dict | None, area: str | None = None):
    flt = flt or {}
    provs = map_provinces(flt.get("provinces"))
    if area is None:
        area = to_area(flt.get("urban", "All"))
    return provs, area


@st.cache_data(show_spinner=False)
def division_map() -> dict:
    """PBS district name -> IPUMS GEOLEV2 division code (ex-FATA districts are not mapped)."""
    import json
    path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "district_division.json")
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def _frame(ind_or_prefix: str, flt, sex="All", area=None, years=YEARS, prefix=False) -> pd.DataFrame:
    provs, area = _flt_args(flt, area)
    df = _base()
    if prefix:
        d = df[df.indicator.str.startswith(ind_or_prefix)]
    else:
        d = df[df.indicator == ind_or_prefix]
    d = d[d.year.isin(years) & (d.area == area) & ~d.ex_fata]
    if scope_district() is not None:
        d = d[d.district == (scope_district() or "__none__")]
    if sex is not None:
        d = d[d.sex == sex]
    if provs:
        d = d[d.province.isin(provs)]
    d = d.copy()
    d["Province"] = d["province"].map(PBS_TO_IPUMS)
    d["GEOLEV2"] = d["district"].map(division_map())
    d["Year"] = d["year"].astype(str)
    return d


def off_rate(ind: str, flt=None, by: str | None = None, sex="All", area=None, years=YEARS) -> pd.DataFrame:
    """Official % (same territory as the sample). by: None | 'Province' | 'Area' | 'Sex'. Columns: Year, [by], value."""
    if by == "Area":
        out = []
        for a in ("Rural", "Urban"):
            r = off_rate(ind, flt, None, sex, a, years)
            out.append(r.assign(Area=a))
        return pd.concat(out, ignore_index=True)
    if by == "Sex":
        out = []
        for s in ("Male", "Female"):
            r = off_rate(ind, flt, None, s, area, years)
            out.append(r.assign(Sex=s))
        return pd.concat(out, ignore_index=True)
    d = _frame(ind, flt, sex, area, years).dropna(subset=["den"])
    keys = ["Year"] + ([by] if by else [])
    g = d.groupby(keys, as_index=False)[["num", "den"]].sum()
    g["value"] = 100 * g["num"] / g["den"]
    return g[keys + ["value"]]


def off_count(ind: str, flt=None, by: str | None = None, sex="All", area=None, years=YEARS, scale=1e6) -> pd.DataFrame:
    """Official counts (default millions). by: None | 'Province' | 'Area' | 'Sex'."""
    if by == "Area":
        return pd.concat([off_count(ind, flt, None, sex, a, years, scale).assign(Area=a) for a in ("Rural", "Urban")],
                         ignore_index=True)
    if by == "Sex":
        return pd.concat([off_count(ind, flt, None, s, area, years, scale).assign(Sex=s) for s in ("Male", "Female")],
                         ignore_index=True)
    d = _frame(ind, flt, sex, area, years)
    keys = ["Year"] + ([by] if by else [])
    g = d.groupby(keys, as_index=False)["num"].sum()
    g["value"] = g["num"] / scale
    return g[keys + ["value"]]


def off_composition(prefix: str, flt=None, sex="All", area=None, years=YEARS, mapping: dict | None = None,
                    by: str | None = None) -> pd.DataFrame:
    """Counts by category for indicators sharing a prefix (e.g. 'age5:', 'mar_'). Columns: Year, [by], cat, value."""
    d = _frame(prefix, flt, sex, area, years, prefix=True)
    d["cat"] = d["indicator"].str.replace(prefix, "", regex=False)
    if mapping:
        d["cat"] = d["cat"].map(mapping)
        d = d.dropna(subset=["cat"])
    keys = ["Year"] + ([by] if by else []) + ["cat"]
    return d.groupby(keys, as_index=False)["num"].sum().rename(columns={"num": "value"})


def off_divisions(flt=None) -> pd.DataFrame:
    """Division-level official indicators (2017, 2023) on the IPUMS 12-division geography."""
    provs, area = _flt_args(flt)
    keys = ["Year", "GEOLEV2"]
    pop = off_count("pop", flt, by="GEOLEV2", scale=1e6).rename(columns={"value": "pop_m"})
    tot = off_count("pop", {**(flt or {}), "urban": "All"}, by="GEOLEV2", scale=1e6).rename(columns={"value": "tot"})
    urb = off_count("pop", flt, by="GEOLEV2", area="Urban", scale=1e6).rename(columns={"value": "urb"})
    male = off_count("pop", flt, by="GEOLEV2", sex="Male", scale=1).rename(columns={"value": "male"})
    fem = off_count("pop", flt, by="GEOLEV2", sex="Female", scale=1).rename(columns={"value": "female"})
    hh = off_count("households", flt, by="GEOLEV2", scale=1).rename(columns={"value": "hh"})
    lit = off_rate("lit10", flt, by="GEOLEV2").rename(columns={"value": "lit_pct"})
    u15 = off_rate("age_u15", flt, by="GEOLEV2").rename(columns={"value": "child_pct"})
    elec = off_rate("light_elec", flt, by="GEOLEV2").rename(columns={"value": "elec_pct"})
    prev = off_count("pop_prev", {**(flt or {}), "urban": "All"}, by="GEOLEV2", area="Total", scale=1e6).rename(columns={"value": "prev"})
    out = pop
    for x in (tot, urb, male, fem, hh, lit, u15, elec, prev):
        out = out.merge(x, on=keys, how="left")
    out["urban_pct"] = 100 * out["urb"].fillna(0) / out["tot"]
    out["sex_ratio"] = 100 * out["male"] / out["female"]
    out["hh_size"] = out["pop_m"] * 1e6 / out["hh"]
    span = out["Year"].map({"2017": 19.0, "2023": 6.0})
    out["growth_pa"] = 100 * ((out["tot"] / out["prev"]) ** (1 / span) - 1)
    out["GEOLEV2"] = out["GEOLEV2"].astype(int)
    return out


def off_basic(col: str, flt=None, by: str | None = None, years=YEARS) -> pd.DataFrame:
    """sex_ratio / urban_pct / hh_size / pop by Year [and Province], same territory as the sample."""
    provs, area = _flt_args(flt)
    out = []
    for y in years:
        if by == "Province":
            for lab, ps in IPUMS_TO_PBS.items():
                if provs and not set(ps) & set(provs):
                    continue
                out.append({"Year": str(y), "Province": lab, "value": _basic_value(col, y, ps, area)})
        else:
            out.append({"Year": str(y), "value": _basic_value(col, y, provs, area)})
    return pd.DataFrame(out)


def _basic_value(col, y, provs, area):
    v = _basic_value_raw(col, y, provs, area)
    return float("nan") if v is None else v


def _basic_value_raw(col, y, provs, area):
    if col == "sex_ratio":
        return sex_ratio(y, provs, area)
    if col == "urban_pct":
        return urban_share(y, provs, area)
    if col == "hh_size":
        return hh_size(y, provs, area)
    if col == "pop_m":
        return pop_m(y, provs, area)
    raise ValueError(col)

BAND_MAP = {**{k: "0–14 (Children)" for k in ("00-04", "05-09", "10-14")},
            **{k: "15–64 (Working Age)" for k in ("15-19", "20-24", "25-29", "30-34", "35-39", "40-44", "45-49",
                                                   "50-54", "55-59", "60-64")},
            **{k: "65+ (Seniors)" for k in ("65-69", "70-74", "75+")}}
MAR_MAP = {"never": "Never Married", "married": "Married", "divorced": "Separated / Divorced", "widowed": "Widowed"}
AGEGRP_MAP = {**{k: "0–14" for k in ("00-04", "05-09", "10-14")}, "15-19": "15–24", "20-24": "15–24",
              "25-29": "25–34", "30-34": "25–34", "35-39": "35–44", "40-44": "35–44", "45-49": "45–54",
              "50-54": "45–54", "55-59": "55–64", "60-64": "55–64", "65-69": "65+", "70-74": "65+", "75+": "65+"}


def growth_periods(flt=None) -> list[dict]:
    """Official average annual growth 1998–2017 and 2017–2023 (same districts at both ends; total area only)."""
    provs, area = _flt_args(flt)
    if area != "Total":
        return []
    out = []
    for y, a, span in ((2017, 1998, 19), (2023, 2017, 6)):
        d = _frame("pop", flt, "All", "Total", (y,))
        p = _frame("pop_prev", flt, "All", "Total", (y,))
        if len(d) and len(p) and p["num"].sum() > 0:
            out.append({"Period": f"{a}–{y}", "Growth (% per year)": 100 * ((d["num"].sum() / p["num"].sum()) ** (1 / span) - 1)})
    return out
