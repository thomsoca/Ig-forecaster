"""M2 - Indication Configuration.

CRUD on indications and per-market-indication parameters (share anchor, drift,
g/pt/yr, GTN%).
"""
from typing import Optional
import pandas as pd
from .db import get_conn


# ─── INDICATIONS ───────────────────────────────────────────

def list_indications(active_only: bool = False) -> pd.DataFrame:
    conn = get_conn(read_only=True)
    sql = "SELECT indication_id, indication_name, epi_anchored_flag, sort_order, active_flag FROM indications"
    if active_only:
        sql += " WHERE active_flag = TRUE"
    sql += " ORDER BY sort_order"
    df = conn.execute(sql).df()
    conn.close()
    return df


def upsert_indication(indication_id: str, indication_name: str,
                       epi_anchored_flag: bool, sort_order: int,
                       active_flag: bool = True):
    conn = get_conn()
    existing = conn.execute("SELECT 1 FROM indications WHERE indication_id = ?", [indication_id]).fetchone()
    if existing:
        conn.execute(
            """UPDATE indications SET indication_name=?, epi_anchored_flag=?,
                                       sort_order=?, active_flag=?
               WHERE indication_id=?""",
            [indication_name, epi_anchored_flag, sort_order, active_flag, indication_id]
        )
    else:
        conn.execute(
            """INSERT INTO indications (indication_id, indication_name,
                                         epi_anchored_flag, sort_order, active_flag)
               VALUES (?, ?, ?, ?, ?)""",
            [indication_id, indication_name, epi_anchored_flag, sort_order, active_flag]
        )
    conn.close()


def deactivate_indication(indication_id: str):
    conn = get_conn()
    conn.execute("UPDATE indications SET active_flag = FALSE WHERE indication_id = ?", [indication_id])
    conn.close()


# ─── MARKET-INDICATION CONFIG ──────────────────────────────

def get_market_indication_config(market_id: Optional[str] = None,
                                  indication_id: Optional[str] = None) -> pd.DataFrame:
    conn = get_conn(read_only=True)
    sql = """SELECT mic.market_id, m.market_name, mic.indication_id, i.indication_name,
                    mic.active_flag, mic.share_anchor_pct,
                    mic.share_drift_pct_per_year, mic.g_per_patient_per_year,
                    mic.gtn_pct
             FROM market_indication_config mic
             LEFT JOIN markets m ON mic.market_id = m.market_id
             LEFT JOIN indications i ON mic.indication_id = i.indication_id
             WHERE 1=1"""
    params = []
    if market_id:
        sql += " AND mic.market_id = ?"
        params.append(market_id)
    if indication_id:
        sql += " AND mic.indication_id = ?"
        params.append(indication_id)
    sql += " ORDER BY mic.market_id, i.sort_order"
    df = conn.execute(sql, params).df()
    conn.close()
    return df


def update_market_indication_config(market_id: str, indication_id: str,
                                     share_anchor_pct: float,
                                     share_drift_pct_per_year: float,
                                     g_per_patient_per_year: float,
                                     gtn_pct: float,
                                     active_flag: bool = True):
    conn = get_conn()
    existing = conn.execute(
        "SELECT 1 FROM market_indication_config WHERE market_id=? AND indication_id=?",
        [market_id, indication_id]
    ).fetchone()
    if existing:
        conn.execute(
            """UPDATE market_indication_config
               SET share_anchor_pct=?, share_drift_pct_per_year=?,
                   g_per_patient_per_year=?, gtn_pct=?, active_flag=?
               WHERE market_id=? AND indication_id=?""",
            [share_anchor_pct, share_drift_pct_per_year, g_per_patient_per_year,
             gtn_pct, active_flag, market_id, indication_id]
        )
    else:
        conn.execute(
            """INSERT INTO market_indication_config
               (market_id, indication_id, active_flag, share_anchor_pct,
                share_drift_pct_per_year, g_per_patient_per_year, gtn_pct)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            [market_id, indication_id, active_flag, share_anchor_pct,
             share_drift_pct_per_year, g_per_patient_per_year, gtn_pct]
        )
    conn.close()
