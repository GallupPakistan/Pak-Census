"""07. Housing & Amenities — 1998 Snapshot (household-level, weighted by HHWT)."""

import streamlit as st
import pandas as pd
from components.topbar import render_topbar
from components.cards import kpi_card, caveat_banner, year_filter_note, section_header
from utils.db import run_query
from utils.filters import get_filter_clauses
from utils.labels import (
    PROVINCE_LABELS, URBAN_LABELS, WALL_LABELS, ROOF_LABELS, OWNERSHIPD_LABELS, WATSUP_LABELS,
    FUELCOOK_LABELS, ROOMS_LABELS,
)
from ui.theme import URBAN_COLORS, PROV_COLORS, YEAR_COLORS
from charts.common import bar_chart, dumbbell_chart, heatmap_chart, stacked_share_bar, chart_box, W_HOUSEHOLD
from utils import pbs

render_topbar(
    title="Housing & Amenities (1998 → 2023)",
    subtitle="1998 sample with official 2017 & 2023: electricity, water, cooking fuel, construction, sanitation, tenure and crowding",
)
year_filter_note("fixed", "housing is in the 1998 sample only; official 2017 and 2023 figures are added beside 1998 where PBS published a comparable item.")

caveat_banner(
    "<b>1998 sample + official 2017/2023:</b> Housing variables exist only in the 1998 sample; 2017 and 2023 come from PBS census tables. All percentages on this page are "
    "<b>shares of households</b> (one record per household, weighted by HHWT); institutional quarters are excluded."
)

flt = get_filter_clauses(allowed_years=[1998], use_year=False)
HH = f"YEAR = 1998 AND PERNUM = 1 AND HHWT > 0 {flt['and']}"
W = W_HOUSEHOLD
WO = W_HOUSEHOLD + pbs.PLUS
OF = {"provinces": flt["provinces"], "urban": flt["urban"]}
# Official 2017/2023 equivalents of the sample amenities (None = not published / not comparable)
OFF_MAP = {"Electricity": "light_elec", "Piped Water (inside)": None, "Gas for Cooking": "fuel_gas",
           "Pucca Walls": "wall_brick", "RCC / Concrete Roof": "roof_rcc", "Own Kitchen": "kitchen_sep",
           "Own Bathroom": "bath_sep", "Owner-Occupied": "hu_owned"}


def off_amen(by=None, area=None):
    """Official % of households for each mapped amenity: Year, [by], Amenity, value."""
    out = []
    for lab, ind in OFF_MAP.items():
        if not ind:
            continue
        r = pbs.off_rate(ind, OF, by=by, area=area)
        out.append(r.assign(Amenity=lab))
    return pd.concat(out, ignore_index=True) if out else pd.DataFrame()


def pct(cond: str, valid: str) -> str:
    return f"100.0 * SUM(CASE WHEN {cond} THEN HHWT ELSE 0 END) / NULLIF(SUM(CASE WHEN {valid} THEN HHWT ELSE 0 END), 0)"


AMENITIES = {
    "Electricity": pct("ELECTRIC = 1", "ELECTRIC IN (1, 2)"),
    "Piped Water (inside)": pct("WATSUP = 11", "WATSUP IN (11, 14, 20)"),
    "Gas for Cooking": pct("FUELCOOK = 30", "FUELCOOK IN (30, 42, 51, 70)"),
    "Pucca Walls": pct("WALL = 501", "WALL IN (340, 501, 515, 600)"),
    "RCC / Concrete Roof": pct("ROOF = 12", "ROOF IN (12, 13, 42, 80)"),
    "Own Kitchen": pct("KITCHEN = 24", "KITCHEN IN (10, 24, 25)"),
    "Own Bathroom": pct("BATH = 3", "BATH IN (1, 3, 4)"),
    "Owner-Occupied": pct("OWNERSHIPD = 100", "OWNERSHIPD IN (100, 210, 250)"),
}
CORE = ["Electricity", "Piped Water (inside)", "Own Kitchen", "Own Bathroom"]
AM_SQL = ",\n".join(f'{v} AS "{k}"' for k, v in AMENITIES.items())

kpi_df = run_query(f"""
    SELECT {AM_SQL}, SUM(HHWT) / 1e6 AS hh_m FROM census WHERE {HH}
""")
crowd = run_query(f"""
    SELECT SUM(HHWT * n) / NULLIF(SUM(HHWT * ROOMS), 0) AS ppr,
           100.0 * SUM(CASE WHEN n * 1.0 / ROOMS > 3 THEN HHWT ELSE 0 END) / NULLIF(SUM(HHWT), 0) AS over3
    FROM (
        SELECT SERIAL, ANY_VALUE(HHWT) AS HHWT, ANY_VALUE(ROOMS) AS ROOMS, COUNT(*) AS n
        FROM census WHERE YEAR = 1998 AND HHWT > 0 AND ROOMS BETWEEN 1 AND 6 {flt['and']}
        GROUP BY SERIAL
    )
""")
if kpi_df.empty or pd.isna(kpi_df.iloc[0]["Electricity"]):
    st.warning("No data matches the current sidebar filters.")
    st.stop()

k = kpi_df.iloc[0]
c = crowd.iloc[0]
OA = off_amen()
o23 = OA[OA.Year == "2023"].set_index("Amenity")["value"] if len(OA) else pd.Series(dtype=float)
_ohh = pbs.off_count("households", OF).set_index("Year")["value"]
c1, c2, c3, c4, c5 = st.columns(5)
with c1:
    kpi_card("Electricity (98→2023)", f"{k['Electricity']:.1f}% → {o23.get('Electricity', float('nan')):.1f}%",
             f"{_ohh.get('2023', float('nan')):.1f}M households in 2023")
with c2:
    kpi_card("Piped Water Inside (1998)", f"{k['Piped Water (inside)']:.1f}%", f"2023 tap water: {pbs.off_rate('water_tap', OF).set_index('Year')['value'].get('2023', float('nan')):.1f}%")
with c3:
    kpi_card("Gas for Cooking (98→2023)", f"{k['Gas for Cooking']:.1f}% → {o23.get('Gas for Cooking', float('nan')):.1f}%", "of households")
with c4:
    kpi_card("Own Bathroom (98→2023)", f"{k['Own Bathroom']:.1f}% → {o23.get('Own Bathroom', float('nan')):.1f}%", "of households")
with c5:
    kpi_card("Persons per Room", f"{c['ppr']:.1f}", f"{c['over3']:.0f}% of households > 3 per room")

st.markdown("<br>", unsafe_allow_html=True)


def composition(var: str, labels: dict, by: str, by_labels: dict, height: int = 330):
    codes = ", ".join(str(x) for x in labels)
    d = run_query(f"""
        SELECT {by} AS grp, {var} AS code, SUM(HHWT) AS hh
        FROM census WHERE {HH} AND {var} IN ({codes}) GROUP BY grp, code
    """)
    d["Group"] = d["grp"].map(by_labels)
    d["Category"] = d["code"].map(labels)
    return d


# ── Row 1: amenity ranking + urban vs rural gap ──────────────────────────────
section_header(1, "Amenities at a glance", "Which amenities households have, and the urban–rural gap")
col1, col2 = st.columns(2)
with col1:
    am = pd.DataFrame({"Amenity": list(AMENITIES), "Households (%)": [k[a] for a in AMENITIES], "Year": "1998"})
    order_am = am.sort_values("Households (%)")["Amenity"].tolist()
    am = pd.concat([am, OA.rename(columns={"value": "Households (%)"})[["Amenity", "Households (%)", "Year"]]], ignore_index=True)
    fig = bar_chart(am, x="Households (%)", y="Amenity", color="Year", barmode="group", orientation="h", label="pct0",
                    color_discrete_map=YEAR_COLORS, height=520)
    fig.update_yaxes(categoryorder="array", categoryarray=order_am)
    fig.update_layout(xaxis_title="Share of households (%)", yaxis_title="", legend_title_text="")
    gain = (o23 - am[am.Year == "1998"].set_index("Amenity")["Households (%)"]).dropna().sort_values()
    chart_box(fig, (f"Biggest gain 1998→2023: {gain.index[-1].lower()} (+{gain.iloc[-1]:.0f} points)" if len(gain)
                    else "Amenities, 1998 vs 2017 vs 2023"), note=WO)
    st.caption("ℹ️ 2017/2023: walls = baked brick/block (2017 only); roof RCC (2017 only); bathroom/kitchen = separate (own). "
               "Piped water inside is not comparable with later water questions.")

with col2:
    core_sql = ",\n".join(f'{AMENITIES[a]} AS "{a}"' for a in CORE)
    gap = run_query(f"SELECT URBAN, {core_sql} FROM census WHERE {HH} GROUP BY URBAN")
    if len(gap) == 2:
        r_row = gap[gap["URBAN"] == 1].iloc[0]
        u_row = gap[gap["URBAN"] == 2].iloc[0]
        db = pd.DataFrame({"Amenity": CORE, "Rural": [r_row[a] for a in CORE], "Urban": [u_row[a] for a in CORE]})
        db["gap"] = db["Urban"] - db["Rural"]
        db = db.sort_values("gap")
        fig = dumbbell_chart(db, y_col="Amenity", x1_col="Rural", x2_col="Urban", name1="Rural 1998", name2="Urban 1998",
                             color1=URBAN_COLORS["Rural"], color2=URBAN_COLORS["Urban"], x_title="Share of households (%)", height=400)
        if flt["urban"] == "All":
            for _a, _col in (("Rural", "#B45309"), ("Urban", "#E0A526")):
                _o = off_amen(area=_a)
                _o = _o[(_o.Year == "2023") & _o.Amenity.isin(CORE)]
                fig.add_scatter(x=_o["value"], y=_o["Amenity"], mode="markers+text", name=f"{_a} 2023",
                                marker=dict(size=11, symbol="diamond", color=_col), texttemplate="%{x:.0f}%",
                                textposition="top center", textfont_size=9)
        tg = db.iloc[-1]
        chart_box(fig, f"Biggest urban–rural gap among core services in 1998: {tg['Amenity'].lower()} ({tg['Urban']:.0f}% vs {tg['Rural']:.0f}%); diamonds show 2023", note=WO)
    else:
        st.info("Select 'All' under Area in the sidebar to compare Urban vs Rural.")

# ── Row 2: province × core amenities heatmap + core amenity count ─────────────
section_header(2, "Core services", "Electricity, water, kitchen and bathroom by province; how many each home has")
col3, col4 = st.columns(2)
with col3:
    hm = run_query(f"SELECT GEOLEV1, {core_sql} FROM census WHERE {HH} GROUP BY GEOLEV1")
    hm["Province"] = hm["GEOLEV1"].map(PROVINCE_LABELS)
    hl = hm.melt(id_vars="Province", value_vars=CORE, var_name="Amenity", value_name="Households (%)")
    hl["Amenity"] = hl["Amenity"] + " 1998"
    _op = off_amen(by="Province")
    _op = _op[(_op.Year == "2023") & _op.Amenity.isin(CORE)].assign(Amenity=lambda x: x.Amenity + " 2023")
    hl = pd.concat([hl, _op.rename(columns={"value": "Households (%)"})[["Province", "Amenity", "Households (%)"]]], ignore_index=True)
    _ord = [f"{a} {y}" for a in CORE for y in ("1998", "2023")]
    fig = heatmap_chart(hl, x="Amenity", y="Province", z="Households (%)", height=420, text_fmt=".0f")
    fig.update_xaxes(categoryorder="array", categoryarray=[c for c in _ord if c in set(hl["Amenity"])], tickangle=-35)
    fig.update_layout(xaxis_title="", yaxis_title="", coloraxis_colorbar_title="% of HH")
    lo = hm.set_index("Province")["Electricity"].idxmin() if not hm.empty else ""
    chart_box(fig, district="Core services, 1998 vs 2023 (% of households)", title=f"Core services by province, 1998 vs 2023 (% of households) — {lo} lagged on electricity in 1998", note=WO)

with col4:
    cnt = run_query(f"""
        SELECT (CASE WHEN ELECTRIC = 1 THEN 1 ELSE 0 END) + (CASE WHEN WATSUP = 11 THEN 1 ELSE 0 END)
             + (CASE WHEN KITCHEN = 24 THEN 1 ELSE 0 END) + (CASE WHEN BATH = 3 THEN 1 ELSE 0 END) AS n_core,
               SUM(HHWT) AS hh
        FROM census WHERE {HH} GROUP BY n_core ORDER BY n_core
    """)
    cnt["Share (%)"] = 100.0 * cnt["hh"] / cnt["hh"].sum()
    cnt["Core services"] = cnt["n_core"].map(lambda v: f"{int(v)} of 4")
    fig = bar_chart(cnt, x="Core services", y="Share (%)", label="pct0", height=400)
    fig.update_traces(marker_color=["#E07A5F", "#F2A03D", "#A7F3D0", "#34D399", "#0B5D3B"][: len(cnt)])
    fig.update_layout(xaxis_title="Number of core services (electricity, piped water, own kitchen, own bathroom)",
                      yaxis_title="Share of households (%)", showlegend=False)
    none = cnt[cnt["n_core"] == 0]["Share (%)"].sum()
    allf = cnt[cnt["n_core"] == 4]["Share (%)"].sum()
    chart_box(fig, f"{none:.0f}% of households had none of the four core services; only {allf:.0f}% had all four", note=W)

# ── Row 3: cooking fuel by province + water source by province ────────────────
section_header(3, "Cooking fuel and water", "Main cooking fuel and water source, by province")
col5, col6 = st.columns(2)
with col5:
    d = composition("FUELCOOK", FUELCOOK_LABELS, "GEOLEV1", PROVINCE_LABELS)
    wood = d[d["Category"] == "Wood"]["hh"].sum() / max(d["hh"].sum(), 1) * 100
    d["Group"] = d["Group"] + " 1998"
    _rows = []
    for _y in ("2023",):
        _g = pbs.off_rate("fuel_gas", OF, by="Province")
        _w = pbs.off_rate("fuel_wood", OF, by="Province")
        for _, r in _g[_g.Year == _y].iterrows():
            wv = _w[(_w.Year == _y) & (_w.Province == r["Province"])]["value"]
            wv = float(wv.iloc[0]) if len(wv) else 0.0
            _rows += [{"Group": f"{r['Province']} {_y}", "Category": "Gas", "hh": r["value"]},
                      {"Group": f"{r['Province']} {_y}", "Category": "Wood", "hh": wv},
                      {"Group": f"{r['Province']} {_y}", "Category": "Other", "hh": max(100 - r["value"] - wv, 0)}]
    d = pd.concat([d, pd.DataFrame(_rows)], ignore_index=True).sort_values("Group")
    fig = stacked_share_bar(d, cat="Group", group="Category", value="hh", order=list(FUELCOOK_LABELS.values()),
                            color_discrete_map={"Gas": "#0B5D3B", "Kerosene": "#5FA8D3", "Wood": "#B45309", "Other": "#CBD5E1"}, height=420)
    fig.update_layout(xaxis_title="Share of households (%)", yaxis_title="")
    chart_box(fig, f"Wood was the main cooking fuel for {wood:.0f}% of households in 1998 and {o23.get('Gas for Cooking', 0) and pbs.off_rate('fuel_wood', OF).set_index('Year')['value'].get('2023', float('nan')):.0f}% in 2023", note=WO)
    st.caption("ℹ️ 2023: gas includes LPG/CNG cylinders; kerosene is inside 'Other'.")

with col6:
    d = composition("WATSUP", WATSUP_LABELS, "GEOLEV1", PROVINCE_LABELS)
    fig = stacked_share_bar(d, cat="Group", group="Category", value="hh", order=list(WATSUP_LABELS.values()),
                            color_discrete_map={"Piped Inside": "#0B5D3B", "Piped Outside": "#5FA8D3", "Other (Well / Handpump)": "#CBD5E1"})
    fig.update_layout(xaxis_title="Share of households (%)", yaxis_title="")
    oth = d[d["code"] == 20]["hh"].sum() / max(d["hh"].sum(), 1) * 100
    chart_box(fig, f"{oth:.0f}% of households relied on wells, hand pumps or other non-piped water (1998)", note=W)
    st.caption(f"ℹ️ Later censuses ask water source differently; tap water was the main source for "
               f"{pbs.off_rate('water_tap', OF).set_index('Year')['value'].get('2017', float('nan')):.0f}% of households in 2017 and "
               f"{pbs.off_rate('water_tap', OF).set_index('Year')['value'].get('2023', float('nan')):.0f}% in 2023 (PBS).")

# ── Row 4: wall material by province + roof by area ──────────────────────────
section_header(4, "Construction", "Wall and roof materials")
col7, col8 = st.columns(2)
with col7:
    d = composition("WALL", WALL_LABELS, "GEOLEV1", PROVINCE_LABELS)
    kacha = d[d["code"] == 515].groupby("Group")["hh"].sum() / d.groupby("Group")["hh"].sum() * 100
    d["Group"] = d["Group"] + " 1998"
    _b = pbs.off_rate("wall_brick", OF, by="Province", years=(2017,))
    _m = pbs.off_rate("wall_mud", OF, by="Province", years=(2017,)).set_index("Province")["value"]
    _rows = []
    for _, r in _b.iterrows():
        mv = float(_m.get(r["Province"], 0))
        _rows += [{"Group": f"{r['Province']} 2017", "Category": WALL_LABELS[501], "hh": r["value"]},
                  {"Group": f"{r['Province']} 2017", "Category": WALL_LABELS[515], "hh": mv},
                  {"Group": f"{r['Province']} 2017", "Category": WALL_LABELS[600], "hh": max(100 - r["value"] - mv, 0)}]
    d = pd.concat([d, pd.DataFrame(_rows)], ignore_index=True).sort_values("Group")
    fig = stacked_share_bar(d, cat="Group", group="Category", value="hh", order=list(WALL_LABELS.values()),
                            color_discrete_map=dict(zip(WALL_LABELS.values(), ["#F2A03D", "#0B5D3B", "#B45309", "#CBD5E1"])), height=420)
    fig.update_layout(xaxis_title="Share of households (%)", yaxis_title="")
    chart_box(fig, district="Kacha (mud) walls (% of homes)", title=f"Kacha (mud) walls were most common in {kacha.idxmax()} ({kacha.max():.0f}% of homes in 1998)", note=WO)
    st.caption("ℹ️ 2017 from PBS Table 33 (wood/bamboo inside 'Other'). 2023 reports pakka/kacha housing units instead: "
               f"{pbs.off_rate('pakka_unit', OF).set_index('Year')['value'].get('2023', float('nan')):.0f}% pakka.")

with col8:
    d = composition("ROOF", ROOF_LABELS, "URBAN", URBAN_LABELS)
    rcc = d[d["code"] == 12].groupby("Group")["hh"].sum() / d.groupby("Group")["hh"].sum() * 100
    d["Group"] = d["Group"] + " 1998"
    _r = pbs.off_rate("roof_rcc", OF, by="Area", years=(2017,))
    _rows = []
    for _, r in _r.iterrows():
        _rows += [{"Group": f"{r['Area']} 2017", "Category": ROOF_LABELS[12], "hh": r["value"]},
                  {"Group": f"{r['Area']} 2017", "Category": "Other (non-RCC)", "hh": 100 - r["value"]}]
    d = pd.concat([d, pd.DataFrame(_rows)], ignore_index=True).sort_values("Group")
    fig = stacked_share_bar(d, cat="Group", group="Category", value="hh", order=list(ROOF_LABELS.values()) + ["Other (non-RCC)"],
                            color_discrete_map={**dict(zip(ROOF_LABELS.values(), ["#0B5D3B", "#5FA8D3", "#F2A03D", "#CBD5E1"])),
                                                "Other (non-RCC)": "#E2E8F0"}, height=340)
    fig.update_layout(xaxis_title="Share of households (%)", yaxis_title="")
    _r17 = _r.set_index("Area")["value"]
    chart_box(fig, f"Concrete (RCC) roofs: urban {rcc.get('Urban', 0):.0f}% (1998) → {_r17.get('Urban', float('nan')):.0f}% (2017); "
                   f"rural {rcc.get('Rural', 0):.0f}% → {_r17.get('Rural', float('nan')):.0f}%", note=WO)

# ── Row 5: tenure by area + rooms per household ──────────────────────────────
section_header(5, "Tenure and space", "Owning vs renting; number of rooms")
col9, col10 = st.columns(2)
with col9:
    d = composition("OWNERSHIPD", OWNERSHIPD_LABELS, "URBAN", URBAN_LABELS)
    d["Group"] = d["Group"] + " 1998"
    _o = pbs.off_rate("hu_owned", OF, by="Area")
    _t = pbs.off_rate("hu_rented", OF, by="Area").set_index(["Year", "Area"])["value"]
    _rows = []
    for _, r in _o.iterrows():
        rv = float(_t.get((r["Year"], r["Area"]), 0))
        g = f"{r['Area']} {r['Year']}"
        _rows += [{"Group": g, "Category": "Owned", "hh": r["value"]}, {"Group": g, "Category": "Rented", "hh": rv},
                  {"Group": g, "Category": "Rent-free / Other", "hh": max(100 - r["value"] - rv, 0)}]
    d = pd.concat([d, pd.DataFrame(_rows)], ignore_index=True).sort_values("Group")
    fig = stacked_share_bar(d, cat="Group", group="Category", value="hh", order=list(OWNERSHIPD_LABELS.values()),
                            color_discrete_map={"Owned": "#0B5D3B", "Rented": "#5FA8D3", "Rent-free / Other": "#CBD5E1"}, height=380)
    fig.update_layout(xaxis_title="Share of households (%)", yaxis_title="")
    _u23 = _t.get(("2023", "Urban"), float("nan"))
    _r23 = _t.get(("2023", "Rural"), float("nan"))
    chart_box(fig, f"Renting is mainly urban: {_u23:.0f}% of urban vs {_r23:.0f}% of rural households rented in 2023", note=WO)

with col10:
    rooms = run_query(f"""
        SELECT URBAN, ROOMS, SUM(HHWT) AS hh FROM census WHERE {HH} AND ROOMS BETWEEN 1 AND 6 GROUP BY URBAN, ROOMS
    """)
    rooms["Area"] = rooms["URBAN"].map(URBAN_LABELS)
    rooms["Rooms"] = rooms["ROOMS"].map(ROOMS_LABELS)
    rooms["Share (%)"] = rooms.groupby("URBAN")["hh"].transform(lambda s: 100.0 * s / s.sum())
    one_two = rooms[rooms["ROOMS"] <= 2]["hh"].sum() / max(rooms["hh"].sum(), 1) * 100
    rooms["Rooms"] = rooms["ROOMS"].map(lambda v: f"{int(v)} room" + ("s" if v > 1 else "") if v < 4 else "4+ rooms")
    rooms = rooms.groupby(["Area", "Rooms"], as_index=False)["Share (%)"].sum()
    rooms["Series"] = rooms["Area"] + " 1998"
    _rows = []
    for ind, lab in (("rooms_1", "1 room"), ("rooms_2", "2 rooms"), ("rooms_3", "3 rooms"), ("rooms_4p", "4+ rooms")):
        r = pbs.off_rate(ind, OF, by="Area", years=(2023,))
        for _, x in r.iterrows():
            _rows.append({"Area": x["Area"], "Rooms": lab, "Share (%)": x["value"], "Series": f"{x['Area']} 2023"})
    rooms = pd.concat([rooms, pd.DataFrame(_rows)], ignore_index=True)
    fig = bar_chart(rooms, x="Rooms", y="Share (%)", color="Series", barmode="group", label="pct0",
                    color_discrete_map={"Rural 1998": "#8A94A6", "Urban 1998": "#0B5D3B", "Rural 2023": "#E0A526", "Urban 2023": "#B45309"})
    fig.update_xaxes(type="category", categoryorder="array", categoryarray=["1 room", "2 rooms", "3 rooms", "4+ rooms"])
    fig.update_layout(xaxis_title="", yaxis_title="Share of households (%)", legend_title_text="")
    _o12 = sum(pbs.off_rate(i, OF).set_index("Year")["value"].get("2023", 0) for i in ("rooms_1", "rooms_2"))
    chart_box(fig, f"{one_two:.0f}% of households lived in one or two rooms in 1998; {_o12:.0f}% still did in 2023", note=WO)

# ── Row 6: crowding by province & area ───────────────────────────────────────
section_header(6, "Crowding", "Persons per room by province and area")
ppr = run_query(f"""
    SELECT GEOLEV1, URBAN, SUM(HHWT * n) / NULLIF(SUM(HHWT * ROOMS), 0) AS ppr
    FROM (
        SELECT SERIAL, ANY_VALUE(GEOLEV1) AS GEOLEV1, ANY_VALUE(URBAN) AS URBAN,
               ANY_VALUE(HHWT) AS HHWT, ANY_VALUE(ROOMS) AS ROOMS, COUNT(*) AS n
        FROM census WHERE YEAR = 1998 AND HHWT > 0 AND ROOMS BETWEEN 1 AND 6 {flt['and']}
        GROUP BY SERIAL
    ) GROUP BY GEOLEV1, URBAN
""")
ppr["Province"] = ppr["GEOLEV1"].map(PROVINCE_LABELS)
ppr["Area"] = ppr["URBAN"].map(URBAN_LABELS)
fig = bar_chart(ppr, x="Province", y="ppr", color="Area", barmode="group", color_discrete_map=URBAN_COLORS, label="num", height=340)
fig.update_layout(xaxis_title="", yaxis_title="Persons per room", legend_title_text="")
worst = ppr.sort_values("ppr").iloc[-1]
chart_box(fig, district="Persons per room, urban and rural", title=f"Crowding was highest in {worst['Area'].lower()} {worst['Province']} ({worst['ppr']:.1f} persons per room)", note=W)

st.caption("ROOMS is top-coded at 6, so persons per room is slightly overstated for the largest dwellings. "
           "Code labels follow IPUMS-International harmonized categories. Crowding and the core-services count need "
           "household records, so they are shown for 1998 only.")


# ── The long view: IPUMS 1973–1998 + official PBS 2017 & 2023 ────────────────
from components.longview import long_view, first_last
from utils import pbs as _pbs
from utils.sql import rate as _rate, LIT10 as _LIT10, HHROW as _HHROW

section_header(7, "Housing 1998 → 2023", "1998 sample estimate joined with the official 2017 and 2023 census tables")

_flt_all = get_filter_clauses(use_year=False)
_h = lambda cond, valid: _rate(cond, f"{_HHROW} AND {valid}", w="HHWT")
_c1, _c2 = st.columns(2)
with _c1:
    long_view([
        {"name": "Electricity", "sql": _h("ELECTRIC = 1", "ELECTRIC IN (1, 2)"), "pbs": "light_elec"},
        {"name": "Gas for cooking", "sql": _h("FUELCOOK = 30", "FUELCOOK IN (30, 42, 51, 70)"), "pbs": "fuel_gas"},
        {"name": "Wood for cooking", "sql": _h("FUELCOOK = 51", "FUELCOOK IN (30, 42, 51, 70)"), "pbs": "fuel_wood"},
    ], _flt_all, lambda d: (f"Households with electricity: " + "{:.1f}%".format(first_last(d, "Electricity")[0]) + " in " + first_last(d, "Electricity")[2] + " → " + "{:.1f}%".format(first_last(d, "Electricity")[1]) + " in " + first_last(d, "Electricity")[3]) if first_last(d, "Electricity")[0] is not None else "Households with electricity",
       caveat="2023 counts solar lighting separately, so 'electricity' (grid) dips; gas includes LPG/CNG cylinders in 2023.")
with _c2:
    long_view([
        {"name": "Owner-occupied", "sql": _h("OWNERSHIP = 1", "OWNERSHIP IN (1, 2)"), "pbs": "hu_owned"},
        {"name": "One-room homes", "sql": _h("ROOMS = 1", "ROOMS BETWEEN 1 AND 6"), "pbs": "rooms_1"},
        {"name": "No bathroom", "sql": _h("BATH = 1", "BATH IN (1, 3, 4)"), "pbs": "bath_none"},
    ], _flt_all, "Tenure, space and bathrooms, 1998 → 2023 (% of households)",
       caveat="The 1998 sample and the 2017/2023 tables may define 'no bathroom' differently; read the 1998→2017 step with caution.")
