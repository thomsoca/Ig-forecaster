# IG Forecaster — Pilot Demo

Streamlit-based forecasting engine for Immunoglobulins. Pilot scope: 7 markets (US, DE, CH, ES, IT, AU, MX) across 5 clusters, 6 indications (PID, SID, CIDP, MG, ITP, OTHER).

> **All data in this demo is dummy data** anchored to publicly available reference values (Orphanet, Jeffrey Modell Foundation, MGFA, PDSA, MRB summaries, public tender press releases). No CSL, IQVIA, or Adivo content.

## Run locally

```bash
git clone <this-repo>
cd ig_forecaster
python -m venv venv
source venv/bin/activate    # Windows: venv\Scripts\activate
pip install -r requirements.txt
streamlit run streamlit_app.py
```

The app auto-seeds the dummy database and applies migrations on first launch.

## UI structure

The new UI is a 4-page cockpit, not 11 sidebar pages.

| Page | Purpose |
|---|---|
| **Inputs** | Single Control Panel — market picker at top, all inputs in collapsible sections |
| **Calculations** | Excel-style formula trace per market-quarter (deterministic only) |
| **Output Dashboard** | KPIs, view/time/metric toggles, scenario compare, bridge, tornado |
| **Tender & Tolling** | Gantt contract calendar, renewal probability, tolling bands, conversion events |

Persistent top strip on every page: scenario toggle (Low / Base / High / Simulated), Run Forecast button, MC settings (when Simulated), active snapshot label.

## Module status

| Phase | Module | Description | Status |
|---|---|---|---|
| 0 | Foundation | DuckDB schema, dummy data seeder, public reference values | ✅ Built |
| 1 | M1, M2 | Country/Cluster Config, Indication Config | ✅ Built |
| 1b | UI shell | 4-page cockpit, snapshot persistence, scenario state, Excel export stub | ✅ Built |
| 2 | M6 | Curve-Fit Engine | 🔜 Next |
| 3 | M3, M10 | Epi Module + Reconciliation | Pending |
| 4 | M4, M5 | Tender + Tolling + Conversion | Pending |
| 5 | M7, M8, M9 | Share, Price, Events, Mini-Cournot | Pending |
| 6 | M11, M12 | Native Python Monte Carlo + Output Bridge | Pending |

## Project structure

```
ig_forecaster/
├── streamlit_app.py            # Cloud entry point
├── requirements.txt
├── .streamlit/config.toml
├── data/
│   ├── schema.sql              # Base schema (inherited)
│   ├── schema_migrations.sql   # Additive: snapshots, scenarios, MC config, calc trace, tornado
│   ├── seed_dummy_data.py
│   └── public_refs.py
├── modules/
│   ├── db.py                   # Connection helper + migration runner
│   ├── m1_country_config.py
│   ├── m2_indication_config.py
│   ├── data_queries.py
│   ├── snapshots.py            # Run lifecycle, freeze inputs, JSON export/import
│   └── scenarios.py            # Low / Base / High definitions
└── ui/
    ├── main.py                 # Top strip, sidebar, page router
    └── pages/
        ├── inputs_page.py
        ├── calculations_page.py
        ├── output_page.py
        └── tender_tolling_page.py
```

## Snapshots

Every Run Forecast creates an immutable snapshot:
- Run header (scenario, mode, MC config)
- Frozen copy of every input table (`snap_*`)
- Output rows once the engine is wired

Use the sidebar to switch between snapshots, download as JSON (for cross-session portability since Streamlit Cloud temp dir resets on container restart), or upload a previously saved snapshot.

## Notes

- DuckDB is file-based, single-user. On Streamlit Cloud the DB writes to a temp dir that resets on container restart. Snapshots can be downloaded as JSON for portability.
- Native Python Monte Carlo replaces the original @risk plan. Distribution library mirrors @risk function names so the math is identical.
- Calc trace is disabled in Simulated mode (every cell is a distribution). Switch to a deterministic snapshot to see the trace.
