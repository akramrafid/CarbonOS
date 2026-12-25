# 01. What was wrong

Start: branch `upgrade/carbonos-v4-p09`, commit `6d403ed` (product and tests `d7edf75`). The owner accepted P09 provisionally and did not accept faults that can be repaired. During this work the owner merged P00 to P09 into `main` (`3f1ede1`). P09-R01 is therefore a branch of its own, `upgrade/carbonos-v4-p09-r01`, and goes into `main`.

## Known at the start

| # | Fault | Source | Now |
|---|---|---|---|
| 1 | The rule for unusual use missed its limits in seven of nine cases | [P09, 07](../p09/07_FLAG_TEST_PROTOCOL.md) | **Still not met.** 0 of 6 new cases. Off, experimental ([04](04_ANOMALY_EXPERIMENTS.md)) |
| 2 | Largest element on a slow phone after 2.9 s, goal 2.5 s | [P09, 16](../p09/16_PERFORMANCE.md) | Repaired ([05](05_MOBILE_PERFORMANCE.md)) |
| 3 | Every member sees every facility of the organization | [P09, 22](../p09/22_P09_ACCEPTANCE_REPORT.md) | Repaired ([06](06_FACILITY_AUTHORIZATION.md)) |
| 4 | Incidents are found only when somebody asks | [P09, 14](../p09/14_INCIDENTS.md) | Repaired for simulated meters ([07](07_AUTOMATED_INCIDENTS.md)) |
| 5 | "HTTPS: built and tested", although only an open line was tested | [P09, 09](../p09/09_INGESTION_INTERFACE.md) | Tested on one computer; the text is corrected ([08](08_ENCRYPTED_TRANSPORT.md)) |
| 6 | No rule says how long readings are kept | P09, 22 | Repaired; nothing is deleted ([09](09_RETENTION.md)) |
| 7 | Sentences in the P09 reports contradict each other | Below | Corrected in place, with a date |

### Contradictions in the P09 reports

| Where | It said | True |
|---|---|---|
| 07, consequence | The share of hours that could be compared is shown beside the flags | The service sent it, no page showed it. Now the page shows how the rule did in its own test on that meter |
| 09, protocols | HTTPS built and tested | The program accepted HTTPS, the tests used an open line |
| 22, limits | Page limits met | True for the two limits of P09 (first content, shift). The roadmap's goal for the largest element was missed, and the table did not say so |
| 22, area 3 | Rights for single facilities do not exist | True then, not now |

## Found during this work

| # | Fault | How it was found | Now |
|---|---|---|---|
| 8 | An hour with one missing quarter was thrown away | Failure analysis | Hours measured at least half are used by the experimental rule |
| 9 | **A background process could hang for ever when told to stop**, also the document reader of P04 | A process survived the end of a test run | Repaired in both, 8,436 signals in two seconds survived |
| 10 | An orderly stop was counted as a failed check | Test of 9 | Written down as "broken off", the next process looks at once |
| 11 | The hint that loads the script of a view early never worked | Trace of the loading page | Repaired |
| 12 | A second placeholder held finished figures back for 0.3 s | The same trace | One component instead of two |
| 13 | **A text with a null character caused an internal error (500)** on PostgreSQL | Adversarial tests | A plain refusal (422), on every address |
| 14 | **Broken Unicode or NaN in a request caused an internal error (500)**, on both databases | Adversarial tests | The same |
| 15 | The new experimental rule made the monthly report slow where it was switched on: 559 ms, and 1,313 ms with a full past, limit 500 ms. **This fault was made in P09-R01 itself** | Speed measurement of the facility rules | The rule has a request of its own; the report takes 298 ms |
| 16 | Seven of 91 planted errors were not noticed by any test | [Planted errors](evidence/planted-errors.txt) | Tests added; 94 of 94 |
| 17 | The name of a facility was cut off in the narrow list | Looking at the pictures | Repaired |
| 18 | Rolling back migration 0026 would have opened every facility to somebody with an open, limited invitation, and the migration had no test of its own | Checking the text of these reports against the program | It refuses; tested on both databases |
