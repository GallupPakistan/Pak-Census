"""12. Province & Division Scorecard — who is ahead, who is behind, and is the gap closing? (1998 sample + 2023 official)."""

import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from components.topbar import render_topbar
from components.cards import kpi_card, caveat_banner, year_filter_note, section_header
from utils.db import run_query
from utils.labels import PROVINCE_LABELS, DIVISION_LABELS
from utils.sql import rate, LIT10, ADULT25, MATRIC_PLUS, MAR15, HHROW
from utils.official import NATIONAL, PROVINCES, source_line
from ui.theme import PROV_COLORS
from charts.common import bar_chart, division_map, chart_box, W_HOUSEHOLD, OFFICIAL
from utils import pbs

render_topbar(
    title="Province & Division Scorecard",
    subtitle="Ranks, a simple development score, gender parity and regional gaps — 1998 census sample, with official 2023 context",
)
year_filter_note("none", "choose the scorecard year below: 1998 (census sample) or 2023 (official PBS district tables grouped into the same provinces and divisions).")
YR_PICK = st.radio("Scorecard year", ["1998 (census sample)", "2023 (official PBS)"], horizontal=True, key="score_year")
YR = YR_PICK[:4]
OFFICIAL_MODE = YR == "2023"

EDU_OK = ADULT25 + " AND EDUCPK > 0 AND EDUCPK < 999"
HHW = "HHWT"
# name, sql, higher_is_better, in_score
INDICATORS = [
    ("Literacy 10+", rate("LIT = 2", LIT10), True, True),
    ("Female literacy 10+", rate("LIT = 2", LIT10 + " AND SEX = 2"), True, True),
    ("Matric+ adults 25+", rate(MATRIC_PLUS, EDU_OK), True, True),
    ("Electricity (HH)", rate("ELECTRIC = 1", HHROW + " AND ELECTRIC IN (1, 2)", w=HHW), True, True),
    ("Piped water inside (HH)", rate("WATSUP = 11", HHROW + " AND WATSUP IN (11, 14, 20)", w=HHW), True, True),
    ("Gas for cooking (HH)", rate("FUELCOOK = 30", HHROW + " AND FUELCOOK IN (30, 42, 51, 70)", w=HHW), True, True),
    ("Own bathroom (HH)", rate("BATH = 3", HHROW + " AND BATH IN (1, 3, 4)", w=HHW), True, True),
    ("Women 20–24 not yet married", rate("MARST = 1", MAR15 + " AND SEX = 2 AND AGE BETWEEN 20 AND 24"), True, True),
    ("Urban share", rate("URBAN = 2", "TRUE"), True, False),
    ("Children 0–14", rate("AGE < 15", "AGE < 999"), False, False),
]
SEL = ",\n".join(f'{sql} AS "{name}"' for name, sql, _, _ in INDICATORS)
SCORE_COLS = [n for n, _, _, s in INDICATORS if s]

prov = run_query(f"SELECT GEOLEV1, {SEL} FROM census WHERE YEAR = 1998 GROUP BY GEOLEV1")
prov["Province"] = prov["GEOLEV1"].map(PROVINCE_LABELS)
nat = run_query(f"SELECT {SEL} FROM census WHERE YEAR = 1998").iloc[0]
div = run_query(f"SELECT GEOLEV1, GEOLEV2, {SEL} FROM census WHERE YEAR = 1998 GROUP BY GEOLEV1, GEOLEV2")
div["Province"] = div["GEOLEV1"].map(PROVINCE_LABELS)
div["Division"] = div["GEOLEV2"].map(DIVISION_LABELS)

# Official 2023 equivalents (same territory as the sample: Islamabad in Punjab, ex-FATA excluded)
OFF_IND = {
    "Literacy 10+": ("lit10", "All", 2023), "Female literacy 10+": ("lit10", "Female", 2023),
    "Matric+ adults 25+": ("matric_plus25", "All", 2017), "Electricity (HH)": ("light_elec", "All", 2023),
    "Piped water inside (HH)": ("water_tap", "All", 2023), "Gas for cooking (HH)": ("fuel_gas", "All", 2023),
    "Own bathroom (HH)": ("bath_sep", "All", 2023), "Women 20–24 not yet married": ("marage:20-24:never", "Female", 2023),
    "Children 0–14": ("age_u15", "All", 2023),
}


def _off_table(by):
    out = None
    for name, (ind, sx, y) in OFF_IND.items():
        r = pbs.off_rate(ind, None, by=by, sex=sx, years=(y,))
        r = r[[by, "value"]].rename(columns={"value": name}) if by else pd.DataFrame({name: r["value"].values})
        out = r if out is None else (out.merge(r, on=by, how="outer") if by else pd.concat([out, r], axis=1))
    u = pbs.off_count("pop", None, by=by, area="Urban", years=(2023,), scale=1)
    t = pbs.off_count("pop", None, by=by, area="Total", years=(2023,), scale=1)
    if by:
        ut = u.merge(t, on=["Year", by], suffixes=("_u", "_t"))
        ut["Urban share"] = 100 * ut["value_u"] / ut["value_t"]
        out = out.merge(ut[[by, "Urban share"]], on=by, how="left")
    else:
        out["Urban share"] = 100 * u["value"].sum() / t["value"].sum()
    return out


if OFFICIAL_MODE:
    _p = _off_table("Province")
    prov = _p.assign(GEOLEV1=_p["Province"].map({v: k for k, v in PROVINCE_LABELS.items()}))
    nat = _off_table(None).iloc[0]
    _d = _off_table("GEOLEV2").dropna(subset=["GEOLEV2"])
    _d["GEOLEV2"] = _d["GEOLEV2"].astype(int)
    _d["GEOLEV1"] = _d["GEOLEV2"] // 1000
    _d["Province"] = _d["GEOLEV1"].map(PROVINCE_LABELS)
    _d["Division"] = _d["GEOLEV2"].map(DIVISION_LABELS)
    div = _d
NOTE_S = (pbs.NOTE + " · same territory as the sample · Matric+ from 2017 (not published for 2023); "
          "'piped water' = tap water as main source; districts grouped into the 12 IPUMS divisions") if OFFICIAL_MODE \
    else "Weighted estimate · PERWT (persons) and HHWT (households)"
for d in (prov, div):
    d["Development score"] = d[SCORE_COLS].mean(axis=1)
nat_score = float(nat[SCORE_COLS].mean())

best = prov.sort_values("Development score").iloc[-1]
worst = prov.sort_values("Development score").iloc[0]
dbest = div.sort_values("Development score").iloc[-1]
dworst = div.sort_values("Development score").iloc[0]
c1, c2, c3, c4, c5 = st.columns(5)
with c1:
    kpi_card(f"Pakistan Score ({YR})", f"{nat_score:.0f} / 100", "Average of 8 indicators")
with c2:
    kpi_card("Top Province", best["Province"], f"Score {best['Development score']:.0f}")
with c3:
    kpi_card("Bottom Province", worst["Province"], f"Score {worst['Development score']:.0f}")
with c4:
    kpi_card("Top Division", dbest["Division"], f"Score {dbest['Development score']:.0f}")
with c5:
    kpi_card("Bottom Division", dworst["Division"], f"Score {dworst['Development score']:.0f} ({dbest['Development score'] / max(dworst['Development score'], 1):.1f}× gap)")

st.markdown("<br>", unsafe_allow_html=True)
caveat_banner(
    f"<b>Development score (0–100):</b> the simple average of eight {YR} indicators where higher is better — literacy, female literacy, "
    "Matric+ adults, electricity, piped water inside, gas for cooking, own bathroom, and women aged 20–24 not yet married. "
    "It is a transparent summary for comparison, not an official index."
)

# ── Row 1: province score + rank heatmap ─────────────────────────────────────
section_header(1, "Development score and ranks", f"Overall score and rank on each indicator ({YR})")
col1, col2 = st.columns(2)
with col1:
    ps = pd.concat([prov[["Province", "Development score"]],
                    pd.DataFrame([{"Province": "Pakistan", "Development score": nat_score}])]).sort_values("Development score")
    fig = bar_chart(ps, x="Development score", y="Province", orientation="h", label="num", height=380)
    fig.update_traces(marker_color=[PROV_COLORS.get(p, "#94A3B8") for p in ps["Province"]], texttemplate="%{x:.0f}")
    fig.update_layout(xaxis_title=f"Development score, {YR} (0–100)", yaxis_title="", showlegend=False)
    chart_box(fig, f"{best['Province']} scores {best['Development score']:.0f}, about {best['Development score'] / max(worst['Development score'], 1):.1f}× {worst['Province']} ({worst['Development score']:.0f}) in {YR}",
              note=NOTE_S)

with col2:
    cols = [n for n, _, _, _ in INDICATORS]
    better = {n: hb for n, _, hb, _ in INDICATORS}
    rk = prov.set_index("Province")[cols]
    ranks = pd.DataFrame({c: rk[c].rank(ascending=not better[c], method="min") for c in cols})
    order = prov.sort_values("Development score", ascending=False)["Province"].tolist()
    ranks, rk = ranks.loc[order], rk.loc[order]
    fig = go.Figure(go.Heatmap(
        z=ranks.values, x=cols, y=order, colorscale=[[0, "#0B5D3B"], [0.5, "#A7F3D0"], [1, "#F8D7CF"]], zmin=1, zmax=len(order),
        text=[[f"{v:.0f}%" for v in row] for row in rk.values],
        texttemplate="%{text}", showscale=False, xgap=2, ygap=2,
        hovertemplate="%{y} · %{x}: %{text} (rank %{z:.0f})<extra></extra>",
    ))
    fig.update_xaxes(tickangle=-35)
    fig.update_yaxes(autorange="reversed")
    fig.update_layout(height=380, yaxis_title="", xaxis_title="")
    chart_box(fig, f"Rank on each indicator, {YR} (dark green = best, pink = worst); cells show the value", note=NOTE_S)

# ── Row 2: gap to national average + gender parity ───────────────────────────
section_header(2, "Gaps and gender parity", "Distance from the national average; female ÷ male literacy")
col3, col4 = st.columns(2)
with col3:
    key = ["Literacy 10+", "Female literacy 10+", "Electricity (HH)", "Gas for cooking (HH)", "Own bathroom (HH)"]
    gl = []
    for _, r in prov.iterrows():
        for k in key:
            gl.append({"Province": r["Province"], "Indicator": k, "Gap (pts)": r[k] - nat[k]})
    gl = pd.DataFrame(gl)
    fig = bar_chart(gl, x="Indicator", y="Gap (pts)", color="Province", barmode="group", color_discrete_map=PROV_COLORS, label="pp", height=420)
    fig.update_traces(texttemplate="%{y:+.0f}")
    fig.add_hline(y=0, line_color="#94A3B8")
    fig.update_layout(xaxis_title="", yaxis_title=f"Points above / below Pakistan average ({YR})", legend_title_text="")
    w = gl[gl["Province"] == worst["Province"]].sort_values("Gap (pts)").iloc[0]
    chart_box(fig, f"{worst['Province']} is furthest behind on {w['Indicator'].replace(' (HH)', '').lower()} ({w['Gap (pts)']:+.0f} points vs national, {YR})", note=NOTE_S)

with col4:
    gp = run_query(f"""
        SELECT YEAR, GEOLEV1,
               ({rate("LIT = 2", LIT10 + " AND SEX = 2")}) / NULLIF({rate("LIT = 2", LIT10 + " AND SEX = 1")}, 0) AS gpi
        FROM census GROUP BY YEAR, GEOLEV1
    """)
    gp["Province"] = gp["GEOLEV1"].map(PROVINCE_LABELS)
    gp["Year"] = gp["YEAR"].astype(str) + " (sample)"
    off = pd.DataFrame([{"Province": {"Punjab": "Punjab & Islamabad"}.get(p_, p_), "Year": "2023 (official)",
                         "gpi": PROVINCES[2023][p_]["lit_f"] / PROVINCES[2023][p_]["lit_m"]} for p_ in ("Punjab", "Sindh", "KP (NWFP)", "Balochistan")])
    gp = pd.concat([gp[["Province", "Year", "gpi"]], off])
    fig = bar_chart(gp, x="Province", y="gpi", color="Year", barmode="group", label="num2", height=420,
                    color_discrete_map={"1973 (sample)": "#B8C2CC", "1981 (sample)": "#5FA8D3", "1998 (sample)": "#0B5D3B", "2023 (official)": "#E07A5F"})
    fig.add_hline(y=1, line_dash="dot", line_color="#94A3B8", annotation_text="Parity = 1.0", annotation_position="top left")
    fig.update_layout(xaxis_title="", yaxis_title="Female ÷ male literacy (Gender Parity Index)", legend_title_text="")
    pv = gp.pivot(index="Province", columns="Year", values="gpi")
    up = int((pv["2023 (official)"] > pv["1998 (sample)"]).sum()) if {"2023 (official)", "1998 (sample)"} <= set(pv.columns) else 0
    lo23 = pv["2023 (official)"].sort_values() if "2023 (official)" in pv.columns else pd.Series(dtype=float)
    t = (f"Parity improved from 1998 to 2023 in {up} of {len(pv)} provinces; lowest in 2023: {lo23.index[0]} ({lo23.iloc[0]:.2f})"
         if len(lo23) else "Gender Parity Index in literacy by province")
    chart_box(fig, t,
              note="1973–1998: weighted sample (PERWT) · 2023: official PBS (Punjab excl. Islamabad)")

# ── Row 3: division development map + ranking ────────────────────────────────
section_header(3, "Divisions", "Development score of the 12 divisions")
col5, col6 = st.columns(2)
with col5:
    fig = division_map(div, value_col="Development score", value_label="Score", value_fmt=".0f",
                       hover_cols={"Province": True}, height=520)
    chart_box(fig, f"A {dbest['Development score'] / max(dworst['Development score'], 1):.1f}× gap separates {dbest['Division']} from {dworst['Division']} ({YR})",
              note=NOTE_S + " · division shapes approximate")
with col6:
    dv = div.sort_values("Development score")
    fig = bar_chart(dv, x="Development score", y="Division", color="Province", orientation="h", barmode="relative",
                    color_discrete_map=PROV_COLORS, label="num", height=520)
    fig.update_traces(texttemplate="%{x:.0f}", textposition="outside")
    fig.update_yaxes(categoryorder="array", categoryarray=dv["Division"].tolist())
    fig.update_layout(xaxis_title=f"Development score, {YR} (0–100)", yaxis_title="", legend_title_text="")
    top3 = ", ".join(dv["Division"].tail(3).tolist()[::-1])
    chart_box(fig, f"Top three divisions in {YR}: {top3}", note=NOTE_S)

# ── Row 4: inequality across divisions + urban–rural gap within provinces ────
section_header(4, "Inequality", "Best vs worst divisions; city–village gaps within provinces")
col7, col8 = st.columns(2)
with col7:
    ineq = pd.DataFrame([{"Indicator": c, "Best ÷ worst division": div[c].max() / max(div[c].min(), 0.1)} for c in SCORE_COLS]).sort_values("Best ÷ worst division")
    fig = bar_chart(ineq, x="Best ÷ worst division", y="Indicator", orientation="h", label="num", height=400)
    fig.update_traces(marker_color="#E07A5F", texttemplate="%{x:.1f}×")
    fig.update_layout(xaxis_title=f"Best division ÷ worst division ({YR})", yaxis_title="", showlegend=False)
    top = ineq.iloc[-1]
    chart_box(fig, f"Inequality is starkest for {top['Indicator'].replace(' (HH)', '').lower()}: the best division is {top['Best ÷ worst division']:.0f}× the worst ({YR})",
              note=NOTE_S)

with col8:
    ur = run_query(f"""
        SELECT GEOLEV1,
               {rate("LIT = 2", LIT10 + " AND URBAN = 2")} - {rate("LIT = 2", LIT10 + " AND URBAN = 1")} AS gap_all,
               {rate("LIT = 2", LIT10 + " AND URBAN = 2 AND SEX = 2")} - {rate("LIT = 2", LIT10 + " AND URBAN = 1 AND SEX = 2")} AS gap_f
        FROM census WHERE YEAR = 1998 GROUP BY GEOLEV1
    """)
    ur["Province"] = ur["GEOLEV1"].map(PROVINCE_LABELS)
    if OFFICIAL_MODE:
        _u = pbs.off_rate("lit10", None, by="Province", area="Urban", years=(2023,)).set_index("Province")["value"]
        _r = pbs.off_rate("lit10", None, by="Province", area="Rural", years=(2023,)).set_index("Province")["value"]
        _uf = pbs.off_rate("lit10", None, by="Province", area="Urban", sex="Female", years=(2023,)).set_index("Province")["value"]
        _rf = pbs.off_rate("lit10", None, by="Province", area="Rural", sex="Female", years=(2023,)).set_index("Province")["value"]
        ur["gap_all"] = ur["Province"].map(_u - _r)
        ur["gap_f"] = ur["Province"].map(_uf - _rf)
    ul = ur.melt(id_vars="Province", value_vars=["gap_all", "gap_f"], var_name="Group", value_name="Gap (pts)")
    ul["Group"] = ul["Group"].map({"gap_all": "All people 10+", "gap_f": "Women 10+"})
    fig = bar_chart(ul, x="Province", y="Gap (pts)", color="Group", barmode="group", label="num", height=400,
                    color_discrete_map={"All people 10+": "#5FA8D3", "Women 10+": "#E07A5F"})
    fig.update_traces(texttemplate="%{y:.0f} pts")
    fig.update_layout(xaxis_title="", yaxis_title=f"Urban minus rural literacy, {YR} (pts)", legend_title_text="")
    t = ur.sort_values("gap_f").iloc[-1]
    chart_box(fig, f"Within provinces, the city–village divide is widest for women in {t['Province']} ({t['gap_f']:.0f} points, {YR})", note=NOTE_S)

# ── Row 5: official 2023 gaps + is the gap closing? ──────────────────────────
section_header(5, "2023: gaps and catch-up", "Official 2023 gaps and whether lagging provinces are catching up")
col9, col10 = st.columns(2)
with col9:
    o23 = []
    for p_ in ("Punjab", "Sindh", "KP (NWFP)", "Balochistan"):
        for lab, k in (("Literacy", "lit"), ("Female literacy", "lit_f"), ("Urban share", "urban")):
            o23.append({"Province": {"Punjab": "Punjab & Islamabad"}.get(p_, p_), "Indicator": lab,
                        "Gap (pts)": PROVINCES[2023][p_][k] - NATIONAL[2023][{"lit": "lit", "lit_f": "lit_f", "urban": "urban"}[k]]})
    o23 = pd.DataFrame(o23)
    fig = bar_chart(o23, x="Indicator", y="Gap (pts)", color="Province", barmode="group", color_discrete_map=PROV_COLORS, label="pp", height=400)
    fig.update_traces(texttemplate="%{y:+.0f}")
    fig.add_hline(y=0, line_color="#94A3B8")
    fig.update_layout(xaxis_title="", yaxis_title="Points above / below Pakistan, 2023", legend_title_text="")
    chart_box(fig, f"In 2023, Balochistan's women are still {abs(PROVINCES[2023]['Balochistan']['lit_f'] - NATIONAL[2023]['lit_f']):.0f} points below the national female literacy rate", note=OFFICIAL)
    st.caption("Punjab excludes Islamabad in official figures. " + source_line("pbs23t1", "pbs23info"))

with col10:
    rel = []
    for y in (1998, 2023):
        P = PROVINCES[y]
        for lab, k in (("Literacy", "lit"), ("Female literacy", "lit_f")):
            vals = {p_: P[p_][k] for p_ in ("Punjab", "Sindh", "KP (NWFP)", "Balochistan") if P[p_].get(k) is not None}
            rel.append({"Indicator": lab, "Year": str(y), "Lowest ÷ highest province (%)": 100.0 * min(vals.values()) / max(vals.values())})
    rel = pd.DataFrame(rel)
    fig = bar_chart(rel, x="Indicator", y="Lowest ÷ highest province (%)", color="Year", barmode="group", label="pct0", height=400,
                    color_discrete_map={"1998": "#0B5D3B", "2023": "#E07A5F"})
    fig.update_layout(xaxis_title="", yaxis_title="Lowest province as % of highest", legend_title_text="")
    r = rel.pivot(index="Indicator", columns="Year", values="Lowest ÷ highest province (%)")
    chart_box(fig, f"The gap is closing: the lowest province reached {r.loc['Female literacy', '2023']:.0f}% of the highest on female literacy in 2023 (vs {r.loc['Female literacy', '1998']:.0f}% in 1998)", note=OFFICIAL)

# ── Full scorecard table ─────────────────────────────────────────────────────
st.subheader(f"Full scorecard ({YR_PICK})")
tbl = prov.set_index("Province")[[n for n, _, _, _ in INDICATORS] + ["Development score"]].copy()
tbl.loc["Pakistan"] = list(nat[[n for n, _, _, _ in INDICATORS]].values) + [nat_score]
tbl = tbl.round(1).reset_index()
st.dataframe(tbl, hide_index=True, use_container_width=True)
st.caption(("⚖️ Official PBS census tables, 2023 (Matric+ from 2017); same territory as the sample. " if OFFICIAL_MODE else
            "⚖️ Source: Gallup Pakistan analysis of IPUMS-International census microdata (1998), weighted by PERWT (persons) and HHWT (households). ")
           + "Housing indicators are shares of households; others are shares of people.")
