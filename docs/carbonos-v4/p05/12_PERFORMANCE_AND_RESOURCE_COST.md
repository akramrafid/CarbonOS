# 12. Speed, memory and cost

Measured on the laptop (arm64, 11 processors) with PostgreSQL and the fictional company: [measure_climate.py](evidence/performance/measure_climate.py), [measure_page.mjs](evidence/performance/measure_page.mjs). Results: [service](evidence/performance/climate.json), [page](evidence/performance/page.json), [phone](evidence/performance/lighthouse-mobile-4g.json). A server will differ; P04 measured a CI machine as two to three times slower.

## No separate service

A forecast is arithmetic on a few dozen numbers. It runs inside the web service at each request. There is no training, no model file, no worker and no graphics processor.

| Work of the engine alone | 24 months | 48 months | 120 months |
|---|---|---|---|
| Forecast with its past tests and range | 0.4 ms | 1.5 ms | 4.0 ms |
| Statistical rules | 0.6 ms | 1.5 ms | 4.4 ms |

## The service

| Request | Median | p95 |
|---|---|---|
| First forecast after a start | 21 ms | |
| Forecast, one person | 18 ms | 19 ms |
| Forecast, 4 at once | 54 ms | 95 ms |
| 10 at once | 138 ms | 187 ms |
| 20 at once | 318 ms | 344 ms |
| Check of all records | 24–66 ms | |
| Save a forecast | 22 ms | |
| List of flags | 4 ms | 5 ms |
| Review page | 22 ms | 23 ms |

One process answers about 65 to 70 forecasts per second. One person may ask for 60 calculations a minute.

**Does the accounting wait?** A page of the ledger takes 6 ms alone and 36 ms (p95 77 ms) while four people ask for forecasts without a pause. It gets slower and stays below a tenth of a second. The two are separate modules in the same process. If a real server ever gets busy, forecasts can move to a second process without a change of the code.

| Resource | Value |
|---|---|
| Memory of the web service | 152 MB before, 172 MB after more than 1,000 forecasts |
| Start of the web service | 1.3 s |
| Processor time for the whole measurement | 17 s |
| Files of the engine, its registry and its interface to the web | 90 KB |
| One answer | 6 KB |

## Database

| Request | Statements |
|---|---|
| Forecast, one plant | 20 |
| Forecast, whole organization | 18 |
| Check of the records | 24 |
| List of flags | 5 |
| Review page | 4 |

12 of the 18 statements check that the calculation of the open reporting period still fits its records. Each further open period adds about as many; a locked one adds one. The number does not grow with the records.

## Pages on a phone

Lighthouse, slow 4G and four times slower processor, median of three runs:

| Page | Largest content | Blocking time | Shift | Size | Score |
|---|---|---|---|---|---|
| Homepage | 1.66 s | 7 ms | 0 | 428 KB | 99 |
| Workspace | 1.66 s | 9 ms | 0.003 | 475 KB | 99 |
| **Climate Intelligence** | **1.66 s** | 9 ms | 0 | 447 KB | 99 |
| Evidence vault | 1.66 s | 8 ms | 0 | 470 KB | 99 |

**One improvement by measurement.** The new section needed 4.06 s at first and scored 86. Its largest text, the note that forecasts are experimental, came only after the data. It now comes with the page (`b254ed8`). The figure itself appears after **3.0 s** on such a phone, the same as the first record of the ledger.

The speed of P03 and P04 is kept.

## Reaction of the page

| Action | Laptop | Processor four times slower |
|---|---|---|
| Arrow key in the chart, until drawn | 16 ms | 16 ms |
| Other distance chosen, until the new estimate is shown | 86 ms | 160 ms |

16 ms is one picture of the screen, the shortest time that can be measured this way.

## An older fault, found under load

The first upload into the older search index after a start loads a language model. This took about 30 s in the full browser suite. During that time the service held the only write lock of SQLite and answered nobody. One picture of a bill failed with an error after 32 s. The fault is older than P05 and also threatened the offline demonstration.

The model now loads before the first write and in a worker thread (`84a334a`). A test fails if either half is undone.

**Still true:** SQLite has one writer at a time. With four browsers creating demonstration companies at once, a check once took 6 s instead of 24 ms. One presenter does not notice this. A service for several people needs PostgreSQL.

## Cost

| Item | Cost in P05 |
|---|---|
| Forecasts, rules, review | None beyond the computer |
| Study of the methods | About seven minutes on the laptop for all runs |
| Cloud, graphics processor, outside service | None used, none needed |
