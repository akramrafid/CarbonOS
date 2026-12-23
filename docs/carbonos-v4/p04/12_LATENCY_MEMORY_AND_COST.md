# 12. Speed, memory and cost

Measured on the laptop (arm64, 11 processors) with PostgreSQL and fictional documents: [measure_service.py](evidence/performance/measure_service.py), [count_queries.py](evidence/performance/count_queries.py). Results: [one reader](evidence/performance/service-1-reader.json), [two readers](evidence/performance/service-2-readers.json). A server will differ.

## Reading documents

| | One reading process | Two |
|---|---|---|
| Upload answered | 12 ms | 17 ms |
| Digital PDF, until it can be checked | 1.46 s | 1.23 s |
| Eight scans of one page, all ready | 18.1 s | 14.7 s |
| One scanned page, on average | 2.3 s | 1.8 s |
| Scan of 20 pages | 40.5 s | 44.1 s |

Times vary with what else the laptop does: an earlier run with two readers needed 10.3 s for the eight scans. A document of 20 pages is read by one process, so a second one does not help it.

The upload does not wait for the reading. The page asks for the state again and shows what the service says.

On a CI machine with four processors, inside the service image and with four readers at once, a page took 5.2 s (median) and 7.5 s (p95). Expect a small server to be two to three times slower than this laptop.

## Answers of the Copilot

| | One reader | Two readers |
|---|---|---|
| First question after a start | 1.1 s | 1.1 s |
| First question on another table | 28 ms | 28 ms |
| One person, median / p95 | 18 / 55 ms | 16 / 54 ms |
| 20 at once, median / p95 | 421 / 535 ms | 415 / 500 ms |
| While documents are being read, p95 | 53 ms | 87 ms |

The last line is the important one: while scans are being read, answers still come in less than a tenth of a second.

**One improvement by measurement.** The first question about a table took 7.4 s, because the service opened the whole PDF. The tables are now stored and compared with the PDF by a test. This also cut the peak memory of the web service from 387 MB to about 180 MB (`5eb6552`).

The optional search R2 needs 27 ms instead of 0.5 ms and PyTorch in memory. It is off.

## Database

| Request | Statements |
|---|---|
| List of documents | 4 |
| One document with findings and history | 5 |
| Copilot, value from a table | 2 |
| Copilot, change of Scope 2 | 6 |
| Copilot, documents waiting | 3 |

With five documents in the list. No statement is repeated for each document.

## Pages on a phone

Lighthouse, slow 4G and four times slower processor, median of three runs ([file](evidence/performance/lighthouse-mobile-4g.json)):

| Page | Largest content | Blocking time | Shift | Size | Score |
|---|---|---|---|---|---|
| Homepage | 1.66 s | 8 ms | 0 | 455 KB | 99 |
| Climate Atlas | 1.36 s | 68 ms | 0.011 | 901 KB | 100 |
| Workspace | 1.66 s | 8 ms | 0.003 | 502 KB | 99 |
| Ledger | 1.66 s | 8 ms | 0 | 453 KB | 99 |
| Reports | 1.66 s | 8 ms | 0 | 455 KB | 99 |
| Evidence vault | 1.66 s | 7 ms | 0 | 458 KB | 99 |
| Copilot | 1.66 s | 9 ms | 0 | 563 KB | 99 |

The speed of P03 is kept. Pages are about 35 KB heavier, the Copilot about 145 KB. The Climate Atlas blocks much less than in P03 (2,160 ms then). P04 did not work on it and the reason was not examined, so this is **not claimed as an improvement**.

## What a server needs

| Service | Memory | Limit in Compose |
|---|---|---|
| Web service | about 200 MB at most in this test | |
| Reading service | about 100 MB, and up to 420 MB for each file being read | 2 GB |
| ClamAV | More than 1 GB according to its makers; **not measured here** | |

The hosted demonstration planned in P01 had no reading service. With uploads it needs, by our estimate, at least 4 GB of memory. This raises its price, and the owner has to approve it.

## Cost

| Item | Cost in P04 |
|---|---|
| Text recognition, search, answers | None beyond the computer |
| Outside language model | None used; price NOT EVALUATED |
| Infrastructure | None bought |
