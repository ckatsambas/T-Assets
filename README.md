# EU Tokenized Funds: Market Database and Luxembourg Launch Strategy

**Question:** how should a mid-sized Luxembourg management company launch its first tokenized fund, and when?

**Answer:** add a tokenized share class to its existing euro money market fund, run through a Luxembourg control agent. Start with professional investors, decide in Q1 2027 and go live in Q3 2027. Keep a tokenized bond-fund class as phase 3, once the EU's DLT Pilot reform is agreed.

**→ Live website: [ckatsambas.github.io/T-Assets](https://ckatsambas.github.io/T-Assets/)** · [Strategy memo](reports/strategy_memo.md) · [Regulatory one-pager](reports/regulatory_onepager.md)

---

## What is in the repo

| Part | What it shows | Where |
|---|---|---|
| **Database** | 39 sourced issuances: 16 tokenized funds, 23 digital bonds. Every row has a source link and a verification flag; unknown fields stay NULL | [`data/issuances.csv`](data/issuances.csv), [data dictionary](data/data_dictionary.md) |
| **Pipeline** | Extract → validate → transform → load into normalised SQLite → 13 queries → CSV and website data. Python standard library only | [`pipeline/tokenized_funds_pipeline.py`](pipeline/tokenized_funds_pipeline.py) |
| **SQL** | Schema with 8 tables and 3 views; queries using CTEs, window functions (`RANK`, running `SUM`), `CROSS JOIN`, correlated subqueries and conditional aggregation | [`sql/schema.sql`](sql/schema.sql), [`sql/queries/`](sql/queries) |
| **Analysis outputs** | One CSV per strategy question | [`output/`](output) |
| **Strategy** | Client profile, market sizing, competitor map, four scored entry options, roadmap with gates, risks | [`reports/strategy_memo.md`](reports/strategy_memo.md), [`data/strategy_options.csv`](data/strategy_options.csv) |
| **Regulation** | Fund law + MiFID II, not MiCA; the CSSF FAQ of 2 Oct 2026; DLT Pilot reform status after the ECON vote of 7 Dec 2026 | [`reports/regulatory_onepager.md`](reports/regulatory_onepager.md) |
| **Website** | Interactive charts, weight sliders for the scoring, searchable database (replaces Power BI: opens for anyone, no account needed) | [`docs/`](docs) |
| **Tests and CI** | 13 unit and dataset tests; GitHub Actions rebuilds everything on each push | [`tests/`](tests), [`.github/workflows/ci.yml`](.github/workflows/ci.yml) |

## The client (fictional)

A Luxembourg UCITS/AIFM ManCo with **EUR 12bn AUM** and no tokenized product. AUM is a design choice, not a fact to look up. EUR 12bn sits in the middle of the EUR 5–20bn band the project targets: big enough to fund one innovation project, too small to build its own blockchain platform.

| Product line (assumed) | AUM | Role in the strategy |
|---|---|---|
| EUR money market fund (Lux UCITS) | EUR 2.5bn | Tokenized share class, phase 1 |
| Bond funds | EUR 4.0bn | Short-duration bond fund class, phase 3 |
| Equity funds | EUR 3.5bn | Not a near-term candidate |
| Multi-asset and alternatives | EUR 2.0bn | ELTIF on watch |

## Headline findings (Dec 2026)

- **Luxembourg leads:** 7 of the 15 EU-domiciled tokenized funds (47%). Ireland and France have 4 each, and Ireland only joined in 2026.
- **The market is accelerating:** fund launches went from 4 in 2024 and 3 in 2025 to 7 in 2026.
- **Share classes win:** four of the seven 2026 fund launches added a tokenized class to an existing fund (Generali, BlackRock, Aviva ×2).
- **Every EU tokenized fund is a cash product.** There are no tokenized bond, equity, private-market or ELTIF funds: that is the white space.
- **Digital bonds reached benchmark size:** EUR 4.5bn across 23 bonds, 64% of it in 2026 (Luxembourg EUR 1.7bn, ESM EUR 1bn). About 62% sits on Clearstream's D7 DLT.
- **Entry option scores:** share class 4.40 · partner white label 3.25 · white-space product 2.60 · native fund 2.50.

## Run it

```bash
python pipeline/tokenized_funds_pipeline.py              # build db/, output/, sql/
python -m unittest discover -s tests -v                  # 13 tests
pip install markdown && python scripts/build_site.py     # also rebuild the website pages
python pipeline/tokenized_funds_pipeline.py --template   # empty CSV to add rows
```

Open `docs/index.html` in a browser; it works offline. The database is `db/tokenized_funds.db` (SQLite). The SQL ports to PostgreSQL with small edits.

## Data honesty rules

1. Every row has `source_url` and `verified` = `primary` (issuer, regulator or infrastructure release), `press` (media or data aggregator) or `unverified`.
2. No field is filled from memory. Conflicts between sources go in `notes`.
3. `size_scope` separates tokenized assets from whole-fund AUM. They are never added together.
4. FX: ECB-based rates of 7 Dec 2026, one date for all rows.

## Project management

- [10-week tick-box plan](reports/project_plan_10_weeks.md): what is done and what is left (verification, launch)
- [Practitioner interview guide](reports/interview_guide.md) (deferred for now)

---

*Christos Katsampas · BSc Business Administration (Information Systems & Decision-Making Science), University of West Attica · [ckatsambas.github.io](https://ckatsambas.github.io/). The client company is fictional. Nothing here is investment or legal advice. Code: MIT licence. Data compiled from the public sources linked in each row.*
