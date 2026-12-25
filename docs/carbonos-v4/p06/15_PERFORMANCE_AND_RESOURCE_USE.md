# 15. Speed, memory and cost

Measured on the laptop (arm64, 11 processors) with the fictional company, service from commit `fc82b18`, page from commit `6085fb6`: [measure_studio.py](evidence/performance/measure_studio.py), [measure_page.mjs](evidence/performance/measure_page.mjs). Results: [service, SQLite](evidence/performance/studio-sqlite.json), [service, PostgreSQL](evidence/performance/studio-postgresql.json), [page](evidence/performance/page.json). Other programs of the user ran at the same time, so quieter machines are faster. A first run on SQLite was thrown away: the computer was so busy (load 11) that even the unchanged calculation took three times as long. A server will differ; P04 measured a CI machine as two to three times slower.

## What a person feels

| Action | Laptop | Processor slowed down 4 times |
|---|---|---|
| Move the budget slider, until the new step is drawn | **17 ms** | 41 ms |
| Until the full answer stands | **296 ms** | 344 ms |
| Other view | 48 ms | 153 ms |
| Phone with slow 4G and slow processor, until the plan is shown | 4.0 s | The ledger page: 3.0 s |

The page waits 150 ms after the last movement before it asks for the full answer; that is part of the 296 ms. Nothing jumps while the plan loads (layout shift 0).

## The calculation alone

| Plan | Combinations | Time |
|---|---|---|
| 1 site with 6 measures | 64 | 7 ms |
| 1 site with 12 measures | 4,096 | 19 ms |
| 1 site with 14 measures | 16,384 | 50 ms |
| 2 sites with 12 measures | 8,192 | 71 ms |
| 3 sites with 10 measures | 3,072 | 88 ms |
| 3 sites with 14 measures | 49,152 | 440 ms |
| 4 sites with 15 measures | Refused | 2 ms |

Above the limits of size the answer is a refusal, never an approximation.

## The service

| Request | SQLite, median | p95 | PostgreSQL, median | p95 |
|---|---|---|---|---|
| First plan after a start | 85 ms | | 95 ms | |
| Open the page | 20 ms | 68 ms | 24 ms | 36 ms |
| Plan with another budget | 71 ms | 75 ms | 75 ms | 111 ms |
| Plan with another assumption | 83 ms | 85 ms | 86 ms | 108 ms |
| 4 people at once | 414 ms | 802 ms | 335 ms | 418 ms |
| 10 people at once | 1,355 ms | 1,964 ms | 1,095 ms | 1,315 ms |
| 20 people at once | 2,716 ms | 3,172 ms | 2,709 ms | 3,387 ms |
| What if, 21 cases | 294 ms | 318 ms | 293 ms | 313 ms |
| What if, the same plan again | 16 ms | 18 ms | 21 ms | 62 ms |
| What if, 4 at once | 1,202 ms | 29,469 ms ¹ | 1,108 ms | 1,144 ms |
| Save a version after the page showed its cases | 108 ms | 560 ms | 91 ms | 379 ms |
| Save a version whose cases nobody asked for | 446 ms | 478 ms | 364 ms | 386 ms |
| Open a version | 27 ms | 52 ms | 28 ms | 38 ms |
| List of versions | 12 ms | 23 ms | 12 ms | 58 ms |
| Check a version again | 71 ms | 117 ms | 68 ms | 104 ms |
| Export, JSON | 23 ms | 50 ms | 27 ms | 49 ms |
| Export, CSV | 18 ms | 20 ms | 22 ms | 23 ms |

¹ The whole computer stood still for 29 s in this round: from 14:48:12 to 14:48:41 macOS itself logged a few dozen events a second instead of thousands. The situation was then repeated with 647 questions on three services: the slowest took 2.8 s. The figure stays here because the file contains it.

One process answers 7 to 12 plans per second. With 20 people moving a slider without a pause, half of them wait longer than 2.7 s, the slowest 3.6 s; the page shows the step from the list meanwhile. One person may ask for 180 plans and 60 what-if questions a minute.

## Does the accounting wait?

| Ledger page | SQLite | PostgreSQL |
|---|---|---|
| Alone | 5 ms (p95 5 ms) | 6 ms (p95 11 ms) |
| While four people ask "what if" without a pause | 5 ms (p95 5 ms) | 6 ms (p95 9 ms) |
| While four people move budget sliders without a pause | 50 ms (p95 102 ms) | 45 ms (p95 122 ms) |

**What-if questions run in a process of their own.** They need about twenty plans each. In the web process, four busy readers had slowed the start of a demonstration from 2.7 s to between 7 and 9 s. With the own process it takes 3.2 s. A simple lock was tried first and removed: it was not better for others and doubled the waiting for the answer.

The process starts when somebody opens the Studio. Before that change the first question took 3.1 s, now 0.3 to 0.5 s. If it is killed, the service answers by itself and starts a new one; a test does this.

**The page and a saved version share one calculation.** A version stores its 21 cases. Before `fc82b18` the service worked them out again while saving, behind every question that was already waiting: 0.7 s on a quiet laptop, 2.4 s behind five questions, and up to 6.6 s on a CI machine, where a browser test noticed it. Now an answer, also one still being worked out, is shared if organization, base year, **every** input including budget, target and goal, library, model and solver are the same. The last 24 are kept in memory. A calculation that failed is not kept. A test changes each of these parts except the library and the base year and expects a new calculation.

Plans themselves still run in the web process. If a real server gets busy, they can move to the same worker.

## Memory

| | |
|---|---|
| Web service before | 144 to 156 MB |
| After about 550 plans | 130 to 182 MB; one earlier run reached 202 MB |
| Worker for what-if questions | up to 104 MB |
| Kept combinations, kept what-if answers | The last 24 of each |

**When kept combinations of plans are used again:** only if organization, base year, every assumption, library, model and solver are the same. Only budget, target and goal may differ, and they are applied anew each time. The measurement stops with an error if a changed assumption meets an old figure.

## Database

A plan needs 23 statements, a save 27, together below 1 ms in the database. New tables: two. Size of a saved version: about 110 KB, mostly the assumptions with their sources and the cases.

## Cost

No outside service, no graphics processor, no new package. The demonstration starts offline about 2 s after the build.

## A known weak point, older than P06

On a very busy computer (load above 20, four browsers, several builds) a new demonstration session sometimes failed with "database is locked": filling a new workspace holds the one write lock of SQLite for too long. On a quiet laptop a save that meets it takes 0.7 to 0.8 s instead of 0.1 s. The page then says so and offers "Try again". The own process for what-if questions removed most of the pressure from the Studio. The cause is in the demonstration start and SQLite, not in the plans; a real installation uses PostgreSQL. It is listed in [18](18_PHASE_P07_HANDOFF.md).

## Not measured

A real server, a real phone, many organizations with plans at the same time.
