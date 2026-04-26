-- ============================================================
-- IG FORECASTER DATABASE SCHEMA
-- ============================================================

-- ─── CONFIG TABLES ─────────────────────────────────────────

CREATE TABLE IF NOT EXISTS clusters (
    cluster_id     VARCHAR PRIMARY KEY,
    cluster_name   VARCHAR NOT NULL,
    active_flag    BOOLEAN DEFAULT TRUE,
    created_at     TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS markets (
    market_id      VARCHAR PRIMARY KEY,
    market_name    VARCHAR NOT NULL,
    cluster_id     VARCHAR NOT NULL REFERENCES clusters(cluster_id),
    iso_code       VARCHAR(3),
    currency       VARCHAR(3),
    fx_rate        DOUBLE,
    major_flag     BOOLEAN DEFAULT FALSE,
    active_flag    BOOLEAN DEFAULT TRUE,
    created_at     TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS indications (
    indication_id  VARCHAR PRIMARY KEY,
    indication_name VARCHAR NOT NULL,
    epi_anchored_flag BOOLEAN DEFAULT FALSE,
    sort_order     INTEGER,
    active_flag    BOOLEAN DEFAULT TRUE
);

CREATE TABLE IF NOT EXISTS market_indication_config (
    market_id      VARCHAR REFERENCES markets(market_id),
    indication_id  VARCHAR REFERENCES indications(indication_id),
    active_flag    BOOLEAN DEFAULT TRUE,
    share_anchor_pct DOUBLE,
    share_drift_pct_per_year DOUBLE,
    g_per_patient_per_year DOUBLE,
    gtn_pct        DOUBLE,
    PRIMARY KEY (market_id, indication_id)
);

-- ─── HISTORY ───────────────────────────────────────────────

CREATE TABLE IF NOT EXISTS volume_history (
    market_id      VARCHAR REFERENCES markets(market_id),
    period         DATE,
    period_type    VARCHAR,
    indication_id  VARCHAR REFERENCES indications(indication_id),
    total_market_vol_g DOUBLE,
    csl_vol_g      DOUBLE,
    source         VARCHAR,
    PRIMARY KEY (market_id, period, indication_id, source)
);

CREATE TABLE IF NOT EXISTS price_history (
    market_id      VARCHAR REFERENCES markets(market_id),
    period         DATE,
    indication_id  VARCHAR,
    list_price_local DOUBLE,
    net_price_local  DOUBLE,
    currency       VARCHAR(3),
    PRIMARY KEY (market_id, period, indication_id)
);

-- ─── M3 EPI ────────────────────────────────────────────────

CREATE TABLE IF NOT EXISTS epi_inputs (
    market_id      VARCHAR REFERENCES markets(market_id),
    indication_id  VARCHAR REFERENCES indications(indication_id),
    year           INTEGER,
    population     BIGINT,
    diagnosed_prevalence_per_100k DOUBLE,
    treatment_rate_pct DOUBLE,
    ig_share_of_treatment_pct DOUBLE,
    g_per_patient_per_year DOUBLE,
    source         VARCHAR,
    last_updated   TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (market_id, indication_id, year)
);

-- ─── M4 TENDER ─────────────────────────────────────────────

CREATE TABLE IF NOT EXISTS tender_register (
    contract_id    VARCHAR PRIMARY KEY,
    market_id      VARCHAR REFERENCES markets(market_id),
    indication_scope VARCHAR,
    awarded_to     VARCHAR,
    award_date     DATE,
    expiry_date    DATE,
    awarded_vol_g_annual DOUBLE,
    awarded_price_local  DOUBLE,
    incumbent_flag BOOLEAN,
    status         VARCHAR,
    renewal_override VARCHAR DEFAULT 'default',
    engine_selector VARCHAR DEFAULT 'win_prob',
    manual_share_allocation_json VARCHAR,
    win_prob_base  DOUBLE,
    price_erosion_min DOUBLE,
    price_erosion_mode DOUBLE,
    price_erosion_max DOUBLE,
    notes          VARCHAR
);

-- ─── M5 TOLLING + CONVERSION ───────────────────────────────

CREATE TABLE IF NOT EXISTS tolling_inputs (
    market_id      VARCHAR PRIMARY KEY REFERENCES markets(market_id),
    tolling_pct_base DOUBLE,
    tolling_pct_min  DOUBLE,
    tolling_pct_mode DOUBLE,
    tolling_pct_max  DOUBLE,
    fee_per_liter_local DOUBLE,
    contract_expiry  DATE,
    counterparty   VARCHAR,
    conversion_pathway_enabled BOOLEAN DEFAULT FALSE
);

CREATE TABLE IF NOT EXISTS conversion_events (
    event_id       VARCHAR PRIMARY KEY,
    market_id      VARCHAR REFERENCES markets(market_id),
    trigger_type   VARCHAR,
    trigger_date   DATE,
    parent_event_id VARCHAR,
    conversion_rate_min  DOUBLE,
    conversion_rate_mode DOUBLE,
    conversion_rate_max  DOUBLE,
    status         VARCHAR DEFAULT 'pending',
    notes          VARCHAR
);

-- ─── M6 CURVE-FIT ──────────────────────────────────────────

CREATE TABLE IF NOT EXISTS curve_fit_results (
    market_id      VARCHAR,
    indication_id  VARCHAR,
    run_id         VARCHAR,
    method_selected VARCHAR,
    aic            DOUBLE,
    bic            DOUBLE,
    holdout_mape   DOUBLE,
    params_json    VARCHAR,
    manual_override_flag BOOLEAN DEFAULT FALSE,
    PRIMARY KEY (market_id, indication_id, run_id)
);

-- ─── M7 SHARE ──────────────────────────────────────────────

CREATE TABLE IF NOT EXISTS share_competitive (
    market_id      VARCHAR,
    indication_id  VARCHAR,
    period         DATE,
    csl_share      DOUBLE,
    grifols_share  DOUBLE,
    takeda_share   DOUBLE,
    octa_share     DOUBLE,
    other_share    DOUBLE,
    source         VARCHAR,
    PRIMARY KEY (market_id, indication_id, period)
);

-- ─── M9 EVENTS ─────────────────────────────────────────────

CREATE TABLE IF NOT EXISTS events (
    event_id       VARCHAR PRIMARY KEY,
    market_id      VARCHAR,
    indication_id  VARCHAR,
    event_name     VARCHAR,
    event_type     VARCHAR,
    p_trigger      DOUBLE,
    parent_event_id VARCHAR,
    p_conditional  DOUBLE,
    target_stream  VARCHAR,
    impact_dist_type VARCHAR,
    impact_min     DOUBLE,
    impact_mode    DOUBLE,
    impact_max     DOUBLE,
    timing_min_q   INTEGER,
    timing_mode_q  INTEGER,
    timing_max_q   INTEGER,
    uptake_curve_type VARCHAR,
    persistence_type VARCHAR,
    half_life_q    INTEGER,
    notes          VARCHAR,
    active_flag    BOOLEAN DEFAULT TRUE
);

-- ─── RUNS + OUTPUT ─────────────────────────────────────────

CREATE TABLE IF NOT EXISTS forecast_runs (
    run_id         VARCHAR PRIMARY KEY,
    scenario_name  VARCHAR,
    run_mode       VARCHAR,
    iterations     INTEGER,
    parent_run_id  VARCHAR,
    run_timestamp  TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    notes          VARCHAR
);

CREATE TABLE IF NOT EXISTS forecast_output (
    run_id         VARCHAR REFERENCES forecast_runs(run_id),
    market_id      VARCHAR,
    indication_id  VARCHAR,
    period         DATE,
    period_type    VARCHAR,
    source_stream  VARCHAR,
    iteration_id   INTEGER DEFAULT 0,
    volume_g       DOUBLE,
    patients       DOUBLE,
    patients_derived_flag BOOLEAN DEFAULT FALSE,
    revenue_local  DOUBLE,
    revenue_usd    DOUBLE
);

CREATE TABLE IF NOT EXISTS bridge_output (
    run_id         VARCHAR,
    parent_run_id  VARCHAR,
    market_id      VARCHAR,
    indication_id  VARCHAR,
    bridge_category VARCHAR,
    delta_volume_g DOUBLE,
    delta_revenue_usd DOUBLE,
    PRIMARY KEY (run_id, parent_run_id, market_id, indication_id, bridge_category)
);
