# Data dictionary: `data/issuances.csv`

One row per tokenized fund, share-class programme or digital bond. Empty cell = the source did not say (loaded as NULL). Multi-value fields use `;`.

| Column | Type / vocabulary | Meaning |
|---|---|---|
| instrument_name | text, unique | Fund, share class or bond name as published |
| issuer_name | text | Manager, bank or public issuer |
| issuer_type | ASSET_MANAGER, BANK, SUPRANATIONAL, SOVEREIGN, AGENCY, CORPORATE, FINTECH | AGENCY = public development bank (KfW, CDP, NRW.BANK) |
| issuer_hq | ISO 3166 alpha-2 | Issuer headquarters |
| instrument_type | MMF, BOND_FUND, EQUITY_FUND, PRIVATE_MARKETS, ELTIF, DIGITAL_BOND, OTHER | Product type |
| structure | NATIVE_FUND, TOKENIZED_SHARE_CLASS, MIRROR_TOKEN, DIGITAL_BOND | MIRROR_TOKEN = a third party tokenizes units it holds (Archax, Sygnum) |
| legal_frames | UCITS, AIF, MMFR, ELTIF, EWPG, DLT_PILOT, OTHER (`;`) | Legal regimes named by the source |
| domicile | ISO-2 | Fund domicile; for bonds, the jurisdiction of law or CSD when stated |
| currency | ISO 4217 | Fund or bond currency; empty for multi-currency programmes |
| launch_date | YYYY, YYYY-MM or YYYY-MM-DD | First issuance or first transaction |
| launch_date_precision | DAY, MONTH, YEAR | Inferred from the date format if empty |
| investor_access | RETAIL, PROFESSIONAL, INSTITUTIONAL, MIXED | MIXED = retail and professional |
| size_amount_m / size_currency | number, currency | Size in millions, original currency |
| size_as_of | partial date | Date of the size figure |
| size_scope | TOKENIZED, WHOLE_FUND, ISSUE | **Never add WHOLE_FUND to TOKENIZED.** WHOLE_FUND = the underlying fund's AUM |
| platform_name | text | Tokenization platform or provider |
| networks | text (`;`) | Ledgers used |
| dlt_type | PUBLIC_PERMISSIONLESS, PUBLIC_PERMISSIONED, PRIVATE | Ledger type |
| distribution_countries | ISO-2 (`;`) | Countries named as open for distribution |
| coupon_pct / maturity_date | number / partial date | Bonds only (loaded into `bond_terms`) |
| cash_settlement | OFF_CHAIN, COMMERCIAL_BANK_TOKEN, CENTRAL_BANK_MONEY, STABLECOIN | Bonds only: how the cash leg settled |
| source_url | http(s) link | Required |
| verified | primary, press, unverified | primary = issuer, regulator or infrastructure release; press = media or data aggregator |
| notes | text | Caveats, conflicts between sources |

**FX:** sizes are converted with ECB-based rates of 7 Dec 2026 (USD 1.0865, GBP 0.8367, CHF 0.9259, SEK 11.2140 per EUR).
