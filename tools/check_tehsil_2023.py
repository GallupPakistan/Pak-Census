"""Check: tehsils summed to district must equal the PBS district table (data_official/pbs_2017_2023.parquet)."""
import numpy as np
import pandas as pd

t = pd.read_parquet("data_official/pbs_2023_tehsil.parquet")
d = pd.read_parquet("data_official/pbs_2017_2023.parquet")
d = d[d.year == 2023]
tt = t[t.tehsil.notna()]
print(f"population: tehsils {tt[(tt.indicator=='pop')&(tt.area=='Total')&(tt.sex=='All')].num.sum():,.0f}  "
      f"districts {d[(d.indicator=='pop')&(d.area=='Total')&(d.sex=='All')].num.sum():,.0f}")
inds = sorted(set(tt.indicator) & set(d.indicator) - {"households"})
k = ["district", "area", "sex", "indicator"]
a = tt[tt.indicator.isin(inds)].groupby(k)[["num", "den"]].sum(min_count=1)
b = d[d.indicator.isin(inds)].groupby(k)[["num", "den"]].sum(min_count=1)
r = a.join(b, lsuffix="_t", rsuffix="_d", how="outer").reset_index()
r["pct_t"] = 100 * r.num_t / r.den_t
r["pct_d"] = 100 * r.num_d / r.den_d
r = r[r.num_t.notna() & r.num_d.notna()]          # rows present on both sides (all-urban districts have no rural rows)
r["num_ok"] = ((r.num_t - r.num_d).abs() <= 0.005 * r.num_d.abs()) | (r.num_d == 0)
r["pct_ok"] = r.den_d.isna() | (r.num_d == 0) | ((r.pct_t - r.pct_d).abs() <= 0.5)
s = r.groupby("indicator")[["num_ok", "pct_ok"]].mean() * 100
print(f"{len(inds)} shared indicators; district rows where counts match within 0.5%: {r.num_ok.mean()*100:.1f}%; "
      f"where % match within 0.5 pts: {r.pct_ok.mean()*100:.1f}%")
print(s[(s.num_ok < 99) | (s.pct_ok < 99)].round(1).to_string())
bd = r[~(r.num_ok & r.pct_ok)].groupby("district").indicator.nunique().sort_values(ascending=False)
print("districts with any mismatch:", bd.to_dict())
bad = r[~r.pct_ok & r.indicator.isin(["lit10", "light_elec", "fuel_gas", "pop"]) & (r.sex == "All") & (r.area == "Total")]
print(bad[["district", "indicator", "pct_t", "pct_d", "num_t", "num_d", "den_t", "den_d"]].round(1).to_string())
hh_t = tt[(tt.indicator == "households") & (tt.area == "Total")].groupby("district").num.sum()
hh_d = d[(d.indicator == "households") & (d.area == "Total")].groupby("district").num.sum()
print(f"households: tehsil sum {hh_t.sum():,.0f} vs district table {hh_d.sum():,.0f}")
