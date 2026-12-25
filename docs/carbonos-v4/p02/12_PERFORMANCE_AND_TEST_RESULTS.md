# 12. Performance

One laptop, production build, local service. **These are not measurements of a hosted system or a real phone.** P01 (`12e895f`) and P02 were measured one after the other on the same machine. Other programs were running on it, so differences below about 20 % mean little.

## Load: 20 people read one workspace

30 seconds each, SQLite, no errors in either version. The time within which 95 % of the reads finished:

| Read | P01 | P02 |
|---|---|---|
| All reads | 157 ms | **119 ms** |
| **Month-by-month coverage** | 362 ms | **175 ms** |
| Calculation | 160 ms | 215 ms |
| 200 records | 202 ms | 321 ms |
| Limit from P01 | 500 ms | 500 ms |

**The coverage read was close to its limit in P01 (482 ms in the P01 report).** It loaded every field of every record to count months. It now loads the six fields it needs.

The list of 200 records uses the same code in both versions. In two earlier rounds it took the same time (295 and 356 ms in P02, 303 and 359 ms in P01), so the difference here is noise.

Those two rounds, on a busy machine, gave 277 and 283 ms for coverage in P02 against 346 and 418 ms in P01.

Script: [`load.py`](../p01/evidence/performance/load.py). Result: [`load-20-people.txt`](evidence/performance/load-20-people.txt).

## One period with 10,000 records

PostgreSQL 16, median:

| Step | P01 | P02 |
|---|---|---|
| Calculate | 2.4 s | 2.6 to 3.2 s |
| Read the calculation | 1.0 s | **0.5 s** |
| Coverage | 0.30 s | **0.015 s** |
| Lock | 0.9 s | 1.1 to 1.4 s |

Calculating and locking take longer because P02 does more: error sources for every line, the energy balance, Scope 3 and the base year. The first version of P02 needed 4.3 s; storing the lines in one step brought it down (`f01de3f`). No check was removed for speed.

Script: [`large_period.py`](evidence/performance/large_period.py). Result: [`large-period.txt`](evidence/performance/large-period.txt).

## Pages on a slow phone

Lighthouse, mobile profile, one run for each page: [`lighthouse-mobile-4g.json`](evidence/performance/lighthouse-mobile-4g.json).

| Pages | Largest text, P01 | Largest text, P02 | Target 2.5 s |
|---|---|---|---|
| Home, pilot page | 1.4 to 1.7 s | 1.4 to 1.7 s | Met |
| Overview, evidence, copilot, organisation, team, audit, settings | 1.2 to 1.5 s | 1.5 s | Met |
| Periods, ledger, factors, compliance, metrics, supply chain | 4.2 to 4.4 s | 4.1 to 4.5 s | **Missed, as in P01** |

Layout shift: at most 0.042. Accessibility score: 100 on all 15 pages.

The six slow sections draw their text only after all their data has arrived. That is part of the P03 loading design.

## Other

| | P01 | P02 |
|---|---|---|
| New demonstration session | 0.75 s | 0.95 s |
| First figure on a slow mobile network, limit 8 s | 5.0 s | 5.1 to 6.1 s |

With five browser tests at once on this laptop, the slow-network test took 18 to 19 s and failed. Alone it passes each time, and it passes in CI.

Test counts and results: [13](13_FULL_REGRESSION_AND_CI.md).
