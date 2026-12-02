"""07. Housing & Amenities — 1998 only."""

import streamlit as st
from components.topbar import render_topbar
from components.cards import kpi_card, caveat_banner
from utils.db import run_query
from utils.labels import (
    PROVINCE_LABELS, URBAN_LABELS, OWNERSHIPD_LABELS,
    WATSUP_LABELS, FUELCOOK_LABELS, WALL_LABELS, ROOF_LABELS,
)
from ui.theme import URBAN_COLORS
from charts.common import bar_chart, donut_chart, chart_box

render_topbar(
    title="Housing & Amenities (1998)",
    subtitle="House ownership, electricity, water supply, cooking fuel, and construction quality",
)

caveat_banner("<b>1998 Only:</b> Housing and amenity data is available exclusively in the 1998 census.")

# 1. KPI Cards (1998)
kpi_df = run_query("""
    SELECT
        100.0 * SUM(CASE WHEN ELECTRIC = 1 THEN PERWT ELSE 0 END)
            / NULLIF(SUM(CASE WHEN ELECTRIC IN (1, 2) THEN PERWT ELSE 0 END), 0) AS elec_pct,
        100.0 * SUM(CASE WHEN OWNERSHIPD = 100 THEN PERWT ELSE 0 END)
            / NULLIF(SUM(CASE WHEN OWNERSHIPD IN (100, 210, 250) THEN PERWT ELSE 0 END), 0) AS owned_pct,
        100.0 * SUM(CASE WHEN WATSUP = 11 THEN PERWT ELSE 0 END)
            / NULLIF(SUM(CASE WHEN WATSUP IN (11, 14, 20) THEN PERWT ELSE 0 END), 0) AS piped_in_pct,
        100.0 * SUM(CASE WHEN FUELCOOK = 30 THEN PERWT ELSE 0 END)
            / NULLIF(SUM(CASE WHEN FUELCOOK IN (30, 42, 51, 70) THEN PERWT ELSE 0 END), 0) AS gas_pct,
        100.0 * SUM(CASE WHEN WALL = 501 THEN PERWT ELSE 0 END)
            / NULLIF(SUM(CASE WHEN WALL IN (340, 501, 515, 600) THEN PERWT ELSE 0 END), 0) AS pucca_wall_pct
    FROM census
    WHERE YEAR = 1998
""").iloc[0]

c1, c2, c3, c4, c5 = st.columns(5)
with c1:
    kpi_card("Electricity Access", f"{kpi_df['elec_pct']:.1f}%", "1998 population")
with c2:
    kpi_card("Owned Houses", f"{kpi_df['owned_pct']:.1f}%", "vs rented / rent-free")
with c3:
    kpi_card("Piped Water Inside", f"{kpi_df['piped_in_pct']:.1f}%", "1998 population")
with c4:
    kpi_card("Gas Cooking Fuel", f"{kpi_df['gas_pct']:.1f}%", "1998 population")
with c5:
    kpi_card("Pucca Brick/Cement Wall", f"{kpi_df['pucca_wall_pct']:.1f}%", "1998 population")

st.markdown("<br>", unsafe_allow_html=True)

# Row 1: Electricity by Province & Area + Ownership Donut
col1, col2 = st.columns(2)

with col1:
    elec_df = run_query("""
        SELECT GEOLEV1, URBAN,
               100.0 * SUM(CASE WHEN ELECTRIC = 1 THEN PERWT ELSE 0 END) / SUM(PERWT) AS elec_pct
        FROM census
        WHERE YEAR = 1998 AND ELECTRIC IN (1, 2)
        GROUP BY GEOLEV1, URBAN
        ORDER BY GEOLEV1, URBAN
    """)
    elec_df["Province"] = elec_df["GEOLEV1"].map(PROVINCE_LABELS)
    elec_df["Area"] = elec_df["URBAN"].map(URBAN_LABELS)
    fig1 = bar_chart(elec_df, x="Province", y="elec_pct", color="Area", color_discrete_map=URBAN_COLORS)
    fig1.update_layout(xaxis_title="", yaxis_title="Electricity Access (%)")
    chart_box(fig1, "Electricity Access (%) by Province & Area")

with col2:
    own_df = run_query("""
        SELECT OWNERSHIPD, SUM(PERWT) / 1e6 AS pop_m
        FROM census
        WHERE YEAR = 1998 AND OWNERSHIPD IN (100, 210, 250)
        GROUP BY OWNERSHIPD
    """)
    own_df["Tenure"] = own_df["OWNERSHIPD"].map(OWNERSHIPD_LABELS)
    fig2 = donut_chart(own_df, names="Tenure", values="pop_m")
    chart_box(fig2, "House Ownership Split (1998)")

# Row 2: Water Supply + Cooking Fuel
col3, col4 = st.columns(2)

with col3:
    wat_df = run_query("""
        SELECT URBAN, WATSUP, SUM(PERWT) AS pop
        FROM census
        WHERE YEAR = 1998 AND WATSUP IN (11, 14, 20)
        GROUP BY URBAN, WATSUP
    """)
    wat_df["Area"] = wat_df["URBAN"].map(URBAN_LABELS)
    wat_df["Water Source"] = wat_df["WATSUP"].map(WATSUP_LABELS)
    wat_df["Share (%)"] = wat_df.groupby("URBAN")["pop"].transform(lambda s: 100.0 * s / s.sum())
    fig3 = bar_chart(wat_df, x="Area", y="Share (%)", color="Water Source", barmode="stack")
    fig3.update_layout(xaxis_title="", yaxis_title="Share (%)")
    chart_box(fig3, "Water Supply (%) by Urban/Rural")

with col4:
    fuel_df = run_query("""
        SELECT URBAN, FUELCOOK, SUM(PERWT) AS pop
        FROM census
        WHERE YEAR = 1998 AND FUELCOOK IN (30, 42, 51, 70)
        GROUP BY URBAN, FUELCOOK
    """)
    fuel_df["Area"] = fuel_df["URBAN"].map(URBAN_LABELS)
    fuel_df["Fuel"] = fuel_df["FUELCOOK"].map(FUELCOOK_LABELS)
    fuel_df["Share (%)"] = fuel_df.groupby("URBAN")["pop"].transform(lambda s: 100.0 * s / s.sum())
    fig4 = bar_chart(fuel_df, x="Area", y="Share (%)", color="Fuel", barmode="stack")
    fig4.update_layout(xaxis_title="", yaxis_title="Share (%)")
    chart_box(fig4, "Cooking Fuel (%) by Urban/Rural")

# Row 3: Wall Material + Roof Material
col5, col6 = st.columns(2)

with col5:
    wall_df = run_query("""
        SELECT URBAN, WALL, SUM(PERWT) AS pop
        FROM census
        WHERE YEAR = 1998 AND WALL IN (340, 501, 515, 600)
        GROUP BY URBAN, WALL
    """)
    wall_df["Area"] = wall_df["URBAN"].map(URBAN_LABELS)
    wall_df["Wall"] = wall_df["WALL"].map(WALL_LABELS)
    wall_df["Share (%)"] = wall_df.groupby("URBAN")["pop"].transform(lambda s: 100.0 * s / s.sum())
    fig5 = bar_chart(wall_df, x="Area", y="Share (%)", color="Wall", barmode="stack")
    fig5.update_layout(xaxis_title="", yaxis_title="Share (%)")
    chart_box(fig5, "Wall Material (%) by Urban/Rural")

with col6:
    roof_df = run_query("""
        SELECT URBAN, ROOF, SUM(PERWT) AS pop
        FROM census
        WHERE YEAR = 1998 AND ROOF IN (12, 13, 42, 80)
        GROUP BY URBAN, ROOF
    """)
    roof_df["Area"] = roof_df["URBAN"].map(URBAN_LABELS)
    roof_df["Roof"] = roof_df["ROOF"].map(ROOF_LABELS)
    roof_df["Share (%)"] = roof_df.groupby("URBAN")["pop"].transform(lambda s: 100.0 * s / s.sum())
    fig6 = bar_chart(roof_df, x="Area", y="Share (%)", color="Roof", barmode="stack")
    fig6.update_layout(xaxis_title="", yaxis_title="Share (%)")
    chart_box(fig6, "Roof Material (%) by Urban/Rural")
