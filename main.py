"""Snapshot management.

Saves the full input vector + run config + summary outputs per Run Forecast.
Supports list, load, and download to JSON for cross-session portability.
"""
from __future__ import annotations
import json
import uuid
from datetime import datetime, date
from typing import Optional
import pandas as pd

from .db import get_conn


def _new_run_id(scenario_name: str) -> str:
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    short = uuid.uuid4().hex[:6]
    return f"RUN_{scenario_name}_{ts}_{short}"


def create_run(
    scenario_name: str,
    run_mode: str,                       # 'deterministic' | 'simulated'
    scenario_id: Optional[str] = None,
    iterations: int = 1,
    mc_seed: Optional[int] = None,
    sampling_method: Optional[str] = None,   # 'lhs' | 'mc'
    parent_run_id: Optional[str] = None,
    user_label: Optional[str] = None,
    forecast_horizon_years: int = 5,
    notes: Optional[str] = None,
) -> str:
    """Insert a forecast_runs header row, return the run_id."""
    run_id = _new_run_id(scenario_name)
    conn = get_conn()
    conn.execute(
        """INSERT INTO forecast_runs
           (run_id, scenario_name, run_mode, iterations, parent_run_id,
            scenario_id, mc_seed, mc_sampling_method, run_status,
            user_label, forecast_horizon_years, notes)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'pending', ?, ?, ?)""",
        [run_id, scenario_name, run_mode, iterations, parent_run_id,
         scenario_id, mc_seed, sampling_method, user_label,
         forecast_horizon_years, notes]
    )
    conn.close()
    return run_id


def mark_run_complete(run_id: str):
    conn = get_conn()
    conn.execute("UPDATE forecast_runs SET run_status='complete' WHERE run_id=?", [run_id])
    conn.close()


def mark_run_failed(run_id: str, error_msg: str = ""):
    conn = get_conn()
    conn.execute(
        "UPDATE forecast_runs SET run_status='failed', notes=COALESCE(notes,'')||? WHERE run_id=?",
        [f" | FAIL: {error_msg}", run_id]
    )
    conn.close()


def freeze_inputs(run_id: str):
    """Copy current input tables into snapshot tables keyed by run_id."""
    conn = get_conn()

    # Market-indication config
    conn.execute(
        """INSERT INTO snap_market_indication_config
           SELECT ?, market_id, indication_id, share_anchor_pct,
                  share_drift_pct_per_year, g_per_patient_per_year, gtn_pct
           FROM market_indication_config""",
        [run_id]
    )

    # Epi
    conn.execute(
        """INSERT INTO snap_epi_inputs
           SELECT ?, market_id, indication_id, year, population,
                  diagnosed_prevalence_per_100k, treatment_rate_pct,
                  ig_share_of_treatment_pct, g_per_patient_per_year
           FROM epi_inputs""",
        [run_id]
    )

    # Tender
    conn.execute(
        """INSERT INTO snap_tender_register
           SELECT ?, contract_id, market_id, awarded_to, award_date,
                  expiry_date, awarded_vol_g_annual, awarded_price_local,
                  incumbent_flag, renewal_override, engine_selector,
                  win_prob_base, price_erosion_min, price_erosion_mode,
                  price_erosion_max
           FROM tender_register""",
        [run_id]
    )

    # Tolling
    conn.execute(
        """INSERT INTO snap_tolling_inputs
           SELECT ?, market_id, tolling_pct_base, tolling_pct_min,
                  tolling_pct_mode, tolling_pct_max, fee_per_liter_local,
                  contract_expiry, counterparty, conversion_pathway_enabled
           FROM tolling_inputs""",
        [run_id]
    )

    # Events
    conn.execute(
        """INSERT INTO snap_events
           SELECT ?, event_id, market_id, indication_id, event_name,
                  event_type, p_trigger, parent_event_id, p_conditional,
                  target_stream, impact_dist_type, impact_min, impact_mode,
                  impact_max, timing_min_q, timing_mode_q, timing_max_q,
                  uptake_curve_type, persistence_type, half_life_q, active_flag
           FROM events""",
        [run_id]
    )

    conn.close()


def list_runs(limit: int = 50) -> pd.DataFrame:
    conn = get_conn(read_only=True)
    df = conn.execute(
        """SELECT run_id, user_label, scenario_name, run_mode, iterations,
                  run_status, run_timestamp, parent_run_id, notes
           FROM forecast_runs
           ORDER BY run_timestamp DESC
           LIMIT ?""",
        [limit]
    ).df()
    conn.close()
    return df


def get_run(run_id: str) -> Optional[dict]:
    conn = get_conn(read_only=True)
    row = conn.execute("SELECT * FROM forecast_runs WHERE run_id=?", [run_id]).fetchone()
    if not row:
        conn.close()
        return None
    cols = [d[0] for d in conn.description]
    out = dict(zip(cols, row))
    conn.close()
    return out


def export_run_to_json(run_id: str) -> str:
    """Pull header + all snapshot tables + outputs into a JSON blob.

    Used for the "Download snapshot" button so users can re-upload after
    container restart.
    """
    conn = get_conn(read_only=True)

    def _df(sql, params):
        return conn.execute(sql, params).df()

    payload = {
        "run_header": _df("SELECT * FROM forecast_runs WHERE run_id=?", [run_id]).to_dict(orient="records"),
        "snap_market_indication_config": _df("SELECT * FROM snap_market_indication_config WHERE run_id=?", [run_id]).to_dict(orient="records"),
        "snap_epi_inputs": _df("SELECT * FROM snap_epi_inputs WHERE run_id=?", [run_id]).to_dict(orient="records"),
        "snap_tender_register": _df("SELECT * FROM snap_tender_register WHERE run_id=?", [run_id]).to_dict(orient="records"),
        "snap_tolling_inputs": _df("SELECT * FROM snap_tolling_inputs WHERE run_id=?", [run_id]).to_dict(orient="records"),
        "snap_events": _df("SELECT * FROM snap_events WHERE run_id=?", [run_id]).to_dict(orient="records"),
        "forecast_output": _df("SELECT * FROM forecast_output WHERE run_id=?", [run_id]).to_dict(orient="records"),
        "forecast_output_percentiles": _df("SELECT * FROM forecast_output_percentiles WHERE run_id=?", [run_id]).to_dict(orient="records"),
        "calc_trace": _df("SELECT * FROM calc_trace WHERE run_id=?", [run_id]).to_dict(orient="records"),
        "tornado_drivers": _df("SELECT * FROM tornado_drivers WHERE run_id=?", [run_id]).to_dict(orient="records"),
        "exported_at": datetime.now().isoformat(),
    }
    conn.close()
    return json.dumps(payload, default=_json_default, indent=2)


def import_run_from_json(payload_str: str) -> str:
    """Re-insert a previously exported snapshot.

    Returns the run_id of the imported snapshot.
    """
    payload = json.loads(payload_str)
    if not payload.get("run_header"):
        raise ValueError("Empty or invalid snapshot payload")
    run_id = payload["run_header"][0]["run_id"]

    conn = get_conn()
    existing = conn.execute("SELECT 1 FROM forecast_runs WHERE run_id=?", [run_id]).fetchone()
    if existing:
        conn.close()
        return run_id

    # Map JSON payload keys to actual DB table names
    key_to_table = {
        "run_header": "forecast_runs",
        "snap_market_indication_config": "snap_market_indication_config",
        "snap_epi_inputs": "snap_epi_inputs",
        "snap_tender_register": "snap_tender_register",
        "snap_tolling_inputs": "snap_tolling_inputs",
        "snap_events": "snap_events",
        "forecast_output": "forecast_output",
        "forecast_output_percentiles": "forecast_output_percentiles",
        "calc_trace": "calc_trace",
        "tornado_drivers": "tornado_drivers",
    }

    # Insert run_header first (foreign key parent), then dependent tables
    insert_order = [
        "run_header",
        "snap_market_indication_config",
        "snap_epi_inputs",
        "snap_tender_register",
        "snap_tolling_inputs",
        "snap_events",
        "forecast_output",
        "forecast_output_percentiles",
        "calc_trace",
        "tornado_drivers",
    ]

    for key in insert_order:
        rows = payload.get(key)
        if not rows:
            continue
        table_name = key_to_table[key]
        df = pd.DataFrame(rows)
        # Align column order to the destination table
        cols = conn.execute(
            f"SELECT column_name FROM information_schema.columns "
            f"WHERE table_schema='main' AND table_name='{table_name}' "
            f"ORDER BY ordinal_position"
        ).df()["column_name"].tolist()
        df = df.reindex(columns=[c for c in cols if c in df.columns])
        conn.register("tmp_import_df", df)
        col_list = ", ".join(df.columns)
        conn.execute(f"INSERT INTO {table_name} ({col_list}) SELECT {col_list} FROM tmp_import_df")
        conn.unregister("tmp_import_df")
    conn.close()
    return run_id


def _json_default(o):
    if isinstance(o, (date, datetime)):
        return o.isoformat()
    if pd.isna(o):
        return None
    return str(o)


def delete_run(run_id: str):
    """Cascade delete a run and all related snapshot/output rows."""
    conn = get_conn()
    tables = [
        "snap_market_indication_config",
        "snap_epi_inputs",
        "snap_tender_register",
        "snap_tolling_inputs",
        "snap_events",
        "snap_price_assumptions",
        "snap_run_config",
        "forecast_output",
        "forecast_output_percentiles",
        "calc_trace",
        "tornado_drivers",
        "bridge_output",
    ]
    for t in tables:
        try:
            conn.execute(f"DELETE FROM {t} WHERE run_id=?", [run_id])
        except Exception:
            pass
    try:
        conn.execute("DELETE FROM bridge_output WHERE parent_run_id=?", [run_id])
    except Exception:
        pass
    conn.execute("DELETE FROM forecast_runs WHERE run_id=?", [run_id])
    conn.close()
