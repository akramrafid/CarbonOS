# 22. P09 acceptance report

## Verdict: **CONDITIONAL PASS** for the isolated software. **BLOCKED** for real devices, production and customers

The software is built and tested with an invented factory: register, entrance for gateways, storage, quality, energy, comparison with bills, flags, incidents and pages in two languages. **No real meter was ever connected. No accuracy, no saving and no detection of real faults is claimed.**

The owner chose this way on 25 December 2026 ([ADR-0001](../../adr/0001-p09-software-first.md)).

> **Added on 25 December 2026 (P09-R01).** This report describes P09 at its end and is kept as it was. Four of its lines are out of date or were not exact, and [P09-R01, 13](../p09-r01/13_ACCEPTANCE_MATRIX.md) replaces them:
>
> - *Rights for single facilities do not exist; no timer; no rule for how long readings are kept* (areas 3, incidents, conditions 8 to 10): built since then for the isolated software.
> - *Page limits: Yes*: true for first content and shift. The goal of the roadmap for the largest element, 2.5 s, was missed with 2.9 s, and the table did not say so.
> - *HTTPS interface met*: only the open line had been tested.
> - *Nothing was merged*: true when it was written. The owner merged P00 to P09 into `main` on the same day.

| # | Area | Result | Why |
|---|---|---|---|
| 1 | Software engineering | **Pass** for the isolated software | All limits of [05](05_VERIFICATION_PLAN.md) for engineering are met, two of them after a correction; see below |
| 2 | Correctness of the simulation | **Pass** | Repeatable to the last digit; every figure equals the known truth; the four planted faults are found and no others |
| 3 | Security of the isolated software | **Pass in own tests** | 0 successes across organizations, 0 keys found. No outside test. Rights for single facilities do not exist |
| 4 | Correctness of the calculations | **Conditional** | By hand, by a second program of the same author, by planted errors. **Nobody from outside has checked it** |
| 5 | Flags for unusual use | **Missed** its limits in seven of nine cases | Experimental, off by default, opens no incident ([07](07_FLAG_TEST_PROTOCOL.md)) |
| 6 | Product | **Conditional** | Automatic checks pass. No person from a factory, no fluent reader of Bangla, no real screen reader or phone |
| 7 | Real devices (G00-C) | **BLOCKED** | None named, none connected |
| 8 | Validation in the real world | **NOT EVALUATED** | No calibration, no real readings, no real faults |
| 9 | Security in production, connections to the outside (G00-B, G00-D) | **BLOCKED** | Exposed credentials not confirmed dead, `main` not protected, no server, no encryption tested |
| 10 | Commercial use | **BLOCKED** | No customer, device, price, contract or approval |

**P01 stays BLOCKED. P02 to P08 stay CONDITIONAL PASS.** P09 changes none of them. CarbonOS is not fully accepted, not ready for production and not assured by anybody outside. Nothing was merged or bought, and nothing was released to production. Vercel builds a preview of the web pages by itself for every push, as for the earlier phases ([18](18_SECURITY.md)). Only the owner can give the final acceptance.

## The limits, fixed before the first line of code

| Limit ([05](05_VERIFICATION_PLAN.md)) | Result | Met |
|---|---|---|
| Energy, exact cases | Equal to the last digit | Yes |
| Second program, 1,000 series, 0.000001 kWh | Within, same stretches unknown | Yes |
| 100,000 readings with faults: 0 lost, 0 twice | 0 and 0 | Yes |
| Access across organizations: 0 | 0 | Yes |
| Planted key found: 0 | 0 | Yes |
| Simulated origin in ledger drafts: 0 | 0, in service and database | Yes |
| Every planted error noticed | 60 of 60, after two tests were added (first run 58) | Yes |
| Mutation score of the energy calculation at least 80 % | 88.28 % | Yes |
| Entrance, 50 a second for 10 minutes: 95 % below 300 ms, 99 % below 1 s, no error | 17 ms, 19 ms, no error in 30,000 | Yes |
| Other pages at most 10 % slower | **First run: 34 % slower, missed.** With a process of its own for the entrance: 2.4 % | Yes, only in that arrangement |
| One month of one point below 500 ms with 60 million rows | 95 % below 352 ms for the whole report ([16](16_PERFORMANCE.md)) | Yes |
| Page: first content 2.5 s, shift 0.1 | At most 0.7 s and 0.005 | Yes |
| 24 hours without a connection: arrived within 30 minutes | 53 s, measured without the limit for messages; with it at least 1.2 minutes | Yes |
| Languages, keyboard, contrast, phone | No finding of the automatic check | Yes |
| All tests of P00 to P08 | [21](21_REGRESSION_AND_CI.md) | Yes: 22 of 22 CI jobs |
| Flags: at most 1 false a week, at least 90 % found, also with missing readings | **7 of 9 cases missed** | **No** |

## The brief, point by point

| Work package | State | Evidence |
|---|---|---|
| Security prerequisite, takeover | Gate divided into four; only G00-A open | [00](00_BLOCKER_REPORT.md), [01](01_BASELINE_AND_CODE_AUDIT.md) |
| R00: five old faults | Corrected | [06](06_R00_OLD_FAULTS_CORRECTED.md) |
| Architecture and threats | Written first; deviations listed | [02](02_ARCHITECTURE_AND_DECISIONS.md), [03](03_THREAT_MODEL.md) |
| Register of devices | Met | [08](08_DEVICE_REGISTRY.md) |
| Ingestion | HTTPS interface met; tested without encryption on one computer. No other protocol | [09](09_INGESTION_INTERFACE.md) |
| Data and origin | Met | [10](10_DATA_MODEL_AND_PROVENANCE.md) |
| Quality and calibration | Rules met; no real certificate | [11](11_QUALITY_AND_CALIBRATION.md) |
| Energy | Met for counters and power. Energy for each piece, use of equipment, comparison of factories: **not built** | [12](12_ENERGY_ANALYTICS.md) |
| Ledger | Met; the way for real meters is built and closed | [13](13_ACCOUNTING_INTEGRATION.md) |
| Unusual values | Limits of a person: met. Learned from the past: **missed**, experimental | [07](07_FLAG_TEST_PROTOCOL.md) |
| Incidents | Met inside the page. No timer, no message to anybody | [14](14_INCIDENTS.md) |
| Pages | Met in automatic tests | [15](15_UI_AND_ACCESSIBILITY.md) |
| Simulation and demonstration | Met; seven-minute core unchanged | [17](17_SIMULATION_AND_DEMONSTRATION.md) |
| Security | Met in own tests | [18](18_SECURITY.md) |
| Performance, faults | Met | [16](16_PERFORMANCE.md), [19](19_FAULTS_AND_VERIFICATION.md) |
| Regression and CI | Met: 22 of 22 jobs | [21](21_REGRESSION_AND_CI.md) |

## Conditions of P09

| # | Condition | Who | Until then |
|---|---|---|---|
| 1 | Written confirmation that the old Blynk and OpenWeather values are dead, and a look at their usage | Account holders | G00-B closed |
| 2 | `main` protected; secret scanning and push protection on | Repository administrator | G00-B closed |
| 3 | A pilot factory with named meters, one gateway and permission to send data | Owner, factory | G00-C closed. Decisions about the interface may prove wrong |
| 4 | Certificates of a laboratory; 30 days beside the utility's meter; one bill | Factory | Accuracy NOT EVALUATED |
| 5 | An electrician or energy auditor from outside checks methods [04](04_MEASUREMENT_METHODS.md) and one factory | Owner | Internal check only |
| 6 | Recorded real faults | Factory | Finding faults NOT EVALUATED |
| 7 | A security test from outside, with proxy, certificates and a real gateway | Owner | Not for production |
| 8 | Decision on rights for single facilities | Owner | Every member sees the load curves of all facilities of the organization |
| 9 | Decision on checks by a timer and on messages to people | Owner | A silent gateway is noticed only when somebody looks |
| 10 | How long readings are kept | Owner | Kept without end |
| 11 | Fluent review of the Bangla texts; real screen reader, phones, projector; a person from a factory uses the pages | Reviewers | NOT EVALUATED |
| 12 | Decision: may Vercel keep building a preview for every push? | Owner | Previews of the pages exist, behind a login |
| 13 | Migrations 0023 to 0025 and a second process on a real server | Whoever runs the server | Tested on a laptop and in CI |

## Open from earlier phases

All conditions of P01 to P08 stay open as listed in the [report of P08](../p08/22_P08_ACCEPTANCE_REPORT.md). The most important:

| Phase | Open |
|---|---|
| P01 (**BLOCKED**) | Exposed OpenWeather and Blynk keys; protection of `main`; hosted demonstration; Bangla review; a second person calculates the four totals |
| P02 | Outside check of the method; approved grid factor for Bangladesh |
| P03 | A person accepts the design; real devices and projector |
| P04 | 200 real bills with consent; independent questions for the Copilot; malware scanner |
| P05 | 24 to 48 months of real bills; outside run of the frozen test |
| P06 | Site survey, offers, outside engineer |
| P07 | Lawyer, GRI/IFRS and CBAM practitioners; two real organizations |
| P08 | Field plots, remote-sensing and carbon specialists, real landholders with consent |

## Order of merging

PR 10, 11, 12, 13, 14, 15, 16, 17, 18, then this one, and only when the owner decides. The indexes of migration 0025 also help P02 to P08: without them a filled demonstration on PostgreSQL makes new visitors wait up to half a minute.
