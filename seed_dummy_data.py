"""Public reference values used to scale dummy data.

All values are pulled from publicly published sources or reasonable estimates
based on published ranges. This is dummy data, not production data.

Sources:
- Jeffrey Modell Foundation (PID prevalence)
- Orphanet (CIDP, MG)
- Platelet Disorder Support Association (ITP)
- Marketing Research Bureau (MRB) public summaries (market sizing)
- ECB / public FX feeds (FX rates)
- Public press releases (NBA Australia, Spanish regional tenders)

Format: per-100k diagnosed prevalence, treatment rate, IG share of treated.
"""

# ─── CLUSTERS ──────────────────────────────────────────────

CLUSTERS = {
    "US":    {"name": "United States"},
    "DACH":  {"name": "DACH (Germany, Austria, Switzerland)"},
    "EUCAN": {"name": "Europe & Canada"},
    "MIDEMEA": {"name": "Middle East, Africa, India, Turkey"},
    "APAC":  {"name": "Asia Pacific"},
    "PBA":   {"name": "Pacific, Brazil, Americas (LatAm)"},
}

# ─── PILOT MARKETS ─────────────────────────────────────────
# major_flag = epi-anchored (full epi reconciliation)
# others get derived patient estimate using cluster-average g/pt/yr

MARKETS = {
    "US":  {"name": "United States", "cluster": "US",      "iso": "USA", "currency": "USD", "fx": 1.00, "major": True},
    "DE":  {"name": "Germany",       "cluster": "DACH",    "iso": "DEU", "currency": "EUR", "fx": 1.08, "major": True},
    "CH":  {"name": "Switzerland",   "cluster": "DACH",    "iso": "CHE", "currency": "CHF", "fx": 1.12, "major": True},
    "ES":  {"name": "Spain",         "cluster": "EUCAN",   "iso": "ESP", "currency": "EUR", "fx": 1.08, "major": True},
    "IT":  {"name": "Italy",         "cluster": "EUCAN",   "iso": "ITA", "currency": "EUR", "fx": 1.08, "major": True},
    "AU":  {"name": "Australia",     "cluster": "APAC",    "iso": "AUS", "currency": "AUD", "fx": 0.66, "major": True},
    "MX":  {"name": "Mexico",        "cluster": "PBA",     "iso": "MEX", "currency": "MXN", "fx": 0.058, "major": False},
}

# ─── INDICATIONS ───────────────────────────────────────────

INDICATIONS = {
    "PID":    {"name": "Primary Immunodeficiency",   "epi_anchored": True,  "sort": 1},
    "SID":    {"name": "Secondary Immunodeficiency", "epi_anchored": False, "sort": 2},
    "CIDP":   {"name": "Chronic Inflammatory Demyelinating Polyneuropathy", "epi_anchored": True, "sort": 3},
    "MG":     {"name": "Myasthenia Gravis",          "epi_anchored": True,  "sort": 4},
    "ITP":    {"name": "Immune Thrombocytopenia",    "epi_anchored": True,  "sort": 5},
    "OTHER":  {"name": "All Others",                  "epi_anchored": False, "sort": 6},
}

# ─── EPIDEMIOLOGY (per 100,000) ────────────────────────────
# Diagnosed prevalence per 100k population.
# Public source ranges; midpoints used for major markets.

EPI_REFERENCE = {
    # indication: {market_id: {diag_prev_per_100k, tx_rate_pct, ig_share_pct, g_per_pt_per_yr}}
    "PID": {
        "US":  {"diag_prev_per_100k": 7.0,  "tx_rate_pct": 70, "ig_share_pct": 85, "g_per_pt_per_yr": 380},
        "DE":  {"diag_prev_per_100k": 5.5,  "tx_rate_pct": 65, "ig_share_pct": 80, "g_per_pt_per_yr": 350},
        "CH":  {"diag_prev_per_100k": 6.8,  "tx_rate_pct": 75, "ig_share_pct": 85, "g_per_pt_per_yr": 380},
        "ES":  {"diag_prev_per_100k": 4.0,  "tx_rate_pct": 55, "ig_share_pct": 78, "g_per_pt_per_yr": 320},
        "IT":  {"diag_prev_per_100k": 4.5,  "tx_rate_pct": 60, "ig_share_pct": 78, "g_per_pt_per_yr": 320},
        "AU":  {"diag_prev_per_100k": 5.8,  "tx_rate_pct": 70, "ig_share_pct": 82, "g_per_pt_per_yr": 360},
        "MX":  {"diag_prev_per_100k": 1.5,  "tx_rate_pct": 35, "ig_share_pct": 65, "g_per_pt_per_yr": 280},
    },
    "CIDP": {
        "US":  {"diag_prev_per_100k": 8.0,  "tx_rate_pct": 80, "ig_share_pct": 70, "g_per_pt_per_yr": 1800},
        "DE":  {"diag_prev_per_100k": 7.0,  "tx_rate_pct": 78, "ig_share_pct": 65, "g_per_pt_per_yr": 1700},
        "CH":  {"diag_prev_per_100k": 7.5,  "tx_rate_pct": 80, "ig_share_pct": 70, "g_per_pt_per_yr": 1800},
        "ES":  {"diag_prev_per_100k": 5.5,  "tx_rate_pct": 70, "ig_share_pct": 60, "g_per_pt_per_yr": 1600},
        "IT":  {"diag_prev_per_100k": 6.0,  "tx_rate_pct": 72, "ig_share_pct": 62, "g_per_pt_per_yr": 1600},
        "AU":  {"diag_prev_per_100k": 7.0,  "tx_rate_pct": 78, "ig_share_pct": 68, "g_per_pt_per_yr": 1700},
        "MX":  {"diag_prev_per_100k": 2.0,  "tx_rate_pct": 40, "ig_share_pct": 50, "g_per_pt_per_yr": 1400},
    },
    "MG": {
        "US":  {"diag_prev_per_100k": 20.0, "tx_rate_pct": 85, "ig_share_pct": 18, "g_per_pt_per_yr": 1200},
        "DE":  {"diag_prev_per_100k": 22.0, "tx_rate_pct": 82, "ig_share_pct": 15, "g_per_pt_per_yr": 1100},
        "CH":  {"diag_prev_per_100k": 20.0, "tx_rate_pct": 85, "ig_share_pct": 18, "g_per_pt_per_yr": 1200},
        "ES":  {"diag_prev_per_100k": 18.0, "tx_rate_pct": 75, "ig_share_pct": 12, "g_per_pt_per_yr": 1000},
        "IT":  {"diag_prev_per_100k": 19.0, "tx_rate_pct": 78, "ig_share_pct": 13, "g_per_pt_per_yr": 1000},
        "AU":  {"diag_prev_per_100k": 21.0, "tx_rate_pct": 82, "ig_share_pct": 17, "g_per_pt_per_yr": 1100},
        "MX":  {"diag_prev_per_100k": 8.0,  "tx_rate_pct": 50, "ig_share_pct": 8,  "g_per_pt_per_yr": 900},
    },
    "ITP": {
        "US":  {"diag_prev_per_100k": 12.0, "tx_rate_pct": 70, "ig_share_pct": 25, "g_per_pt_per_yr": 200},
        "DE":  {"diag_prev_per_100k": 14.0, "tx_rate_pct": 72, "ig_share_pct": 22, "g_per_pt_per_yr": 180},
        "CH":  {"diag_prev_per_100k": 13.0, "tx_rate_pct": 72, "ig_share_pct": 25, "g_per_pt_per_yr": 200},
        "ES":  {"diag_prev_per_100k": 10.0, "tx_rate_pct": 65, "ig_share_pct": 20, "g_per_pt_per_yr": 170},
        "IT":  {"diag_prev_per_100k": 11.0, "tx_rate_pct": 68, "ig_share_pct": 22, "g_per_pt_per_yr": 180},
        "AU":  {"diag_prev_per_100k": 12.0, "tx_rate_pct": 70, "ig_share_pct": 23, "g_per_pt_per_yr": 190},
        "MX":  {"diag_prev_per_100k": 5.0,  "tx_rate_pct": 45, "ig_share_pct": 15, "g_per_pt_per_yr": 150},
    },
}

# ─── POPULATION (millions, public) ─────────────────────────

POPULATION = {
    "US": 335_000_000,
    "DE": 84_000_000,
    "CH": 8_800_000,
    "ES": 48_000_000,
    "IT": 59_000_000,
    "AU": 26_500_000,
    "MX": 129_000_000,
}

# ─── MARKET SIZE ANCHORS (g of IG / year, total market) ────
# Based on public MRB summary ranges and known per-capita usage figures.
# Per-capita IG use roughly: US 250-280g/1000pop, EU big-5 100-180g/1000pop,
# Australia 200-220g/1000pop, MX 30-50g/1000pop.

PER_CAPITA_G_PER_1000 = {
    "US": 270,
    "DE": 180,
    "CH": 220,
    "ES": 130,
    "IT": 120,
    "AU": 210,
    "MX": 35,
}

# Indication mix as % of total IG volume (public benchmarks, varies by market)
DEFAULT_INDICATION_MIX = {
    "US":  {"PID": 0.18, "SID": 0.32, "CIDP": 0.22, "MG": 0.06, "ITP": 0.05, "OTHER": 0.17},
    "DE":  {"PID": 0.16, "SID": 0.30, "CIDP": 0.24, "MG": 0.06, "ITP": 0.06, "OTHER": 0.18},
    "CH":  {"PID": 0.20, "SID": 0.28, "CIDP": 0.23, "MG": 0.06, "ITP": 0.05, "OTHER": 0.18},
    "ES":  {"PID": 0.14, "SID": 0.34, "CIDP": 0.20, "MG": 0.05, "ITP": 0.07, "OTHER": 0.20},
    "IT":  {"PID": 0.15, "SID": 0.33, "CIDP": 0.21, "MG": 0.05, "ITP": 0.06, "OTHER": 0.20},
    "AU":  {"PID": 0.17, "SID": 0.31, "CIDP": 0.23, "MG": 0.06, "ITP": 0.06, "OTHER": 0.17},
    "MX":  {"PID": 0.12, "SID": 0.36, "CIDP": 0.16, "MG": 0.04, "ITP": 0.08, "OTHER": 0.24},
}

# ─── PRICING (net price per gram, local currency) ──────────
# Public benchmarks vary widely. These are reasonable placeholders.

NET_PRICE_PER_GRAM = {
    "US":  {"price": 95,  "currency": "USD"},   # commercial blended
    "DE":  {"price": 55,  "currency": "EUR"},
    "CH":  {"price": 70,  "currency": "CHF"},
    "ES":  {"price": 42,  "currency": "EUR"},   # post-tender mix
    "IT":  {"price": 45,  "currency": "EUR"},
    "AU":  {"price": 65,  "currency": "AUD"},   # post-NBA tender
    "MX":  {"price": 800, "currency": "MXN"},
}

# ─── CSL SHARE ANCHORS (% of total market volume) ──────────
# Big 4 fractionators: CSL, Grifols, Takeda, Octapharma.
# Public ranges suggest CSL global IG share ~25-30%, varies by market.

CSL_SHARE_ANCHOR = {
    "US":  0.30,
    "DE":  0.28,
    "CH":  0.32,
    "ES":  0.22,
    "IT":  0.24,
    "AU":  0.65,   # CSL is the dominant fractionator for Australian plasma
    "MX":  0.20,
}

# ─── TENDER MARKETS ────────────────────────────────────────
# Public references: Australia NBA contracts, Spanish regional tenders (CatSalut, SAS, etc.)

TENDER_MARKETS = {
    "ES": {
        "active": True,
        "contracts": [
            {
                "contract_id": "ES-CAT-001",
                "awarded_to": "CSL",
                "award_date": "2023-04-01",
                "expiry_date": "2026-03-31",
                "annual_vol_g": 1_200_000,
                "price_per_g": 41,
                "incumbent": True,
                "notes": "Catalonia regional tender (placeholder)"
            },
            {
                "contract_id": "ES-AND-001",
                "awarded_to": "Grifols",
                "award_date": "2024-01-01",
                "expiry_date": "2026-12-31",
                "annual_vol_g": 900_000,
                "price_per_g": 40,
                "incumbent": False,
                "notes": "Andalusia regional tender (placeholder)"
            },
        ]
    },
    "AU": {
        "active": True,
        "contracts": [
            {
                "contract_id": "AU-NBA-001",
                "awarded_to": "CSL",
                "award_date": "2022-01-01",
                "expiry_date": "2027-12-31",
                "annual_vol_g": 5_500_000,
                "price_per_g": 62,
                "incumbent": True,
                "notes": "NBA national supply contract (placeholder)"
            },
        ]
    },
    "IT": {
        "active": True,
        "contracts": [
            {
                "contract_id": "IT-LOM-001",
                "awarded_to": "CSL",
                "award_date": "2024-06-01",
                "expiry_date": "2026-05-31",
                "annual_vol_g": 700_000,
                "price_per_g": 44,
                "incumbent": True,
                "notes": "Lombardy regional tender (placeholder)"
            },
        ]
    },
    "MX": {
        "active": True,
        "contracts": [
            {
                "contract_id": "MX-IMSS-001",
                "awarded_to": "Grifols",
                "award_date": "2024-01-01",
                "expiry_date": "2026-12-31",
                "annual_vol_g": 600_000,
                "price_per_g": 720,
                "incumbent": False,
                "notes": "IMSS consolidated tender (placeholder)"
            },
        ]
    },
}

# ─── TOLLING MARKETS ───────────────────────────────────────
# Spain and Australia for the pilot.

TOLLING_MARKETS = {
    "ES": {
        "tolling_pct_base": 0.08,
        "tolling_pct_min":  0.05,
        "tolling_pct_mode": 0.08,
        "tolling_pct_max":  0.12,
        "fee_per_liter": 110,
        "currency": "EUR",
        "contract_expiry": "2027-12-31",
        "counterparty": "Spanish national plasma program (placeholder)",
        "conversion_pathway_enabled": True,
    },
    "AU": {
        "tolling_pct_base": 0.95,   # Australia plasma fractionation is ~entirely toll
        "tolling_pct_min":  0.88,
        "tolling_pct_mode": 0.95,
        "tolling_pct_max":  0.98,
        "fee_per_liter": 220,
        "currency": "AUD",
        "contract_expiry": "2027-12-31",
        "counterparty": "NBA tolling agreement (placeholder)",
        "conversion_pathway_enabled": False,
    },
}

# ─── HISTORICAL HORIZON ────────────────────────────────────

HISTORY_QUARTERS_BACK = 20      # 5 years
FORECAST_YEARS = 5
FORECAST_Y1_MONTHLY = True
