"""Seed the DuckDB database with dummy data based on public reference values.

Run:  python -m data.seed_dummy_data
"""
import sys
import json
import random
from datetime import date
from pathlib import Path

# Allow running as script
sys.path.insert(0, str(Path(__file__).parent.parent))

import numpy as np
import pandas as pd

from modules.db import get_conn, reset_db
from data import public_refs as P


SEED = 42
random.seed(SEED)
np.random.seed(SEED)


def _quarters(start_year: int, n_quarters: int) -> list[date]:
    """Return list of period-start dates for n quarters starting from start_year Q1."""
    out = []
    y, q = start_year, 1
    for _ in range(n_quarters):
        month = {1: 1, 2: 4, 3: 7, 4: 10}[q]
        out.append(date(y, month, 1))
        q += 1
        if q > 4:
            q = 1
            y += 1
    return out


def seed_clusters(conn):
    rows = [(cid, c["name"], True) for cid, c in P.CLUSTERS.items()]
    conn.executemany(
        "INSERT INTO clusters (cluster_id, cluster_name, active_flag) VALUES (?, ?, ?)",
        rows,
    )
    print(f"  seeded {len(rows)} clusters")


def seed_markets(conn):
    rows = []
    for mid, m in P.MARKETS.items():
        rows.append((mid, m["name"], m["cluster"], m["iso"], m["currency"], m["fx"], m["major"], True))
    conn.executemany(
        """INSERT INTO markets
           (market_id, market_name, cluster_id, iso_code, currency, fx_rate, major_flag, active_flag)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        rows,
    )
    print(f"  seeded {len(rows)} markets")


def seed_indications(conn):
    rows = [(iid, i["name"], i["epi_anchored"], i["sort"], True) for iid, i in P.INDICATIONS.items()]
    conn.executemany(
        """INSERT INTO indications
           (indication_id, indication_name, epi_anchored_flag, sort_order, active_flag)
           VALUES (?, ?, ?, ?, ?)""",
        rows,
    )
    print(f"  seeded {len(rows)} indications")


def seed_market_indication_config(conn):
    rows = []
    for mid in P.MARKETS:
        for iid in P.INDICATIONS:
            share_anchor = P.CSL_SHARE_ANCHOR[mid] * (1 + np.random.uniform(-0.05, 0.05))
            drift = np.random.uniform(-0.005, 0.015)  # -0.5% to +1.5% per year
            if iid in P.EPI_REFERENCE and mid in P.EPI_REFERENCE[iid]:
                g_per_pt = P.EPI_REFERENCE[iid][mid]["g_per_pt_per_yr"]
            else:
                g_per_pt = 350.0  # placeholder for SID/OTHER
            gtn = 0.15 if mid != "US" else 0.40   # US has heavy GTN, others lighter
            rows.append((mid, iid, True, round(share_anchor, 4), round(drift, 4),
                         round(g_per_pt, 1), gtn))
    conn.executemany(
        """INSERT INTO market_indication_config
           (market_id, indication_id, active_flag, share_anchor_pct,
            share_drift_pct_per_year, g_per_patient_per_year, gtn_pct)
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        rows,
    )
    print(f"  seeded {len(rows)} market-indication configs")


def seed_epi_inputs(conn):
    """Major markets and Mexico get epi inputs. Mexico is flagged non-major
    elsewhere but we still seed inputs so the derived patient calc has values."""
    rows = []
    current_year = 2025
    for iid, market_data in P.EPI_REFERENCE.items():
        for mid, vals in market_data.items():
            for yr in range(current_year - 4, current_year + 6):
                # let prevalence drift up slightly over time (diagnosis improvement)
                drift_factor = 1 + 0.01 * (yr - (current_year - 4))
                rows.append((
                    mid, iid, yr,
                    P.POPULATION[mid],
                    round(vals["diag_prev_per_100k"] * drift_factor, 2),
                    vals["tx_rate_pct"],
                    vals["ig_share_pct"],
                    vals["g_per_pt_per_yr"],
                    "Public reference (Orphanet, JMF, MGFA, PDSA)"
                ))
    conn.executemany(
        """INSERT INTO epi_inputs
           (market_id, indication_id, year, population,
            diagnosed_prevalence_per_100k, treatment_rate_pct,
            ig_share_of_treatment_pct, g_per_patient_per_year, source)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        rows,
    )
    print(f"  seeded {len(rows)} epi input rows")


def _market_total_vol_at_quarter(market_id: str, q_index: int, total_history_q: int) -> float:
    """Simulated total market volume per quarter with realistic growth path.

    Uses per-capita IG use × population × growth trajectory.
    Growth trajectories vary: US ~5-7% per year, EU ~3-5%, AU ~4%, MX ~8-10%.
    """
    growth_rate_per_year = {
        "US": 0.06, "DE": 0.04, "CH": 0.04, "ES": 0.045,
        "IT": 0.04, "AU": 0.045, "MX": 0.09,
    }
    annual_total_g_now = (P.POPULATION[market_id] / 1000) * P.PER_CAPITA_G_PER_1000[market_id]
    quarterly_total_g_now = annual_total_g_now / 4

    # q_index: 0 = oldest history quarter, total_history_q-1 = most recent
    # treat the most recent quarter as "now"
    quarters_back = total_history_q - 1 - q_index
    g_rate = growth_rate_per_year[market_id]
    q_growth = (1 + g_rate) ** (-quarters_back / 4)
    seasonal = 1 + 0.04 * np.sin(q_index * np.pi / 2)  # mild seasonality
    noise = 1 + np.random.uniform(-0.02, 0.02)
    return quarterly_total_g_now * q_growth * seasonal * noise


def seed_volume_history(conn):
    """Build quarterly volume history per market per indication.
    Three sources: IQVIA, Adivo, Internal — each with small noise to simulate
    triangulation realism.
    """
    rows = []
    quarters = _quarters(2021, P.HISTORY_QUARTERS_BACK)
    for mid in P.MARKETS:
        mix = P.DEFAULT_INDICATION_MIX[mid]
        share = P.CSL_SHARE_ANCHOR[mid]
        for q_idx, period in enumerate(quarters):
            total_q = _market_total_vol_at_quarter(mid, q_idx, len(quarters))
            for iid in P.INDICATIONS:
                ind_vol = total_q * mix[iid]
                csl_vol = ind_vol * share

                for source, noise_scale in [("IQVIA", 0.03), ("Adivo", 0.05), ("Internal", 0.01)]:
                    src_total = ind_vol * (1 + np.random.uniform(-noise_scale, noise_scale))
                    src_csl   = csl_vol * (1 + np.random.uniform(-noise_scale, noise_scale))
                    rows.append((mid, period, "Q", iid, round(src_total, 1),
                                 round(src_csl, 1), source))
    conn.executemany(
        """INSERT INTO volume_history
           (market_id, period, period_type, indication_id,
            total_market_vol_g, csl_vol_g, source)
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        rows,
    )
    print(f"  seeded {len(rows)} volume history rows")


def seed_price_history(conn):
    rows = []
    quarters = _quarters(2021, P.HISTORY_QUARTERS_BACK)
    for mid in P.MARKETS:
        net = P.NET_PRICE_PER_GRAM[mid]["price"]
        cur = P.NET_PRICE_PER_GRAM[mid]["currency"]
        list_p = net * 1.5  # rough list-net relationship
        # mild price erosion over time in tender markets, mild inflation in others
        erosion_per_year = {"ES": -0.03, "IT": -0.02, "AU": -0.02, "MX": -0.04}
        inflation_per_year = {"US": 0.02, "DE": 0.01, "CH": 0.005}
        rate = erosion_per_year.get(mid, inflation_per_year.get(mid, 0))

        for q_idx, period in enumerate(quarters):
            quarters_back = len(quarters) - 1 - q_idx
            factor = (1 + rate) ** (-quarters_back / 4)
            for iid in P.INDICATIONS:
                rows.append((
                    mid, period, iid,
                    round(list_p * factor, 2),
                    round(net * factor * (1 + np.random.uniform(-0.01, 0.01)), 2),
                    cur
                ))
    conn.executemany(
        """INSERT INTO price_history
           (market_id, period, indication_id, list_price_local, net_price_local, currency)
           VALUES (?, ?, ?, ?, ?, ?)""",
        rows,
    )
    print(f"  seeded {len(rows)} price history rows")


def seed_tender_register(conn):
    rows = []
    for mid, mdata in P.TENDER_MARKETS.items():
        for c in mdata["contracts"]:
            rows.append((
                c["contract_id"], mid, "ALL", c["awarded_to"],
                c["award_date"], c["expiry_date"], c["annual_vol_g"],
                c["price_per_g"], c["incumbent"], "active",
                "default", "win_prob", None,
                0.65 if c["incumbent"] else 0.35,    # win prob base
                -0.08, -0.04, -0.01,                  # price erosion P10/P50/P90
                c["notes"]
            ))
    conn.executemany(
        """INSERT INTO tender_register
           (contract_id, market_id, indication_scope, awarded_to,
            award_date, expiry_date, awarded_vol_g_annual, awarded_price_local,
            incumbent_flag, status, renewal_override, engine_selector,
            manual_share_allocation_json, win_prob_base,
            price_erosion_min, price_erosion_mode, price_erosion_max, notes)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        rows,
    )
    print(f"  seeded {len(rows)} tender contracts")


def seed_tolling(conn):
    rows = []
    for mid, t in P.TOLLING_MARKETS.items():
        rows.append((
            mid, t["tolling_pct_base"], t["tolling_pct_min"],
            t["tolling_pct_mode"], t["tolling_pct_max"],
            t["fee_per_liter"], t["contract_expiry"],
            t["counterparty"], t["conversion_pathway_enabled"]
        ))
    conn.executemany(
        """INSERT INTO tolling_inputs
           (market_id, tolling_pct_base, tolling_pct_min, tolling_pct_mode,
            tolling_pct_max, fee_per_liter_local, contract_expiry, counterparty,
            conversion_pathway_enabled)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        rows,
    )
    print(f"  seeded {len(rows)} tolling configs")


def seed_conversion_events(conn):
    """Spain has conversion pathway enabled. Seed a sample event."""
    rows = [(
        "CONV-ES-001", "ES", "time", "2027-12-31", None,
        0.20, 0.40, 0.60, "pending",
        "Sample tolling-to-organic conversion at contract expiry"
    )]
    conn.executemany(
        """INSERT INTO conversion_events
           (event_id, market_id, trigger_type, trigger_date, parent_event_id,
            conversion_rate_min, conversion_rate_mode, conversion_rate_max,
            status, notes)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        rows,
    )
    print(f"  seeded {len(rows)} conversion events")


def seed_share_history(conn):
    """Build competitive share history. CSL anchor + Big 4 roughly summing to 1."""
    rows = []
    quarters = _quarters(2021, P.HISTORY_QUARTERS_BACK)
    for mid in P.MARKETS:
        csl = P.CSL_SHARE_ANCHOR[mid]
        # remainder split among Grifols, Takeda, Octa, Other roughly
        rem = 1 - csl
        gri = rem * 0.35
        tak = rem * 0.30
        oct_ = rem * 0.25
        oth = rem * 0.10
        for q_idx, period in enumerate(quarters):
            csl_q = csl + np.random.uniform(-0.01, 0.01)
            gri_q = gri + np.random.uniform(-0.01, 0.01)
            tak_q = tak + np.random.uniform(-0.01, 0.01)
            oct_q = oct_ + np.random.uniform(-0.01, 0.01)
            oth_q = max(0, 1 - (csl_q + gri_q + tak_q + oct_q))
            for iid in P.INDICATIONS:
                rows.append((mid, iid, period,
                             round(csl_q, 4), round(gri_q, 4),
                             round(tak_q, 4), round(oct_q, 4),
                             round(oth_q, 4), "Adivo (placeholder)"))
    conn.executemany(
        """INSERT INTO share_competitive
           (market_id, indication_id, period, csl_share, grifols_share,
            takeda_share, octa_share, other_share, source)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        rows,
    )
    print(f"  seeded {len(rows)} share history rows")


def seed_sample_events(conn):
    """A handful of sample events to demonstrate the event library structure."""
    rows = [
        ("EVT-001", "US", "MG", "Efgartigimod label expansion impact",
         "competitor_label_expansion", 0.85, None, None, "share",
         "Pert", -0.04, -0.02, -0.01, 1, 3, 6, "s_curve", "permanent", None,
         "vyvgart pulling MG share", True),
        ("EVT-002", "DE", "CIDP", "Subcutaneous IG uptake acceleration",
         "format_shift", 0.70, None, None, "volume",
         "Triang", 0.02, 0.05, 0.10, 2, 5, 10, "s_curve", "permanent", None,
         "SCIG uptake", True),
        ("EVT-003", "ES", None, "Plasma supply shock (industry-wide)",
         "supply_shock", 0.15, None, None, "volume",
         "Triang", -0.10, -0.05, -0.02, 1, 4, 8, "step", "decay", 4,
         "industry-wide plasma supply event", True),
        ("EVT-004", "AU", None, "NBA contract reopening",
         "tender_renewal", 0.60, None, None, "volume",
         "Pert", -0.05, 0.0, 0.05, 6, 8, 10, "step", "permanent", None,
         "Linked to AU-NBA-001 expiry", True),
    ]
    conn.executemany(
        """INSERT INTO events
           (event_id, market_id, indication_id, event_name, event_type,
            p_trigger, parent_event_id, p_conditional, target_stream,
            impact_dist_type, impact_min, impact_mode, impact_max,
            timing_min_q, timing_mode_q, timing_max_q,
            uptake_curve_type, persistence_type, half_life_q,
            notes, active_flag)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        rows,
    )
    print(f"  seeded {len(rows)} sample events")


def main(reset: bool = True):
    if reset:
        print("Resetting database...")
        reset_db()

    conn = get_conn()
    print("Seeding dummy data...")
    seed_clusters(conn)
    seed_markets(conn)
    seed_indications(conn)
    seed_market_indication_config(conn)
    seed_epi_inputs(conn)
    seed_volume_history(conn)
    seed_price_history(conn)
    seed_tender_register(conn)
    seed_tolling(conn)
    seed_conversion_events(conn)
    seed_share_history(conn)
    seed_sample_events(conn)
    conn.close()
    print("\nDone. Database at: ig_forecaster.duckdb")


if __name__ == "__main__":
    main()
