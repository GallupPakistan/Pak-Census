"""'Long view' charts: 1973-1998 census sample estimates joined with official PBS 2017 & 2023 figures.

Both halves follow the sidebar's province and urban/rural filters. The PBS half is restricted to the
same territory as the census samples (Islamabad counted in Punjab; ex-FATA districts excluded), so the
line is as like-for-like as published tables allow. Definitions still differ between censuses; each
chart's caveat says where.
"""

from __future__ import annotations

from typing import Callable

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from charts.common import chart_box, _tmpl
from utils import pbs
from utils.db import run_query

SERIES_COLORS = ["#0B5D3B", "#E07A5F", "#1F6F8B", "#F2A03D", "#7C3AED", "#8A94A6"]
YEARS = ["1973", "1981", "1998", "2017", "2023"]


def long_view_figure(df: pd.DataFrame, fmt: str = "pct", y_title: str = "", height: int = 400,
                     colors: dict | None = None) -> go.Figure:
    """df columns: Year (str), Series, value, Source ('Sample' | 'PBS')."""
    fig = go.Figure()
    present = [y for y in YEARS if y in set(df["Year"])]
    for i, (name, g) in enumerate(df.groupby("Series", sort=False)):
        g = g.set_index("Year").reindex(present).reset_index()
        col = (colors or {}).get(name, SERIES_COLORS[i % len(SERIES_COLORS)])
        symbols = ["diamond" if s == "PBS" else "circle" for s in g["Source"].fillna("Sample")]
        fig.add_trace(go.Scatter(
            x=g["Year"], y=g["value"], name=name, mode="lines+markers+text", connectgaps=True,
            line=dict(color=col, width=2.5), marker=dict(size=10, symbol=symbols, color=col,
                                                         line=dict(color="white", width=1)),
            texttemplate=_tmpl(fmt, "y"), textposition=("bottom center" if i % 2 else "top center"),
            textfont=dict(size=10, color=col),
            cliponaxis=False,
        ))
    if "1998" in present and "2017" in present:
        fig.add_vrect(x0=present.index("1998") + 0.5, x1=len(present) - 0.5, fillcolor="#F7B11B",
                      opacity=0.07, line_width=0)
        fig.add_annotation(x=present.index("1998") + 0.5, y=1.07, yref="paper", xanchor="left", showarrow=False,
                           text="◆ official PBS tables", font=dict(size=10, color="#8A6D1D"))
        fig.add_annotation(x=present.index("1998") + 0.5, y=1.07, yref="paper", xanchor="right", showarrow=False,
                           text="● census sample (weighted) ", font=dict(size=10, color="#64748B"))
    fig.update_xaxes(type="category", categoryorder="array", categoryarray=present, title=None)
    fig.update_yaxes(title=y_title, rangemode="tozero")
    fig.update_layout(height=height, legend=dict(orientation="h", yanchor="top", y=-0.15, xanchor="center", x=0.5),
                      margin=dict(t=40))
    return fig


def long_view(specs: list[dict], flt: dict, title: Callable[[pd.DataFrame], str] | str,
              fmt: str = "pct", y_title: str = "", caveat: str = "", height: int = 400,
              colors: dict | None = None) -> pd.DataFrame:
    """Render a long-view chart.

    specs: [{"name": str, "sql": SQL expression for the IPUMS weighted value or None,
             "pbs": PBS indicator key or callable(year, provinces, area) -> value, "sex": "All"|"Male"|"Female",
             "area": "Total"|"Urban"|"Rural" (default: sidebar urban filter)}]
    flt: get_filter_clauses(use_year=False) result (province/urban filters, all years).
    """
    rows = []
    sql_specs = [(i, s) for i, s in enumerate(specs) if s.get("sql")]
    if sql_specs:
        sel = ", ".join(f"{s['sql']} AS s{i}" for i, s in sql_specs)
        mdf = run_query(f"SELECT YEAR, {sel} FROM census {flt['where']} GROUP BY YEAR ORDER BY YEAR")
        for i, s in sql_specs:
            for _, r in mdf.iterrows():
                if pd.notna(r[f"s{i}"]):
                    rows.append({"Year": str(int(r["YEAR"])), "Series": s["name"], "value": float(r[f"s{i}"]),
                                 "Source": "Sample"})
    provs = pbs.map_provinces(flt.get("provinces"))
    for s in specs:
        key = s.get("pbs")
        if not key:
            continue
        area = s.get("area") or pbs.to_area(flt.get("urban", "All"))
        for y in pbs.YEARS:
            if callable(key):
                v = key(y, provs, area)
            else:
                v = pbs.value(key, y, provinces=provs, area=area, sex=s.get("sex", "All"), comparable=True)
            if v is not None and pd.notna(v):
                rows.append({"Year": str(y), "Series": s["name"], "value": float(v), "Source": "PBS"})
    df = pd.DataFrame(rows)
    if df.empty:
        st.info("No data for the current filters.")
        return df
    order = [s["name"] for s in specs]
    df["Series"] = pd.Categorical(df["Series"], categories=order, ordered=True)
    df = df.sort_values(["Series", "Year"])
    fig = long_view_figure(df, fmt=fmt, y_title=y_title, height=height, colors=colors)
    t = title(df) if callable(title) else title
    chart_box(fig, t, note=pbs.LONG_NOTE)
    if caveat:
        st.caption(f"ℹ️ {caveat}")
    return df


def first_last(df: pd.DataFrame, series: str) -> tuple[float | None, float | None, str, str]:
    g = df[df["Series"] == series].sort_values("Year")
    if g.empty:
        return None, None, "", ""
    return g["value"].iloc[0], g["value"].iloc[-1], g["Year"].iloc[0], g["Year"].iloc[-1]
