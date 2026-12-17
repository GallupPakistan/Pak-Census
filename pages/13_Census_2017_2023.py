"""13. Census 2017 & 2023 — official PBS district tables: provinces, districts, people and housing."""

import streamlit as st
import pandas as pd
from components.topbar import render_topbar
from components.cards import kpi_card, caveat_banner, section_header
from utils import pbs
from ui.theme import PBS_PROV_COLORS, YEAR_COLORS, SEX_COLORS, URBAN_COLORS
from charts.common import bar_chart, dumbbell_chart, population_pyramid, stacked_share_bar, chart_box

# This page has its own selectors: the sidebar district filter does not apply here.
st.session_state["_pbs_scope"] = None
st.session_state["_pbs_tehsil"] = None
st.session_state["_district_banner"] = None
st.session_state["_district_active"] = False

render_topbar(
    title="Census 2017 & 2023 (Official PBS Tables)",
    subtitle="The 6th and 7th censuses from PBS district tables — provinces, 137 districts, people and housing",
    eyebrow="GALLUP PAKISTAN • OFFICIAL CENSUS TABLES (PAKISTAN BUREAU OF STATISTICS)",
    chips=["Census years 2017 · 2023", "135 / 137 districts", "Population 207.7M → 241.5M", "4 provinces + Islamabad"],
    foot="Published PBS aggregates (no microdata). Coverage: four provinces and Islamabad; FATA merged into KP; AJK and Gilgit-Baltistan not included.",
)


def axes(fig, x=None, y=None, legend=None):
    """Readable axis / legend titles for PBS charts."""
    if x is not None:
        fig.update_xaxes(title=x)
    if y is not None:
        fig.update_yaxes(title=y)
    if legend is not None:
        fig.update_layout(legend_title_text=legend)
    return fig

if not pbs.available():
    st.error("Official tables not found (data_official/pbs_2017_2023.parquet). Run tools/build_official_tables.py.")
    st.stop()

st.markdown(
    '<div class="filter-note"><b>Filters on this page:</b> use the selectors below. The sidebar filters apply to the '
    'IPUMS sample pages (1973–1998); this page shows the official 2017 and 2023 census tables, which have no microdata.</div>',
    unsafe_allow_html=True,
)
f1, f2, f3 = st.columns([2, 1, 1])
with f1:
    sel_prov = st.multiselect("Province / territory", pbs.PROVINCES, default=pbs.PROVINCES, key="pbs_provinces")
with f2:
    sel_area = st.radio("Area", ["Total", "Urban", "Rural"], horizontal=True, key="pbs_area")
with f3:
    fata = st.toggle("Include ex-FATA districts", value=True, key="pbs_fata",
                     help="Former FATA (merged into KP in 2018). Switch off to match the 1973–1998 sample territory.")
if not sel_prov:
    st.warning("Select at least one province.")
    st.stop()

KW = dict(provinces=sel_prov, comparable=not fata)
AKW = dict(KW, area=sel_area)
NOTE = pbs.NOTE

def v(ind, year, sex="All"):
    return pbs.value(ind, year, sex=sex, **AKW)

b = pbs.basics(**KW)
b17 = b[b.year == 2017].iloc[0]
b23 = b[b.year == 2023].iloc[0]
pop_area = {y: pbs.count("pop", y, **AKW) for y in pbs.YEARS}

c1, c2, c3, c4, c5 = st.columns(5)
with c1:
    kpi_card(f"Population{'' if sel_area == 'Total' else ' (' + sel_area.lower() + ')'} (2017→2023)",
             f"{pop_area[2017] / 1e6:.1f}m → {pop_area[2023] / 1e6:.1f}m", f"Growth 2017–23: {b23['growth']:.2f}% a year")
with c2:
    kpi_card("Urban share (2017→2023)", f"{b17['urban_pct']:.1f}% → {b23['urban_pct']:.1f}%", "Share of population in urban areas")
with c3:
    kpi_card("Literacy, age 10+", f"{v('lit10', 2017):.1f}% → {v('lit10', 2023):.1f}%",
             f"Women 2023: {v('lit10', 2023, 'Female'):.1f}% · Men: {v('lit10', 2023, 'Male'):.1f}%")
with c4:
    kpi_card("Out-of-school children 5–16 (2023)", f"{v('oosc516', 2023):.1f}%",
             f"{pbs.count('oosc_n', 2023, **AKW) / 1e6:.1f} million children")
with c5:
    kpi_card("Electricity for lighting (HH)", f"{v('light_elec', 2017):.1f}% → {v('light_elec', 2023):.1f}%",
             f"Solar lighting 2023: {v('light_solar', 2023):.1f}%")

st.markdown("<br>", unsafe_allow_html=True)

# ── 1. Population and growth ───────────────────────────────────────────────
section_header(1, "Population and growth", "Where Pakistan's 241 million people live and how fast each province grew")
col1, col2 = st.columns(2)
bp = pbs.basics(by=["province"], **KW)
bp["Province"] = bp["province"].map(pbs.PROV_SHORT)
bp["Year"] = bp["year"].astype(str)
with col1:
    d = bp.copy()
    d["pop_m"] = d["pop"] / 1e6
    d = d.sort_values(["year", "pop_m"])
    fig = bar_chart(d, x="pop_m", y="Province", color="Year", barmode="group", orientation="h",
                    color_discrete_map=YEAR_COLORS, label="M", height=380)
    axes(fig, "Population (millions)", "")
    top = bp[bp.year == 2023].sort_values("pop", ascending=False).iloc[0]
    chart_box(fig, f"{top['Province']} holds {100 * top['pop'] / bp[bp.year == 2023]['pop'].sum():.0f}% of the population "
                   f"({top['pop'] / 1e6:.1f}m in 2023)", note=NOTE)
with col2:
    d = bp[bp.year == 2023].sort_values("growth")
    fig = bar_chart(d, x="growth", y="Province", orientation="h", label="pa", height=380)
    axes(fig, "Average annual growth 2017–2023 (%)", "")
    fig.update_traces(marker_color=[PBS_PROV_COLORS.get(p, "#0B5D3B") for p in d["Province"]])
    fast = d.iloc[-1]
    chart_box(fig, f"{fast['Province']} grew fastest, {fast['growth']:.2f}% a year (2017–2023)", note=NOTE)
st.caption("ℹ️ Growth is the average annual rate between the 2017 and 2023 counts of the same districts (6 years).")

# ── 2. Age structure ───────────────────────────────────────────────────────
section_header(2, "Age structure", "A very young population — and it is barely ageing")
col1, col2 = st.columns(2)
with col1:
    rows = []
    for sx in ("Male", "Female"):
        df = pbs.load()
        d = df[(df.year == 2023) & (df.sex == sx) & (df.area == sel_area) & df.indicator.str.startswith("age5:")
               & df.province.isin(sel_prov)]
        if not fata:
            d = d[~d.ex_fata]
        g = d.groupby("indicator")["num"].sum() / 1e6
        for k, val in g.items():
            rows.append({"age_group": k.split(":")[1], "sex": sx, "m": val})
    pyr = pd.DataFrame(rows).pivot(index="age_group", columns="sex", values="m").reset_index().sort_values("age_group")
    fig = population_pyramid(pyr, age_col="age_group", male_col="Male", female_col="Female", height=440)
    u15 = v("age_u15", 2023)
    chart_box(fig, f"Pakistan 2023: {u15:.0f}% of people are under 15", note=NOTE)
with col2:
    rows = []
    for ind, lab in [("age_u15", "Under 15"), ("age_15_64", "15–64 (working age)"), ("age_65p", "65+")]:
        for y in pbs.YEARS:
            rows.append({"Age group": lab, "Year": str(y), "share_pct": v(ind, y)})
    d = pd.DataFrame(rows)
    fig = bar_chart(d, x="Age group", y="share_pct", color="Year", barmode="group", color_discrete_map=YEAR_COLORS,
                    label="pct", height=440)
    axes(fig, "", "% of population")
    dep = 100 * (v("age_u15", 2023) + v("age_65p", 2023)) / v("age_15_64", 2023)
    chart_box(fig, f"Age shares barely moved since 2017 — {dep:.0f} dependants per 100 working-age adults in 2023", note=NOTE)

# ── 3. Education ───────────────────────────────────────────────────────────
section_header(3, "Literacy and schooling", "Progress since 2017, the gender gap, and children out of school")
col1, col2 = st.columns(2)
with col1:
    rows = []
    for sx in ("Male", "Female"):
        r = pbs.rate("lit10", by=["province"], years=(2023,), sex=sx, **AKW)
        for _, x in r.iterrows():
            rows.append({"Province": pbs.PROV_SHORT[x["province"]], "Sex": sx, "lit_pct": x["value"]})
    d = pd.DataFrame(rows).sort_values("lit_pct")
    fig = bar_chart(d, x="lit_pct", y="Province", color="Sex", barmode="group", orientation="h",
                    color_discrete_map=SEX_COLORS, label="pct", height=400)
    axes(fig, "Literacy rate, age 10+ (%)", "")
    w = d[d.Sex == "Female"].sort_values("lit_pct")
    chart_box(fig, f"Female literacy ranges from {w.iloc[0]['lit_pct']:.0f}% ({w.iloc[0]['Province']}) to "
                   f"{w.iloc[-1]['lit_pct']:.0f}% ({w.iloc[-1]['Province']}) in 2023", note=NOTE)
with col2:
    r = pbs.rate("lit10", by=["province"], **AKW)
    d = r.pivot(index="province", columns="year", values="value").reset_index()
    d["Province"] = d["province"].map(pbs.PROV_SHORT)
    d = d.sort_values(2023)
    fig = dumbbell_chart(d, y_col="Province", x1_col=2017, x2_col=2023, name1="2017", name2="2023",
                         color1=YEAR_COLORS["2017"], color2=YEAR_COLORS["2023"], x_title="Literacy rate, 10+ (%)", height=400)
    down = d[d[2023] < d[2017]]["Province"].tolist()
    chart_box(fig, ("Literacy rose 2017→2023 everywhere except " + ", ".join(down)) if down
              else "Literacy rose in every province, 2017→2023", note=NOTE)
col1, col2 = st.columns(2)
with col1:
    rows = []
    for sx in ("Male", "Female"):
        r = pbs.rate("oosc516", by=["province"], years=(2023,), sex=sx, **AKW)
        for _, x in r.iterrows():
            rows.append({"Province": pbs.PROV_SHORT[x["province"]], "Sex": sx, "oosc_pct": x["value"]})
    d = pd.DataFrame(rows).sort_values("oosc_pct")
    fig = bar_chart(d, x="oosc_pct", y="Province", color="Sex", barmode="group", orientation="h",
                    color_discrete_map=SEX_COLORS, label="pct", height=380)
    axes(fig, "Out of school, age 5–16 (%)", "")
    worst = d[d.Sex == "Female"].iloc[-1]
    chart_box(fig, f"In {worst['Province']}, {worst['oosc_pct']:.0f}% of girls aged 5–16 are out of school (2023)", note=NOTE)
with col2:
    df = pbs.load()
    d = df[(df.year == 2017) & (df.area == sel_area) & df.indicator.str.startswith("edu:") & df.province.isin(sel_prov)
           & df.sex.isin(["Male", "Female"])]
    if not fata:
        d = d[~d.ex_fata]
    g = d.groupby(["sex", "indicator"])[["num", "den"]].sum().reset_index()
    tot = d[d.indicator == "edu:Primary"].groupby("sex")["den"].sum()
    g["share_pct"] = 100 * g["num"] / g["sex"].map(tot)
    g["Level"] = g["indicator"].str.split(":").str[1]
    order = ["Below primary", "Primary", "Middle", "Matric", "Intermediate", "Graduate", "Masters+"]
    g["Level"] = pd.Categorical(g["Level"], order, ordered=True)
    nev = []
    for sx_ in ("Male", "Female"):
        nev.append({"sex": sx_, "Level": "Never attended", "share_pct": v("never_school5", 2017, sx_)})
    order = ["Never attended"] + order
    g = pd.concat([g[["sex", "Level", "share_pct"]].astype({"Level": str}), pd.DataFrame(nev)], ignore_index=True)
    g["Level"] = pd.Categorical(g["Level"], order, ordered=True)
    g = g.sort_values(["Level", "sex"]).rename(columns={"sex": "Sex"})
    fig = bar_chart(g, x="Level", y="share_pct", color="Sex", barmode="group", color_discrete_map=SEX_COLORS,
                    label="pct0", height=380)
    fig.update_traces(textposition="outside")
    axes(fig, "Highest level completed (2017)", "% of population aged 5+")
    ns = v("never_school5", 2017, "Female")
    mf = g[(g.Sex == "Female") & g.Level.isin(["Matric", "Intermediate", "Graduate", "Masters+"])]["share_pct"].sum()
    chart_box(fig, f"2017: {ns:.0f}% of women and girls 5+ had never attended school; only {mf:.0f}% had matric or more", note=NOTE)
st.caption("ℹ️ Highest level completed (age 5+) is published for 2017 only; 2023 tables report enrolment and out-of-school children instead.")

# ── 4. Marriage, religion and language ─────────────────────────────────────
section_header(4, "Marriage, religion and language", "Who is married, and the country's religious and linguistic mix")
col1, col2 = st.columns(2)
with col1:
    rows = []
    for y in pbs.YEARS:
        for sx in ("Male", "Female"):
            for ind, lab in [("mar_never", "Never married"), ("mar_married", "Married"), ("mar_widowed", "Widowed"),
                             ("mar_divorced", "Divorced/separated")]:
                rows.append({"Group": f"{sx} {y}", "Status": lab, "share": v(ind, y, sx)})
    d = pd.DataFrame(rows)
    fig = stacked_share_bar(d, cat="Group", group="Status", value="share",
                            order=["Never married", "Married", "Widowed", "Divorced/separated"],
                            color_discrete_map={"Never married": "#1F8FC5", "Married": "#0B5D3B", "Widowed": "#8A94A6",
                                                "Divorced/separated": "#E07A5F"}, height=400)
    chart_box(fig, f"{v('mar_widowed', 2023, 'Female'):.1f}% of women 15+ are widowed vs "
                   f"{v('mar_widowed', 2023, 'Male'):.1f}% of men (2023)", note=NOTE)
with col2:
    df = pbs.load()
    rows = []
    for y in pbs.YEARS:
        d = df[(df.year == y) & (df.sex == "All") & (df.area == sel_area) & df.indicator.str.startswith("lang:")
               & df.province.isin(sel_prov)]
        if not fata:
            d = d[~d.ex_fata]
        g = d.groupby("indicator")["num"].sum()
        g = 100 * g / g.sum()
        for k, val in g.items():
            rows.append({"Language": k.split(":")[1], "Year": str(y), "share_pct": val})
    d = pd.DataFrame(rows)
    order = d[d.Year == "2023"].sort_values("share_pct")["Language"].tolist()
    d["Language"] = pd.Categorical(d["Language"], order, ordered=True)
    d = d.sort_values(["Language", "Year"])
    fig = bar_chart(d, x="share_pct", y="Language", color="Year", barmode="group", orientation="h",
                    color_discrete_map=YEAR_COLORS, label="pct", height=400)
    axes(fig, "% of population", "")
    top = d[d.Year == "2023"].sort_values("share_pct").iloc[-1]
    chart_box(fig, f"{top['Language']} is the most common mother tongue ({top['share_pct']:.1f}% in 2023)", note=NOTE)
st.caption("ℹ️ 2017 mother-tongue table is missing for Okara district (not published by PBS). Religion: Hindu includes Scheduled Castes.")
col1, col2 = st.columns(2)
with col1:
    rows = []
    df = pbs.load()
    for y in pbs.YEARS:
        d = df[(df.year == y) & (df.sex == "All") & (df.area == sel_area) & df.indicator.str.startswith("rel:")
               & df.province.isin(sel_prov)]
        if not fata:
            d = d[~d.ex_fata]
        g = d.groupby("indicator")["num"].sum()
        g = 100 * g / g.sum()
        for k, val in g.items():
            if not k.endswith("Muslim"):
                rows.append({"Religion": k.split(":")[1], "Year": str(y), "share_pct2": val})
    d = pd.DataFrame(rows)
    fig = bar_chart(d, x="Religion", y="share_pct2", color="Year", barmode="group", color_discrete_map=YEAR_COLORS,
                    label="pct2", height=380)
    axes(fig, "", "% of population")
    fig.update_xaxes(tickangle=0)
    mus = pbs.rate("rel:Muslim", years=(2023,), **AKW)
    mus_v = 100 * mus["num"].sum() / mus["den"].sum() if len(mus) else 0
    chart_box(fig, f"Religious minorities: {100 - mus_v:.1f}% of the population in 2023 (Muslims {mus_v:.1f}%)", note=NOTE)
with col2:
    rows = []
    for y in pbs.YEARS:
        dis = pbs.count("disabled_n", y, **AKW)
        rows.append({"Year": str(y), "disab_pct2": 100 * dis / pop_area[y]})
    d = pd.DataFrame(rows)
    fig = bar_chart(d, x="Year", y="disab_pct2", color="Year", color_discrete_map=YEAR_COLORS, label="pct2", height=380)
    axes(fig, "", "Reported disability (% of population)")
    fig.update_layout(showlegend=False)
    chart_box(fig, "Reported disability jumped in 2023 because the question changed, not the population", note=NOTE)
    st.caption("ℹ️ 2023 used the Washington Group questions on functional difficulty; 2017 asked a single yes/no question. Not comparable.")

# ── 5. Housing ─────────────────────────────────────────────────────────────
section_header(5, "Housing and services", "What changed in Pakistani homes between 2017 and 2023 (% of households)")
col1, col2 = st.columns(2)
with col1:
    items = [("light_elec", "Electricity (lighting)"), ("fuel_gas", "Gas/LPG for cooking"), ("fuel_wood", "Wood for cooking"),
             ("water_tap", "Tap water"), ("kitchen_sep", "Separate kitchen"), ("toilet_none", "No toilet"),
             ("bath_none", "No bathroom"), ("hu_owned", "Owner-occupied"), ("rooms_1", "One-room home")]
    d = pd.DataFrame([{"Item": lab, "y17": v(k, 2017), "y23": v(k, 2023)} for k, lab in items]).dropna()
    d = d.sort_values("y23")
    fig = dumbbell_chart(d, y_col="Item", x1_col="y17", x2_col="y23", name1="2017", name2="2023",
                         color1=YEAR_COLORS["2017"], color2=YEAR_COLORS["2023"], x_title="% of households", height=440)
    chart_box(fig, f"Grid electricity for lighting fell from {v('light_elec', 2017):.0f}% to {v('light_elec', 2023):.0f}% "
                   f"as {v('light_solar', 2023):.0f}% of homes switched to solar", note=NOTE)
    st.caption("ℹ️ 2023 lists solar separately (2017 had no solar option). 'Water inside' is not shown: the two censuses defined it differently.")
with col2:
    rows = []
    for ind, lab in [("light_solar", "Solar lighting"), ("toilet_none", "No toilet"), ("fuel_wood", "Wood for cooking")]:
        r = pbs.rate(ind, by=["province"], years=(2023,), **AKW)
        for _, x in r.iterrows():
            rows.append({"Province": pbs.PROV_SHORT[x["province"]], "Indicator": lab, "share_pct": x["value"]})
    d = pd.DataFrame(rows)
    fig = bar_chart(d, x="Province", y="share_pct", color="Indicator", barmode="group",
                    color_discrete_map={"Solar lighting": "#F7B11B", "No toilet": "#E07A5F", "Wood for cooking": "#8A94A6"},
                    label="pct", height=440)
    axes(fig, "", "% of households (2023)", "")
    s = d[d.Indicator == "Solar lighting"].sort_values("share_pct").iloc[-1]
    chart_box(fig, f"Solar lighting is highest in {s['Province']} ({s['share_pct']:.0f}% of homes, 2023)", note=NOTE)

# ── 6. Districts ───────────────────────────────────────────────────────────
section_header(6, "Districts", "Rank all districts on any indicator; download the full table")
IND_CHOICES = {
    "Literacy 10+ (%)": "lit10", "Female literacy 10+ (%)": ("lit10", "Female"),
    "Out-of-school children 5–16 (%) — 2023": "oosc516", "Never attended school 5+ (%)": "never_school5",
    "Under 15 (%)": "age_u15", "Electricity for lighting (%)": "light_elec", "Solar lighting (%) — 2023": "light_solar",
    "Gas/LPG for cooking (%)": "fuel_gas", "No toilet (%)": "toilet_none", "Tap water (%)": "water_tap",
    "One-room homes (%)": "rooms_1",
}
c1, c2, c3 = st.columns([2, 1, 1])
with c1:
    choice = st.selectbox("Indicator", list(IND_CHOICES), key="pbs_dist_ind")
with c2:
    dyear = st.radio("Year", ["2023", "2017"], horizontal=True, key="pbs_dist_year")
with c3:
    nshow = st.slider("Districts each end", 5, 20, 10, key="pbs_dist_n")
spec = IND_CHOICES[choice]
ind, sx = (spec if isinstance(spec, tuple) else (spec, "All"))
r = pbs.rate(ind, by=["province", "district"], years=(int(dyear),), sex=sx, **AKW)
if r.empty:
    st.info("This indicator is not published for the selected year.")
else:
    r["Province"] = r["province"].map(pbs.PROV_SHORT)
    r["District"] = r["district"] + " (" + r["Province"] + ")"
    r = r.sort_values("value")
    if len(r) <= 2 * nshow:  # few districts (e.g. one province): show them all in one chart
        d = r.rename(columns={"value": "value_pct"})
        fig = bar_chart(d, x="value_pct", y="District", orientation="h", label="pct", height=max(320, 26 * len(d) + 80))
        axes(fig, choice, "")
        fig.update_traces(marker_color=[PBS_PROV_COLORS.get(p, "#0B5D3B") for p in d["Province"]])
        chart_box(fig, f"{choice.split(' (')[0]}: all {len(d)} selected districts, {dyear}", note=NOTE)
    col1, col2 = st.columns(2)
    for col, part, lab in ([] if len(r) <= 2 * nshow else
                           [(col1, r.tail(nshow), "Highest"), (col2, r.head(nshow).iloc[::-1], "Lowest")]):
        with col:
            d = part.rename(columns={"value": "value_pct"})
            fig = bar_chart(d, x="value_pct", y="District", orientation="h", label="pct", height=max(320, 26 * nshow + 80))
            axes(fig, choice, "")
            fig.update_traces(marker_color=[PBS_PROV_COLORS.get(p, "#0B5D3B") for p in d["Province"]])
            ex = d.iloc[-1] if lab == "Highest" else d.iloc[-1]
            chart_box(fig, f"{lab} {nshow}: {choice.split(' (')[0]} — {ex['district']} {ex['value_pct']:.1f}%", note=NOTE)
    st.caption(f"ℹ️ {len(r)} districts. Gap between highest and lowest: {r['value'].max() - r['value'].min():.0f} points. "
               "Bar colours show the province.")

    table = pbs.basics(by=["province", "district"], **{k: v_ for k, v_ in KW.items()})
    table = table[table.year == int(dyear)][["province", "district", "pop", "urban_pct", "sex_ratio", "hh_size", "growth"]]
    extra = {}
    for k, lab in [("lit10", "Literacy 10+ %"), ("never_school5", "Never schooled 5+ %"), ("oosc516", "Out of school 5–16 %"),
                   ("age_u15", "Under 15 %"), ("light_elec", "Electricity %"), ("fuel_gas", "Gas cooking %"),
                   ("toilet_none", "No toilet %")]:
        rr = pbs.rate(k, by=["province", "district"], years=(int(dyear),), **KW)
        if len(rr):
            extra[lab] = rr.set_index(["province", "district"])["value"]
    table = table.set_index(["province", "district"]).join(pd.DataFrame(extra)).reset_index()
    table = table.rename(columns={"province": "Province", "district": "District", "pop": "Population",
                                  "urban_pct": "Urban %", "sex_ratio": "Sex ratio", "hh_size": "HH size",
                                  "growth": "Growth % p.a."}).round(2).sort_values(["Province", "District"])
    with st.container(border=True):
        st.markdown(f'<div class="chart-title">District table, {dyear} (official PBS)</div>', unsafe_allow_html=True)
        st.dataframe(table, use_container_width=True, hide_index=True, height=420)
        st.download_button("⬇️ Download district table (CSV)", table.to_csv(index=False).encode("utf-8"),
                           file_name=f"pbs_districts_{dyear}.csv", mime="text/csv", key="pbs_dist_dl")

caveat_banner(
    "<b>About these figures:</b> official PBS census tables (published aggregates), not the IPUMS sample. "
    "2017 and 2023 cover the four provinces and Islamabad (FATA merged into KP); AJK and Gilgit-Baltistan are not included. "
    "Indicators are recomputed from district counts, so national and provincial totals match PBS "
    "(population 207.68m in 2017 and 241.49m in 2023; literacy 58.92% and 60.65%). "
    "Some definitions changed between 2017 and 2023 (solar lighting, disability, water source location); these are flagged on each chart."
)
st.caption(pbs.source_md())
