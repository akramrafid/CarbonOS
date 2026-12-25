# 17. Acceptance

## Verdict: **CONDITIONAL PASS** for the isolated software. Everything outside it stays **BLOCKED**

The limits are those of [03](03_ACCEPTANCE_PLAN.md), written before the code. None was made easier. All of this is **our own checking**.

## Limits

| # | Requirement | Limit | Result | Shown by |
|---|---|---|---|---|
| R1 | Nothing here makes a serial number or a status "issued" | 0 | 0 | [07](07_CREDIT_LIFECYCLE.md) |
| R2 | An outside opinion comes from outside | 100 % refused otherwise | Met, by service and database | [11](11_EVIDENCE_AND_ASSURANCE.md) |
| R3 | A simulated answer is never stored as real | 0 | 0 | [07](07_CREDIT_LIFECYCLE.md) |
| C1, C2 | 40 requests at once for the same numbers or units | 1 success | 1 | [12](12_SECURITY.md) |
| C3 | The same request again | One entry | Met | [07](07_CREDIT_LIFECYCLE.md) |
| C4 | Amounts add up, 10,000 sequences | Exact | Exact | [13](13_SCIENTIFIC_VERIFICATION.md) |
| C5 | Steps outside the rules | 0 | 0 | [05](05_PROJECT_REGISTRY.md) |
| M1 | Second program, 5,000 cases | Same answer | Same | [13](13_SCIENTIFIC_VERIFICATION.md) |
| M2, M3, M4 | "Applicable" without evidence; "additional"; a form that passes | 0 | 0 | [13](13_SCIENTIFIC_VERIFICATION.md) |
| M5 | Units, currencies, scenarios | 1 in 1,000,000,000 | Met | [13](13_SCIENTIFIC_VERIFICATION.md) |
| E1 | Simulated, unaccepted or forecast record counts | 0 | 0 | [06](06_MRV.md) |
| E2, E3 | Figures lead to their source; every change is noticed | 100 % | 100 % | [06](06_MRV.md) |
| S1 to S5 | Other organization, other facility, own approval, changed row, protected place | 0 | 0 | [12](12_SECURITY.md) |
| T1 | Planted errors noticed | 80 % each; 100 % of those by hand | 92.1 to 97.4 %; 65 of 65 | [13](13_SCIENTIFIC_VERIFICATION.md) |
| P1 | List and search, 1,000 projects | 95 % below 300 ms | 25 and 16 ms | [14](14_PERFORMANCE.md) |
| P2 | Project with 500 pieces of evidence | 95 % below 500 ms | 261 ms | [14](14_PERFORMANCE.md) |
| P3 | One entry beside 10,000 | 95 % below 250 ms | 98 ms | [14](14_PERFORMANCE.md) |
| P4 | Project file | Below 3 s | 446 ms | [14](14_PERFORMANCE.md) |
| P5 | Largest element on a slow phone | 2.5 s, shift 0.1 | 1.03 s at worst, shift 0. At first 2.8 s | [14](14_PERFORMANCE.md) |
| P6 | Figures readable on a slow phone | 4.0 s | 3.1 to 3.6 s in the middle; **one of 45 openings 4.17 s** | [14](14_PERFORMANCE.md) |
| P7 | Older pages | At most 10 % slower | At most 0.9 % | [14](14_PERFORMANCE.md) |
| U1 | Automatic accessibility check, two languages, light and dark, three sizes | 0 findings | 0 | [15](15_UI_AND_ACCESSIBILITY.md) |
| U2 | Green sign on a project that nobody outside verified | 0 | 0 | [15](15_UI_AND_ACCESSIBILITY.md) |
| Q1 | All tests of P00 to P09 | No failure, changed counts explained | Met on the laptop after one repair. In CI one test failed once in four runs on PostgreSQL, **cause not known**, see [16](16_REGRESSION_AND_CI.md#a-failed-job-whose-cause-is-not-known); the last commit in the pull request | [16](16_REGRESSION_AND_CI.md) |
| Q2 | Browser tests at the first try | Every second try explained | Three reasons found and repaired. Beside the simulated factory a save on SQLite can still wait; CI in the pull request | [16](16_REGRESSION_AND_CI.md#second-tries) |

## Verdict for each area

| Area | Verdict | Why |
|---|---|---|
| Software engineering | **Conditional pass** | The limits are met in our own tests, apart from the points below. Nobody else has reviewed the code |
| Scientific methods | **Conditional pass** as an assessment of conditions; quantities **not implemented** | The conditions agree with a second program by the same author. No specialist compared them with the texts. No method has its inputs here, so no tonnes are calculated |
| Integrity of evidence | **Pass** in isolation | Every planted change was noticed |
| Integrity of the book of units | **Pass** in isolation | Also at the same moment and by direct access. Within one organization only |
| Quality of the product | **Conditional pass** | Automatic checks are clean. No user, no screen reader and no fluent reader of Bangla tried it |
| Security in isolation | **Conditional pass** | Our own attacks failed. No outside test, and P01 is open |
| Independent assurance | **Not reached** | Nobody outside looked at it |
| Connection to a registry | **Blocked** | No registry was named. The national one does not exist yet (B-08) |
| Regulatory readiness | **Blocked** | The national framework is a draft. No lawyer checked anything |
| Commercial readiness | **Blocked** | No real project, no real units, P01 open |

## Requirements of the software that are not met

Each stands alone. None is excused by a missing partner.

| # | Requirement | State |
|---|---|---|
| 1 | Find unusual energy use (P09) | **Not met.** Switched off, and no new experiment was made, as the owner decided |
| 2 | Decisions of a verifier "signed by an identity outside the developer's tenant" (roadmap) | **Partly.** Bound to the reviewer's own sign-in and to the fingerprint of the file, and enforced by the database. Not a signature that can be checked without CarbonOS |
| 3 | Connection to a registry with a sandbox (roadmap) | **Not built.** No registry with a published interface was named. So the rule "a sandbox answer is never stored as real" was tested with marked examples, and with no real sandbox |
| 4 | Methods in force, read in the original | **Partly.** Five texts read, seven not. Those seven never get further than "needs a specialist" |
| 5 | Figures readable within 4.0 s in every opening | **Missed once in 45** |
| 6 | Outlines compared quickly for very many projects | **Not shown.** They are compared in pairs, and thousands were not measured |
| 7 | Every failure in CI explained | **No.** One test of P09 failed once in four runs, because its test server did not start. The cause is not known ([16](16_REGRESSION_AND_CI.md#a-failed-job-whose-cause-is-not-known)) |

## State of the phases

| | |
|---|---|
| P01, G00-B, G00-C, G00-D | **BLOCKED** |
| P02 to P08 | Conditional pass, unchanged |
| P09 with P09-R01 | Conditional pass for isolated software, accepted by the owner on 25 December 2026. Finding unusual energy use stays unmet and switched off |
| P11 | Not started |

Issuing real credits, accreditation as a registry and commercial use stay **blocked**. CarbonOS is not ready for production and not assured by anybody outside. **Only the owner can accept this result.**
