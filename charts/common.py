"""Reusable Plotly chart builders with consistent styling."""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from ui.theme import COLORS, SEX_COLORS


def donut_chart(
    df: pd.DataFrame,
    names: str,
    values: str,
    color_discrete_map: dict | None = None,
    height: int = 380,
) -> go.Figure:
    """Create a clean, themed Plotly donut chart."""
    fig = px.pie(
        df,
        names=names,
        values=values,
        hole=0.52,
        color=names if color_discrete_map else None,
        color_discrete_map=color_discrete_map,
        height=height,
    )
    fig.update_traces(textposition="inside", textinfo="percent+label")
    return fig


def area_chart(
    df: pd.DataFrame,
    x: str,
    y: str,
    color: str | None = None,
    height: int = 380,
) -> go.Figure:
    """Create a clean, themed Plotly area chart."""
    fig = px.area(df, x=x, y=y, color=color, markers=True, height=height)
    return fig


def chart_box(fig: go.Figure, title: str) -> None:
    """Render a chart inside a bordered container with a separate heading above."""
    st.markdown(f"**{title}**")
    fig.update_layout(title_text="", margin=dict(l=16, r=16, t=20, b=80))
    with st.container(border=True):
        st.plotly_chart(fig, use_container_width=True)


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
) -> go.Figure:
    """Create a clean, themed Plotly bar chart."""
    fig = px.bar(
        df,
        x=x,
        y=y,
        color=color,
        title=title,
        barmode=barmode,
        orientation=orientation,
        color_discrete_map=color_discrete_map,
        height=height,
    )
    fig.update_layout(title_font_size=15, title_font_color=COLORS["text"])
    return fig


def line_chart(
    df: pd.DataFrame,
    x: str,
    y: str,
    color: str | None = None,
    title: str = "",
    markers: bool = True,
    color_discrete_map: dict | None = None,
    height: int = 380,
) -> go.Figure:
    """Create a clean, themed Plotly line chart."""
    fig = px.line(
        df,
        x=x,
        y=y,
        color=color,
        title=title,
        markers=markers,
        color_discrete_map=color_discrete_map,
        height=height,
    )
    fig.update_layout(title_font_size=15, title_font_color=COLORS["text"])
    return fig


def population_pyramid(
    df: pd.DataFrame,
    age_col: str = "age_group",
    male_col: str = "Male",
    female_col: str = "Female",
    title: str = "Age–Sex Population Pyramid",
    height: int = 440,
) -> go.Figure:
    """Create a horizontal population pyramid (Male left, Female right)."""
    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            y=df[age_col],
            x=-df[male_col],
            name="Male",
            orientation="h",
            marker_color=SEX_COLORS["Male"],
            customdata=df[male_col],
            hovertemplate="%{y} | Male: %{customdata:,.0f}<extra></extra>",
        )
    )
    fig.add_trace(
        go.Bar(
            y=df[age_col],
            x=df[female_col],
            name="Female",
            orientation="h",
            marker_color=SEX_COLORS["Female"],
            customdata=df[female_col],
            hovertemplate="%{y} | Female: %{customdata:,.0f}<extra></extra>",
        )
    )
    fig.update_layout(
        title=title,
        title_font_size=15,
        barmode="relative",
        bargap=0.08,
        height=height,
        xaxis=dict(
            title="Weighted Population",
            tickformat=",.0f",
        ),
        yaxis=dict(title="Age Group", type="category", categoryorder="array", categoryarray=df[age_col].tolist()),
    )
    return fig
