"""02. Geography — the 12 harmonized divisions: size, growth, density and key indicators."""

import streamlit as st
import pandas as pd
from components.topbar import render_topbar
from components.cards import kpi_card, caveat_banner, year_filter_note, section_header
from utils.db import run_query
from utils.filters import get_filter_clauses
from utils.labels import PROVINCE_LABELS, DIVISION_LABELS
from utils.sql import rate, LIT10, ADULT25, MATRIC_PLUS, HHROW
from ui.theme import PROV_COLORS, YEAR_COLORS
from charts.common import bar_chart, division_map, division_areas, chart_box, W_HOUSEHOLD, W_PERSON
from utils import pbs as _pbs0

# This page compares divisions and provinces on maps, so the sidebar district filter is not applied here.
from utils import districts as _d
st.session_state["_district_active"] = False
st.session_state["_pbs_scope"] = None
st.session_state["_pbs_tehsil"] = None
st.session_state["_district_banner"] = None

render_topbar(
    title="Geography: Provinces & Divisions",
    subtitle="Population, density, growth and key indicators across the 12 harmonized divisions",
)
if _d.selected():
    st.info(f"This page compares divisions and provinces, so the district filter ({_d.selected()['district']}) is not "
            "applied here. Every other page uses it.")
year_filter_note("snapshot", "the density map and division rankings")

flt = get_filter_clauses(use_year=False)
flt_snap = get_filter_clauses(use_year=True, snapshot=True)
snap_lbl = flt_snap["snap_label"]

kpi_df = run_query(f"""
    SELECT GEOLEV1,
           SUM(CASE WHEN YEAR = 1998 THEN PERWT ELSE 0 END) / 1e6 AS p98,
           100.0 * SUM(CASE WHEN YEAR = 1998 AND URBAN = 2 THEN PERWT ELSE 0 END)
               / NULLIF(SUM(CASE WHEN YEAR = 1998 THEN PERWT ELSE 0 END), 0) AS urb98
    FROM census {flt['where']}
    GROUP BY GEOLEV1 ORDER BY p98 DESC
""")
if kpi_df.empty:
    st.warning("No data matches the current sidebar filters.")
    st.stop()
kpi_df["Province"] = kpi_df["GEOLEV1"].map(PROVINCE_LABELS)

# One query for every division indicator in the snapshot year
div = run_query(f"""
    SELECT GEOLEV1, GEOLEV2,
           SUM(PERWT) / 1e6 AS pop_m,
           {rate("URBAN = 2", "TRUE")} AS urban_pct,
           {rate("LIT = 2", LIT10)} AS lit_pct,
           100.0 * SUM(CASE WHEN SEX = 1 THEN PERWT ELSE 0 END) / NULLIF(SUM(CASE WHEN SEX = 2 THEN PERWT ELSE 0 END), 0) AS sex_ratio,
           {rate("AGE < 15", "AGE < 999")} AS child_pct,
           {rate(MATRIC_PLUS, ADULT25 + " AND EDUCPK > 0 AND EDUCPK < 999")} AS matric_pct
    FROM census {flt_snap['where']}
    GROUP BY GEOLEV1, GEOLEV2
""")
growth = run_query(f"""
    SELECT GEOLEV2,
           SUM(CASE WHEN YEAR = 1973 THEN PERWT ELSE 0 END) / 1e6 AS p73,
           SUM(CASE WHEN YEAR = 1981 THEN PERWT ELSE 0 END) / 1e6 AS p81,
           SUM(CASE WHEN YEAR = 1998 THEN PERWT ELSE 0 END) / 1e6 AS p98
    FROM census {flt['where']} GROUP BY GEOLEV2
""")
growth["growth_pa"] = 100.0 * ((growth["p98"] / growth["p73"].where(growth["p73"] > 0)) ** (1 / 25) - 1)
div = div.merge(growth, on="GEOLEV2", how="left")
div["Province"] = div["GEOLEV1"].map(PROVINCE_LABELS)
div["Division"] = div["GEOLEV2"].map(DIVISION_LABELS)
areas = division_areas()
div["area_km2"] = div["GEOLEV2"].map(areas)
div["density"] = div["pop_m"] * 1e6 / div["area_km2"]

hh = run_query(f"""
    SELECT GEOLEV2,
           SUM(CASE WHEN HHWT > 0 THEN PERWT ELSE 0 END) / NULLIF(SUM(CASE WHEN {HHROW} THEN HHWT ELSE 0 END), 0) AS hh_size,
           {rate("ELECTRIC = 1", HHROW + " AND ELECTRIC IN (1, 2)", w="HHWT")} AS elec_pct
    FROM census WHERE YEAR = 1998 {flt['and']} GROUP BY GEOLEV2
""")
div = div.merge(hh, on="GEOLEV2", how="left")

# Official 2017/2023 values on the same 12 divisions (districts grouped into IPUMS divisions; ex-FATA excluded)
_od = _pbs0.off_divisions(flt)
for _y in ("2017", "2023"):
    _p = _od[_od.Year == _y][["GEOLEV2", "tot"]].rename(columns={"tot": f"p{_y[2:]}"})
    div = div.merge(_p, on="GEOLEV2", how="left")
geo_pick = st.radio("Division charts below show", [f"{snap_lbl} (census sample)", "2017 (official PBS)", "2023 (official PBS)"],
                    horizontal=True, key="geo_year",
                    help="2017 and 2023 group PBS district tables into the same 12 harmonized divisions.")
OFFICIAL_YEAR = geo_pick[:4] if "official" in geo_pick else None
NOTE_DIV = W_PERSON
if OFFICIAL_YEAR:
    _o = _od[_od.Year == OFFICIAL_YEAR].set_index("GEOLEV2")
    for _c in ("pop_m", "urban_pct", "lit_pct", "sex_ratio", "child_pct", "hh_size", "elec_pct"):
        div[_c] = div["GEOLEV2"].map(_o[_c])
    div["matric_pct"] = float("nan")
    div["growth_pa_off"] = div["GEOLEV2"].map(_o["growth_pa"])
    div["density"] = div["pop_m"] * 1e6 / div["area_km2"]
    snap_lbl = OFFICIAL_YEAR
    NOTE_DIV = _pbs0.NOTE + " · districts grouped into the 12 harmonized divisions"

big = div.sort_values("p98", ascending=False).iloc[0]
big23 = div.sort_values("p23", ascending=False).iloc[0] if div["p23"].notna().any() else big
fast = div.dropna(subset=["growth_pa"]).sort_values("growth_pa").iloc[-1]
dense = div.sort_values("density").iloc[-1]
c1, c2, c3, c4, c5 = st.columns(5)
with c1:
    kpi_card("Largest Province", kpi_df.iloc[0]["Province"].split(" ")[0], f"1998: {kpi_df.iloc[0]['p98']:.1f}M")
with c2:
    urb = kpi_df.sort_values("urb98", ascending=False).iloc[0]
    kpi_card("Most Urbanized (1998)", urb["Province"], f"{urb['urb98']:.1f}% Urban")
with c3:
    kpi_card("Largest Division (98)", big["Division"], f"{big['p98']:.1f}M people")
with c4:
    kpi_card("Fastest Growing Division", fast["Division"], f"{fast['growth_pa']:.2f}% per year (73→98)")
with c5:
    kpi_card("Densest Division", dense["Division"], f"~{dense['density']:,.0f} people / km² ({snap_lbl})")

st.markdown("<br>", unsafe_allow_html=True)


def div_bar(col: str, xlabel: str, fmt: str, height: int = 430):
    d = div.dropna(subset=[col]).sort_values(col)
    fig = bar_chart(d, x=col, y="Division", color="Province", orientation="h", barmode="relative",
                    color_discrete_map=PROV_COLORS, height=height, label=fmt)
    fig.update_yaxes(categoryorder="array", categoryarray=d["Division"].tolist())
    fig.update_layout(xaxis_title=xlabel, yaxis_title="", legend_title_text="")
    from charts.common import _pad_range
    _pad_range(fig, d[col], "x")
    fig.update_traces(textposition="outside")
    return fig, d


# ── Row 1: density map + division population 1973 vs 1998 ────────────────────
section_header(1, "Density and size", "How crowded each division is and how many people live there")
col1, col2 = st.columns(2)
with col1:
    fig = division_map(div, value_col="density", value_label="People / km²", value_fmt=",.0f",
                       hover_cols={"Province": True, "pop_m": True}, height=640)
    chart_box(fig, f"{dense['Division']} is by far the most densely populated division ({snap_lbl})", note=NOTE_DIV)
    st.caption("Areas are approximate: division shapes are built from present-day district boundaries. Grey = not in the census sample.")

with col2:
    pl = div.melt(id_vars=["Division"], value_vars=["p73", "p98", "p23"], var_name="Year", value_name="Population (M)")
    pl["Year"] = pl["Year"].map({"p73": "1973", "p98": "1998", "p23": "2023"})
    order = div.sort_values("p23" if div["p23"].notna().any() else "p98")["Division"].tolist()
    fig = bar_chart(pl, x="Population (M)", y="Division", color="Year", orientation="h", barmode="group",
                    color_discrete_map=YEAR_COLORS, height=640, label="M")
    fig.update_yaxes(categoryorder="array", categoryarray=order)
    fig.update_layout(xaxis_title="Population (Millions)", yaxis_title="", legend_title_text="")
    chart_box(fig, f"{big23['Division']} alone held {big23['p23']:.1f}M people in 2023 ({big['p98']:.1f}M in 1998)",
              note=W_PERSON + _pbs0.PLUS)

# ── Row 2: growth rate + urban share ──────────────────────────────────────────
section_header(2, "Growth and urbanization", "Which divisions grew fastest and how urban they are")
col3, col4 = st.columns(2)
with col3:
    if OFFICIAL_YEAR:
        _per = "1998→2017" if OFFICIAL_YEAR == "2017" else "2017→2023"
        div["growth_show"] = div["growth_pa_off"]
        fig, d = div_bar("growth_show", f"Average annual growth {_per} (%)", "pa")
        chart_box(fig, f"Growth {_per} ranged from {d.iloc[0]['growth_show']:.2f}% ({d.iloc[0]['Division']}) to "
                       f"{d.iloc[-1]['growth_show']:.2f}% ({d.iloc[-1]['Division']}) a year", note=NOTE_DIV)
    else:
        fig, d = div_bar("growth_pa", "Average annual growth 1973→98 (%)", "pa")
        slow = d.iloc[0]
        chart_box(fig, f"Growth ranged from {slow['growth_pa']:.2f}% ({slow['Division']}) to {fast['growth_pa']:.2f}% a year")
with col4:
    fig, d = div_bar("urban_pct", f"Urban share, {snap_lbl} (%)", "pct0")
    chart_box(fig, f"{d.iloc[-1]['Division']} is almost entirely urban ({d.iloc[-1]['urban_pct']:.0f}%); {d.iloc[0]['Division']} the least ({d.iloc[0]['urban_pct']:.0f}%)", note=NOTE_DIV)

# ── Row 3: literacy + Matric-or-higher ────────────────────────────────────────
section_header(3, "Education", "Literacy and adults with Matric or higher, by division")
col5, col6 = st.columns(2)
with col5:
    fig, d = div_bar("lit_pct", f"Literacy rate age 10+, {snap_lbl} (%)", "pct0")
    chart_box(fig, f"Literacy (10+) ranged from {d.iloc[0]['lit_pct']:.0f}% in {d.iloc[0]['Division']} to {d.iloc[-1]['lit_pct']:.0f}% in {d.iloc[-1]['Division']} ({snap_lbl})", note=NOTE_DIV)
with col6:
    if OFFICIAL_YEAR:
        div["oosc_show"] = div["GEOLEV2"].map(
            _pbs0.off_rate("oosc516" if OFFICIAL_YEAR == "2023" else "never_school5", flt, by="GEOLEV2")
            .query("Year == @OFFICIAL_YEAR").set_index("GEOLEV2")["value"])
        _lab = "Out-of-school children 5–16" if OFFICIAL_YEAR == "2023" else "Never attended school, age 5+"
        fig, d = div_bar("oosc_show", f"{_lab}, {OFFICIAL_YEAR} (%)", "pct0")
        chart_box(fig, f"{_lab}: from {d.iloc[0]['oosc_show']:.0f}% ({d.iloc[0]['Division']}) to {d.iloc[-1]['oosc_show']:.0f}% ({d.iloc[-1]['Division']})", note=NOTE_DIV)
        st.caption("ℹ️ PBS does not publish Matric+ for adults 25+ by district, so the official view shows schooling gaps instead.")
    else:
        fig, d = div_bar("matric_pct", f"Adults 25+ with Matric or higher, {snap_lbl} (%)", "pct0")
        chart_box(fig, f"{d.iloc[-1]['Division']} had the most educated adults ({d.iloc[-1]['matric_pct']:.0f}% Matric+)")

# ── Row 4: sex ratio + child share ────────────────────────────────────────────
section_header(4, "Demography", "Sex balance and share of children, by division")
col7, col8 = st.columns(2)
with col7:
    fig, d = div_bar("sex_ratio", f"Males per 100 females, {snap_lbl}", "int")
    fig.add_vline(x=100, line_dash="dot", line_color="#94A3B8")
    lead = "Every division had more men than women" if d["sex_ratio"].min() > 100 else "Sex ratio varied across divisions"
    chart_box(fig, f"{lead}; highest in {d.iloc[-1]['Division']} ({d.iloc[-1]['sex_ratio']:.0f})", note=NOTE_DIV)
with col8:
    fig, d = div_bar("child_pct", f"Children 0–14, {snap_lbl} (% of population)", "pct0")
    chart_box(fig, f"Children made up {d.iloc[-1]['child_pct']:.0f}% of {d.iloc[-1]['Division']} vs {d.iloc[0]['child_pct']:.0f}% of {d.iloc[0]['Division']}", note=NOTE_DIV)

# ── Row 5: household size + electricity (1998, households) ────────────────────
section_header(5, f"Households and services ({snap_lbl if OFFICIAL_YEAR else '1998'})", "Household size and electricity access, by division")
col9, col10 = st.columns(2)
with col9:
    _hy = OFFICIAL_YEAR or "1998"
    fig, d = div_bar("hh_size", f"Mean persons per household, {_hy}", "num")
    chart_box(fig, f"Largest households in {d.iloc[-1]['Division']} ({d.iloc[-1]['hh_size']:.1f} persons, {_hy})", note=NOTE_DIV if OFFICIAL_YEAR else W_HOUSEHOLD)
with col10:
    fig, d = div_bar("elec_pct", f"Households with electricity, {_hy} (%)", "pct0")
    chart_box(fig, f"Electricity reached {d.iloc[-1]['elec_pct']:.0f}% of homes in {d.iloc[-1]['Division']} but only {d.iloc[0]['elec_pct']:.0f}% in {d.iloc[0]['Division']} ({_hy})", note=NOTE_DIV if OFFICIAL_YEAR else W_HOUSEHOLD)

# ── Ranking table ─────────────────────────────────────────────────────────────
st.subheader("Division Ranking (1973 → 2023)")
tbl = div.sort_values("p23", ascending=False)[["Division", "Province", "p73", "p81", "p98", "p17", "p23", "growth_pa", "density"]].copy()
tbl["Share of 2023 Pop"] = 100.0 * tbl["p23"] / max(tbl["p23"].sum(), 1e-9)
tbl = tbl[["Division", "Province", "p73", "p81", "p98", "p17", "p23", "Share of 2023 Pop", "growth_pa", "density"]]
tbl.columns = ["Division", "Province", "1973 Pop (M)", "1981 Pop (M)", "1998 Pop (M)", "2017 Pop (M)", "2023 Pop (M)",
               "Share of 2023 Pop", "Growth 73→98 (% p.a.)", f"Density {snap_lbl} (/km²)"]
st.dataframe(
    tbl, hide_index=True, use_container_width=True,
    column_config={
        "1973 Pop (M)": st.column_config.NumberColumn(format="%.2f"),
        "1981 Pop (M)": st.column_config.NumberColumn(format="%.2f"),
        "1998 Pop (M)": st.column_config.NumberColumn(format="%.2f"),
        "2017 Pop (M)": st.column_config.NumberColumn(format="%.2f"),
        "2023 Pop (M)": st.column_config.NumberColumn(format="%.2f"),
        "Share of 2023 Pop": st.column_config.ProgressColumn(format="%.1f%%", min_value=0, max_value=float(max(tbl["Share of 2023 Pop"].max(), 1))),
        "Growth 73→98 (% p.a.)": st.column_config.NumberColumn(format="%.2f%%"),
        f"Density {snap_lbl} (/km²)": st.column_config.NumberColumn(format="%.0f"),
    },
)
st.caption("1973–1998: weighted estimates (PERWT); 1981 division totals rely on very uneven weights. 2017/2023: official PBS district "
           "totals grouped into the same divisions (ex-FATA excluded). Division areas are approximate.")

caveat_banner(
    "<b>Geographic Coverage:</b> The 12 divisions are harmonized so boundaries are consistent across 1973, 1981 and 1998. "
    "FATA, Gilgit-Baltistan, and AJK are excluded; Islamabad is merged into Punjab (Rawalpindi & Islamabad division)."
)


# ── The long view: IPUMS 1973–1998 + official PBS 2017 & 2023 ────────────────
from components.longview import long_view, first_last
from utils import pbs as _pbs
from utils.sql import rate as _rate, LIT10 as _LIT10, HHROW as _HHROW

section_header(6, "Provinces 1973 → 2023", "Sample estimates joined with the official 2017 and 2023 census tables")

_flt_np = get_filter_clauses(use_year=False, use_province=False)
_PMAP = {"Punjab & Islamabad": 586003, "Sindh": 586004, "KP (NWFP)": 586001, "Balochistan": 586005}
_c1, _c2 = st.columns(2)
with _c1:
    long_view([
        {"name": lab, "sql": f"SUM(CASE WHEN GEOLEV1 = {code} THEN PERWT ELSE 0 END) / 1e6",
         "pbs": _pbs.pop_m_for(_pbs.IPUMS_TO_PBS[lab])} for lab, code in _PMAP.items()
    ], _flt_np, "Population by province, 1973 → 2023 (millions)", fmt="M", y_title="Million people", colors=PROV_COLORS,
       caveat="KP excludes ex-FATA districts in 2017/2023 to match the sample territory; this chart ignores the sidebar province filter.")
with _c2:
    long_view([
        {"name": lab, "sql": _rate("LIT = 2", _LIT10 + f" AND GEOLEV1 = {code}"),
         "pbs": _pbs.rate_for("lit10", _pbs.IPUMS_TO_PBS[lab])} for lab, code in _PMAP.items()
    ], _flt_np, "Literacy (10+) by province, 1973 → 2023", colors=PROV_COLORS)
