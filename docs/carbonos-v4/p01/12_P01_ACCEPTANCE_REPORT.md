# 12. P01 acceptance report

## Verdict: **BLOCKED**

The engineering work is finished. The gate cannot pass, because five conditions need people with access or skills that the engineering account does not have. The first one is a security matter: **credentials that were exposed in the public Git history have not been replaced.**

| # | Open condition | Who | What to do |
|---|---|---|---|
| 1 | Exposed keys are still to be treated as compromised | Holder of the OpenWeather and Blynk accounts | Steps in [05](05_DEPENDENCY_AND_SECRET_REMEDIATION.md) |
| 2 | `main` has no protection | Repository administrator | Steps in [05](05_DEPENDENCY_AND_SECRET_REMEDIATION.md) |
| 3 | The hosted demonstration is not deployed | Repository owner: cost and address | Steps in [07](07_OFFLINE_AND_HOSTED_DEMO_ARCHITECTURE.md) |
| 4 | Nobody who reads Bangla fluently has approved the texts | A fluent reviewer | Read the demonstration path in Bangla |
| 5 | The expected totals and the dataset have the same author | A second person | Calculate the four totals from the dataset with a spreadsheet |

When 1, 2, 4 and 5 are done, the verdict becomes **CONDITIONAL PASS**; with 3 as well, **PASS**. Only the owner can give the final acceptance.

**One target in the code is missed.** Six workspace sections need 4.2 to 4.4 s on a slow phone profile before their largest text appears. The target is 2.5 s. The demonstration path on a laptop is not affected. The owner can accept this until P03, which redesigns loading, or ask for it now. See [10](10_PERFORMANCE_REPORT.md).

## The nine critical defects

| Defect | What was wrong | Change | Commit | Test or evidence | State |
|---|---|---|---|---|---|
| **C-01** | The CBAM export used invented defaults and wrong fields | Withdrawn on both services: 410 with the reason | `f22e0d2`, `4aa8736` | `test_p1_p2_institutional`, `test_dmrv_v2` | **Closed** |
| **C-02** | Standing forest stock was reported as creditable carbon | The field no longer exists. Baselines store whether their data was real or synthetic | `4aa8736` | `test_04_baseline_never_returns_a_credit_volume` | **Closed** |
| **C-03** | A period could be locked with figures from before a change of ownership | Ownership is part of the input fingerprint, checked again at the lock | `d7a09b4` | `test_ownership_added_after_calculation_blocks_the_lock` | **Closed** |
| **C-04** | A period locked while Scope 3 records were waiting | Refused. An exclusion needs a second person and a written reason | `d7a09b4` | `test_pending_scope3_blocks_the_lock`, `test_exclusion_needs_an_independent_reviewer_and_reaches_the_report` | **Closed** |
| **C-05** | The application could change its audit trail and locked reports | Database triggers and a hash chain for each organisation | `d7a09b4`, `dc52dfb` | `test_application_role_cannot_change_or_delete_history`, `test_owner_tampering_is_found` | **Closed** |
| **C-06** | Public pages showed invented credits, approvals, payouts and live sensors | Rewritten or taken down; one status list; a check in CI | `74bb242`, `95b5209`, `ddc5794`, `6a117df` | `npm run check:claims`, `claims.test.mjs`, `all-routes.spec.ts` | **Closed** |
| **C-07** | One user could read another user's farm records | Records belong to the signed-in user | `f2867d6` | `test_farmers_cannot_see_each_others_records`, `test_esg_cross_tenant_sweep` | **Closed** |
| **C-08** | Real keys in the public repository | Removed from the files; scanned in CI | `a9c0b03`, `f6094e5` | `gitleaks` in CI | **Open: the keys must be replaced** |
| **C-09** | The demonstration depended on a service that sleeps, and could not run offline | Offline start with one command, rehearsed without a network; hosting prepared | `668ec6f`, `2156171`, `4df16ff`, `143d058`, `a7261de`, `d622b27` | [09](09_DEMO_REHEARSAL_RECORD.md), `demo-rehearsal` in CI | **Closed for the laptop. Hosting is open** |

## High and medium defects from P00

| State | Defects |
|---|---|
| Closed in P01 | H-01, H-03, H-04, H-06 to H-13, H-15, H-16, H-17; M-05, M-07, M-08, M-10 to M-18, M-21 |
| Label corrected, science open (P08) | M-09, the biomass model |
| Open, needs an administrator | H-14, protection of `main` |
| Planned for P02 | H-02, H-05, M-01, M-02, M-03, M-04, M-06 |
| Planned for P11 | M-19, M-20 |

H-02 makes the shown ± ranges too narrow. Until P02 corrects it, every place that shows a range says so.

## The gate from the P01 specification

| Condition | Result |
|---|---|
| C-01 to C-09 closed, each with a test or evidence | **Not met**: C-08, and hosting in C-09 |
| All suites pass on SQLite and PostgreSQL, skips explained | Met, see [11](11_REGRESSION_AND_CI_EVIDENCE.md) |
| Claims, secret and dependency checks run in CI and pass | Met. One Pillow advisory without a fix is listed in [05](05_DEPENDENCY_AND_SECRET_REMEDIATION.md) |
| Demonstration tests pass; rehearsal record filled in | Met for the offline plan, see [09](09_DEMO_REHEARSAL_RECORD.md) |
| axe clean; path completed by keyboard in both languages | Met |
| Largest text within 2.5 s, layout shift 0.1 or less (from the P01 brief) | Layout shift met. **Largest text missed on six of 15 pages** |
| A fluent reviewer approved the Bangla | **Not met** |
| Keys replaced and `main` protected | **Not met** |
| Report with commits, CI links, failures and limits | This page, [09](09_DEMO_REHEARSAL_RECORD.md), [10](10_PERFORMANCE_REPORT.md) and [11](11_REGRESSION_AND_CI_EVIDENCE.md) |

## What this phase does not say

- It does not say that CarbonOS is ready for commercial customers.
- No government body has approved, reviewed or used it.
- No outside party has checked the emissions figures, the method or the security.
- All tests were automated and run by the author of the changes. They do not replace review by other people.
