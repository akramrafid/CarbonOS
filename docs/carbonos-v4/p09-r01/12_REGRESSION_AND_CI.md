# 12. All tests

**Internal verification:** the author of the software wrote and ran these tests.

## On one laptop

| Suite | Result |
|---|---|
| ESG service, SQLite, 92 modules | 1,170 started, 0 failed, 62 skipped |
| ESG service, PostgreSQL 16, the same modules, five databases side by side | 1,170 started, 0 failed, 1 skipped |
| Added afterwards: the experimental rule through the service, migration 0026, five tests of the rules | All pass on both databases; the modules they belong to were run again |
| Other Python tests, 26 modules | 170 run, 0 failed |
| Django | 18 run, 0 failed |
| JavaScript | 232 run, 0 failed |
| Planted errors in the meter modules | 94 of 94 noticed |
| Industrial Monitoring in the browser, PostgreSQL, desktop, tablet and phone | 30 of 30 |
| The same on SQLite with two at a time, desktop and phone | 20 of 20 |
| Lint, types, claims, colours, contrast | 0 errors; 44 old warnings of the linter |
| Search for secrets in all commits since P08 | None |

## In CI, for the exact last commit

A file cannot name the commit that contains it. **The result for the exact last commit stands in the pull request of P09-R01**, with a link to each run. CI repeats all of the above on fresh machines, and also runs every browser test in three sizes, Firefox and WebKit, the rehearsals of the demonstration without a network, and the mutation tests.

## Failures on the way

| Failure | Cause | What was done |
|---|---|---|
| Nonsense test: internal errors | Two real faults, 13 and 14 in the [list](01_DEFECT_INVENTORY.md) | Repaired |
| Monthly report 559 ms, limit 500 ms | A real fault made in this work, number 15 | Repaired |
| Seven planted errors not noticed | Tests were missing | Tests added |
| Process did not end after a test | A real fault, number 9 | Repaired, also in P04 |
| Three browser tests failed with five at a time on SQLite | One writer at a time; one request gave up after 20 s | Not repaired: a limit of the development database ([14](14_REMAINING_LIMITS.md)). The same tests with the same number at a time pass on PostgreSQL |
| **First run in CI: mutation score of the rules 79.15 %, limit 80 %** | The new version of the experimental rule had tests for its behaviour and too few for its exact borders | Five tests added, among them a second calculation written from the description. It gave the same results at once, so the rule itself was not changed. Score afterwards about 95 % on the laptop; the binding one comes from CI |
| Timer test failed in all sizes on PostgreSQL | The private start script of the tester did not start the timer | Script corrected. The page had said "Nobody came", which was right |

No test was removed, no limit was changed, and no test was marked to be skipped.

## Skipped

On SQLite, tests that need several writers, row-level security or a connection that can be cut are skipped. They run on PostgreSQL. The one test that is skipped everywhere needs real electricity bills, and there are none (open since P04).
