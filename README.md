# IG Forecaster — Pilot Demo

Streamlit-based forecasting engine for Immunoglobulins. Pilot scope: 7 markets (US, DE, CH, ES, IT, AU, MX) across 5 clusters, 6 indications (PID, SID, CIDP, MG, ITP, All Others).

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

The app auto-seeds the dummy database on first launch.

## What's built

| Phase | Module | Description |
|---|---|---|
| 0 | Foundation | DuckDB schema, dummy data seeder, public reference values |
| 1 | M1, M2 | Country/Cluster Config, Indication Config, data explorer |
| 2 | M6 | Curve-Fit Engine (next) |
| 3 | M3, M10 | Epi Module + Reconciliation |
| 4 | M4, M5 | Tender + Tolling + Conversion |
| 5 | M7, M8, M9 | Share, Price, Events, Mini-Cournot |
| 6 | M11, M12 | @risk Bridge, Output, Bridge Engine |

## Project structure

```
ig_forecaster/
├── streamlit_app.py        # Cloud entry point
├── requirements.txt
├── .streamlit/config.toml
├── data/
│   ├── schema.sql
│   ├── seed_dummy_data.py
│   └── public_refs.py
├── modules/
│   ├── db.py
│   ├── m1_country_config.py
│   ├── m2_indication_config.py
│   └── data_queries.py
└── ui/
    └── app.py              # main UI
```

## Notes

- DuckDB is file-based, single-user. On Streamlit Cloud the DB writes to a temp dir that resets on container restart. Edits made in the UI are not persistent across redeploys; this is by design for the demo.
- For production deployment, the DB path should point to a CSL-controlled persistent volume.
- @risk integration (Phase 6) requires Excel and the @risk add-in; the Python engine generates the workbook, the user runs the simulation in Excel.
