"""14. District trends 1973–2023 — IPUMS district (DISTPK) tables for 1973/1981/1998, joined by name to PBS 2017/2023."""

import os
import streamlit as st
import pandas as pd
from components.topbar import render_topbar
from components.cards import kpi_card, caveat_banner, section_header
from utils import pbs
from ui.theme import YEAR_COLORS, SEX_COLORS
from charts.common import bar_chart, line_chart, chart_box

PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "ipums_district_1973_1998.parquet")

# This page has its own selectors: the sidebar district filter does not apply here.
st.session_state["_pbs_scope"] = None
st.session_state["_pbs_tehsil"] = None
st.session_state["_district_banner"] = None
st.session_state["_district_active"] = False

render_topbar(
    title="District Trends, 1973–2023",
    subtitle="Every district in the 1973, 1981 and 1998 census samples, linked by name to the 2017 and 2023 census tables",
    eyebrow="GALLUP PAKISTAN • DISTRICT LEVEL • IPUMS-INTERNATIONAL + PBS",
    chips=["1973: 46 districts", "1981: 65 districts", "1998: 106 districts", "2017 · 2023: PBS tables"],
    foot="1973–1998: weighted IPUMS-International census samples (district = DISTPK). 2017–2023: official PBS district tables.",
)


@st.cache_data(show_spinner=False)
def load_ipums() -> pd.DataFrame:
    return pd.read_parquet(PATH)


@st.cache_data(show_spinner=False)
def load_pbs() -> pd.DataFrame:
    return pbs.load() if pbs.available() else pd.DataFrame()


if not os.path.exists(PATH):
    st.error("District table not found (data/ipums_district_1973_1998.parquet). Run tools/build_ipums_district.py.")
    st.stop()

ip = load_ipums()
of = load_pbs()

LABELS = {
    "pop": "Population", "households": "Households", "lit10": "Literacy, age 10+ (%)",
    "matric_plus25": "Matric or higher, age 25+ (%)", "mar_married": "Married, age 15+ (%)",
    "mar_never": "Never married, age 15+ (%)", "age_u15": "Under 15 (% of population)",
    "age_65p": "65 and over (% of population)", "light_elec": "Electricity for lighting (% of HH)",
    "water_inside": "Piped water inside home (% of HH)", "fuel_gas": "Gas for cooking (% of HH)",
    "fuel_wood": "Wood for cooking (% of HH)", "wall_pakka": "Pakka walls (% of HH)",
    "roof_rcc": "RCC / concrete roof (% of HH)", "kitchen_sep": "Own kitchen (% of HH)",
    "bath_sep": "Own bathroom (% of HH)", "hu_owned": "Owned home (% of HH)", "rooms_1": "One-room homes (% of HH)",
}
# indicators defined the same way (or close enough to compare) in the PBS 2017/2023 tables
PBS_SAME = ["lit10", "mar_married", "mar_never", "age_u15", "age_65p", "light_elec", "fuel_gas", "fuel_wood",
            "kitchen_sep", "bath_sep", "hu_owned", "rooms_1"]
RATE_INDS = [k for k in LABELS if k not in ("pop", "households")]
NOTE = "1973–1998: IPUMS-I census samples, weighted · 2017–2023: PBS district tables"

st.markdown(
    '<div class="filter-note"><b>Filters on this page:</b> use the selectors below. The sidebar filters do not apply here.</div>',
    unsafe_allow_html=True,
)
provs = ["Punjab", "Sindh", "Khyber Pakhtunkhwa", "Balochistan", "Islamabad"]
f1, f2, f3 = st.columns([1, 2, 1])
with f1:
    prov = st.selectbox("Province / territory", provs, key="dt_prov")
dists = (ip[ip.province == prov].groupby("district").year.agg(lambda s: sorted(set(s))).reset_index())
dists["label"] = dists.apply(lambda r: f"{r.district}  ({', '.join(str(y) for y in r.year)})", axis=1)
dists = dists.sort_values("district")
with f2:
    default = int(dists.year.map(len).values.argmax()) if len(dists) else 0
    lab = st.selectbox("District (census years in brackets)", dists.label.tolist(), index=default, key="dt_dist")
    dist = dists[dists.label == lab].district.iloc[0]
with f3:
    area = st.radio("Area", ["Total", "Urban", "Rural"], horizontal=True, key="dt_area")

caveat_banner(
    "Districts are matched <b>by name</b>. Many were split or redrawn between censuses (e.g. Multan in 1973 also covered "
    "today's Khanewal, Vehari and Lodhran; in 1973 Islamabad and Rawalpindi share one code). Treat changes over time as "
    "indicative, and compare rates (%) rather than population counts across years. 1973–1998 figures are estimates from "
    "census samples; small districts carry more sampling error. Housing questions exist only in 1998."
)

d_ip = ip[(ip.district == dist) & (ip.area == area)]
pbs_name = d_ip.pbs_district.dropna().iloc[0] if d_ip.pbs_district.notna().any() else None
d_of = of[(of.district == pbs_name) & (of.area == area)] if pbs_name is not None and len(of) else pd.DataFrame()


def series(ind: str, sex: str = "All") -> pd.DataFrame:
    """Rate (or count) for the selected district across all available years."""
    rows = []
    a = d_ip[(d_ip.indicator == ind) & (d_ip.sex == sex)].groupby("year")[["num", "den"]].sum(min_count=1)
    for y, r in a.iterrows():
        rows.append({"Year": str(y), "value": r.num if pd.isna(r.den) else 100 * r.num / r.den if r.den else None,
                     "source": "IPUMS sample"})
    if len(d_of) and (ind in PBS_SAME or ind == "pop"):
        b = d_of[(d_of.indicator == ind) & (d_of.sex == sex)].groupby("year")[["num", "den"]].sum(min_count=1)
        for y, r in b.iterrows():
            rows.append({"Year": str(y), "value": r.num if ind == "pop" else (100 * r.num / r.den if r.den else None),
                         "source": "PBS table"})
    return pd.DataFrame(rows).dropna(subset=["value"]).sort_values("Year") if rows else pd.DataFrame()


def first_last(ind):
    s = series(ind)
    if s.empty:
        return None
    return s.iloc[0], s.iloc[-1]


def fmt_pop(v):
    return f"{v / 1e6:.2f}m" if v >= 1e6 else f"{v / 1e3:,.0f}k"


c1, c2, c3, c4 = st.columns(4)
with c1:
    fl = first_last("pop")
    if fl:
        kpi_card(f"Population ({fl[0].Year}→{fl[1].Year})", f"{fmt_pop(fl[0].value)} → {fmt_pop(fl[1].value)}",
                 "Boundaries may differ between years")
with c2:
    fl = first_last("lit10")
    if fl:
        kpi_card(f"Literacy 10+ ({fl[0].Year}→{fl[1].Year})", f"{fl[0].value:.1f}% → {fl[1].value:.1f}%",
                 f"{fl[1].value - fl[0].value:+.1f} points")
with c3:
    fl = first_last("light_elec")
    if fl:
        kpi_card(f"Electricity ({fl[0].Year}→{fl[1].Year})", f"{fl[0].value:.1f}% → {fl[1].value:.1f}%",
                 "Households with electricity for lighting")
    else:
        kpi_card("Electricity", "n/a", "Asked only from 1998")
with c4:
    hh = d_ip[(d_ip.indicator == "households") & (d_ip.sex == "All") & (d_ip.year == 1998)].num.sum()
    pp = d_ip[(d_ip.indicator == "pop") & (d_ip.sex == "All") & (d_ip.year == 1998)].num.sum()
    kpi_card("Household size (1998)", f"{pp / hh:.2f}" if hh else "n/a", "Persons per household")

if pbs_name is None:
    st.info(f"**{dist}** was an older district that no longer exists under this name, so 2017 and 2023 are not shown.")
elif not len(d_of):
    st.info(f"No 2017/2023 PBS rows found for **{pbs_name}**.")

st.markdown("<br>", unsafe_allow_html=True)

# ── 1. Trends for the district ─────────────────────────────────────────────
section_header(1, f"{dist}: fifty years in one view", "Population and literacy from 1973 to 2023 (years available for this district)")
col1, col2 = st.columns(2)
with col1:
    s = series("pop")
    if not s.empty:
        s["pop_m"] = s.value / 1e6
        fig = bar_chart(s, x="Year", y="pop_m", color="Year", color_discrete_map=YEAR_COLORS, label="M", height=380)
        fig.update_layout(showlegend=False)
        fig.update_yaxes(title="Population (millions)")
        fig.update_xaxes(title="")
        chart_box(fig, f"{dist}: population by census year ({area.lower()})", note=NOTE)
with col2:
    rows = []
    for sx in ("All", "Male", "Female"):
        t = series("lit10", sx)
        if not t.empty:
            rows.append(t.assign(Sex={"All": "Both sexes"}.get(sx, sx)))
    if rows:
        s = pd.concat(rows)
        fig = line_chart(s, x="Year", y="value", color="Sex", label="pct", height=380,
                         color_discrete_map={"Both sexes": "#0B5D3B", **SEX_COLORS})
        fig.update_yaxes(title="Literate, age 10+ (%)", range=[0, 100])
        fig.update_xaxes(title="")
        last = s[s.Sex == "Both sexes"].iloc[-1]
        chart_box(fig, f"Literacy reached {last.value:.0f}% by {last.Year}", note=NOTE)

col1, col2 = st.columns(2)
with col1:
    rows = []
    for ind in ["mar_married", "mar_never", "age_u15"]:
        t = series(ind)
        if not t.empty:
            rows.append(t.assign(Indicator=LABELS[ind]))
    if rows:
        s = pd.concat(rows)
        fig = line_chart(s, x="Year", y="value", color="Indicator", label="pct", height=400)
        fig.update_yaxes(title="%")
        fig.update_xaxes(title="")
        chart_box(fig, "Marriage and age structure over time", note=NOTE)
with col2:
    rows = []
    for ind in ["light_elec", "fuel_gas", "fuel_wood", "hu_owned"]:
        t = series(ind)
        if not t.empty:
            rows.append(t.assign(Indicator=LABELS[ind]))
    if rows:
        s = pd.concat(rows)
        fig = line_chart(s, x="Year", y="value", color="Indicator", label="pct", height=400)
        fig.update_yaxes(title="% of households", range=[0, 105])
        fig.update_xaxes(title="")
        chart_box(fig, "Homes: 1998 sample vs 2017 and 2023 tables", note=NOTE + " · Gas 2017/2023 includes LPG")

# ── 2. 1998 housing snapshot ───────────────────────────────────────────────
section_header(2, f"{dist} in 1998: homes compared", "How the district's homes compared with its province and Pakistan")
HOUSING = ["light_elec", "water_inside", "fuel_gas", "wall_pakka", "roof_rcc", "kitchen_sep", "bath_sep", "hu_owned"]


def rate98(frame):
    g = frame[(frame.year == 1998) & (frame.sex == "All") & frame.indicator.isin(HOUSING)].groupby("indicator")[["num", "den"]].sum()
    return (100 * g.num / g.den).rename("value")


ip_a = ip[ip.area == area]
snap = pd.concat([
    rate98(d_ip).rename(dist), rate98(ip_a[ip_a.province == prov]).rename(prov), rate98(ip_a).rename("Pakistan")], axis=1)
if not snap.dropna(how="all").empty:
    snap = snap.reset_index().melt(id_vars="indicator", var_name="Area", value_name="value")
    snap["Indicator"] = snap.indicator.map(LABELS).str.replace(r" \(% of HH\)", "", regex=True)
    fig = bar_chart(snap, x="value", y="Indicator", color="Area", orientation="h", label="pct", height=520,
                    color_discrete_map={dist: "#0B5D3B", prov: "#5FA8D3", "Pakistan": "#B8C2CC"})
    fig.update_xaxes(title="% of households, 1998")
    fig.update_yaxes(title="")
    chart_box(fig, f"{dist} vs {prov} vs Pakistan, 1998", note="IPUMS-I 1998 census sample, households weighted (HHWT)")
else:
    st.info("No 1998 housing data for this district (it did not exist under this name in 1998).")

# ── 3. Ranking of districts ────────────────────────────────────────────────
section_header(3, "Rank the districts", "Pick an indicator and a year to compare every district")
r1, r2, r3 = st.columns([2, 1, 1])
with r1:
    ind = st.selectbox("Indicator", RATE_INDS, format_func=LABELS.get, key="dt_rank_ind")
years = sorted(ip[(ip.indicator == ind)].year.unique())
with r2:
    yr = st.selectbox("Year", years, index=len(years) - 1, key="dt_rank_year")
with r3:
    scope = st.radio("Show", [prov, "All Pakistan"], key="dt_rank_scope")
g = ip[(ip.indicator == ind) & (ip.year == yr) & (ip.sex == "All") & (ip.area == area)]
if scope != "All Pakistan":
    g = g[g.province == prov]
g = g.groupby("district")[["num", "den"]].sum()
g = (100 * g.num / g.den).rename("value").dropna().reset_index().sort_values("value")
if scope == "All Pakistan" and len(g) > 30:
    g = pd.concat([g.head(15), g.tail(15)])
if len(g):
    fig = bar_chart(g, x="value", y="district", orientation="h", label="pct", height=max(360, 22 * len(g) + 80))
    fig.update_traces(marker_color=["#E07A1F" if d == dist else "#0B5D3B" for d in g.district])
    fig.update_yaxes(title="", categoryorder="array", categoryarray=g.district.tolist())
    fig.update_xaxes(title=LABELS[ind])
    top = g.iloc[-1]
    extra = " (15 highest and 15 lowest shown)" if scope == "All Pakistan" and len(g) == 30 else ""
    chart_box(fig, f"{top.district} ranks highest, {top.value:.1f}% ({yr}){extra}", note="IPUMS-I census sample, weighted")

# ── 4. Data table ──────────────────────────────────────────────────────────
section_header(4, "District data", "All indicators for the selected district, ready to download")
t = d_ip.copy()
t["value"] = t.apply(lambda r: r.num if pd.isna(r.den) else (100 * r.num / r.den if r.den else None), axis=1)
t["Indicator"] = t.indicator.map(LABELS)
tab = t.pivot_table(index=["Indicator", "sex"], columns="year", values="value", aggfunc="sum").reset_index()
tab = tab.rename(columns={"sex": "Sex"})
tab.columns = [str(c) for c in tab.columns]
st.dataframe(tab, hide_index=True, width="stretch",
             column_config={str(y): st.column_config.NumberColumn(str(y), format="%.1f") for y in (1973, 1981, 1998)})
st.download_button("Download this district (CSV)", t.drop(columns=["value"]).to_csv(index=False).encode("utf-8"),
                   file_name=f"district_{dist.replace(' ', '_')}_1973_1998.csv", mime="text/csv")
st.caption("Population and households are weighted counts; all other rows are percentages. "
           "Codes and names follow IPUMS-International DISTPK (harmonised by name, not by boundaries).")
