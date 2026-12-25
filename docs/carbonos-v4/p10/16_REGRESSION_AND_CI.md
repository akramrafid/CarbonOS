# 16. All tests

**Internal verification:** the author of the software wrote and ran these tests.

## On one laptop

| Suite | Result |
|---|---|
| ESG service, SQLite, 94 modules | 1,273 started, 0 failed after the repair below, 69 skipped |
| ESG service, PostgreSQL 16, the same modules, five databases side by side | 1,274 started, 0 failed, 1 skipped |
| Other Python tests, 26 modules | 170 run, 0 failed |
| Django | 18 run, 0 failed |
| JavaScript | 241 run, 0 failed |
| Planted errors: carbon modules, meter modules | 65 of 65, 94 of 94 noticed |
| Browser, chosen files (P03, P05 to P10, workspace, demonstration), no second try | Desktop 131, phone 130, tablet 131 passed, on the second round for the desktop, see below |
| WebKit, P09 and P10, desktop | 18 of 18 |

**Changed counts.** `main` holds 1,178 tests of the service in 92 modules, P10 holds 1,274 in 94: 91 in two new modules and five more in three older ones (demonstration, timer, migration). None was removed. The run on SQLite had one test less, because the last one was written after it.

## In CI, for the exact last commit

A file cannot name the commit that contains it. **The result for the exact last commit stands in the pull request of P10**, with a link to each run. CI also runs Firefox, the rehearsals of the demonstration without a network, and the mutation tests on fresh machines.

## Second tries

The browser tests may try a failed test a second time. The brief asks to look for the reason instead of accepting it. Six CI runs of P09-R01 were read. Two tests needed a second try:

| Test | Times | What it waited for |
|---|---|---|
| A device, a point and a setting need two people (P09) | 3 | A save that took longer than 5 seconds |
| F-04: first figures within 8 seconds | 1 | A demonstration workspace: 9.1 s |

**One cause.** Each test opens its own demonstration workspace. Loading one takes about a second on a laptop and about three in CI. SQLite has one writer, so everything else waits.

| Fault in the program | Repair |
|---|---|
| Loading the simulated factory did not wait for its turn, so several loads followed each other and a save found no gap | The same queue for both kinds of load |
| The queue had no order. One visitor waited 30 seconds while later ones were served | First come, first served |
| Workspaces prepared for **future** visitors went before people who were waiting | Preparations wait until nobody waits |
| One prepared workspace was not enough for three visitors within four seconds | The number can be set. The tests use two, the demonstration keeps one |

| Measured on a laptop | Before | After |
|---|---|---|
| Longest wait of a save while four visitors load without a pause ([program](../../../tests/validation/write_wait.py)) | 5.0 s | 1.5 to 2.9 s |
| Longest wait of a visitor, four at once, on a busy machine | 30 s, one refused | 7 s, none refused |
| Three visitors within two seconds, each load slowed to CI speed | 5.0 s | 1.5 s |

No test was changed to wait longer. PostgreSQL has no limit of one writer.

## A fault that P10 brought in

**Since the first commit of P10, the timer of P09 failed at each look.** It runs as a program of its own and did not know the new tables. All Python tests passed, because they load everything into one program. The browser tests of P09 found it. Now the filter loads every table itself, and a test starts each background program alone. That test fails without the repair.

## Other failures on the way

| Failure | What was done |
|---|---|
| Two older tests failed in the full run: only named modules may use the climate and planning engines, and P10 was not named | The use is wanted: a project can point at a saved forecast or plan, and neither ever counts as evidence. P10 was added **with an exact limit**, as P06 to P08 were. New: a test that no older module knows P10, and one that a saved plan never counts |
| Desktop round of the browser tests: 128 passed, 3 failed. Three saves took 5 to 18 s | Another project kept the laptop busy (load 20 to 29). The whole round was repeated at load 7 without a change: 131 of 131. The same requests took at most 1.8 s. **CI is the judge**, not this repetition |
| A commit was made while two test modules failed: two changes of the database had the same number | Renumbered in the next commit |
| One entry beside 10,000 took 455 ms, limit 250 ms | Repaired: 106 ms |
| Largest element on a slow phone after 2.7 to 2.8 s, limit 2.5 s | Repaired, and in two older pages too ([14](14_PERFORMANCE.md)) |
| Two of 65 planted errors were not planted, because the code had changed | Patterns brought up to date |
| P10 would have been left out in Firefox and WebKit: the pattern of file names knew one digit only | Pattern corrected. It now also takes in `p09-r01-operations`, which was left out before |

No test was removed, no limit was changed, and no test was marked to be skipped. One old Django test was rewritten, because it expected an answer that gave away places of others ([08](08_INTEGRITY_CONTROLS.md#failed-attempts)).

## Not run

| What | Why |
|---|---|
| Firefox on the laptop | The version of this repository does not start on macOS 27. It runs in CI |
| HawkScan | No key, and it sends results to an outside service |

## Deployments

The list of deployments is read again after each push ([20](20_DEPLOYMENT.md)). The result for the last push stands in the pull request.
