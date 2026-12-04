"""Dynamic data-availability map (single source of truth) and cleaning helpers."""

import pandas as pd
import streamlit as st
from utils.db import run_query

ALL_YEARS = [1973, 1981, 1998]

TRACKED_VARS = [
    "URBAN", "GEOLEV1", "GEOLEV2", "AGE", "SEX", "MARST", "LIT",
    "EDUCPK", "RELATE", "RESIDENT",
    "OWNERSHIPD", "ELECTRIC", "WATSUP", "FUELCOOK", "WALL", "ROOF", "ROOMS", "KITCHEN", "BATH",
    "EMPSTAT", "LABFORCE", "CLASSWK", "HRSWORK1", "OCCISCO", "INDGEN",
]


@st.cache_data(show_spinner=False, ttl=3600)
def get_availability_map() -> dict[str, dict[int, bool]]:
    """Compute availability[variable][year] dynamically from the Parquet dataset."""
    selects = ["YEAR"]
    for col in TRACKED_VARS:
        if col == "AGE":
            selects.append("COUNT(CASE WHEN AGE IS NOT NULL AND AGE < 999 THEN 1 END) > 0 AS AGE")
        elif col == "HRSWORK1":
            selects.append("COUNT(CASE WHEN HRSWORK1 IS NOT NULL AND HRSWORK1 < 999 THEN 1 END) > 0 AS HRSWORK1")
        else:
            selects.append(f"COUNT({col}) > 0 AS {col}")
    selects.append("MAX(PERNUM) > 1 AS HOUSEHOLD_STRUCTURE")

    df = run_query(f"SELECT {', '.join(selects)} FROM census GROUP BY YEAR ORDER BY YEAR")
    avail: dict[str, dict[int, bool]] = {col: {} for col in TRACKED_VARS + ["HOUSEHOLD_STRUCTURE"]}
    for _, row in df.iterrows():
        yr = int(row["YEAR"])
        for col in avail:
            avail[col][yr] = bool(row[col])
    return avail


def get_available_years(required_vars: list[str], candidate_years: list[int] | None = None) -> list[int]:
    """Return sorted list of years where ALL required_vars are available."""
    avail = get_availability_map()
    years = candidate_years or ALL_YEARS
    return [y for y in years if all(avail.get(v, {}).get(y, False) for v in required_vars)]


def check_chart_availability(
    required_vars: list[str],
    selected_years: list[int],
) -> tuple[list[int], list[int]]:
    """Return (usable_years, excluded_years) for a chart given selected_years."""
    avail_years = set(get_available_years(required_vars, selected_years))
    usable = [y for y in selected_years if y in avail_years]
    excluded = [y for y in selected_years if y not in avail_years]
    return usable, excluded


def render_availability_note(required_vars: list[str], selected_years: list[int]) -> list[int]:
    """Check availability; show a compact info note if partial or unavailable. Returns usable years."""
    usable, excluded = check_chart_availability(required_vars, selected_years)
    if not usable:
        all_avail = get_available_years(required_vars)
        yr_str = ", ".join(str(y) for y in all_avail) if all_avail else "none"
        st.info(f"Not available for the selected year(s). Collected only in: **{yr_str}**.")
        return []
    if excluded:
        used_str = ", ".join(str(y) for y in usable)
        excl_str = ", ".join(str(y) for y in excluded)
        st.caption(f"Based on **{used_str}** ({excl_str} not available).")
    return usable
