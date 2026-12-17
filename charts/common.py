"""Reusable Plotly chart builders with consistent styling and fixed colour maps."""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from ui.theme import COLORS, SEX_COLORS


SOURCE = "Source: Gallup Pakistan analysis of IPUMS-International census microdata"
W_PERSON = "Weighted estimate · person weight (PERWT)"
W_HOUSEHOLD = "Weighted estimate · household weight (HHWT)"
UNWEIGHTED = "Unweighted · raw sample records"
OFFICIAL = "Official PBS census figures (published tables) — not computed from the sample"


def _empty_fig(height: int = 360, msg: str = "No data for this selection") -> go.Figure:
    fig = go.Figure()
    fig.add_annotation(text=msg, x=0.5, y=0.5, xref="paper", yref="paper", showarrow=False, font=dict(size=14, color="#64748B"))
    fig.update_layout(height=height, xaxis_visible=False, yaxis_visible=False)
    return fig


def _safe_chart(builder):
    """Chart builders return an empty 'No data' figure instead of crashing when a filter (e.g. one district) leaves
    too little data for the chart."""
    import functools

    @functools.wraps(builder)
    def wrapper(*args, **kwargs):
        try:
            df = args[0] if args else kwargs.get("df")
            if isinstance(df, pd.DataFrame) and df.empty:
                return _empty_fig(kwargs.get("height", 360))
            return builder(*args, **kwargs)
        except Exception:
            return _empty_fig(kwargs.get("height", 360))
    return wrapper

# Data-label formats. "pct" for shares/rates, "M" for millions, "num" for ratios/averages.
_FMT = {
    "pct": ":.1f}%", "pct0": ":.0f}%", "M": ":.1f}M", "M2": ":.2f}M", "num": ":.1f}",
    "num2": ":.2f}", "int": ":,.0f}", "pct2": ":.2f}%", "pp": ":+.1f} pts", "pa": ":.2f}%", "K": ":,.0f}K",
}


def _tmpl(fmt: str, var: str) -> str:
    return "%{" + var + _FMT.get(fmt, _FMT["num"])


def infer_fmt(col: str) -> str:
    c = col.lower()
    if any(k in c for k in ("%", "pct", "share", "rate", "lfpr")):
        return "pct"
    if c.endswith("_m") or "million" in c or "(m)" in c:
        return "M"
    return "num"


def fig_to_frame(fig: go.Figure) -> pd.DataFrame:
    """Flatten the plotted values of a figure into a tidy table (for the CSV download)."""
    rows = []
    for t in fig.data:
        name = getattr(t, "name", None) or ""
        kind = t.type
        if kind in ("bar", "scatter"):
            if getattr(t, "fill", None) == "toself" or (getattr(t, "mode", "") == "lines" and getattr(t, "showlegend", True) is False):
                continue  # map polygons and dumbbell connectors
            xs = list(t.x) if t.x is not None else []
            ys = list(t.y) if t.y is not None else []
            if getattr(t, "customdata", None) is not None and kind == "bar" and t.orientation == "h":
                try:
                    xs = [float(c) if not hasattr(c, "__len__") else float(c[0]) for c in t.customdata]
                except Exception:
                    pass
            for i in range(max(len(xs), len(ys))):
                rows.append({"series": name, "x": xs[i] if i < len(xs) else None, "y": ys[i] if i < len(ys) else None})
        elif kind == "heatmap":
            z = t.z if t.z is not None else []
            for i, yv in enumerate(t.y if t.y is not None else range(len(z))):
                for j, xv in enumerate(t.x if t.x is not None else range(len(z[i]))):
                    rows.append({"series": "", "x": xv, "y": yv, "value": z[i][j]})
        elif kind in ("treemap", "pie"):
            labels = list(t.labels) if t.labels is not None else []
            values = list(t.values) if t.values is not None else []
            for lab, val in zip(labels, values):
                rows.append({"series": name, "x": lab, "y": val})
    df = pd.DataFrame(rows)
    if not df.empty and df["series"].eq("").all():
        df = df.drop(columns="series")
    return df


# Plotly maps always fetch a base-map file (world_110m.json) even when the base map is hidden. An empty one is passed
# inline as a data: URL (the "#" turns the file name Plotly appends into a fragment), so no server path or CDN is needed.
import urllib.parse as _up
_TOPO_URL = "data:application/json," + _up.quote('{"type":"Topology","objects":{' + ",".join(
    f'"{k}":{{"type":"GeometryCollection","geometries":[]}}' for k in
    ["coastlines", "land", "ocean", "lakes", "rivers", "countries", "subunits"]) + '},"arcs":[]}') + "#"


def chart_box(fig: go.Figure, title: str, note: str = W_PERSON, district: str | None = None) -> None:
    """Render a chart inside a bordered container with an insight title and a CSV download (note kept for callers, not shown).
    district: a neutral title used when the sidebar district filter is on, because the insight title compares provinces."""
    if district and st.session_state.get("_district_active") and st.session_state.get("_district_banner"):
        _b = st.session_state["_district_banner"]
        _t = st.session_state.get("_pbs_tehsil")
        title = f"{_b['district']}{' · ' + _t if _t else ''} district: {district}"
    import re as _re
    title = _re.sub(r"(?<![\w.])(nan|inf|None)%?(?!\w)", "n/a", str(title))   # missing values in an insight title
    fig.update_layout(title_text="", margin=dict(l=16, r=16, t=24, b=65))
    if not any(t.type in ("treemap", "pie") for t in fig.data):
        fig.update_xaxes(automargin=True)
        fig.update_yaxes(automargin=True)
    with st.container(border=True):
        st.markdown(f'<div class="chart-title">{title}</div>', unsafe_allow_html=True)
        import uuid
        st.plotly_chart(fig, use_container_width=True, theme=None, config={"topojsonURL": _TOPO_URL}, key=f"cb_{uuid.uuid4().hex}")
        _, c2 = st.columns([4, 1])
        with c2:
            try:
                data = fig_to_frame(fig)
            except Exception:
                data = pd.DataFrame()
            if not data.empty:
                import re
                fname = re.sub(r"[^A-Za-z0-9]+", "_", title)[:60].strip("_").lower() or "chart"
                kwargs = dict(label="⬇ CSV", data=data.to_csv(index=False).encode("utf-8"),
                              file_name=f"{fname}.csv", mime="text/csv", help="Download the numbers in this chart")
                try:
                    st.download_button(**kwargs, on_click="ignore")
                except TypeError:
                    st.download_button(**kwargs)


def _pad_range(fig: go.Figure, values, axis: str) -> None:
    """Leave head-room so outside labels are not clipped."""
    try:
        vmax = float(pd.Series(values).max())
        vmin = float(pd.Series(values).min())
    except Exception:
        return
    lo = min(0.0, vmin * 1.25)
    hi = max(0.0, vmax * 1.18)
    if hi > lo:
        (fig.update_xaxes if axis == "x" else fig.update_yaxes)(range=[lo, hi])


@_safe_chart
def bar_chart(
    df: pd.DataFrame,
    x: str,
    y: str,
    color: str | None = None,
    title: str = "",
    barmode: str = "group",
    orientation: str = "v",
    color_discrete_map: dict | None = None,
    height: int = 380,
    label: str | None = None,
) -> go.Figure:
    """Themed bar chart with data labels (format inferred from the value column or given via label)."""
    fig = px.bar(
        df, x=x, y=y, color=color, title=title,
        barmode=barmode, orientation=orientation,
        color_discrete_map=color_discrete_map, height=height,
    )
    # Census years must be categorical, otherwise Plotly draws a continuous axis (1973, 1989, 1997...)
    if x.lower() in ("year", "years"):
        fig.update_xaxes(type="category", categoryorder="category ascending")
    if y.lower() in ("year", "years"):
        fig.update_yaxes(type="category", categoryorder="category ascending")
    val_axis = "x" if orientation == "h" else "y"
    val_col = x if orientation == "h" else y
    fmt = label or infer_fmt(val_col)
    stacked = barmode in ("stack", "relative")
    fig.update_traces(
        texttemplate=_tmpl(fmt, val_axis),
        textposition="inside" if stacked else "outside",
        insidetextanchor="middle", cliponaxis=False, textfont_size=11,
    )
    if stacked:
        fig.update_traces(textangle=0)
    fig.update_layout(uniformtext=dict(minsize=9, mode="hide"),
                      legend=dict(orientation="h", yanchor="top", y=-0.2, xanchor="center", x=0.5))
    if not stacked:
        _pad_range(fig, df[val_col], val_axis)
    return fig


@_safe_chart
def line_chart(
    df: pd.DataFrame,
    x: str,
    y: str,
    color: str | None = None,
    title: str = "",
    markers: bool = True,
    color_discrete_map: dict | None = None,
    height: int = 380,
    label: str | None = None,
) -> go.Figure:
    """Themed line chart with a data label on every point."""
    fig = px.line(
        df, x=x, y=y, color=color, title=title,
        markers=markers, color_discrete_map=color_discrete_map, height=height,
    )
    if x.lower() in ("year", "years"):
        fig.update_xaxes(type="category")
    fmt = label or infer_fmt(y)
    fig.update_traces(mode="lines+markers+text", texttemplate=_tmpl(fmt, "y"),
                      textposition="top center", textfont_size=10, cliponaxis=False)
    fig.update_layout(legend=dict(orientation="h", yanchor="top", y=-0.2, xanchor="center", x=0.5))
    return fig


@_safe_chart
def stacked_share_bar(
    df: pd.DataFrame,
    cat: str,
    group: str,
    value: str,
    order: list | None = None,
    color_discrete_map: dict | None = None,
    orientation: str = "h",
    height: int = 360,
) -> go.Figure:
    """100% stacked bar: share of `group` categories within each `cat`, labelled in %."""
    d = df.copy()
    d["Share (%)"] = d.groupby(cat)[value].transform(lambda s: 100.0 * s / s.sum())
    if orientation == "h":
        fig = bar_chart(d, x="Share (%)", y=cat, color=group, barmode="stack", orientation="h",
                        color_discrete_map=color_discrete_map, height=height, label="pct0")
    else:
        fig = bar_chart(d, x=cat, y="Share (%)", color=group, barmode="stack",
                        color_discrete_map=color_discrete_map, height=height, label="pct0")
    if order:
        fig.data = tuple(sorted(fig.data, key=lambda t: order.index(t.name) if t.name in order else 99))
    fig.update_layout(legend_title_text="")
    return fig


@_safe_chart
def donut_chart(
    df: pd.DataFrame,
    names: str,
    values: str,
    color_discrete_map: dict | None = None,
    height: int = 380,
) -> go.Figure:
    """Create a clean, themed Plotly donut chart."""
    fig = px.pie(
        df, names=names, values=values, hole=0.52,
        color=names if color_discrete_map else None,
        color_discrete_map=color_discrete_map, height=height,
    )
    fig.update_traces(textposition="inside", textinfo="percent+label")
    return fig


@_safe_chart
def population_pyramid(
    df: pd.DataFrame,
    age_col: str = "age_group",
    male_col: str = "Male",
    female_col: str = "Female",
    height: int = 440,
) -> go.Figure:
    """Population pyramid (millions) with absolute tick labels and value labels."""
    import math
    max_val = max(float(df[male_col].max()), float(df[female_col].max()), 1e-6)
    raw = max_val / 3
    mag = 10 ** math.floor(math.log10(raw))
    step = next(m * mag for m in (1, 2, 2.5, 5, 10) if m * mag >= raw)
    n = int(max_val // step) + 2
    ticks = [i * step for i in range(-n, n + 1)]
    dec = 0 if step >= 1 else (1 if step >= 0.1 else 2)
    tick_text = [f"{abs(t):.{dec}f}M" for t in ticks]
    lab = ".1f" if max_val >= 1 else ".2f"

    fig = go.Figure()
    fig.add_trace(go.Bar(
        y=df[age_col], x=-df[male_col], name="Male", orientation="h",
        marker_color=SEX_COLORS["Male"], customdata=df[male_col],
        text=df[male_col], texttemplate="%{customdata:" + lab + "}", textposition="outside",
        hovertemplate="%{y} | Male: %{customdata:.2f}M<extra></extra>",
    ))
    fig.add_trace(go.Bar(
        y=df[age_col], x=df[female_col], name="Female", orientation="h",
        marker_color=SEX_COLORS["Female"], customdata=df[female_col],
        texttemplate="%{customdata:" + lab + "}", textposition="outside",
        hovertemplate="%{y} | Female: %{customdata:.2f}M<extra></extra>",
    ))
    fig.update_traces(textfont_size=9, cliponaxis=False)
    fig.update_layout(
        barmode="relative", bargap=0.08, height=height,
        xaxis=dict(title="Population (Millions)", tickvals=ticks, ticktext=tick_text,
                   range=[-max_val * 1.25, max_val * 1.25]),
        yaxis=dict(title="Age Group", type="category", categoryorder="array", categoryarray=df[age_col].tolist()),
    )
    return fig


@_safe_chart
def dumbbell_chart(
    df: pd.DataFrame,
    y_col: str,
    x1_col: str,
    x2_col: str,
    name1: str = "1973",
    name2: str = "1998",
    color1: str = "#8A94A6",
    color2: str = "#0B5D3B",
    x_title: str = "Value (%)",
    height: int = 380,
    label: str = "pct",
) -> go.Figure:
    """Horizontal dumbbell chart comparing two states/years, with value labels on both ends."""
    fig = go.Figure()
    for _, r in df.iterrows():
        fig.add_trace(go.Scatter(
            x=[r[x1_col], r[x2_col]], y=[r[y_col], r[y_col]],
            mode="lines", line=dict(color="#CBD5E1", width=3), showlegend=False, hoverinfo="skip",
        ))
    left_is_1 = (df[x1_col] <= df[x2_col]).tolist()
    fig.add_trace(go.Scatter(
        x=df[x1_col], y=df[y_col], mode="markers+text", name=name1,
        marker=dict(size=12, color=color1), texttemplate=_tmpl(label, "x"),
        textposition=["middle left" if l else "middle right" for l in left_is_1], textfont_size=10,
        hovertemplate="%{y} (" + name1 + "): %{x:.1f}<extra></extra>",
    ))
    fig.add_trace(go.Scatter(
        x=df[x2_col], y=df[y_col], mode="markers+text", name=name2,
        marker=dict(size=12, color=color2), texttemplate=_tmpl(label, "x"),
        textposition=["middle right" if l else "middle left" for l in left_is_1], textfont_size=10,
        hovertemplate="%{y} (" + name2 + "): %{x:.1f}<extra></extra>",
    ))
    lo = float(min(df[x1_col].min(), df[x2_col].min()))
    hi = float(max(df[x1_col].max(), df[x2_col].max()))
    pad = (hi - lo) * 0.18 + 1
    fig.update_layout(xaxis_title=x_title, yaxis_title="", height=height, xaxis_range=[lo - pad, hi + pad])
    return fig


@_safe_chart
def heatmap_chart(
    df: pd.DataFrame,
    x: str,
    y: str,
    z: str,
    color_scale: str = "Greens",
    height: int = 380,
    text_fmt: str = ".1f",
) -> go.Figure:
    """Create a clean annotated heatmap (every cell labelled)."""
    piv = df.pivot(index=y, columns=x, values=z)
    fig = px.imshow(
        piv, text_auto=text_fmt, aspect="auto",
        color_continuous_scale=color_scale, height=height,
    )
    fig.update_xaxes(type="category")
    fig.update_yaxes(type="category")
    # Every cell is labelled, so the colour bar is not needed (it also squeezes narrow columns)
    fig.update_layout(coloraxis_showscale=False)
    return fig


_GEO_PATH = __import__("pathlib").Path(__file__).resolve().parent.parent / "assets" / "pk_divisions.geojson"


@st.cache_data(show_spinner=False)
def load_division_geojson() -> dict:
    """12 harmonized IPUMS divisions (built from district boundaries) + excluded areas."""
    import json
    return json.loads(_GEO_PATH.read_text(encoding="utf-8"))


def _rings(geom: dict) -> list[list]:
    if geom["type"] == "Polygon":
        return [geom["coordinates"][0]]
    return [poly[0] for poly in geom["coordinates"]]


@_safe_chart
def division_map(
    df: pd.DataFrame,
    value_col: str,
    value_label: str,
    hover_cols: dict | None = None,
    color_scale: str = "Greens",
    value_fmt: str = ".1f",
    height: int = 520,
) -> go.Figure:
    """Choropleth of the 12 harmonized divisions drawn as filled polygons.

    Drawn on plain x/y axes (not plotly geo) so it needs no internet base-map download.
    Areas outside the census sample are drawn in grey.
    """
    from plotly.colors import sample_colorscale

    gj = load_division_geojson()
    d = df.dropna(subset=[value_col]).copy()
    d["geo_id"] = d["GEOLEV2"].astype(int).astype(str)
    vals = d.set_index("geo_id")
    vmin, vmax = float(d[value_col].min()), float(d[value_col].max())
    span = (vmax - vmin) or 1.0
    scale = [[0, "#E8F5EE"], [0.5, "#34D399"], [1, "#064E3B"]] if color_scale == "Greens" else color_scale
    extra = [c for c in (hover_cols or {}) if c in d.columns and c != value_col]

    fig = go.Figure()
    lx, ly, lt, lc = [], [], [], []
    for f in gj["features"]:
        fid = f["id"]
        if fid == "excluded":
            fill, line, hover = "#E5E7EB", "#FFFFFF", "Not in IPUMS sample<br>(FATA, Gilgit-Baltistan, AJK)"
        elif fid in vals.index:
            r = vals.loc[fid]
            fill = sample_colorscale(scale, [(float(r[value_col]) - vmin) / span])[0]
            line = "#FFFFFF"
            parts = [f"<b>{r['Division']}</b>", f"{value_label}: {format(float(r[value_col]), value_fmt)}"]
            for c in extra:
                v = r[c]
                parts.append(f"{c}: {format(v, '.1f') if isinstance(v, (int, float)) else v}")
            hover = "<br>".join(parts)
            xy = f["properties"].get("label_xy")
            if xy:
                lx.append(xy[0]); ly.append(xy[1]); lt.append(format(float(r[value_col]), value_fmt))
                lc.append("#FFFFFF" if (float(r[value_col]) - vmin) / span > 0.6 else "#0F172A")
        else:
            fill, line, hover = "#F1F5F9", "#FFFFFF", "No data for current filters"
        for ring in _rings(f["geometry"]):
            xs, ys = zip(*ring)
            fig.add_trace(go.Scatter(
                x=xs, y=ys, mode="lines", fill="toself", fillcolor=fill,
                line=dict(color=line, width=1), hoveron="fills", text=hover,
                hovertemplate="%{text}<extra></extra>", showlegend=False,
            ))
    fig.add_trace(go.Scatter(
        x=lx, y=ly, mode="text", text=lt, textfont=dict(size=11, color=lc),
        hoverinfo="skip", showlegend=False,
    ))
    # Invisible marker trace that only carries the colour bar
    fig.add_trace(go.Scatter(
        x=[None], y=[None], mode="markers", showlegend=False, hoverinfo="skip",
        marker=dict(colorscale=scale, cmin=vmin, cmax=vmax, color=[vmin], showscale=True,
                    colorbar=dict(title=value_label, thickness=12, len=0.7)),
    ))
    fig.update_xaxes(visible=False)
    fig.update_yaxes(visible=False, scaleanchor="x", scaleratio=1.15)
    fig.update_layout(height=height, margin=dict(l=0, r=0, t=10, b=0), hovermode="closest")
    return fig


def division_areas() -> dict:
    """Approximate land area (km²) of each harmonized division, from the boundary file."""
    gj = load_division_geojson()
    return {int(f["id"]): f["properties"].get("area_km2") for f in gj["features"] if f["id"] != "excluded"}
