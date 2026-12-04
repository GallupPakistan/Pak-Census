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
from charts.common import bar_chart, line_chart, chart_box

render_topbar(
    title="Cross-Year Comparison (1973–1998)",
    subtitle="Indicator scorecard and the size of change between censuses: growth, gains and shifts",
)
year_filter_note("ignored", "this page measures change between censuses, so it always uses all three years.")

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

y73 = kpi_df.iloc[0]
y81 = kpi_df[kpi_df["YEAR"] == 1981].iloc[0] if 1981 in kpi_df["YEAR"].values else y73
y98 = kpi_df.iloc[-1]

st.subheader("Indicator Scorecard (1973 → 1981 → 1998)")
rows = [
    ("Population (Millions)", "pop_m", 1, lambda a, b: f"+{100*(b-a)/max(a, 0.1):.0f}%"),
    ("Urban Share (%)", "urban_pct", 1, lambda a, b: f"{b-a:+.1f} pts"),
    ("Literacy rate, age 10+ (%)", "lit_pct", 1, lambda a, b: f"{b-a:+.1f} pts"),
    ("Sex Ratio (M / 100 F)", "sex_ratio", 0, lambda a, b: f"{b-a:+.0f}"),
    ("Mean Age (Years)", "mean_age", 1, lambda a, b: f"{b-a:+.1f} yrs"),
]
score = pd.DataFrame([{
    "Indicator": name, "1973": round(y73[c], d), "1981": round(y81[c], d), "1998": round(y98[c], d),
    "Change (73→98)": f(y73[c], y98[c]), "Trend": [y73[c], y81[c], y98[c]],
} for name, c, d, f in rows])
st.dataframe(score, column_config={"Trend": st.column_config.LineChartColumn("Trend (73–98)")}, use_container_width=True, hide_index=True)
st.caption("⚖️ Source: Gallup Pakistan analysis of IPUMS-International census microdata · weighted (PERWT).")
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
    chart_box(fig, f"{last.idxmax()} grew fastest: index {last.max():.0f} in {idx['Year'].max()} (1973 = 100)")

with col2:
    add = []
    for a, b in [(1973, 1981), (1981, 1998)]:
        dd = delta("pop_m", a, b)
        for p, v in dd.items():
            add.append({"Province": p, "Period": f"{a}–{b}", "Added (M)": v})
    add = pd.DataFrame(add)
    fig = bar_chart(add, x="Province", y="Added (M)", color="Period", barmode="group", label="M",
                    color_discrete_map={"1973–1981": "#5FA8D3", "1981–1998": "#0B5D3B"})
    fig.update_layout(xaxis_title="", yaxis_title="Population added (Millions)", legend_title_text="")
    tot = add[add["Period"] == "1981–1998"]["Added (M)"].sum()
    chart_box(fig, f"{tot:.1f}M people were added between 1981 and 1998 alone")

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
    gr = pd.DataFrame(gr)
    fig = bar_chart(gr, x="Province", y="Growth (% p.a.)", color="Period", barmode="group", label="pa",
                    color_discrete_map={"1973–1981": "#5FA8D3", "1981–1998": "#0B5D3B"})
    fig.update_layout(xaxis_title="", yaxis_title="Average annual growth (%)", legend_title_text="")
    pv = gr.pivot(index="Province", columns="Period", values="Growth (% p.a.)")
    slowed = int((pv.iloc[:, 1] < pv.iloc[:, 0]).sum()) if pv.shape[1] == 2 else 0
    chart_box(fig, f"Growth slowed after 1981 in {slowed} of {len(pv)} provinces")

with col4:
    from charts.common import division_areas
    ar = pd.Series(division_areas())
    parea = ar.groupby(ar.index // 1000).sum()
    dens = []
    for yr in (1973, 1998):
        if ("pop_m", yr) in P.columns:
            for p_, v in P[("pop_m", yr)].items():
                code = {v2: k2 for k2, v2 in PROVINCE_LABELS.items()}[p_]
                dens.append({"Province": p_, "Year": str(yr), "People / km²": v * 1e6 / parea.get(code, float("nan"))})
    dens = pd.DataFrame(dens)
    fig = bar_chart(dens, x="Province", y="People / km²", color="Year", barmode="group", label="int",
                    color_discrete_map={"1973": "#B8C2CC", "1998": "#0B5D3B"})
    fig.update_layout(xaxis_title="", yaxis_title="Population density (people per km²)", legend_title_text="")
    top = dens[dens["Year"] == "1998"].sort_values("People / km²").iloc[-1]
    chart_box(fig, f"{top['Province']} was the most densely settled province: {top['People / km²']:.0f} people per km² in 1998")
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
    fig = bar_chart(gg, x="Province", y="gap", color="Year", barmode="group", label="num",
                    color_discrete_map={"1973": "#B8C2CC", "1998": "#E07A5F"})
    fig.update_traces(texttemplate="%{y:.1f} pts")
    fig.update_layout(xaxis_title="", yaxis_title="Male − female literacy (pts)", legend_title_text="")
    pv = gg.pivot(index="Province", columns="Year", values="gap")
    wid = int((pv["1998"] > pv["1973"]).sum()) if {"1973", "1998"} <= set(pv.columns) else 0
    chart_box(fig, f"The male–female literacy gap widened in {wid} of {len(pv)} provinces between 1973 and 1998")

with col6:
    sh = []
    for yr in (1973, 1998):
        if ("pop_m", yr) in P.columns:
            tot = P[("pop_m", yr)].sum()
            for p_, v in P[("pop_m", yr)].items():
                sh.append({"Province": p_, "Year": yr, "Share": 100.0 * v / tot})
    sh = pd.DataFrame(sh).pivot(index="Province", columns="Year", values="Share")
    if {1973, 1998} <= set(sh.columns):
        fig, d = prov_bar((sh[1998] - sh[1973]), "Change in national share (pts)", "pp")
        gain = d.iloc[0]
        chart_box(fig, f"{gain['Province']} gained the most population share ({gain['v']:+.1f} pts) between 1973 and 1998")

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
    fig = bar_chart(nm, x="age_group", y="change", color="Sex", barmode="group", color_discrete_map=SEX_COLORS, label="pp")
    fig.update_xaxes(categoryorder="array", categoryarray=AGE_GROUP_ORDER)
    fig.update_layout(xaxis_title="Age group", yaxis_title="Never-married change 73→98 (pts)", legend_title_text="")
    top = nm.sort_values("change").iloc[-1]
    chart_box(fig, f"Staying single rose most for {top['Sex'].lower()}s aged {top['age_group']} ({top['change']:+.1f} pts)")

with col8:
    ab = run_query(f"""
        SELECT GEOLEV1, {BAND_SQL} AS band,
               (SUM(CASE WHEN YEAR = 1998 THEN PERWT ELSE 0 END) - SUM(CASE WHEN YEAR = 1973 THEN PERWT ELSE 0 END)) / 1e6 AS added_m
        FROM census WHERE AGE < 999 {flt['and']} GROUP BY GEOLEV1, band
    """)
    ab["Province"] = ab["GEOLEV1"].map(PROVINCE_LABELS)
    fig = bar_chart(ab, x="Province", y="added_m", color="band", barmode="stack", label="M",
                    color_discrete_map={"0–14 (Children)": "#A7F3D0", "15–64 (Working Age)": "#0B5D3B", "65+ (Seniors)": "#F2A03D"})
    fig.data = tuple(sorted(fig.data, key=lambda t: BAND_ORDER.index(t.name) if t.name in BAND_ORDER else 9))
    fig.update_layout(xaxis_title="", yaxis_title="People added 73→98 (Millions)", legend_title_text="")
    kids = ab[ab["band"] == BAND_ORDER[0]]["added_m"].sum()
    chart_box(fig, f"{kids:.1f}M more children (0–14) lived in Pakistan in 1998 than in 1973")

# ── Row 5: Matric+ adults added + urban vs rural population added ────────────
section_header(5, "Education and urban gains", "Adults with Matric+ added; urban vs rural growth")
col9, col10 = st.columns(2)
with col9:
    fig, d = prov_bar(delta("matric_m"), "Matric+ adults added (Millions)", "M2")
    chart_box(fig, f"The number of adults with Matric or higher grew by {d['v'].sum():.1f}M")
with col10:
    ua = []
    for col, area in [("urb_m", "Urban"), ("rur_m", "Rural")]:
        for p_, v in delta(col).items():
            ua.append({"Province": p_, "Area": area, "Added (M)": v})
    ua = pd.DataFrame(ua)
    fig = bar_chart(ua, x="Province", y="Added (M)", color="Area", barmode="group", label="M", color_discrete_map=URBAN_COLORS)
    fig.update_layout(xaxis_title="", yaxis_title="People added 73→98 (Millions)", legend_title_text="")
    tu = ua.groupby("Area")["Added (M)"].sum()
    chart_box(fig, f"Of the growth since 1973, {tu.get('Urban', 0):.1f}M was urban and {tu.get('Rural', 0):.1f}M rural")

warning_banner(
    "<b>What Cannot Be Compared Across All 3 Years:</b> Housing & Amenities (1998 only), "
    "Labour & Work (1973 only), and household structure (not available in 1981)."
)
