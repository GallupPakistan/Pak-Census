"""Build a tidy table of official PBS census indicators for 2017 and 2023.

Inputs (PBS district tables, converted from PBS PDFs by two public GitHub projects):
  * 2017 (6th census): github.com/colincookman/pakistan_census   -> processed_forms/CONSOLIDATED NATIONAL TABLES
  * 2023 (7th census): github.com/fahad-mirza/pakistan_census_2023_tables -> District Level Tables

Output: data_official/pbs_2017_2023.parquet (+ .csv), one row per
  year x province x district x area x sex x indicator  with  num, den
Everything is built from district rows, so province/national values are sums of district
counts and any percentage can be re-computed as 100 * sum(num) / sum(den) for any grouping.

Usage:
  python tools/build_official_tables.py <path_to_pakistan_census> <path_to_pakistan_census_2023_tables>
"""

import glob
import os
import sys

import pandas as pd

SRC17 = os.path.join(sys.argv[1], "processed_forms", "CONSOLIDATED NATIONAL TABLES")
SRC23 = os.path.join(sys.argv[2], "District Level Tables")
OUT_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data_official")

PROV17 = {"PUNJAB": "Punjab", "SINDH": "Sindh", "KHYBER PAKTUNKHWA": "Khyber Pakhtunkhwa",
          "BALOCHISTAN": "Balochistan", "ISLAMABAD CAPITAL TERRITORY": "Islamabad", "FATA": "Khyber Pakhtunkhwa"}
PROV23 = {"punjab": "Punjab", "sindh": "Sindh", "kp": "Khyber Pakhtunkhwa",
          "balochistan": "Balochistan", "islamabad": "Islamabad"}
# Districts of the former FATA (merged into KP in 2018). Flagged so they can be excluded
# when comparing with the 1973-1998 IPUMS samples, which do not cover FATA.
EX_FATA_23 = {"BAJAUR", "KHYBER", "KURRAM", "MOHMAND", "NORTH WAZIRISTAN", "SOUTH WAZIRISTAN",
              "UPPER SOUTH WAZIRISTAN", "LOWER SOUTH WAZIRISTAN", "ORAKZAI"}
# Table 1 spells one district differently from every other 2023 table.
DIST_ALIAS_23 = {"Tando Ahyar": "Tando Allahyar"}
AREA = {"TOTAL": "Total", "OVERALL": "Total", "RURAL": "Rural", "URBAN": "Urban"}
SEX = {"ALL SEXES": "All", "MALE": "Male", "FEMALE": "Female"}

rows: list[dict] = []


def add(year, prov, dist, ex_fata, area, sex, ind, num, den=None):
    rows.append(dict(year=year, province=prov, district=dist, ex_fata=bool(ex_fata), area=area, sex=sex,
                     indicator=ind, num=float(num) if pd.notna(num) else None,
                     den=float(den) if den is not None and pd.notna(den) else None))


# ───────────────────────────────── 2017 ─────────────────────────────────
def norm(s):
    return str(s).replace(" DISTRICT", "").replace(" AGENCY", "").strip()


def t17(n):
    df = pd.read_csv(os.path.join(SRC17, f"table_{n}_consolidated.csv"), low_memory=False)
    df = df[df["area_name"].map(norm) == df["district_name"].map(norm)].copy()
    df = df[~df["area_name"].astype(str).str.contains("TEHSIL|TALUKA|SUB-DIVISION", regex=True)]
    df["prov"] = df["province_name"].map(PROV17)
    df["dist"] = df["district_name"].map(norm).str.title()
    df["fata"] = df["province_name"] == "FATA"
    df["area"] = df["area_type"].map(AREA)
    return df


def build_2017():
    Y = 2017
    # T1 population, sex, households (pop / avg household size)
    d = t17("01")
    for _, r in d.iterrows():
        k = (Y, r.prov, r.dist, r.fata, r.area)
        add(*k, "All", "pop", r.total_pop)
        add(*k, "Male", "pop", r.total_male)
        add(*k, "Female", "pop", r.total_female)
        if r.avg_hh_size and r.avg_hh_size > 0:
            add(*k, "All", "households", r.total_pop / r.avg_hh_size)
        if r.area == "Total":
            add(*k, "All", "area_km2", r.area_sq_km)
            add(*k, "All", "pop_prev", r.total_pop_98)  # 1998 population of the same district
    # T4 five-year age groups by sex
    d = t17("04")
    groups = [c for c in d.columns if c.startswith("group_") and c != "group_all_ages"]
    for _, r in d.iterrows():
        sx = SEX.get(r.gender)
        if not sx:
            continue
        k = (Y, r.prov, r.dist, r.fata, r.area, sx)
        for g in groups:
            lab = g.replace("group_", "").replace("_and_up", "+").replace("_", "-")
            add(*k, f"age5:{lab}", r[g], r.group_all_ages)
        u15 = r.group_00_04 + r.group_05_09 + r.group_10_14
        a65 = r.group_65_69 + r.group_70_74 + r.group_75_and_up
        add(*k, "age_u15", u15, r.group_all_ages)
        add(*k, "age_65p", a65, r.group_all_ages)
        add(*k, "age_15_64", r.group_all_ages - u15 - a65, r.group_all_ages)
    # T6 marital status 15+
    d = t17("06")
    d = d[d.age_group == "15 AND ABOVE"]
    for (p, ds, f, a, g), grp in d.groupby(["prov", "dist", "fata", "area", "gender"]):
        sx = SEX.get(g)
        if not sx:
            continue
        tot = grp.loc[grp.marital_status == "TOTAL", "count"].sum()
        m = dict(zip(grp.marital_status, grp["count"]))
        for key, lab in [("NEVER MARRIED", "mar_never"), ("MARRIED", "mar_married"),
                         ("WIDOWED", "mar_widowed"), ("DIVORCED", "mar_divorced")]:
            add(Y, p, ds, f, a, sx, lab, m.get(key, 0), tot)
    # T13 literacy 10+
    d = t17("13")
    d = d[d.literacy_status == "TOTAL LITERATE"]
    for _, r in d.iterrows():
        sx = SEX.get(r.gender)
        if sx:
            add(Y, r.prov, r.dist, r.fata, r.area, sx, "lit10", r["count"], r.total_population)
    # T15 educational attainment 5+
    d = t17("15")
    d = d[d.age_group == "5 AND ABOVE"]
    for (p, ds, f, a, g), grp in d.groupby(["prov", "dist", "fata", "area", "gender"]):
        sx = SEX.get(g)
        if not sx:
            continue
        m = dict(zip(grp.ed_attainment, grp["count"]))
        tot = m.get("TOTAL")
        add(Y, p, ds, f, a, sx, "never_school5", m.get("NEVER ATTAINED", 0), tot)
        for key, lab in [("BELOW PRIMARY", "edu:Below primary"), ("PRIMARY", "edu:Primary"), ("MIDDLE", "edu:Middle"),
                         ("MATRIC", "edu:Matric"), ("INTERMEDIATE", "edu:Intermediate"), ("GRADUATE", "edu:Graduate"),
                         ("MASTERS AND ABOVE", "edu:Masters+")]:
            add(Y, p, ds, f, a, sx, lab, m.get(key, 0), tot)
        mp = sum(m.get(k, 0) for k in ["MATRIC", "INTERMEDIATE", "GRADUATE", "MASTERS AND ABOVE"])
        add(Y, p, ds, f, a, sx, "matric_plus5", mp, tot)
    # T16 usual activity 10+
    d = t17("16")
    d = d[d.age_group == "10 AND ABOVE"]
    for (p, ds, f, a, g), grp in d.groupby(["prov", "dist", "fata", "area", "gender"]):
        sx = SEX.get(g)
        if not sx:
            continue
        m = dict(zip(grp.work_activity, grp["count"]))
        tot = m.get("TOTAL POPULATION")
        for key, lab in [("WORKING", "act_working"), ("SEEKING WORK", "act_seeking"), ("STUDENT", "act_student"),
                         ("HOUSEKEEPING", "act_housekeeping"), ("OTHER", "act_other")]:
            add(Y, p, ds, f, a, sx, lab, m.get(key, 0), tot)
    # T16 usual activity by age group (for labour-force rates by age and for the 15+ universe)
    d = t17("16")
    d = d[(d.age_group != "10 AND ABOVE") & d.gender.isin(SEX)]
    acts = {"WORKING": "working", "SEEKING WORK": "seeking", "STUDENT": "student", "HOUSEKEEPING": "housekeeping", "OTHER": "other"}
    for (p, ds, f, a, g, ag), grp in d.groupby(["prov", "dist", "fata", "area", "gender", "age_group"]):
        m = dict(zip(grp.work_activity, grp["count"]))
        tot = m.get("TOTAL POPULATION")
        lab = ag.replace("75 AND ABOVE", "75+").replace(" ", "")
        for k, v in acts.items():
            add(Y, p, ds, f, a, SEX[g], f"actage:{lab}:{v}", m.get(k, 0), tot)
    # T17 disabled population (den = T1 population, added later in the indicator layer)
    d = t17("17")
    d = d[d.age_group == "ALL AGES"]
    for _, r in d.iterrows():
        sx = SEX.get(r.gender)
        if sx:
            add(Y, r.prov, r.dist, r.fata, r.area, sx, "disabled_n", r["count"])
    # T12 literacy by age group (2017), mapped to the dashboard's age groups
    d = t17("12")
    d = d[d.literacy_status == "TOTAL LITERATE"]
    g12 = {"10 - 14": "10–14", "15 - 19": "15–19", "20 - 24": "20–24", "25 - 29": "25–34", "30 - 34": "25–34",
           "35 - 39": "35–44", "40 - 44": "35–44", "45 - 49": "45–54", "50 - 54": "45–54", "55 - 59": "55–64",
           "60 - 64": "55–64", "65 - 69": "65+", "70 - 74": "65+", "75 AND ABOVE": "65+"}
    d = d[d.age_group.isin(g12)].assign(g=lambda x: x.age_group.map(g12))
    d = d[d.gender.isin(SEX)]
    agg = d.groupby(["prov", "dist", "fata", "area", "gender", "g"])[["count", "total_population"]].sum().reset_index()
    for _, r in agg.iterrows():
        add(Y, r.prov, r.dist, r.fata, r.area, SEX[r.gender], f"litage:{r.g}", r["count"], r.total_population)
    for (p, ds, f, a, g), grp in d[d.g.isin(["15–19", "20–24"])].groupby(["prov", "dist", "fata", "area", "gender"]):
        add(Y, p, ds, f, a, SEX[g], "litage:15–24", grp["count"].sum(), grp.total_population.sum())
    # T15 attainment of adults 25+ (2017), dashboard levels
    d = t17("15")
    d = d[d.age_group.isin(["25 - 29", "30 - 34", "35 - 39", "40 AND ABOVE"]) & d.gender.isin(SEX)]
    lv = {"NEVER ATTAINED": "None / < Primary", "BELOW PRIMARY": "None / < Primary", "PRIMARY": "Primary", "MIDDLE": "Middle",
          "MATRIC": "Matric", "INTERMEDIATE": "Intermediate", "GRADUATE": "Bachelor+", "MASTERS AND ABOVE": "Bachelor+"}
    d = d[d.ed_attainment.isin(lv)].assign(lv=lambda x: x.ed_attainment.map(lv))
    for (p, ds, f, a, g), grp in d.groupby(["prov", "dist", "fata", "area", "gender"]):
        tot = grp["count"].sum()
        for k, v in grp.groupby("lv")["count"].sum().items():
            add(Y, p, ds, f, a, SEX[g], f"edu25:{k}", v, tot)
        add(Y, p, ds, f, a, SEX[g], "matric_plus25",
            grp[grp.lv.isin(["Matric", "Intermediate", "Bachelor+"])]["count"].sum(), tot)
    # T6 marital status by age group (2017)
    d = t17("06")
    d = d[(d.age_group != "15 AND ABOVE") & d.gender.isin(SEX)]
    for (p, ds, f, a, g, ag), grp in d.groupby(["prov", "dist", "fata", "area", "gender", "age_group"]):
        m = dict(zip(grp.marital_status, grp["count"]))
        tot = m.get("TOTAL") or sum(v for k, v in m.items() if k != "TOTAL")
        lab = ag.replace("75 AND ABOVE", "75+").replace(" ", "")
        for key, st_ in [("NEVER MARRIED", "never"), ("MARRIED", "married"), ("WIDOWED", "widowed"), ("DIVORCED", "divorced")]:
            add(Y, p, ds, f, a, SEX[g], f"marage:{lab}:{st_}", m.get(key, 0), tot)
    # T8 relationship to head (2017), all ages
    d = t17("08")
    d = d[(d.age_group == "ALL AGES") & d.gender.isin(SEX)]
    relmap = {"HEAD": "Head", "SPOUSE": "Spouse", "SON/DAUGHTER": "Child", "DAUGHTER/SON IN LAW": "Other relative",
              "GRAND SON/GRAND DAUGHTER": "Other relative", "FATHER/MOTHER": "Other relative",
              "BROTHER/SISTER": "Other relative", "OTHER RELATIVE": "Other relative", "NON-RELATIVE": "Non-relative"}
    for (p, ds, f, a, g), grp in d.groupby(["prov", "dist", "fata", "area", "gender"]):
        tot = grp.loc[grp.household_head_relationship == "TOTAL", "count"].sum()
        for k, v in grp[grp.household_head_relationship.isin(relmap)].assign(k=lambda x: x.household_head_relationship.map(relmap)).groupby("k")["count"].sum().items():
            add(Y, p, ds, f, a, SEX[g], f"relhh:{k}", v, tot)
    # T9 religion
    d = t17("09")
    rel = {"MUSLIM": "Muslim", "CHRISTIAN": "Christian", "HINDU": "Hindu (incl. Scheduled Castes)",
           "SCHEDULED CASTES": "Hindu (incl. Scheduled Castes)", "AHMADI": "Ahmadi", "OTHERS": "Other"}
    for (p, ds, f, a, g), grp in d.groupby(["prov", "dist", "fata", "area", "gender"]):
        sx = SEX.get(g)
        if not sx:
            continue
        tot = grp.loc[grp.religious_affiliation == "TOTAL", "count"].sum()
        agg = grp[grp.religious_affiliation != "TOTAL"].assign(k=lambda x: x.religious_affiliation.map(rel)).groupby("k")["count"].sum()
        for k, v in agg.items():
            add(Y, p, ds, f, a, sx, f"rel:{k}", v, tot)
    # T11 mother tongue (Okara district not published by PBS)
    d = t17("11")
    lang = {"URDU": "Urdu", "PUNJABI": "Punjabi", "SINDHI": "Sindhi", "PUSHTO": "Pashto", "BALOCHI": "Balochi",
            "KASHMIRI": "Other", "SARAIKI": "Saraiki", "HINDKO": "Hindko", "BRAHVI": "Brahui", "OTHER": "Other"}
    for (p, ds, f, a, g), grp in d.groupby(["prov", "dist", "fata", "area", "gender"]):
        sx = SEX.get(g)
        if not sx:
            continue
        sub = grp[grp.mother_tongue.isin(lang)]
        tot = sub["count"].sum()
        for k, v in sub.assign(k=sub.mother_tongue.map(lang)).groupby("k")["count"].sum().items():
            add(Y, p, ds, f, a, sx, f"lang:{k}", v, tot)
    # Housing tables are by tenure; sum over tenure.
    d = t17("30")
    for (p, ds, f, a), grp in d.groupby(["prov", "dist", "fata", "area"]):
        tot = grp["count"].sum()
        add(Y, p, ds, f, a, "All", "hu_owned", grp.loc[grp.ownership_status == "OWNED", "count"].sum(), tot)
        add(Y, p, ds, f, a, "All", "hu_rented", grp.loc[grp.ownership_status == "RENTED", "count"].sum(), tot)
        rooms = grp.number_of_rooms.astype(str)
        add(Y, p, ds, f, a, "All", "rooms_1", grp.loc[rooms == "1", "count"].sum(), tot)
        add(Y, p, ds, f, a, "All", "rooms_2", grp.loc[rooms == "2", "count"].sum(), tot)
        add(Y, p, ds, f, a, "All", "rooms_3", grp.loc[rooms == "3", "count"].sum(), tot)
        add(Y, p, ds, f, a, "All", "rooms_4p", grp.loc[~rooms.isin(["1", "2", "3"]), "count"].sum(), tot)
    # Tables 33/35/37: the converted CSVs have misaligned rows, so read PBS's own district PDFs.
    t1 = t17("01").drop_duplicates("district_code").set_index("district_code")[["prov", "dist", "fata"]]
    raw = os.path.join(sys.argv[1], "district_tables_raw")
    for t in ("33", "35", "37"):
        for pdf in glob.glob(os.path.join(raw, "*", f"*{t}.pdf")):
            code = int(os.path.basename(pdf)[:-6])
            if code not in t1.index:
                continue
            p, ds, f = t1.loc[code]
            for a, v in parse_housing_pdf(pdf).items():
                if t == "33":
                    wall_tot = sum(x for (g, s, _), x in v.items() if g == "WALL" and s == "")
                    roof_tot = sum(x for (g, s, _), x in v.items() if g == "ROOF" and s == "")
                    add(Y, p, ds, f, a, "All", "wall_brick", v.get(("WALL", "", "BAKED BRICKS / BLOCKS / STONES"), 0), wall_tot)
                    add(Y, p, ds, f, a, "All", "wall_mud", v.get(("WALL", "", "UNBAKED BRICKS / MUD"), 0), wall_tot)
                    add(Y, p, ds, f, a, "All", "roof_rcc", v.get(("ROOF", "", "RCC / RBC"), 0), roof_tot)
                elif t == "35":
                    tot = v.get(("", "", "TOTAL"))
                    w_in = v.get(("SOURCE OF DRINKING WATER", "", "INSIDE"), 0)
                    w_tap = v.get(("SOURCE OF DRINKING WATER", "INSIDE", "TAP"), 0) + v.get(("SOURCE OF DRINKING WATER", "OUTSIDE", "TAP"), 0)
                    add(Y, p, ds, f, a, "All", "water_inside", w_in, tot)
                    add(Y, p, ds, f, a, "All", "water_tap", w_tap, tot)
                    add(Y, p, ds, f, a, "All", "fuel_gas", v.get(("COOKING FUEL USED", "", "GAS"), 0), tot)
                    add(Y, p, ds, f, a, "All", "fuel_wood", v.get(("COOKING FUEL USED", "", "WOOD"), 0), tot)
                    add(Y, p, ds, f, a, "All", "light_elec", v.get(("SOURCE OF LIGHTING", "", "ELECTRICITY"), 0), tot)
                else:
                    tot = v.get(("", "", "TOTAL"))
                    add(Y, p, ds, f, a, "All", "kitchen_sep", v.get(("KITCHEN", "", "SEPARATE"), 0), tot)
                    add(Y, p, ds, f, a, "All", "bath_none", v.get(("BATHROOM", "", "NONE"), 0), tot)
                    add(Y, p, ds, f, a, "All", "bath_sep", v.get(("BATHROOM", "", "SEPARATE"), 0), tot)
                    add(Y, p, ds, f, a, "All", "toilet_none", v.get(("LATRINE", "", "NONE"), 0), tot)


GROUPS = {"SOURCE OF DRINKING WATER", "COOKING FUEL USED", "SOURCE OF LIGHTING", "KITCHEN", "BATHROOM",
          "LATRINE", "WALL", "ROOF"}
AREA_LINES = {"ALL LOCALITIES": "Total", "OVERALL": "Total", "RURAL": "Rural", "URBAN": "Urban"}


def parse_housing_pdf(path):
    """Return {area: {(group, subgroup, label): total_housing_units}} from a PBS 2017 district table PDF.
    Rows read 'LABEL  owned  rented  rent-free  TOTAL  percent'; the TOTAL column is the 4th number."""
    import re
    import subprocess
    txt = subprocess.run(["pdftotext", "-layout", path, "-"], capture_output=True, text=True).stdout
    out, area, group, sub = {}, None, "", ""
    for line in txt.splitlines():
        s = line.strip()
        if not s:
            continue
        key = s.rstrip(":").strip()
        if key in AREA_LINES:
            area, group, sub = AREA_LINES[key], "", ""
            out.setdefault(area, {})
            continue
        if key in GROUPS:
            group, sub = key, ""
            continue
        if area is None:
            continue
        m = re.match(r"^([A-ZÓ/,().\- ]+?)\s{2,}([\d,\-\s.]+)$", s)
        if not m:
            continue
        label = re.sub(r"\s*/\s*", " / ", m.group(1).replace("Ó", "O").rstrip(" :")).strip()
        nums = [x for x in m.group(2).split() if x]
        if len(nums) < 4:
            continue
        val = nums[3].replace(",", "")
        val = 0.0 if val in ("-", "") else float(val)
        if label in ("TOTAL", "PERCENT"):
            if label == "TOTAL":
                out[area][("", "", "TOTAL")] = val
            group = sub = ""
            continue
        if group == "SOURCE OF DRINKING WATER" and label in ("INSIDE", "OUTSIDE"):
            out[area][(group, "", label)] = val
            sub = label
            continue
        label = label.replace("ELECTRIC / HAND PUMP", "ELECTRIC/HAND PUMP")
        out[area][(group, sub, label)] = out[area].get((group, sub, label), 0) + val
    return out


# ───────────────────────────────── 2023 ─────────────────────────────────
def t23(n):
    frames = []
    for fpath in glob.glob(os.path.join(SRC23, f"table_{n}_*_district.csv")):
        prov_key = os.path.basename(fpath).split("_")[-2]
        df = pd.read_csv(fpath)
        # PBS lists Tando Muhammad Khan twice in Sindh; the second block is a sub-unit, not the district.
        keys = [c for c in df.columns if not pd.api.types.is_numeric_dtype(df[c])]
        df = df.drop_duplicates(subset=keys, keep="first").copy()
        df["prov"] = PROV23[prov_key]
        df["dist"] = df["name_admin_unit"].str.strip().str.title().replace(DIST_ALIAS_23)
        df["fata"] = df["name_admin_unit"].str.strip().str.upper().isin(EX_FATA_23)
        frames.append(df)
    return pd.concat(frames, ignore_index=True)


def by_area(r, prefix_map):
    """Yield (area, sex, value) from wide columns like male_overall, female_rural ..."""
    out = []
    for a_key, a in [("overall", "Total"), ("rural", "Rural"), ("urban", "Urban")]:
        for s_key, sx in prefix_map:
            col = f"{s_key}_{a_key}"
            if col in r.index:
                out.append((a, sx, r[col]))
    return out


SEXCOLS = [("all_sexes", "All"), ("male", "Male"), ("female", "Female")]


def build_2023():
    Y = 2023
    d = t23("01")
    for _, r in d.iterrows():
        a = AREA[r.region]
        k = (Y, r.prov, r.dist, r.fata, a)
        add(*k, "All", "pop", r.all_sexes)
        add(*k, "Male", "pop", r.male)
        add(*k, "Female", "pop", r.female)
        if a == "Total":
            add(*k, "All", "area_km2", r.area_sqkm)
            add(*k, "All", "pop_prev", r.pop_2017)
    # T5 selected age groups
    d = t23("05")
    col = "age_col"
    agecols = [c for c in d.columns if "age_group" in c]
    d[col] = d[agecols].bfill(axis=1).iloc[:, 0]  # column name differs between province files
    for (p, ds, f), grp in d.groupby(["prov", "dist", "fata"]):
        g = grp.set_index(col)
        if "ALL AGES" not in g.index:
            continue
        for a, sx, tot in by_area(g.loc["ALL AGES"], SEXCOLS):
            sk = dict((v, k) for k, v in SEXCOLS)[sx]
            ak = {"Total": "overall", "Rural": "rural", "Urban": "urban"}[a]
            u15 = g.loc["UNDER 15", f"{sk}_{ak}"]
            a1564 = g.loc["15 - 64", f"{sk}_{ak}"]
            a65 = g.loc["65 &  ABOVE", f"{sk}_{ak}"]
            add(Y, p, ds, f, a, sx, "age_u15", u15, tot)
            add(Y, p, ds, f, a, sx, "age_15_64", a1564, tot)
            add(Y, p, ds, f, a, sx, "age_65p", a65, tot)
    # T8 five-year age groups (sum over relationship to head)
    d = t23("08")
    num_cols = [c for c in d.columns if c.endswith(("_overall", "_rural", "_urban"))]
    agg = d.groupby(["prov", "dist", "fata", "age_group"])[num_cols].sum().reset_index()
    for (p, ds, f), grp in agg.groupby(["prov", "dist", "fata"]):
        g = grp.set_index("age_group")
        if "ALL AGES" not in g.index:
            continue
        for ag in g.index:
            if ag == "ALL AGES":
                continue
            lo = ag.split(" - ")[0].replace(" & ABOVE", "").strip()
            lab = f"{int(lo):02d}-{int(ag.split(' - ')[1]):02d}" if " - " in ag else "75+"
            for a, sx, v in by_area(g.loc[ag], SEXCOLS):
                sk = dict((v2, k2) for k2, v2 in SEXCOLS)[sx]
                ak = {"Total": "overall", "Rural": "rural", "Urban": "urban"}[a]
                add(Y, p, ds, f, a, sx, f"age5:{lab}", v, g.loc["ALL AGES", f"{sk}_{ak}"])
    # T6 marital status 15+
    d = t23("06")
    d = d[d.age_group.str.replace(" ", "") == "15&ABOVE"]
    mcols = [("all_sexes", "All"), ("male", "Male"), ("female", "Female")]
    for (p, ds, f), grp in d.groupby(["prov", "dist", "fata"]):
        g = grp.set_index("marital_status")
        for a_key, a in [("overall", "Total"), ("rural", "Rural"), ("urban", "Urban")]:
            for s_key, sx in mcols:
                c = f"{s_key}_{a_key}"
                tot = g[c].sum()
                get = lambda k: g[c].get(k, 0)
                add(Y, p, ds, f, a, sx, "mar_never", get("NEVER MARRIED"), tot)
                add(Y, p, ds, f, a, sx, "mar_married", get("MARRIED"), tot)
                add(Y, p, ds, f, a, sx, "mar_widowed", get("WIDOWED"), tot)
                add(Y, p, ds, f, a, sx, "mar_divorced", get("DIVORCED") + get("SEPERATION"), tot)
    # T13a: population aged 5-16 (denominator for the out-of-school rate)
    d13 = t23("13a")
    d13 = d13[(d13.vars == "Population") & (d13.age_bracket.str.replace(" ", "") == "5-16")]
    pop516 = {}
    for _, r in d13.iterrows():
        for a, sx, v in by_area(r, SEXCOLS):
            pop516[(r.prov, r.dist, a, sx)] = v
    # Fallback where Table 13a omits the 5-16 population (15 large districts): 5-9 + 10-14 + 2/5 of 15-19
    # from Table 8 (checked on districts with both: within ~1%).
    d8 = t23("08")
    c8 = [c for c in d8.columns if c.endswith(("_overall", "_rural", "_urban"))]
    a8 = d8.groupby(["prov", "dist", "age_group"])[c8].sum()
    for (p, ds), g in a8.groupby(level=[0, 1]):
        g = g.droplevel([0, 1])
        if not {"05 - 09", "10 - 14", "15 - 19"} <= set(g.index):
            continue
        est = g.loc["05 - 09"] + g.loc["10 - 14"] + 0.4 * g.loc["15 - 19"]
        for a, sx, v in by_area(est, SEXCOLS):
            if pd.isna(pop516.get((p, ds, a, sx))):
                pop516[(p, ds, a, sx)] = v
    # T12 literacy / schooling
    d = t23("12")
    for (p, ds, f), grp in d.groupby(["prov", "dist", "fata"]):
        g = grp.set_index("vars")
        for a_key, a in [("overall", "Total"), ("rural", "Rural"), ("urban", "Urban")]:
            for s_key, sx in SEXCOLS:
                c = f"{s_key}_{a_key}"
                v = lambda k: g.at[k, c] if k in g.index else None
                add(Y, p, ds, f, a, sx, "lit10", v("Literate >=10"), v("Population >=10"))
                add(Y, p, ds, f, a, sx, "never_school5", v("Never to School (all)"), v("Population >=5"))
                add(Y, p, ds, f, a, sx, "primary_completed5", v("Primary Completed"), v("Population >=5"))
                add(Y, p, ds, f, a, sx, "oosc_n", v("Out of School Children (5-16)"))
                add(Y, p, ds, f, a, sx, "oosc516", v("Out of School Children (5-16)"), pop516.get((p, ds, a, sx)))
    # T13a literacy by age bracket (2023): 10–14 and 15–24 only (other brackets do not match earlier censuses)
    d = t23("13a")
    d = d[d.vars.isin(["Literate", "Population"])].copy()
    d["br"] = d.age_bracket.str.replace(" ", "")
    d = d[d.br.isin(["10-12", "13-14", "15-24"])]
    d["g"] = d.br.map({"10-12": "10–14", "13-14": "10–14", "15-24": "15–24"})
    numc = [c for c in d.columns if c.endswith(("_overall", "_rural", "_urban"))]
    agg = d.groupby(["prov", "dist", "fata", "g", "vars"])[numc].sum(min_count=1)
    # Fallback base where Table 13a omits the population: Table 8 five-year groups (identical where both exist)
    d8 = t23("08")
    c8 = [c for c in d8.columns if c.endswith(("_overall", "_rural", "_urban"))]
    a8 = d8.groupby(["prov", "dist", "age_group"])[c8].sum()
    base = {}
    for (p, ds), g8 in a8.groupby(level=[0, 1]):
        g8 = g8.droplevel([0, 1])
        if "10 - 14" in g8.index:
            base[(p, ds, "10–14")] = g8.loc["10 - 14"]
        if {"15 - 19", "20 - 24"} <= set(g8.index):
            base[(p, ds, "15–24")] = g8.loc["15 - 19"] + g8.loc["20 - 24"]
    for (p, ds, f, g), grp in agg.groupby(level=[0, 1, 2, 3]):
        grp = grp.droplevel([0, 1, 2, 3])
        if "Literate" not in grp.index:
            continue
        for a_key, a in [("overall", "Total"), ("rural", "Rural"), ("urban", "Urban")]:
            for s_key, sx in SEXCOLS:
                c = f"{s_key}_{a_key}"
                if c not in grp.columns:
                    continue
                den = grp.at["Population", c] if "Population" in grp.index else None
                num_ = grp.at["Literate", c]
                if den is None or pd.isna(den) or (pd.notna(num_) and den < num_):   # missing or incomplete base
                    b = base.get((p, ds, g))
                    den = b[c] if b is not None and c in b.index else None
                add(Y, p, ds, f, a, sx, f"litage:{g}", grp.at["Literate", c], den)
    # T6 marital status by age group (2023)
    d = t23("06")
    d = d[d.age_group.str.replace(" ", "") != "15&ABOVE"].copy()
    d["lab"] = d.age_group.str.replace(" ", "").str.replace("&ABOVE", "+")
    stmap = {"NEVER MARRIED": "never", "MARRIED": "married", "WIDOWED": "widowed", "DIVORCED": "divorced", "SEPERATION": "divorced"}
    d["st"] = d.marital_status.map(stmap)
    numc = [c for c in d.columns if c.endswith(("_overall", "_rural", "_urban"))]
    for (p, ds, f, lab), grp in d.groupby(["prov", "dist", "fata", "lab"]):
        g = grp.groupby("st")[numc].sum()
        for a_key, a in [("overall", "Total"), ("rural", "Rural"), ("urban", "Urban")]:
            for s_key, sx in [("all_sexes", "All"), ("male", "Male"), ("female", "Female")]:
                c = f"{s_key}_{a_key}"
                tot = g[c].sum()
                for st_, v in g[c].items():
                    add(Y, p, ds, f, a, sx, f"marage:{lab}:{st_}", v, tot)
    # T8 relationship to head (2023), all ages
    d = t23("08")
    d = d[d.age_group == "ALL AGES"].copy()
    relmap = {"HEAD": "Head", "SPOUSE": "Spouse", "SON/DAUGHTER": "Child", "NON-RELATIVE": "Non-relative"}
    d["k"] = d.rel_hh_head.map(relmap).fillna("Other relative")
    numc = [c for c in d.columns if c.endswith(("_overall", "_rural", "_urban"))]
    for (p, ds, f), grp in d.groupby(["prov", "dist", "fata"]):
        g = grp.groupby("k")[numc].sum()
        for a_key, a in [("overall", "Total"), ("rural", "Rural"), ("urban", "Urban")]:
            for s_key, sx in SEXCOLS:
                c = f"{s_key}_{a_key}"
                tot = g[c].sum()
                for k, v in g[c].items():
                    add(Y, p, ds, f, a, sx, f"relhh:{k}", v, tot)
    # T16 disability
    d = t23("16")
    d = d[d.disab_func_lim.isin(["Population", "Disability"])]
    for (p, ds, f), grp in d.groupby(["prov", "dist", "fata"]):
        g = grp.set_index("disab_func_lim")
        for a, sx, v in by_area(g.loc["Disability"], SEXCOLS):
            sk = dict((v2, k2) for k2, v2 in SEXCOLS)[sx]
            ak = {"Total": "overall", "Rural": "rural", "Urban": "urban"}[a]
            add(Y, p, ds, f, a, sx, "disabled_n", v)
    # T9 religion
    d = t23("09")
    rel = {"MUSLIM": "Muslim", "CHRISTIAN": "Christian", "HINDU JATI": "Hindu (incl. Scheduled Castes)",
           "SCHEDULED CASTE": "Hindu (incl. Scheduled Castes)", "QADIANI/AHMADI": "Ahmadi",
           "OTHERS": "Other", "PARSI": "Other", "SIKH": "Other"}
    d["k"] = d.religion.map(rel)
    numc = [c for c in d.columns if c.endswith(("_overall", "_rural", "_urban"))]
    for (p, ds, f), grp in d.groupby(["prov", "dist", "fata"]):
        g = grp.groupby("k")[numc].sum()
        for a_key, a in [("overall", "Total"), ("rural", "Rural"), ("urban", "Urban")]:
            for s_key, sx in SEXCOLS:
                c = f"{s_key}_{a_key}"
                tot = g[c].sum()
                for k, v in g[c].items():
                    add(Y, p, ds, f, a, sx, f"rel:{k}", v, tot)
    # T11 mother tongue
    d = t23("11")
    d = d[d.language != "TOTAL"]
    lang = {"URDU": "Urdu", "PUNJABI": "Punjabi", "SINDHI": "Sindhi", "PUSHTO": "Pashto", "BALOCHI": "Balochi",
            "SARAIKI": "Saraiki", "HINDKO": "Hindko", "BRAHVI": "Brahui"}
    d["k"] = d.language.map(lang).fillna("Other")
    numc = [c for c in d.columns if c.endswith(("_overall", "_rural", "_urban"))]
    for (p, ds, f), grp in d.groupby(["prov", "dist", "fata"]):
        g = grp.groupby("k")[numc].sum()
        for a_key, a in [("overall", "Total"), ("rural", "Rural"), ("urban", "Urban")]:
            for s_key, sx in SEXCOLS:
                c = f"{s_key}_{a_key}"
                tot = g[c].sum()
                for k, v in g[c].items():
                    add(Y, p, ds, f, a, sx, f"lang:{k}", v, tot)
    # Housing (households)
    def housing(n, spec):
        d = t23(n)
        for _, r in d.iterrows():
            a = AREA[r.region]
            for lab, expr in spec.items():
                add(Y, r.prov, r.dist, r.fata, a, "All", lab, expr(r), r.households)
    # exact household counts from T22 (population / rounded average size was up to ~1% off)
    for _, r in t23("22").iterrows():
        add(Y, r.prov, r.dist, r.fata, AREA[r.region], "All", "households", r.households)
    housing("22", {"light_elec": lambda r: r.light_elect, "light_solar": lambda r: r.light_solar,
                   "fuel_gas": lambda r: r.fuel_gas + r.fuel_lpgcng, "fuel_wood": lambda r: r.fuel_firewood,
                   "kitchen_sep": lambda r: r.sep_kitchen})
    housing("23", {"water_inside": lambda r: r.drink_wtr_inside, "water_tap": lambda r: r.drink_wtr_tap,
                   "water_improved": lambda r: r.drink_wtr_improve})
    housing("24", {"toilet_none": lambda r: r.toilet_none, "toilet_flush": lambda r: r.toilet_flush,
                   "bath_none": lambda r: r.washroom_none, "bath_sep": lambda r: r.washroom_separate})
    housing("25", {"hu_owned": lambda r: r.res_st_owned, "hu_rented": lambda r: r.res_st_rented,
                   "rooms_1": lambda r: r.no_rooms_one, "rooms_2": lambda r: r.no_rooms_two,
                   "rooms_3": lambda r: r.no_rooms_three, "rooms_4p": lambda r: r.no_rooms_grtreq_four,
                   "owner_female": lambda r: r.owner_gender_female})
    d = t23("20")
    for (p, ds, f), grp in d.groupby(["prov", "dist", "fata"]):
        g = grp.set_index("hh_type")
        for a_key, a in [("overall", "Total"), ("rural", "Rural"), ("urban", "Urban")]:
            add(Y, p, ds, f, a, "All", "pakka_unit", g.at["PAKKA", a_key], g.at["TOTAL", a_key])
            add(Y, p, ds, f, a, "All", "kacha_unit", g.at["KACHA", a_key], g.at["TOTAL", a_key])


if __name__ == "__main__":
    build_2017()
    build_2023()
    df = pd.DataFrame(rows)
    df = df.dropna(subset=["num"])
    os.makedirs(OUT_DIR, exist_ok=True)
    df.to_parquet(os.path.join(OUT_DIR, "pbs_2017_2023.parquet"), index=False)
    df.to_csv(os.path.join(OUT_DIR, "pbs_2017_2023.csv"), index=False)
    print(df.shape, df.indicator.nunique(), "indicators")
    print(df.groupby("year").district.nunique())
