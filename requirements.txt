"""M1 - Country and Cluster Configuration.

CRUD operations on clusters and markets. Used by Config UI.
"""
from typing import Optional
import pandas as pd
from .db import get_conn


# ─── READ ──────────────────────────────────────────────────

def list_clusters() -> pd.DataFrame:
    conn = get_conn(read_only=True)
    df = conn.execute("SELECT cluster_id, cluster_name, active_flag FROM clusters ORDER BY cluster_id").df()
    conn.close()
    return df


def list_markets(active_only: bool = False) -> pd.DataFrame:
    conn = get_conn(read_only=True)
    sql = """SELECT m.market_id, m.market_name, m.cluster_id, c.cluster_name,
                    m.iso_code, m.currency, m.fx_rate, m.major_flag, m.active_flag
             FROM markets m
             LEFT JOIN clusters c ON m.cluster_id = c.cluster_id"""
    if active_only:
        sql += " WHERE m.active_flag = TRUE"
    sql += " ORDER BY m.cluster_id, m.market_id"
    df = conn.execute(sql).df()
    conn.close()
    return df


def get_market(market_id: str) -> Optional[dict]:
    conn = get_conn(read_only=True)
    row = conn.execute("SELECT * FROM markets WHERE market_id = ?", [market_id]).fetchone()
    cols = [d[0] for d in conn.description]
    conn.close()
    return dict(zip(cols, row)) if row else None


# ─── WRITE ─────────────────────────────────────────────────

def upsert_cluster(cluster_id: str, cluster_name: str, active_flag: bool = True):
    conn = get_conn()
    existing = conn.execute("SELECT 1 FROM clusters WHERE cluster_id = ?", [cluster_id]).fetchone()
    if existing:
        conn.execute(
            "UPDATE clusters SET cluster_name = ?, active_flag = ? WHERE cluster_id = ?",
            [cluster_name, active_flag, cluster_id]
        )
    else:
        conn.execute(
            "INSERT INTO clusters (cluster_id, cluster_name, active_flag) VALUES (?, ?, ?)",
            [cluster_id, cluster_name, active_flag]
        )
    conn.close()


def upsert_market(market_id: str, market_name: str, cluster_id: str,
                  iso_code: str, currency: str, fx_rate: float,
                  major_flag: bool, active_flag: bool = True):
    conn = get_conn()
    existing = conn.execute("SELECT 1 FROM markets WHERE market_id = ?", [market_id]).fetchone()
    if existing:
        conn.execute(
            """UPDATE markets SET market_name=?, cluster_id=?, iso_code=?, currency=?,
                                  fx_rate=?, major_flag=?, active_flag=?
               WHERE market_id=?""",
            [market_name, cluster_id, iso_code, currency, fx_rate, major_flag, active_flag, market_id]
        )
    else:
        conn.execute(
            """INSERT INTO markets (market_id, market_name, cluster_id, iso_code,
                                    currency, fx_rate, major_flag, active_flag)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            [market_id, market_name, cluster_id, iso_code, currency, fx_rate, major_flag, active_flag]
        )
    conn.close()


def delete_market(market_id: str):
    """Soft-delete: sets active_flag = FALSE. Hard delete is dangerous because
    of foreign key references in history and config tables."""
    conn = get_conn()
    conn.execute("UPDATE markets SET active_flag = FALSE WHERE market_id = ?", [market_id])
    conn.close()


def reactivate_market(market_id: str):
    conn = get_conn()
    conn.execute("UPDATE markets SET active_flag = TRUE WHERE market_id = ?", [market_id])
    conn.close()
