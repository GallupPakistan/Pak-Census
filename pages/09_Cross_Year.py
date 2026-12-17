"""09. Cross-Year Comparison — how much changed between censuses (growth, gains, shifts)."""
import streamlit as st
import pandas as pd
from components.topbar import render_topbar
from components.cards import warning_banner, year_filter_note, section_header
from utils.db import run_query
from utils.filters import get_filter_clauses
from utils.labels import PROVINCE_LABELS, SEX_LABELS
from utils.sql import rate, LIT10, MAR15, ADULT25, MATRIC_PLUS, BAND_SQL, BAND_ORDER, AGE_GROUP_SQL, AGE_GROUP_ORDER
from ui.theme import PROV_COLORS, SEX_COLORS, URBAN_COLORS
from charts.common import bar_chart, line_chart, chart_box, W_PERSON
from utils import pbs
WP = W_PERSON + pbs.PLUS
MID = {"00-04": 2, "05-09": 7, "10-14": 12, "15-19": 17, "20-24": 22, "25-29": 27, "30-34": 32, "35-39": 37, "40-44": 42,
       "45-49": 47, "50-54": 52, "55-59": 57, "60-64": 62, "65-69": 67, "70-74": 72, "75+": 80}
render_topbar(
    title="Cross-Year Comparison (1973–2023)",
    subtitle="Indicator scorecard and the size of change between censuses: 1973, 1981, 1998 (sample) and 2017, 2023 (official PBS)",
)
from utils import districts as _dsel
if st.session_state.get("_pbs_tehsil"):
    st.info(f"This page compares censuses from 1973 to 2023, so it uses the whole district, not tehsil "
            f"{st.session_state['_pbs_tehsil']} (tehsil figures exist for 2023 only).")
    st.session_state["_pbs_tehsil"] = None
_ds = _dsel.selected() if st.session_state.get("_district_active", True) else None
if _ds and not {1973, 1998} <= set(_ds["years"]):
    st.info(f"This page measures every change from 1973 through 1998 to 2023. **{_ds['district']}** has sample data only for "
            f"{', '.join(str(y) for y in _ds['years'])}, so it cannot be shown here. Open the **District Trends** page for "
            "this district, or pick a district that existed in both 1973 and 1998.")
    st.stop()
year_filter_note("ignored", "this page measures change between censuses, so it always uses every census year (1973–2023).")
flt = get_filter_clauses(use_year=False)
kpi_df = run_query(f"""
    SELECT YEAR,
           SUM(PERWT) / 1e6 AS pop_m,
           {rate("URBAN = 2", "TRUE")} AS urban_pct,
           {rate("LIT = 2", LIT10)} AS lit_pct,
           100.0 * SUM(CASE WHEN SEX = 1 THEN PERWT ELSE 0 END) / NULLIF(SUM(CASE WHEN SEX = 2 THEN PERWT ELSE 0 END), 0) AS sex_ratio,
           SUM(CASE WHEN AGE < 999 THEN AGE * PERWT ELSE 0 END) / NULLIF(SUM(CASE WHEN AGE < 999 THEN PERWT ELSE 0 END), 0) AS mean_age
    FROM census {flt['where']} GROUP BY YEAR ORDER BY YEAR
""")
if kpi_df.empty:
    st.warning("No data matches the current sidebar filters.")
    st.stop()
def _first(df, col="value"):
    return df[col].iloc[0] if len(df) else float("nan")


_orows = []
for _y in ("2017", "2023"):
    _a = pbs.off_composition("age5:", flt, years=(int(_y),))
    _ma = (_a["value"] * _a["cat"].map(MID)).sum() / _a["value"].sum() if len(_a) else float("nan")
    _orows.append({"YEAR": int(_y),
                   "pop_m": pbs.off_count("pop", flt, years=(int(_y),))["value"].sum(),
                   "urban_pct": _first(pbs.off_basic("urban_pct", flt, years=(int(_y),))),
                   "lit_pct": _first(pbs.off_rate("lit10", flt, years=(int(_y),))),
                   "sex_ratio": _first(pbs.off_basic("sex_ratio", flt, years=(int(_y),))),
                   "mean_age": _ma})
kpi_df = pd.concat([kpi_df, pd.DataFrame(_orows)], ignore_index=True)
def _yr(y):
    r = kpi_df[kpi_df["YEAR"] == y]
    return r.iloc[0] if len(r) else pd.Series(float("nan"), index=kpi_df.columns)


y73 = _yr(1973)
y23 = _yr(2023)
y17 = _yr(2017)
y81 = _yr(1981)
y98 = _yr(1998)
st.subheader("Indicator Scorecard (1973 → 2023)")
rows = [
    ("Population (Millions)", "pop_m", 1, lambda a, b: f"+{100*(b-a)/max(a, 0.1):.0f}%"),
    ("Urban Share (%)", "urban_pct", 1, lambda a, b: f"{b-a:+.1f} pts"),
    ("Literacy rate, age 10+ (%)", "lit_pct", 1, lambda a, b: f"{b-a:+.1f} pts"),
    ("Sex Ratio (M / 100 F)", "sex_ratio", 0, lambda a, b: f"{b-a:+.0f}"),
    ("Mean Age (Years)", "mean_age", 1, lambda a, b: f"{b-a:+.1f} yrs"),
]
score = pd.DataFrame([{
    "Indicator": name, "1973": round(y73[c], d), "1981": round(y81[c], d), "1998": round(y98[c], d),
    "2017": round(y17[c], d), "2023": round(y23[c], d),
    "Change (73→98)": f(y73[c], y98[c]), "Change (98→2023)": f(y98[c], y23[c]),
    "Trend": [y73[c], y81[c], y98[c], y17[c], y23[c]],
} for name, c, d, f in rows])
st.dataframe(score, column_config={"Trend": st.column_config.LineChartColumn("Trend (1973–2023)")}, use_container_width=True, hide_index=True)
st.caption("2017 & 2023 cover the same territory as the sample (Islamabad in Punjab, ex-FATA excluded); 2017/2023 mean age estimated from 5-year groups.")
warning_banner("⚠️ Trend caution: compared with official census tables, the 1981 sample <b>understates</b> literacy (23.3% vs official 26.2%) and the 1973 sample <b>overstates</b> it (26.7% vs 21.7% in the 1972 census). Officially, literacy rose steadily 21.7% → 26.2% → 43.9%. The 1998 sample matches the official figure (43.8% vs 43.9%). See the <i>Then &amp; Now</i> page.")
prov = run_query(f"""
    SELECT YEAR, GEOLEV1,
           SUM(PERWT) / 1e6 AS pop_m,
           SUM(CASE WHEN URBAN = 2 THEN PERWT ELSE 0 END) / 1e6 AS urb_m,
           SUM(CASE WHEN URBAN = 1 THEN PERWT ELSE 0 END) / 1e6 AS rur_m,
           SUM(CASE WHEN LIT = 2 AND AGE >= 10 AND AGE < 999 THEN PERWT ELSE 0 END) / 1e6 AS lit_m,
           SUM(CASE WHEN {MATRIC_PLUS} AND {ADULT25} THEN PERWT ELSE 0 END) / 1e6 AS matric_m,
           SUM(CASE WHEN AGE < 999 THEN AGE * PERWT ELSE 0 END) / NULLIF(SUM(CASE WHEN AGE < 999 THEN PERWT ELSE 0 END), 0) AS mean_age
    FROM census {flt['where']} GROUP BY YEAR, GEOLEV1
""")
prov["Province"] = prov["GEOLEV1"].map(PROVINCE_LABELS)
_op = []
_fa = {**flt, "urban": "All"}
for _y in (2017, 2023):
    _pp = pbs.off_count("pop", _fa, by="Province", area="Total", years=(_y,)).set_index("Province")["value"]
    _pu = pbs.off_count("pop", _fa, by="Province", area="Urban", years=(_y,)).set_index("Province")["value"]
    _pr = pbs.off_count("pop", _fa, by="Province", area="Rural", years=(_y,)).set_index("Province")["value"]
    _pl = pbs.off_count("lit10", flt, by="Province", years=(_y,)).set_index("Province")["value"]
    _pm = pbs.off_count("matric_plus25", flt, by="Province", years=(_y,)).set_index("Province")["value"] if _y == 2017 else pd.Series(dtype=float)
    for _p in _pp.index:
        _op.append({"YEAR": _y, "Province": _p, "pop_m": _pp.get(_p), "urb_m": _pu.get(_p), "rur_m": _pr.get(_p),
                    "lit_m": _pl.get(_p), "matric_m": _pm.get(_p, float("nan"))})
prov = pd.concat([prov, pd.DataFrame(_op)], ignore_index=True)
OFF98 = pbs.off_count("pop_prev", _fa, by="Province", area="Total", years=(2017,)).set_index("Province")["value"]
P = prov.pivot(index="Province", columns="YEAR")
def delta(col, a=1973, b=1998):
    if (col, a) in P.columns and (col, b) in P.columns:
        return (P[(col, b)] - P[(col, a)]).rename(col)
    return pd.Series(dtype=float)
def prov_bar(series: pd.Series, ylabel: str, fmt: str):
    d = series.reset_index()
    d.columns = ["Province", "v"]
    d = d.sort_values("v", ascending=False)
    fig = bar_chart(d, x="Province", y="v", label=fmt, height=360)
    fig.update_traces(marker_color=[PROV_COLORS.get(p, "#64748B") for p in d["Province"]])
    fig.update_layout(xaxis_title="", yaxis_title=ylabel, showlegend=False)
    return fig, d
# ── Row 1: index chart + population added per period ─────────────────────────
section_header(1, "Growth at a glance", "Indexed growth and population added in each period")
col1, col2 = st.columns(2)
with col1:
    idx = []
    for _, r in kpi_df.iterrows():
        yr = str(int(r["YEAR"]))
        idx += [{"Year": yr, "Indicator": "Population", "Index": 100.0 * r["pop_m"] / y73["pop_m"]},
                {"Year": yr, "Indicator": "Urban Share", "Index": 100.0 * r["urban_pct"] / y73["urban_pct"]},
                {"Year": yr, "Indicator": "Literacy Rate", "Index": 100.0 * r["lit_pct"] / y73["lit_pct"]}]
    idx = pd.DataFrame(idx)
    fig = line_chart(idx, x="Year", y="Index", color="Indicator", label="int",
                     color_discrete_map={"Population": "#0B5D3B", "Urban Share": "#5FA8D3", "Literacy Rate": "#F2A03D"})
    fig.update_layout(xaxis_title="Census Year", yaxis_title="Index (1973 = 100)")
    last = idx[idx["Year"] == idx["Year"].max()].set_index("Indicator")["Index"]
    chart_box(fig, f"{last.idxmax()} grew fastest: index {last.max():.0f} in {idx['Year'].max()} (1973 = 100)", note=WP)
with col2:
    add = []
    for a, b in [(1973, 1981), (1981, 1998)]:
        dd = delta("pop_m", a, b)
        for p, v in dd.items():
            add.append({"Province": p, "Period": f"{a}–{b}", "Added (M)": v})
    for p, v in OFF98.items():
        add.append({"Province": p, "Period": "1998–2017", "Added (M)": P[("pop_m", 2017)].get(p) - v})
    for p, v in delta("pop_m", 2017, 2023).items():
        add.append({"Province": p, "Period": "2017–2023", "Added (M)": v})
    add = pd.DataFrame(add)
    fig = bar_chart(add, x="Province", y="Added (M)", color="Period", barmode="group", label="M",
                    color_discrete_map={"1973–1981": "#5FA8D3", "1981–1998": "#0B5D3B", "1998–2017": "#E0A526", "2017–2023": "#B45309"})
    fig.update_layout(xaxis_title="", yaxis_title="Population added (Millions)", legend_title_text="")
    tot = add[add["Period"] == "2017–2023"]["Added (M)"].sum()
    tot2 = add[add["Period"] == "1998–2017"]["Added (M)"].sum()
    chart_box(fig, f"{tot2:.0f}M people were added between 1998 and 2017, and {tot:.0f}M more in just six years to 2023", note=WP)
    st.caption("ℹ️ 1998–2017 and 2017–2023 use official PBS counts for the same districts at both ends.")
# ── Row 2: growth rate by province per period + density change ─────────────
section_header(2, "Growth and density by province", "Annual growth in each period; people per km²")
col3, col4 = st.columns(2)
with col3:
    gr = []
    for a, b in [(1973, 1981), (1981, 1998)]:
        if ("pop_m", a) in P.columns and ("pop_m", b) in P.columns:
            g = 100.0 * ((P[("pop_m", b)] / P[("pop_m", a)]) ** (1 / (b - a)) - 1)
            for p_, v in g.items():
                gr.append({"Province": p_, "Period": f"{a}–{b}", "Growth (% p.a.)": v})
    for p_, v in OFF98.items():
        gr.append({"Province": p_, "Period": "1998–2017", "Growth (% p.a.)": 100.0 * ((P[("pop_m", 2017)].get(p_) / v) ** (1 / 19) - 1)})
    if ("pop_m", 2023) in P.columns:
        g = 100.0 * ((P[("pop_m", 2023)] / P[("pop_m", 2017)]) ** (1 / 6) - 1)
        for p_, v in g.items():
            gr.append({"Province": p_, "Period": "2017–2023", "Growth (% p.a.)": v})
    gr = pd.DataFrame(gr)
    fig = bar_chart(gr, x="Province", y="Growth (% p.a.)", color="Period", barmode="group", label="pa",
                    color_discrete_map={"1973–1981": "#5FA8D3", "1981–1998": "#0B5D3B", "1998–2017": "#E0A526", "2017–2023": "#B45309"})
    fig.update_layout(xaxis_title="", yaxis_title="Average annual growth (%)", legend_title_text="")
    pv = gr.pivot(index="Province", columns="Period", values="Growth (% p.a.)")
    up = int((pv["2017–2023"] > pv["1998–2017"]).sum()) if {"2017–2023", "1998–2017"} <= set(pv.columns) else 0
    chart_box(fig, district="Annual population growth between censuses (%)", title=f"Growth sped up again after 2017 in {up} of {len(pv)} provinces", note=WP)
with col4:
    from charts.common import division_areas
    ar = pd.Series(division_areas())
    parea = ar.groupby(ar.index // 1000).sum()
    dens = []
    for yr in (1973, 1998, 2023):
        if ("pop_m", yr) in P.columns:
            for p_, v in P[("pop_m", yr)].items():
                code = {v2: k2 for k2, v2 in PROVINCE_LABELS.items()}[p_]
                dens.append({"Province": p_, "Year": str(yr), "People / km²": v * 1e6 / parea.get(code, float("nan"))})
    dens = pd.DataFrame(dens)
    fig = bar_chart(dens, x="Province", y="People / km²", color="Year", barmode="group", label="int",
                    color_discrete_map={"1973": "#B8C2CC", "1998": "#0B5D3B", "2023": "#B45309"})
    fig.update_layout(xaxis_title="", yaxis_title="Population density (people per km²)", legend_title_text="")
    top = dens[dens["Year"] == dens["Year"].max()].sort_values("People / km²").iloc[-1]
    chart_box(fig, district="People per km² by census year", title=f"{top['Province']} is the most densely settled province: {top['People / km²']:.0f} people per km² in {top['Year']}", note=WP)
    st.caption("Areas are approximate (from division boundaries; excludes FATA, GB, AJK).")
# ── Row 3: literacy gender gap by province + change in province share ────────
section_header(3, "Gender gap and population shares", "Male–female literacy gap; shifts in each province's share")
col5, col6 = st.columns(2)
with col5:
    gg = run_query(f"""
        SELECT YEAR, GEOLEV1,
               {rate("LIT = 2", LIT10 + " AND SEX = 1")} - {rate("LIT = 2", LIT10 + " AND SEX = 2")} AS gap
        FROM census WHERE YEAR IN (1973, 1998) {flt['and']} GROUP BY YEAR, GEOLEV1
    """)
    gg["Province"] = gg["GEOLEV1"].map(PROVINCE_LABELS)
    gg["Year"] = gg["YEAR"].astype(str)
    _gm = pbs.off_rate("lit10", flt, by="Province", sex="Male").set_index(["Year", "Province"])["value"]
    _gf = pbs.off_rate("lit10", flt, by="Province", sex="Female").set_index(["Year", "Province"])["value"]
    gg = pd.concat([gg, (_gm - _gf).rename("gap").reset_index()], ignore_index=True)
    fig = bar_chart(gg, x="Province", y="gap", color="Year", barmode="group", label="num",
                    color_discrete_map={"1973": "#B8C2CC", "1998": "#E07A5F", "2017": "#E0A526", "2023": "#B45309"})
    fig.update_traces(texttemplate="%{y:.1f} pts")
    fig.update_layout(xaxis_title="", yaxis_title="Male − female literacy (pts)", legend_title_text="")
    pv = gg.pivot(index="Province", columns="Year", values="gap")
    nar = int((pv["2023"] < pv["1998"]).sum()) if {"2023", "1998"} <= set(pv.columns) else 0
    chart_box(fig, district="Male–female literacy gap by census year (points)", title=f"The male–female literacy gap narrowed between 1998 and 2023 in {nar} of {len(pv)} provinces", note=WP)
with col6:
    sh = []
    for yr in (1973, 1998, 2023):
        if ("pop_m", yr) in P.columns:
            tot = P[("pop_m", yr)].sum()
            for p_, v in P[("pop_m", yr)].items():
                sh.append({"Province": p_, "Year": yr, "Share": 100.0 * v / tot})
    sh = pd.DataFrame(sh).pivot(index="Province", columns="Year", values="Share")
    if {1973, 1998, 2023} <= set(sh.columns):
        _sd = pd.concat([(sh[1998] - sh[1973]).rename("v").reset_index().assign(Period="1973–1998"),
                         (sh[2023] - sh[1998]).rename("v").reset_index().assign(Period="1998–2023")], ignore_index=True)
        fig = bar_chart(_sd, x="Province", y="v", color="Period", barmode="group", label="pp", height=360,
                        color_discrete_map={"1973–1998": "#0B5D3B", "1998–2023": "#B45309"})
        fig.update_layout(xaxis_title="", yaxis_title="Change in national share (pts)", legend_title_text="")
        gain = _sd[_sd.Period == "1998–2023"].sort_values("v").iloc[-1]
        chart_box(fig, district="Change in population share", title=f"{gain['Province']} gained the most population share since 1998 ({gain['v']:+.1f} pts by 2023)", note=WP)
# ── Row 4: never-married change by age & sex + population added by age band ──
section_header(4, "Shifts in marriage and age", "Who stayed single; which age groups added most people")
col7, col8 = st.columns(2)
with col7:
    nm = run_query(f"""
        SELECT SEX, {AGE_GROUP_SQL} AS age_group,
               {rate("MARST = 1", MAR15 + " AND YEAR = 1998")} - {rate("MARST = 1", MAR15 + " AND YEAR = 1973")} AS change
        FROM census WHERE AGE BETWEEN 15 AND 54 {flt['and']} GROUP BY SEX, age_group
    """)
    nm["Sex"] = nm["SEX"].map(SEX_LABELS)
    nm["Series"] = nm["Sex"] + " 1973→98"
    _amap = {"15-19": "15–24", "20-24": "15–24", "25-29": "25–34", "30-34": "25–34", "35-39": "35–44", "40-44": "35–44",
             "45-49": "45–54", "50-54": "45–54"}
    _n98 = run_query(f"""
        SELECT SEX, {AGE_GROUP_SQL} AS age_group, {rate("MARST = 1", MAR15 + " AND YEAR = 1998")} AS v98
        FROM census WHERE AGE BETWEEN 15 AND 54 {flt['and']} GROUP BY SEX, age_group
    """)
    _n98["Sex"] = _n98["SEX"].map(SEX_LABELS)
    _rows = []
    for sx in ("Male", "Female"):
        c = pbs.off_composition("marage:", flt, sex=sx, years=(2023,))
        if c.empty:
            continue
        c[["age", "st"]] = c["cat"].str.split(":", expand=True)
        c["g"] = c["age"].map(_amap)
        c = c.dropna(subset=["g"])
        v23 = 100 * c[c.st == "never"].groupby("g")["value"].sum() / c.groupby("g")["value"].sum()
        for g_, v in v23.items():
            b = _n98[(_n98.Sex == sx) & (_n98.age_group == g_)]["v98"]
            if len(b):
                _rows.append({"age_group": g_, "Series": f"{sx} 1998→2023", "change": v - float(b.iloc[0])})
    nm = pd.concat([nm, pd.DataFrame(_rows)], ignore_index=True)
    fig = bar_chart(nm, x="age_group", y="change", color="Series", barmode="group", label="pp",
                    color_discrete_map={"Male 1973→98": "#1F6F8B", "Female 1973→98": "#E07A5F", "Male 1998→2023": "#93C5D8", "Female 1998→2023": "#F4B9A8"})
    fig.update_xaxes(categoryorder="array", categoryarray=AGE_GROUP_ORDER)
    fig.update_layout(xaxis_title="Age group", yaxis_title="Change in never-married share (pts)", legend_title_text="")
    top = nm.sort_values("change").iloc[-1]
    chart_box(fig, f"Staying single rose most for {top['Series'].split(' ')[0].lower()}s aged {top['age_group']} ({top['change']:+.1f} pts, {top['Series'].split(' ')[1]})", note=WP)
with col8:
    ab = run_query(f"""
        SELECT GEOLEV1, {BAND_SQL} AS band,
               (SUM(CASE WHEN YEAR = 1998 THEN PERWT ELSE 0 END) - SUM(CASE WHEN YEAR = 1973 THEN PERWT ELSE 0 END)) / 1e6 AS added_m
        FROM census WHERE AGE < 999 {flt['and']} GROUP BY GEOLEV1, band
    """)
    ab["Province"] = ab["GEOLEV1"].map(PROVINCE_LABELS) + " 73→98"
    _b98 = run_query(f"""
        SELECT GEOLEV1, {BAND_SQL} AS band, SUM(PERWT) / 1e6 AS p98
        FROM census WHERE YEAR = 1998 AND AGE < 999 {flt['and']} GROUP BY GEOLEV1, band
    """)
    _b98["Province"] = _b98["GEOLEV1"].map(PROVINCE_LABELS)
    _b23 = pbs.off_composition("age5:", flt, years=(2023,), mapping=pbs.BAND_MAP, by="Province")
    _b23 = _b23.rename(columns={"cat": "band"}).merge(_b98, on=["Province", "band"], how="inner")
    _b23["added_m"] = _b23["value"] / 1e6 - _b23["p98"]
    _b23["Province"] = _b23["Province"] + " 98→23"
    ab = pd.concat([ab, _b23[["Province", "band", "added_m"]]], ignore_index=True).sort_values("Province")
    fig = bar_chart(ab, x="Province", y="added_m", color="band", barmode="stack", label="M",
                    color_discrete_map={"0–14 (Children)": "#A7F3D0", "15–64 (Working Age)": "#0B5D3B", "65+ (Seniors)": "#F2A03D"})
    fig.data = tuple(sorted(fig.data, key=lambda t: BAND_ORDER.index(t.name) if t.name in BAND_ORDER else 9))
    fig.update_layout(xaxis_title="", yaxis_title="People added (Millions)", legend_title_text="", xaxis_tickangle=-35)
    kids = ab[(ab["band"] == BAND_ORDER[0]) & ab["Province"].str.endswith("98→23")]["added_m"].sum()
    work = ab[(ab["band"] == BAND_ORDER[1]) & ab["Province"].str.endswith("98→23")]["added_m"].sum()
    chart_box(fig, f"Since 1998 the working-age population grew by {work:.0f}M and children by {kids:.0f}M", note=WP)
# ── Row 5: Matric+ adults added + urban vs rural population added ────────────
section_header(5, "Education and urban gains", "Adults with Matric+ added; urban vs rural growth")
col9, col10 = st.columns(2)
with col9:
    _md = pd.concat([delta("matric_m").rename("v").reset_index().assign(Period="1973–1998"),
                     delta("matric_m", 1998, 2017).rename("v").reset_index().assign(Period="1998–2017")], ignore_index=True)
    _md = _md.iloc[:, [0, -2, -1]] if _md.shape[1] >= 3 else pd.DataFrame(columns=["Province", "v", "Period"])
    _md.columns = ["Province", "v", "Period"]
    fig = bar_chart(_md, x="Province", y="v", color="Period", barmode="group", label="M2", height=360,
                    color_discrete_map={"1973–1998": "#0B5D3B", "1998–2017": "#E0A526"})
    fig.update_layout(xaxis_title="", yaxis_title="Matric+ adults added (Millions)", legend_title_text="")
    chart_box(fig, f"Adults (25+) with Matric or higher grew by {_md[_md.Period == '1973–1998']['v'].sum():.1f}M in 1973–98 "
                   f"and {_md[_md.Period == '1998–2017']['v'].sum():.1f}M in 1998–2017", note=WP)
    st.caption("ℹ️ 2017 from PBS Table 15 (adults 25+); not published for 2023.")
with col10:
    ua = []
    for col, area in [("urb_m", "Urban"), ("rur_m", "Rural")]:
        for p_, v in delta(col).items():
            ua.append({"Province": p_, "Series": f"{area} 73→98", "Added (M)": v})
        for p_, v in delta(col, 1998, 2023).items():
            ua.append({"Province": p_, "Series": f"{area} 98→23", "Added (M)": v})
    ua = pd.DataFrame(ua)
    fig = bar_chart(ua, x="Province", y="Added (M)", color="Series", barmode="group", label="M",
                    color_discrete_map={"Urban 73→98": "#0B5D3B", "Rural 73→98": "#8A94A6", "Urban 98→23": "#B45309", "Rural 98→23": "#E0A526"})
    fig.update_layout(xaxis_title="", yaxis_title="People added (Millions)", legend_title_text="")
    tu = ua[ua.Series.str.endswith("98→23")].groupby(ua.Series.str.split(" ").str[0])["Added (M)"].sum()
    chart_box(fig, f"Since 1998, {tu.get('Urban', 0):.0f}M people were added in urban areas and {tu.get('Rural', 0):.0f}M in rural areas", note=WP)
warning_banner(
    "<b>Reading this page:</b> 1973–1998 are weighted sample estimates; 2017 and 2023 are official PBS census tables for the same "
    "territory. Changes from 1998 to 2023 mix the 1998 sample (which matches official 1998 tables closely) with official counts. "
    "Housing is 1998 + official only, work is 1973 + 2017 only, and household structure is not available for 1981."
)
