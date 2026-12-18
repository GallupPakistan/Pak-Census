"""District-level findings: 1998 (census sample, by DISTPK) vs 2023 (PBS tables), and the spread between districts
1973–2023. Districts are paired by name (pbs_district); boundaries can differ, so results are indicative."""

import os
import duckdb
import pandas as pd
import streamlit as st
from utils import pbs

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IP_PATH = os.path.join(ROOT, "data", "ipums_district_1973_1998.parquet")

# label -> (indicator, sex); "urban" is computed from population counts
INDICATORS = {
    "Literacy, age 10+": ("lit10", "All"),
    "Female literacy, age 10+": ("lit10", "Female"),
    "Male literacy, age 10+": ("lit10", "Male"),
    "Electricity or solar for lighting (households)": ("elec_solar", "All"),
    "Grid electricity for lighting (households)": ("light_elec", "All"),
    "Gas for cooking (households)": ("fuel_gas", "All"),
    "Wood for cooking (households)": ("fuel_wood", "All"),
    "Urban share of population": ("urban", "All"),
    "Married, women and men 15+": ("mar_married", "All"),
}
PROV_SHORT = {"Khyber Pakhtunkhwa": "KP", "Punjab": "Punjab", "Sindh": "Sindh", "Balochistan": "Balochistan", "Islamabad": "Islamabad"}


@st.cache_data(show_spinner=False)
def _ip() -> pd.DataFrame:
    return pd.read_parquet(IP_PATH)


@st.cache_data(show_spinner=False)
def _pb() -> pd.DataFrame:
    df = pbs.load()
    return df[~df.ex_fata]          # same territory as the 1973–1998 samples


def _rates(df: pd.DataFrame, ind: str, sex: str, year: int, key: str) -> pd.Series:
    d = df[(df.year == year) & (df.sex == sex)]
    if ind == "urban":
        p = d[d.indicator == "pop"]
        tot = p[p.area == "Total"].groupby(key).num.sum()
        urb = p[p.area == "Urban"].groupby(key).num.sum()
        return (100 * urb.reindex(tot.index).fillna(0) / tot).dropna()
    if ind == "elec_solar":   # 2017/2023 split solar out of 'electricity'; 1998 has electricity only (solar was negligible)
        e = d[(d.indicator == "light_elec") & (d.area == "Total")].groupby(key)[["num", "den"]].sum()
        sol = d[(d.indicator == "light_solar") & (d.area == "Total")].groupby(key).num.sum()
        e["num"] = e.num + sol.reindex(e.index).fillna(0)
        e = e[e.den > 0]
        return 100 * e.num / e.den
    g = d[(d.indicator == ind) & (d.area == "Total")].groupby(key)[["num", "den"]].sum()
    g = g[g.den > 0]
    return 100 * g.num / g.den


@st.cache_data(show_spinner=False)
def paired(label: str) -> pd.DataFrame:
    """One row per district found in both 1998 (sample) and 2023 (PBS): district, province, y1998, y2023, change."""
    ind, sex = INDICATORS[label]
    a = _rates(_ip(), ind, sex, 1998, "pbs_district").rename("y1998")
    b = _rates(_pb(), ind, sex, 2023, "district").rename("y2023")
    m = pd.concat([a, b], axis=1).dropna().reset_index().rename(columns={"index": "district"})
    m.columns = ["district", "y1998", "y2023"]
    prov = _pb().drop_duplicates("district").set_index("district").province
    m["province"] = m.district.map(prov).map(PROV_SHORT)
    m["change"] = m.y2023 - m.y1998
    return m.sort_values("change", ascending=False).reset_index(drop=True)


@st.cache_data(show_spinner=False)
def spread(label: str) -> pd.DataFrame:
    """Spread between districts in each census year: count, mean, std, best/worst district, gap."""
    ind, sex = INDICATORS[label]
    rows = []
    for y in (1973, 1981, 1998, 2017, 2023):
        r = _rates(_ip(), ind, sex, y, "district") if y < 2000 else _rates(_pb(), ind, sex, y, "district")
        if len(r) < 3:
            continue
        rows.append({"Year": str(y), "Districts": len(r), "Mean": r.mean(), "Std dev": r.std(),
                     "Lowest": r.min(), "Lowest district": r.idxmin(), "Highest": r.max(), "Highest district": r.idxmax(),
                     "Gap (highest − lowest)": r.max() - r.min(),
                     "Source": "census sample" if y < 2000 else "PBS tables"})
    return pd.DataFrame(rows)


@st.cache_data(show_spinner=False)
def below(label: str, threshold: float) -> pd.DataFrame:
    """How many districts were below a threshold in each census year."""
    ind, sex = INDICATORS[label]
    rows = []
    for y in (1973, 1981, 1998, 2017, 2023):
        r = _rates(_ip(), ind, sex, y, "district") if y < 2000 else _rates(_pb(), ind, sex, y, "district")
        if len(r) >= 3:
            rows.append({"Year": str(y), "below": int((r < threshold).sum()), "of": len(r),
                         "share": 100 * (r < threshold).mean()})
    return pd.DataFrame(rows)


@st.cache_data(show_spinner=False)
def sample_sizes() -> pd.DataFrame:
    """Sample records (persons) per district and year, from the microdata."""
    files = os.path.join(ROOT, "data", "pak_census_*.parquet").replace("\\", "/")
    con = duckdb.connect()
    n = con.execute(f"SELECT YEAR AS year, DISTPK AS distpk, COUNT(*) AS records FROM read_parquet('{files}') "
                    "WHERE DISTPK IS NOT NULL GROUP BY 1, 2").df()
    names = _ip().drop_duplicates("distpk").set_index("distpk")[["district", "province"]]
    return n.join(names, on="distpk")


@st.cache_data(show_spinner=False)
def headline() -> dict:
    """Numbers used on the Executive Summary."""
    lit = paired("Literacy, age 10+")
    fem = below("Female literacy, age 10+", 20).set_index("Year")
    ele = below("Electricity or solar for lighting (households)", 50).set_index("Year")
    sp = spread("Literacy, age 10+").set_index("Year")
    return {
        "n_paired": len(lit),
        "top": lit.head(3)[["district", "y1998", "y2023", "change"]].to_dict("records"),
        "bottom": lit.tail(3).iloc[::-1][["district", "y1998", "y2023", "change"]].to_dict("records"),
        "median_change": float(lit.change.median()),
        "fem20_1998": int(fem.loc["1998", "below"]), "fem20_1998_of": int(fem.loc["1998", "of"]),
        "fem20_2023": int(fem.loc["2023", "below"]), "fem20_2023_of": int(fem.loc["2023", "of"]),
        "ele50_1998": int(ele.loc["1998", "below"]), "ele50_1998_of": int(ele.loc["1998", "of"]),
        "ele50_2023": int(ele.loc["2023", "below"]), "ele50_2023_of": int(ele.loc["2023", "of"]),
        "std_1998": float(sp.loc["1998", "Std dev"]), "std_2023": float(sp.loc["2023", "Std dev"]),
        "gap_1998": float(sp.loc["1998", "Gap (highest − lowest)"]), "gap_2023": float(sp.loc["2023", "Gap (highest − lowest)"]),
        "low_2023": sp.loc["2023", "Lowest district"], "low_2023_v": float(sp.loc["2023", "Lowest"]),
        "high_2023": sp.loc["2023", "Highest district"], "high_2023_v": float(sp.loc["2023", "Highest"]),
    }
