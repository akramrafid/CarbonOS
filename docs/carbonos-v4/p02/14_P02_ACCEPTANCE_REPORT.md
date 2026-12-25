# 14. P02 acceptance report

## Verdict: **CONDITIONAL PASS**

The engineering work is finished and tested. No critical defect in the calculations, the ledger or the separation of customers is known. The pass is conditional, because four things need people or a server.

| # | Condition | Who | Until then |
|---|---|---|---|
| 1 | A person outside the project checks the method and the expected figures | An independent carbon accountant or verifier | Say only: "internally verified and independently implemented—not externally assured" |
| 2 | An approved Bangladesh grid factor with its document (B-05) | The owner, from the responsible authority | Real reports for Bangladesh stay blocked. The demonstration works with its synthetic factor |
| 3 | A fluent reader checks the new Bangla texts | A reviewer | The texts are in use, marked here as unreviewed |
| 4 | The database roles are set up on a real server and the containers are started there | Whoever runs the server | Tested on PostgreSQL by script and in CI only |

**This verdict is for P02 only. P01 remains BLOCKED** on its own owner actions, listed below. P02 is built on P01 and cannot be released before it.

Only the owner can give the final acceptance.

## Defects

| Defect | What was wrong | Commit | Test or evidence | State |
|---|---|---|---|---|
| **H-02** | A shared factor counted as a separate error on every line: ±2.9 % instead of ±10 % | `3b9bcf8` | `test_twelve_months_with_one_factor`, cases U01 to U09 | **Closed** |
| **H-05** | 100 bought + 50 own − 10 exported gave 100, not 140 | `3b9bcf8` | `test_one_hundred_plus_fifty_minus_ten`, cases E01 to E03 | **Closed** |
| **M-01** | Several small changes never triggered a new base year | `3b9bcf8`, `0831baa` | `test_small_changes_add_up_and_opposite_ones_do_not_hide`, case B03 | **Closed** |
| **M-02** | Unknown uncertainty was left out without a word | `3b9bcf8` | `test_unknown_uncertainty_reaches_the_report_as_unknown` | **Closed** |
| **M-03** | Scope 3 ignored the equity share | `3b9bcf8`, `0831baa` | `test_equity_share_needs_a_facility_or_a_statement`, case S02 | **Closed** |
| **M-04** | One administrator could change the base year alone | `0831baa` | `test_policy_from_the_locked_report_needs_a_second_person` | **Closed** |
| **M-06** | A factor could not be retired; no request limits | `0831baa` | `test_retirement_takes_two_people_and_never_brings_an_old_value_back` | **Closed** for factors and for the two costly operations |

**M-19 stays open for P11**: the compose file still needs an identity provider, and uploaded files are not on a volume, so they would be lost with the container. P02 corrected only its database roles.

Seven more defects were found and fixed during the work: six in [01](01_BASELINE_AND_ARCHITECTURE_VERIFICATION.md), and the compose file in [07](07_DATABASE_SECURITY_AND_RLS.md).

## The gate from the P02 specification

| Condition | Result | Evidence |
|---|---|---|
| Shared errors, independent errors and unknown values handled correctly | Met | [02](02_UNCERTAINTY_ENGINE_REPORT.md) |
| Central totals do not move | Met: identical to the last digit | [02](02_UNCERTAINTY_ENGINE_REPORT.md) |
| Energy balance gives 140 MWh, nothing counted twice | Met | [03](03_INDUSTRIAL_ENERGY_BALANCE_REPORT.md) |
| Base year: versions, cumulative changes, two people | Met | [04](04_BASE_YEAR_AND_OWNERSHIP_REPORT.md) |
| Scope 3 with shares and named gaps, without a claim of completeness | Met | [05](05_SCOPE3_ACCOUNTING_REPORT.md) |
| Life of a factor; no unapproved Bangladesh value | Met | [06](06_FACTOR_GOVERNANCE_REPORT.md) |
| Separation of customers by the database, service without special rights | Met on PostgreSQL in tests and CI. **Not on a real server** | [07](07_DATABASE_SECURITY_AND_RLS.md) |
| Many people at once | Met | [08](08_CONCURRENCY_AND_RELIABILITY.md) |
| Older locked reports unchanged and reproducible | Met: 1.3, 1.4 and 1.5 | [09](09_HISTORICAL_COMPATIBILITY.md) |
| Web app shows the figures of the service only | Met | [10](10_FRONTEND_API_INTEGRATION.md) |
| Checked by a separate calculation | Met: 18 cases. **Not externally assured** | [11](11_INDEPENDENT_SCIENTIFIC_VALIDATION.md) |
| Mutation score of at least 80 % for each calculating file | Met: 92.78 to 98.98 % | [13](13_FULL_REGRESSION_AND_CI.md) |
| No loss of speed that matters | Met for reading. Calculating a period of 10,000 records takes 10 to 30 % longer | [12](12_PERFORMANCE_AND_TEST_RESULTS.md) |
| All suites pass; failures and skips explained | Met. One browser test was unstable once, cause not known | [13](13_FULL_REGRESSION_AND_CI.md) |
| CI on the exact commit | Met for `ac9492f`, the last code commit. The pull request shows the runs of the later document commits | [13](13_FULL_REGRESSION_AND_CI.md) |
| No secrets, no invented evidence | Met for P02. The old keys of C-08 are a P01 action | [13](13_FULL_REGRESSION_AND_CI.md) |

## P01 actions, still open

P02 closed none of these.

| # | Action | Who |
|---|---|---|
| 1 | **Replace the exposed OpenWeather and Blynk keys.** They are still in the public history | Holder of the accounts |
| 2 | Protect `main`; turn on secret scanning and push protection. Checked on 23 December 2026: `main` is not protected | Repository administrator |
| 3 | Approve cost and address of the hosted demonstration | Owner |
| 4 | Fluent Bangla review, and a test with VoiceOver or NVDA by a person | Reviewers |
| 5 | A second person calculates the four expected totals | Anyone with a spreadsheet |

Steps: [P01, document 12](../p01/12_P01_ACCEPTANCE_REPORT.md).

## What depends on others

| Item | Needed from | Effect if missing |
|---|---|---|
| Bangladesh grid factor with document (B-05) | Responsible authority | No Scope 2 report for a real organisation there |
| Factors for upstream energy and grid losses | A published source, approved by the customer | Category 3 is shown as a gap |
| A real, redacted utility bill | A customer | Reading of real bills is not tested |
| A server with PostgreSQL | Owner | Roles, backups and monitoring untested in operation |
| A fix for the Pillow advisory | Maintainers of Pillow | Listed exception |

## Order of merging

PR 10, then PR 11, then [PR 12](https://github.com/akramrafid/CarbonOS/pull/12), and only when the owner decides. **Nothing was merged or deployed.** An existing database needs the hand-over steps in the [runbook](../../esg/DEPLOYMENT_AND_RECOVERY.md), section 5, and a backup before them.

## What this phase does not say

- It does not say that CarbonOS is ready for commercial customers.
- No authority, verifier or university has checked or approved it.
- It does not say that CarbonOS produces a complete Scope 3 inventory.
- All tests were automated and written by the author of the changes.
