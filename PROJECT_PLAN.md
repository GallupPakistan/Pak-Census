# Pakistan Census Dashboard (1973, 1981, 1998) — Project Plan

## 1. Overview
An interactive, zero-lag multi-page **Streamlit** dashboard analyzing **22,988,414 person records** across three Pakistan census/survey years (**1973, 1981, 1998**) from IPUMS International.

## 2. Tech Stack & Performance
- **Frontend:** Streamlit (`st.navigation` single entry point `app.py`)
- **Query Engine:** DuckDB querying Parquet files directly (column pruning + predicate pushdown = `< 1s` queries)
- **Charts:** Plotly Express / Graph Objects with centralized theme
- **Caching:** `@st.cache_resource` for DuckDB connection, `@st.cache_data` for all aggregated queries

## 3. Folder Structure
```text
pak_census/
├── app.py                  # Single entry point (routing + layout)
├── requirements.txt        # Python dependencies
├── PROJECT_PLAN.md         # This plan & architecture doc
├── .streamlit/
│   └── config.toml         # Emerald theme (#01411C) & server config
├── data/                   # Raw Parquet files + IPUMS notes (untouched)
├── ui/                     # Centralized theme, colors, CSS
├── components/             # Topbar, Sidebar (nav only), KPI cards, banners
├── charts/                 # Reusable Plotly chart builders
├── utils/                  # DuckDB runner + IPUMS code-to-label mappings
└── pages/                  # 10 dashboard pages (00_Overview -> 09_Cross_Year)
```

## 4. Design & Navigation Rules
- **Top Bar & Sidebar:** Both display **"Pakistan Census Dashboard"**.
- **Sidebar:** Navigation links only (no filters, no sliders).
- **Theme:**
  - Primary: `#01411C` (Pakistan Green)
  - Background: `#F8FAFC`
  - Secondary / Cards: `#FFFFFF`
  - Text: `#0F172A`

## 5. Build Order (Design System First)
1. **Phase 1 — Design System & Core:** `ui/`, `utils/`, `components/topbar.py`, `components/sidebar.py`, `components/cards.py`, `app.py`
2. **Phase 2 — Pages & Charts:**
   - `00_Overview.py`
   - `01_Population_Age_Sex.py`
   - `02_Geography.py`
   - `03_Urban_Rural.py`
   - `04_Education_Literacy.py`
   - `05_Marital_Status.py`
   - `06_Household_Family.py`
   - `07_Housing_Amenities.py`
   - `08_Labour_Work.py`
   - `09_Cross_Year.py`
