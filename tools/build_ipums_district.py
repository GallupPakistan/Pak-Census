"""District-level (DISTPK) indicator table from the IPUMS-I microdata, in the same long shape as
data_official/pbs_2017_2023.parquet: year | province | division | distpk | district | area | sex | indicator | num | den.
Weighted with PERWT (persons) or HHWT (households, PERNUM = 1). Aggregates only, no microdata."""
import sys, duckdb, pandas as pd
src = sys.argv[1] if len(sys.argv) > 1 else "data"
out = sys.argv[2] if len(sys.argv) > 2 else "data/ipums_district_1973_1998.parquet"
NAMES = {111:"Bannu",112:"Lakki Marwat",121:"D.I. Khan",122:"Tank",131:"Abbottabad",132:"Batagram",133:"Haripur",134:"Kohistan",
135:"Mansehra",139:"Hazara (old district)",141:"Hangu",142:"Karak",143:"Kohat",151:"Buner",152:"Chitral",153:"Dir",154:"Malakand",
155:"Shangla",156:"Swat",157:"Upper Dir",158:"Lower Dir",161:"Mardan",162:"Swabi",171:"Charsadda",172:"Nowshera",173:"Peshawar",
311:"Bahawalnagar",312:"Bahawalpur",313:"Rahim Yar Khan",321:"Dera Ghazi Khan",322:"Layyah",323:"Muzaffargarh",324:"Rajanpur",
331:"Faisalabad",332:"Jhang",333:"Toba Tek Singh",341:"Gujranwala",342:"Gujrat",343:"Hafizabad",344:"Mandi Bahauddin",345:"Narowal",
346:"Sialkot",351:"Kasur",352:"Lahore",353:"Okara",354:"Sheikhupura",361:"Khanewal",362:"Lodhran",363:"Multan",364:"Pakpattan",
365:"Sahiwal",366:"Vehari",371:"Attock",372:"Chakwal",373:"Jhelum",374:"Rawalpindi",381:"Bhakkar",382:"Khushab",383:"Mianwali",
384:"Sargodha",411:"Badin",412:"Dadu",413:"Hyderabad",414:"Thatta",421:"Karachi Central",422:"Karachi East",423:"Karachi South",
424:"Karachi West",425:"Malir",429:"Karachi (old district)",431:"Jacobabad",432:"Larkana",433:"Shikarpur",441:"Mirpur Khas",
442:"Sanghar",443:"Tharparkar",444:"Umerkot",451:"Ghotki",452:"Khairpur",453:"Naushahro Feroze",454:"Nawabshah",455:"Sukkur",
511:"Awaran",512:"Kalat",513:"Kharan",514:"Khuzdar",515:"Lasbela",516:"Mastung",521:"Gwadar",522:"Kech (Turbat)",523:"Panjgur",
529:"Mekran (old district)",531:"Bolan",532:"Jaffarabad",533:"Jhal Magsi",534:"Nasirabad",541:"Chagai",542:"Killa Abdullah",
543:"Pishin",544:"Quetta",551:"Dera Bugti",552:"Kohlu",553:"Sibi",554:"Ziarat",559:"Kachhi",561:"Barkhan",562:"Killa Saifullah",
563:"Loralai",564:"Musakhel",565:"Zhob",611:"Islamabad"}
PROV = {1:"Khyber Pakhtunkhwa",3:"Punjab",4:"Sindh",5:"Balochistan",6:"Islamabad"}
DIV = {586001001:"Bannu & D.I. Khan",586001002:"Hazara, Kohat, Malakand, Mardan, Peshawar",586003001:"Bahawalpur",
586003002:"D.G. Khan, Gujranwala, Lahore, Multan",586003003:"Faisalabad & Sargodha",586003004:"Rawalpindi & Islamabad",
586004001:"Hyderabad & Mirpur Khas",586004002:"Karachi",586004003:"Larkana & Sukkur",586005001:"Kalat & Mekran",
586005002:"Nasirabad & Sibi",586005003:"Quetta & Zhob"}
P = "PERWT"; H = "PERNUM = 1 AND HHWT > 0"
# indicator: (weight, numerator condition, denominator condition, by sex?)
IND = {
 "pop":            (P, "TRUE", None, True),
 "households":     ("HHWT", H, None, False),
 "lit10":          (P, "LIT = 2", "LIT IN (1,2) AND AGE BETWEEN 10 AND 998", True),
 "matric_plus25":  (P, "(EDUCPK IN (310,320) OR EDUCPK BETWEEN 410 AND 424)",
                    "AGE BETWEEN 25 AND 998 AND (EDUCPK IN (100,210,220,230,310,320) OR EDUCPK BETWEEN 410 AND 424)", True),
 "mar_married":    (P, "MARST = 2", "MARST IN (1,2,3,4) AND AGE BETWEEN 15 AND 998", True),
 "mar_never":      (P, "MARST = 1", "MARST IN (1,2,3,4) AND AGE BETWEEN 15 AND 998", True),
 "age_u15":        (P, "AGE < 15", "AGE < 999", True),
 "age_65p":        (P, "AGE BETWEEN 65 AND 998", "AGE < 999", True),
 "light_elec":     ("HHWT", f"{H} AND ELECTRIC = 1", f"{H} AND ELECTRIC IN (1,2)", False),
 "water_inside":   ("HHWT", f"{H} AND WATSUP = 11", f"{H} AND WATSUP IN (11,14,20)", False),
 "fuel_gas":       ("HHWT", f"{H} AND FUELCOOK = 30", f"{H} AND FUELCOOK IN (30,42,51,70)", False),
 "fuel_wood":      ("HHWT", f"{H} AND FUELCOOK = 51", f"{H} AND FUELCOOK IN (30,42,51,70)", False),
 "wall_pakka":     ("HHWT", f"{H} AND WALL = 501", f"{H} AND WALL IN (340,501,515,600)", False),
 "roof_rcc":       ("HHWT", f"{H} AND ROOF = 12", f"{H} AND ROOF IN (12,13,42,80)", False),
 "kitchen_sep":    ("HHWT", f"{H} AND KITCHEN = 24", f"{H} AND KITCHEN IN (10,24,25)", False),
 "bath_sep":       ("HHWT", f"{H} AND BATH = 3", f"{H} AND BATH IN (1,3,4)", False),
 "hu_owned":       ("HHWT", f"{H} AND OWNERSHIPD = 100", f"{H} AND OWNERSHIPD IN (100,210,250)", False),
 "rooms_1":        ("HHWT", f"{H} AND ROOMS = 1", f"{H} AND ROOMS BETWEEN 1 AND 6", False),
}
con = duckdb.connect(); con.execute("SET threads=2")
con.execute(f"CREATE VIEW c AS SELECT * FROM read_parquet('{src}/pak_census_*.parquet')")
frames = []
for name, (w, num, den, bysex) in IND.items():
    dsql = f"SUM(CASE WHEN {den} THEN {w} END)" if den else "NULL"
    numc = f"({den}) AND ({num})" if den else num
    for sexcol, sexexpr in [("All", "'All'")] + ([("sex", "CASE SEX WHEN 1 THEN 'Male' WHEN 2 THEN 'Female' END")] if bysex else []):
        for areaexpr in ["'Total'", "CASE URBAN WHEN 1 THEN 'Rural' WHEN 2 THEN 'Urban' END"]:
            frames.append(con.execute(f"""SELECT YEAR AS year, GEO2_PK AS geo2, DISTPK AS distpk, {areaexpr} AS area, {sexexpr} AS sex,
                '{name}' AS indicator, COALESCE(SUM(CASE WHEN {numc} THEN {w} END), 0) AS num, {dsql} AS den
                FROM c GROUP BY ALL""").df())
df = pd.concat(frames, ignore_index=True)
df = df[df.sex.notna() & df.area.notna()]
# household-only indicators with no data for that year (housing is 1998 only; 1981 has no household weights by unit)
df = df[~(df.den.notna() & (df.den == 0))]
df = df[~(df.den.isna() & (df.indicator != "pop") & (df.indicator != "households"))]
# 1981 has no household structure in the IPUMS sample (every person is PERNUM 1), so no household count for 1981
df = df[~((df.indicator == "households") & ((df.year == 1981) | (df.num == 0)))]
# 1973 code 611 covers Rawalpindi + Islamabad together (Rawalpindi has no separate code that year)
df.loc[(df.year == 1973) & (df.distpk == 611), "note"] = "1973: Rawalpindi and Islamabad combined"

df["district"] = df.distpk.map(NAMES); df["province"] = (df.distpk // 100).map(PROV); df["division"] = df.geo2.map(DIV)
# PBS 2017/2023 district with the same name (names only: boundaries changed between censuses)
TO_PBS = {"D.I. Khan": "Dera Ismail Khan", "Kech (Turbat)": "Kech", "Nawabshah": "Shaheed Benazirabad", "Bolan": "Kachhi",
          "Umerkot": "Umer Kot"}
OLD = {"Hazara (old district)", "Karachi (old district)", "Mekran (old district)"}
df["pbs_district"] = df.district.map(lambda d: None if d in OLD else TO_PBS.get(d, d))
df = df[["year","province","division","distpk","district","area","sex","indicator","num","den","note","pbs_district"]]
missing = df[df.district.isna()].distpk.unique()
assert len(missing) == 0, f"unlabelled DISTPK codes: {missing}"
df.to_parquet(out, index=False); df.to_csv(out.replace(".parquet", ".csv"), index=False)
print(len(df), "rows ->", out)
