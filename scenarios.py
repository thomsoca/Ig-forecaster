"""Data explorer queries used by the UI for plots and tables.

These are read-only summary queries on history and config data.
"""
import pandas as pd
from .db import get_conn


def reconciled_volume_history(market_id: str, indication_id: str = None) -> pd.DataFrame:
    """Return reconciled volume per quarter using the median across IQVIA, Adivo, Internal."""
    conn = get_conn(read_only=True)
    if indication_id:
        sql = """SELECT period, indication_id,
                        median(total_market_vol_g) AS total_market_vol_g,
                        median(csl_vol_g)         AS csl_vol_g
                 FROM volume_history
                 WHERE market_id = ? AND indication_id = ?
                 GROUP BY period, indication_id
                 ORDER BY period"""
        df = conn.execute(sql, [market_id, indication_id]).df()
    else:
        sql = """SELECT period, indication_id,
                        median(total_market_vol_g) AS total_market_vol_g,
                        median(csl_vol_g)         AS csl_vol_g
                 FROM volume_history
                 WHERE market_id = ?
                 GROUP BY period, indication_id
                 ORDER BY period, indication_id"""
        df = conn.execute(sql, [market_id]).df()
    conn.close()
    return df


def source_comparison(market_id: str, indication_id: str) -> pd.DataFrame:
    """Show all three sources side by side for triangulation visibility."""
    conn = get_conn(read_only=True)
    sql = """SELECT period, source, total_market_vol_g, csl_vol_g
             FROM volume_history
             WHERE market_id = ? AND indication_id = ?
             ORDER BY period, source"""
    df = conn.execute(sql, [market_id, indication_id]).df()
    conn.close()
    return df


def epi_summary(market_id: str = None) -> pd.DataFrame:
    conn = get_conn(read_only=True)
    sql = """SELECT market_id, indication_id, year, population,
                    diagnosed_prevalence_per_100k, treatment_rate_pct,
                    ig_share_of_treatment_pct, g_per_patient_per_year
             FROM epi_inputs"""
    params = []
    if market_id:
        sql += " WHERE market_id = ?"
        params.append(market_id)
    sql += " ORDER BY market_id, indication_id, year"
    df = conn.execute(sql, params).df()
    conn.close()
    return df


def epi_ceiling_calc(market_id: str) -> pd.DataFrame:
    """Compute epi-derived patient pool and volume ceiling per year."""
    conn = get_conn(read_only=True)
    sql = """SELECT market_id, indication_id, year, population,
                    diagnosed_prevalence_per_100k, treatment_rate_pct,
                    ig_share_of_treatment_pct, g_per_patient_per_year,
                    -- patient pool
                    (population/100000.0) * diagnosed_prevalence_per_100k
                        * (treatment_rate_pct/100.0)
                        * (ig_share_of_treatment_pct/100.0) AS treated_ig_patients,
                    -- volume ceiling
                    (population/100000.0) * diagnosed_prevalence_per_100k
                        * (treatment_rate_pct/100.0)
                        * (ig_share_of_treatment_pct/100.0)
                        * g_per_patient_per_year AS volume_ceiling_g
             FROM epi_inputs
             WHERE market_id = ?
             ORDER BY indication_id, year"""
    df = conn.execute(sql, [market_id]).df()
    conn.close()
    return df


def tender_register(market_id: str = None) -> pd.DataFrame:
    conn = get_conn(read_only=True)
    sql = """SELECT contract_id, market_id, awarded_to, award_date, expiry_date,
                    awarded_vol_g_annual, awarded_price_local, incumbent_flag,
                    status, renewal_override, engine_selector, win_prob_base, notes
             FROM tender_register"""
    params = []
    if market_id:
        sql += " WHERE market_id = ?"
        params.append(market_id)
    sql += " ORDER BY market_id, expiry_date"
    df = conn.execute(sql, params).df()
    conn.close()
    return df


def tolling_register(market_id: str = None) -> pd.DataFrame:
    conn = get_conn(read_only=True)
    sql = "SELECT * FROM tolling_inputs"
    params = []
    if market_id:
        sql += " WHERE market_id = ?"
        params.append(market_id)
    df = conn.execute(sql, params).df()
    conn.close()
    return df


def event_library(market_id: str = None) -> pd.DataFrame:
    conn = get_conn(read_only=True)
    sql = """SELECT event_id, market_id, indication_id, event_name, event_type,
                    p_trigger, target_stream, impact_dist_type,
                    impact_min, impact_mode, impact_max,
                    timing_min_q, timing_mode_q, timing_max_q,
                    uptake_curve_type, persistence_type, active_flag
             FROM events"""
    params = []
    if market_id:
        sql += " WHERE market_id = ?"
        params.append(market_id)
    sql += " ORDER BY market_id, event_id"
    df = conn.execute(sql, params).df()
    conn.close()
    return df


def share_history(market_id: str, indication_id: str = None) -> pd.DataFrame:
    conn = get_conn(read_only=True)
    sql = """SELECT period, indication_id, csl_share, grifols_share,
                    takeda_share, octa_share, other_share
             FROM share_competitive
             WHERE market_id = ?"""
    params = [market_id]
    if indication_id:
        sql += " AND indication_id = ?"
        params.append(indication_id)
    sql += " ORDER BY period, indication_id"
    df = conn.execute(sql, params).df()
    conn.close()
    return df
