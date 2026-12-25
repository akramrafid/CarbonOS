# 16. Speed and load

**One laptop:** Apple processor with 11 cores, macOS, PostgreSQL 16 on the same machine. Nothing here was measured on a server, over the internet or with a real gateway. No figure is transferred to larger numbers.

## Entrance under load

50 messages a second for 10 minutes, one reading in each. That is 25 times the readings of the planned pilot.

| | Result | Limit |
|---|---|---|
| Messages, stored | 30,000, all | |
| Errors | 0 | 0 |
| Middle answer | 12 ms | |
| 95 % / 99 % of the answers | 17 ms / 19 ms | 300 ms / 1 s |
| Slowest | 86 ms | |
| **Other pages during this** | **2.4 % slower** | 10 % |

### This was not reached at the first attempt

| Run | Arrangement | Other pages | |
|---|---|---|---|
| 1. Official, 10 minutes | One process for everything | 34 % slower | **Missed** |
| 2. Two trials | Both arrangements | 28 and 31 % *faster* | Method not reliable: the processor slept while the test paused |
| 3. New method, 1 minute | One process | 24 % slower | **Missed** |
| 4. New method, 1 minute | Own process for the entrance | 4 % slower | |
| 5. Official, 10 minutes | Own process for the entrance | 2.4 % slower | Met |

The new method is stricter: load and quiet alternate every half minute, and the pages are asked without a pause. The limit was not changed. The answer to the miss was the one written down before in [02](02_ARCHITECTURE_AND_DECISIONS.md): **the entrance runs as a second process of the same program.** Whoever runs only one process has to expect the 24 to 34 %. [All runs](evidence/load-all-runs.json).

## A large table

60,004,800 readings of 1,389 points in one table on PostgreSQL: 7.0 GB of data and 7.8 GB of indexes. Asked for one month of one point with a value for each minute. Limit: 95 % below 500 ms.

| | Asked | Middle | 95 % | Slowest |
|---|---|---|---|---|
| Reading the values from the table | 100 times | 131 ms | **159 ms** | 200 ms |
| Whole report: values, quality, energy | 60 times | 315 ms | **352 ms** | 371 ms |

[Numbers](evidence/speed-60-million.json), [program](../../../tests/validation/meter_speed.py). The laptop did nothing else during the measurement, and one person asked at a time.

## Opening the pages

[Numbers](evidence/page.json), [program](evidence/measure_page.mjs). New page, empty cache. Limits: first content 2.5 s, shift 0.1.

| | First content | Largest element | Figures shown | Shift |
|---|---|---|---|---|
| Desktop | 0.1 s | 0.2 s | 0.9 s | 0.005 |
| Processor four times slower | 0.2 s | 0.5 s | 1.2 s | 0.004 |
| Phone, slow processor, slow 4G: facility | 0.7 s | 0.7 s | 3.6 s | 0 |
| Phone, slow processor, slow 4G: meter | 0.7 s | **2.9 s** | 3.6 s | 0 |

The general goal of the roadmap for the largest element, 2.5 s, is missed on the slow phone in the view of one meter. **Corrected on 25 December 2026 (P09-R01):** repaired, see [P09-R01, 05](../p09-r01/05_MOBILE_PERFORMANCE.md).

## Supported so far

| | |
|---|---|
| Measured without a miss | 50 messages a second; 60 million readings in one table; a backlog of 288,000 readings from one gateway |
| Limits in the software | 1,000 readings and 256 KB for a message; 240 messages a minute for each key; 1,200 for each organization; 93 days in one view |
| Not measured | Several gateways of several organizations at the same time beyond these figures; memory of the service over days; more than one entrance process; a server |

## New visitors of the demonstration

With many old workspaces in PostgreSQL, a new visitor waited 13 s, and several at once up to 30 s before a refusal. Now 1.9 s in the same database ([18](18_SECURITY.md)). The fault is older than P09.
