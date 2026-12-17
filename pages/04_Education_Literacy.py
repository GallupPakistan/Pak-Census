"""04. Education & Literacy — literacy by place, sex and age; attainment and graduates."""

import streamlit as st
import pandas as pd
from components.topbar import render_topbar
from components.cards import kpi_card, caveat_banner, year_filter_note, section_header
from utils.db import run_query
from utils.filters import get_filter_clauses
from utils.labels import PROVINCE_LABELS, SEX_LABELS, EDU_LEVEL_ORDER, EDU_LEVEL_SQL, EDU_VALID_SQL
from utils.sql import rate, LIT10, ADULT25, MATRIC_PLUS
from ui.theme import SEX_COLORS, YEAR_COLORS, PROV_COLORS
from charts.common import bar_chart, line_chart, dumbbell_chart, heatmap_chart, chart_box, W_PERSON
from utils import pbs
WP = W_PERSON + pbs.PLUS

render_topbar(
    title="Education & Literacy",
    subtitle="Literacy by province, sex and age; educational attainment, graduates and household heads",
)
year_filter_note("snapshot", "literacy by age & sex and attainment by sex")

flt = get_filter_clauses(use_year=False)
flt_snap = get_filter_clauses(use_year=True, snapshot=True)
snap_lbl = flt_snap["snap_label"]
EDU_OK = ADULT25 + " AND EDUCPK > 0 AND EDUCPK < 999"

kpi_df = run_query(f"""
    SELECT YEAR,
           {rate("LIT = 2", LIT10)} AS overall_lit,
           {rate("LIT = 2", LIT10 + " AND SEX = 1")} AS male_lit,
           {rate("LIT = 2", LIT10 + " AND SEX = 2")} AS female_lit,
           {rate("LIT = 2", LIT10 + " AND URBAN = 2")} AS urban_lit,
           {rate("LIT = 2", LIT10 + " AND URBAN = 1")} AS rural_lit,
           SUM(CASE WHEN LIT = 2 AND AGE >= 10 AND AGE < 999 AND SEX = 1 THEN PERWT ELSE 0 END) / 1e6 AS lit_m_male,
           SUM(CASE WHEN LIT = 2 AND AGE >= 10 AND AGE < 999 AND SEX = 2 THEN PERWT ELSE 0 END) / 1e6 AS lit_m_female,
           SUM(CASE WHEN {ADULT25} AND EDUCPK BETWEEN 410 AND 424 AND SEX = 1 THEN PERWT ELSE 0 END) / 1e3 AS grad_k_male,
           SUM(CASE WHEN {ADULT25} AND EDUCPK BETWEEN 410 AND 424 AND SEX = 2 THEN PERWT ELSE 0 END) / 1e3 AS grad_k_female
    FROM census {flt['where']}
    GROUP BY YEAR ORDER BY YEAR
""")
if kpi_df.empty:
    st.warning("No data matches the current sidebar filters.")
    st.stop()

kpi_df["Year"] = kpi_df["YEAR"].astype(str)
y73 = kpi_df.iloc[0]
y98 = kpi_df.iloc[-1]
y81 = kpi_df[kpi_df["YEAR"] == 1981].iloc[0] if 1981 in kpi_df["YEAR"].values else y98
def _o(sex="All", area=None):
    r = pbs.off_rate("lit10", flt, sex=sex, area=area).set_index("Year")["value"]
    return r.get("2023", float("nan"))
c1, c2, c3, c4, c5 = st.columns(5)
with c1:
    kpi_card("Literacy, age 10+ (73→2023)", f"{y73['overall_lit']:.1f}% → {_o():.1f}%", f"1998: {y98['overall_lit']:.1f}% · 2023 official")
with c2:
    kpi_card("Male, age 10+ (73→2023)", f"{y73['male_lit']:.1f}% → {_o('Male'):.1f}%", f"1998: {y98['male_lit']:.1f}%")
with c3:
    kpi_card("Female, age 10+ (73→2023)", f"{y73['female_lit']:.1f}% → {_o('Female'):.1f}%", f"1998: {y98['female_lit']:.1f}%")
with c4:
    kpi_card("Urban, age 10+ (73→2023)", f"{y73['urban_lit']:.1f}% → {_o(area='Urban'):.1f}%", f"1998: {y98['urban_lit']:.1f}%")
with c5:
    kpi_card("Rural, age 10+ (73→2023)", f"{y73['rural_lit']:.1f}% → {_o(area='Rural'):.1f}%", f"1998: {y98['rural_lit']:.1f}%")

st.markdown("<br>", unsafe_allow_html=True)

# ── Row 1: province dumbbell + female literacy heatmap ────────────────────────
section_header(1, "Literacy by province", "Gains since 1973 and the position of women")
col1, col2 = st.columns(2)
with col1:
    db = run_query(f"""
        SELECT GEOLEV1,
               {rate("LIT = 2", LIT10 + " AND YEAR = 1973")} AS lit_1973,
               {rate("LIT = 2", LIT10 + " AND YEAR = 1998")} AS lit_1998
        FROM census {flt['where']} GROUP BY GEOLEV1
    """)
    db["Province"] = db["GEOLEV1"].map(PROVINCE_LABELS)
    _op = pbs.off_rate("lit10", flt, by="Province")
    db["lit_2023"] = db["Province"].map(_op[_op.Year == "2023"].set_index("Province")["value"])
    db = db.sort_values("lit_2023")
    fig = dumbbell_chart(db, y_col="Province", x1_col="lit_1973", x2_col="lit_2023", name1="1973", name2="2023",
                         color2="#B45309", x_title="Literacy rate, age 10+ (%)")
    fig.add_scatter(x=db["lit_1998"], y=db["Province"], mode="markers", name="1998",
                    marker=dict(size=10, color="#0B5D3B", symbol="line-ns-open", line=dict(width=3)),
                    hovertemplate="%{y} (1998): %{x:.1f}<extra></extra>")
    gain = (db["lit_2023"] - db["lit_1973"])
    t = (f"Literacy (10+) rose in every province 1973→2023 (gains of {gain.min():.0f}–{gain.max():.0f} points), but gaps persist"
         if bool((gain > 0).all()) else "Literacy (10+) by province, 1973 vs 2023")
    chart_box(fig, district="Literacy (10+) by census year (%)", title=t, note=WP)

with col2:
    fh = run_query(f"""
        SELECT YEAR, GEOLEV1, {rate("LIT = 2", LIT10 + " AND SEX = 2")} AS f_lit
        FROM census {flt['where']} GROUP BY YEAR, GEOLEV1
    """)
    fh["Province"] = fh["GEOLEV1"].map(PROVINCE_LABELS)
    fh["Year"] = fh["YEAR"].astype(str)
    fh = pd.concat([fh, pbs.off_rate("lit10", flt, by="Province", sex="Female").rename(columns={"value": "f_lit"})], ignore_index=True)
    fig = heatmap_chart(fh, x="Year", y="Province", z="f_lit", height=380, text_fmt=".1f")
    fig.update_layout(xaxis_title="Census Year", yaxis_title="", coloraxis_colorbar_title="Female lit. %")
    lo = fh[fh["Year"] == fh["Year"].max()].sort_values("f_lit").iloc[0]
    chart_box(fig, district="Female literacy (10+) by census year (%)", title=f"Female literacy (10+, %) is still lowest in {lo['Province']} ({lo['f_lit']:.1f}% in {lo['Year']})", note=WP)

# ── Row 2: literacy by age & sex (snapshot) + literacy by age across years ────
section_header(2, "Literacy by age", "Young vs old, men vs women, and generational change")
AGE_LIT = """CASE WHEN AGE < 15 THEN '10–14' WHEN AGE < 20 THEN '15–19' WHEN AGE < 25 THEN '20–24'
    WHEN AGE < 35 THEN '25–34' WHEN AGE < 45 THEN '35–44' WHEN AGE < 55 THEN '45–54'
    WHEN AGE < 65 THEN '55–64' ELSE '65+' END"""
AGE_LIT_ORDER = ["10–14", "15–19", "20–24", "25–34", "35–44", "45–54", "55–64", "65+"]
col3, col4 = st.columns(2)
with col3:
    las = run_query(f"""
        SELECT SEX, {AGE_LIT} AS age_group, {rate("LIT = 2", LIT10 + " AND AGE >= 15")} AS lit
        FROM census WHERE AGE >= 15 AND AGE < 999 {flt_snap['and']} GROUP BY SEX, age_group
    """)
    las["Sex"] = las["SEX"].map(SEX_LABELS)
    las["o"] = las["age_group"].map({a: i for i, a in enumerate(AGE_LIT_ORDER)})
    las = las.sort_values(["Sex", "o"])
    fig = line_chart(las, x="age_group", y="lit", color="Sex", color_discrete_map=SEX_COLORS, label="pct0")
    fig.update_layout(xaxis_title="Age group (15+)", yaxis_title="Literacy rate (%)")
    young = las[las["age_group"] == "15–19"].set_index("Sex")["lit"]
    chart_box(fig, f"Among 15–19 year olds in {snap_lbl}: {young.get('Male', 0):.0f}% of boys vs {young.get('Female', 0):.0f}% of girls were literate")

with col4:
    lay = run_query(f"""
        SELECT YEAR, {AGE_LIT} AS age_group, {rate("LIT = 2", LIT10)} AS lit
        FROM census WHERE AGE >= 10 AND AGE < 999 {flt['and']} GROUP BY YEAR, age_group
    """)
    lay["Year"] = lay["YEAR"].astype(str)
    _rows = []
    for _g in AGE_LIT_ORDER:
        _r = pbs.off_rate(f"litage:{_g}", flt, years=(2017,))
        if len(_r):
            _rows.append({"Year": "2017", "age_group": _g, "lit": _r["value"].iloc[0]})
    lay = pd.concat([lay, pd.DataFrame(_rows)], ignore_index=True)
    lay["o"] = lay["age_group"].map({a: i for i, a in enumerate(AGE_LIT_ORDER)})
    lay = lay.sort_values(["Year", "o"])
    fig = line_chart(lay, x="age_group", y="lit", color="Year", color_discrete_map=YEAR_COLORS, label="pct0")
    fig.update_layout(xaxis_title="Age group", yaxis_title="Literacy rate (%)")
    chart_box(fig, "Each new generation was more literate than the one before — gains were concentrated among the young", note=WP)
    st.caption("ℹ️ 2017 from the PBS literacy-by-age table. 2023 uses different age brackets, so it is not drawn here (see children 10–14 below).")

# ── Row 3: attainment by sex (snapshot) + Matric+ by province over time ───────
section_header(3, "Educational attainment", "Highest level completed by adults aged 25+")
col5, col6 = st.columns(2)
with col5:
    es = run_query(f"""
        SELECT SEX, {EDU_LEVEL_SQL} AS level, SUM(PERWT) AS pop
        FROM census WHERE {ADULT25} AND {EDU_VALID_SQL} {flt_snap['and']} GROUP BY SEX, level
    """)
    es["Sex"] = es["SEX"].map(SEX_LABELS)
    es["Share (%)"] = es.groupby("SEX")["pop"].transform(lambda s: 100.0 * s / s.sum())
    fig = bar_chart(es, x="Share (%)", y="level", color="Sex", barmode="group", orientation="h",
                    color_discrete_map=SEX_COLORS, label="pct")
    fig.update_yaxes(categoryorder="array", categoryarray=EDU_LEVEL_ORDER)
    fig.update_layout(xaxis_title="Share of adults 25+ (%)", yaxis_title="", legend_title_text="")
    hs = es[es["level"].isin(["Matric", "Intermediate", "Bachelor+"])].groupby("Sex")["Share (%)"].sum()
    chart_box(fig, f"Matric or higher in {snap_lbl}: {hs.get('Male', 0):.1f}% of men vs {hs.get('Female', 0):.1f}% of women (25+)")

with col6:
    mp = run_query(f"""
        SELECT YEAR, GEOLEV1, {rate(MATRIC_PLUS, EDU_OK)} AS matric_pct
        FROM census {flt['where']} GROUP BY YEAR, GEOLEV1
    """)
    mp["Province"] = mp["GEOLEV1"].map(PROVINCE_LABELS)
    mp["Year"] = mp["YEAR"].astype(str)
    mp = pd.concat([mp, pbs.off_rate("matric_plus25", flt, by="Province", years=(2017,)).rename(columns={"value": "matric_pct"})], ignore_index=True)
    fig = bar_chart(mp, x="Province", y="matric_pct", color="Year", barmode="group", color_discrete_map=YEAR_COLORS, label="pct")
    fig.update_layout(xaxis_title="", yaxis_title="Adults 25+ with Matric or higher (%)")
    t = mp[mp["Year"] == mp["Year"].max()].sort_values("matric_pct").iloc[-1]
    chart_box(fig, district="Adults with Matric or higher (%)", title=f"{t['Province']} led on Matric-or-higher adults ({t['matric_pct']:.1f}% in {t['Year']})", note=WP)
    st.caption("ℹ️ 2017 from PBS Table 15 (adults 25+); PBS has not published attainment levels for 2023.")

# ── Row 4: literate population (millions) + graduates (thousands) ─────────────
section_header(4, "Numbers of educated people", "Literate people and graduates")
col7, col8 = st.columns(2)
with col7:
    lm = kpi_df.melt(id_vars="Year", value_vars=["lit_m_male", "lit_m_female"], var_name="Sex", value_name="Millions")
    lm["Sex"] = lm["Sex"].map({"lit_m_male": "Male", "lit_m_female": "Female"})
    lm = pd.concat([lm, pbs.off_count("lit10", flt, by="Sex").rename(columns={"value": "Millions"})], ignore_index=True)
    fig = bar_chart(lm, x="Year", y="Millions", color="Sex", barmode="group", color_discrete_map=SEX_COLORS, label="M")
    fig.update_layout(xaxis_title="Census Year", yaxis_title="Literate people aged 10+ (Millions)", legend_title_text="")
    tot = lm.groupby("Year")["Millions"].sum()
    chart_box(fig, f"The number of literate people grew from {tot.iloc[0]:.1f}M ({tot.index[0]}) to {tot.iloc[-1]:.1f}M ({tot.index[-1]})", note=WP)

with col8:
    gk = kpi_df.melt(id_vars="Year", value_vars=["grad_k_male", "grad_k_female"], var_name="Sex", value_name="Thousands")
    gk["Sex"] = gk["Sex"].map({"grad_k_male": "Male", "grad_k_female": "Female"})
    gk = pd.concat([gk, pbs.off_count("edu25:Bachelor+", flt, by="Sex", years=(2017,), scale=1e3).rename(columns={"value": "Thousands"})], ignore_index=True)
    fig = bar_chart(gk, x="Year", y="Thousands", color="Sex", barmode="group", color_discrete_map=SEX_COLORS, label="K")
    fig.update_layout(xaxis_title="Census Year", yaxis_title="Graduates aged 25+ (thousands)", legend_title_text="")
    gt = gk.groupby("Year")["Thousands"].sum()
    chart_box(fig, f"Graduates (Bachelor or higher, 25+) rose from {gt.iloc[0]:,.0f}K ({gt.index[0]}) to {gt.iloc[-1]:,.0f}K ({gt.index[-1]})", note=WP)

# ── Row 5: literate household heads + child literacy ──────────────────────────
section_header(5, "Households and children", "Literate household heads; literacy of children aged 10–14")
col9, col10 = st.columns(2)
with col9:
    hd = run_query(f"""
        SELECT YEAR, GEOLEV1, {rate("LIT = 2", LIT10 + " AND RELATE = 1")} AS head_lit
        FROM census WHERE YEAR IN (1973, 1998) {flt['and']} GROUP BY YEAR, GEOLEV1
    """)
    hd["Province"] = hd["GEOLEV1"].map(PROVINCE_LABELS)
    hd["Year"] = hd["YEAR"].astype(str)
    fig = bar_chart(hd, x="Province", y="head_lit", color="Year", barmode="group", color_discrete_map=YEAR_COLORS, label="pct0")
    fig.update_layout(xaxis_title="", yaxis_title="Literate household heads (%)")
    nat = hd.groupby("Year")["head_lit"].mean()
    chart_box(fig, "Share of household heads who can read and write (1973 vs 1998; 1981 has no households)")

with col10:
    cl = run_query(f"""
        SELECT YEAR, SEX, {rate("LIT = 2", "LIT IN (1, 2) AND AGE BETWEEN 10 AND 14")} AS child_lit
        FROM census {flt['where']} GROUP BY YEAR, SEX
    """)
    cl["Sex"] = cl["SEX"].map(SEX_LABELS)
    cl["Year"] = cl["YEAR"].astype(str)
    cl = pd.concat([cl, pbs.off_rate("litage:10–14", flt, by="Sex").rename(columns={"value": "child_lit"})], ignore_index=True)
    fig = bar_chart(cl, x="Year", y="child_lit", color="Sex", barmode="group", color_discrete_map=SEX_COLORS, label="pct")
    fig.update_layout(xaxis_title="Census Year", yaxis_title="Literate children aged 10–14 (%)", legend_title_text="")
    _ly = cl["Year"].max()
    g98 = cl[(cl["Year"] == _ly) & (cl["Sex"] == "Female")]["child_lit"]
    chart_box(fig, f"Girls aged 10–14 reached {g98.iloc[0] if len(g98) else float('nan'):.0f}% literacy by {_ly}, still behind boys", note=WP)

st.caption("Literacy uses age 10+ in every year; attainment and graduates use adults 25+. 1981 did not separate '< Primary' from 'None', "
           "so both are combined in every year.")
caveat_banner(
    "<b>Note:</b> All figures are weighted by <code>PERWT</code>. "
    "⚠️ Trend caution: compared with official census tables, the 1981 sample <b>understates</b> literacy (23.3% vs official 26.2%) and the 1973 sample <b>overstates</b> it (26.7% vs 21.7% in the 1972 census). Officially, literacy rose steadily 21.7% → 26.2% → 43.9%. The 1998 sample matches the official figure (43.8% vs 43.9%). See the <i>Then &amp; Now</i> page."
)


# ── The long view: IPUMS 1973–1998 + official PBS 2017 & 2023 ────────────────
from components.longview import long_view, first_last
from utils import pbs as _pbs
from utils.sql import rate as _rate, LIT10 as _LIT10, HHROW as _HHROW

section_header(6, "Literacy 1973 → 2023", "Sample estimates joined with the official 2017 and 2023 census tables")

_flt_all = get_filter_clauses(use_year=False)
_c1, _c2 = st.columns(2)
with _c1:
    long_view([
        {"name": "Male", "sql": _rate("LIT = 2", _LIT10 + " AND SEX = 1"), "pbs": "lit10", "sex": "Male"},
        {"name": "Female", "sql": _rate("LIT = 2", _LIT10 + " AND SEX = 2"), "pbs": "lit10", "sex": "Female"},
        {"name": "All", "sql": _rate("LIT = 2", _LIT10), "pbs": "lit10"},
    ], _flt_all, lambda d: (f"Female literacy: " + "{:.1f}%".format(first_last(d, "Female")[0]) + " in " + first_last(d, "Female")[2] + " → " + "{:.1f}%".format(first_last(d, "Female")[1]) + " in " + first_last(d, "Female")[3]) if first_last(d, "Female")[0] is not None else "Female literacy", colors={"Male": "#1F6F8B", "Female": "#E07A5F", "All": "#0B5D3B"},
       caveat="1973 sample overstates and 1981 sample understates literacy versus the official tables of those years.")
with _c2:
    _provs = _pbs.map_provinces(_flt_all["provinces"])
    _area = _pbs.to_area(_flt_all["urban"])
    _rows = []
    for _ind, _lab in [("never_school5", "Never attended school (5+)"), ("oosc516", "Out-of-school children (5–16)")]:
        for _sx in ("Male", "Female"):
            _r = _pbs.rate(_ind, provinces=_provs, area=_area, sex=_sx, comparable=True)
            for _, _x in _r.iterrows():
                _rows.append({"Indicator": _lab, "Year": str(int(_x["year"])), "Sex": _sx, "share_pct": _x["value"]})
    _sd = pd.DataFrame(_rows, columns=["Indicator", "Year", "Sex", "share_pct"])
    _sd["Label"] = _sd["Indicator"] + " · " + _sd["Year"]
    fig = bar_chart(_sd, x="share_pct", y="Label", color="Sex", barmode="group", orientation="h",
                    color_discrete_map=SEX_COLORS, label="pct", height=400)
    fig.update_xaxes(title="% of age group")
    fig.update_yaxes(title="")
    _f = _sd[(_sd.Sex == "Female") & (_sd.Indicator.str.startswith("Out"))]["share_pct"]
    chart_box(fig, (f"In 2023, {_f.iloc[0]:.0f}% of girls aged 5–16 were out of school" if len(_f) else
                    "Schooling gaps, official census 2017 and 2023"), note=_pbs.NOTE)
    st.caption("ℹ️ Out-of-school children (5–16) is only published for 2023. Source: PBS district tables.")
