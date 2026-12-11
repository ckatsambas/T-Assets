#!/usr/bin/env python3
"""
EU Tokenized Funds & Digital Bonds: data pipeline
=================================================

Project : EU Tokenized Funds - Market Database and Luxembourg Launch Strategy
Author  : Christos Katsampas
Stack   : Python 3.10+ standard library only (sqlite3, csv, json, argparse)

What it does
------------
  1. EXTRACT    Read curated issuance records from data/issuances.csv and the
                strategy scoring grid from data/strategy_options.csv.
  2. VALIDATE   Check every record against controlled vocabularies, ISO codes,
                dates (no future launches, maturity after launch), numbers and
                product rules (a digital bond must use the DIGITAL_BOND
                structure and vice versa). Bad rows are logged and skipped.
  3. TRANSFORM  Normalise names, split multi-value fields, convert sizes to
                EUR millions with a dated FX table, derive launch year and the
                EU/EEA flag.
  4. LOAD       Write a normalised SQLite database: issuers, platforms,
                instruments, bond_terms (second product table), networks,
                legal frames, distribution countries, strategy options.
  5. ANALYSE    Run 13 strategy queries, export each to output/<name>.csv and
                (optionally) one JSON file that feeds the project website.

The SQL is ANSI-friendly and ports to PostgreSQL with small edits
(AUTOINCREMENT -> GENERATED ALWAYS AS IDENTITY, group_concat -> string_agg).

Usage
-----
  python pipeline/tokenized_funds_pipeline.py                       # default data
  python pipeline/tokenized_funds_pipeline.py --json docs/assets/site_data.json
  python pipeline/tokenized_funds_pipeline.py --csv my_rows.csv     # another file
  python pipeline/tokenized_funds_pipeline.py --template            # empty CSV

Data honesty rule
-----------------
Every row carries a source_url and a verified flag (primary | press |
unverified). Fields a source did not state are left empty (NULL), never
guessed. Query 08 reports how complete the data is.
"""

from __future__ import annotations

import argparse
import csv
import json
import logging
import sqlite3
import sys
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

ROOT = Path(__file__).resolve().parent.parent
DATA_CSV = ROOT / "data" / "issuances.csv"
OPTIONS_CSV = ROOT / "data" / "strategy_options.csv"
DB_PATH = ROOT / "db" / "tokenized_funds.db"
OUTPUT_DIR = ROOT / "output"
SQL_DIR = ROOT / "sql"

# Foreign currency units per 1 EUR: ECB-based daily parities published by
# Banque de France for 7 Dec 2026. One fixed date keeps sizes comparable.
FX_PER_EUR = {"EUR": 1.0, "USD": 1.0865, "GBP": 0.8367, "CHF": 0.9259, "SEK": 11.2140}
FX_AS_OF = "2026-12-07 (ECB-based daily parities, Banque de France)"
FX_SOURCE = "https://www.banque-france.fr/en/statistics/rates-and-prices/exchange-rates-daily-parities-2026-12-07"

INSTRUMENT_TYPES = {"MMF", "BOND_FUND", "EQUITY_FUND", "PRIVATE_MARKETS", "ELTIF", "DIGITAL_BOND", "OTHER"}
STRUCTURES = {"NATIVE_FUND", "TOKENIZED_SHARE_CLASS", "MIRROR_TOKEN", "DIGITAL_BOND"}
LEGAL_FRAMES = {"UCITS", "AIF", "MMFR", "ELTIF", "EWPG", "DLT_PILOT", "OTHER"}
INVESTOR_ACCESS = {"RETAIL", "PROFESSIONAL", "INSTITUTIONAL", "MIXED"}
ISSUER_TYPES = {"ASSET_MANAGER", "BANK", "SUPRANATIONAL", "SOVEREIGN", "AGENCY", "CORPORATE", "FINTECH"}
DLT_TYPES = {"PUBLIC_PERMISSIONLESS", "PUBLIC_PERMISSIONED", "PRIVATE"}
DATE_PRECISION = {"DAY", "MONTH", "YEAR"}
SIZE_SCOPES = {"TOKENIZED", "WHOLE_FUND", "ISSUE"}
CASH_SETTLEMENT = {"OFF_CHAIN", "COMMERCIAL_BANK_TOKEN", "CENTRAL_BANK_MONEY", "STABLECOIN"}
VERIFIED = {"primary", "press", "unverified"}

EU_EEA = {
    "AT", "BE", "BG", "HR", "CY", "CZ", "DK", "EE", "FI", "FR", "DE", "GR", "HU", "IE", "IT",
    "LV", "LT", "LU", "MT", "NL", "PL", "PT", "RO", "SK", "SI", "ES", "SE", "IS", "LI", "NO",
}

CSV_COLUMNS = [
    "instrument_name", "issuer_name", "issuer_type", "issuer_hq",
    "instrument_type", "structure", "legal_frames",              # legal_frames: ';'-separated
    "domicile", "currency", "launch_date", "launch_date_precision",
    "investor_access", "size_amount_m", "size_currency", "size_as_of", "size_scope",
    "platform_name", "networks", "dlt_type",                     # networks: ';'-separated
    "distribution_countries",                                    # ';'-separated ISO-2
    "coupon_pct", "maturity_date", "cash_settlement",            # digital bonds only
    "source_url", "verified", "notes",
]

OPTION_COLUMNS = ["option_code", "option_name", "criterion", "weight", "score", "rationale"]

log = logging.getLogger("pipeline")

# ---------------------------------------------------------------------------
# 4. LOAD: schema
# ---------------------------------------------------------------------------

SCHEMA_SQL = """
PRAGMA foreign_keys = ON;

DROP VIEW  IF EXISTS v_bonds;
DROP VIEW  IF EXISTS v_funds;
DROP VIEW  IF EXISTS v_instruments;
DROP TABLE IF EXISTS bond_terms;
DROP TABLE IF EXISTS instrument_networks;
DROP TABLE IF EXISTS instrument_distribution;
DROP TABLE IF EXISTS instrument_legal_frames;
DROP TABLE IF EXISTS instruments;
DROP TABLE IF EXISTS platforms;
DROP TABLE IF EXISTS issuers;
DROP TABLE IF EXISTS strategy_options;
DROP TABLE IF EXISTS pipeline_runs;

CREATE TABLE issuers (
    issuer_id     INTEGER PRIMARY KEY AUTOINCREMENT,
    name          TEXT NOT NULL UNIQUE,
    issuer_type   TEXT NOT NULL,
    hq_country    TEXT CHECK (hq_country IS NULL OR length(hq_country) = 2)
);

-- Tokenization platform or provider (Kinexys, HSBC Orion, D7 DLT, Spiko ...)
CREATE TABLE platforms (
    platform_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    name          TEXT NOT NULL UNIQUE
);

CREATE TABLE instruments (
    instrument_id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name                   TEXT NOT NULL UNIQUE,
    issuer_id              INTEGER NOT NULL REFERENCES issuers(issuer_id),
    platform_id            INTEGER REFERENCES platforms(platform_id),
    product_family         TEXT NOT NULL CHECK (product_family IN ('FUND','BOND')),
    instrument_type        TEXT NOT NULL,
    structure              TEXT NOT NULL,
    domicile               TEXT CHECK (domicile IS NULL OR length(domicile) = 2),
    is_eu_eea              INTEGER,           -- 1/0, NULL when domicile unknown
    currency               TEXT CHECK (currency IS NULL OR length(currency) = 3),
    launch_date            TEXT,              -- ISO 8601: YYYY, YYYY-MM or YYYY-MM-DD
    launch_date_precision  TEXT,
    launch_year            INTEGER,
    investor_access        TEXT,
    dlt_type               TEXT,
    size_eur_m             REAL CHECK (size_eur_m IS NULL OR size_eur_m >= 0),
    size_scope             TEXT,              -- TOKENIZED | WHOLE_FUND | ISSUE
    size_as_of             TEXT,
    source_url             TEXT NOT NULL,
    verified               TEXT NOT NULL CHECK (verified IN ('primary','press','unverified')),
    notes                  TEXT,
    loaded_at              TEXT NOT NULL DEFAULT (datetime('now'))
);

-- Second product table: terms that only exist for digital bonds (1:1)
CREATE TABLE bond_terms (
    instrument_id    INTEGER PRIMARY KEY REFERENCES instruments(instrument_id) ON DELETE CASCADE,
    coupon_pct       REAL CHECK (coupon_pct IS NULL OR coupon_pct BETWEEN -5 AND 25),
    maturity_date    TEXT,
    cash_settlement  TEXT
);

CREATE TABLE instrument_legal_frames (
    instrument_id  INTEGER NOT NULL REFERENCES instruments(instrument_id) ON DELETE CASCADE,
    legal_frame    TEXT NOT NULL,
    PRIMARY KEY (instrument_id, legal_frame)
);

CREATE TABLE instrument_distribution (
    instrument_id  INTEGER NOT NULL REFERENCES instruments(instrument_id) ON DELETE CASCADE,
    country        TEXT NOT NULL CHECK (length(country) = 2),
    PRIMARY KEY (instrument_id, country)
);

CREATE TABLE instrument_networks (
    instrument_id  INTEGER NOT NULL REFERENCES instruments(instrument_id) ON DELETE CASCADE,
    network        TEXT NOT NULL,
    PRIMARY KEY (instrument_id, network)
);

CREATE TABLE strategy_options (
    option_code  TEXT NOT NULL,
    option_name  TEXT NOT NULL,
    criterion    TEXT NOT NULL,
    weight       REAL NOT NULL CHECK (weight > 0 AND weight <= 1),
    score        INTEGER NOT NULL CHECK (score BETWEEN 1 AND 5),
    rationale    TEXT,
    PRIMARY KEY (option_code, criterion)
);

CREATE TABLE pipeline_runs (
    run_id        INTEGER PRIMARY KEY AUTOINCREMENT,
    run_at        TEXT NOT NULL DEFAULT (datetime('now')),
    rows_read     INTEGER, rows_loaded INTEGER, rows_rejected INTEGER,
    fx_as_of      TEXT
);

CREATE INDEX idx_instr_family   ON instruments(product_family);
CREATE INDEX idx_instr_domicile ON instruments(domicile);
CREATE INDEX idx_instr_year     ON instruments(launch_year);
CREATE INDEX idx_instr_issuer   ON instruments(issuer_id);

-- One wide view for analysis, the website and any BI tool.
CREATE VIEW v_instruments AS
SELECT  i.instrument_id, i.name AS instrument, s.name AS issuer, s.issuer_type, s.hq_country,
        i.product_family, i.instrument_type, i.structure, i.domicile, i.is_eu_eea, i.currency,
        i.launch_date, i.launch_year, i.investor_access, i.dlt_type,
        i.size_eur_m, i.size_scope, p.name AS platform,
        (SELECT group_concat(network, '; ') FROM instrument_networks n
          WHERE n.instrument_id = i.instrument_id) AS networks,
        (SELECT group_concat(legal_frame, '; ') FROM instrument_legal_frames f
          WHERE f.instrument_id = i.instrument_id) AS legal_frames,
        (SELECT count(*) FROM instrument_distribution d
          WHERE d.instrument_id = i.instrument_id) AS n_distribution_countries,
        b.coupon_pct, b.maturity_date, b.cash_settlement,
        i.verified, i.source_url, i.notes
FROM instruments i
JOIN issuers s          ON s.issuer_id = i.issuer_id
LEFT JOIN platforms p   ON p.platform_id = i.platform_id
LEFT JOIN bond_terms b  ON b.instrument_id = i.instrument_id;

CREATE VIEW v_funds AS SELECT * FROM v_instruments WHERE product_family = 'FUND';
CREATE VIEW v_bonds AS SELECT * FROM v_instruments WHERE product_family = 'BOND';
"""

# ---------------------------------------------------------------------------
# 5. ANALYSE: strategy queries (each exported to output/<name>.csv)
# ---------------------------------------------------------------------------

EU_LIST = ",".join(f"'{c}'" for c in sorted(EU_EEA))

ANALYSIS_QUERIES: dict[str, tuple[str, str]] = {
    "01_fund_market_by_domicile": (
        "Where are tokenized funds domiciled, and what share does Luxembourg hold?",
        """
        SELECT  coalesce(domicile, 'unknown') AS domicile,
                CASE is_eu_eea WHEN 1 THEN 'EU/EEA' WHEN 0 THEN 'non-EU' ELSE 'unknown' END AS region,
                count(*) AS n_products,
                round(100.0 * count(*) / (SELECT count(*) FROM instruments
                                           WHERE product_family = 'FUND'), 1) AS pct_all_funds,
                round(100.0 * count(*) / nullif((SELECT count(*) FROM instruments
                                           WHERE product_family = 'FUND' AND is_eu_eea = 1), 0), 1)
                    AS pct_eu_funds,
                group_concat(DISTINCT s.name) AS issuers
        FROM instruments i JOIN issuers s ON s.issuer_id = i.issuer_id
        WHERE product_family = 'FUND'
        GROUP BY domicile
        ORDER BY n_products DESC, domicile;
        """,
    ),
    "02_launches_by_year": (
        "How fast is the market growing? Launches per year, funds and bonds, with running totals.",
        """
        WITH per_year AS (
            SELECT launch_year, product_family, count(*) AS n_launches,
                   round(sum(CASE WHEN size_scope = 'ISSUE' THEN size_eur_m END), 1) AS bond_issued_eur_m
            FROM instruments
            WHERE launch_year IS NOT NULL
            GROUP BY launch_year, product_family
        )
        SELECT  launch_year, product_family, n_launches,
                sum(n_launches) OVER (PARTITION BY product_family ORDER BY launch_year
                                      ROWS UNBOUNDED PRECEDING) AS cumulative_launches,
                bond_issued_eur_m
        FROM per_year
        ORDER BY launch_year, product_family;
        """,
    ),
    "03_fund_structure_choice": (
        "Native tokenized fund, tokenized share class, or third-party mirror token?",
        """
        SELECT  structure,
                count(*) AS n_products,
                count(DISTINCT issuer_id) AS n_issuers,
                round(100.0 * count(*) / (SELECT count(*) FROM instruments
                                           WHERE product_family = 'FUND'), 1) AS pct,
                sum(CASE WHEN launch_year >= 2026 THEN 1 ELSE 0 END) AS launched_2026
        FROM instruments
        WHERE product_family = 'FUND'
        GROUP BY structure
        ORDER BY n_products DESC;
        """,
    ),
    "04_chain_choice": (
        "Public or private ledgers, and which networks? (funds and bonds)",
        """
        SELECT  i.product_family,
                coalesce(i.dlt_type, 'not disclosed') AS dlt_type,
                coalesce(n.network, 'not disclosed')  AS network,
                count(DISTINCT i.instrument_id) AS n_products,
                group_concat(DISTINCT s.name) AS issuers
        FROM instruments i
        JOIN issuers s                  ON s.issuer_id = i.issuer_id
        LEFT JOIN instrument_networks n ON n.instrument_id = i.instrument_id
        GROUP BY i.product_family, i.dlt_type, n.network
        ORDER BY i.product_family DESC, n_products DESC, network;
        """,
    ),
    "05_competitor_map": (
        "Who are the fund competitors, how active are they, and where do they play?",
        """
        WITH per_issuer AS (
            SELECT  s.name AS issuer, s.issuer_type, s.hq_country,
                    count(*) AS n_products,
                    min(i.launch_date) AS first_launch,
                    group_concat(DISTINCT i.structure) AS structures,
                    group_concat(DISTINCT i.domicile) AS domiciles,
                    sum(CASE WHEN i.investor_access IN ('RETAIL','MIXED') THEN 1 ELSE 0 END) AS retail_open,
                    sum(CASE WHEN i.dlt_type = 'PUBLIC_PERMISSIONLESS' THEN 1 ELSE 0 END) AS on_public_chain
            FROM instruments i JOIN issuers s ON s.issuer_id = i.issuer_id
            WHERE i.product_family = 'FUND'
            GROUP BY s.issuer_id
        )
        SELECT *, RANK() OVER (ORDER BY n_products DESC, first_launch) AS activity_rank
        FROM per_issuer
        ORDER BY activity_rank;
        """,
    ),
    "06_white_space": (
        "Which fund product x investor segments have few or no tokenized EU offers?",
        """
        WITH types(t) AS (VALUES ('MMF'),('BOND_FUND'),('EQUITY_FUND'),('PRIVATE_MARKETS'),('ELTIF')),
             access(a) AS (VALUES ('RETAIL'),('PROFESSIONAL'),('INSTITUTIONAL'))
        SELECT  types.t AS instrument_type, access.a AS investor_segment,
                count(i.instrument_id) AS n_existing_products,
                CASE WHEN count(i.instrument_id) = 0 THEN 'open'
                     WHEN count(i.instrument_id) <= 2 THEN 'thin'
                     ELSE 'crowded' END AS competition
        FROM types CROSS JOIN access
        LEFT JOIN instruments i
               ON i.product_family = 'FUND'
              AND i.is_eu_eea = 1
              AND i.instrument_type = types.t
              AND (i.investor_access = access.a OR i.investor_access = 'MIXED')
        GROUP BY types.t, access.a
        ORDER BY n_existing_products DESC, instrument_type, investor_segment;
        """,
    ),
    "07_distribution_reach": (
        "Which markets are tokenized funds passported into?",
        f"""
        SELECT  d.country, count(*) AS n_products,
                CASE WHEN d.country IN ({EU_LIST}) THEN 'EU/EEA' ELSE 'non-EU' END AS region,
                group_concat(s.name, '; ') AS issuers
        FROM instrument_distribution d
        JOIN instruments i ON i.instrument_id = d.instrument_id
        JOIN issuers s     ON s.issuer_id = i.issuer_id
        WHERE i.product_family = 'FUND'
        GROUP BY d.country
        ORDER BY n_products DESC, d.country;
        """,
    ),
    "08_data_quality": (
        "How complete is the database? (method note)",
        """
        SELECT  product_family,
                count(*) AS n_rows,
                sum(launch_date IS NULL)      AS missing_launch_date,
                sum(domicile IS NULL)         AS missing_domicile,
                sum(dlt_type IS NULL)         AS missing_dlt_type,
                sum(size_eur_m IS NULL)       AS missing_size,
                sum(verified = 'primary')     AS primary_source,
                sum(verified = 'press')       AS press_source,
                sum(verified = 'unverified')  AS unverified,
                round(100.0 * (4 * count(*) - sum(launch_date IS NULL) - sum(domicile IS NULL)
                       - sum(dlt_type IS NULL) - sum(size_eur_m IS NULL)) / (4 * count(*)), 1)
                       AS completeness_pct
        FROM instruments
        GROUP BY product_family
        ORDER BY product_family DESC;
        """,
    ),
    "09_bond_issuers": (
        "Who issues digital bonds, how much, and how big is the largest deal?",
        """
        SELECT  s.issuer_type,
                count(*) AS n_bonds,
                count(DISTINCT s.issuer_id) AS n_issuers,
                round(sum(i.size_eur_m), 1) AS total_eur_m,
                round(max(i.size_eur_m), 1) AS largest_eur_m,
                round(avg(i.size_eur_m), 1) AS avg_eur_m
        FROM instruments i JOIN issuers s ON s.issuer_id = i.issuer_id
        WHERE i.product_family = 'BOND'
        GROUP BY s.issuer_type
        ORDER BY total_eur_m DESC;
        """,
    ),
    "10_bond_cash_settlement": (
        "How is the cash leg of digital bonds settled, and is it moving to central bank money?",
        """
        SELECT  i.launch_year,
                coalesce(b.cash_settlement, 'not disclosed') AS cash_settlement,
                count(*) AS n_bonds,
                round(sum(i.size_eur_m), 1) AS eur_m
        FROM instruments i JOIN bond_terms b ON b.instrument_id = i.instrument_id
        GROUP BY i.launch_year, b.cash_settlement
        ORDER BY i.launch_year, n_bonds DESC;
        """,
    ),
    "11_platform_concentration": (
        "Which tokenization platforms carry the market? (service-provider shortlist)",
        """
        SELECT  p.name AS platform,
                count(*) AS n_products,
                sum(i.product_family = 'FUND') AS n_funds,
                sum(i.product_family = 'BOND') AS n_bonds,
                round(sum(CASE WHEN i.size_scope IN ('ISSUE','TOKENIZED') THEN i.size_eur_m END), 1)
                    AS tokenized_or_issued_eur_m,
                group_concat(DISTINCT s.name) AS clients
        FROM instruments i
        JOIN platforms p ON p.platform_id = i.platform_id
        JOIN issuers s   ON s.issuer_id = i.issuer_id
        GROUP BY p.platform_id
        ORDER BY n_products DESC, platform;
        """,
    ),
    "12_luxembourg_footprint": (
        "How much of the activity touches Luxembourg (Luxembourg domicile or Luxembourg-based issuer)?",
        """
        SELECT  product_family,
                count(*) AS n_total,
                sum(domicile = 'LU') AS n_lu_domiciled,
                sum(domicile = 'LU' OR hq_country = 'LU') AS n_lu_domicile_or_seat,
                round(100.0 * sum(domicile = 'LU' OR hq_country = 'LU') / count(*), 1) AS pct_touching_lu,
                round(sum(CASE WHEN (domicile = 'LU' OR hq_country = 'LU') AND size_scope = 'ISSUE'
                               THEN size_eur_m END), 1) AS lu_bond_eur_m
        FROM v_instruments
        GROUP BY product_family
        ORDER BY product_family DESC;
        """,
    ),
    "13_entry_option_scores": (
        "Which entry route scores best for a mid-sized Luxembourg ManCo?",
        """
        WITH weighted AS (
            SELECT option_code, option_name,
                   round(sum(weight * score), 2) AS weighted_score,
                   sum(weight) AS weight_check,
                   max(CASE WHEN criterion = 'time_to_market'     THEN score END) AS time_to_market,
                   max(CASE WHEN criterion = 'cost'               THEN score END) AS cost,
                   max(CASE WHEN criterion = 'regulatory_risk'    THEN score END) AS regulatory_risk,
                   max(CASE WHEN criterion = 'differentiation'    THEN score END) AS differentiation,
                   max(CASE WHEN criterion = 'distribution_reach' THEN score END) AS distribution_reach,
                   max(CASE WHEN criterion = 'range_fit'          THEN score END) AS range_fit
            FROM strategy_options
            GROUP BY option_code, option_name
        )
        SELECT *, RANK() OVER (ORDER BY weighted_score DESC) AS rank
        FROM weighted
        ORDER BY rank;
        """,
    ),
}

# ---------------------------------------------------------------------------
# 2-3. VALIDATE + TRANSFORM
# ---------------------------------------------------------------------------


@dataclass
class CleanRow:
    instrument_name: str
    issuer_name: str
    issuer_type: str
    issuer_hq: str | None
    product_family: str
    instrument_type: str
    structure: str
    legal_frames: list[str]
    domicile: str | None
    is_eu_eea: int | None
    currency: str | None
    launch_date: str | None
    launch_date_precision: str | None
    launch_year: int | None
    investor_access: str | None
    size_eur_m: float | None
    size_scope: str | None
    size_as_of: str | None
    platform_name: str | None
    networks: list[str]
    dlt_type: str | None
    distribution_countries: list[str]
    coupon_pct: float | None
    maturity_date: str | None
    cash_settlement: str | None
    source_url: str
    verified: str
    notes: str | None = None
    extra: dict = field(default_factory=dict)


def _blank(v) -> str | None:
    v = (v or "").strip()
    return v or None


def _check_in(name: str, value: str | None, allowed: set[str], errors: list[str], required=False):
    if value is None:
        if required:
            errors.append(f"{name} is required")
        return
    if value not in allowed:
        errors.append(f"{name}={value!r} not in {sorted(allowed)}")


def _parse_partial_date(name: str, raw: str | None, errors: list[str]):
    """Accept YYYY, YYYY-MM or YYYY-MM-DD. Returns (raw, inferred precision, date) or Nones."""
    if raw is None:
        return None, None, None
    parts = raw.split("-")
    try:
        if not 1 <= len(parts) <= 3:
            raise ValueError
        y = int(parts[0])
        m = int(parts[1]) if len(parts) > 1 else 1
        d = int(parts[2]) if len(parts) > 2 else 1
        parsed = date(y, m, d)
    except (ValueError, IndexError):
        errors.append(f"{name}={raw!r} is not YYYY[-MM[-DD]]")
        return None, None, None
    return raw, {1: "YEAR", 2: "MONTH", 3: "DAY"}[len(parts)], parsed


def _float(name: str, raw: str | None, errors: list[str]) -> float | None:
    if raw is None:
        return None
    try:
        return float(raw.replace(",", ""))
    except ValueError:
        errors.append(f"{name}={raw!r} is not a number")
        return None


def _split(raw: str | None, upper=False) -> list[str]:
    items = [x.strip() for x in (raw or "").split(";") if x.strip()]
    items = [x.upper() for x in items] if upper else items
    return sorted(dict.fromkeys(items), key=items.index)  # de-duplicate, keep order


def validate_and_transform(raw: dict, today: date | None = None) -> tuple[CleanRow | None, list[str]]:
    today = today or date.today()
    errors: list[str] = []
    r = {k: _blank(raw.get(k)) for k in CSV_COLUMNS}

    for req in ("instrument_name", "issuer_name", "source_url"):
        if r[req] is None:
            errors.append(f"{req} is required")
    if r["source_url"] and not r["source_url"].startswith(("http://", "https://")):
        errors.append("source_url must be an http(s) link")

    up = lambda k: r[k].upper() if r[k] else None  # noqa: E731
    issuer_type, itype, structure = up("issuer_type"), up("instrument_type"), up("structure")
    access, dlt, precision = up("investor_access"), up("dlt_type"), up("launch_date_precision")
    domicile, hq, ccy, size_ccy = up("domicile"), up("issuer_hq"), up("currency"), up("size_currency")
    scope, cash = up("size_scope"), up("cash_settlement")

    _check_in("issuer_type", issuer_type, ISSUER_TYPES, errors, required=True)
    _check_in("instrument_type", itype, INSTRUMENT_TYPES, errors, required=True)
    _check_in("structure", structure, STRUCTURES, errors, required=True)
    _check_in("investor_access", access, INVESTOR_ACCESS, errors)
    _check_in("dlt_type", dlt, DLT_TYPES, errors)
    _check_in("launch_date_precision", precision, DATE_PRECISION, errors)
    _check_in("size_scope", scope, SIZE_SCOPES, errors)
    _check_in("cash_settlement", cash, CASH_SETTLEMENT, errors)

    # Product rules: bonds and funds must not be mixed up.
    is_bond = itype == "DIGITAL_BOND"
    if is_bond != (structure == "DIGITAL_BOND"):
        errors.append("instrument_type DIGITAL_BOND and structure DIGITAL_BOND must go together")
    if not is_bond and any(r[k] for k in ("coupon_pct", "maturity_date", "cash_settlement")):
        errors.append("coupon/maturity/cash_settlement are only allowed on digital bonds")
    if is_bond and scope not in (None, "ISSUE"):
        errors.append("a digital bond's size_scope must be ISSUE")

    frames = _split(r["legal_frames"], upper=True)
    for f in frames:
        _check_in("legal_frames", f, LEGAL_FRAMES, errors)

    countries = _split(r["distribution_countries"], upper=True)
    for c in countries + [x for x in (domicile, hq) if x]:
        if len(c) != 2 or not c.isalpha():
            errors.append(f"country code {c!r} must be ISO 3166 alpha-2")
    for c in (ccy, size_ccy):
        if c and (len(c) != 3 or not c.isalpha()):
            errors.append(f"currency {c!r} must be ISO 4217")

    launch, inferred, launch_d = _parse_partial_date("launch_date", r["launch_date"], errors)
    if launch_d and launch_d > today:
        errors.append(f"launch_date={launch!r} is in the future")
    if precision and inferred and precision != inferred:
        errors.append(f"launch_date_precision={precision} does not match {launch!r}")
    precision = precision or inferred

    maturity, _, maturity_d = _parse_partial_date("maturity_date", r["maturity_date"], errors)
    if maturity_d and launch_d and maturity_d < launch_d:
        errors.append("maturity_date is before launch_date")
    _parse_partial_date("size_as_of", r["size_as_of"], errors)

    size_eur = None
    amount = _float("size_amount_m", r["size_amount_m"], errors)
    if amount is not None:
        if amount < 0:
            errors.append("size_amount_m must be >= 0")
        elif size_ccy not in FX_PER_EUR:
            errors.append(f"size_currency={size_ccy!r} has no FX rate")
        elif scope is None:
            errors.append("size_scope is required when a size is given")
        else:
            size_eur = round(amount / FX_PER_EUR[size_ccy], 2)
    coupon = _float("coupon_pct", r["coupon_pct"], errors)

    verified = (r["verified"] or "unverified").lower()
    _check_in("verified", verified, VERIFIED, errors)

    if errors:
        return None, errors

    return CleanRow(
        instrument_name=" ".join(r["instrument_name"].split()),
        issuer_name=" ".join(r["issuer_name"].split()),
        issuer_type=issuer_type, issuer_hq=hq,
        product_family="BOND" if is_bond else "FUND",
        instrument_type=itype, structure=structure, legal_frames=frames,
        domicile=domicile, is_eu_eea=None if domicile is None else int(domicile in EU_EEA),
        currency=ccy, launch_date=launch, launch_date_precision=precision,
        launch_year=launch_d.year if launch_d else None,
        investor_access=access, size_eur_m=size_eur, size_scope=scope, size_as_of=r["size_as_of"],
        platform_name=r["platform_name"], networks=_split(r["networks"]), dlt_type=dlt,
        distribution_countries=sorted(countries),
        coupon_pct=coupon, maturity_date=maturity, cash_settlement=cash,
        source_url=r["source_url"], verified=verified, notes=r["notes"],
    ), []


# ---------------------------------------------------------------------------
# 4. LOAD
# ---------------------------------------------------------------------------


def _get_or_create(cur, table: str, id_col: str, key_val: str, extra: dict | None = None) -> int:
    row = cur.execute(f"SELECT {id_col} FROM {table} WHERE name = ?", (key_val,)).fetchone()
    if row:
        return row[0]
    extra = extra or {}
    cols = ["name", *extra]
    cur.execute(f"INSERT INTO {table} ({', '.join(cols)}) VALUES ({', '.join('?' * len(cols))})",
                (key_val, *extra.values()))
    return cur.lastrowid


def load(conn: sqlite3.Connection, rows: list[CleanRow]) -> int:
    cur = conn.cursor()
    loaded = 0
    for r in rows:
        issuer_id = _get_or_create(cur, "issuers", "issuer_id", r.issuer_name,
                                   {"issuer_type": r.issuer_type, "hq_country": r.issuer_hq})
        platform_id = (_get_or_create(cur, "platforms", "platform_id", r.platform_name)
                       if r.platform_name else None)
        try:
            cur.execute(
                """INSERT INTO instruments (name, issuer_id, platform_id, product_family, instrument_type,
                       structure, domicile, is_eu_eea, currency, launch_date, launch_date_precision,
                       launch_year, investor_access, dlt_type, size_eur_m, size_scope, size_as_of,
                       source_url, verified, notes)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (r.instrument_name, issuer_id, platform_id, r.product_family, r.instrument_type,
                 r.structure, r.domicile, r.is_eu_eea, r.currency, r.launch_date,
                 r.launch_date_precision, r.launch_year, r.investor_access, r.dlt_type,
                 r.size_eur_m, r.size_scope, r.size_as_of, r.source_url, r.verified, r.notes),
            )
        except sqlite3.IntegrityError as e:
            log.warning("skip duplicate %r (%s)", r.instrument_name, e)
            continue
        iid = cur.lastrowid
        cur.executemany("INSERT INTO instrument_legal_frames VALUES (?, ?)", [(iid, f) for f in r.legal_frames])
        cur.executemany("INSERT INTO instrument_distribution VALUES (?, ?)",
                        [(iid, c) for c in r.distribution_countries])
        cur.executemany("INSERT INTO instrument_networks VALUES (?, ?)", [(iid, n) for n in r.networks])
        if r.product_family == "BOND":
            cur.execute("INSERT INTO bond_terms VALUES (?, ?, ?, ?)",
                        (iid, r.coupon_pct, r.maturity_date, r.cash_settlement))
        loaded += 1
    conn.commit()
    return loaded


def load_options(conn: sqlite3.Connection, path: Path) -> int:
    with open(path, newline="", encoding="utf-8-sig") as fh:
        rows = list(csv.DictReader(fh))
    conn.executemany(
        "INSERT INTO strategy_options VALUES (?,?,?,?,?,?)",
        [(o["option_code"], o["option_name"], o["criterion"], float(o["weight"]), int(o["score"]),
          o["rationale"]) for o in rows],
    )
    bad = conn.execute("""SELECT option_code, round(sum(weight), 4) FROM strategy_options
                          GROUP BY option_code HAVING abs(sum(weight) - 1) > 0.0001""").fetchall()
    if bad:
        raise SystemExit(f"strategy option weights must sum to 1: {bad}")
    conn.commit()
    return len(rows)


# ---------------------------------------------------------------------------
# 5. ANALYSE + export
# ---------------------------------------------------------------------------


def run_queries(conn: sqlite3.Connection) -> dict[str, dict]:
    results = {}
    for name, (question, sql) in ANALYSIS_QUERIES.items():
        cur = conn.execute(sql)
        cols = [c[0] for c in cur.description]
        results[name] = {"question": question, "columns": cols, "rows": [list(r) for r in cur.fetchall()]}
    return results


def export_csv(results: dict[str, dict], out_dir: Path, quiet=False) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    for name, res in results.items():
        with open(out_dir / f"{name}.csv", "w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            w.writerow(res["columns"])
            w.writerows(res["rows"])
        if not quiet:
            print(f"\n== {name}: {res['question']}")
            print("  " + " | ".join(res["columns"]))
            for row in res["rows"][:8]:
                print("  " + " | ".join("" if v is None else str(v) for v in row))


def export_sql_files(sql_dir: Path) -> None:
    """Keep schema.sql and one .sql per query in the repo so reviewers can read them directly."""
    (sql_dir / "queries").mkdir(parents=True, exist_ok=True)
    (sql_dir / "schema.sql").write_text(SCHEMA_SQL.strip() + "\n", encoding="utf-8")
    for name, (question, sql) in ANALYSIS_QUERIES.items():
        body = "\n".join(line[8:] if line.startswith(" " * 8) else line for line in sql.strip("\n").splitlines())
        (sql_dir / "queries" / f"{name}.sql").write_text(f"-- {question}\n{body.strip()}\n", encoding="utf-8")


def export_json(conn: sqlite3.Connection, results: dict[str, dict], path: Path) -> None:
    conn.row_factory = sqlite3.Row
    instruments = [dict(r) for r in conn.execute("SELECT * FROM v_instruments ORDER BY launch_date DESC")]
    options = [dict(r) for r in conn.execute("SELECT * FROM strategy_options ORDER BY option_code, criterion")]
    run = dict(conn.execute("SELECT * FROM pipeline_runs ORDER BY run_id DESC LIMIT 1").fetchone())
    conn.row_factory = None
    payload = {
        "generated": date.today().isoformat(),
        "fx": {"as_of": FX_AS_OF, "source": FX_SOURCE, "per_eur": FX_PER_EUR},
        "run": run,
        "instruments": instruments,
        "options": options,
        "queries": results,
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(payload, indent=1, ensure_ascii=False)
    path.write_text(text, encoding="utf-8")
    # A .js twin lets the website open straight from disk (file://) as well as from GitHub Pages.
    path.with_suffix(".js").write_text(f"window.SITE_DATA = {text};\n", encoding="utf-8")
    print(f"Site data written to {path} (+ .js)")


# ---------------------------------------------------------------------------
# Orchestration
# ---------------------------------------------------------------------------


def read_csv(path: Path) -> list[dict]:
    with open(path, newline="", encoding="utf-8-sig") as fh:
        reader = csv.DictReader(fh)
        missing = set(CSV_COLUMNS) - set(reader.fieldnames or [])
        if missing:
            raise SystemExit(f"{path}: missing columns {sorted(missing)}")
        return list(reader)


def write_template(path: Path) -> None:
    with open(path, "w", newline="", encoding="utf-8") as fh:
        csv.DictWriter(fh, fieldnames=CSV_COLUMNS).writeheader()
    print(f"Empty template written to {path}")


def build(csv_path: Path, db_path: Path, options_path: Path | None = OPTIONS_CSV) -> sqlite3.Connection:
    raw_rows = read_csv(csv_path)
    clean, rejected = [], 0
    for n, raw in enumerate(raw_rows, start=2):  # line 1 is the header
        row, errs = validate_and_transform(raw)
        if errs:
            rejected += 1
            log.warning("line %d (%s) rejected: %s", n, raw.get("instrument_name"), "; ".join(errs))
        else:
            clean.append(row)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.executescript(SCHEMA_SQL)
    loaded = load(conn, clean)
    if options_path and options_path.exists():
        load_options(conn, options_path)
    conn.execute("INSERT INTO pipeline_runs (rows_read, rows_loaded, rows_rejected, fx_as_of) VALUES (?,?,?,?)",
                 (len(raw_rows), loaded, rejected, FX_AS_OF))
    conn.commit()
    print(f"Read {len(raw_rows)} rows | loaded {loaded} | rejected {rejected} | db: {db_path}")
    return conn


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--csv", type=Path, default=DATA_CSV, help="issuance rows (see CSV_COLUMNS)")
    ap.add_argument("--options", type=Path, default=OPTIONS_CSV, help="strategy scoring grid")
    ap.add_argument("--db", type=Path, default=DB_PATH)
    ap.add_argument("--out", type=Path, default=OUTPUT_DIR)
    ap.add_argument("--json", type=Path, help="also write the website data file here")
    ap.add_argument("--template", action="store_true", help="write issuances_template.csv and exit")
    ap.add_argument("--quiet", action="store_true", help="do not print query results")
    args = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")

    if args.template:
        write_template(Path("issuances_template.csv"))
        return
    if not args.csv.exists():
        sys.exit(f"{args.csv} not found")
    conn = build(args.csv, args.db, args.options)
    results = run_queries(conn)
    export_csv(results, args.out, quiet=args.quiet)
    export_sql_files(SQL_DIR)
    if args.json:
        export_json(conn, results, args.json)
    conn.close()


if __name__ == "__main__":
    main()
