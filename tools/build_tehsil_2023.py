"""Build the 2023 census at TEHSIL level (tehsil / taluka / sub-division ...) from the PBS tables converted by
github.com/fahad-mirza/pakistan_census_2023_tables (folder District_Tehsil_Tables).

It re-uses the district builder (tools/build_official_tables.py) so every indicator has exactly the same
definition as the district table, then adds the tables the Power BI dashboard uses that the district table
does not have (building types, housing-unit types, school attendance and enrolment, disability types,
nationality).

Output: data_official/pbs_2023_tehsil.parquet
  year | province | district | tehsil | unit | ex_fata | area | sex | indicator | num | den
District-only tables (marital status by age, nationality, relationship to head) are stored with tehsil = None.

Usage: python tools/build_tehsil_2023.py <path_to_pakistan_census> <path_to_pakistan_census_2023_tables>
"""
import glob
import importlib.util
import os
import sys

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(sys.argv[2], "District_Tehsil_Tables")
OUT = os.path.join(os.path.dirname(HERE), "data_official", "pbs_2023_tehsil.parquet")
SEP = "||"
# PBS sub-district units. All are siblings inside a district (none is nested in another), see the checks.
# Tehsil names spelled differently between PBS tables (checked: the variants hold complementary tables).
TEHSIL_ALIAS = {("Batagram", "Ai"): "Allai", ("Chakwal", "Kar Kahar"): "Kallar Kahar", ("Chaman", "Chaman"): "Chaman City",
                ("Jhang", "-Hazari"): "18-Hazari", ("Jhang", "Hazari"): "18-Hazari", ("Panjgur", "Kag"): "Kallag",
                ("Quetta", "Saddar Tehsil"): "Saddar", ("Quetta", "Sub-Division Saddar"): "Saddar",
                ("Rawalpindi", "Kar Sayaddan"): "Kallar Sayaddan", ("Tando Allahyar", "Tando Ahyar"): "Tando Allahyar"}
UNITS = {"TEHSIL", "TALUKA", "SUB-DIVISION", "SUB-TEHSIL", "SUB-DIVISION_CITY", "DE-EXCLUDED_AREA"}

spec = importlib.util.spec_from_file_location("bot", os.path.join(HERE, "build_official_tables.py"))
bot = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bot)
unit_of: dict[tuple, str] = {}


def _clean(s: pd.Series) -> pd.Series:
    return s.astype(str).str.strip().str.replace(r"\s+", " ", regex=True).str.title()


def _blocks(df: pd.DataFrame) -> pd.Series:
    """Number the contiguous runs of the same unit name (a unit's rows are listed together in PBS tables)."""
    name = df.name_admin_unit.astype(str).str.strip().str.upper()
    return (name != name.shift()).cumsum()


def _fix_pdf_errors(df: pd.DataFrame, au: str) -> pd.DataFrame:
    """Two errors from the PDF conversion, checked against the district totals:
    * Muzaffargarh: tehsil 'Chowk Sarwar Shaheed' was split into a stray 'SHAHEED' row and a second 'ALIPUR' block.
    * Tando Muhammad Khan: its own tehsil is labelled DISTRICT (a second DISTRICT block)."""
    if "name_admin_unit" not in df or df.empty:
        return df
    df = df.copy()
    name = df.name_admin_unit.astype(str).str.strip().str.upper()
    pod = df.part_of_district.astype(str).str.strip().str.upper() if "part_of_district" in df else name
    blk = _blocks(df)
    m = (name == "ALIPUR") & (pod == "MUZAFFARGARH")
    if m.any():
        if "region" in df:      # T01-style: a second ALIPUR 'OVERALL' row belongs to Chowk Sarwar Shaheed
            second = m & df.duplicated(subset=["name_admin_unit", "region"], keep="first")
        else:
            second = m & (blk != blk[m].min())
        df.loc[second, "name_admin_unit"] = "CHOWK SARWAR SHAHEED"
    sh = (name == "SHAHEED") & (pod == "MUZAFFARGARH")
    df.loc[sh, "name_admin_unit"] = "CHOWK SARWAR SHAHEED"
    numc = [c for c in df.columns if pd.api.types.is_numeric_dtype(df[c])]
    df = df[~(sh & df[numc].isna().all(axis=1))]
    name, blk = name.loc[df.index], blk.loc[df.index]
    m = (name == "TANDO MUHAMMAD KHAN") & (df[au] == "DISTRICT")
    if m.any() and blk[m].nunique() > 1:
        first = blk[m].min()
        df.loc[m & (blk != first), au] = "TEHSIL"
        if "part_of_district" in df:
            df.loc[m & (blk != first), "part_of_district"] = "TANDO MUHAMMAD KHAN"
    return df


def read(n: str, level: str = "tehsil") -> pd.DataFrame:
    frames = []
    for fpath in glob.glob(os.path.join(SRC, f"table_{n}_*_all.csv")):
        prov_key = os.path.basename(fpath).split("_")[-2]
        df = pd.read_csv(fpath, low_memory=False)
        au = "admin_unit" if "admin_unit" in df else ("admin_units" if "admin_units" in df else None)
        if au is None:                      # district-only table without unit column: nothing at tehsil level
            df = df.iloc[0:0].copy()
            df["admin_unit"] = pd.Series(dtype=str)
            au = "admin_unit"
        df[au] = df[au].astype(str).str.strip().str.upper()
        df = _fix_pdf_errors(df, au)
        if level == "tehsil":
            df = df[df[au].isin(UNITS)].copy()
            if "part_of_district" not in df:
                df["part_of_district"] = pd.Series(dtype=str)
        else:
            df = df[df[au] == "DISTRICT"].copy()
        keys = [c for c in df.columns if not pd.api.types.is_numeric_dtype(df[c])]
        df = df.drop_duplicates(subset=keys, keep="first").copy()
        df["prov"] = bot.PROV23[prov_key]
        if level == "tehsil":
            dist = _clean(df.part_of_district).replace(bot.DIST_ALIAS_23)
            teh = _clean(df.name_admin_unit)
            teh = pd.Series([TEHSIL_ALIAS.get((d_, t_), t_) for d_, t_ in zip(dist, teh)], index=teh.index, dtype=str)
            # a de-excluded area can share its name with a tehsil of the same district (e.g. Rajanpur)
            teh = teh.where(df[au] != "DE-EXCLUDED_AREA", teh + " (De-Excluded Area)")
            df["dist"] = dist + SEP + teh
            for d_, t_, u_ in zip(dist, teh, df[au]):
                unit_of[(d_, t_)] = u_.title()
            df["fata"] = df.part_of_district.astype(str).str.strip().str.upper().isin(bot.EX_FATA_23)
        else:
            df["dist"] = _clean(df.name_admin_unit).replace(bot.DIST_ALIAS_23)
            df["fata"] = df.name_admin_unit.astype(str).str.strip().str.upper().isin(bot.EX_FATA_23)
        if n in ("22", "23", "24", "25", "26"):
            numc = [c for c in df.columns if pd.api.types.is_numeric_dtype(df[c]) and c != "households"]
            df[numc] = df[numc].fillna(0)
        frames.append(df)
    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame(columns=["prov", "dist", "fata"])


AK = [("overall", "Total"), ("rural", "Rural"), ("urban", "Urban")]


def extra(Y=2023):
    add = bot.add
    # exact household counts (T22) replace population / rounded average household size
    bot.rows[:] = [r for r in bot.rows if r["indicator"] != "households"]
    for _, r in read("22").iterrows():
        add(Y, r.prov, r.dist, r.fata, bot.AREA[str(r.region).upper()], "All", "households", r.households)
    # T26 building structures (counts of structures)
    d = read("26")
    cats = {"high_rise_res": "High-rise residential", "high_rise_econ": "High-rise economic",
            "high_rise_res_econ": "High-rise residential & economic", "normal_res": "Normal residential",
            "normal_econ": "Normal economic", "normal_res_econ": "Normal residential & economic",
            "other_jughi": "Jhuggi / other", "other_under_constr": "Under construction"}
    for _, r in d.iterrows():
        a = bot.AREA[str(r.region).upper()]
        add(Y, r.prov, r.dist, r.fata, a, "All", "structures", r.all_structures)
        for c, lab in cats.items():
            add(Y, r.prov, r.dist, r.fata, a, "All", f"bldg:{lab}", r[c], r.all_structures)
    # T21 housing units by type
    d = read("21")
    d = d[d.type_of_housing_units.str.upper() != "TOTAL"]
    tot = d.groupby(["prov", "dist", "fata", "region"]).housing_units_total.sum()
    for _, r in d.iterrows():
        a = bot.AREA[str(r.region).upper()]
        add(Y, r.prov, r.dist, r.fata, a, "All", f"hutype:{str(r.type_of_housing_units).title()}",
            r.housing_units_total, tot.get((r.prov, r.dist, r.fata, r.region)))
    # T13a school attendance and enrolment, children 5-16
    d = read("13a")
    d = d[d.age_bracket.str.replace(" ", "") == "5-16"]
    enr = [v for v in d.vars.unique() if str(v).startswith("Enrolment")]
    for (p, ds, f), g in d.groupby(["prov", "dist", "fata"]):
        g = g.set_index("vars")
        if "Population" not in g.index:
            continue
        for a_key, a in AK:
            for s_key, sx in bot.SEXCOLS:
                c = f"{s_key}_{a_key}"
                pop = g.at["Population", c]
                if "Ever Attended" in g.index:
                    add(Y, p, ds, f, a, sx, "ever_attended516", g.at["Ever Attended", c], pop)
                e = sum(g.at[v, c] for v in enr if v in g.index and pd.notna(g.at[v, c]))
                add(Y, p, ds, f, a, sx, "enrolled516", e, pop)
                for v in enr:
                    if v in g.index:
                        lab = v.replace("Enrolment ", "").replace("Intermidiate", "Intermediate").replace(" above", "+")
                        add(Y, p, ds, f, a, sx, f"enrol:{lab}", g.at[v, c], pop)
    # T17 disability by type (non-overlapping age groups summed; no sex split in this table)
    d = read("17")
    ages = {"0 - 4", "5 - 9", "10 - 12", "13 - 14", "15 - 24", "25 - 40", "41 - 60", ">60"}
    d = d[d.age_group.isin(ages)]
    for (p, ds, f), g in d.groupby(["prov", "dist", "fata"]):
        s = g.groupby("disab_func_lim")[["overall", "rural", "urban"]].sum(min_count=1)
        if "Population" not in s.index:
            continue
        for a_key, a in AK:
            pop = s.at["Population", a_key]
            for k in s.index:
                if k in ("Population",):
                    continue
                add(Y, p, ds, f, a, "All", f"distype:{k.replace('/ ', '/')}", s.at[k, a_key], pop)


def housing_detail(Y=2023):
    """Full category breakdowns behind the Power BI housing pages (shares of households)."""
    add = bot.add
    spec = {
        "22": {"light:Electricity": "light_elect", "light:Solar": "light_solar", "light:Other": "light_others",
               "fuel:Natural gas": "fuel_gas", "fuel:LPG / CNG": "fuel_lpgcng", "fuel:Firewood": "fuel_firewood",
               "fuel:Other": "fuel_others", "kitchen:Separate kitchen": "sep_kitchen", "kitchen:No kitchen": "no_kitchen",
               "no_kitchen": "no_kitchen"},
        "23": {"waterloc:Inside the home": "drink_wtr_inside", "waterloc:Outside the home": "drink_wtr_outside",
               "watersrc:Tap": "drink_wtr_tap", "watersrc:Motor / hand pump": "drink_wtr_motor",
               "watersrc:Well": "drink_wtr_well", "watersrc:Filter plant": "drink_wtr_filter",
               "watersrc:Bottled": "drink_wtr_bottle", "watersrc:Other": "drink_wtr_other"},
        "24": {"toilet:Flush": "toilet_flush", "toilet:Non-flush": "toilet_non_flush", "toilet:None": "toilet_none",
               "toilet_own": "toilet_separate", "bath:Own washroom": "washroom_separate", "bath:No washroom": "washroom_none"},
        "25": {"tenure:Owned": "res_st_owned", "tenure:Rented": "res_st_rented", "tenure:Rent free": "res_st_rent_free",
               "tenure:Government": "res_st_govt", "tenure:Non-government": "res_st_non_govt", "tenure:Other": "res_st_other",
               "ownersex:Male": "owner_gender_male", "ownersex:Female": "owner_gender_female",
               "rooms:1 room": "no_rooms_one", "rooms:2 rooms": "no_rooms_two", "rooms:3 rooms": "no_rooms_three",
               "rooms:4+ rooms": "no_rooms_grtreq_four"},
    }
    for n, cols in spec.items():
        for _, r in read(n).iterrows():
            a = bot.AREA[str(r.region).upper()]
            for ind, c in cols.items():
                if c in r.index:
                    add(Y, r.prov, r.dist, r.fata, a, "All", ind, r[c], r.households)
    d = read("20")
    for _, r in d.iterrows():
        if str(r.hh_type).upper() == "TOTAL":
            continue
        tot = d[(d.dist == r.dist) & (d.hh_type.str.upper() == "TOTAL")]
        for a_key, a in AK:
            den = tot[a_key].iloc[0] if len(tot) else None
            add(Y, r.prov, r.dist, r.fata, a, "All", f"hhtype:{str(r.hh_type).title()}", r[a_key], den)


def age_groups_and_disability(Y=2023):
    """T5 selected age groups (what the Power BI Age page shows) and T16 disability by type and sex."""
    add = bot.add
    d = read("05")
    agecols = [c for c in d.columns if "age_group" in c]
    d["ag"] = d[agecols].bfill(axis=1).iloc[:, 0].astype(str).str.replace(r"\s+", " ", regex=True).str.strip()
    lab = {"UNDER 1": "Under 1", "UNDER 5": "Under 5", "UNDER 10": "Under 10", "UNDER 15": "Under 15",
           "05 - 24": "5–24", "15 - 49": "15–49", "15 - 64": "15–64", "18 - 60": "18–60", "18 & ABOVE": "18+",
           "60 & ABOVE": "60+", "65 & ABOVE": "65+"}
    for (p, ds, f), grp in d.groupby(["prov", "dist", "fata"]):
        g = grp.drop_duplicates("ag").set_index("ag")
        if "ALL AGES" not in g.index:
            continue
        for a_key, a in AK:
            for s_key, sx in bot.SEXCOLS:
                c = f"{s_key}_{a_key}"
                if c not in g.columns:
                    continue
                for k, l in lab.items():
                    if k in g.index:
                        add(Y, p, ds, f, a, sx, f"agegrp:{l}", g.at[k, c], g.at["ALL AGES", c])
    d = read("16")
    for (p, ds, f), grp in d.groupby(["prov", "dist", "fata"]):
        g = grp.drop_duplicates("disab_func_lim").set_index("disab_func_lim")
        if "Population" not in g.index:
            continue
        for a_key, a in AK:
            for s_key, sx in bot.SEXCOLS:
                c = f"{s_key}_{a_key}"
                if c not in g.columns:
                    continue
                for k in g.index:
                    if k != "Population":
                        add(Y, p, ds, f, a, sx, f"disab:{k.replace('/ ', '/')}", g.at[k, c], g.at["Population", c])


def nationality(Y=2023):
    """T10 nationality is published by district only."""
    d = read("10", level="district")
    rows = []
    d = d[d.age_group == "ALL AGES"]
    for (p, ds, f), g in d.groupby(["prov", "dist", "fata"]):
        g = g.set_index("nationality")
        for a_key, a in AK:
            for s_key, sx in [("all_sexes", "All"), ("male", "Male"), ("female", "Female")]:
                c = f"{a_key}_{s_key}"
                tot = g[c].sum()
                for k, v in g[c].items():
                    rows.append(dict(year=Y, province=p, district=ds, tehsil=None, unit="District", ex_fata=bool(f),
                                     area=a, sex=sx, indicator=f"nat:{k.title()}", num=v, den=tot))
    return pd.DataFrame(rows)


if __name__ == "__main__":
    bot.t23 = lambda n: read(n)
    bot.rows.clear()
    bot.build_2023()
    extra()
    age_groups_and_disability()
    housing_detail()
    df = pd.DataFrame(bot.rows).dropna(subset=["num"])
    sp = df.district.str.split(SEP, n=1, expand=True, regex=False)
    df["district"], df["tehsil"] = sp[0], sp[1]
    df["unit"] = [unit_of.get((d_, t_), "Tehsil") for d_, t_ in zip(df.district, df.tehsil)]
    df = pd.concat([df, nationality()], ignore_index=True)
    df = df[["year", "province", "district", "tehsil", "unit", "ex_fata", "area", "sex", "indicator", "num", "den"]]
    df.to_parquet(OUT, index=False)
    print(df.shape, "rows;", df.tehsil.nunique(), "tehsils in", df.district.nunique(), "districts;",
          df.indicator.nunique(), "indicators")
