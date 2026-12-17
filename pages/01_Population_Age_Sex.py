"""01. Population & Age–Sex — age structure, sex balance, dependency and fertility proxies."""

import streamlit as st
import pandas as pd
from components.topbar import render_topbar
from components.cards import kpi_card, warning_banner, year_filter_note, section_header
from utils.db import run_query
from utils.filters import get_filter_clauses
from utils.labels import PROVINCE_LABELS, SEX_LABELS
from utils.sql import AGE5_SQL, AGE5_ORDER_SQL, AGE_GROUP_SQL, AGE_GROUP_ORDER, BAND_SQL, BAND_ORDER
from ui.theme import PROV_COLORS, SEX_COLORS, YEAR_COLORS
from charts.common import bar_chart, line_chart, population_pyramid, chart_box, W_PERSON
from utils import pbs
WP = W_PERSON + pbs.PLUS
MID = {"00-04": 2, "05-09": 7, "10-14": 12, "15-19": 17, "20-24": 22, "25-29": 27, "30-34": 32, "35-39": 37, "40-44": 42,
       "45-49": 47, "50-54": 52, "55-59": 57, "60-64": 62, "65-69": 67, "70-74": 72, "75+": 80}


def oage(flt_, sex="All", by=None):
    """Official 5-year age counts (2017, 2023): Year, [Province], cat (e.g. '15-19'), value."""
    return pbs.off_composition("age5:", flt_, sex=sex, by=by)


def oshare(d, cats, keys=("Year",)):
    """% of population in the given 5-year groups."""
    keys = list(keys)
    tot = d.groupby(keys)["value"].sum()
    part = d[d["cat"].isin(cats)].groupby(keys)["value"].sum()
    return (100 * part / tot).rename("v").reset_index()


render_topbar(
    title="Population & Age–Sex Structure",
    subtitle="Population pyramid, dependency, sex balance and child-to-woman ratio, 1973–1998 sample with official 2017 & 2023",
)
year_filter_note("snapshot", "the population pyramid")

flt = get_filter_clauses(use_year=False)
flt_snap = get_filter_clauses(use_year=True, snapshot=True)
AGEW = f"WHERE AGE < 999 {flt['and']}"

kpi_df = run_query(f"""
    SELECT
        YEAR,
        100.0 * SUM(CASE WHEN AGE < 15 THEN PERWT ELSE 0 END) / NULLIF(SUM(PERWT), 0) AS youth_pct,
        100.0 * SUM(CASE WHEN AGE BETWEEN 15 AND 64 THEN PERWT ELSE 0 END) / NULLIF(SUM(PERWT), 0) AS work_pct,
        100.0 * SUM(CASE WHEN AGE >= 65 THEN PERWT ELSE 0 END) / NULLIF(SUM(PERWT), 0) AS old_pct,
        100.0 * SUM(CASE WHEN SEX = 1 THEN PERWT ELSE 0 END)
            / NULLIF(SUM(CASE WHEN SEX = 2 THEN PERWT ELSE 0 END), 0) AS sex_ratio,
        SUM(AGE * PERWT) / NULLIF(SUM(PERWT), 0) AS mean_age,
        SUM(CASE WHEN AGE BETWEEN 15 AND 24 AND SEX = 1 THEN PERWT ELSE 0 END) / 1e6 AS youth_m_male,
        SUM(CASE WHEN AGE BETWEEN 15 AND 24 AND SEX = 2 THEN PERWT ELSE 0 END) / 1e6 AS youth_m_female,
        SUM(CASE WHEN AGE BETWEEN 15 AND 49 AND SEX = 2 THEN PERWT ELSE 0 END) / 1e6 AS women1549_m
    FROM census {AGEW}
    GROUP BY YEAR ORDER BY YEAR
""")

if kpi_df.empty:
    st.warning("No data matches the current sidebar filters.")
    st.stop()

kpi_df["Year"] = kpi_df["YEAR"].astype(str)
y73 = kpi_df.iloc[0]
y98 = kpi_df.iloc[-1]
y81 = kpi_df[kpi_df["YEAR"] == 1981].iloc[0] if 1981 in kpi_df["YEAR"].values else y98

OA = oage(flt)
OA["mid"] = OA["cat"].map(MID)
o_child = oshare(OA, ["00-04", "05-09", "10-14"]).set_index("Year")["v"]
o_old = oshare(OA, ["65-69", "70-74", "75+"]).set_index("Year")["v"]
o_work = 100 - o_child - o_old
o_mean = (OA.assign(w=OA["value"] * OA["mid"]).groupby("Year")["w"].sum() / OA.groupby("Year")["value"].sum())
o_sr = pbs.off_basic("sex_ratio", flt).set_index("Year")["value"]
g23 = lambda ser: ser.get("2023", float("nan"))
c1, c2, c3, c4, c5 = st.columns(5)
with c1:
    kpi_card("Children 0–14 (73→2023)", f"{y73['youth_pct']:.1f}% → {g23(o_child):.1f}%", f"1998: {y98['youth_pct']:.1f}%")
with c2:
    kpi_card("Working Age 15–64", f"{y73['work_pct']:.1f}% → {g23(o_work):.1f}%", f"1998: {y98['work_pct']:.1f}%")
with c3:
    kpi_card("Seniors 65+ (73→2023)", f"{y73['old_pct']:.1f}% → {g23(o_old):.1f}%", f"1998: {y98['old_pct']:.1f}%")
with c4:
    kpi_card("Sex Ratio (M / 100 F)", f"{y73['sex_ratio']:.0f} → {g23(o_sr):.0f}", f"1998: {y98['sex_ratio']:.0f} · 2023 official")
with c5:
    kpi_card("Mean Age (73→2023)", f"{y73['mean_age']:.1f} → {g23(o_mean):.1f} yrs", f"1998: {y98['mean_age']:.1f} yrs · 2023 approx.")

st.markdown("<br>", unsafe_allow_html=True)

# ── Row 1: pyramid (snapshot) + age distribution compared across years ─────────
section_header(1, "Age structure", "Population pyramid and which age groups grew fastest (1973 → 1998)")
col1, col2 = st.columns(2)
with col1:
    _snap = flt_snap["selected_years"][0]
    pyr_pick = st.radio("Pyramid year", ["1973", "1981", "1998", "2017", "2023"], index=["1973", "1981", "1998"].index(str(_snap)) if str(_snap) in ("1973", "1981", "1998") else 2,
                        horizontal=True, key="pyr_year", help="2017 and 2023 are official PBS counts; earlier years are weighted sample estimates.")
    pyr_yr = int(pyr_pick)
if pyr_yr in (2017, 2023):
    with col1:
        m = oage(flt, "Male")
        f_ = oage(flt, "Female")
        pyr = (m[m.Year == str(pyr_yr)].set_index("cat")["value"].rename("Male").to_frame()
               .join(f_[f_.Year == str(pyr_yr)].set_index("cat")["value"].rename("Female")) / 1e6).reset_index()
        pyr["age_group"] = pyr["cat"].map(pbs.AGE5_MAP)
        fig = population_pyramid(pyr.sort_values("cat"), height=480)
        chart_box(fig, f"{o_child.get(str(pyr_yr), float('nan')):.0f}% of the population was under 15 in {pyr_yr} (millions per 5-year group)",
                  note=pbs.NOTE)
else:
  with col1:
    pyr_df = run_query(f"""
        SELECT {AGE5_SQL} AS age_group, {AGE5_ORDER_SQL} AS age_order,
               SUM(CASE WHEN SEX = 1 THEN PERWT ELSE 0 END) / 1e6 AS Male,
               SUM(CASE WHEN SEX = 2 THEN PERWT ELSE 0 END) / 1e6 AS Female
        FROM census WHERE YEAR = {pyr_yr} AND AGE < 999 {flt['and']}
        GROUP BY age_group, age_order ORDER BY age_order
    """)
    fig = population_pyramid(pyr_df, height=480)
    yrow = kpi_df[kpi_df["YEAR"] == pyr_yr]
    yshare = yrow["youth_pct"].iloc[0] if not yrow.empty else float("nan")
    chart_box(fig, f"{yshare:.0f}% of the population was under 15 in {pyr_yr} (millions per 5-year group)")

with col2:
    gb = run_query(f"""
        SELECT SEX, {BAND_SQL} AS band,
               SUM(CASE WHEN YEAR = 1973 THEN PERWT ELSE 0 END) AS p73,
               SUM(CASE WHEN YEAR = 1998 THEN PERWT ELSE 0 END) AS p98
        FROM census {AGEW} GROUP BY SEX, band
    """)
    gb["Sex"] = gb["SEX"].map(SEX_LABELS)
    gb["Growth (% p.a.)"] = 100.0 * ((gb["p98"] / gb["p73"].where(gb["p73"] > 0)) ** (1 / 25) - 1)
    gb["Series"] = gb["Sex"] + " 1973→98"
    rows = []
    for sx in ("Male", "Female"):
        o = pbs.off_composition("age5:", flt, sex=sx, mapping=pbs.BAND_MAP).pivot(index="cat", columns="Year", values="value")
        if {"2017", "2023"} <= set(o.columns):
            for band, r in o.iterrows():
                rows.append({"band": band, "Series": f"{sx} 2017→23", "Growth (% p.a.)": 100 * ((r["2023"] / r["2017"]) ** (1 / 6) - 1)})
    gb = pd.concat([gb[["band", "Series", "Growth (% p.a.)"]], pd.DataFrame(rows)], ignore_index=True)
    cmap = {"Male 1973→98": "#1F6F8B", "Female 1973→98": "#E07A5F", "Male 2017→23": "#93C5D8", "Female 2017→23": "#F4B9A8"}
    fig = bar_chart(gb, x="band", y="Growth (% p.a.)", color="Series", barmode="group", color_discrete_map=cmap, height=480, label="pa")
    fig.update_xaxes(categoryorder="array", categoryarray=BAND_ORDER)
    fig.update_layout(xaxis_title="Age band", yaxis_title="Average annual growth (%)", legend_title_text="")
    f = gb[gb.Series.str.contains("2017")].sort_values("Growth (% p.a.)")
    f = f.iloc[-1] if len(f) else gb.sort_values("Growth (% p.a.)").iloc[-1]
    chart_box(fig, f"Fastest-growing group {f['Series'].split(' ')[1]}: {f['Series'].split(' ')[0].lower()}s aged {f['band'].split(' ')[0]} ({f['Growth (% p.a.)']:.2f}% a year)", note=WP)

# ── Row 2: dependency ratio + sex ratio by province ───────────────────────────
section_header(2, "Dependency and sex balance", "Dependents per working-age person; men per 100 women by province")
col3, col4 = st.columns(2)
with col3:
    dr = kpi_df[["Year", "youth_pct", "old_pct", "work_pct"]].copy()
    dr = pd.concat([dr, pd.DataFrame({"Year": o_child.index, "youth_pct": o_child.values, "old_pct": o_old.reindex(o_child.index).values,
                                      "work_pct": o_work.reindex(o_child.index).values})], ignore_index=True)
    dr["Child dependency"] = 100.0 * dr["youth_pct"] / dr["work_pct"]
    dr["Old-age dependency"] = 100.0 * dr["old_pct"] / dr["work_pct"]
    drl = dr.melt(id_vars="Year", value_vars=["Child dependency", "Old-age dependency"], var_name="Type", value_name="Per 100 workers")
    fig = bar_chart(drl, x="Year", y="Per 100 workers", color="Type", barmode="stack", label="num",
                    color_discrete_map={"Child dependency": "#A7F3D0", "Old-age dependency": "#F2A03D"})
    tot = dr.set_index("Year")[["Child dependency", "Old-age dependency"]].sum(axis=1)
    fig.add_scatter(x=tot.index, y=tot.values, mode="text", text=[f"<b>{v:.0f}</b>" for v in tot.values],
                    textposition="top center", showlegend=False, hoverinfo="skip")
    fig.update_layout(xaxis_title="Census Year", yaxis_title="Dependents per 100 aged 15–64", legend_title_text="")
    chart_box(fig, f"Every 100 working-age people supported about {tot.iloc[-1]:.0f} dependents in {tot.index[-1]}, mostly children", note=WP)

with col4:
    sr_prov = run_query(f"""
        SELECT YEAR, GEOLEV1,
               100.0 * SUM(CASE WHEN SEX = 1 THEN PERWT ELSE 0 END) / NULLIF(SUM(CASE WHEN SEX = 2 THEN PERWT ELSE 0 END), 0) AS sex_ratio
        FROM census {flt['where']} GROUP BY YEAR, GEOLEV1 ORDER BY YEAR, GEOLEV1
    """)
    sr_prov["Province"] = sr_prov["GEOLEV1"].map(PROVINCE_LABELS)
    sr_prov["Year"] = sr_prov["YEAR"].astype(str)
    sr_prov = pd.concat([sr_prov, pbs.off_basic("sex_ratio", flt, by="Province").rename(columns={"value": "sex_ratio"})], ignore_index=True)
    fig = line_chart(sr_prov, x="Year", y="sex_ratio", color="Province", color_discrete_map=PROV_COLORS, label="num")
    fig.update_traces(texttemplate="%{y:.0f}")
    fig.update_layout(xaxis_title="Census Year", yaxis_title="Males per 100 females")
    hi = sr_prov[sr_prov["Year"] == sr_prov["Year"].max()].sort_values("sex_ratio").iloc[-1]
    chart_box(fig, district="Males per 100 females by census year", title=f"{hi['Province']} had the most males per 100 females ({hi['sex_ratio']:.0f}) in {hi['Year']}", note=WP)

# ── Row 3: sex ratio by age + mean age by province ────────────────────────────
section_header(3, "Age patterns", "Sex ratio across ages; how young each province is")
col5, col6 = st.columns(2)
with col5:
    sra = run_query(f"""
        SELECT YEAR, {AGE_GROUP_SQL} AS age_group,
               100.0 * SUM(CASE WHEN SEX = 1 THEN PERWT ELSE 0 END) / NULLIF(SUM(CASE WHEN SEX = 2 THEN PERWT ELSE 0 END), 0) AS sex_ratio
        FROM census {AGEW} GROUP BY YEAR, age_group
    """)
    sra["Year"] = sra["YEAR"].astype(str)
    _m = pbs.off_composition("age5:", flt, sex="Male", mapping=pbs.AGEGRP_MAP).set_index(["Year", "cat"])["value"]
    _f = pbs.off_composition("age5:", flt, sex="Female", mapping=pbs.AGEGRP_MAP).set_index(["Year", "cat"])["value"]
    _o = (100 * _m / _f).rename("sex_ratio").reset_index().rename(columns={"cat": "age_group"})
    sra = pd.concat([sra, _o], ignore_index=True)
    sra["o"] = sra["age_group"].map({a: i for i, a in enumerate(AGE_GROUP_ORDER)})
    sra = sra.sort_values(["Year", "o"])
    fig = line_chart(sra, x="age_group", y="sex_ratio", color="Year", color_discrete_map=YEAR_COLORS, label="num")
    fig.update_traces(texttemplate="%{y:.0f}")
    fig.update_xaxes(categoryorder="array", categoryarray=AGE_GROUP_ORDER)
    fig.add_hline(y=100, line_dash="dot", line_color="#94A3B8")
    fig.update_layout(xaxis_title="Age group", yaxis_title="Males per 100 females")
    pk = sra[sra["Year"] == sra["Year"].max()].sort_values("sex_ratio").iloc[-1]
    chart_box(fig, f"The male surplus peaked at ages {pk['age_group']} ({pk['sex_ratio']:.0f} men per 100 women in {pk['Year']})", note=WP)

with col6:
    ma = run_query(f"""
        SELECT YEAR, GEOLEV1, SUM(AGE * PERWT) / NULLIF(SUM(PERWT), 0) AS mean_age
        FROM census {AGEW} GROUP BY YEAR, GEOLEV1
    """)
    ma["Province"] = ma["GEOLEV1"].map(PROVINCE_LABELS)
    ma["Year"] = ma["YEAR"].astype(str)
    _p = oage(flt, by="Province")
    _p["w"] = _p["value"] * _p["cat"].map(MID)
    _p = (_p.groupby(["Year", "Province"])["w"].sum() / _p.groupby(["Year", "Province"])["value"].sum()).rename("mean_age").reset_index()
    ma = pd.concat([ma, _p], ignore_index=True)
    fig = bar_chart(ma, x="Province", y="mean_age", color="Year", barmode="group", color_discrete_map=YEAR_COLORS, label="num")
    fig.update_layout(xaxis_title="", yaxis_title="Mean age (years)")
    young = ma[ma["Year"] == ma["Year"].max()].sort_values("mean_age").iloc[0]
    chart_box(fig, district="Mean age by census year", title=f"{young['Province']} had the youngest population (mean age {young['mean_age']:.1f} in {young['Year']})", note=WP)
    st.caption("ℹ️ 2017/2023 mean age is estimated from 5-year age groups (mid-points; 75+ taken as 80).")

# ── Row 4: child share by province + youth (15–24) population ─────────────────
section_header(4, "Children and youth", "Share of children by province; young people aged 15–24")
col7, col8 = st.columns(2)
with col7:
    cs = run_query(f"""
        SELECT YEAR, GEOLEV1, 100.0 * SUM(CASE WHEN AGE < 15 THEN PERWT ELSE 0 END) / NULLIF(SUM(PERWT), 0) AS child_pct
        FROM census {AGEW} GROUP BY YEAR, GEOLEV1
    """)
    cs["Province"] = cs["GEOLEV1"].map(PROVINCE_LABELS)
    cs["Year"] = cs["YEAR"].astype(str)
    cs = pd.concat([cs, oshare(oage(flt, by="Province"), ["00-04", "05-09", "10-14"], ("Year", "Province")).rename(columns={"v": "child_pct"})], ignore_index=True)
    fig = bar_chart(cs, x="Province", y="child_pct", color="Year", barmode="group", color_discrete_map=YEAR_COLORS, label="pct0")
    fig.update_layout(xaxis_title="", yaxis_title="Children 0–14 (% of population)")
    top = cs[cs["Year"] == cs["Year"].max()].sort_values("child_pct").iloc[-1]
    chart_box(fig, district="Share of children under 15 by census year", title=f"{top['Province']} had the highest share of children ({top['child_pct']:.0f}% in {top['Year']})", note=WP)

with col8:
    yl = kpi_df.melt(id_vars="Year", value_vars=["youth_m_male", "youth_m_female"], var_name="Sex", value_name="Millions")
    yl["Sex"] = yl["Sex"].map({"youth_m_male": "Male", "youth_m_female": "Female"})
    for sx in ("Male", "Female"):
        _y = oage(flt, sx)
        _y = _y[_y.cat.isin(["15-19", "20-24"])].groupby("Year")["value"].sum() / 1e6
        yl = pd.concat([yl, pd.DataFrame({"Year": _y.index, "Sex": sx, "Millions": _y.values})], ignore_index=True)
    fig = bar_chart(yl, x="Year", y="Millions", color="Sex", barmode="group", color_discrete_map=SEX_COLORS, label="M")
    fig.update_layout(xaxis_title="Census Year", yaxis_title="Young people aged 15–24 (Millions)")
    ytot = yl.groupby("Year")["Millions"].sum()
    chart_box(fig, f"Young people aged 15–24 grew from {ytot.iloc[0]:.1f}M ({ytot.index[0]}) to {ytot.iloc[-1]:.1f}M ({ytot.index[-1]})", note=WP)

# ── Row 5: women of reproductive age + child–woman ratio ──────────────────────
section_header(5, "Fertility signals", "Women of reproductive age and children per woman")
col9, col10 = st.columns(2)
with col9:
    _w = oage(flt, "Female")
    _w = _w[_w.cat.isin(["15-19", "20-24", "25-29", "30-34", "35-39", "40-44", "45-49"])].groupby("Year")["value"].sum() / 1e6
    wdf = pd.concat([kpi_df[["Year", "women1549_m"]], pd.DataFrame({"Year": _w.index, "women1549_m": _w.values})], ignore_index=True)
    fig = bar_chart(wdf, x="Year", y="women1549_m", label="M")
    fig.update_traces(marker_color=SEX_COLORS["Female"])
    fig.update_layout(xaxis_title="Census Year", yaxis_title="Women aged 15–49 (Millions)", showlegend=False)
    chart_box(fig, f"Women of reproductive age (15–49): {y73['women1549_m']:.1f}M (1973) → {wdf['women1549_m'].iloc[-1]:.1f}M ({wdf['Year'].iloc[-1]})", note=WP)

with col10:
    cwr = run_query(f"""
        SELECT YEAR, GEOLEV1,
               1000.0 * SUM(CASE WHEN AGE <= 4 THEN PERWT ELSE 0 END)
                   / NULLIF(SUM(CASE WHEN SEX = 2 AND AGE BETWEEN 15 AND 49 THEN PERWT ELSE 0 END), 0) AS cwr
        FROM census {AGEW} GROUP BY YEAR, GEOLEV1
    """)
    cwr["Province"] = cwr["GEOLEV1"].map(PROVINCE_LABELS)
    cwr["Year"] = cwr["YEAR"].astype(str)
    _a = oage(flt, by="Province")
    _fw = pbs.off_composition("age5:", flt, sex="Female", by="Province")
    _k = _a[_a.cat == "00-04"].set_index(["Year", "Province"])["value"]
    _d = _fw[_fw.cat.isin(["15-19", "20-24", "25-29", "30-34", "35-39", "40-44", "45-49"])].groupby(["Year", "Province"])["value"].sum()
    cwr = pd.concat([cwr, (1000 * _k / _d).rename("cwr").reset_index()], ignore_index=True)
    fig = bar_chart(cwr, x="Province", y="cwr", color="Year", barmode="group", color_discrete_map=YEAR_COLORS, label="int")
    fig.update_layout(xaxis_title="", yaxis_title="Children 0–4 per 1,000 women")
    hi = cwr[cwr["Year"] == cwr["Year"].max()].sort_values("cwr").iloc[-1]
    chart_box(fig, district="Child–woman ratio by census year", title=f"Child–woman ratio (a fertility signal) was highest in {hi['Province']} ({hi['cwr']:.0f} in {hi['Year']})", note=WP)

warning_banner(
    "<b>1981 Age Note:</b> 14,377 rows in 1981 have <code>AGE = 999</code> (missing) and are excluded from all age-based calculations."
)


# ── The long view: IPUMS 1973–1998 + official PBS 2017 & 2023 ────────────────
from components.longview import long_view, first_last
from utils import pbs as _pbs
from utils.sql import rate as _rate, LIT10 as _LIT10, HHROW as _HHROW

section_header(6, "Age structure 1973 → 2023", "Sample estimates joined with the official 2017 and 2023 census tables")

_flt_all = get_filter_clauses(use_year=False)
_c1, _c2 = st.columns(2)
with _c1:
    long_view([
        {"name": "Under 15", "sql": _rate("AGE < 15", "AGE < 999"), "pbs": "age_u15"},
        {"name": "15–64", "sql": _rate("AGE BETWEEN 15 AND 64", "AGE < 999"), "pbs": "age_15_64"},
        {"name": "65+", "sql": _rate("AGE >= 65", "AGE < 999"), "pbs": "age_65p"},
    ], _flt_all, lambda d: (f"Children under 15: " + "{:.1f}%".format(first_last(d, "Under 15")[0]) + " in " + first_last(d, "Under 15")[2] + " → " + "{:.1f}%".format(first_last(d, "Under 15")[1]) + " in " + first_last(d, "Under 15")[3]) if first_last(d, "Under 15")[0] is not None else "Children under 15")
with _c2:
    long_view([
        {"name": "Sex ratio (men per 100 women)",
         "sql": "100.0 * SUM(CASE WHEN SEX = 1 THEN PERWT ELSE 0 END) / NULLIF(SUM(CASE WHEN SEX = 2 THEN PERWT ELSE 0 END), 0)",
         "pbs": _pbs.sex_ratio},
    ], _flt_all, lambda d: (f"Sex ratio: " + "{:.1f}".format(first_last(d, "Sex ratio (men per 100 women)")[0]) + " in " + first_last(d, "Sex ratio (men per 100 women)")[2] + " → " + "{:.1f}".format(first_last(d, "Sex ratio (men per 100 women)")[1]) + " in " + first_last(d, "Sex ratio (men per 100 women)")[3]) if first_last(d, "Sex ratio (men per 100 women)")[0] is not None else "Sex ratio", fmt="num", y_title="Men per 100 women",
       caveat="2017/2023 sex ratio excludes the transgender population counted separately by PBS.")
