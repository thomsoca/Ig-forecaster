"""IG Forecaster - Streamlit UI

Run from project root:
    streamlit run ui/app.py
"""
import sys
from pathlib import Path

# Make project root importable when running with `streamlit run`
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

import streamlit as st
import pandas as pd

from modules import db
from modules import m1_country_config as m1
from modules import m2_indication_config as m2
from modules import data_queries as q


st.set_page_config(
    page_title="IG Forecaster",
    page_icon="💉",
    layout="wide",
    initial_sidebar_state="expanded",
)


# ─── BOOTSTRAP DB ON FIRST LOAD ────────────────────────────

if not db.db_exists():
    with st.spinner("First run — seeding dummy database (one-time, ~5 seconds)..."):
        from data import seed_dummy_data
        seed_dummy_data.main(reset=False)
    st.success("Database ready.")


# ─── HEADER ────────────────────────────────────────────────

st.title("IG Forecaster")
st.caption("Modular forecasting engine for Immunoglobulins · Pilot: 7 markets · Dummy data")

# ─── SIDEBAR NAV ───────────────────────────────────────────

st.sidebar.title("Navigation")
page = st.sidebar.radio(
    "Section",
    [
        "Overview",
        "Markets & Clusters",
        "Indications",
        "Market-Indication Config",
        "Volume History",
        "Epi Inputs & Ceilings",
        "Tender Register",
        "Tolling Register",
        "Event Library",
        "Forecast Engine",
        "Architecture",
    ],
    index=0,
)

st.sidebar.markdown("---")
with st.sidebar.expander("Database admin"):
    st.caption("Reset wipes any edits you made and reloads dummy data.")
    if st.button("Reset to dummy data", type="secondary"):
        from data import seed_dummy_data
        seed_dummy_data.main(reset=True)
        st.success("Database reset.")
        st.rerun()


# ─── OVERVIEW ──────────────────────────────────────────────

if page == "Overview":
    col1, col2, col3, col4 = st.columns(4)
    markets_df = m1.list_markets(active_only=True)
    inds_df = m2.list_indications(active_only=True)
    tenders_df = q.tender_register()
    tolling_df = q.tolling_register()

    col1.metric("Active markets", len(markets_df))
    col2.metric("Active indications", len(inds_df))
    col3.metric("Active tender contracts", len(tenders_df))
    col4.metric("Tolling markets", len(tolling_df))

    st.subheader("Pilot scope")
    st.dataframe(markets_df, use_container_width=True, hide_index=True)

    st.subheader("Module status")
    status = pd.DataFrame([
        ["M1", "Country/Cluster Config", "Built", "CRUD on clusters and markets"],
        ["M2", "Indication Config", "Built", "Indications + per-market parameters"],
        ["M3", "Epi Module", "Phase 3", "Epi ceilings for major markets"],
        ["M4", "Tender Register", "Phase 4", "Contract-by-contract tender mechanics"],
        ["M5", "Tolling + Conversion", "Phase 4", "Stochastic tolling + conversion pathway"],
        ["M6", "Curve-Fit Engine", "Phase 2", "11-method library with auto-select"],
        ["M7", "Share + Drift", "Phase 5", "Anchored share with drift"],
        ["M8", "Price", "Phase 5", "Three pricing streams"],
        ["M9", "Event Library", "Phase 5", "Probabilistic events + mini-Cournot"],
        ["M10", "Reconciliation", "Phase 3", "Epi vs statistical reconciliation"],
        ["M11", "MC Bridge to @risk", "Phase 6", "@risk-ready Excel writer"],
        ["M12", "Output + Bridge", "Phase 6", "P/V/M/event bridges, tornado, dashboards"],
    ], columns=["Module", "Name", "Status", "Description"])
    st.dataframe(status, use_container_width=True, hide_index=True)


# ─── MARKETS & CLUSTERS ────────────────────────────────────

elif page == "Markets & Clusters":
    st.header("Markets and Clusters")
    st.caption("Module M1. Add, edit, deactivate markets. Reassign cluster membership.")

    tab1, tab2, tab3 = st.tabs(["Markets", "Clusters", "Add/Edit"])

    with tab1:
        df = m1.list_markets()
        st.dataframe(df, use_container_width=True, hide_index=True)

    with tab2:
        df = m1.list_clusters()
        st.dataframe(df, use_container_width=True, hide_index=True)

    with tab3:
        st.subheader("Edit market")
        markets = m1.list_markets()
        market_options = ["[New market]"] + markets["market_id"].tolist()
        selected = st.selectbox("Market", market_options)

        if selected == "[New market]":
            existing = {}
        else:
            existing = m1.get_market(selected) or {}

        with st.form("market_form"):
            mid = st.text_input("Market ID", value=existing.get("market_id", ""))
            name = st.text_input("Market name", value=existing.get("market_name", ""))
            clusters = m1.list_clusters()
            cluster_options = clusters["cluster_id"].tolist()
            cluster_idx = cluster_options.index(existing["cluster_id"]) if existing.get("cluster_id") in cluster_options else 0
            cluster = st.selectbox("Cluster", cluster_options, index=cluster_idx)
            iso = st.text_input("ISO code", value=existing.get("iso_code", ""))
            currency = st.text_input("Currency", value=existing.get("currency", ""))
            fx = st.number_input("FX rate to USD", value=float(existing.get("fx_rate", 1.0)), step=0.01, format="%.4f")
            major = st.checkbox("Major market (epi-anchored)", value=bool(existing.get("major_flag", False)))
            active = st.checkbox("Active", value=bool(existing.get("active_flag", True)))

            submitted = st.form_submit_button("Save")
            if submitted:
                if mid and name:
                    m1.upsert_market(mid, name, cluster, iso, currency, fx, major, active)
                    st.success(f"Saved {mid}")
                else:
                    st.error("Market ID and name required")


# ─── INDICATIONS ───────────────────────────────────────────

elif page == "Indications":
    st.header("Indications")
    st.caption("Module M2. Add, edit, deactivate indications. Toggle epi-anchoring.")

    df = m2.list_indications()
    st.dataframe(df, use_container_width=True, hide_index=True)

    st.subheader("Edit indication")
    options = ["[New indication]"] + df["indication_id"].tolist()
    selected = st.selectbox("Indication", options)

    if selected != "[New indication]":
        existing_row = df[df["indication_id"] == selected].iloc[0]
        existing = existing_row.to_dict()
    else:
        existing = {}

    with st.form("indication_form"):
        iid = st.text_input("Indication ID", value=existing.get("indication_id", ""))
        iname = st.text_input("Indication name", value=existing.get("indication_name", ""))
        epi = st.checkbox("Epi-anchored", value=bool(existing.get("epi_anchored_flag", False)))
        sort_order = st.number_input("Sort order", value=int(existing.get("sort_order", 99)), step=1)
        active = st.checkbox("Active", value=bool(existing.get("active_flag", True)))

        submitted = st.form_submit_button("Save")
        if submitted:
            if iid and iname:
                m2.upsert_indication(iid, iname, epi, int(sort_order), active)
                st.success(f"Saved {iid}")
            else:
                st.error("ID and name required")


# ─── MARKET-INDICATION CONFIG ──────────────────────────────

elif page == "Market-Indication Config":
    st.header("Market-Indication Configuration")
    st.caption("Per-market-indication parameters: share anchor, drift, g/pt/yr, GTN%.")

    markets = m1.list_markets(active_only=True)
    market_id = st.selectbox("Market", markets["market_id"].tolist(),
                             format_func=lambda x: f"{x} - {markets[markets.market_id==x].iloc[0]['market_name']}")

    df = m2.get_market_indication_config(market_id=market_id)
    st.dataframe(df, use_container_width=True, hide_index=True)

    st.subheader("Edit row")
    inds = m2.list_indications(active_only=True)
    indication_id = st.selectbox("Indication", inds["indication_id"].tolist())

    existing = m2.get_market_indication_config(market_id=market_id, indication_id=indication_id)
    if not existing.empty:
        row = existing.iloc[0].to_dict()
    else:
        row = {}

    with st.form("mic_form"):
        share = st.number_input("CSL share anchor (%)",
                                 value=float(row.get("share_anchor_pct", 0.25)) * 100,
                                 min_value=0.0, max_value=100.0, step=0.5)
        drift = st.number_input("Share drift per year (%)",
                                 value=float(row.get("share_drift_pct_per_year", 0.005)) * 100,
                                 step=0.1)
        gpp = st.number_input("g per patient per year",
                               value=float(row.get("g_per_patient_per_year", 350)),
                               step=10.0)
        gtn = st.number_input("GTN deduction (%)",
                               value=float(row.get("gtn_pct", 0.15)) * 100,
                               min_value=0.0, max_value=100.0, step=1.0)
        active = st.checkbox("Active", value=bool(row.get("active_flag", True)))

        submitted = st.form_submit_button("Save")
        if submitted:
            m2.update_market_indication_config(
                market_id=market_id,
                indication_id=indication_id,
                share_anchor_pct=share / 100,
                share_drift_pct_per_year=drift / 100,
                g_per_patient_per_year=gpp,
                gtn_pct=gtn / 100,
                active_flag=active
            )
            st.success("Saved")
            st.rerun()


# ─── VOLUME HISTORY ────────────────────────────────────────

elif page == "Volume History":
    st.header("Volume History")
    st.caption("Quarterly history per market and indication. IQVIA, Adivo, Internal sources triangulated.")

    markets = m1.list_markets(active_only=True)
    inds = m2.list_indications(active_only=True)

    col1, col2, col3 = st.columns(3)
    market_id = col1.selectbox("Market", markets["market_id"].tolist())
    indication_id = col2.selectbox("Indication", inds["indication_id"].tolist())
    view = col3.selectbox("View", ["Reconciled (median)", "All sources"])

    if view == "Reconciled (median)":
        df = q.reconciled_volume_history(market_id, indication_id)
        st.subheader("Reconciled volume (median across IQVIA, Adivo, Internal)")
        st.line_chart(df.set_index("period")[["total_market_vol_g", "csl_vol_g"]])
        st.dataframe(df, use_container_width=True, hide_index=True)
    else:
        df = q.source_comparison(market_id, indication_id)
        st.subheader("Source comparison")
        pivot = df.pivot(index="period", columns="source", values="total_market_vol_g")
        st.line_chart(pivot)
        st.dataframe(df, use_container_width=True, hide_index=True)


# ─── EPI INPUTS & CEILINGS ─────────────────────────────────

elif page == "Epi Inputs & Ceilings":
    st.header("Epidemiology Inputs and Volume Ceilings")
    st.caption("Module M3 input layer. Volume ceiling = pop × diag_prev × tx_rate × IG_share × g/pt/yr.")

    markets = m1.list_markets(active_only=True)
    market_id = st.selectbox("Market", markets["market_id"].tolist())

    df = q.epi_ceiling_calc(market_id)
    st.subheader("Calculated patient pool and volume ceiling")
    st.dataframe(df, use_container_width=True, hide_index=True)

    inds = df["indication_id"].unique().tolist()
    indication_id = st.selectbox("Indication for chart", inds)
    sub = df[df["indication_id"] == indication_id]
    st.line_chart(sub.set_index("year")[["treated_ig_patients", "volume_ceiling_g"]])


# ─── TENDER REGISTER ───────────────────────────────────────

elif page == "Tender Register":
    st.header("Tender Register")
    st.caption("Module M4. Active tender contracts with renewal mechanics.")

    df = q.tender_register()
    st.dataframe(df, use_container_width=True, hide_index=True)

    st.subheader("Renewal toggles per contract")
    st.markdown("""
    Each contract supports three toggles:

    - **Renewal override**: `default` / `at_risk` / `guaranteed_lost`
    - **Engine selector**: `cournot` (mini-Cournot among Big 4) / `win_prob` (binomial) / `manual` (analyst-set allocation)
    - **Manual share allocation**: only used when `engine_selector = 'manual'`

    Editing is wired through M4 module (Phase 4 build).
    """)


# ─── TOLLING REGISTER ──────────────────────────────────────

elif page == "Tolling Register":
    st.header("Tolling Register")
    st.caption("Module M5. Stochastic tolling % with conversion pathway to organic.")

    df = q.tolling_register()
    st.dataframe(df, use_container_width=True, hide_index=True)

    st.markdown("""
    **Tolling logic**

    - `tolling_pct` is deterministic in base case, stochastic (RiskTriang) in MC mode
    - Tolling volume × `fee_per_liter` produces tolling revenue (separate stream)
    - When `conversion_pathway_enabled` is True, tolled volume can convert to CSL organic share at:
        - Time trigger (contract expiry)
        - Event trigger (registered in M9)
    - Conversion rate is RiskPert
    - Converted volume is priced at organic net price, not the tolling fee

    Spain: conversion enabled. Australia: not enabled in pilot.
    """)


# ─── EVENT LIBRARY ─────────────────────────────────────────

elif page == "Event Library":
    st.header("Event Library")
    st.caption("Module M9. Probabilistic events with trigger, impact, timing, uptake, persistence.")

    df = q.event_library()
    st.dataframe(df, use_container_width=True, hide_index=True)

    st.markdown("""
    **Event mechanics**

    Each event has:
    1. `p_trigger` (or `p_conditional` if it depends on a parent event)
    2. Impact distribution: RiskPert, RiskTriang, RiskBinomial, or RiskDiscrete
    3. Timing distribution: RiskTriang on quarter of first impact
    4. Uptake curve: `step` / `linear` / `s_curve` / `decay`
    5. Persistence: `one_time` / `permanent` / `decay` (with half-life)

    Tender renewal events are auto-generated from M4 register.
    Tolling conversion events live in `conversion_events` table (M5).
    """)


# ─── FORECAST ENGINE ───────────────────────────────────────

elif page == "Forecast Engine":
    st.header("Forecast Engine")
    st.caption("Will run end-to-end calculation: ingest → carve-out → curve-fit → reconciliation → share/price → events → MC.")

    st.info("Forecast engine wires up from Phase 2 onward. Today: config and data layers are live. Statistical engine (M6) is next.")

    st.markdown("""
    **Build sequencing**

    | Phase | Modules | Status |
    |---|---|---|
    | 0 | Foundation, schema, dummy data | Complete |
    | 1 | M1 + M2 config, data explorer | Complete |
    | 2 | M6 Curve-Fit Engine (11 methods, auto-select) | Next |
    | 3 | M3 Epi Module + M10 Reconciliation | After Phase 2 |
    | 4 | M4 Tender + M5 Tolling + Conversion | After Phase 3 |
    | 5 | M7 Share + M8 Price + M9 Events | After Phase 4 |
    | 6 | M11 @risk Bridge + M12 Output + Bridge Engine | Final |
    """)


# ─── ARCHITECTURE ──────────────────────────────────────────

elif page == "Architecture":
    st.header("Architecture View")

    st.markdown("""
    ```
    ┌─────────────────────────────────────────────────────────┐
    │ L11 OUTPUT + BRIDGE                          M12        │
    │     Volume / Patients / Revenue                         │
    │     Discrete (Lo/Base/Hi) + MC (P10/P50/P90)            │
    │     Bridge: P/V/M + Event + Epi + Share + Method        │
    └─────────────────────────────────────────────────────────┘
                              ▲
    ┌─────────────────────────────────────────────────────────┐
    │ L10 AGGREGATION + MC BRIDGE                  M11        │
    │     Indication → Market → Cluster → Global              │
    │     Write @risk-ready Excel                             │
    └─────────────────────────────────────────────────────────┘
                              ▲
    ┌─────────────────────────────────────────────────────────┐
    │ L9 EVENT OVERLAY                             M9         │
    │    P(trigger) → Impact → Timing → Uptake → Decay        │
    │    Mini-Cournot fires at tender renewal                 │
    └─────────────────────────────────────────────────────────┘
                              ▲
    ┌─────────────────────────────────────────────────────────┐
    │ L8 SHARE + PRICE                             M7, M8     │
    │    Anchored share with drift                            │
    │    Three pricing streams: organic / tender / tolling    │
    └─────────────────────────────────────────────────────────┘
                              ▲
    ┌─────────────────────────────────────────────────────────┐
    │ L7 TENDER + TOLLING                          M4, M5     │
    │    Tender: contract-by-contract committed volume        │
    │    Tolling: stochastic %, conversion pathway            │
    └─────────────────────────────────────────────────────────┘
                              ▲
    ┌─────────────────────────────────────────────────────────┐
    │ L6 RECONCILIATION                            M10        │
    │    Epi cap (PID/CIDP/MG/ITP, major)                     │
    │    Statistical primary (SID, Other)                     │
    │    Cluster bound (non-major: Mexico)                    │
    └─────────────────────────────────────────────────────────┘
                              ▲
        ┌─────────────────────┴─────────────────────┐
    ┌──────────────────────┐   ┌──────────────────────┐
    │ L5a STATISTICAL      │   │ L5b EPI ENGINE       │
    │     M6 Curve-Fit     │   │     M3               │
    │     11 methods       │   │     Major markets    │
    └──────────────────────┘   └──────────────────────┘
                              ▲
    ┌─────────────────────────────────────────────────────────┐
    │ L4 PREPROCESS + CARVE-OUT                               │
    │    Reconcile IQVIA / Adivo / Internal                   │
    │    Carve out tender + tolling, isolate organic          │
    └─────────────────────────────────────────────────────────┘
                              ▲
    ┌─────────────────────────────────────────────────────────┐
    │ L3 DATA INGEST (DuckDB)                                 │
    │    History, epi, tender, tolling, prior forecasts       │
    └─────────────────────────────────────────────────────────┘
                              ▲
    ┌─────────────────────────────────────────────────────────┐
    │ L2 TIME SPINE                                           │
    │    History: quarterly                                   │
    │    Forecast Y1: monthly · Y2-5: quarterly               │
    └─────────────────────────────────────────────────────────┘
                              ▲
    ┌─────────────────────────────────────────────────────────┐
    │ L1 CONFIG (live-editable)                    M1, M2     │
    │    Markets, Clusters, Indications, FX                   │
    └─────────────────────────────────────────────────────────┘
    ```
    """)

    st.subheader("Module dependency graph")
    st.markdown("""
    ```
                       M1 Country/Cluster
                              │
                              ▼
                       M2 Indication
                              │
        ┌─────────────────────┼─────────────────────┐
        ▼                     ▼                     ▼
    M4 Tender         M6 Curve-Fit            M3 Epi
    M5 Tolling        (organic only)          (major markets)
        │                     │                     │
        │                     └──────────┬──────────┘
        │                                ▼
        │                       M10 Reconciliation
        │                                │
        │                                ▼
        │                       M7 Share + Drift
        │                                │
        │                                ▼
        │                       M8 Price (3 streams)
        │                                │
        └─────────►   M9 Events   ◄──────┘
                          │
                          ▼
                     M11 MC Bridge
                          │
                          ▼
                     [@risk in Excel]
                          │
                          ▼
                     M12 Output + Bridge
    ```
    """)
