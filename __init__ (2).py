"""Scenario definitions.

Low, Base, High narrative scenarios. Each is a named bundle of input deltas.
Simulated mode is not a scenario, it's a run mode that uses Base + distributions.
"""
from typing import Optional
import pandas as pd
from .db import get_conn


DEFAULT_SCENARIOS = [
    ("SCEN_BASE", "Base", "base",
     "Most-likely scenario. All inputs at point estimates from current config.", True),
    ("SCEN_LOW", "Low", "low",
     "Stress-test downside. Wider than the simulated P10. "
     "Tender losses materialize, conversion pathways stall, share drift turns negative.", True),
    ("SCEN_HIGH", "High", "high",
     "Stretch upside. Wider than the simulated P90. "
     "Tender wins, faster conversion, share drift accelerates positively.", True),
]


def seed_default_scenarios():
    """Idempotent seed of the three default scenarios."""
    conn = get_conn()
    for sid, name, stype, desc, is_default in DEFAULT_SCENARIOS:
        existing = conn.execute(
            "SELECT 1 FROM scenario_definitions WHERE scenario_id=?", [sid]
        ).fetchone()
        if not existing:
            conn.execute(
                """INSERT INTO scenario_definitions
                   (scenario_id, scenario_name, scenario_type, description, is_default)
                   VALUES (?, ?, ?, ?, ?)""",
                [sid, name, stype, desc, is_default]
            )
    conn.close()


def list_scenarios() -> pd.DataFrame:
    conn = get_conn(read_only=True)
    df = conn.execute(
        """SELECT scenario_id, scenario_name, scenario_type, description, is_default
           FROM scenario_definitions
           ORDER BY CASE scenario_type
                      WHEN 'low' THEN 1
                      WHEN 'base' THEN 2
                      WHEN 'high' THEN 3
                      ELSE 4 END,
                    scenario_name"""
    ).df()
    conn.close()
    return df


def get_scenario(scenario_id: str) -> Optional[dict]:
    conn = get_conn(read_only=True)
    row = conn.execute(
        "SELECT * FROM scenario_definitions WHERE scenario_id=?", [scenario_id]
    ).fetchone()
    if not row:
        conn.close()
        return None
    cols = [d[0] for d in conn.description]
    out = dict(zip(cols, row))
    conn.close()
    return out


def get_scenario_deltas(scenario_id: str) -> pd.DataFrame:
    conn = get_conn(read_only=True)
    df = conn.execute(
        """SELECT driver_category, driver_key, delta_type, delta_value, notes
           FROM scenario_input_deltas
           WHERE scenario_id=?
           ORDER BY driver_category, driver_key""",
        [scenario_id]
    ).df()
    conn.close()
    return df


def upsert_scenario_delta(scenario_id: str, driver_category: str,
                           driver_key: str, delta_type: str,
                           delta_value: float, notes: str = ""):
    conn = get_conn()
    existing = conn.execute(
        """SELECT 1 FROM scenario_input_deltas
           WHERE scenario_id=? AND driver_category=? AND driver_key=?""",
        [scenario_id, driver_category, driver_key]
    ).fetchone()
    if existing:
        conn.execute(
            """UPDATE scenario_input_deltas
               SET delta_type=?, delta_value=?, notes=?
               WHERE scenario_id=? AND driver_category=? AND driver_key=?""",
            [delta_type, delta_value, notes, scenario_id, driver_category, driver_key]
        )
    else:
        conn.execute(
            """INSERT INTO scenario_input_deltas
               (scenario_id, driver_category, driver_key, delta_type, delta_value, notes)
               VALUES (?, ?, ?, ?, ?, ?)""",
            [scenario_id, driver_category, driver_key, delta_type, delta_value, notes]
        )
    conn.close()
