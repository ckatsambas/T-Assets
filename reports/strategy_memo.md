# Launching a first tokenized fund from Luxembourg

**Strategy memo for a mid-sized Luxembourg management company**

Christos Katsampas · December 2026 · Data: 39 sourced EU issuances (16 tokenized funds, 23 digital bonds), see [`data/issuances.csv`](../data/issuances.csv)

## 1. Recommendation in one page

**Question.** How should a mid-sized Luxembourg ManCo launch its first tokenized fund, and when?

**Answer.** Launch a **tokenized share class of the existing euro money market fund**, run through a **Luxembourg control agent** so that the transfer agent, administrator and depositary stay in place. Open it to **professional and intra-group investors first**. Decide in Q1 2027 and aim to go live in Q3 2027. Keep a **tokenized short-duration bond fund class** as phase 3. It is the white-space bet, and it should wait until the EU's DLT Pilot reform is agreed.

**Why this route.**

1. **It is the route the market has validated.** Six of the 16 tokenized funds in the database are share classes of existing funds, run by five different managers (Amundi, BNP Paribas AM, Generali, BlackRock, Aviva). Four of the seven fund launches in 2026 used this structure. Native funds come almost entirely from two specialists, Franklin Templeton and Spiko.
2. **Luxembourg removed the main obstacle in October 2026.** The CSSF FAQ of 2 October 2026 confirms that Luxembourg funds may issue units natively on DLT ([CSSF FAQ](https://www.cssf.lu/wp-content/uploads/FAQ-fund-tokenisation.pdf)). Clearstream became an authorised control agent under Blockchain Law IV on 28 October 2026. Its model lets a manager tokenize one share class of an existing UCITS while keeping its transfer agent, administrator, custodian and depositary ([Ledger Insights](https://www.ledgerinsights.com/clearstream-to-issue-tokenized-fund-shares-as-luxembourg-control-agent/)).
3. **It scores highest on the six criteria**: 4.40 out of 5. The other routes score 3.25 (partner white label), 2.60 (white-space product) and 2.50 (new native fund). See query 13.
4. **Demand is still thin, so the first step should be cheap.** The data shows real launches but small on-chain balances. Aviva's two tokenized classes hold about GBP 86m, and GBP 50m of that is Aviva's own money ([Markets Media](https://www.marketsmedia.com/aviva-investors-expands-tokenised-offering/)). Fidelity's FILQ shows about USD 35m and four holders on rwa.xyz. A share class costs little to build and teaches the most.

**Why now and not later.** The legal path, the service providers and a euro settlement rail (the Eurosystem's Pontes, live since September 2026) are all in place. The large players have also started to move. BlackRock added tokenized classes to six Irish ICS money market funds in August 2026 ([The Block](https://www.theblock.co/news/business/2026-08-04-blackrock-debuts-tokenized-share-classes-for-select-european-money-market-funds-with-311-billion-in-assets-410554)). Waiting another year would cost only operating experience, but that experience is the asset a mid-sized firm can still build before the market standardises.

---

## 2. The client

The client is **fictional**: a Luxembourg UCITS/AIFM ManCo with **EUR 12bn of assets under management** and no tokenized product.

AUM is not a fact to look up. It is a design choice that fixes the client's constraints. EUR 12bn sits in the middle of the EUR 5–20bn band the project targets. A firm that size is big enough to run its own Luxembourg range and pay for one innovation project. It is too small to build its own blockchain platform, as Franklin Templeton (Benji), Goldman Sachs (GS DAP) or J.P. Morgan (Kinexys) did. That tension is the reason the playbook is needed.

**Assumed range (illustrative, not data):**

| Product line | Assumed AUM | Why it matters for the strategy |
|---|---|---|
| EUR money market fund (Lux UCITS, short-term VNAV) | EUR 2.5bn | The candidate for a tokenized share class |
| Bond funds | EUR 4.0bn | Phase 3 white-space candidate (short-duration bond fund) |
| Equity funds | EUR 3.5bn | Not a near-term candidate: no on-chain demand seen |
| Multi-asset and alternatives | EUR 2.0bn | ELTIF option kept on watch |

Changing the AUM changes the answer at the edges. At EUR 5bn there may be no MMF at all, and the partner-led route (option D) would move up. At EUR 20bn or more, a native fund (option B) becomes affordable. The scoring grid in [`data/strategy_options.csv`](../data/strategy_options.csv) can be re-run with other assumptions.

---

## 3. The market in numbers

All counts come from the project database (39 rows, every row with a source link). Fund and bond counts are kept apart because they answer different questions.

### 3.1 Tokenized funds: small, growing, and concentrated in cash products

- **Size.** Tokenized money market funds total about EUR 7bn worldwide. EU-domiciled ones account for about EUR 725m ([Paperjam](https://en.paperjam.lu/article/tokenised-funds-luxembourg-moves-from-pilot-to-practice)). Most "size" figures in press releases describe the whole underlying fund, not the tokenized class. BlackRock's USD 311bn is the combined size of six funds. The database therefore records a `size_scope` field and never adds the two kinds together.
- **Growth.** Dated fund launches went from 4 in 2024 and 3 in 2025 to 7 in 2026 (query 02).
- **Domicile.** Luxembourg hosts 7 of the 15 EU-domiciled tokenized funds (47%). Ireland and France have 4 each (query 01). Ireland only joined in 2026: the Central Bank of Ireland approved its first tokenized share class on a public chain in July 2026 (Aviva). Luxembourg leads, but its lead is now contested.
- **Product.** 15 of the 16 fund rows are money market funds. The exception is SAFO, a swap-based cash fund. There is **no tokenized bond fund, equity fund, private-markets fund or ELTIF** in the EU sample (query 06).
- **Ledgers.** 11 of the 12 funds with a disclosed ledger use a public permissionless chain. Ethereum is the most common (5 products), ahead of Stellar and the XRP Ledger (3 each). Only BNP Paribas AM uses a private network (Allfunds Blockchain) (query 04).
- **Investor access.** Most launches restrict access to institutional, professional or intra-group investors. Only Franklin's euro fund and two Spiko funds are open to retail (query 05).

### 3.2 Digital bonds: the infrastructure has reached benchmark size

- **23 issues, about EUR 4.5bn**, from 2019 to 2026 (query 09).
- **2026 was the step change.** EUR 2.9bn, or 64% of all volume, was issued in 2026 alone. Two deals drove it: Luxembourg's EUR 1.7bn 10-year DLT-native benchmark ([Government of Luxembourg](https://gouvernement.lu/en/actualites/toutes_actualites/communiques/2026/10-octobre/14-luxembourg-emprunt.html)) and the ESM's EUR 1bn note settled through Pontes ([Bundesbank](https://www.bundesbank.de/en/press/press-releases/esm-is-first-european-supranational-issuer-to-settle-dlt-based-bond-issuance-on-eurosystem-s-pontes-platform-with-bundesbank-and-clearstream-1013002)).
- **Public issuers lead.** Sovereigns, supranationals and agencies issued 17 of the 23 bonds (query 09).
- **Cash moves to central bank money.** During the 2024 ECB trials, 6 of the 8 bonds that year settled in central bank money. The ESM deal used the permanent Pontes rail (query 10).
- **Luxembourg infrastructure carries the volume.** Clearstream's D7 DLT hosted EUR 2.8bn, about 62% of all digital bond volume (query 11). Issues by Luxembourg-based issuers or under Luxembourg domicile total EUR 3.4bn (query 12).

**What the bonds mean for a fund manager.** Fund units are not bonds, but the bond market builds the plumbing a tokenized fund needs: DLT securities in a CSD, ECB collateral eligibility, and DvP settlement in central bank money. That plumbing now exists in Luxembourg at scale. It also opens a future use case. A tokenized MMF class can hold, and be used alongside, tokenized collateral.

### 3.3 Competitors

| Group | Who | How they entered | What it means for the client |
|---|---|---|---|
| Platform builders | Franklin Templeton, BlackRock (via Kinexys) | Own or bank-built stack, many funds | Cannot be matched on scale; do not try |
| Incumbent share-class adopters | Amundi, BNP Paribas AM, Generali, Aviva | Tokenized class on an existing fund, restricted access first | The closest model for the client |
| Fintech specialists | Spiko (with Amundi on SAFO) | Native funds, multi-chain, crypto-native clients | Possible distribution partner rather than rival |
| Third-party wrappers | Archax (abrdn), Sygnum (Fidelity) | Tokenize someone else's units | Shows demand can arrive without the manager; a reason to move first |

---

## 4. Rules that shape the launch

A tokenized fund unit is still a fund unit. It is a financial instrument under UCITS or AIFMD, the MMF Regulation and MiFID II. **MiCA does not apply to the units.** It matters only if subscriptions are paid in e-money tokens or other crypto-assets. The CSSF has confirmed that UCITS may accept MiCA-regulated e-money tokens for subscriptions and redemptions ([Apex Group](https://apexgroup.com/insights/what-does-it-take-to-launch-a-digital-fund-in-luxembourg/)). The full map is in the [regulatory one-pager](regulatory_onepager.md).

The one open file is the **DLT Pilot Regime reform** inside the Market Integration and Supervision Package. The Council agreed its position on 9 October 2026 ([Regulation Tomorrow](https://www.regulationtomorrow.com/2026/10/council-adopts-key-elements-of-negotiating-position-on-misp/)). Parliament's ECON committee voted on 7 December 2026 to raise the cap on DLT market infrastructures to EUR 300bn ([Ledger Insights](https://www.ledgerinsights.com/meps-triple-dlt-pilot-cap-to-e300bn-put-most-crypto-exchanges-under-esma/)), and trilogues follow. **The recommended phases 1 and 2 do not depend on this reform.** Phase 3, secondary trading of tokenized fund or bond units, does.

---

## 5. Entry options

Each option was scored from 1 to 5 on six weighted criteria. Each score is backed by a data point or source in [`data/strategy_options.csv`](../data/strategy_options.csv) and computed in SQL (query 13).

| Criterion (weight) | A. Share class of existing MMF | B. New native fund | C. White-space bond fund / ELTIF | D. Partner white label |
|---|---|---|---|---|
| Time to market (20%) | 5 | 2 | 2 | 4 |
| Cost (15%) | 5 | 2 | 2 | 4 |
| Regulatory risk (20%) | 5 | 3 | 2 | 4 |
| Differentiation (15%) | 2 | 3 | 5 | 2 |
| Distribution reach (15%) | 4 | 2 | 2 | 3 |
| Fit with range (15%) | 5 | 3 | 3 | 2 |
| **Weighted score** | **4.40** | **2.50** | **2.60** | **3.25** |

**How sensitive is the ranking?** Option A loses on only one criterion, differentiation. Suppose differentiation's weight doubles to 30% and time to market drops to 5%. A then scores 3.95 and C scores 3.05. The ranking holds. C wins only if a buyer explicitly asks for a tokenized bond fund, and no such demand appears in the data yet.

**The chosen design borrows from D.** The client uses an external control agent's DLT stack instead of building its own, but keeps the share class inside its own Luxembourg umbrella and under its own brand.

---

## 6. Roadmap and decision gates

| Phase | When | What | Gate to pass before the next phase |
|---|---|---|---|
| 0. Prepare | Q1 2027 | Pick a control agent (shortlist: Clearstream, Investre, State Street once live). Choose the ledger. Talk to the CSSF early. Find seed investors. | **Go/no-go:** service-provider quotes approved by the board; at least two anchor investors interested, intra-group if needed (as Generali did) |
| 1. Launch | Q2–Q3 2027 | Tokenized class of the EUR MMF, professional and intra-group only, fiat settlement | **Gate 1:** class runs with the same NAV and reconciliation quality as the traditional class for 2 quarters; no operational incidents |
| 2. Extend | 2028 | Open to distribution partners; accept MiCA e-money tokens for subscriptions; add tokenized-collateral use cases | **Gate 2:** external holders and tokenized AUM targets set by the board are met (suggested: 10 or more holders, EUR 100m or more) |
| 3. Differentiate | 2028–29 | Tokenized class of a short-duration bond fund; review an ELTIF class | **Gate 3:** DLT Pilot reform adopted; evidence of demand from at least one distributor or platform |

**Ledger choice.** Pick a public chain with permissioned wallets (whitelisted transfers), or the control agent's permissioned DLT. In practice the choice is between Ethereum, which is the most used in the database and is what Amundi and BlackRock chose, and Clearstream's D7 if the client wants CSD-grade settlement. Do not treat the choice as permanent. In September 2026 KfW moved a live bond from Polygon to SWIAT and changed its registrar mid-term ([KfW](https://www.kfw.de/About-KfW/Newsroom/Latest-News/Pressemitteilungen-Details_907648.html)). Portability can be done, and the contract with the provider should require it.

---

## 7. Risks

| Risk | Evidence | Mitigation |
|---|---|---|
| No differentiation against BlackRock and Amundi | 15 of 16 fund rows are cash products | Compete on service and EUR collateral use, not on being first; keep phase 3 ready |
| Low on-chain demand | Small balances (Aviva mostly own money; FILQ 4 holders) | Keep phase 1 cheap; gate phase 2 on holder numbers |
| Provider dependency | Platforms are concentrated (query 11) | Choose a regulated control agent; require exit and migration clauses |
| Operational risk of public chains | Most funds use public chains | Whitelisted wallets; the official register stays with the regulated agent |
| Regulatory drift | DLT Pilot reform still in trilogue | Phases 1–2 work under current law |
| Data limits of this study | 22% of fund fields missing (query 08); press sources for 11 of 16 funds | Verify each row against prospectuses before relying on it |

---

## 8. Method note

- **Scope.** Tokenized funds with an EU/EEA domicile, or offered into the EU by EU-relevant managers, plus digital bonds from EU issuers or on EU infrastructure, through 11 December 2026. One non-EU fund (FILQ, Cayman) is kept as a benchmark and excluded from EU shares.
- **Sources.** Issuer press releases and prospectuses first (20 rows are marked `primary`), then trade press and data aggregators (18 `press`). One row is `unverified` and flagged.
- **Rules.** No field is filled from memory. Where sources disagree (FILQ size, the EIB sterling bond's tenor), the conflict is noted and the field is left empty or the more official figure is used.
- **FX.** Sizes are converted to EUR at the ECB-based rates of 7 December 2026.
- **Reproducibility.** `python pipeline/tokenized_funds_pipeline.py` rebuilds the database, the 13 query outputs and the website data.
