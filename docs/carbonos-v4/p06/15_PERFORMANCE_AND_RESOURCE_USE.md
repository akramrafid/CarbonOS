# 15. Speed, memory and cost

Measured on the laptop (arm64, 11 processors) with the fictional company, built from commit `6085fb6`: [measure_studio.py](evidence/performance/measure_studio.py), [measure_page.mjs](evidence/performance/measure_page.mjs). Results: [service, SQLite](evidence/performance/studio-sqlite.json), [service, PostgreSQL](evidence/performance/studio-postgresql.json), [page](evidence/performance/page.json). Other programs of the user ran at the same time, so quieter machines are faster. A server will differ; P04 measured a CI machine as two to three times slower.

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
| 1 site with 12 measures | 4,096 | 21 ms |
| 1 site with 14 measures | 16,384 | 51 ms |
| 2 sites with 12 measures | 8,192 | 76 ms |
| 3 sites with 10 measures | 3,072 | 90 ms |
| 3 sites with 14 measures | 49,152 | 456 ms |
| 4 sites with 15 measures | Refused | 2 ms |

Above the limits of size the answer is a refusal, never an approximation.

## The service

| Request | SQLite, median | p95 | PostgreSQL, median | p95 |
|---|---|---|---|---|
| First plan after a start | 98 ms | | 90 ms | |
| Open the page | 20 ms | 73 ms | 24 ms | 26 ms |
| Plan with another budget | 77 ms | 92 ms | 86 ms | 142 ms |
| Plan with another assumption | 99 ms | 214 ms | 86 ms | 123 ms |
| 4 people at once | 363 ms | 474 ms | 360 ms | 506 ms |
| 10 people at once | 1,315 ms | 1,502 ms | 962 ms | 1,335 ms |
| 20 people at once | 2,753 ms | 3,920 ms | 2,638 ms | 5,888 ms |
| What if, 21 cases | 328 ms | 424 ms | 300 ms | 314 ms |
| What if, 4 at once | 1,233 ms | 1,340 ms | 1,693 ms | 2,273 ms |
| Save a version | 372 ms | 411 ms | 546 ms | 608 ms |
| Open a version | 24 ms | 31 ms | 46 ms | 60 ms |
| List of versions | 6 ms | 9 ms | 12 ms | 23 ms |
| Check a version again | 67 ms | 68 ms | 100 ms | 143 ms |
| Export, JSON | 23 ms | 66 ms | 104 ms | 402 ms |
| Export, CSV | 18 ms | 19 ms | 75 ms | 101 ms |

One process answers 6 to 11 plans per second. With 20 people moving a slider without a pause, half of them wait longer than 2.6 to 2.8 s, a few up to 7 s; the page shows the step from the list meanwhile. One person may ask for 180 plans and 60 what-if questions a minute.

## Does the accounting wait?

| Ledger page | SQLite | PostgreSQL |
|---|---|---|
| Alone | 6 ms (p95 7 ms) | 6 ms (p95 6 ms) |
| While four people ask "what if" without a pause | 7 ms (p95 11 ms) | 8 ms (p95 14 ms) |
| While four people move budget sliders without a pause | 52 ms (p95 136 ms) | 53 ms (p95 127 ms) |

**What-if questions run in a process of their own.** They need about twenty plans each. In the web process, four busy readers had slowed the start of a demonstration from 2.7 s to between 7 and 9 s. With the own process it takes 3.2 s. A simple lock was tried first and removed: it was not better for others and doubled the waiting for the answer.

The process starts when somebody opens the Studio. Before that change the first question took 3.1 s, now 0.3 to 0.5 s. If it is killed, the service answers by itself and starts a new one; a test does this.

Plans themselves still run in the web process. If a real server gets busy, they can move to the same worker.

## Memory

| | |
|---|---|
| Web service before | 144 to 155 MB |
| After about 550 plans | 130 to 164 MB; a run before reached 202 MB |
| Worker for what-if questions | up to 104 MB |
| Kept combinations | The last 24 plans |

**When kept combinations are used again:** only if organization, base year, every assumption, library, model and solver are the same. Only budget, target and goal may differ, and they are applied anew each time. The measurement stops with an error if a changed assumption meets an old figure.

## Database

A plan needs 23 statements, a save 27, together below 1 ms in the database. New tables: two. Size of a saved version: about 110 KB, mostly the assumptions with their sources and the cases.

## Cost

No outside service, no graphics processor, no new package. The demonstration starts offline about 2 s after the build.

## A known weak point, older than P06

On a very busy computer (load above 20, four browsers, several builds) a new demonstration session sometimes failed with "database is locked": filling a new workspace holds the one write lock of SQLite for too long. The page then says so and offers "Try again". The own process for what-if questions removed most of the pressure from the Studio. The cause is in the demonstration start and SQLite, not in the plans; a real installation uses PostgreSQL. It is listed in [18](18_PHASE_P07_HANDOFF.md).

## Not measured

A real server, a real phone, many organizations with plans at the same time.
