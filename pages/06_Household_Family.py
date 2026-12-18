"""06. Household & Family — 1973 & 1998 only (1981 has no household structure)."""

import streamlit as st
import pandas as pd
from components.topbar import render_topbar
from components.cards import kpi_card, warning_banner, year_filter_note, section_header
from utils.db import run_query
from utils.filters import get_filter_clauses
from utils.labels import PROVINCE_LABELS, RELATE_LABELS, SEX_LABELS
from utils.sql import rate
from ui.theme import PROV_COLORS, SEX_COLORS, YEAR_COLORS
from charts.common import bar_chart, stacked_share_bar, chart_box, W_HOUSEHOLD, W_PERSON
from utils import pbs
WH = W_HOUSEHOLD + pbs.PLUS

render_topbar(
    title="Household & Family Structure",
    subtitle="Household size, headship, family composition, elderly and absent members (1973 & 1998 sample; 2017 & 2023 official)",
)
year_filter_note("fixed", "household data exists for 1973 and 1998 in the sample (1981 has no household grouping); official 2017 and 2023 figures are added where PBS published them.")

warning_banner(
    "<b>1973 & 1998 Only (1981 Excluded):</b> In 1981 each person is recorded individually without household grouping, "
    "so household size and family structure are available for <b>1973 and 1998 only</b>."
)

flt = get_filter_clauses(allowed_years=[1973, 1998], required_vars=["HOUSEHOLD_STRUCTURE"], use_year=False)
BASE = f"WHERE YEAR IN (1973, 1998) AND HHWT > 0 {flt['and']}"

# Household-level table (one row per household) used by several charts
HH_CTE = f"""
    WITH hh AS (
        SELECT YEAR, SERIAL, ANY_VALUE(GEOLEV1) AS GEOLEV1, ANY_VALUE(HHWT) AS w, COUNT(*) AS n,
               SUM(CASE WHEN RELATE = 3 THEN 1 ELSE 0 END) AS kids,
               MAX(CASE WHEN AGE >= 65 AND AGE < 999 THEN 1 ELSE 0 END) AS has_elder,
               MAX(CASE WHEN RELATE = 1 THEN SEX END) AS head_sex,
               MAX(CASE WHEN RELATE = 1 THEN AGE END) AS head_age
        FROM census {BASE}
        GROUP BY YEAR, SERIAL
    )"""

kpi_df = run_query(f"""
    SELECT YEAR,
           SUM(PERWT) / NULLIF(SUM(CASE WHEN PERNUM = 1 THEN HHWT ELSE 0 END), 0) AS mean_hh,
           SUM(CASE WHEN PERNUM = 1 THEN HHWT ELSE 0 END) / 1e6 AS hh_m,
           {rate("SEX = 2", "RELATE = 1")} AS fem_head_pct,
           {rate("RELATE = 3", "TRUE")} AS child_pct
    FROM census {BASE}
    GROUP BY YEAR ORDER BY YEAR
""")
if kpi_df.empty:
    st.warning("No data matches the current sidebar filters.")
    st.stop()

y73 = kpi_df.iloc[0]
y98 = kpi_df.iloc[-1]
OF = {"provinces": flt["provinces"], "urban": flt["urban"]}
def _off_by(by=None):
    """Official household indicators (2017, 2023) by Year [and Province]."""
    pop = pbs.off_count("pop", OF, by=by, scale=1)
    hh = pbs.off_count("households", OF, by=by, scale=1)
    head = pbs.off_count("relhh:Head", OF, by=by, scale=1)
    fhead = pbs.off_count("relhh:Head", OF, by=by, sex="Female", scale=1)
    kids = pbs.off_count("relhh:Child", OF, by=by, scale=1)
    tot = pbs.off_count("relhh:Head", OF, by=by, scale=1)
    keys = ["Year"] + ([by] if by else [])
    out = pop.rename(columns={"value": "pop"})
    for d_, n in ((hh, "hh"), (head, "head"), (fhead, "fhead"), (kids, "kids")):
        out = out.merge(d_.rename(columns={"value": n}), on=keys, how="left")
    allrel = pbs.off_composition("relhh:", OF, by=by).groupby(keys)["value"].sum().rename("members").reset_index()
    out = out.merge(allrel, on=keys, how="left")
    out["hh_size"] = out["pop"] / out["hh"]
    out["hh_m"] = out["hh"] / 1e6
    out["fem_head"] = 100 * out["fhead"] / out["head"]
    out["child_pct"] = 100 * out["kids"] / out["members"]
    out["kids_per_hh"] = out["kids"] / out["head"]
    return out
ON = _off_by().set_index("Year")
OP = _off_by("Province")
g23 = lambda c: ON[c].get("2023", float("nan"))
c1, c2, c3, c4, c5 = st.columns(5)
with c1:
    kpi_card("Mean HH Size (73→2023)", f"{y73['mean_hh']:.1f} → {g23('hh_size'):.1f}", f"1998: {y98['mean_hh']:.1f} persons")
with c2:
    kpi_card("Female Heads (73→2023)", f"{y73['fem_head_pct']:.1f}% → {g23('fem_head'):.1f}%", f"1998: {y98['fem_head_pct']:.1f}% of heads")
with c3:
    kpi_card("Children Share (73→2023)", f"{y73['child_pct']:.1f}% → {g23('child_pct'):.1f}%", "Relation: child of head")
with c4:
    kpi_card("Households (73→2023)", f"{y73['hh_m']:.1f}M → {g23('hh_m'):.1f}M", f"1998: {y98['hh_m']:.1f}M")
with c5:
    kpi_card("Years Available", "1973, 1998, 2017, 2023", "1981 excluded · 2017/2023 official")

st.markdown("<br>", unsafe_allow_html=True)

# ── Row 1: mean size by province + households by province ─────────────────────
section_header(1, "Household size and number", "Persons per household and number of households, by province")
col1, col2 = st.columns(2)
with col1:
    hs = run_query(f"""
        SELECT YEAR, GEOLEV1, SUM(PERWT) / NULLIF(SUM(CASE WHEN PERNUM = 1 THEN HHWT ELSE 0 END), 0) AS hh_size
        FROM census {BASE} GROUP BY YEAR, GEOLEV1
    """)
    hs["Province"] = hs["GEOLEV1"].map(PROVINCE_LABELS)
    hs["Year"] = hs["YEAR"].astype(str)
    hs = pd.concat([hs, OP[["Year", "Province", "hh_size"]]], ignore_index=True)
    fig = bar_chart(hs, x="Province", y="hh_size", color="Year", barmode="group", color_discrete_map=YEAR_COLORS, label="num")
    fig.update_layout(xaxis_title="", yaxis_title="Persons per household")
    chart_box(fig, f"Average household size: {y73['mean_hh']:.1f} (1973) → {y98['mean_hh']:.1f} (1998) → {g23('hh_size'):.1f} (2023) persons", note=WH)

with col2:
    hc = run_query(f"""
        SELECT YEAR, GEOLEV1, SUM(CASE WHEN PERNUM = 1 THEN HHWT ELSE 0 END) / 1e6 AS hh_m
        FROM census {BASE} GROUP BY YEAR, GEOLEV1
    """)
    hc["Province"] = hc["GEOLEV1"].map(PROVINCE_LABELS)
    hc["Year"] = hc["YEAR"].astype(str)
    hc = pd.concat([hc, OP[["Year", "Province", "hh_m"]]], ignore_index=True)
    fig = bar_chart(hc, x="Province", y="hh_m", color="Year", barmode="group", color_discrete_map=YEAR_COLORS, label="M")
    fig.update_layout(xaxis_title="", yaxis_title="Households (Millions)")
    chart_box(fig, f"Households: {y73['hh_m']:.1f}M (1973) → {y98['hh_m']:.1f}M (1998) → {g23('hh_m'):.1f}M (2023)", note=WH)

# ── Row 2: household size distribution + head's sex ───────────────────────────
section_header(2, "Household composition", "Distribution of household size; who heads households")
col3, col4 = st.columns(2)
with col3:
    sz = run_query(f"""{HH_CTE}
        SELECT YEAR, LEAST(n, 12) AS size, SUM(w) AS hh FROM hh GROUP BY YEAR, size ORDER BY YEAR, size
    """)
    sz["Share (%)"] = sz.groupby("YEAR")["hh"].transform(lambda s: 100.0 * s / s.sum())
    sz["Year"] = sz["YEAR"].astype(str)
    sz["Household size"] = sz["size"].map(lambda v: "12+" if v >= 12 else str(int(v)))
    fig = bar_chart(sz, x="Household size", y="Share (%)", color="Year", barmode="group", color_discrete_map=YEAR_COLORS, label="pct0")
    fig.update_xaxes(type="category", categoryorder="array", categoryarray=[str(i) for i in range(1, 12)] + ["12+"])
    fig.update_layout(xaxis_title="Persons in household", yaxis_title="Share of households (%)")
    big = sz[sz["size"] >= 8].groupby("Year")["Share (%)"].sum()
    chart_box(fig, f"Large households (8+ persons) grew from {big.get('1973', 0):.0f}% to {big.get('1998', 0):.0f}% of all households", note=W_HOUSEHOLD)

with col4:
    head = run_query(f"""
        SELECT YEAR, SEX, SUM(PERWT) AS pop FROM census {BASE} AND RELATE = 1 GROUP BY YEAR, SEX
    """)
    head["Sex"] = head["SEX"].map(SEX_LABELS)
    head["Year"] = head["YEAR"].astype(str)
    _hd = []
    for _y, _r in ON.iterrows():
        _hd += [{"Year": _y, "Sex": "Female", "pop": _r["fhead"]}, {"Year": _y, "Sex": "Male", "pop": _r["head"] - _r["fhead"]}]
    head = pd.concat([head, pd.DataFrame(_hd)], ignore_index=True)
    fig = stacked_share_bar(head, cat="Year", group="Sex", value="pop", color_discrete_map=SEX_COLORS, height=300)
    fig.update_layout(xaxis_title="Share of household heads (%)", yaxis_title="Census Year")
    chart_box(fig, f"Only {g23('fem_head'):.1f}% of households were headed by a woman in 2023 ({y98['fem_head_pct']:.1f}% in 1998)", note=W_PERSON + pbs.PLUS)

# ── Row 3: relation to head + head age ────────────────────────────────────────
section_header(3, "Family structure", "Relationship to the head; age of household heads")
col5, col6 = st.columns(2)
with col5:
    rel = run_query(f"""
        SELECT YEAR, RELATE, SUM(PERWT) AS pop FROM census {BASE} AND RELATE IN (1, 2, 3, 4, 5) GROUP BY YEAR, RELATE
    """)
    rel["Relation"] = rel["RELATE"].map(RELATE_LABELS)
    rel["Year"] = rel["YEAR"].astype(str)
    _rl = pbs.off_composition("relhh:", OF).rename(columns={"cat": "Relation", "value": "pop"})
    _rl["Relation"] = _rl["Relation"].replace({"Other relative": "Other Relative", "Non-relative": "Non-Relative"})
    rel = pd.concat([rel, _rl], ignore_index=True)
    fig = stacked_share_bar(rel, cat="Year", group="Relation", value="pop", order=["Head", "Spouse", "Child", "Other Relative", "Non-Relative"],
                            color_discrete_map={"Head": "#0B5D3B", "Spouse": "#10B981", "Child": "#A7F3D0", "Other Relative": "#5FA8D3", "Non-Relative": "#8A94A6"},
                            height=300)
    fig.update_layout(xaxis_title="Share of household members (%)", yaxis_title="Census Year")
    oth = rel[rel["Relation"] == "Other Relative"].groupby("Year")["pop"].sum() / rel.groupby("Year")["pop"].sum() * 100
    chart_box(fig, f"Other relatives (extended family): {oth.get('1973', 0):.0f}% (1973), {oth.get('1998', 0):.0f}% (1998), {oth.get('2023', 0):.0f}% (2023) of household members",
              note=W_PERSON + pbs.PLUS)

with col6:
    ha = run_query(f"""{HH_CTE}
        SELECT YEAR,
               CASE WHEN head_age < 30 THEN 'Under 30' WHEN head_age < 40 THEN '30–39' WHEN head_age < 50 THEN '40–49'
                    WHEN head_age < 60 THEN '50–59' ELSE '60+' END AS head_age_group,
               SUM(w) AS hh
        FROM hh WHERE head_age IS NOT NULL AND head_age < 999 GROUP BY YEAR, head_age_group
    """)
    ha["Share (%)"] = ha.groupby("YEAR")["hh"].transform(lambda s: 100.0 * s / s.sum())
    ha["Year"] = ha["YEAR"].astype(str)
    order = ["Under 30", "30–39", "40–49", "50–59", "60+"]
    fig = bar_chart(ha, x="head_age_group", y="Share (%)", color="Year", barmode="group", color_discrete_map=YEAR_COLORS, label="pct0")
    fig.update_xaxes(categoryorder="array", categoryarray=order)
    fig.update_layout(xaxis_title="Age of household head", yaxis_title="Share of households (%)")
    old = ha[ha["head_age_group"] == "60+"].set_index("Year")["Share (%)"]
    chart_box(fig, f"Households headed by someone aged 60+: {old.get('1973', 0):.0f}% (1973) vs {old.get('1998', 0):.0f}% (1998)", note=W_HOUSEHOLD)

# ── Row 4: female-headed by province + children per household ─────────────────
section_header(4, "Female heads and children", "Female-headed households; children per household")
col7, col8 = st.columns(2)
with col7:
    fh = run_query(f"""
        SELECT YEAR, GEOLEV1, {rate("SEX = 2", "RELATE = 1")} AS fem_head
        FROM census {BASE} GROUP BY YEAR, GEOLEV1
    """)
    fh["Province"] = fh["GEOLEV1"].map(PROVINCE_LABELS)
    fh["Year"] = fh["YEAR"].astype(str)
    fh = pd.concat([fh, OP[["Year", "Province", "fem_head"]]], ignore_index=True)
    fig = bar_chart(fh, x="Province", y="fem_head", color="Year", barmode="group", color_discrete_map=YEAR_COLORS, label="pct")
    fig.update_layout(xaxis_title="", yaxis_title="Female-headed households (%)")
    t = fh[fh["Year"] == fh["Year"].max()].sort_values("fem_head").iloc[-1]
    chart_box(fig, district="Female-headed households (%)", title=f"{t['Province']} has the highest share of female-headed households ({t['fem_head']:.1f}% in {t['Year']})", note=W_PERSON + pbs.PLUS)

with col8:
    kd = run_query(f"""{HH_CTE}
        SELECT YEAR, GEOLEV1, SUM(w * kids) / NULLIF(SUM(w), 0) AS kids_per_hh FROM hh GROUP BY YEAR, GEOLEV1
    """)
    kd["Province"] = kd["GEOLEV1"].map(PROVINCE_LABELS)
    kd["Year"] = kd["YEAR"].astype(str)
    kd = pd.concat([kd, OP[["Year", "Province", "kids_per_hh"]]], ignore_index=True)
    fig = bar_chart(kd, x="Province", y="kids_per_hh", color="Year", barmode="group", color_discrete_map=YEAR_COLORS, label="num")
    fig.update_layout(xaxis_title="", yaxis_title="Children of the head per household")
    t = kd[kd["Year"] == kd["Year"].max()].sort_values("kids_per_hh").iloc[-1]
    chart_box(fig, district="Children per household", title=f"{t['Province']} households have the most children ({t['kids_per_hh']:.1f} per household in {t['Year']})", note=WH)
    st.caption("ℹ️ 2017/2023: sons and daughters of the head ÷ number of household heads (PBS Table 8).")

# ── Row 5: households with elderly + absent members (1998) ────────────────────
section_header(5, "Elderly and absent members", "Living with an elderly member; members away from home (1998)")
col9, col10 = st.columns(2)
with col9:
    el = run_query(f"""{HH_CTE}
        SELECT YEAR, GEOLEV1, 100.0 * SUM(w * has_elder) / NULLIF(SUM(w), 0) AS elder_pct FROM hh GROUP BY YEAR, GEOLEV1
    """)
    el["Province"] = el["GEOLEV1"].map(PROVINCE_LABELS)
    el["Year"] = el["YEAR"].astype(str)
    fig = bar_chart(el, x="Province", y="elder_pct", color="Year", barmode="group", color_discrete_map=YEAR_COLORS, label="pct0")
    fig.update_layout(xaxis_title="", yaxis_title="HH with a 65+ member (%)")
    chart_box(fig, "Share of households living with an elderly (65+) member", note=W_HOUSEHOLD)

with col10:
    ab = run_query(f"""
        SELECT GEOLEV1, {rate("RESIDENT = 2", "RESIDENT IN (1, 2, 3)")} AS absent_pct
        FROM census WHERE YEAR = 1998 {flt['and']} GROUP BY GEOLEV1
    """)
    ab["Province"] = ab["GEOLEV1"].map(PROVINCE_LABELS)
    ab = ab.sort_values("absent_pct")
    fig = bar_chart(ab, x="absent_pct", y="Province", orientation="h", label="pct", height=330)
    fig.update_traces(marker_color=[PROV_COLORS.get(p, "#64748B") for p in ab["Province"]])
    fig.update_layout(xaxis_title="Household members recorded as absent, 1998 (%)", yaxis_title="", showlegend=False)
    if not ab.empty:
        chart_box(fig, district="Absent household members (%)", title=f"Absent members (e.g. working away) were most common in {ab.iloc[-1]['Province']} ({ab.iloc[-1]['absent_pct']:.1f}%, 1998)")

warning_banner(
    "⚠️ <b>Read 1973 vs 1998 household figures with care.</b> The 1973 sample is a household survey (HED) with a different design, "
    "and its household size (4.4) is well below what later censuses report (6.8 in 1998 officially; 6.4 in 2017; 6.3 in 2023). "
    "The jump to 1998 is partly a survey-design effect, not only real change. 1998 household figures match official tables; "
    "1998 records with household weight 0 (mostly institutional quarters) are excluded."
)


# ── The long view: IPUMS 1973–1998 + official PBS 2017 & 2023 ────────────────
from components.longview import long_view, first_last
from utils import pbs as _pbs
from utils.sql import rate as _rate, LIT10 as _LIT10, HHROW as _HHROW

section_header(6, "Household size 1973 → 2023", "Sample estimates joined with the official 2017 and 2023 census tables")

_flt_all = get_filter_clauses(use_year=False)
_c1, _c2 = st.columns(2)
with _c1:
    long_view([
        {"name": "Persons per household",
         "sql": "CASE WHEN MAX(PERNUM) > 1 THEN SUM(PERWT) / NULLIF(SUM(CASE WHEN PERNUM = 1 THEN HHWT ELSE 0 END), 0) END",
         "pbs": _pbs.hh_size},
    ], _flt_all, lambda d: (f"Household size: " + "{:.1f}".format(first_last(d, "Persons per household")[0]) + " in " + first_last(d, "Persons per household")[2] + " → " + "{:.1f}".format(first_last(d, "Persons per household")[1]) + " in " + first_last(d, "Persons per household")[3]) if first_last(d, "Persons per household")[0] is not None else "Household size", fmt="num", y_title="Persons per household",
       caveat="1981 has no household grouping in the sample, so it is skipped.")
with _c2:
    long_view([
        {"name": "Spouse of head (all ages)", "sql": _rate("RELATE = 2", "RELATE IN (1, 2, 3, 4, 5, 6)"), "pbs": "relhh:Spouse"},
        {"name": "Child of head (all ages)", "sql": _rate("RELATE = 3", "RELATE IN (1, 2, 3, 4, 5, 6)"), "pbs": "relhh:Child"},
    ], _flt_all, "Relationship to the household head, 1973 → 2023 (% of household members)",
       caveat="2017/2023 from PBS Table 8 (relationship to head). 1981 has no household grouping.")
