"""Census 2023 detail: helpers for the pages that bring the Power BI dashboard into Streamlit.

Data: data_official/pbs_2023_tehsil.parquet (591 tehsils; district-only tables have tehsil = None).
Scope comes from the sidebar: Province(s) -> District -> Tehsil, and Area (All / Urban / Rural).
"Units" are the next level down from the scope: provinces (nothing chosen), districts (provinces chosen),
tehsils (a district chosen), or the tehsil itself.
"""

import os
import pandas as pd
import streamlit as st
from utils import pbs, districts

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROV_SHORT = {"Khyber Pakhtunkhwa": "KP", "Punjab": "Punjab", "Sindh": "Sindh", "Balochistan": "Balochistan",
              "Islamabad": "Islamabad"}
NOTE = "Pakistan Bureau of Statistics, 7th Population & Housing Census 2023 (tehsil tables). Includes ex-FATA districts."


@st.cache_data(show_spinner=False)
def data() -> pd.DataFrame:
    """Tehsil table + 2023 district rows for indicators PBS publishes by district only (age5, marital, relationship)."""
    t = pbs.load_tehsil()
    d = pbs.load()
    d = d[(d.year == 2023) & ~d.indicator.isin(set(t.indicator))].assign(tehsil=None, unit="District")
    return pd.concat([t, d[t.columns]], ignore_index=True)


def district_only(ind_or_prefix: str) -> bool:
    d = data()
    m = d.indicator.str.startswith(ind_or_prefix) if ind_or_prefix.endswith(":") else d.indicator == ind_or_prefix
    return not d[m].tehsil.notna().any()


def scope() -> dict:
    """What the sidebar has selected, in PBS terms."""
    sel = districts.selected()
    provs = pbs.map_provinces(st.session_state.get("filter_provinces"))
    teh = st.session_state.get("filter_tehsil")
    teh = teh if teh and teh != "All tehsils" else None
    area = {"All": "Total", "Urban": "Urban", "Rural": "Rural"}[st.session_state.get("filter_urban", "All")]
    dist = sel["pbs_district"] if sel and sel.get("pbs_district") else None
    if sel and not dist:
        return {"empty": True, "label": sel["district"], "area": area}
    if dist and teh:
        level, unit, label = "tehsil", "Tehsil", f"{teh} ({dist})"
    elif dist:
        level, unit, label = "district", "Tehsil", dist
    elif provs:
        level, unit, label = "provinces", "District", " + ".join(PROV_SHORT.get(p, p) for p in provs)
    else:
        level, unit, label = "pakistan", "Province", "Pakistan"
    return {"empty": False, "provinces": provs, "district": dist, "tehsil": teh, "area": area,
            "level": level, "unit": unit, "label": label}


def _rows(ind: str | None = None, prefix: str | None = None, sex: str = "All", area: str | None = None,
          district_only: bool = False) -> pd.DataFrame:
    s = scope()
    if s["empty"]:
        return pd.DataFrame(columns=data().columns)
    d = data()
    d = d[d.indicator.str.startswith(prefix)] if prefix else d[d.indicator == ind]
    d = d[(d.area == (area or s["area"]))]
    if sex is not None:
        d = d[d.sex == sex]
    has_teh = d.tehsil.notna().any()
    if has_teh and not district_only:
        d = d[d.tehsil.notna()]
        if s["tehsil"]:
            d = d[d.tehsil == s["tehsil"]]
    else:
        d = d[d.tehsil.isna()] if d.tehsil.isna().any() else d
    if s["district"]:
        d = d[d.district == s["district"]]
    elif s["provinces"]:
        d = d[d.province.isin(s["provinces"])]
    return d


def available_by_tehsil(ind: str) -> bool:
    d = data()
    return bool(d[(d.indicator == ind) & d.tehsil.notna()].shape[0])


def value(ind: str, sex: str = "All", area: str | None = None) -> float | None:
    """Rate (%) or count for the whole scope."""
    d = _rows(ind, sex=sex, area=area)
    if d.empty:
        return None
    if d.den.notna().any():
        dd = d.dropna(subset=["den"])
        return 100 * dd.num.sum() / dd.den.sum() if dd.den.sum() else None
    return d.num.sum()


def count(ind: str, sex: str = "All", area: str | None = None) -> float | None:
    d = _rows(ind, sex=sex, area=area)
    return None if d.empty else d.num.sum()


def unit_col(d: pd.DataFrame) -> pd.Series:
    s = scope()
    if s["level"] in ("district", "tehsil") and d.tehsil.notna().any():
        return d.tehsil
    if s["level"] == "pakistan":
        return d.province.map(PROV_SHORT)
    return d.district + " (" + d.province.map(PROV_SHORT) + ")"


def by_unit(ind: str, sex: str = "All", area: str | None = None) -> pd.DataFrame:
    """One row per unit (next level down): Unit, num, den, value."""
    d = _rows(ind, sex=sex, area=area)
    if d.empty:
        return pd.DataFrame(columns=["Unit", "num", "den", "value"])
    d = d.assign(Unit=unit_col(d))
    g = d.groupby("Unit", as_index=False)[["num", "den"]].sum(min_count=1)
    g["value"] = 100 * g.num / g.den if g.den.notna().any() else g.num
    return g


def composition(prefix: str, sex: str = "All", area: str | None = None, district_only: bool = False) -> pd.DataFrame:
    """Shares of each category (e.g. 'rel:', 'lang:') in the scope: Category, num, share."""
    d = _rows(prefix=prefix, sex=sex, area=area, district_only=district_only)
    if d.empty:
        return pd.DataFrame(columns=["Category", "num", "share"])
    g = d.groupby("indicator", as_index=False).num.sum()
    g["Category"] = g.indicator.str.split(":", n=1).str[1]
    den = d.groupby("indicator").den.sum().max()
    if not den:
        return pd.DataFrame(columns=["Category", "num", "share"])
    g["share"] = 100 * g.num / den
    return g.sort_values("num", ascending=False)


def composition_by_unit(prefix: str, sex: str = "All", area: str | None = None) -> pd.DataFrame:
    """Shares of each category for every unit: Unit, Category, share."""
    d = _rows(prefix=prefix, sex=sex, area=area)
    if d.empty:
        return pd.DataFrame(columns=["Unit", "Category", "share"])
    d = d.assign(Unit=unit_col(d), Category=d.indicator.str.split(":", n=1).str[1])
    g = d.groupby(["Unit", "Category"], as_index=False)[["num", "den"]].sum(min_count=1)
    g["share"] = 100 * g.num / g.den
    return g


def header_note() -> None:
    s = scope()
    if s["empty"]:
        st.warning(f"{s['label']} is an old district with no 2023 equivalent. Pick another district in the sidebar.")
        st.stop()
    area = "" if s["area"] == "Total" else f" · {s['area'].lower()} areas only"
    nxt = {"pakistan": "provinces", "provinces": "districts", "district": "tehsils", "tehsil": "this tehsil"}[s["level"]]
    st.markdown(
        f'<div class="filter-note"><b>Showing: {s["label"]}</b>{area}. Comparisons are across {nxt}. '
        "Use Province, District, Tehsil and Area in the sidebar; the Census Year filter does not apply (2023 only).</div>",
        unsafe_allow_html=True)


def fmt_n(v: float | None) -> str:
    if v is None or pd.isna(v):
        return "n/a"
    return f"{v / 1e6:.2f}M" if v >= 1e6 else (f"{v / 1e3:,.1f}K" if v >= 1e4 else f"{v:,.0f}")


def unit_bar(df: pd.DataFrame, value: str = "value", label: str = "pct", title: str = "", x_title: str = "",
             color: str = "#0B5D3B", highest_first: bool = True):
    """Horizontal bar of units; more than 30 units -> the 15 highest and 15 lowest. Returns (fig, title_suffix)."""
    from charts.common import bar_chart
    d = df.dropna(subset=[value]).sort_values(value)
    note = ""
    if len(d) > 30:
        d = pd.concat([d.head(15), d.tail(15)])
        note = " (15 highest and 15 lowest shown)"
    fig = bar_chart(d, x=value, y="Unit", orientation="h", label=label, height=max(320, 24 * len(d) + 90))
    fig.update_traces(marker_color=color)
    fig.update_yaxes(title="", categoryorder="array", categoryarray=d.Unit.tolist())
    fig.update_xaxes(title=x_title)
    return fig, note


def extremes(df: pd.DataFrame, value: str = "value") -> tuple:
    d = df.dropna(subset=[value]).sort_values(value)
    return (d.iloc[-1], d.iloc[0]) if len(d) else (None, None)


# ── Welfare Index (same nine components and min–max scoring as the Power BI dashboard) ───────────────
WELFARE = [  # (indicator, label, higher_is_better)
    ("lit10", "Literacy 10+", True),
    ("ever_attended516", "Ever attended school (5–16)", True),
    ("enrol:Primary", "Primary enrolment (5–16)", True),
    ("light_elec", "Electricity for lighting", True),
    ("disab:Disability", "People with a disability", False),
    ("hhtype:Kacha", "Kacha homes", False),
    ("toilet_none", "No toilet", False),
    ("fuel_wood", "Firewood for cooking", False),
    ("no_kitchen", "No kitchen", False),
]


@st.cache_data(show_spinner=False)
def welfare(level: str, area: str = "Total") -> pd.DataFrame:
    """Index for every district (level='district') or tehsil (level='tehsil') in Pakistan, scored against all units
    of that level: each component 0–100 (best unit = 100), index = average of the nine (0–100).
    Power BI showed the sum of the nine scores (0–900); the ranking is the same."""
    d = data()
    d = d[(d.area == area) & (d.sex == "All") & d.tehsil.notna() & d.indicator.isin([w[0] for w in WELFARE])]
    keys = ["province", "district"] + (["tehsil"] if level == "tehsil" else [])
    g = d.groupby(keys + ["indicator"])[["num", "den"]].sum(min_count=1).reset_index()
    g["v"] = 100 * g.num / g.den
    w = g.pivot_table(index=keys, columns="indicator", values="v").reset_index()
    for ind, lab, good in WELFARE:
        if ind not in w:
            continue
        lo, hi = w[ind].min(), w[ind].max()
        sc = 100 * (w[ind] - lo) / (hi - lo) if hi > lo else 100.0
        w[f"score:{lab}"] = sc if good else 100 - sc
    sc_cols = [c for c in w.columns if c.startswith("score:")]
    w["Welfare index"] = w[sc_cols].mean(axis=1, skipna=True)
    w["Rank"] = w["Welfare index"].rank(ascending=False, method="min").astype("Int64")
    w["Of"] = len(w)
    w["Unit"] = (w.tehsil + " (" + w.district + ")") if level == "tehsil" else (w.district + " (" + w.province.map(PROV_SHORT) + ")")
    return w.rename(columns={ind: lab for ind, lab, _ in WELFARE})


# ── Maps (tehsil shapes from geoBoundaries ADM3, the layer the Power BI map uses; districts = union of tehsils) ──
@st.cache_data(show_spinner=False)
def _geo(level: str) -> dict:
    import json
    name = "pk_tehsils_2023.geojson" if level == "tehsil" else "pk_districts_2023.geojson"
    with open(os.path.join(ROOT, "assets", name), encoding="utf-8") as fh:
        return json.load(fh)


@st.cache_data(show_spinner=False)
def _links() -> pd.DataFrame:
    return pd.read_csv(os.path.join(ROOT, "assets", "tehsil_shape_map.csv"))


def map_frame(ind: str, level: str, sex: str = "All", area: str | None = None, count: bool = False) -> pd.DataFrame:
    """Values per map shape: key, value, name. Tehsils sharing one shape are combined. A selected tehsil is shown
    among all tehsils of its district."""
    sc = scope()
    d = data()
    d = d[(d.indicator == ind) & (d.area == (area or sc["area"])) & (d.sex == sex) & d.tehsil.notna()]
    if sc.get("district"):
        d = d[d.district == sc["district"]]
    elif sc.get("provinces"):
        d = d[d.province.isin(sc["provinces"])]
    if d.empty:
        return pd.DataFrame(columns=["key", "value", "name"])
    if level == "tehsil":
        d = d.merge(_links()[["district", "tehsil", "shapeID"]], on=["district", "tehsil"], how="inner")
        g = d.groupby("shapeID").agg(num=("num", "sum"), den=("den", "sum"), name=("tehsil", lambda s: " · ".join(sorted(set(s)))),
                                      dist=("district", "first")).reset_index().rename(columns={"shapeID": "key"})
        g["name"] = g.name + " (" + g.dist + ")"
    else:
        g = d.groupby("district").agg(num=("num", "sum"), den=("den", "sum")).reset_index()
        g["key"] = g["name"] = g.district
    g["value"] = g.num if count or not (g.den > 0).any() else 100 * g.num / g.den.where(g.den > 0)
    return g[["key", "value", "name"]]


def choropleth(df: pd.DataFrame, level: str, label: str, fmt: str = ".1f", reverse: bool = False, height: int = 560):
    import plotly.graph_objects as go
    scale = [[0, "#FDF2E9"], [0.35, "#F4B183"], [0.7, "#C2571A"], [1, "#6B2A0A"]] if reverse else \
            [[0, "#E8F5EE"], [0.35, "#8FD3B0"], [0.7, "#1F8F5F"], [1, "#064E3B"]]
    d = df.dropna(subset=["value"])
    fig = go.Figure(go.Choropleth(
        geojson=_geo(level), featureidkey="properties.key", locations=d.key, z=d.value, text=d.name,
        colorscale=scale, marker_line_color="#FFFFFF", marker_line_width=0.4,
        colorbar=dict(title=label, thickness=12, len=0.75),
        hovertemplate="<b>%{text}</b><br>" + label + ": %{z:" + fmt + "}<extra></extra>"))
    fig.update_geos(fitbounds="locations", visible=False, projection_type="mercator")
    fig.update_layout(height=height, margin=dict(l=0, r=0, t=0, b=0), dragmode=False)
    return fig


def map_section(options: dict, key: str, title_word: str = "", default_level: str | None = None) -> None:
    """Selector + map. options: label -> (indicator, reverse_colours, is_count[, sex])."""
    from charts.common import chart_box
    from components.cards import section_header
    s = scope()
    if s["empty"]:
        return
    section_header("MAP", "Map", "By district or tehsil; a selected tehsil is outlined in orange among its district's tehsils")
    c1, c2 = st.columns([3, 2])
    with c1:
        lab = st.selectbox("Show on the map", list(options), key=f"map_ind_{key}")
    with c2:
        if s["level"] in ("pakistan", "provinces"):
            level = st.radio("Map by", ["District", "Tehsil"], horizontal=True, key=f"map_lvl_{key}",
                             index=0 if (default_level or "District") == "District" else 1).lower()
        else:
            level = "tehsil"
    ind, rev, is_count = options[lab][:3]
    sex = options[lab][3] if len(options[lab]) > 3 else "All"
    d = map_frame(ind, level, sex=sex, count=is_count)
    if d.empty:
        st.info("No data to map for this selection.")
        return
    fig = choropleth(d, level, lab, fmt=",.0f" if is_count else ".1f", reverse=rev)
    if s["tehsil"]:                                   # outline the selected tehsil
        import plotly.graph_objects as go
        sel = _links()
        sel = sel[(sel.district == s["district"]) & (sel.tehsil == s["tehsil"])].shapeID.tolist()
        fig.add_trace(go.Choropleth(geojson=_geo("tehsil"), featureidkey="properties.key", locations=sel, z=[0] * len(sel),
                                    colorscale=[[0, "rgba(0,0,0,0)"], [1, "rgba(0,0,0,0)"]], showscale=False,
                                    marker_line_color="#E07A1F", marker_line_width=3, hoverinfo="skip"))
    hi = d.sort_values("value").dropna().iloc[-1]
    lo = d.sort_values("value").dropna().iloc[0]
    chart_box(fig, f"{lab} by {level}, {s['district'] or s['label']}: highest {hi['name']} "
                   f"({format(hi.value, ',.0f' if is_count else '.1f')}), lowest {lo['name']} "
                   f"({format(lo.value, ',.0f' if is_count else '.1f')})")
