"""Census 2023 detail — Region Profile: population, households, growth, density and key rates, down to tehsil."""

import streamlit as st
import pandas as pd
from components.topbar import render_topbar
from components.cards import kpi_card, section_header
from utils import c23
from ui.theme import SEX_COLORS, URBAN_COLORS
from charts.common import bar_chart, chart_box

render_topbar(
    title="Region Profile · Census 2023",
    subtitle="Population, households, growth, density and key indicators for Pakistan, a province, a district or a tehsil",
    eyebrow="GALLUP PAKISTAN • CENSUS 2023 DETAIL • PBS TEHSIL TABLES",
    chips=["Census 2023", "591 tehsils", "136 districts", "Use the sidebar: Province → District → Tehsil"],
    foot=c23.NOTE,
)
c23.header_note()
s = c23.scope()

pop = c23.count("pop")
hh = c23.count("households")
male, female = c23.count("pop", "Male"), c23.count("pop", "Female")
prev = c23.count("pop_prev", area="Total")
tot_all = c23.count("pop", area="Total")
urb = c23.count("pop", area="Urban") or 0
km2 = c23.count("area_km2", area="Total")
growth = 100 * ((tot_all / prev) ** (1 / 6) - 1) if prev and tot_all else None

c = st.columns(5)
with c[0]:
    kpi_card("Population 2023", c23.fmt_n(pop), f"Men {c23.fmt_n(male)} · Women {c23.fmt_n(female)}")
with c[1]:
    kpi_card("Households", c23.fmt_n(hh), f"{pop / hh:.2f} persons per household" if hh else "")
with c[2]:
    kpi_card("Growth 2017–2023", f"{growth:.2f}% a year" if growth is not None else "n/a",
             f"2017: {c23.fmt_n(prev)}" if prev else "Whole area (urban + rural)")
with c[3]:
    kpi_card("Urban share", f"{100 * urb / tot_all:.1f}%" if tot_all else "n/a",
             f"Density {tot_all / km2:,.0f} per km²" if km2 else "")
with c[4]:
    kpi_card("Sex ratio", f"{100 * male / female:.1f}" if female else "n/a", "Men per 100 women")
c = st.columns(4)
for col, (lab, ind, sub) in zip(c, [("Literacy, age 10+", "lit10", "Can read and write"),
                                     ("Out-of-school children 5–16", "oosc516", "Share of children 5–16"),
                                     ("Electricity for lighting", "light_elec", "Share of households"),
                                     ("People with a disability", "disabled_n", "")]):
    with col:
        if ind == "disabled_n":
            v = c23.count(ind)
            kpi_card(lab, f"{100 * v / pop:.1f}%" if v and pop else "n/a", f"{c23.fmt_n(v)} people")
        else:
            v = c23.value(ind)
            kpi_card(lab, f"{v:.1f}%" if v is not None else "n/a", sub)

st.markdown("<br>", unsafe_allow_html=True)
c23.map_section({"Population": ("pop", False, True), "Literacy, age 10+ (%)": ("lit10", False, False),
             "Female literacy, age 10+ (%)": ("lit10", False, False, "Female"), "Out-of-school children 5–16 (%)": ("oosc516", True, False),
             "Electricity for lighting (% of homes)": ("light_elec", False, False), "People with a disability (%)": ("disab:Disability", True, False),
             "Households": ("households", False, True)}, key="prof")

# ── 1. Compare units ───────────────────────────────────────────────────────
if s["level"] != "tehsil":
    section_header(1, f"{s['unit']}s compared", f"Every {s['unit'].lower()} in {s['label']}")

    def col_of(ind, area=None, name=None, how="value"):
        d = c23.by_unit(ind, area=area)
        return d.set_index("Unit")["value" if how == "value" else "num"].rename(name or ind)

    p = col_of("pop", how="num", name="Population")
    tab = pd.concat([
        p,
        col_of("households", how="num", name="Households"),
        col_of("pop", area="Urban", how="num", name="urban"),
        col_of("pop", area="Total", how="num", name="tot"),
        col_of("pop_prev", area="Total", how="num", name="prev"),
        col_of("area_km2", area="Total", how="num", name="km2"),
        col_of("lit10", name="Literacy 10+ (%)"),
        col_of("oosc516", name="Out of school 5–16 (%)"),
        col_of("light_elec", name="Electricity (% HH)"),
    ], axis=1)
    tab["HH size"] = tab.Population / tab.Households
    tab["Urban (%)"] = 100 * tab.urban / tab.tot
    tab["Growth 2017–23 (% a year)"] = 100 * ((tab.tot / tab.prev) ** (1 / 6) - 1)
    tab["Density (per km²)"] = tab.tot / tab.km2
    tab = tab.drop(columns=["urban", "tot", "prev", "km2"]).reset_index().rename(columns={"index": s["unit"]})
    tab = tab.sort_values("Population", ascending=False)
    fmt = {k: st.column_config.NumberColumn(format="%.1f") for k in tab.columns if "(" in k}
    fmt.update({"Population": st.column_config.NumberColumn(format="%d"), "Households": st.column_config.NumberColumn(format="%d"),
                "HH size": st.column_config.NumberColumn(format="%.2f"),
                "Density (per km²)": st.column_config.NumberColumn(format="%.0f")})
    st.dataframe(tab, hide_index=True, width="stretch", column_config=fmt, height=min(560, 38 * len(tab) + 40))
    st.download_button("Download this table (CSV)", tab.to_csv(index=False).encode("utf-8"),
                       file_name=f"census2023_profile_{s['label'].replace(' ', '_')}.csv", mime="text/csv")

    col1, col2 = st.columns(2)
    with col1:
        d = tab.rename(columns={s["unit"]: "Unit"})
        d["pop_m"] = d.Population / 1e6
        fig, note = c23.unit_bar(d, "pop_m", label="M2", x_title="Population 2023 (millions)")
        hi, _ = c23.extremes(d, "pop_m")
        chart_box(fig, f"{hi.Unit} is the largest: {hi.pop_m:.2f}M people{note}" if hi is not None else "Population")
    with col2:
        d = tab.rename(columns={s["unit"]: "Unit", "Growth 2017–23 (% a year)": "g"})
        fig, note = c23.unit_bar(d, "g", label="pa", x_title="Average annual growth 2017–2023 (%)", color="#B45309")
        hi, lo = c23.extremes(d, "g")
        chart_box(fig, f"Fastest growth: {hi.Unit} ({hi.g:.2f}% a year); slowest: {lo.Unit} ({lo.g:.2f}%){note}"
                  if hi is not None else "Growth 2017–2023")

# ── 2. Who lives here ──────────────────────────────────────────────────────
section_header(2 if s["level"] != "tehsil" else 1, "Men, women, towns and villages", f"{s['label']}, 2023")
col3, col4 = st.columns(2)
with col3:
    rows = []
    for a in ("Urban", "Rural"):
        for sx in ("Male", "Female"):
            v = c23.count("pop", sx, area=a)
            if v:
                rows.append({"Area": a, "Sex": sx, "m": v / 1e6})
    d = pd.DataFrame(rows)
    fig = bar_chart(d, x="Area", y="m", color="Sex", barmode="group", color_discrete_map=SEX_COLORS, label="M2", height=360)
    fig.update_yaxes(title="Population (millions)")
    fig.update_xaxes(title="")
    chart_box(fig, f"{s['label']}: {100 * urb / tot_all:.0f}% of people live in urban areas" if tot_all else "Urban and rural")
with col4:
    rows = []
    for lab, ind in [("Literacy 10+", "lit10"), ("Never attended school (5+)", "never_school5"),
                     ("Out of school 5–16", "oosc516"), ("Electricity", "light_elec"), ("Gas / LPG for cooking", "fuel_gas"),
                     ("Piped water inside", "water_inside"), ("No toilet", "toilet_none")]:
        for a in ("Urban", "Rural"):
            v = c23.value(ind, area=a)
            if v is not None:
                rows.append({"Indicator": lab, "Area": a, "v": v})
    d = pd.DataFrame(rows)
    fig = bar_chart(d, x="v", y="Indicator", color="Area", barmode="group", orientation="h",
                    color_discrete_map=URBAN_COLORS, label="pct", height=420)
    fig.update_xaxes(title="%")
    fig.update_yaxes(title="")
    chart_box(fig, "Towns vs villages on key indicators")
