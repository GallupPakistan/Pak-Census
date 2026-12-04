"""DuckDB query layer with column pruning and Streamlit caching."""

from pathlib import Path
import duckdb
import pandas as pd
import streamlit as st

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


@st.cache_resource(show_spinner=False)
def get_connection() -> duckdb.DuckDBPyConnection:
    """Return a shared in-memory DuckDB connection with a census view."""
    files = sorted(str(p).replace("\\", "/") for p in DATA_DIR.glob("pak_census_*.parquet"))
    if not files:
        st.error(
            f"No `.parquet` files found in `{DATA_DIR}`. "
            "Please make sure all `pak_census_*.parquet` files are committed inside the `data/` folder."
        )
        st.stop()
    con = duckdb.connect(database=":memory:")
    file_list_sql = ", ".join(f"'{f}'" for f in files)
    con.execute(f"CREATE OR REPLACE VIEW census AS SELECT * FROM read_parquet([{file_list_sql}])")
    return con


@st.cache_data(show_spinner=False, ttl=3600)
def run_query(sql: str) -> pd.DataFrame:
    """Execute a SQL query against the cached DuckDB census view."""
    # Streamlit runs reruns/pages in parallel threads. A single DuckDB connection refuses
    # concurrent calls ("connection is busy"), so every query gets its own cursor
    # (a lightweight connection to the same in-memory database and census view).
    cur = get_connection().cursor()
    try:
        return cur.execute(sql).df()
    finally:
        cur.close()
