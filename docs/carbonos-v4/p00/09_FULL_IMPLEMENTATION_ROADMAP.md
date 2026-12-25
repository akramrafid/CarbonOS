# 09. Full implementation roadmap

## 1. Sequence

Completed phases 01 to 04B are kept. Their code, tests and evidence are the base for this plan.

```mermaid
flowchart LR
  P00[P00 Audit] --> P01[P01 Truth, safety,<br/>demo reliability]
  P01 --> P02[P02 Ledger<br/>correctness]
  P01 --> P03[P03 Design system<br/>and workspace]
  P02 --> P04[P04 Evidence<br/>intelligence]
  P03 --> P04
  P02 --> P05[P05 Forecast<br/>and anomalies]
  P05 --> P06[P06 Decarbonisation<br/>Studio]
  P03 --> P06
  P02 --> P07[P07 Compliance<br/>and suppliers]
  P04 --> P07
  P01 --> P08[P08 dMRV<br/>rebuild]
  P08 --> P10[P10 Registry and<br/>project integrity]
  P07 --> P11[P11 Enterprise<br/>platform]
  P10 --> P11
  P11 --> P12[P12 Independent<br/>assurance and pilot]
```

| Phase | Relative size | Can run alongside |
|---|---|---|
| P01 | Medium | – |
| P02 | Medium | P03 |
| P03 | Large | P02, P08 |
| P04 | Medium | P05 |
| P05 | Small | P04 |
| P06 | Medium | P07 |
| P07 | Large | P06, P08 |
| P08 | Large, depends on field data | P03 to P07 |
| P10 | Medium | – |
| P11 | Large | – |
| P12 | Depends on outside parties | – |

P09 is reserved for a sensor and meter programme. It starts only when a pilot factory provides real devices.

> **Amended on 25 December 2026** by the owner, [ADR-0001](../../adr/0001-p09-software-first.md). The sentence above stays as the original decision. The software part of P09 may be built with a simulator. **Everything that needs real devices still waits for a pilot factory**, and connections to the outside wait for the revoked credentials.
>
> | Part of P09 | Starts when |
> |---|---|
> | Software and simulator (G00-A) | Now, isolated |
> | Connections to the outside (G00-B) | Old credentials confirmed dead |
> | Real devices, check in a factory (G00-C) | A pilot factory provides them |
> | Production, customers (G00-D) | P01 is closed and the owner releases it |

**Presentation milestones:** core demonstration after P01; bilingual copilot after P04; full ten-step story after P06, without the satellite step until P08.

## 2. Gates that apply to every phase

| Gate | Requirement |
|---|---|
| Engineering | All existing tests pass on SQLite and PostgreSQL; new behaviour has tests; mutation score for accounting stays at 80% or higher |
| Scientific | Each method cites its source; each result carries a data class; synthetic data is never described as validation |
| Security | No known high-severity dependency issue; no secret in the diff; cross-tenant tests for each new endpoint |
| Accessibility | axe clean; keyboard test passed in both languages |
| Visual | Criteria in [04](04_PREMIUM_UI_DESIGN_DIRECTION.md) met on changed screens; reviewed screenshots attached |
| Performance | LCP 2.5 s, CLS 0.1, and no regression above 10% |
| Evidence | Dedicated branch, pull request, exact commit, CI links and an acceptance report. Failures and skips are listed |

Work stops at each gate for review. No phase merges or deploys itself.

## 3. Phases

### P01. Truth, safety and demo reliability
Specified in [12](12_PHASE_P01_SPECIFICATION.md).

### P02. Ledger correctness and factor governance
- **Build:** correlated uncertainty (H-02); energy balance (H-05); cumulative base-year test (M-01); unknown uncertainty shown as unknown (M-02); Scope 3 inclusion share (M-03); Category 3 derived from Scope 1 and 2; factor retirement and where-used; database row-level security.
- **Accept when:** 12 monthly lines sharing a 10% factor report 10%; 100 MWh bought, 50 generated and 10 sold report 140 MWh; worked examples are reproduced by an independent spreadsheet; locked periods calculated under method 1.3 still reproduce exactly.
- **Blocked by:** an approved Bangladesh grid factor for real reporting (B-05). Code can finish without it.

### P03. Design system and workspace
- **Build:** tokens, twelve shared components, the new overview, home page, route consolidation, and full Bangla in the workspace. Delete the 36 unreachable files and 116 commented blocks. Split the server session from the browser.
- **Accept when:** all ten visual criteria pass on the workspace and home; one dialog and one chart system remain; 32 or fewer routes.
- **Blocked by:** brand name decision (B-10).

### P04. Evidence intelligence
- **Build:** decide on the 04B recovery; bill templates for major utilities; Bangla OCR benchmark; side-by-side evidence review; copilot source panel.
- **Accept when:** on a held-out set of at least 200 real, consented bills from 5 or more issuers, consumption and unit are exactly right on 97% of accepted fields, and wrong values accepted without review are below 0.5%; on a blind copilot set written by someone else, unsupported answers are 5% or lower and refusal of unanswerable questions is 90% or higher.
- **Blocked by:** real bills, official PDFs, an independent author, provider approval (B-01 to B-04).

### P05. Forecasting and anomaly detection
- **Build:** the baseline forecast and rule-based flags designed in [02](02_ENGINE_COMPLETENESS_MATRIX.md).
- **Accept when:** MASE is below 1.0 on rolling-origin tests, or the seasonal naive model ships instead; 80% intervals cover 75–85%; the engine declines with less than 24 months of data; each flag gives its reason.
- **Scientific limit:** results on synthetic data prove the code only. Accuracy claims need real factory history.

### P06. Decarbonisation Studio
- **Build:** measure library, scenario model, optimiser, cost curve, target tracking, exports.
- **Accept when:** the optimiser matches full enumeration on every case with 12 measures or fewer; every measure has a source and date; a scenario can be reproduced from its hash; scenario values cannot enter the ledger; an energy auditor reviews the measure library.
- **Blocked by:** reviewed cost and saving data from local suppliers (B-11).

### P07. Compliance and supplier network
- **Build:** GRI 102 and 103; IFRS S2 with 2025 amendments; Bangladesh Bank template; SREDA audit pack; Higg FEM export; CBAM for metals, cement and fertiliser under the definitive regime; supplier login and requests; product footprint for garments.
- **Accept when:** each requirement links to an official text with a version date; CBAM rejects out-of-scope codes, and allocated emissions add up to the site total; one supplier cannot see another's data; a qualified practitioner reviews each template.
- **Blocked by:** practitioner review (B-12). Which CBAM goods include indirect emissions must be confirmed from the regulation before design.

### P08. Satellite and dMRV rebuild
- **Build:** matched control plots under [VM0047 v1.1](https://verra.org/wp-content/uploads/2025/05/VM0047-v1.1_Final.pdf); biomass change over time; field-plot calibration; spatial cross-validation; mangrove, biochar and solar corrections; AWD rice evidence capture; the new Atlas; farmer pages in Bangla.
- **Accept when:** no plot has a creditable figure without two dated measurements and an accepted baseline; error is reported on field plots kept apart by location; interval coverage is within 5 points of its label; the origin label survives in every table, API and export.
- **Training:** Kaggle GPU or a remote machine, never a laptop. Data licences are recorded.
- **Blocked by:** field plots, imagery accounts, and a remote-sensing specialist (B-07, B-13).

### P10. Registry and project integrity
- **Build:** project lifecycle, verifier workspace, double-counting checks, dossier export, and an adapter only for a registry that has published an interface.
- **Accept when:** no code path can create a serial or an "issued" status; verifier decisions are signed by an identity outside the developer's tenant; a sandbox response cannot be stored as real.
- **Blocked by:** national framework rules, a registry specification and an accredited verifier (B-08).

### P11. Enterprise platform
- **Build:** separate workers, object lock storage, malware scan, database roles, single sign-on and user provisioning, monitoring, backups, retention, Django retirement, and a documented in-country deployment.
- **Accept when:** service targets in [06](06_ENTERPRISE_ARCHITECTURE.md) are measured under load; a restore drill meets its recovery targets; an outside penetration test has no open high finding.
- **Blocked by:** hosting budget and an outside tester (B-06, B-09).

### P12. Independent assurance and pilot
- **Do:** run 3–5 factories through one full reporting period; have an independent practitioner recalculate the inventories; complete screen-reader and Bangla testing with real users.
- **Accept when:** independent totals agree within 1%, or each difference is explained; factories close a period without developer help; claims on the website match the assurance letter exactly.

## 4. Blocker register

| ID | Blocker | Needed from | Blocks |
|---|---|---|---|
| B-01 | Official PDFs for the copilot library (2 of 6 held) | Owner | P04 |
| B-02 | Approval and budget for a language-model provider, or a decision to stay retrieval-only | Owner | P04 |
| B-03 | At least 200 real, consented utility bills | Pilot factories | P04 |
| B-04 | Independent author for the blind test set | Outside reviewer | P04 |
| B-05 | Approved Bangladesh grid factor and a second approver | DoE, Power Division or a qualified practitioner | Real reporting |
| B-06 | An always-on ESG service | Owner (hosting) | Hosted demo in P01 |
| B-07 | Satellite provider accounts and licence check | Owner | P08 |
| B-08 | National framework rules, registry specification, accredited verifier | Government and verifier | P10 |
| B-09 | Object lock storage, malware scanning, separate database roles, outside penetration tester | Owner | P11 |
| B-10 | Brand choice, legal review, logo permissions, repository licence | Owner | P03, public use |
| B-11 | Local cost and saving data for reduction measures | Energy auditors and suppliers | P06 |
| B-12 | Compliance practitioner review | Outside reviewer | P07 |
| B-13 | Field biomass plots and a remote-sensing specialist | Research partner | P08 |
| B-14 | Safari, screen-reader and low-cost Android testing | Testers and devices | Every accessibility gate |
| B-15 | Credential rotation and `main` branch protection | Repository owner | P01 gate |
| B-16 | Decision on the 04B recovery branch and on PR 2 | Owner | P01 start |
