"""05. Marital Status — age at marriage, early marriage, widowhood and divorce (population 15+)."""

import streamlit as st
import pandas as pd
from components.topbar import render_topbar
from components.cards import kpi_card, year_filter_note, section_header
from utils.db import run_query
from utils.filters import get_filter_clauses
from utils.labels import MARST_LABELS, SEX_LABELS, PROVINCE_LABELS
from utils.sql import rate, MAR15, AGE_GROUP_SQL, AGE_GROUP_ORDER
from ui.theme import SEX_COLORS, MARST_COLORS, YEAR_COLORS
from charts.common import bar_chart, line_chart, heatmap_chart, stacked_share_bar, chart_box, W_PERSON
from utils import pbs
WP = W_PERSON + pbs.PLUS

render_topbar(
    title="Marital Status",
    subtitle="Marital status of the population aged 15+, early marriage, widowhood and divorce",
)
year_filter_note("snapshot", "never-married by age, status by sex and widowhood by age")

flt = get_filter_clauses(use_year=False)
flt_snap = get_filter_clauses(use_year=True, snapshot=True)
snap_lbl = flt_snap["snap_label"]

kpi_df = run_query(f"""
    SELECT YEAR,
           {rate("MARST = 1", MAR15)} AS never_pct,
           {rate("MARST = 2", MAR15)} AS married_pct,
           {rate("MARST = 4", MAR15)} AS widowed_pct,
           {rate("MARST = 3", MAR15)} AS divorced_pct,
           {rate("MARST IN (2, 3, 4)", MAR15 + " AND SEX = 2 AND AGE BETWEEN 20 AND 24")} AS f2024_ever,
           {rate("MARST = 1", MAR15 + " AND SEX = 1 AND AGE BETWEEN 25 AND 29")} AS m2529_never,
           SUM(CASE WHEN MARST = 2 AND SEX = 2 AND AGE BETWEEN 15 AND 49 THEN PERWT ELSE 0 END) / 1e6 AS mw_m
    FROM census WHERE AGE < 999 {flt['and']}
    GROUP BY YEAR ORDER BY YEAR
""")
if kpi_df.empty:
    st.warning("No data matches the current sidebar filters.")
    st.stop()

kpi_df["Year"] = kpi_df["YEAR"].astype(str)
y73 = kpi_df.iloc[0]
y98 = kpi_df.iloc[-1]
y81 = kpi_df[kpi_df["YEAR"] == 1981].iloc[0] if 1981 in kpi_df["YEAR"].values else y98
def o23(ind, sex="All", by=None):
    r = pbs.off_rate(ind, flt, sex=sex, by=by)
    return r if by else r.set_index("Year")["value"]
_g = lambda ser: ser.get("2023", float("nan"))
o_f2024 = 100 - o23("marage:20-24:never", "Female")
c1, c2, c3, c4, c5 = st.columns(5)
with c1:
    kpi_card("Never Married 15+ (73→2023)", f"{y73['never_pct']:.1f}% → {_g(o23('mar_never')):.1f}%", f"1998: {y98['never_pct']:.1f}%")
with c2:
    kpi_card("Married 15+ (73→2023)", f"{y73['married_pct']:.1f}% → {_g(o23('mar_married')):.1f}%", f"1998: {y98['married_pct']:.1f}%")
with c3:
    kpi_card("Widowed 15+ (73→2023)", f"{y73['widowed_pct']:.1f}% → {_g(o23('mar_widowed')):.1f}%", f"1998: {y98['widowed_pct']:.1f}%")
with c4:
    kpi_card("Separated / Divorced", f"{y73['divorced_pct']:.2f}% → {_g(o23('mar_divorced')):.2f}%", f"1998: {y98['divorced_pct']:.2f}% · 2023 official")
with c5:
    kpi_card("Women 20–24 Ever Married", f"{y73['f2024_ever']:.1f}% → {_g(o_f2024):.1f}%", f"1998: {y98['f2024_ever']:.1f}%")

st.markdown("<br>", unsafe_allow_html=True)

# ── Row 1: never-married by single age (snapshot) + composition by sex ────────
section_header(1, "When people marry", "Never-married share by age; marital status of men and women")
col1, col2 = st.columns(2)
with col1:
    yd = run_query(f"""
        SELECT AGE, SEX, {rate("MARST = 1", MAR15)} AS never_pct
        FROM census WHERE AGE BETWEEN 15 AND 29 {flt_snap['and']} GROUP BY AGE, SEX ORDER BY AGE, SEX
    """)
    yd["Sex"] = yd["SEX"].map(SEX_LABELS)
    fig = line_chart(yd, x="AGE", y="never_pct", color="Sex", color_discrete_map=SEX_COLORS, label="pct0", height=400)
    fig.update_layout(xaxis_title="Age (years)", yaxis_title="Never married (%)")
    def half_age(sex):
        d = yd[(yd["Sex"] == sex) & (yd["never_pct"] <= 50)]
        return int(d["AGE"].min()) if not d.empty else None
    fa, ma = half_age("Female"), half_age("Male")
    t = f"By age {fa}, most women were married; men reached that point at {ma} ({snap_lbl})" if fa and ma else f"Never-married share by age and sex ({snap_lbl})"
    chart_box(fig, t)

with col2:
    cs = run_query(f"""
        SELECT SEX, MARST, SUM(PERWT) AS pop FROM census WHERE {MAR15} {flt_snap['and']} GROUP BY SEX, MARST
    """)
    cs["Sex"] = cs["SEX"].map(SEX_LABELS)
    cs["Status"] = cs["MARST"].map(MARST_LABELS)
    fig = stacked_share_bar(cs, cat="Sex", group="Status", value="pop", order=list(MARST_LABELS.values()),
                            color_discrete_map=MARST_COLORS, height=400)
    fig.update_layout(xaxis_title="Share of population 15+ (%)", yaxis_title="")
    w = cs[cs["MARST"] == 4].set_index("Sex")["pop"] / cs.groupby("Sex")["pop"].sum() * 100
    chart_box(fig, f"Widowhood was far more common among women ({w.get('Female', 0):.1f}%) than men ({w.get('Male', 0):.1f}%), {snap_lbl}")

# ── Row 2: married share heatmap + widowed by age & sex ───────────────────────
section_header(2, "Provinces and widowhood", "Married share by province; widowhood by age")
col3, col4 = st.columns(2)
with col3:
    hm = run_query(f"""
        SELECT YEAR, GEOLEV1, {rate("MARST = 2", MAR15)} AS married_pct
        FROM census {flt['where']} GROUP BY YEAR, GEOLEV1
    """)
    hm["Province"] = hm["GEOLEV1"].map(PROVINCE_LABELS)
    hm["Year"] = hm["YEAR"].astype(str)
    hm = pd.concat([hm, o23("mar_married", by="Province").rename(columns={"value": "married_pct"})], ignore_index=True)
    fig = heatmap_chart(hm, x="Year", y="Province", z="married_pct", text_fmt=".1f")
    fig.update_layout(xaxis_title="Census Year", yaxis_title="", coloraxis_colorbar_title="Married %")
    pv = hm.pivot(index="Province", columns="Year", values="married_pct")
    _last = "2023" if "2023" in pv.columns else "1998"
    if "1973" in pv.columns and _last in pv.columns:
        ch = (pv[_last] - pv["1973"]).sort_values()
        t = f"Married share (15+) fell most in {ch.index[0]} ({ch.iloc[0]:+.1f} pts, 1973→{_last})"
        if ch.iloc[-1] > 0:
            t += f"; it rose slightly in {ch.index[-1]}"
    else:
        t = "Married share of adults (15+, %) by province"
    chart_box(fig, district="Married share (15+) by census year (%)", title=t, note=WP)

with col4:
    wd = run_query(f"""
        SELECT SEX, {AGE_GROUP_SQL} AS age_group, {rate("MARST = 4", MAR15)} AS widowed_pct
        FROM census WHERE AGE >= 15 AND AGE < 999 {flt_snap['and']} GROUP BY SEX, age_group
    """)
    wd["Sex"] = wd["SEX"].map(SEX_LABELS)
    wd["o"] = wd["age_group"].map({a: i for i, a in enumerate(AGE_GROUP_ORDER)})
    wd = wd.sort_values(["Sex", "o"])
    fig = line_chart(wd, x="age_group", y="widowed_pct", color="Sex", color_discrete_map=SEX_COLORS, label="pct0")
    fig.update_layout(xaxis_title="Age group", yaxis_title="Widowed (%)")
    w65 = wd[wd["age_group"] == "65+"].set_index("Sex")["widowed_pct"]
    chart_box(fig, f"At 65+, {w65.get('Female', 0):.0f}% of women were widowed vs {w65.get('Male', 0):.0f}% of men ({snap_lbl})")

# ── Row 3: early marriage of women by province + men 25–29 never married ──────
section_header(3, "Marrying later", "Early marriage of women; single men in their late 20s")
col5, col6 = st.columns(2)
with col5:
    em = run_query(f"""
        SELECT YEAR, GEOLEV1, {rate("MARST IN (2, 3, 4)", MAR15 + " AND SEX = 2 AND AGE BETWEEN 20 AND 24")} AS ever_pct
        FROM census {flt['where']} GROUP BY YEAR, GEOLEV1
    """)
    em["Province"] = em["GEOLEV1"].map(PROVINCE_LABELS)
    em["Year"] = em["YEAR"].astype(str)
    _e = o23("marage:20-24:never", "Female", by="Province")
    _e["ever_pct"] = 100 - _e["value"]
    em = pd.concat([em, _e[["Year", "Province", "ever_pct"]]], ignore_index=True)
    fig = bar_chart(em, x="Province", y="ever_pct", color="Year", barmode="group", color_discrete_map=YEAR_COLORS, label="pct0")
    fig.update_layout(xaxis_title="", yaxis_title="Women 20–24 ever married (%)")
    chart_box(fig, f"Fewer young women marry early: {y73['f2024_ever']:.0f}% of women 20–24 had married in 1973 vs {_g(o_f2024):.0f}% in 2023", note=WP)

with col6:
    _m = o23("marage:25-29:never", "Male")
    mdf = pd.concat([kpi_df[["Year", "m2529_never"]], pd.DataFrame({"Year": _m.index, "m2529_never": _m.values})], ignore_index=True)
    fig = bar_chart(mdf, x="Year", y="m2529_never", label="pct")
    fig.update_traces(marker_color=SEX_COLORS["Male"])
    fig.update_layout(xaxis_title="Census Year", yaxis_title="Men 25–29 never married (%)", showlegend=False)
    _lv = mdf["m2529_never"].iloc[-1]
    verb = "later" if _lv > y73["m2529_never"] else "earlier"
    chart_box(fig, f"Men are marrying {verb}: {y73['m2529_never']:.0f}% of men 25–29 were single in 1973 vs {_lv:.0f}% in {mdf['Year'].iloc[-1]}", note=WP)

# ── Row 4: divorce by sex + married women 15–49 ───────────────────────────────
section_header(4, "Divorce and married women", "Separation and divorce; married women of reproductive age")
col7, col8 = st.columns(2)
with col7:
    dv = run_query(f"""
        SELECT YEAR, SEX, {rate("MARST = 3", MAR15)} AS div_pct
        FROM census {flt['where']} GROUP BY YEAR, SEX
    """)
    dv["Sex"] = dv["SEX"].map(SEX_LABELS)
    dv["Year"] = dv["YEAR"].astype(str)
    dv = pd.concat([dv, pbs.off_rate("mar_divorced", flt, by="Sex").rename(columns={"value": "div_pct"})], ignore_index=True)
    fig = bar_chart(dv, x="Year", y="div_pct", color="Sex", barmode="group", color_discrete_map=SEX_COLORS, label="pct2")
    fig.update_layout(xaxis_title="Census Year", yaxis_title="Separated / divorced (% of 15+)", legend_title_text="")
    chart_box(fig, f"Divorce and separation stay rare: at most {dv['div_pct'].max():.2f}% of adults in any year", note=WP)
    st.caption("ℹ️ 2023 counts 'separated' separately from 'divorced'; both are combined here.")

with col8:
    _mw = pbs.off_composition("marage:", flt, sex="Female")
    _mw = _mw[_mw["cat"].isin([f"{a}:married" for a in ("15-19", "20-24", "25-29", "30-34", "35-39", "40-44", "45-49")])]
    _mw = _mw.groupby("Year")["value"].sum() / 1e6
    mwd = pd.concat([kpi_df[["Year", "mw_m"]], pd.DataFrame({"Year": _mw.index, "mw_m": _mw.values})], ignore_index=True)
    fig = bar_chart(mwd, x="Year", y="mw_m", label="M")
    fig.update_traces(marker_color=SEX_COLORS["Female"])
    fig.update_layout(xaxis_title="Census Year", yaxis_title="Married women 15–49 (M)", showlegend=False)
    chart_box(fig, f"Married women of reproductive age: {y73['mw_m']:.1f}M (1973) → {mwd['mw_m'].iloc[-1]:.1f}M ({mwd['Year'].iloc[-1]})", note=WP)

# ── Row 5: early marriage by literacy + married share by age across years ─────
section_header(5, "Education and marriage", "Literate women and men marry later")
col9, col10 = st.columns(2)
with col9:
    ml = run_query(f"""
        SELECT YEAR, CASE WHEN LIT = 2 THEN 'Literate' ELSE 'Illiterate' END AS Literacy,
               {rate("MARST IN (2, 3, 4)", MAR15 + " AND SEX = 2 AND AGE BETWEEN 20 AND 29")} AS ever_pct
        FROM census WHERE LIT IN (1, 2) {flt['and']} GROUP BY YEAR, Literacy
    """)
    ml["Year"] = ml["YEAR"].astype(str)
    fig = bar_chart(ml, x="Year", y="ever_pct", color="Literacy", barmode="group", label="pct0",
                    color_discrete_map={"Literate": "#0B5D3B", "Illiterate": "#CBD5E1"})
    fig.update_layout(xaxis_title="Census Year", yaxis_title="Women 20–29 ever married (%)", legend_title_text="")
    chart_box(fig, "Literate young women were less likely to be married than illiterate women of the same age")

with col10:
    mm = run_query(f"""
        SELECT YEAR, CASE WHEN LIT = 2 THEN 'Literate' ELSE 'Illiterate' END AS Literacy,
               {rate("MARST IN (2, 3, 4)", MAR15 + " AND SEX = 1 AND AGE BETWEEN 25 AND 34")} AS ever_pct
        FROM census WHERE LIT IN (1, 2) {flt['and']} GROUP BY YEAR, Literacy
    """)
    mm["Year"] = mm["YEAR"].astype(str)
    fig = bar_chart(mm, x="Year", y="ever_pct", color="Literacy", barmode="group", label="pct0",
                    color_discrete_map={"Literate": "#1F6F8B", "Illiterate": "#CBD5E1"})
    fig.update_layout(xaxis_title="Census Year", yaxis_title="Men 25–34 ever married (%)", legend_title_text="")
    pv = mm.pivot(index="Year", columns="Literacy", values="ever_pct")
    t = "Men 25–34 ever married, by literacy"
    if {"Literate", "Illiterate"} <= set(pv.columns):
        diff = pv["Illiterate"].iloc[-1] - pv["Literate"].iloc[-1]
        t = f"Literate men also married later: {abs(diff):.0f} points {'fewer' if diff > 0 else 'more'} ever-married at 25–34 in {pv.index[-1]}"
    chart_box(fig, t)

st.caption("All marital-status figures use the population aged 15+ (weighted by PERWT). The censuses asked marital status of different age groups "
           "(1981: 15+, 1998: 10+, 1973: all ages), so a common 15+ base keeps the three years comparable.")


# ── The long view: IPUMS 1973–1998 + official PBS 2017 & 2023 ────────────────
from components.longview import long_view, first_last
from utils import pbs as _pbs
from utils.sql import rate as _rate, LIT10 as _LIT10, HHROW as _HHROW

section_header(6, "Marriage 1973 → 2023", "Sample estimates joined with the official 2017 and 2023 census tables")

_flt_all = get_filter_clauses(use_year=False)
from utils.sql import MAR15 as _MAR15
_c1, _c2 = st.columns(2)
with _c1:
    long_view([
        {"name": "Men never married", "sql": _rate("MARST = 1", _MAR15 + " AND SEX = 1"), "pbs": "mar_never", "sex": "Male"},
        {"name": "Women never married", "sql": _rate("MARST = 1", _MAR15 + " AND SEX = 2"), "pbs": "mar_never", "sex": "Female"},
    ], _flt_all, lambda d: (f"Never-married women (15+): " + "{:.1f}%".format(first_last(d, "Women never married")[0]) + " in " + first_last(d, "Women never married")[2] + " → " + "{:.1f}%".format(first_last(d, "Women never married")[1]) + " in " + first_last(d, "Women never married")[3]) if first_last(d, "Women never married")[0] is not None else "Never-married women (15+)", colors={"Men never married": "#1F6F8B", "Women never married": "#E07A5F"})
with _c2:
    long_view([
        {"name": "Widowed women", "sql": _rate("MARST = 4", _MAR15 + " AND SEX = 2"), "pbs": "mar_widowed", "sex": "Female"},
        {"name": "Divorced/separated women", "sql": _rate("MARST = 3", _MAR15 + " AND SEX = 2"), "pbs": "mar_divorced", "sex": "Female"},
    ], _flt_all, "Widowed and divorced/separated women (15+), 1973 → 2023", colors={"Widowed women": "#8A94A6", "Divorced/separated women": "#E07A5F"},
       caveat="2023 separates 'separated' from 'divorced'; both are combined here to match earlier censuses.")
