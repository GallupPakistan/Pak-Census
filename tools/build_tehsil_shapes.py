"""Tehsil and district boundaries for the 2023 maps.

Input: geoBoundaries PAK ADM3 (tehsils, the layer the Gallup Power BI map uses) and the Power BI tables' own
tehsil -> shapeID links (extracted to pbi_tehsil_shape.csv). Each PBS tehsil is linked to a shape by that table,
then by the "District - Tehsil" form Power BI uses for repeated names, then by closest name within the district.
Districts are the union of their tehsils' shapes, so they follow the 2023 district list.
Output: assets/pk_tehsils_2023.geojson (one feature per shape, property 'key' = shapeID, 'units' = PBS tehsils)
        assets/pk_districts_2023.geojson (property 'key' = PBS district name)
        assets/tehsil_shape_map.csv (district, tehsil -> shapeID)
Usage: python tools/build_tehsil_shapes.py <pak_ADM3.geojson> <pbi_tehsil_shape.csv>
"""
import difflib
import json
import os
import re
import sys

import pandas as pd
from shapely.geometry import shape, mapping
from shapely.ops import unary_union

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
adm3 = json.load(open(sys.argv[1], encoding="utf-8"))
pbi = pd.read_csv(sys.argv[2])
t = pd.read_parquet(os.path.join(ROOT, "data_official", "pbs_2023_tehsil.parquet"))
units = t[t.tehsil.notna()][["province", "district", "tehsil"]].drop_duplicates()
norm = lambda s: re.sub(r"[^a-z0-9]", "", str(s).lower())
pbi["dn"], pbi["tn"] = pbi.d.map(norm), pbi.t.map(norm)
geo_ids = {f["properties"]["shapeID"] for f in adm3["features"]}
pbi = pbi[pbi.s.isin(geo_ids)]

out = []
for _, r in units.iterrows():
    dn = norm(r.district)
    tn = norm(re.sub(r" \(De-Excluded Area\)", "", r.tehsil))
    tn = {("Quetta", "Saddar"): "saddartehsil"}.get((r.district, r.tehsil), tn)
    cand = pbi[pbi.dn == dn]
    hit = cand[cand.tn == tn]
    if hit.empty:                                   # "District - Tehsil" / "Province - Tehsil" forms
        hit = cand[cand.t.str.split(" - ").str[-1].map(norm) == tn]
    if hit.empty and len(cand):                     # closest spelling within the district
        names = cand.t.str.split(" - ").str[-1].map(norm).tolist()
        best = difflib.get_close_matches(tn, names, n=1, cutoff=0.75)
        if best:
            hit = cand[cand.t.str.split(" - ").str[-1].map(norm) == best[0]]
    out.append({"district": r.district, "tehsil": r.tehsil, "province": r.province,
                "shapeID": hit.s.iloc[0] if len(hit) else None})
link = pd.DataFrame(out)

# Check every link on the map: a tehsil far from the rest of its district was linked to a namesake elsewhere
# (the Power BI table links Haripur's Khanpur to Khanpur in Sindh, Khushab's Nowshera to Nowshera in KP).
# Re-link it to the nearest shape with the same name.
geo_name = {f["properties"]["shapeID"]: norm(f["properties"]["shapeName"]) for f in adm3["features"]}
gshape = {f["properties"]["shapeID"]: shape(f["geometry"]).buffer(0) for f in adm3["features"]}
for dist, g in link.dropna(subset=["shapeID"]).groupby("district"):
    if len(g) < 2:
        continue
    for i, r in g.iterrows():
        rest = unary_union([gshape[s_] for s_ in g.drop(index=i).shapeID if s_ != r.shapeID] or [gshape[r.shapeID]])
        if gshape[r.shapeID].distance(rest) <= 0.05:      # touches (or nearly) the rest of its district
            continue
        tn = norm(re.sub(r" \(De-Excluded Area\)", "", r.tehsil))
        same = [s_ for s_, n_ in geo_name.items() if s_ != r.shapeID and
                (n_ == tn or difflib.SequenceMatcher(None, n_, tn).ratio() > 0.8) and gshape[s_].distance(rest) <= 0.05]
        if same:
            print(f"re-linked {dist} / {r.tehsil}: {r.shapeID} -> {same[0]}")
            link.at[i, "shapeID"] = same[0]
        else:
            print(f"unlinked {dist} / {r.tehsil}: its linked shape lies elsewhere and no namesake borders the district")
            link.at[i, "shapeID"] = None
print(f"linked {link.shapeID.notna().sum()} of {len(link)} tehsils to {link.shapeID.nunique()} shapes")
print("not linked:", link[link.shapeID.isna()][["district", "tehsil"]].values.tolist())
link.to_csv(os.path.join(ROOT, "assets", "tehsil_shape_map.csv"), index=False)

geoms = {f["properties"]["shapeID"]: shape(f["geometry"]).buffer(0) for f in adm3["features"]}
feats = []
for sid, g in link.dropna(subset=["shapeID"]).groupby("shapeID"):
    geom = geoms[sid].simplify(0.004, preserve_topology=True)
    feats.append({"type": "Feature", "id": sid, "geometry": mapping(geom),
                  "properties": {"key": sid, "district": g.district.iloc[0], "units": " · ".join(g.tehsil)}})
json.dump({"type": "FeatureCollection", "features": feats},
          open(os.path.join(ROOT, "assets", "pk_tehsils_2023.geojson"), "w"), separators=(",", ":"))
dfeats = []
for dist, g in link.dropna(subset=["shapeID"]).groupby("district"):
    geom = unary_union([geoms[s] for s in g.shapeID.unique()]).simplify(0.006, preserve_topology=True)
    dfeats.append({"type": "Feature", "id": dist, "geometry": mapping(geom),
                   "properties": {"key": dist, "province": g.province.iloc[0]}})
json.dump({"type": "FeatureCollection", "features": dfeats},
          open(os.path.join(ROOT, "assets", "pk_districts_2023.geojson"), "w"), separators=(",", ":"))
print(len(feats), "tehsil shapes;", len(dfeats), "district shapes")
