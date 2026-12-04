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
from ui.theme import URBAN_COLORS, PROV_COLORS
from charts.common import bar_chart, dumbbell_chart, heatmap_chart, stacked_share_bar, chart_box, W_HOUSEHOLD

render_topbar(
    title="Housing & Amenities (1998)",
    subtitle="1998 Snapshot: electricity, water, cooking fuel, construction, sanitation, tenure and crowding",
)
year_filter_note("fixed", "housing questions were asked only in the 1998 census, so every chart shows 1998.")

caveat_banner(
    "<b>1998 Snapshot:</b> Housing variables exist only in the 1998 census. All percentages on this page are "
    "<b>shares of households</b> (one record per household, weighted by HHWT); institutional quarters are excluded."
)

flt = get_filter_clauses(allowed_years=[1998], use_year=False)
HH = f"YEAR = 1998 AND PERNUM = 1 AND HHWT > 0 {flt['and']}"
W = W_HOUSEHOLD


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
c1, c2, c3, c4, c5 = st.columns(5)
with c1:
    kpi_card("Electricity", f"{k['Electricity']:.1f}%", f"of {k['hh_m']:.1f}M households")
with c2:
    kpi_card("Piped Water Inside", f"{k['Piped Water (inside)']:.1f}%", "of households")
with c3:
    kpi_card("Gas for Cooking", f"{k['Gas for Cooking']:.1f}%", "of households")
with c4:
    kpi_card("Own Bathroom", f"{k['Own Bathroom']:.1f}%", "of households")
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
    am = pd.DataFrame({"Amenity": list(AMENITIES), "Households (%)": [k[a] for a in AMENITIES]}).sort_values("Households (%)")
    fig = bar_chart(am, x="Households (%)", y="Amenity", orientation="h", label="pct0", height=400)
    fig.update_traces(marker_color="#0B5D3B")
    fig.update_layout(xaxis_title="Share of households (%)", yaxis_title="", showlegend=False)
    low = am.iloc[0]
    chart_box(fig, f"Most homes were owner-occupied ({k['Owner-Occupied']:.0f}%), but only {low['Households (%)']:.0f}% had {low['Amenity'].lower()}", note=W)

with col2:
    core_sql = ",\n".join(f'{AMENITIES[a]} AS "{a}"' for a in CORE)
    gap = run_query(f"SELECT URBAN, {core_sql} FROM census WHERE {HH} GROUP BY URBAN")
    if len(gap) == 2:
        r_row = gap[gap["URBAN"] == 1].iloc[0]
        u_row = gap[gap["URBAN"] == 2].iloc[0]
        db = pd.DataFrame({"Amenity": CORE, "Rural": [r_row[a] for a in CORE], "Urban": [u_row[a] for a in CORE]})
        db["gap"] = db["Urban"] - db["Rural"]
        db = db.sort_values("gap")
        fig = dumbbell_chart(db, y_col="Amenity", x1_col="Rural", x2_col="Urban", name1="Rural", name2="Urban",
                             color1=URBAN_COLORS["Rural"], color2=URBAN_COLORS["Urban"], x_title="Share of households (%)", height=400)
        tg = db.iloc[-1]
        chart_box(fig, f"Biggest urban–rural gap among core services: {tg['Amenity'].lower()} ({tg['Urban']:.0f}% vs {tg['Rural']:.0f}%)", note=W)
    else:
        st.info("Select 'All' under Area in the sidebar to compare Urban vs Rural.")

# ── Row 2: province × core amenities heatmap + core amenity count ─────────────
section_header(2, "Core services", "Electricity, water, kitchen and bathroom by province; how many each home has")
col3, col4 = st.columns(2)
with col3:
    hm = run_query(f"SELECT GEOLEV1, {core_sql} FROM census WHERE {HH} GROUP BY GEOLEV1")
    hm["Province"] = hm["GEOLEV1"].map(PROVINCE_LABELS)
    hl = hm.melt(id_vars="Province", value_vars=CORE, var_name="Amenity", value_name="Households (%)")
    fig = heatmap_chart(hl, x="Amenity", y="Province", z="Households (%)", height=400, text_fmt=".0f")
    fig.update_layout(xaxis_title="", yaxis_title="", coloraxis_colorbar_title="% of HH")
    lo = hm.set_index("Province")["Electricity"].idxmin() if not hm.empty else ""
    chart_box(fig, f"Core services by province (% of households) — {lo} lagged on electricity", note=W)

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
    fig = stacked_share_bar(d, cat="Group", group="Category", value="hh", order=list(FUELCOOK_LABELS.values()),
                            color_discrete_map={"Gas": "#0B5D3B", "Kerosene": "#5FA8D3", "Wood": "#B45309", "Other": "#CBD5E1"})
    fig.update_layout(xaxis_title="Share of households (%)", yaxis_title="")
    wood = d[d["Category"] == "Wood"]["hh"].sum() / max(d["hh"].sum(), 1) * 100
    chart_box(fig, f"Wood was the main cooking fuel for {wood:.0f}% of households", note=W)

with col6:
    d = composition("WATSUP", WATSUP_LABELS, "GEOLEV1", PROVINCE_LABELS)
    fig = stacked_share_bar(d, cat="Group", group="Category", value="hh", order=list(WATSUP_LABELS.values()),
                            color_discrete_map={"Piped Inside": "#0B5D3B", "Piped Outside": "#5FA8D3", "Other (Well / Handpump)": "#CBD5E1"})
    fig.update_layout(xaxis_title="Share of households (%)", yaxis_title="")
    oth = d[d["code"] == 20]["hh"].sum() / max(d["hh"].sum(), 1) * 100
    chart_box(fig, f"{oth:.0f}% of households relied on wells, hand pumps or other non-piped water", note=W)

# ── Row 4: wall material by province + roof by area ──────────────────────────
section_header(4, "Construction", "Wall and roof materials")
col7, col8 = st.columns(2)
with col7:
    d = composition("WALL", WALL_LABELS, "GEOLEV1", PROVINCE_LABELS)
    fig = stacked_share_bar(d, cat="Group", group="Category", value="hh", order=list(WALL_LABELS.values()),
                            color_discrete_map=dict(zip(WALL_LABELS.values(), ["#F2A03D", "#0B5D3B", "#B45309", "#CBD5E1"])))
    fig.update_layout(xaxis_title="Share of households (%)", yaxis_title="")
    kacha = d[d["code"] == 515].groupby("Group")["hh"].sum() / d.groupby("Group")["hh"].sum() * 100
    chart_box(fig, f"Kacha (mud) walls were most common in {kacha.idxmax()} ({kacha.max():.0f}% of homes)", note=W)

with col8:
    d = composition("ROOF", ROOF_LABELS, "URBAN", URBAN_LABELS)
    fig = stacked_share_bar(d, cat="Group", group="Category", value="hh", order=list(ROOF_LABELS.values()),
                            color_discrete_map=dict(zip(ROOF_LABELS.values(), ["#0B5D3B", "#5FA8D3", "#F2A03D", "#CBD5E1"])), height=280)
    fig.update_layout(xaxis_title="Share of households (%)", yaxis_title="")
    rcc = d[d["code"] == 12].groupby("Group")["hh"].sum() / d.groupby("Group")["hh"].sum() * 100
    chart_box(fig, f"Concrete (RCC) roofs: {rcc.get('Urban', 0):.0f}% of urban homes vs {rcc.get('Rural', 0):.0f}% of rural homes", note=W)

# ── Row 5: tenure by area + rooms per household ──────────────────────────────
section_header(5, "Tenure and space", "Owning vs renting; number of rooms")
col9, col10 = st.columns(2)
with col9:
    d = composition("OWNERSHIPD", OWNERSHIPD_LABELS, "URBAN", URBAN_LABELS)
    fig = stacked_share_bar(d, cat="Group", group="Category", value="hh", order=list(OWNERSHIPD_LABELS.values()),
                            color_discrete_map={"Owned": "#0B5D3B", "Rented": "#5FA8D3", "Rent-free / Other": "#CBD5E1"}, height=280)
    fig.update_layout(xaxis_title="Share of households (%)", yaxis_title="")
    rent = d[d["code"] == 210].groupby("Group")["hh"].sum() / d.groupby("Group")["hh"].sum() * 100
    chart_box(fig, f"Renting was mainly urban: {rent.get('Urban', 0):.0f}% of urban vs {rent.get('Rural', 0):.0f}% of rural households rented", note=W)

with col10:
    rooms = run_query(f"""
        SELECT URBAN, ROOMS, SUM(HHWT) AS hh FROM census WHERE {HH} AND ROOMS BETWEEN 1 AND 6 GROUP BY URBAN, ROOMS
    """)
    rooms["Area"] = rooms["URBAN"].map(URBAN_LABELS)
    rooms["Rooms"] = rooms["ROOMS"].map(ROOMS_LABELS)
    rooms["Share (%)"] = rooms.groupby("URBAN")["hh"].transform(lambda s: 100.0 * s / s.sum())
    fig = bar_chart(rooms, x="Rooms", y="Share (%)", color="Area", barmode="group", color_discrete_map=URBAN_COLORS, label="pct0")
    fig.update_xaxes(type="category", categoryorder="array", categoryarray=list(ROOMS_LABELS.values()))
    fig.update_layout(xaxis_title="", yaxis_title="Share of households (%)", legend_title_text="")
    one_two = rooms[rooms["ROOMS"] <= 2]["hh"].sum() / max(rooms["hh"].sum(), 1) * 100
    chart_box(fig, f"{one_two:.0f}% of households lived in one or two rooms", note=W)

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
chart_box(fig, f"Crowding was highest in {worst['Area'].lower()} {worst['Province']} ({worst['ppr']:.1f} persons per room)", note=W)

st.caption("ROOMS is top-coded at 6, so persons per room is slightly overstated for the largest dwellings. "
           "Code labels follow IPUMS-International harmonized categories.")
