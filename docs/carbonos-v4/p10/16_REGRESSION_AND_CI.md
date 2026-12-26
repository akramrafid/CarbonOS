# 16. All tests

**Internal verification:** the author of the software wrote and ran these tests.

## On one laptop

| Suite | Result |
|---|---|
| ESG service, SQLite, 94 modules | 1,276 started, 0 failed, 70 skipped |
| ESG service, PostgreSQL 16, the same modules, five databases side by side | 1,276 started, 0 failed, 3 skipped |
| Other Python tests, 26 modules | 170 run, 0 failed |
| Django | 18 run, 0 failed |
| JavaScript | 241 run, 0 failed |
| Planted errors: carbon modules, meter modules | 65 of 65, 94 of 94 noticed |
| Browser, all files, no second try allowed, three at a time | Desktop 288, phone 276, tablet 277 passed, 0 failed. An earlier desktop round of chosen files had three failures, see below |
| WebKit, P09 and P10, desktop | 18 of 18 |

**Changed counts.** `main` holds 1,178 tests of the service in 92 modules, P10 holds 1,276 in 94: 91 in two new modules and seven more in older ones (demonstration, timer, migration). One of the seven is counted twice, because the module of P06 runs the tests of the demonstration again, as it did before P10. It checks the storing in pieces and is skipped on PostgreSQL. None was removed.

## In CI, for the exact last commit

Four earlier commits ran twice in CI. On `e74ac5c` all 54 jobs passed in the end, but one needed a new start and one test a third try, see [below](#a-third-try-behind-a-green-tick). On `57cb29b` 48 of 50 jobs passed: one failed and one ran out of time. On `97eb436` it was 49. For both see [below](#a-failed-job-and-a-wrong-guess). On `bd25261` all 50 passed:

| Suite | Result |
|---|---|
| ESG service on SQLite and on PostgreSQL 16 | 1,274 run on each, 0 failed, 71 and 2 skipped |
| Browser, desktop | 287 passed, 3 skipped. In the other run one of them needed a **second try**, see below |
| Browser, tablet and phone | 276 and 275 passed, 14 and 15 skipped |
| Firefox and WebKit | 308 passed, 13 skipped |
| Mutation tests, twelve modules | 88.28 to 98.98 %. Carbon modules 96.64, 97.36 and 92.06 % |
| Rehearsals without a network, Django, dMRV, lint, types, secrets, server image | Passed |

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

### One more, with another cause

In CI for P10, one test of P03 needed a second try: *a slow answer never takes the focus from somebody who is typing the next value*. The picture that CI kept showed "Sample bill selected" beside the message "Choose a file first".

**A real fault in an older page.** Whoever pressed "Read the bill" while the sample was still being fetched got a refusal, and nothing continued when the file arrived. The button now waits for the sample. A new test delays the sample by 1.5 seconds. It fails without the repair.

### The first explanation was too easy

After the repairs above, commit `97eb436` ran twice in CI. In WebKit, *a reviewed version cannot be changed* (P06) needed a second try: one save took **6.8 seconds**, usually 0.02. The log shows visitors opening workspaces around it, and no simulated factory. The queue puts the loads in order, but **each load still held the only writer of SQLite from its first to its last line**.

| Repair | Why it is safe |
|---|---|
| A **new** workspace is stored in pieces of about 0.3 s, and between two pieces the others can save | Nobody knows the workspace until it is complete. If the load fails, everything stored so far is removed. A test stores after every single step and compares the row counts of all tables |
| The simulated factory writes its 18,683 readings with one prepared statement and a list of rows. Before, the program wrote out 19 statements with 1,000 rows each. **Building that text took about 1.2 of 1.25 s; storing took 0.1 s** | Still one piece: all or nothing. The key of the table refuses the same instant from two messages, as before. Real messages of a gateway take the same way |
| Setting a workspace back still happens in one piece, about 1 s | It already has readers, who must never see half of it. The time is 5,351 small statements, with no single cause |

| Measured on a laptop, two runs each | Before | After |
|---|---|---|
| Longest time one load of a workspace holds the writer | 0.9 s, the very first 1.6 s | 0.3 s, the very first 0.7 s |
| Longest wait of a save, four visitors opening workspaces without a pause (`write_wait.py 25 workspaces`) | 0.96 and 1.05 s | 0.42 and 0.41 s |
| Longest time the simulated factory holds the writer | 1.25 s | 0.4 s |
| Longest wait of a save when each visitor also loads the simulated factory | 1.42 s | 0.53 s. With the first repair alone: 1.47 s, **no gain** |

**What stays:** a reset holds the writer for about a second, for whoever shares the same SQLite file. PostgreSQL has no limit of one writer.

No test was changed to wait longer.

## A failed job, and a wrong guess

On commit `97eb436`, 49 of 50 jobs passed. In one of the two runs on PostgreSQL the test *an expired certificate is refused* failed: its small test server did not start within 10 seconds. The log gave no reason.

| Step | Result |
|---|---|
| Repeated on a loaded laptop | 1,422 starts, none failed, the slowest took 0.03 s |
| First guess, written on this page | The thread of the server ended at once. **This was wrong** |
| The test was changed to report where a server stands, with the same time limit | On commit `57cb29b` it happened again in one of four runs, with another certificate test. **This time the log showed the place** |
| Place | The server was still working. When a new program starts, the framework reads all 275 addresses and their conditions again |
| Measured | 0.6 s for the first start of a program on a laptop, 0.01 s without this step. Each certificate test builds a new program |
| Why the repetition missed it | It started the **same** program 1,422 times, and only the first start is slow |

**No certificate was accepted wrongly.** Both tests ended before any connection. The certificate tests now start their server without this step, which has nothing to do with encryption. The limit of 10 seconds is unchanged.

One thing is not proven: why 0.6 s became more than 10 s. The machine in CI was slow in that hour (the same tests took 1,029 s there and 979 s in the other run), and all tests run there in one process, whose memory grows. The same single run on the laptop: 1,276 tests, no failure, 14 minutes, at most 389 open files, 11 network connections and 28 threads, and **up to 2.7 GB of memory**. So files, connections and threads do not run out; a program that searches such a memory for unused objects is slow.

## A job that ran out of time

On `57cb29b` one of two jobs for Firefox and WebKit was cancelled at its limit of 40 minutes, after 306 of 324 tests and with no failure. The other needed 28 minutes for the same tests. Each browser now has a job of its own. The limit is unchanged.

## A third try behind a green tick

On commit `e74ac5c` all six runs ended green. One of them hid something: in WebKit, *the example says what it is* (P10) passed only at its **third** try. A job stays green when a later try passes, so the logs are read and not only the ticks.

| Question | Answer |
|---|---|
| What failed | The test lists errors of the page and expects none. It found four, all "… due to access control checks" |
| Where they came from | The recording shows the test opening the next page while the page before still waited for four answers. WebKit reports a request that is cut off in this way with these words |
| Proof | Provoked on purpose: one answer held back, then the page left. WebKit reports it each time, Chromium says nothing |
| A fault of the program | No. Nothing was refused and nothing was missing on the page |
| Repair | Eight test files listened for page errors in the same way. They now share one listener that leaves out this one message ([file](../../../tests/e2e/page-errors.ts)) |
| What that could hide | A real refusal between two origins, in WebKit only. Its data would be missing in every browser, and Chromium and Firefox run the same tests |

On the laptop with this repair, first try: 75 passed in Chromium. In WebKit 29 passed and **one failed**: after 14 normal seconds the browser never answered the closing of an empty helper tab, which the accessibility checker opens, until the time ran out. Repeated six times, it passed six times. Why the browser hung is **not known**; no page of the program was involved.

In the same round the job for the service failed **before any test ran**: the store of server images had reached its limit for downloads. It was started again and passed. Both attempts are kept on GitHub.

## After these repairs, on the laptop

| Check | Result |
|---|---|
| All tests on SQLite, and on PostgreSQL | 1,276 and 1,276, none failed, 70 and 3 skipped |
| Browser tests of the parts that were touched, first try | Chromium desktop 25, phone 25; WebKit 18; all passed |
| The same in Firefox | **Not evaluated here.** Firefox did not start on this laptop (180 s limit, before any page). CI runs it |

## A fault that P10 brought in

**Since the first commit of P10, the timer of P09 failed at each look.** It runs as a program of its own and did not know the new tables. All Python tests passed, because they load everything into one program. The browser tests of P09 found it. Now the filter loads every table itself, and a test starts each background program alone. That test fails without the repair.

## Other failures on the way

| Failure | What was done |
|---|---|
| Two older tests failed in the full run: only named modules may use the climate and planning engines, and P10 was not named | The use is wanted: a project can point at a saved forecast or plan, and neither ever counts as evidence. P10 was added **with an exact limit**, as P06 to P08 were. New: a test that no older module knows P10, and one that a saved plan never counts |
| Desktop round of the browser tests: 128 passed, 3 failed. Three saves took 5 to 18 s | At first only the busy laptop was blamed (load 20 to 29), because the repetition at load 7 passed 131 of 131. **CI showed the same kind of wait on one of the same tests.** The load made it worse; the long hold of the writer was there before. See [above](#the-first-explanation-was-too-easy) |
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
