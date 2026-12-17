"""Sidebar filter state and SQL WHERE clause helpers (data-aware)."""

import streamlit as st
from utils.labels import PROVINCE_LABELS, URBAN_LABELS
from utils.availability import ALL_YEARS, get_available_years

PROVINCE_INV = {v: k for k, v in PROVINCE_LABELS.items()}
URBAN_INV = {v: k for k, v in URBAN_LABELS.items()}


def get_filter_clauses(
    allowed_years: list[int] | None = None,
    required_vars: list[str] | None = None,
    use_year: bool = True,
    use_province: bool = True,
    use_urban: bool = True,
    snapshot: bool = False,
) -> dict:
    """Return SQL WHERE clauses, selected_years list, and human-readable labels.

    snapshot=True is for single-year charts (pyramids, shares, rankings): when the sidebar
    says "All Years" it falls back to the latest available census year instead of pooling
    (summing) different census years together, which would double-count people.
    """
    if required_vars is not None:
        page_years = get_available_years(required_vars, allowed_years)
    else:
        page_years = sorted(allowed_years) if allowed_years else list(ALL_YEARS)

    clauses = []
    sel_year = st.session_state.get("filter_year", "All Years")
    sel_provs = st.session_state.get("filter_provinces", list(PROVINCE_LABELS.values()))
    sel_urban = st.session_state.get("filter_urban", "All")

    if use_year and sel_year != "All Years":
        yr_int = int(sel_year)
        if yr_int in page_years:
            selected_years = [yr_int]
            clauses.append(f"YEAR = {yr_int}")
        else:
            selected_years = page_years
            if page_years:
                clauses.append(f"YEAR IN ({', '.join(map(str, page_years))})")
    elif use_year and snapshot and page_years:
        selected_years = [max(page_years)]
        clauses.append(f"YEAR = {max(page_years)}")
    else:
        selected_years = page_years
        if page_years and len(page_years) < len(ALL_YEARS):
            clauses.append(f"YEAR IN ({', '.join(map(str, page_years))})")

    if use_province and sel_provs and len(sel_provs) < len(PROVINCE_LABELS):
        codes = [str(PROVINCE_INV[p]) for p in sel_provs if p in PROVINCE_INV]
        if codes:
            clauses.append(f"GEOLEV1 IN ({', '.join(codes)})")
    elif use_province and not sel_provs:
        clauses.append("1 = 0")

    from utils import districts
    sel_dist = districts.selected() if st.session_state.get("_district_active", True) else None
    if use_province and sel_dist:
        # a district created after 1998 has no sample data at all
        clauses.append(f"DISTPK = {int(sel_dist['distpk'])}" if sel_dist.get("sample") else "1 = 0")

    if use_urban and sel_urban != "All" and sel_urban in URBAN_INV:
        clauses.append(f"URBAN = {URBAN_INV[sel_urban]}")

    where_sql = ("WHERE " + " AND ".join(clauses)) if clauses else ""
    and_sql = ("AND " + " AND ".join(clauses)) if clauses else ""
    return {
        "where": where_sql,
        "and": and_sql,
        "year": sel_year,
        "selected_years": selected_years,
        "page_years": page_years,
        "provinces": sel_provs,
        "urban": sel_urban,
        "district": sel_dist["district"] if sel_dist else None,
        "snap_label": (str(selected_years[0]) if len(selected_years) == 1 else "All Years"),
    }
