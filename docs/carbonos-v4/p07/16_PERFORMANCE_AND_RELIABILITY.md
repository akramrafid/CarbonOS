# 16. Speed, memory and reliability

Measured on the laptop (arm64, 11 processors) with the fictional company, commit `ae20de9`: [measure_compliance.py](evidence/performance/measure_compliance.py), [measure_page.mjs](evidence/performance/measure_page.mjs). Results: [SQLite](evidence/performance/compliance-sqlite.json), [PostgreSQL](evidence/performance/compliance-postgresql.json), [page](evidence/performance/page.json). Other programs ran at the same time (load 6). A CI machine was two to three times slower in P04. After this commit only the entry for GRI 305-6 and 305-7 was added.

## What a person feels

| Action | Laptop | Processor slowed down 4 times |
|---|---|---|
| Open another view, first time | 106 ms, slowest 123 ms | 127 ms, slowest 839 ms |
| Open it again | 36 ms | 71 ms |
| Phone, slow 4G, slow processor: until the data are shown | **3.0 s** | The ledger page: 3.0 s |

Largest element on this phone (LCP): **2.6 s**. That is slightly above the 2.5 s that count as good. On the ledger page a small text counts as the largest element, hence 0.7 s; both pages show their data after the same time. Nothing jumps while loading (layout shift 0). The page uses 11 MB of script memory.

## The service

| Request | SQLite, median | p95 | PostgreSQL, median | p95 | Size |
|---|---|---|---|---|---|
| Overview of all frameworks | 16 ms | 17 ms | 18 ms | 20 ms | 40 KB |
| One framework with all requirements | 15 ms | 16 ms | 17 ms | 61 ms | 16 KB |
| Sources | 3 ms | 4 ms | 4 ms | 4 ms | 20 KB |
| Supplier network | 2 ms | 4 ms | 3 ms | 4 ms | 2 KB |
| Requests, with 41 of them | 6 ms | 7 ms | 8 ms | 14 ms | |
| Send a request | 4 ms | 6 ms | 5 ms | 6 ms | |
| Scope 3 data, with 41 answers | 15 ms | 16 ms | 22 ms | 26 ms | |
| CBAM calculation | 3 ms | 3 ms | 3 ms | 3 ms | |
| Footprint, with reading the ledger | 10 ms | 12 ms | 12 ms | 13 ms | |
| Save a package | 38 ms | 41 ms | 42 ms | 43 ms | |
| Export JSON / CSV | 4 / 4 ms | 5 / 5 ms | 5 / 4 ms | 5 / 5 ms | 18 / 7 KB |

| Several at once | SQLite, median | PostgreSQL, median |
|---|---|---|
| 40 supplier answers, 8 at a time | 13 ms, slowest tenth up to 141 ms; 247 a second | 29 ms, p95 47 ms; 254 a second |
| Overview, 4 people | 72 ms | 55 ms |
| Overview, 10 people | 426 ms | 140 ms |
| Overview, 20 people | 857 ms, p95 1,560 ms | 279 ms, p95 389 ms |

Memory of the service: 155 MB before, 181 MB after everything above (PostgreSQL 162 and 176 MB).

## The calculation alone

| | Median |
|---|---|
| CBAM, 30 processes with 60 goods each (1,800 goods, the largest input the service accepts) | 13 ms |
| Footprint with 60 steps | 0.1 ms |
| Checks of 200 supplier lines | 1.3 ms |

## Database

| Request | Statements | Together on PostgreSQL | Slowest one |
|---|---|---|---|
| Overview | 28 | 8.7 ms | 0.8 ms |
| One framework | 27 | 5.8 ms | 0.6 ms |
| Scope 3 data | 8 | 2.2 ms | 0.4 ms |
| Network, requests, history, sources | 4 to 6 | 0.8 to 1.4 ms | 0.4 ms |

The overview reads the ledger once for all frameworks, not once for each requirement.

## Reliability

| Situation | Result |
|---|---|
| The same answer sent eight times at the same moment | One version, eight equal replies |
| Two reviewers decide at the same moment | One decision, one conflict |
| Two people save the same record | One version, one notice to load the newer one |
| The network is gone | Message with "Try again" |
| Many requests by one person | 30 changes a minute between organizations, then a wait |

## SQLite has one writer

With six browsers creating companies and demonstrations at once on the laptop, some writes waited 20 s and then failed with "database is locked". This limit is known since P06 and was **not removed**. P07 did not make it worse: filling a demonstration workspace takes 0.83 to 0.85 s, in P06 0.83 s, although the supplier is new. A real installation needs PostgreSQL.

## Limits

- One service process, one machine. No test with thousands of suppliers or years of history.
- No measurement on a real server or real phone.
