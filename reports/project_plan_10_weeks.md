# 10-week assignment plan: tick-box version

*Start: 14 Dec 2026 · End: 21 Feb 2027 · About 8–10 hours a week.*
✅ = done in the build (11 Dec 2026). ☐ = still to do yourself.

## Week 1: Foundations
- [x] Repo set up with pipeline, tests and CI
- [x] Schema upgraded: networks table, `bond_terms` product table, `size_scope`, strategy options
- [x] Seed rows fixed: Amundi date (4 Nov 2025), Generali size marked as whole fund, Spiko split into four funds
- [ ] Read the CSSF FAQ of 2 Oct 2026 in full and add your own notes to `reports/regulatory_onepager.md`

## Week 2: Data collection
- [x] 39 issuances sourced (16 funds, 23 digital bonds), each with a source link
- [ ] Look for 5–10 more rows: CSSF register search for "DLT" share classes, Allfunds and Calastone clients, BlackRock's per-fund ISINs

## Week 3: Verification (most important for credibility)
- [ ] Turn `press` rows into `primary` rows: open each issuer's release or prospectus and confirm date, domicile and network
- [ ] Settle the flagged conflicts: FILQ size (rwa.xyz vs DefiLlama), EIB GBP bond tenor (2 vs 3 years), SG 2019 covered bond (`unverified`)
- [ ] Fill NULLs only where a source states the value (Franklin EUR fund network, Generali ledger, BNP fund name)

## Week 4: Analysis
- [x] 13 SQL queries, exported to `output/` and to the website
- [ ] Re-run the pipeline after week 3 and check that the headline numbers in the memo still hold

## Week 5: Market sizing and competitors
- [x] Competitor map (query 05) and platform shortlist (query 11)
- [ ] Add one top-down sizing paragraph: EU MMF assets × a tokenized share range, with your sources

## Week 6: Strategy scoring
- [x] Options scored with rationale (`data/strategy_options.csv`, query 13)
- [ ] Ask one person (a classmate, mentor or ΣΕΔ contact) to score the grid on their own and compare

## Week 7: Practitioner interview (deferred)
- Deferred for now. The guide stays in `reports/interview_guide.md` for later. Use this week as buffer for week 3 verification.

## Week 8: Memo
- [x] Draft memo (`reports/strategy_memo.md`) and regulatory one-pager
- [ ] Edit to 6–8 printed pages; export the memo to PDF from the website (browser print)

## Week 9: Website and portfolio
- [x] Website in `docs/` with charts, database explorer and memo summary
- [x] GitHub Pages switched on: https://ckatsambas.github.io/T-Assets/
- [x] Client AUM set (fictional EUR 12bn ManCo) and shown on the site and in the README
- [ ] Link the project from https://ckatsambas.github.io/ next to Energy Sector PRO and Decarbonisation Navigator
- [ ] Re-check the DLT Pilot / MISP trilogue status and update the one-pager

## Week 10: Launch
- [ ] LinkedIn post: three charts plus the one-line recommendation
- [ ] Send the site link to 10 Luxembourg and Brussels contacts with a two-line note
- [ ] Tag release v1.0 on GitHub
