# 00. Executive summary

CarbonOS 4.0, phase P02: carbon accounting, ledger and data governance.

## Verdict: **CONDITIONAL PASS**

The engineering work is finished. No critical defect in the calculations, the ledger or the separation of customers is known.

**P01 remains BLOCKED on its owner actions.** The most urgent: the old OpenWeather and Blynk keys are still in the public history and must be replaced.

| Question | Answer |
|---|---|
| Are the totals right? | A second program that shares no code with CarbonOS gives the same results in 18 cases, five of them published examples |
| Did any total change? | No. Scope 1 and 2 totals of the demonstration are identical to the last digit |
| Is the ± right now? | Yes, by the standard rule. It is wider than before, because the old one was too narrow |
| Did any locked report change? | No. Reports from methods 1.3, 1.4 and 1.5 are recalculated to the same figures |
| Can one customer see another's data? | Refused by the application and now by the database too |
| Can two people spoil a report by working at the same time? | Not in any of the 16 situations tested |
| Has anybody outside checked it? | **No.** It is internally verified and independently implemented—not externally assured |
| Is CarbonOS ready for paying customers? | **No**, and this phase does not say so |

## What changed

| Before | Now |
|---|---|
| Twelve bills with one ±10 % factor were reported as ±2.9 % | ±10 % |
| An unknown uncertainty was left out | The total says "not known" and names what is missing |
| 100 MWh bought + 50 made − 10 exported was shown as 100 | 140, term by term |
| Four small company changes of 4 % were ignored | Added up to 16 %, and a new base year is required |
| One administrator could change the base year | Two people, with numbered versions |
| Scope 3 ignored part ownership | Shares applied; missing categories are named, not shown as zero |
| A factor could not be withdrawn | Two people retire it, after seeing where it is used |
| Only the application separated customers | The database does it as well |

For the demonstration, the ± of Scope 1 goes from 1.14 to 4.22 %, and of Scope 2 from 3.42 to 15.01 %.

## Tests

| | |
|---|---|
| Ledger service | 619 tests on each database, none failed. Skipped: 41 on SQLite, of which 39 need PostgreSQL and run there; 2 on PostgreSQL |
| Browser | 628 passed in Chromium, 76 in Firefox and WebKit, one of them on the second try |
| Mutation score | 92.78 to 98.98 % for each calculating file; the limit is 80 % |
| CI | All green on `ac9492f`, the last commit that changes code |

Details and all skipped tests: [13](13_FULL_REGRESSION_AND_CI.md).

## What is needed for a full pass

1. A check of the method by a person outside the project.
2. An approved Bangladesh grid factor with its document. Until then, real reports for Bangladesh stay blocked.
3. A fluent reader for the new Bangla texts.
4. The database roles set up on a real server.

The five P01 actions come in addition. Both lists: [14](14_P02_ACCEPTANCE_REPORT.md).

## Known limits

- Six workspace sections are slow on a slow phone: 4.1 to 4.5 s against a target of 2.5 s, as in P01. This is for P03.
- Calculating a period of 10,000 records takes 2.6 to 3.2 s, up to 30 % longer than before.
- In one CI run, a page came back in English after a reload although Bangla had been chosen. The cause is not known.
- All tests were written by the author of the changes.

## Where to read more

| | |
|---|---|
| [01](01_BASELINE_AND_ARCHITECTURE_VERIFICATION.md) Baseline and architecture | [09](09_HISTORICAL_COMPATIBILITY.md) Older reports |
| [02](02_UNCERTAINTY_ENGINE_REPORT.md) Uncertainty | [10](10_FRONTEND_API_INTEGRATION.md) Web app and API |
| [03](03_INDUSTRIAL_ENERGY_BALANCE_REPORT.md) Energy balance | [11](11_INDEPENDENT_SCIENTIFIC_VALIDATION.md) Independent check |
| [04](04_BASE_YEAR_AND_OWNERSHIP_REPORT.md) Base year | [12](12_PERFORMANCE_AND_TEST_RESULTS.md) Performance |
| [05](05_SCOPE3_ACCOUNTING_REPORT.md) Scope 3 | [13](13_FULL_REGRESSION_AND_CI.md) Tests and CI |
| [06](06_FACTOR_GOVERNANCE_REPORT.md) Emission factors | [14](14_P02_ACCEPTANCE_REPORT.md) **Acceptance report** |
| [07](07_DATABASE_SECURITY_AND_RLS.md) Database security | [15](15_PHASE_P03_HANDOFF.md) Hand-over to P03 |
| [08](08_CONCURRENCY_AND_RELIABILITY.md) Many people at once | |
