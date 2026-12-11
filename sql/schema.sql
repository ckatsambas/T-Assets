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
