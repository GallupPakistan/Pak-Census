"""03. Urban–Rural — how cities and villages differ, and how fast each grew."""

import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from components.topbar import render_topbar
from components.cards import kpi_card, warning_banner, year_filter_note, section_header
from utils.db import run_query
from utils.filters import get_filter_clauses
from utils.labels import PROVINCE_LABELS, URBAN_LABELS, MARST_LABELS
from utils.sql import rate, LIT10, MAR15, ADULT25, MATRIC_PLUS
from ui.theme import PROV_COLORS, URBAN_COLORS, MARST_COLORS
from charts.common import bar_chart, heatmap_chart, stacked_share_bar, chart_box, W_HOUSEHOLD, W_PERSON
from utils import pbs
WP = W_PERSON + pbs.PLUS

render_topbar(
    title="Urban–Rural Dynamics",
    subtitle="Urbanization by province, and how urban and rural Pakistan differ in growth, education, family and households",
)
year_filter_note("snapshot", "youth literacy and marital status by area")

flt = get_filter_clauses(use_year=False, use_urban=False)
flt_snap = get_filter_clauses(use_year=True, snapshot=True, use_urban=False)
snap_lbl = flt_snap["snap_label"]

kpi_df = run_query(f"""
    SELECT YEAR,
           {rate("URBAN = 2", "TRUE")} AS urban_pct,
           SUM(CASE WHEN URBAN = 2 THEN PERWT ELSE 0 END) / 1e6 AS urban_m,
           SUM(CASE WHEN URBAN = 1 THEN PERWT ELSE 0 END) / 1e6 AS rural_m
    FROM census {flt['where']} GROUP BY YEAR ORDER BY YEAR
""")
if kpi_df.empty:
    st.warning("No data matches the current sidebar filters.")
    st.stop()

y73 = kpi_df.iloc[0]
y98 = kpi_df.iloc[-1]
y81 = kpi_df[kpi_df["YEAR"] == 1981].iloc[0] if 1981 in kpi_df["YEAR"].values else y98
oflt = {**flt, "urban": "All"}  # this page ignores the Area filter
_ou = pbs.off_count("pop", oflt, by="Area")
_ou = (_ou.pivot(index="Year", columns="Area", values="value") if len(_ou) else pd.DataFrame()).reindex(columns=["Rural", "Urban"]).fillna(0.0)
_ou["urban_pct"] = 100 * _ou["Urban"] / (_ou["Urban"] + _ou["Rural"])
_ou["urban_pct"] = 100 * _ou["Urban"] / (_ou["Urban"] + _ou["Rural"]).replace(0, float("nan"))
o23 = _ou.loc["2023"] if "2023" in _ou.index else pd.Series({"Urban": float("nan"), "Rural": float("nan"), "urban_pct": float("nan")})
c1, c2, c3, c4, c5 = st.columns(5)
with c1:
    kpi_card("Urban Share (73→2023)", f"{y73['urban_pct']:.1f}% → {o23['urban_pct']:.1f}%", f"1998: {y98['urban_pct']:.1f}%")
with c2:
    kpi_card("Urban Pop (73→2023)", f"{y73['urban_m']:.1f}M → {o23['Urban']:.1f}M", f"1998: {y98['urban_m']:.1f}M")
with c3:
    kpi_card("Rural Pop (73→2023)", f"{y73['rural_m']:.1f}M → {o23['Rural']:.1f}M", f"1998: {y98['rural_m']:.1f}M")
with c4:
    kpi_card("2023 Rural Share", f"{100 - o23['urban_pct']:.1f}%", f"{o23['Rural']:.1f}M people (official)")
with c5:
    kpi_card("Urban Growth (73→2023)", f"+{100*(o23['Urban']-y73['urban_m'])/max(y73['urban_m'], 0.1):.0f}%", "1973 sample vs 2023 official")

st.markdown("<br>", unsafe_allow_html=True)

# ── Row 1: province slope + growth rate urban vs rural ────────────────────────
section_header(1, "Urbanization", "Which provinces urbanized fastest; urban vs rural growth")
col1, col2 = st.columns(2)
with col1:
    slope = run_query(f"""
        SELECT GEOLEV1,
               {rate("URBAN = 2", "YEAR = 1973")} AS u73,
               {rate("URBAN = 2", "YEAR = 1998")} AS u98
        FROM census {flt['where']} GROUP BY GEOLEV1
    """)
    slope["Province"] = slope["GEOLEV1"].map(PROVINCE_LABELS)
    _op = pbs.off_count("pop", oflt, by="Province", area="Urban").set_index(["Year", "Province"])["value"] / \
        pbs.off_count("pop", oflt, by="Province", area="Total").set_index(["Year", "Province"])["value"] * 100
    for _y in ("2017", "2023"):
        slope[f"u{_y[2:]}"] = slope["Province"].map(_op.xs(_y, level=0)) if _y in _op.index.get_level_values(0) else float("nan")
    fig = go.Figure()
    for _, r in slope.iterrows():
        ys = [r["u73"], r["u98"], r.get("u17"), r.get("u23")]
        fig.add_trace(go.Scatter(
            x=["1973", "1998", "2017", "2023"], y=ys, mode="lines+markers+text", name=r["Province"],
            text=[f"{v:.1f}%" if pd.notna(v) else "" for v in ys], textposition=["middle left", "top center", "top center", "middle right"],
            line=dict(color=PROV_COLORS.get(r["Province"], "#64748B"), width=3),
            marker=dict(size=9, symbol=["circle", "circle", "diamond", "diamond"]),
        ))
    fig.update_layout(xaxis_title="Census Year", xaxis_type="category", yaxis_title="Urban share (%)", height=380)
    slope["gain"] = slope["u23"].fillna(slope["u98"]) - slope["u73"]
    g = slope.sort_values("gain").iloc[-1]
    chart_box(fig, district="Urban share by census year (%)", title=f"{g['Province']} urbanized most (+{g['gain']:.1f} points, 1973 → 2023)", note=WP)

with col2:
    yrs = kpi_df.set_index("YEAR")
    rows = []
    for a, b in [(1973, 1981), (1981, 1998)]:
        if a in yrs.index and b in yrs.index:
            for area, col in [("Urban", "urban_m"), ("Rural", "rural_m")]:
                rows.append({"Period": f"{a}–{b}", "Area": area,
                             "Growth (% per year)": 100.0 * ((yrs.loc[b, col] / yrs.loc[a, col]) ** (1 / (b - a)) - 1)})
    if {"2017", "2023"} <= set(_ou.index):
        for area in ("Urban", "Rural"):
            rows.append({"Period": "2017–2023", "Area": area,
                         "Growth (% per year)": 100.0 * ((_ou.loc["2023", area] / _ou.loc["2017", area]) ** (1 / 6) - 1)})
    gr = pd.DataFrame(rows)
    if not gr.empty:
        fig = bar_chart(gr, x="Period", y="Growth (% per year)", color="Area", barmode="group",
                        color_discrete_map=URBAN_COLORS, label="pa")
        fig.update_layout(xaxis_title="", yaxis_title="Average annual growth (%)", legend_title_text="")
        pv = gr.pivot(index="Period", columns="Area", values="Growth (% per year)")
        allfaster = bool((pv["Urban"] > pv["Rural"]).all()) if {"Urban", "Rural"} <= set(pv.columns) else False
        t = "Cities grew faster than villages in every intercensal period" if allfaster else "Urban vs rural population growth by period"
        chart_box(fig, t, note=WP)
        st.caption("ℹ️ 2017–2023 uses official PBS counts for the same districts; urban boundaries are those of each census.")

# ── Row 2: literacy urban vs rural over time + urban share by age ─────────────
section_header(2, "Literacy and age", "The urban–rural literacy gap; which ages live in cities")
col3, col4 = st.columns(2)
with col3:
    lit = run_query(f"""
        SELECT YEAR, URBAN, {rate("LIT = 2", LIT10)} AS lit_rate
        FROM census {flt['where']} GROUP BY YEAR, URBAN ORDER BY YEAR, URBAN
    """)
    lit["Year"] = lit["YEAR"].astype(str)
    _ol = pbs.off_rate("lit10", oflt, by="Area").rename(columns={"value": "lit_rate"})
    _ol["URBAN"] = _ol["Area"].map({"Urban": 2, "Rural": 1})
    lit = pd.concat([lit, _ol], ignore_index=True).sort_values(["URBAN", "Year"])
    u = lit[lit["URBAN"] == 2]
    r = lit[lit["URBAN"] == 1]
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=u["Year"], y=u["lit_rate"], mode="lines+markers+text", name="Urban",
                             text=[f"{v:.1f}%" for v in u["lit_rate"]], textposition="top center",
                             line=dict(color=URBAN_COLORS["Urban"], width=3)))
    fig.add_trace(go.Scatter(x=r["Year"], y=r["lit_rate"], mode="lines+markers+text", name="Rural",
                             text=[f"{v:.1f}%" for v in r["lit_rate"]], textposition="bottom center",
                             fill="tonexty", fillcolor="rgba(11, 93, 59, 0.10)",
                             line=dict(color=URBAN_COLORS["Rural"], width=3)))
    fig.update_layout(xaxis_title="Census Year", xaxis_type="category", yaxis_title="Literacy rate, age 10+ (%)", height=380)
    gap = (u["lit_rate"].values - r["lit_rate"].values) if len(u) == len(r) else [float("nan")]
    chart_box(fig, f"Urban–rural literacy gap: {gap[0]:.0f} points in 1973, still {gap[-1]:.0f} points in {u['Year'].iloc[-1]} (shaded)", note=WP)

with col4:
    hm = run_query(f"""
        SELECT YEAR,
               CASE WHEN AGE < 15 THEN '0–14' WHEN AGE < 25 THEN '15–24' WHEN AGE < 45 THEN '25–44'
                    WHEN AGE < 65 THEN '45–64' ELSE '65+' END AS age_group,
               {rate("URBAN = 2", "TRUE")} AS urban_pct
        FROM census WHERE AGE < 999 {flt['and']} GROUP BY YEAR, age_group
    """)
    hm["Year"] = hm["YEAR"].astype(str)
    _hmap = {**{k: "0–14" for k in ("00-04", "05-09", "10-14")}, "15-19": "15–24", "20-24": "15–24",
             **{k: "25–44" for k in ("25-29", "30-34", "35-39", "40-44")},
             **{k: "45–64" for k in ("45-49", "50-54", "55-59", "60-64")}, **{k: "65+" for k in ("65-69", "70-74", "75+")}}
    _uu = pbs.off_composition("age5:", oflt, area="Urban", mapping=_hmap).set_index(["Year", "cat"])["value"]
    _rr = pbs.off_composition("age5:", oflt, area="Rural", mapping=_hmap).set_index(["Year", "cat"])["value"]
    hm = pd.concat([hm, (100 * _uu / (_uu + _rr)).rename("urban_pct").reset_index().rename(columns={"cat": "age_group"})], ignore_index=True)
    fig = heatmap_chart(hm, x="Year", y="age_group", z="urban_pct", text_fmt=".0f")
    fig.update_layout(xaxis_title="Census Year", yaxis_title="Age group", coloraxis_colorbar_title="Urban %")
    pk = hm[hm["Year"] == hm["Year"].max()].sort_values("urban_pct").iloc[-1]
    chart_box(fig, f"Adults aged {pk['age_group']} are the most urban age group ({pk['urban_pct']:.0f}% in {pk['Year']})", note=WP)

# ── Row 3: sex ratio + female literacy by province ────────────────────────────
section_header(3, "Men, women and young people", "Male surplus in cities; youth literacy by area and sex")
col5, col6 = st.columns(2)
with col5:
    sr = run_query(f"""
        SELECT YEAR, URBAN,
               100.0 * SUM(CASE WHEN SEX = 1 THEN PERWT ELSE 0 END) / NULLIF(SUM(CASE WHEN SEX = 2 THEN PERWT ELSE 0 END), 0) AS sex_ratio
        FROM census {flt['where']} GROUP BY YEAR, URBAN
    """)
    sr["Area"] = sr["URBAN"].map(URBAN_LABELS)
    sr["Year"] = sr["YEAR"].astype(str)
    _m = pbs.off_count("pop", oflt, by="Area", sex="Male").set_index(["Year", "Area"])["value"]
    _f = pbs.off_count("pop", oflt, by="Area", sex="Female").set_index(["Year", "Area"])["value"]
    sr = pd.concat([sr, (100 * _m / _f).rename("sex_ratio").reset_index()], ignore_index=True)
    fig = bar_chart(sr, x="Year", y="sex_ratio", color="Area", barmode="group", color_discrete_map=URBAN_COLORS, label="int")
    fig.add_hline(y=100, line_dash="dot", line_color="#94A3B8")
    fig.update_layout(xaxis_title="Census Year", yaxis_title="Males per 100 females", legend_title_text="")
    pv = sr.pivot(index="Year", columns="Area", values="sex_ratio")
    if {"Urban", "Rural"} <= set(pv.columns):
        last = pv.iloc[-1]
        t = f"Cities have a larger male surplus than villages ({last['Urban']:.0f} vs {last['Rural']:.0f} in {pv.index[-1]}), reflecting male migration to cities"
    else:
        t = "Sex ratio by area"
    chart_box(fig, t, note=WP)

with col6:
    yl = run_query(f"""
        SELECT URBAN, SEX, {rate("LIT = 2", "LIT IN (1, 2) AND AGE BETWEEN 15 AND 24")} AS lit
        FROM census {flt_snap['where']} GROUP BY URBAN, SEX
    """)
    yl["Area"] = yl["URBAN"].map(URBAN_LABELS)
    yl["Sex"] = yl["SEX"].map({1: "Male", 2: "Female"})
    fig = bar_chart(yl, x="Area", y="lit", color="Sex", barmode="group", label="pct0",
                    color_discrete_map={"Male": "#1F6F8B", "Female": "#E07A5F"})
    fig.update_layout(xaxis_title="", yaxis_title=f"Youth 15–24 literacy, {snap_lbl} (%)", legend_title_text="")
    rf = yl[(yl["Area"] == "Rural") & (yl["Sex"] == "Female")]["lit"]
    uf = yl[(yl["Area"] == "Urban") & (yl["Sex"] == "Female")]["lit"]
    t = f"Young women (15–24): {uf.iloc[0]:.0f}% literate in cities vs {rf.iloc[0]:.0f}% in villages ({snap_lbl})" if len(rf) and len(uf) else "Youth literacy by area and sex"
    chart_box(fig, t)

# ── Row 4: Matric+ over time + marital status by area ─────────────────────────
section_header(4, "Education and marriage", "Matric+ adults and marital status, cities vs villages")
col7, col8 = st.columns(2)
with col7:
    mt = run_query(f"""
        SELECT YEAR, URBAN, {rate(MATRIC_PLUS, ADULT25 + " AND EDUCPK > 0 AND EDUCPK < 999")} AS matric_pct
        FROM census {flt['where']} GROUP BY YEAR, URBAN
    """)
    mt["Area"] = mt["URBAN"].map(URBAN_LABELS)
    mt["Year"] = mt["YEAR"].astype(str)
    fig = bar_chart(mt, x="Year", y="matric_pct", color="Area", barmode="group", color_discrete_map=URBAN_COLORS, label="pct")
    fig.update_layout(xaxis_title="Census Year", yaxis_title="Adults 25+ with Matric or higher (%)", legend_title_text="")
    last = mt[mt["YEAR"] == mt["YEAR"].max()].set_index("Area")["matric_pct"]
    chart_box(fig, f"Urban adults were ~{last.get('Urban', 0) / max(last.get('Rural', 1), 0.1):.0f}× as likely to have Matric+ as rural adults")
    st.caption("ℹ️ PBS does not publish Matric+ for adults 25+ in 2017/2023 in a comparable form, so this chart stays on the sample years.")

with col8:
    mar = run_query(f"""
        SELECT URBAN, MARST, SUM(PERWT) AS pop FROM census WHERE {MAR15} {flt_snap['and']} GROUP BY URBAN, MARST
    """)
    mar["Area"] = mar["URBAN"].map(URBAN_LABELS)
    mar["Status"] = mar["MARST"].map(MARST_LABELS)
    fig = stacked_share_bar(mar, cat="Area", group="Status", value="pop", order=list(MARST_LABELS.values()),
                            color_discrete_map=MARST_COLORS, height=300)
    fig.update_layout(xaxis_title="Share of population 15+ (%)", yaxis_title="")
    nm = mar[mar["MARST"] == 1].set_index("Area")["pop"] / mar.groupby("Area")["pop"].sum() * 100
    chart_box(fig, f"More adults stayed unmarried in cities ({nm.get('Urban', 0):.0f}%) than in villages ({nm.get('Rural', 0):.0f}%), {snap_lbl}")

# ── Row 5: urban population by province + household size ──────────────────────
section_header(5, "Urban population and households", "Urban population by province; household size by area")
col9, col10 = st.columns(2)
with col9:
    up = run_query(f"""
        SELECT YEAR, GEOLEV1, SUM(PERWT) / 1e6 AS urban_m FROM census
        WHERE URBAN = 2 {flt['and']} GROUP BY YEAR, GEOLEV1
    """)
    up["Province"] = up["GEOLEV1"].map(PROVINCE_LABELS)
    up["Year"] = up["YEAR"].astype(str)
    up = pd.concat([up, pbs.off_count("pop", oflt, by="Province", area="Urban").rename(columns={"value": "urban_m"})], ignore_index=True)
    fig = bar_chart(up, x="Year", y="urban_m", color="Province", barmode="stack", color_discrete_map=PROV_COLORS, label="M")
    fig.update_layout(xaxis_title="Census Year", yaxis_title="Urban population (Millions)", legend_title_text="")
    tops = up[up["Year"] == up["Year"].max()].sort_values("urban_m").iloc[-1]
    chart_box(fig, district="Urban population by census year", title=f"{tops['Province']} holds the largest urban population ({tops['urban_m']:.1f}M in {tops['Year']})", note=WP)

with col10:
    hs = run_query(f"""
        SELECT YEAR, URBAN,
               SUM(PERWT) / NULLIF(SUM(CASE WHEN PERNUM = 1 THEN HHWT ELSE 0 END), 0) AS hh_size
        FROM census WHERE YEAR IN (1973, 1998) AND HHWT > 0 {flt['and']} GROUP BY YEAR, URBAN
    """)
    hs["Area"] = hs["URBAN"].map(URBAN_LABELS)
    hs["Year"] = hs["YEAR"].astype(str)
    _p = pbs.off_count("pop", oflt, by="Area", scale=1).set_index(["Year", "Area"])["value"]
    _h = pbs.off_count("households", oflt, by="Area", scale=1).set_index(["Year", "Area"])["value"]
    hs = pd.concat([hs, (_p / _h).rename("hh_size").reset_index()], ignore_index=True)
    fig = bar_chart(hs, x="Year", y="hh_size", color="Area", barmode="group", color_discrete_map=URBAN_COLORS, label="num")
    fig.update_layout(xaxis_title="Census Year (1981 has no household data)", yaxis_title="Persons per household", legend_title_text="")
    pv = hs.pivot(index="Year", columns="Area", values="hh_size")
    if {"Urban", "Rural"} <= set(pv.columns) and len(pv) >= 1:
        t = f"Urban homes averaged {pv['Urban'].iloc[-1]:.1f} people vs {pv['Rural'].iloc[-1]:.1f} rural in {pv.index[-1]}"
    else:
        t = "Mean household size by area"
    chart_box(fig, t, note=W_HOUSEHOLD + pbs.PLUS)

warning_banner(
    "<b>1973 Urban Oversample Note:</b> In 1973, urban areas were oversampled (~50% of raw sample rows). "
    "All figures above are weighted (PERWT / HHWT), giving the true urban share of <b>27.6%</b> in 1973. "
    "This page ignores the sidebar 'Area' filter because it compares urban and rural directly."
)


# ── The long view: IPUMS 1973–1998 + official PBS 2017 & 2023 ────────────────
from components.longview import long_view, first_last
from utils import pbs as _pbs
from utils.sql import rate as _rate, LIT10 as _LIT10, HHROW as _HHROW

section_header(6, "Cities and villages 1973 → 2023", "Sample estimates joined with the official 2017 and 2023 census tables")

_flt_all = get_filter_clauses(use_year=False, use_urban=False)
_c1, _c2 = st.columns(2)
with _c1:
    long_view([
        {"name": "Urban share", "sql": _rate("URBAN = 2", "1 = 1"), "pbs": _pbs.urban_share},
    ], _flt_all, lambda d: (f"Urban share: " + "{:.1f}%".format(first_last(d, "Urban share")[0]) + " in " + first_last(d, "Urban share")[2] + " → " + "{:.1f}%".format(first_last(d, "Urban share")[1]) + " in " + first_last(d, "Urban share")[3]) if first_last(d, "Urban share")[0] is not None else "Urban share", caveat="Urban = PBS urban areas (municipal limits) in every census; city growth outside old limits is counted as rural.")
with _c2:
    long_view([
        {"name": "Urban literacy", "sql": _rate("LIT = 2", _LIT10 + " AND URBAN = 2"), "pbs": "lit10", "area": "Urban"},
        {"name": "Rural literacy", "sql": _rate("LIT = 2", _LIT10 + " AND URBAN = 1"), "pbs": "lit10", "area": "Rural"},
    ], _flt_all, lambda d: (f"Rural literacy (10+): " + "{:.1f}%".format(first_last(d, "Rural literacy")[0]) + " in " + first_last(d, "Rural literacy")[2] + " → " + "{:.1f}%".format(first_last(d, "Rural literacy")[1]) + " in " + first_last(d, "Rural literacy")[3]) if first_last(d, "Rural literacy")[0] is not None else "Rural literacy (10+)", colors={"Urban literacy": "#0B5D3B", "Rural literacy": "#8A94A6"})
