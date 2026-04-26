-- ============================================================
-- IG FORECASTER — SCHEMA MIGRATIONS (additive only)
-- Adds tables and columns needed for snapshot persistence,
-- scenario definitions, and MC run configuration.
-- Safe to run repeatedly. No drops, no destructive changes.
-- ============================================================

-- ─── SCENARIO DEFINITIONS ──────────────────────────────────
-- A scenario is a named bundle of input deltas vs Base.
-- Low / Base / High are seeded as defaults. Users can edit.

CREATE TABLE IF NOT EXISTS scenario_definitions (
    scenario_id    VARCHAR PRIMARY KEY,
    scenario_name  VARCHAR NOT NULL,
    scenario_type  VARCHAR,                       -- 'low' | 'base' | 'high' | 'custom'
    description    VARCHAR,
    is_default     BOOLEAN DEFAULT FALSE,
    created_at     TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS scenario_input_deltas (
    scenario_id    VARCHAR REFERENCES scenario_definitions(scenario_id),
    driver_category VARCHAR,                       -- 'epi' | 'share' | 'price' | 'tender' | 'tolling' | 'event' | 'mic'
    driver_key     VARCHAR,                       -- e.g. 'US|PID|share_anchor_pct'
    delta_type     VARCHAR,                       -- 'multiplier' | 'absolute' | 'override'
    delta_value    DOUBLE,
    notes          VARCHAR,
    PRIMARY KEY (scenario_id, driver_category, driver_key)
);

-- ─── RUN CONFIG EXTENSIONS ─────────────────────────────────
-- Existing forecast_runs has: run_id, scenario_name, run_mode, iterations,
-- parent_run_id, run_timestamp, notes.
-- Add MC-specific config + scenario_id link.

ALTER TABLE forecast_runs ADD COLUMN IF NOT EXISTS scenario_id VARCHAR;
ALTER TABLE forecast_runs ADD COLUMN IF NOT EXISTS mc_seed INTEGER;
ALTER TABLE forecast_runs ADD COLUMN IF NOT EXISTS mc_sampling_method VARCHAR;     -- 'lhs' | 'mc'
ALTER TABLE forecast_runs ADD COLUMN IF NOT EXISTS run_status VARCHAR DEFAULT 'complete';   -- 'pending' | 'running' | 'complete' | 'failed'
ALTER TABLE forecast_runs ADD COLUMN IF NOT EXISTS user_label VARCHAR;             -- friendly snapshot name
ALTER TABLE forecast_runs ADD COLUMN IF NOT EXISTS forecast_horizon_years INTEGER DEFAULT 5;

-- ─── INPUT SNAPSHOTS (frozen per run) ──────────────────────
-- Capture every input that drove a run so it's reproducible.
-- One table per input category for queryability and bridge diffing.
-- All keyed by run_id so a snapshot is a self-contained slice.

CREATE TABLE IF NOT EXISTS snap_market_indication_config (
    run_id         VARCHAR REFERENCES forecast_runs(run_id),
    market_id      VARCHAR,
    indication_id  VARCHAR,
    share_anchor_pct DOUBLE,
    share_drift_pct_per_year DOUBLE,
    g_per_patient_per_year DOUBLE,
    gtn_pct        DOUBLE,
    PRIMARY KEY (run_id, market_id, indication_id)
);

CREATE TABLE IF NOT EXISTS snap_epi_inputs (
    run_id         VARCHAR REFERENCES forecast_runs(run_id),
    market_id      VARCHAR,
    indication_id  VARCHAR,
    year           INTEGER,
    population     BIGINT,
    diagnosed_prevalence_per_100k DOUBLE,
    treatment_rate_pct DOUBLE,
    ig_share_of_treatment_pct DOUBLE,
    g_per_patient_per_year DOUBLE,
    PRIMARY KEY (run_id, market_id, indication_id, year)
);

CREATE TABLE IF NOT EXISTS snap_tender_register (
    run_id         VARCHAR REFERENCES forecast_runs(run_id),
    contract_id    VARCHAR,
    market_id      VARCHAR,
    awarded_to     VARCHAR,
    award_date     DATE,
    expiry_date    DATE,
    awarded_vol_g_annual DOUBLE,
    awarded_price_local DOUBLE,
    incumbent_flag BOOLEAN,
    renewal_override VARCHAR,
    engine_selector VARCHAR,
    win_prob_base  DOUBLE,
    price_erosion_min DOUBLE,
    price_erosion_mode DOUBLE,
    price_erosion_max DOUBLE,
    PRIMARY KEY (run_id, contract_id)
);

CREATE TABLE IF NOT EXISTS snap_tolling_inputs (
    run_id         VARCHAR REFERENCES forecast_runs(run_id),
    market_id      VARCHAR,
    tolling_pct_base DOUBLE,
    tolling_pct_min DOUBLE,
    tolling_pct_mode DOUBLE,
    tolling_pct_max DOUBLE,
    fee_per_liter_local DOUBLE,
    contract_expiry DATE,
    counterparty   VARCHAR,
    conversion_pathway_enabled BOOLEAN,
    PRIMARY KEY (run_id, market_id)
);

CREATE TABLE IF NOT EXISTS snap_events (
    run_id         VARCHAR REFERENCES forecast_runs(run_id),
    event_id       VARCHAR,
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
    active_flag    BOOLEAN,
    PRIMARY KEY (run_id, event_id)
);

CREATE TABLE IF NOT EXISTS snap_price_assumptions (
    run_id         VARCHAR REFERENCES forecast_runs(run_id),
    market_id      VARCHAR,
    indication_id  VARCHAR,
    organic_net_price_local DOUBLE,
    organic_price_drift_pct_per_year DOUBLE,
    PRIMARY KEY (run_id, market_id, indication_id)
);

CREATE TABLE IF NOT EXISTS snap_run_config (
    run_id         VARCHAR PRIMARY KEY REFERENCES forecast_runs(run_id),
    iterations     INTEGER,
    mc_seed        INTEGER,
    sampling_method VARCHAR,
    forecast_start_date DATE,
    forecast_end_date DATE,
    config_json    VARCHAR
);

-- ─── PERCENTILE OUTPUT FOR SIMULATED RUNS ──────────────────
-- For Simulated mode, store percentiles instead of every iteration.
-- Deterministic runs continue to write to forecast_output with iteration_id=0.

CREATE TABLE IF NOT EXISTS forecast_output_percentiles (
    run_id         VARCHAR REFERENCES forecast_runs(run_id),
    market_id      VARCHAR,
    indication_id  VARCHAR,
    period         DATE,
    period_type    VARCHAR,
    source_stream  VARCHAR,
    metric         VARCHAR,                       -- 'volume_g' | 'revenue_local' | 'revenue_usd' | 'patients'
    p10            DOUBLE,
    p25            DOUBLE,
    p50            DOUBLE,
    p75            DOUBLE,
    p90            DOUBLE,
    mean           DOUBLE,
    stdev          DOUBLE,
    PRIMARY KEY (run_id, market_id, indication_id, period, source_stream, metric)
);

-- ─── CALC TRACE (Excel-style formula audit) ────────────────
-- One row per cell in the calculation chain, with formula text + numeric
-- substitution + upstream cell references. Deterministic runs only.

CREATE TABLE IF NOT EXISTS calc_trace (
    run_id         VARCHAR REFERENCES forecast_runs(run_id),
    market_id      VARCHAR,
    indication_id  VARCHAR,
    period         DATE,
    cell_id        VARCHAR,                       -- e.g. 'US|PID|2026-Q1|csl_volume_g'
    cell_label     VARCHAR,                       -- human-friendly
    cell_value     DOUBLE,
    formula_text   VARCHAR,                       -- 'patients * g_per_pt_per_yr * share'
    formula_substituted VARCHAR,                  -- '12,500 * 380 * 0.32 = 1,520,000'
    upstream_cells VARCHAR,                       -- comma-separated cell_ids
    calc_layer     INTEGER,                       -- 1=top KPI, 6=raw input
    notes          VARCHAR,
    PRIMARY KEY (run_id, cell_id)
);

-- ─── TORNADO DATA (driver sensitivities per run) ───────────

CREATE TABLE IF NOT EXISTS tornado_drivers (
    run_id         VARCHAR REFERENCES forecast_runs(run_id),
    tornado_type   VARCHAR,                       -- 'scenario' | 'elasticity'
    driver_key     VARCHAR,
    driver_label   VARCHAR,
    driver_category VARCHAR,
    aggregation_level VARCHAR,                    -- 'driver' | 'category'
    delta_low      DOUBLE,                       -- output at low side
    delta_high     DOUBLE,                       -- output at high side
    delta_pct_vs_base DOUBLE,
    rank_order     INTEGER,
    PRIMARY KEY (run_id, tornado_type, driver_key, aggregation_level)
);
