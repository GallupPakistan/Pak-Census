"""Census 2023 detail — Welfare Index: nine indicators scored 0–100 against every district (or tehsil) of Pakistan."""

import streamlit as st
import pandas as pd
from components.topbar import render_topbar
from components.cards import kpi_card, section_header, caveat_banner
from utils import c23
from charts.common import bar_chart, chart_box

render_topbar(
    title="Welfare Index · Census 2023",
    subtitle="Literacy, schooling, electricity, housing, sanitation and cooking fuel combined into one score",
    eyebrow="GALLUP PAKISTAN • CENSUS 2023 DETAIL • PBS TEHSIL TABLES",
    chips=["Census 2023", "9 indicators", "136 districts · 591 tehsils", "0 = worst, 100 = best"],
    foot=c23.NOTE,
)
c23.header_note()
s = c23.scope()
caveat_banner(
    "How it is built (same nine indicators as the Gallup Power BI dashboard): literacy 10+, children 5–16 who ever "
    "attended school, primary enrolment, electricity, and — counted in reverse — disability, kacha homes, no toilet, "
    "firewood for cooking and no kitchen. Each indicator is scored 0–100 against all districts (or all tehsils) of "
    "Pakistan, with the best = 100 and the worst = 0, and the index is the average of the nine. The Power BI dashboard "
    "showed the sum (0–900); the ranking is the same. The index is relative: it ranks areas, it does not measure welfare "
    "in absolute terms."
)
level = "tehsil" if s["level"] in ("district", "tehsil") else "district"
w = c23.welfare(level, s["area"])
if s["level"] == "tehsil":
    view = w[(w.district == s["district"]) & (w.tehsil == s["tehsil"])]
elif s["level"] == "district":
    view = w[w.district == s["district"]]
elif s["level"] == "provinces":
    view = w[w.province.isin(s["provinces"])]
else:
    view = w
dist_w = c23.welfare("district", s["area"])
SC = [c for c in w.columns if c.startswith("score:")]

c = st.columns(4)
if s["district"]:
    r = dist_w[dist_w.district == s["district"]]
    with c[0]:
        kpi_card(f"{s['district']} (district)", f"{r['Welfare index'].iloc[0]:.0f} / 100" if len(r) else "n/a",
                 f"Rank {r.Rank.iloc[0]} of {r.Of.iloc[0]} districts" if len(r) else "")
    if s["tehsil"] and len(view):
        with c[1]:
            kpi_card(f"Tehsil {s['tehsil']}", f"{view['Welfare index'].iloc[0]:.0f} / 100",
                     f"Rank {view.Rank.iloc[0]} of {view.Of.iloc[0]} tehsils")
else:
    with c[0]:
        kpi_card(f"{'Districts' if level == 'district' else 'Tehsils'} ranked", f"{len(view)}", f"in {s['label']}")
if len(view):
    best, worst = view.sort_values("Welfare index").iloc[-1], view.sort_values("Welfare index").iloc[0]
    with c[2]:
        kpi_card("Highest", best.Unit, f"{best['Welfare index']:.0f} / 100 · rank {best.Rank} of {best.Of}")
    with c[3]:
        kpi_card("Lowest", worst.Unit, f"{worst['Welfare index']:.0f} / 100 · rank {worst.Rank} of {worst.Of}")

st.markdown("<br>", unsafe_allow_html=True)
section_header("MAP", "Map", "Welfare index by district or tehsil (0 = worst, 100 = best in Pakistan)")
mlevel = level
if s["level"] in ("pakistan", "provinces"):
    mlevel = st.radio("Map by", ["District", "Tehsil"], horizontal=True, key="wel_map_lvl").lower()
mw = c23.welfare(mlevel, s["area"])
if s["district"]:
    mw = mw[mw.district == s["district"]]
elif s["provinces"]:
    mw = mw[mw.province.isin(s["provinces"])]
if mlevel == "tehsil":
    mw = mw.merge(c23._links()[["district", "tehsil", "shapeID"]], on=["district", "tehsil"], how="inner")
    md = mw.groupby("shapeID").agg(value=("Welfare index", "mean"), name=("Unit", lambda x: " · ".join(x))).reset_index()
    md = md.rename(columns={"shapeID": "key"})
else:
    md = mw.assign(key=mw.district, value=mw["Welfare index"], name=mw.Unit)[["key", "value", "name"]]
if len(md):
    fig = c23.choropleth(md, mlevel, "Welfare index", fmt=".0f")
    if s["tehsil"]:
        import plotly.graph_objects as go
        sel = c23._links()
        sel = sel[(sel.district == s["district"]) & (sel.tehsil == s["tehsil"])].shapeID.tolist()
        fig.add_trace(go.Choropleth(geojson=c23._geo("tehsil"), featureidkey="properties.key", locations=sel, z=[0] * len(sel),
                                    colorscale=[[0, "rgba(0,0,0,0)"], [1, "rgba(0,0,0,0)"]], showscale=False,
                                    marker_line_color="#E07A1F", marker_line_width=3, hoverinfo="skip"))
    chart_box(fig, f"Welfare index by {mlevel}, {s['district'] or s['label']}")
section_header(1, f"{'District' if level == 'district' else 'Tehsil'} ranking", f"{s['label']}, scored against all of Pakistan")
col1, col2 = st.columns([3, 2])
with col1:
    d = view.rename(columns={"Welfare index": "value"})[["Unit", "value"]]
    fig, note = c23.unit_bar(d, label="num", x_title="Welfare index (0–100)")
    if s["tehsil"]:
        fig.update_traces(marker_color=["#E07A1F" if u.startswith(s["tehsil"] + " (") else "#0B5D3B" for u in
                                        d.dropna().sort_values("value").Unit])
    chart_box(fig, f"Welfare index, {s['label']}{note}")
with col2:
    if len(view):
        comp = pd.DataFrame({"Indicator": [c.replace("score:", "") for c in SC],
                             "Score": [view[c].mean() for c in SC]}).sort_values("Score")
        fig = bar_chart(comp, x="Score", y="Indicator", orientation="h", label="num", height=420)
        fig.update_traces(marker_color=["#B45309" if x < 50 else "#0B5D3B" for x in comp.Score])
        fig.update_xaxes(title="Average score (0–100)", range=[0, 105])
        fig.update_yaxes(title="")
        weak = comp.iloc[0]
        chart_box(fig, f"Weakest area for {s['label']}: {weak.Indicator} (score {weak.Score:.0f})")

section_header(2, "All scores and values", "Sortable; download for your own analysis")
cols = ["Unit", "Rank", "Welfare index"] + [lab for _, lab, _ in c23.WELFARE] + SC
tab = view[[c for c in cols if c in view.columns]].sort_values("Rank")
tab.columns = [c.replace("score:", "Score · ") for c in tab.columns]
st.dataframe(tab, hide_index=True, width="stretch", height=min(600, 36 * len(tab) + 40),
             column_config={c: st.column_config.NumberColumn(format="%.1f") for c in tab.columns if c not in ("Unit", "Rank")})
st.download_button("Download the index (CSV)", tab.to_csv(index=False).encode("utf-8"),
                   file_name=f"welfare_index_{level}_{s['label'].replace(' ', '_')}.csv", mime="text/csv")
