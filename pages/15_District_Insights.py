"""15. District Insights — which districts moved most between 1998 and 2023, and is the gap between districts closing?"""

import streamlit as st
import pandas as pd
from components.topbar import render_topbar
from components.cards import kpi_card, caveat_banner, section_header
from utils import district_insights as di
from ui.theme import YEAR_COLORS
from charts.common import bar_chart, line_chart, dumbbell_chart, chart_box

# This page has its own selectors: the sidebar district filter does not apply here.
st.session_state["_pbs_scope"] = None
st.session_state["_pbs_tehsil"] = None
st.session_state["_district_banner"] = None
st.session_state["_district_active"] = False

render_topbar(
    title="District Insights: Who Moved, Who Lagged",
    subtitle="Every district compared between 1998 and 2023, and how far apart the best and worst districts are",
    eyebrow="GALLUP PAKISTAN • DISTRICT ANALYSIS • 1998 SAMPLE vs 2023 CENSUS",
    chips=["1998: IPUMS census sample", "2023: PBS district tables", "Districts paired by name", "Ex-FATA excluded"],
    foot="1998 values are weighted estimates from the IPUMS-International census sample; 2023 values are official PBS "
         "district tables. Districts are paired by name, so a district whose boundary changed is not like-for-like.",
)

st.markdown(
    '<div class="filter-note"><b>Filters on this page:</b> use the selectors below. The sidebar filters do not apply here.</div>',
    unsafe_allow_html=True,
)
f1, f2 = st.columns([2, 2])
with f1:
    label = st.selectbox("Indicator", list(di.INDICATORS), key="di_ind")
with f2:
    provs = ["All provinces", "Punjab", "Sindh", "KP", "Balochistan", "Islamabad"]
    prov = st.radio("Province", provs, horizontal=True, key="di_prov")

m = di.paired(label)
if prov != "All provinces":
    m = m[m.province == prov]
if m.empty:
    st.info("No districts to compare for this selection.")
    st.stop()

higher_is_better = label not in ("Wood for cooking (households)",)
best = m.sort_values("change", ascending=not higher_is_better)
where = "Pakistan" if prov == "All provinces" else prov

if label.startswith("Grid electricity"):
    st.warning("2023 counts grid electricity only. Many homes, mainly in Balochistan and KP, now use solar as their main "
               "light, so grid shares fell in some districts. Use “Electricity or solar for lighting” to compare access.")

c1, c2, c3, c4 = st.columns(4)
with c1:
    kpi_card("Districts compared", f"{len(m)}", f"{where}, 1998 and 2023 both available")
with c2:
    kpi_card("Median change, 1998→2023", f"{m.change.median():+.1f} pts", f"Average district: {m.y1998.mean():.1f}% → {m.y2023.mean():.1f}%")
with c3:
    t = best.iloc[0]
    kpi_card("Biggest improvement", f"{t.district}", f"{t.y1998:.1f}% → {t.y2023:.1f}% ({t.change:+.1f} pts)")
with c4:
    b = best.iloc[-1]
    kpi_card("Smallest improvement", f"{b.district}", f"{b.y1998:.1f}% → {b.y2023:.1f}% ({b.change:+.1f} pts)")

caveat_banner(
    "Read with care: districts are paired <b>by name</b>. Where a district was split or redrawn after 1998 (for example "
    "Hyderabad, Karachi, Quetta, Killa Abdullah), its change partly reflects the new boundary rather than real progress. "
    "1998 is a sample estimate; small districts carry more sampling error (see section 4)."
)

# ── 1. Movers ──────────────────────────────────────────────────────────────
section_header(1, "Biggest and smallest improvements", f"{label}: change in percentage points, 1998 → 2023 ({where})")
n = min(10, max(1, len(m) // 2))
col1, col2 = st.columns(2)
for col, d, title, colr, pick in [
    (col1, best.head(n), f"The {n} districts that improved most", "#0B5D3B", 0),
    (col2, best.tail(n).iloc[::-1], f"The {n} districts that improved least", "#B45309", -1),
]:
    ref = best.iloc[pick]
    with col:
        d = d.copy()
        d["Label"] = d.district + " (" + d.province + ")"
        d = d.sort_values("change", ascending=higher_is_better)
        fig = bar_chart(d, x="change", y="Label", orientation="h", label="pp", height=max(320, 34 * len(d) + 90))
        fig.update_traces(marker_color=colr, customdata=d[["y1998", "y2023"]].values,
                          hovertemplate="%{y}: %{customdata[0]:.1f}% → %{customdata[1]:.1f}%<extra></extra>")
        fig.update_xaxes(title="Change, percentage points")
        fig.update_yaxes(title="", categoryorder="array", categoryarray=d.Label.tolist())
        chart_box(fig, f"{title}: {ref.district} {ref.y1998:.0f}% → {ref.y2023:.0f}% ({ref.change:+.1f} pts)")

# ── 2. Every district, 1998 vs 2023 ───────────────────────────────────────
section_header(2, "Every district: 1998 and 2023", "Grey dot = 1998, green dot = 2023; sorted by the 2023 value")
d = m.sort_values("y2023").copy()
d["Label"] = d.district + " (" + d.province + ")"
if len(d) > 40:
    d = pd.concat([d.head(20), d.tail(20)])
    note = " (20 lowest and 20 highest in 2023 shown; pick a province to see all)"
else:
    note = ""
fig = dumbbell_chart(d, "Label", "y1998", "y2023", name1="1998", name2="2023", x_title=f"{label} (%)",
                     color1=YEAR_COLORS.get("1998", "#8A94A6"), color2="#0B5D3B", height=max(420, 22 * len(d) + 120))
fig.update_traces(selector=dict(name="1998"), marker_color="#9AA5B1")
chart_box(fig, f"{where}: {label.lower()} by district, 1998 vs 2023{note}")

# ── 3. Is the gap closing? ─────────────────────────────────────────────────
section_header(3, "Is the gap between districts closing?", "Spread between districts in each census (all districts available that year)")
sp = di.spread(label)
col3, col4 = st.columns(2)
with col3:
    long = sp.melt(id_vars="Year", value_vars=["Lowest", "Mean", "Highest"], var_name="Series", value_name="value")
    fig = line_chart(long, x="Year", y="value", color="Series", label="pct", height=400,
                     color_discrete_map={"Highest": "#0B5D3B", "Mean": "#5FA8D3", "Lowest": "#B45309"})
    fig.update_yaxes(title=f"{label} (%)")
    fig.update_xaxes(title="")
    if len(sp) >= 2:
        g0, g1 = sp.iloc[0], sp.iloc[-1]
        chart_box(fig, f"Best vs worst district: a {g0['Gap (highest − lowest)']:.0f}-point gap in {g0.Year}, "
                       f"{g1['Gap (highest − lowest)']:.0f} points in {g1.Year}")
    else:
        chart_box(fig, "Best, average and worst district")
with col4:
    fig = bar_chart(sp, x="Year", y="Std dev", label="num", height=400)
    fig.update_traces(marker_color=[YEAR_COLORS.get(y, "#0B5D3B") for y in sp.Year])
    fig.update_yaxes(title="Standard deviation across districts (points)")
    fig.update_xaxes(title="")
    if {"1998", "2023"} <= set(sp.Year):
        s98 = float(sp.set_index("Year").loc["1998", "Std dev"])
        s23 = float(sp.set_index("Year").loc["2023", "Std dev"])
        verdict = "has not narrowed" if s23 >= s98 - 1 else "has narrowed"
        chart_box(fig, f"The spread between districts {verdict}: {s98:.1f} points in 1998, {s23:.1f} in 2023")
    else:
        chart_box(fig, "Spread between districts")
tbl = sp[["Year", "Districts", "Lowest district", "Lowest", "Highest district", "Highest", "Gap (highest − lowest)", "Std dev", "Source"]]
st.dataframe(tbl, hide_index=True, width="stretch",
             column_config={c: st.column_config.NumberColumn(format="%.1f") for c in ["Lowest", "Highest", "Gap (highest − lowest)", "Std dev"]})
st.caption("The number of districts grows over time (46 in 1973, 129 in 2023 excluding ex-FATA), and new districts are "
           "often the poorest parts of old ones, so the lowest value can fall partly because districts were split.")

# ── 4. Districts left behind ───────────────────────────────────────────────
section_header(4, "Districts left behind", "How many districts were below a threshold in each census")
t1, t2 = st.columns([1, 3])
with t1:
    thr = st.slider("Threshold (%)", 10, 90, 50 if "literacy" not in label.lower() else 30, 5, key="di_thr")
bl = di.below(label, thr)
with t2:
    if len(bl):
        bl["Label"] = bl["below"].astype(str) + " of " + bl["of"].astype(str)
        fig = bar_chart(bl, x="Year", y="share", label="pct0", height=360)
        fig.update_traces(marker_color=[YEAR_COLORS.get(y, "#0B5D3B") for y in bl.Year],
                          text=bl.Label, texttemplate="%{text}<br>(%{y:.0f}%)")
        fig.update_yaxes(title=f"% of districts below {thr}%")
        fig.update_xaxes(title="")
        first, last = bl.iloc[0], bl.iloc[-1]
        chart_box(fig, f"Districts below {thr}%: {first['below']} of {first['of']} in {first.Year}, {last['below']} of {last['of']} in {last.Year}")
lag = m[(m.y2023 < m.y2023.median()) & (m.change < m.change.median())] if higher_is_better else \
      m[(m.y2023 > m.y2023.median()) & (m.change > m.change.median())]
st.markdown(f"**Double lag ({where}):** {len(lag)} districts were "
            f"{'below' if higher_is_better else 'above'} the median in 2023 *and* improved less than the median district.")
if len(lag):
    show = lag.sort_values("y2023", ascending=higher_is_better)[["district", "province", "y1998", "y2023", "change"]]
    st.dataframe(show.rename(columns={"district": "District", "province": "Province", "y1998": "1998 (%)",
                                      "y2023": "2023 (%)", "change": "Change (pts)"}),
                 hide_index=True, width="stretch",
                 column_config={c: st.column_config.NumberColumn(format="%.1f") for c in ["1998 (%)", "2023 (%)", "Change (pts)"]})

# ── 5. How reliable are the district numbers? ──────────────────────────────
section_header(5, "How reliable are the district numbers?", "Sample records behind each district (1973–1998)")
ss = di.sample_sizes()
summ = ss.groupby("year").records.agg(["count", "min", "median", "max"]).reset_index()
summ.columns = ["Year", "Districts", "Fewest records", "Median records", "Most records"]
c5, c6 = st.columns([2, 3])
with c5:
    st.dataframe(summ, hide_index=True, width="stretch",
                 column_config={c: st.column_config.NumberColumn(format="%d") for c in ["Fewest records", "Median records", "Most records"]})
    st.caption("2017 and 2023 are full census counts (no sampling error). Even the smallest district has more than "
               f"{int(summ['Fewest records'].min()):,} sample records, enough for district rates; breakdowns by age, sex "
               "and area within a small district are less precise.")
with c6:
    small = ss[ss.year == 1998].nsmallest(10, "records").sort_values("records")
    fig = bar_chart(small, x="records", y="district", orientation="h", label="int", height=380)
    fig.update_traces(marker_color="#5FA8D3")
    fig.update_xaxes(title="Sample records (persons), 1998")
    fig.update_yaxes(title="", categoryorder="array", categoryarray=small.district.tolist()[::-1])
    chart_box(fig, f"Smallest 1998 samples: {small.iloc[0].district} has {int(small.iloc[0].records):,} records")

st.download_button("Download the 1998 vs 2023 district comparison (CSV)", m.to_csv(index=False).encode("utf-8"),
                   file_name=f"district_change_1998_2023_{label.split(',')[0].replace(' ', '_').lower()}.csv", mime="text/csv")
