"""District list for the sidebar filter (IPUMS DISTPK, 1973–1998) and its PBS 2017/2023 name."""
import os
import pandas as pd
import streamlit as st

PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "ipums_district_1973_1998.parquet")
ALL = "All districts"
# DISTPK first digit -> sidebar province label (utils.labels.PROVINCE_LABELS values)
PROV_OF_PBS = {"Khyber Pakhtunkhwa": "KP (NWFP)", "Punjab": "Punjab & Islamabad", "Islamabad": "Punjab & Islamabad",
               "Sindh": "Sindh", "Balochistan": "Balochistan"}
PROV_OF_DIGIT = {1: "KP (NWFP)", 3: "Punjab & Islamabad", 4: "Sindh", 5: "Balochistan", 6: "Punjab & Islamabad"}


@st.cache_data(show_spinner=False)
def table() -> pd.DataFrame:
    """One row per DISTPK: distpk, district, province (sidebar label), years, pbs_district, label."""
    if not os.path.exists(PATH):
        return pd.DataFrame(columns=["distpk", "district", "province", "years", "pbs_district", "label"])
    d = pd.read_parquet(PATH, columns=["year", "distpk", "district", "pbs_district"])
    g = d.groupby(["distpk", "district"]).agg(years=("year", lambda s: tuple(sorted(set(s)))),
                                              pbs_district=("pbs_district", "first")).reset_index()
    g["pbs_district"] = g.pbs_district.where(g.pbs_district.notna(), None).astype(object)
    g["province"] = (g.distpk // 100).map(PROV_OF_DIGIT)
    # districts created after 1998 (PBS 2017/2023 only): no sample data, but 2023 detail and tehsils work
    pb_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data_official", "pbs_2017_2023.parquet")
    if os.path.exists(pb_path):
        pb = pd.read_parquet(pb_path, columns=["year", "province", "district"])
        known = set(g.pbs_district.dropna())
        new = pb[~pb.district.isin(known)].groupby(["district", "province"]).year.agg(
            lambda s: tuple(sorted(set(s)))).reset_index().rename(columns={"year": "years"})
        new = new[new.years.map(lambda y: 2023 in y)]          # 2017-only names (old FRs, spellings) dropped
        new["province"] = new.province.map(PROV_OF_PBS)
        new["pbs_district"] = new.district
        new["distpk"] = None
        g = pd.concat([g, new[["distpk", "district", "years", "pbs_district", "province"]]], ignore_index=True)
    g["label"] = g.apply(lambda r: f"{r.district} ({', '.join(str(y) for y in r.years)})", axis=1)
    return g.sort_values("district").reset_index(drop=True)


def options(provinces: list[str] | None) -> list[str]:
    t = table()
    if provinces:
        t = t[t.province.isin(provinces)]
    return [ALL] + t.label.tolist()


def selected() -> dict | None:
    """The district chosen in the sidebar, or None."""
    lab = st.session_state.get("filter_district", ALL)
    if not lab or lab == ALL:
        return None
    t = table()
    r = t[t.label == lab]
    if not len(r):
        return None
    out = r.iloc[0].to_dict()
    out["sample"] = pd.notna(out.get("distpk"))
    if not isinstance(out.get("pbs_district"), str):
        out["pbs_district"] = None
    return out
