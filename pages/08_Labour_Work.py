"""08. Labour & Work — 1973 Snapshot (the only census with work variables)."""

import streamlit as st
import pandas as pd
import plotly.express as px
from components.topbar import render_topbar
from components.cards import kpi_card, caveat_banner, year_filter_note, section_header
from utils.db import run_query
from utils.filters import get_filter_clauses
from utils.labels import SEX_LABELS, EMPSTAT_LABELS, CLASSWK_LABELS, OCCISCO_LABELS, INDGEN_LABELS, PROVINCE_LABELS, URBAN_LABELS
from utils.sql import rate
from ui.theme import SEX_COLORS, URBAN_COLORS
from charts.common import bar_chart, line_chart, stacked_share_bar, chart_box, W_PERSON
from utils import pbs
WP = W_PERSON + " · 2017: official PBS census Table 16 (usual activity, same territory)"

render_topbar(
    title="Labour & Work (1973)",
    subtitle="1973 sample (participation, employment, occupations, industries, hours) with official 2017 usual-activity figures",
)
year_filter_note("fixed", "work questions are in the 1973 sample only; where PBS published a comparable 2017 figure it is shown next to 1973.")
caveat_banner("<b>1973 sample + 2017 official:</b> Employment, occupation, industry and hours are in the 1973 sample only. 2017 adds the official census usual-activity table (working, seeking work, student, housekeeping), shown alongside 1973 where comparable.")

flt = get_filter_clauses(allowed_years=[1973], use_year=False)
B = f"WHERE YEAR = 1973 {flt['and']}"
LF = "LABFORCE IN (1, 2)"
EMP = "EMPSTAT IN (1, 2)"

kpi_df = run_query(f"""
    SELECT {rate("LABFORCE = 2", LF + " AND SEX = 1")} AS lfpr_m,
           {rate("LABFORCE = 2", LF + " AND SEX = 2")} AS lfpr_f,
           {rate("EMPSTAT = 2", EMP)} AS unemp_pct,
           SUM(CASE WHEN HRSWORK1 < 999 THEN HRSWORK1 * PERWT ELSE 0 END) / NULLIF(SUM(CASE WHEN HRSWORK1 < 999 THEN PERWT ELSE 0 END), 0) AS mean_hrs,
           {rate("INDGEN = 10", "INDGEN > 0 AND INDGEN < 998")} AS agri_pct
    FROM census {B}
""")
if kpi_df.empty or pd.isna(kpi_df.iloc[0]["lfpr_m"]):
    st.warning("No data matches the current sidebar filters.")
    st.stop()
k = kpi_df.iloc[0]
OF = {"provinces": flt["provinces"], "urban": flt["urban"]}
GRP = {"10-14": "10–14", "15-19": "15–19", "20-24": "20–24", "25-29": "25–34", "30-34": "25–34", "35-39": "35–44",
       "40-44": "35–44", "45-49": "45–54", "50-54": "45–54", "55-59": "55–64", "60-64": "55–64", "65-69": "65+",
       "70-74": "65+", "75+": "65+"}


def act17(by=None, sex="All", grp=None, min_age15=False):
    """2017 usual activity counts: [by], [group], working, seeking, total."""
    c = pbs.off_composition("actage:", OF, sex=sex, by=by, years=(2017,))
    if c.empty:
        return c
    c[["age", "act"]] = c["cat"].str.split(":", expand=True)
    if min_age15:
        c = c[c["age"] != "10-14"]
    keys = ([by] if by else []) + (["group"] if grp else [])
    if grp:
        c["group"] = c["age"].map(grp)
    w = c[c.act == "working"].groupby(keys or (lambda _: 0))["value"].sum()
    sk = c[c.act == "seeking"].groupby(keys or (lambda _: 0))["value"].sum()
    t = c.groupby(keys or (lambda _: 0))["value"].sum()
    out = pd.DataFrame({"working": w, "seeking": sk, "total": t}).reset_index()
    out["lfpr"] = 100 * (out["working"] + out["seeking"]) / out["total"]
    out["unemp"] = 100 * out["seeking"] / (out["working"] + out["seeking"])
    return out


_m17 = act17(sex="Male", min_age15=True)
_f17 = act17(sex="Female", min_age15=True)
_a17 = act17()
o = lambda d_, c_: float(d_[c_].iloc[0]) if len(d_) else float("nan")

c1, c2, c3, c4, c5 = st.columns(5)
with c1:
    kpi_card("Male LFPR (15+, 73→2017)", f"{k['lfpr_m']:.1f}% → {o(_m17, 'lfpr'):.1f}%", "In labour force · 2017 official")
with c2:
    kpi_card("Female LFPR (15+, 73→2017)", f"{k['lfpr_f']:.1f}% → {o(_f17, 'lfpr'):.1f}%", "In labour force · 2017 official")
with c3:
    kpi_card("Unemployment (73→2017)", f"{k['unemp_pct']:.1f}% → {o(_a17, 'unemp'):.1f}%", "Of labour force aged 10+")
with c4:
    kpi_card("Mean Weekly Hours", f"{k['mean_hrs']:.1f} hrs", "Workers reporting hours")
with c5:
    kpi_card("Agriculture Share", f"{k['agri_pct']:.1f}%", "Of workers with known industry")

st.markdown("<br>", unsafe_allow_html=True)

# ── Row 1: employment status by sex + class of worker by sex ─────────────────
section_header(1, "Who works", "Employment status and type of work, men vs women")
col1, col2 = st.columns(2)
with col1:
    emp = run_query(f"SELECT SEX, EMPSTAT, SUM(PERWT) AS pop FROM census {B} AND EMPSTAT IN (1, 2, 3) GROUP BY SEX, EMPSTAT")
    emp["Sex"] = emp["SEX"].map(SEX_LABELS) + " 1973"
    emp["Status"] = emp["EMPSTAT"].map(EMPSTAT_LABELS)
    _rows = []
    for sx in ("Male", "Female"):
        r = act17(sex=sx)
        if len(r):
            r = r.iloc[0]
            _rows += [{"Sex": f"{sx} 2017", "Status": "Employed", "pop": r["working"]},
                      {"Sex": f"{sx} 2017", "Status": "Unemployed", "pop": r["seeking"]},
                      {"Sex": f"{sx} 2017", "Status": "Inactive", "pop": r["total"] - r["working"] - r["seeking"]}]
    emp = pd.concat([emp, pd.DataFrame(_rows)], ignore_index=True)
    fig = stacked_share_bar(emp, cat="Sex", group="Status", value="pop", order=["Employed", "Unemployed", "Inactive"],
                            color_discrete_map={"Employed": "#0B5D3B", "Unemployed": "#E07A5F", "Inactive": "#CBD5E1"}, height=360)
    fig.update_layout(xaxis_title="Share of population aged 10+ (%)", yaxis_title="")
    chart_box(fig, f"Female labour force participation stayed far below male: {k['lfpr_f']:.1f}% vs {k['lfpr_m']:.1f}% (1973), "
                   f"{o(_f17, 'lfpr'):.1f}% vs {o(_m17, 'lfpr'):.1f}% (2017)", note=WP)

with col2:
    cls = run_query(f"SELECT SEX, CLASSWK, SUM(PERWT) AS pop FROM census {B} AND CLASSWK IN (1, 2, 3) GROUP BY SEX, CLASSWK")
    cls["Sex"] = cls["SEX"].map(SEX_LABELS)
    cls["Class"] = cls["CLASSWK"].map(CLASSWK_LABELS)
    fig = stacked_share_bar(cls, cat="Sex", group="Class", value="pop", order=["Self-Employed", "Wage / Salaried", "Unpaid Family"],
                            color_discrete_map={"Self-Employed": "#0B5D3B", "Wage / Salaried": "#5FA8D3", "Unpaid Family": "#F2A03D"}, height=300)
    fig.update_layout(xaxis_title="Share of workers (%)", yaxis_title="")
    se = cls.groupby("Class")["pop"].sum()
    se_pct = 100.0 * (se.get("Self-Employed", 0) + se.get("Unpaid Family", 0)) / max(se.sum(), 1)
    chart_box(fig, f"{se_pct:.0f}% of workers were self-employed or unpaid family helpers")

# ── Row 2: occupations + industry treemap ────────────────────────────────────
section_header(2, "Occupations and industries", "What people did for a living in 1973")
col3, col4 = st.columns(2)
with col3:
    occ = run_query(f"SELECT OCCISCO, SUM(PERWT) / 1e6 AS pop_m FROM census {B} AND OCCISCO BETWEEN 1 AND 11 GROUP BY OCCISCO")
    occ["Occupation"] = occ["OCCISCO"].map(OCCISCO_LABELS)
    occ = occ.sort_values("pop_m")
    fig = bar_chart(occ, x="pop_m", y="Occupation", orientation="h", height=420, label="M2")
    fig.update_traces(marker_color="#0B5D3B")
    fig.update_layout(xaxis_title="Workers (Millions)", yaxis_title="", showlegend=False)
    chart_box(fig, f"{occ.iloc[-1]['Occupation']} was the largest occupation ({occ.iloc[-1]['pop_m']:.1f}M workers)")

with col4:
    ind = run_query(f"SELECT INDGEN, SUM(PERWT) / 1e6 AS pop_m FROM census {B} AND INDGEN > 0 AND INDGEN < 998 GROUP BY INDGEN")
    ind["Industry"] = ind["INDGEN"].map(INDGEN_LABELS).fillna("Other")
    fig = px.treemap(ind, path=["Industry"], values="pop_m", color="pop_m", color_continuous_scale="Greens", height=420)
    fig.update_traces(texttemplate="<b>%{label}</b><br>%{value:.2f}M · %{percentRoot:.0%}")
    fig.update_layout(coloraxis_showscale=False)
    chart_box(fig, f"Agriculture employed {k['agri_pct']:.1f}% of workers in 1973")

# ── Row 3: LFPR by age & sex + LFPR by province & sex ────────────────────────
section_header(3, "Labour force participation", "By age and by province, men vs women")
col5, col6 = st.columns(2)
with col5:
    la = run_query(f"""
        SELECT SEX,
               CASE WHEN AGE < 20 THEN '15–19' WHEN AGE < 25 THEN '20–24' WHEN AGE < 35 THEN '25–34'
                    WHEN AGE < 45 THEN '35–44' WHEN AGE < 55 THEN '45–54' WHEN AGE < 65 THEN '55–64' ELSE '65+' END AS age_group,
               {rate("LABFORCE = 2", LF)} AS lfpr
        FROM census {B} AND AGE >= 15 AND AGE < 999 GROUP BY SEX, age_group ORDER BY age_group
    """)
    la["Sex"] = la["SEX"].map(SEX_LABELS) + " 1973"
    for sx in ("Male", "Female"):
        r = act17(sex=sx, grp=GRP, min_age15=True).rename(columns={"group": "age_group"})
        if r.empty or "lfpr" not in r:
            continue
        la = pd.concat([la, r.assign(Sex=f"{sx} 2017")[["Sex", "age_group", "lfpr"]]], ignore_index=True)
    fig = line_chart(la.sort_values(["Sex", "age_group"]), x="age_group", y="lfpr", color="Sex",
                     color_discrete_map={"Male 1973": "#1F6F8B", "Female 1973": "#E07A5F", "Male 2017": "#93C5D8", "Female 2017": "#F4B9A8"},
                     label="pct0")
    fig.update_traces(selector=lambda t: "2017" in t.name, line_dash="dash")
    fig.update_layout(xaxis_title="Age group", yaxis_title="In labour force (%)", yaxis_range=[0, 110])
    pk = la[la["Sex"] == "Male 1973"].sort_values("lfpr").iloc[-1]
    chart_box(fig, f"Male participation peaked at {pk['lfpr']:.0f}% (age {pk['age_group']}, 1973); female stayed low at every age in 1973 and 2017", note=WP)

with col6:
    lp = run_query(f"SELECT GEOLEV1, SEX, {rate('LABFORCE = 2', LF)} AS lfpr FROM census {B} GROUP BY GEOLEV1, SEX")
    lp["Province"] = lp["GEOLEV1"].map(PROVINCE_LABELS)
    lp["Sex"] = lp["SEX"].map(SEX_LABELS) + " 1973"
    for sx in ("Male", "Female"):
        r = act17(by="Province", sex=sx, min_age15=True)
        if r.empty or "lfpr" not in r:
            continue
        lp = pd.concat([lp, r.assign(Sex=f"{sx} 2017")[["Province", "Sex", "lfpr"]]], ignore_index=True)
    fig = bar_chart(lp, x="Province", y="lfpr", color="Sex", barmode="group", label="pct0",
                    color_discrete_map={"Male 1973": "#1F6F8B", "Female 1973": "#E07A5F", "Male 2017": "#93C5D8", "Female 2017": "#F4B9A8"})
    fig.update_layout(xaxis_title="", yaxis_title="Labour force participation, 15+ (%)", legend_title_text="")
    fl = lp[lp["Sex"] == "Female 2017"].sort_values("lfpr")
    if fl.empty:
        fl = lp[lp["Sex"] == "Female 1973"].sort_values("lfpr")
    chart_box(fig, district="Female labour force participation (%)", title=f"Female participation ranged from {fl.iloc[0]['lfpr']:.1f}% ({fl.iloc[0]['Province']}) to {fl.iloc[-1]['lfpr']:.1f}% ({fl.iloc[-1]['Province']}) in {fl.iloc[0]['Sex'][-4:]}", note=WP)

# ── Row 4: unemployment by age + hours worked by sex ─────────────────────────
section_header(4, "Unemployment and hours", "Who was unemployed; how long people worked")
col7, col8 = st.columns(2)
with col7:
    ua = run_query(f"""
        SELECT CASE WHEN AGE < 15 THEN '10–14' WHEN AGE < 20 THEN '15–19' WHEN AGE < 25 THEN '20–24'
                    WHEN AGE < 35 THEN '25–34' WHEN AGE < 50 THEN '35–49' ELSE '50+' END AS age_group,
               {rate("EMPSTAT = 2", EMP)} AS unemp
        FROM census {B} AND AGE >= 10 AND AGE < 999 GROUP BY age_group ORDER BY age_group
    """)
    ua["Year"] = "1973"
    _ug = {**{k_: v_ for k_, v_ in GRP.items()}, "35-39": "35–49", "40-44": "35–49", "45-49": "35–49", "50-54": "50+",
           "55-59": "50+", "60-64": "50+", "65-69": "50+", "70-74": "50+", "75+": "50+"}
    _u17 = act17(grp=_ug).rename(columns={"group": "age_group"}).assign(Year="2017")
    if "unemp" in _u17:
        ua = pd.concat([ua, _u17[["age_group", "unemp", "Year"]]], ignore_index=True)
    fig = bar_chart(ua, x="age_group", y="unemp", color="Year", barmode="group", color_discrete_map={"1973": "#E07A5F", "2017": "#E0A526"}, label="pct")
    fig.update_xaxes(categoryorder="array", categoryarray=["10–14", "15–19", "20–24", "25–34", "35–49", "50+"])
    fig.update_layout(xaxis_title="Age group", yaxis_title="Unemployment rate (%)", legend_title_text="")
    _hi = ua[ua.Year == ua.Year.max()].dropna(subset=["unemp"]).sort_values("unemp")
    if len(_hi):
        hi = _hi.iloc[-1]
        chart_box(fig, f"Unemployment is highest among young people aged {hi['age_group']} ({hi['unemp']:.1f}% in {hi['Year']})", note=WP)
    else:
        chart_box(fig, "Unemployment by age", note=WP)
    st.caption("ℹ️ 2017 'seeking work' ÷ (working + seeking work), from the census usual-activity question.")

with col8:
    hrs = run_query(f"""
        SELECT SEX,
               CASE WHEN HRSWORK1 < 35 THEN 'Under 35 hrs' WHEN HRSWORK1 <= 48 THEN '35–48 hrs'
                    WHEN HRSWORK1 <= 60 THEN '49–60 hrs' ELSE 'Over 60 hrs' END AS band,
               SUM(PERWT) AS pop
        FROM census {B} AND HRSWORK1 BETWEEN 1 AND 998 GROUP BY SEX, band
    """)
    hrs["Sex"] = hrs["SEX"].map(SEX_LABELS)
    order = ["Under 35 hrs", "35–48 hrs", "49–60 hrs", "Over 60 hrs"]
    fig = stacked_share_bar(hrs, cat="Sex", group="band", value="pop", order=order,
                            color_discrete_map=dict(zip(order, ["#A7F3D0", "#34D399", "#0B5D3B", "#F2A03D"])), height=300)
    fig.update_layout(xaxis_title="Share of workers (%)", yaxis_title="")
    long_m = hrs[(hrs["Sex"] == "Male") & (hrs["band"].isin(order[2:]))]["pop"].sum() / max(hrs[hrs["Sex"] == "Male"]["pop"].sum(), 1) * 100
    chart_box(fig, f"{long_m:.0f}% of male workers put in more than 48 hours a week")

# ── Row 5: industry mix by area + women's share by occupation ────────────────
section_header(5, "Sectors and women at work", "Sector mix in cities vs villages; women's share by occupation")
col9, col10 = st.columns(2)
with col9:
    im = run_query(f"""
        SELECT URBAN,
               CASE WHEN INDGEN = 10 THEN 'Agriculture' WHEN INDGEN IN (20, 30, 40, 50) THEN 'Industry & Construction'
                    WHEN INDGEN IN (60, 70, 80) THEN 'Trade, Transport & Hotels' ELSE 'Services' END AS sector,
               SUM(PERWT) AS pop
        FROM census {B} AND INDGEN > 0 AND INDGEN < 998 GROUP BY URBAN, sector
    """)
    im["Area"] = im["URBAN"].map(URBAN_LABELS)
    order = ["Agriculture", "Industry & Construction", "Trade, Transport & Hotels", "Services"]
    fig = stacked_share_bar(im, cat="Area", group="sector", value="pop", order=order,
                            color_discrete_map=dict(zip(order, ["#B45309", "#5FA8D3", "#F2A03D", "#0B5D3B"])), height=300)
    fig.update_layout(xaxis_title="Share of workers (%)", yaxis_title="")
    ag = im[im["sector"] == "Agriculture"].groupby("Area")["pop"].sum() / im.groupby("Area")["pop"].sum() * 100
    chart_box(fig, f"Agriculture employed {ag.get('Rural', 0):.0f}% of rural workers but only {ag.get('Urban', 0):.0f}% of urban workers")

with col10:
    os_ = run_query(f"""
        SELECT OCCISCO, SUM(PERWT) / 1e6 AS total_m, {rate("SEX = 2", "TRUE")} AS female_pct
        FROM census {B} AND OCCISCO BETWEEN 1 AND 11 GROUP BY OCCISCO
    """)
    os_["Occupation"] = os_["OCCISCO"].map(OCCISCO_LABELS)
    os_ = os_.sort_values("female_pct")
    fig = bar_chart(os_, x="female_pct", y="Occupation", orientation="h", label="pct", height=420)
    fig.update_traces(marker_color=SEX_COLORS["Female"])
    fig.update_layout(xaxis_title="Women as share of workers (%)", yaxis_title="", showlegend=False)
    chart_box(fig, f"Women were most represented among {os_.iloc[-1]['Occupation'].lower()} ({os_.iloc[-1]['female_pct']:.0f}% of workers)")

# ── Row 6: literacy of workers by occupation ─────────────────────────────────
section_header(6, "Skills", "Literacy of workers by occupation")
ol = run_query(f"""
    SELECT OCCISCO, {rate("LIT = 2", "LIT IN (1, 2)")} AS lit FROM census {B} AND OCCISCO BETWEEN 1 AND 11 GROUP BY OCCISCO
""")
ol["Occupation"] = ol["OCCISCO"].map(OCCISCO_LABELS)
ol = ol.sort_values("lit")
fig = bar_chart(ol, x="lit", y="Occupation", orientation="h", label="pct0", height=400)
fig.update_traces(marker_color="#5FA8D3")
fig.update_layout(xaxis_title="Literate workers (%)", yaxis_title="", showlegend=False)
chart_box(fig, f"Literacy ranged from {ol.iloc[0]['lit']:.0f}% among {ol.iloc[0]['Occupation'].lower()} to {ol.iloc[-1]['lit']:.0f}% among {ol.iloc[-1]['Occupation'].lower()}")

st.caption("LFPR uses the 1973 labour-force universe (age 15+); employment status and unemployment use age 10+. "
           "Industry and occupation exclude unknown/not-in-universe codes.")


# ── The long view: IPUMS 1973–1998 + official PBS 2017 & 2023 ────────────────
from components.longview import long_view, first_last
from utils import pbs as _pbs
from utils.sql import rate as _rate, LIT10 as _LIT10, HHROW as _HHROW

section_header(7, "Work 1973 → 2017", "1973 sample estimate joined with the official 2017 census table")

_flt_all = get_filter_clauses(use_year=False)
_E10 = "AGE >= 10 AND AGE < 999 AND EMPSTAT IN (1, 2, 3)"
_c1, _c2 = st.columns(2)
with _c1:
    long_view([
        {"name": "Men working", "sql": _rate("EMPSTAT = 1", _E10 + " AND SEX = 1"), "pbs": "act_working", "sex": "Male"},
        {"name": "Women working", "sql": _rate("EMPSTAT = 1", _E10 + " AND SEX = 2"), "pbs": "act_working", "sex": "Female"},
    ], _flt_all, lambda d: (f"Women reported as working (10+): " + "{:.1f}%".format(first_last(d, "Women working")[0]) + " in " + first_last(d, "Women working")[2] + " → " + "{:.1f}%".format(first_last(d, "Women working")[1]) + " in " + first_last(d, "Women working")[3]) if first_last(d, "Women working")[0] is not None else "Women reported as working (10+)", colors={"Men working": "#1F6F8B", "Women working": "#E07A5F"},
       caveat="Census 'usual activity' undercounts women's work; the 2023 employment table is not yet in this dataset.")
with _c2:
    _provs = _pbs.map_provinces(_flt_all["provinces"])
    _area = _pbs.to_area(_flt_all["urban"])
    _rows = []
    for _ind, _lab in [("act_working", "Working"), ("act_seeking", "Seeking work"), ("act_student", "Student"),
                       ("act_housekeeping", "Housekeeping"), ("act_other", "Other")]:
        for _sx in ("Male", "Female"):
            _v = _pbs.value(_ind, 2017, provinces=_provs, area=_area, sex=_sx, comparable=True)
            if _v is not None:
                _rows.append({"Activity": _lab, "Sex": _sx, "share_pct": _v})
    _ad = pd.DataFrame(_rows, columns=["Activity", "Sex", "share_pct"])
    fig = bar_chart(_ad, x="share_pct", y="Activity", color="Sex", barmode="group", orientation="h",
                    color_discrete_map=SEX_COLORS, label="pct", height=400)
    fig.update_xaxes(title="% of population aged 10+ (2017)")
    fig.update_yaxes(title="")
    _hk = _ad[(_ad.Activity == "Housekeeping") & (_ad.Sex == "Female")]["share_pct"]
    chart_box(fig, (f"2017: {_hk.iloc[0]:.0f}% of women 10+ reported housekeeping as their usual activity" if len(_hk)
                    else "Usual activity, age 10+, 2017"), note=_pbs.NOTE)
