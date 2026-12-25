# 05. Verification plan and order of work

> Results: [19](19_FAULTS_AND_VERIFICATION.md) and [22](22_P09_ACCEPTANCE_REPORT.md). The limits below are unchanged.

The limits below were written **before any code exists**. They become binding with the first commit on the P09 branch. Afterwards a limit may become stricter. Making one easier needs the owner's approval, with the old limit and the failed result still shown.

## Limits

| Area | Limit | Origin |
|---|---|---|
| Energy, exact cases of [04](04_MEASUREMENT_METHODS.md) | Equal to the last stored digit | Calculation |
| Energy, second program, 1,000 random series with gaps, resets and irregular times | Largest difference 0.000001 kWh; the same intervals "unknown" | Own |
| Delivery: 100,000 readings with repetitions, wrong order, restarts and an unreachable database | 0 confirmed readings lost, 0 stored twice | Own |
| Access across organizations | 0 successes on every new address and table | As before |
| Planted key in logs, answers, browser and program | 0 findings | As before |
| Simulated origin in ledger drafts | 0 successes | Brief |
| Planted errors in the calculation | Every one noticed | As P08 |
| Mutation score of the energy calculation | At least 80 % | Rule since P01 |
| Entrance, 50 readings a second for 10 minutes (25 times the pilot) | 95 % below 300 ms, 99 % below 1 s, no error | Own |
| Other pages during this | At most 10 % slower | Roadmap |
| One month of one point with 1-minute values | 95 % below 500 ms, on PostgreSQL with 60 million rows | Own |
| Page | First content 2.5 s, shift 0.1 | Roadmap |
| Gateway without a connection for 24 hours | Everything arrives within 30 minutes | Own |
| Both languages, keyboard, contrast, phone | No finding of the automatic check | As before |
| All tests of P00 to P08 | No failure. Every change of a count is explained | As before |

The hardware of each measurement is stated. No figure is transferred to larger numbers than were measured.

## Test of the flags

| | |
|---|---|
| Data | A public set of real building or factory meters with a clear licence. Which one is decided before the first run |
| Division | By time and by building: rules are chosen on the older part, judged once on the newer part and on buildings never seen |
| Faults | Planted: standstill, drift, jump, gap, wrong unit, higher use at night. **Always reported as planted** |
| Reported | Share of true flags, share of faults found, false flags for each meter and week, delay, missed large faults; the same with 5 % and 20 % missing readings |
| Limits | At most 1 false flag for each meter and week; at least 90 % of planted faults of 50 % and more for 4 hours found |
| Failed | Reported, and the rule is switched off or marked "experimental" |

A result with planted faults says nothing about faults in a real factory: **NOT EVALUATED** until a pilot has recorded some.

## Order of work

| # | Package | Finished when | Needs |
|---|---|---|---|
| 1 | Correct F1 to F4 of [01](01_BASELINE_AND_CODE_AUDIT.md) | Each has a test that failed before | Gate open |
| 2 | Tables, separation, roles, migration | Sweep and migration tests, both databases | 1 |
| 3 | Energy calculation and second program | Limits above | – |
| 4 | Entrance, keys, refused messages, simulator | Delivery and attack tests | 2 |
| 5 | Quality and calibration | Planted errors | 3, 4 |
| 6 | Tree of meters, comparison with bills, ledger drafts | F5 refused; all totals of P02 to P08 unchanged | 5 |
| 7 | Flags and incidents | Test above | 5 |
| 8 | Pages in both languages | Browser tests, pictures | 5 to 7 |
| 9 | Load, failures, attacks | Limits above | 8 |
| 10 | Optional part of the demonstration, offline | Seven-minute core unchanged | 8 |
| 11 | **Real device** in the pilot factory, 30 days, beside the utility's meter | Comparison with one bill | Factory |
| 12 | All tests, documents, acceptance | Last commit green | All |

Package 11 cannot be replaced by the simulator. Without it the gate for physical devices stays **BLOCKED**.

## Who checks

The second program and the attacks are written by the same team. They are called **internal verification**. An outside electrician or energy auditor, a security tester and a fluent Bangla reader are needed and not yet named.
