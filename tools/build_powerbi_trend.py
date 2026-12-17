"""One long table for Power BI: 1973/1981/1998 (IPUMS district samples) + 2017/2023 (PBS district tables),
keyed to the Digital Census Power BI district names (Master_Table[District])."""
import sys, pandas as pd
mt_path = sys.argv[1]   # parquet export of Power BI Master_Table (District, Division_1, Regions 12)
out = sys.argv[2]
ip = pd.read_parquet("data/ipums_district_1973_1998.parquet")
pb = pd.read_parquet("data_official/pbs_2017_2023.parquet")
LABELS = {"pop": "Population", "households": "Households", "lit10": "Literacy 10+ (%)", "matric_plus25": "Matric or higher 25+ (%)",
  "mar_married": "Married 15+ (%)", "mar_never": "Never married 15+ (%)", "age_u15": "Under 15 (%)", "age_65p": "65+ (%)",
  "light_elec": "Electricity for lighting (%)", "water_inside": "Piped water inside (%)", "fuel_gas": "Gas for cooking (%)",
  "fuel_wood": "Wood for cooking (%)", "wall_pakka": "Pakka walls (%)", "roof_rcc": "RCC roof (%)", "kitchen_sep": "Own kitchen (%)",
  "bath_sep": "Own bathroom (%)", "hu_owned": "Owned home (%)", "rooms_1": "One-room homes (%)"}
PBS_KEEP = ["pop", "households", "lit10", "mar_married", "mar_never", "age_u15", "age_65p", "light_elec", "fuel_gas",
            "fuel_wood", "kitchen_sep", "bath_sep", "hu_owned", "rooms_1"]
TO_PBI = {"Dera Ismail Khan": "D. I. Khan", "Karachi Central": "Central Karachi", "Karachi East": "East Karachi",
  "Karachi South": "South Karachi", "Karachi West": "West Karachi", "Korangi": "Korangi Karachi", "Malir": "Malir Karachi",
  "Layyah": "Leiah", "Shaheed Benazirabad": "Shaheed Benazir Abad", "Surab": "Shaheed Sikandarabad", "Torghar": "Tor Ghar",
  "Lower Chitral": "Chitral Lower", "Upper Chitral": "Chitral Upper", "Lower Kohistan": "Kohistan Lower",
  "Upper Kohistan": "Kohistan Upper", "Kashmor": "Kashmore", "Tando Ahyar": "Tando Allahyar"}
a = ip.assign(Source="IPUMS-I census sample (weighted)", district_pbs=ip.pbs_district)
b = pb[pb.indicator.isin(PBS_KEEP)].assign(Source="PBS district tables", district_pbs=pb.district, note=None)
b = b.assign(division=None, distpk=None)
cols = ["year", "Source", "province", "division", "distpk", "district", "district_pbs", "area", "sex", "indicator", "num", "den", "note"]
df = pd.concat([a[cols], b[cols]], ignore_index=True)
df["PBI_District"] = df.district_pbs.map(lambda d: TO_PBI.get(d, d) if isinstance(d, str) else None)
m = pd.read_parquet(mt_path)[["District", "Division_1", "Regions 12"]].dropna(subset=["District"]).drop_duplicates("District")
df = df.merge(m, left_on="PBI_District", right_on="District", how="left").drop(columns="District")
known = set(m.District)
df.loc[~df.PBI_District.isin(known), "PBI_District"] = None
df["Indicator"] = df.indicator.map(LABELS)
df["Value"] = df.apply(lambda r: r.num if r.indicator in ("pop", "households") else (100 * r.num / r.den if r.den else None), axis=1)
df = df.rename(columns={"year": "Year", "province": "Province", "division": "IPUMS_Division", "distpk": "DISTPK",
                        "district": "District_Source", "district_pbs": "District_PBS", "area": "Region", "sex": "Gender",
                        "indicator": "Indicator_Code", "num": "Numerator", "den": "Denominator", "note": "Note",
                        "Division_1": "Division", "Regions 12": "Gallup_Region_12"})
df["Gender"] = df.Gender.replace({"All": "Total"})
order = ["Year", "Source", "Province", "Division", "Gallup_Region_12", "PBI_District", "District_Source", "District_PBS", "DISTPK",
         "IPUMS_Division", "Region", "Gender", "Indicator_Code", "Indicator", "Value", "Numerator", "Denominator", "Note"]
df = df[order].sort_values(["Indicator_Code", "Province", "District_Source", "Year", "Region", "Gender"])
df.to_csv(out, index=False)
print(len(df), "rows;", df.PBI_District.notna().mean().round(3), "share keyed to Power BI districts")
print(df[df.PBI_District.isna()].District_Source.drop_duplicates().tolist())
