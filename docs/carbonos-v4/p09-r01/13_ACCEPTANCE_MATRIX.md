# 13. Acceptance

## Verdict: **CONDITIONAL PASS** for the isolated software. One engineering requirement is **not met**

Seven of the eight repairs reach their goals in our own tests. **The search for unusual use does not.** It stays experimental and switched off, and no excuse from outside is offered for it. Real devices, connections to the outside and production stay **BLOCKED**, and so does P01.

## Requirements that passed

| # | Requirement | Limit | Result | Shown by |
|---|---|---|---|---|
| 1 | Largest element on a slow phone | 2.5 s | 0.69 s at worst, 55 openings | [05](05_MOBILE_PERFORMANCE.md) |
| 2 | Access to single facilities, enforced by the service | 0 successes | 0, across facilities, roles and organizations; taken away at once | [06](06_FACILITY_AUTHORIZATION.md) |
| 3 | The same border in the database | Every table with a facility | 21 of 21 | [06](06_FACILITY_AUTHORIZATION.md) |
| 4 | Checks by a timer: once, after crashes, visible | No duplicate, nothing half-written | Met, also with `kill -9` and a cut connection | [07](07_AUTOMATED_INCIDENTS.md) |
| 5 | Notices to a local test file only | No other receiver | None exists | [07](07_AUTOMATED_INCIDENTS.md) |
| 6 | Encrypted way, eight kinds of attack | Refused, nothing lost, nothing twice | Met **on one computer** | [08](08_ENCRYPTED_TRANSPORT.md) |
| 7 | Retention and archive | No deletion by itself | No deletion at all | [09](09_RETENTION.md) |
| 8 | Pages, five views | No finding of the automatic check | Met | [10](10_UI_EVIDENCE.md) |
| 9 | Planted errors | All noticed | 94 of 94, at first 84 of 91 | [11](11_SECURITY.md) |
| 10 | The ledger is untouched | Every row the same | Met | [11](11_SECURITY.md) |
| 11 | One month of a meter | 95 % below 500 ms | 322 ms; 329 ms for limited people. Tested with 4.3 million readings | [05](05_MOBILE_PERFORMANCE.md) |
| 12 | All tests of P00 to P09 | 0 failed | 0 failed; CI for the last commit in the pull request | [12](12_REGRESSION_AND_CI.md) |

## Requirement that is not met

| # | Requirement | Limit | Result |
|---|---|---|---|
| 13 | Find unusual use | At most 1 false flag a week **and** at least 90 % of the planted faults, in all six final cases | **0 of 6 cases.** 6.2 % and 4.3 % found in 27 unseen plants with complete data ([04](04_ANOMALY_EXPERIMENTS.md)) |

It belongs to the software and not to a missing partner. Sixteen methods were compared; the best reaches about half in factories, even with the threshold chosen afterwards.

## Not evaluated

Accuracy of real meters, detection of real faults, a real screen reader, a real phone, people from a factory, fluent readers of Bangla, a server, an outside security test ([15](15_EXTERNAL_DEPENDENCIES.md)).

## State of the phases

| | |
|---|---|
| P01, G00-B, G00-C, G00-D | **BLOCKED** |
| P02 to P08 | Conditional pass, unchanged |
| P09 with P09-R01 | Conditional pass for the isolated software |
| P10 | Not started |

CarbonOS is not fully accepted, not ready for production and not assured by anybody outside. **Only the owner can accept this result.**
