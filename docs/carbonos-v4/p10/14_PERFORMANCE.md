# 14. Speed and size

Measured on one laptop that other work also used. **No number here was measured on a public server.** Files: [service](evidence/service-speed.json), [pages](evidence/page-speed.json), [older pages](evidence/older-pages.json).

## Service

PostgreSQL with row-level security, whole requests, one person at a time. [Program](../../../tests/validation/carbon_speed.py): 1,000 projects, one with 500 pieces of accepted evidence, one block with 10,000 entries.

| # | Request | Middle | 95 % below | Limit |
|---|---|---|---|---|
| P1 | List of 1,000 projects | 18 ms | 25 ms | 300 ms |
| P1 | Search in 1,000 projects | 16 ms | 16 ms | 300 ms |
| P2 | Project with 500 pieces of evidence | 207 ms | 261 ms | 500 ms |
| P3 | One entry beside 10,000 | 53 ms | 98 ms | 250 ms |
| P4 | Project file: freeze it | 394 ms | 446 ms | 3 s |
| P4 | Project file: export it | 51 ms | 98 ms | 3 s |

No limit was set beforehand for the following, so they are only reported:

| What | Value |
|---|---|
| 40 reviews of one project, ten at a time | All done after 0.34 s; 95 % below 108 ms |
| Most memory used by the program with service and test | 232 MB |
| Room in the database for one record, with indexes | 2.4 kB. One event 1.0 kB, one entry 0.6 kB |

Nothing is ever deleted, so the tables only grow. 10,000 entries take about 6 MB.

## Pages on a slow phone

390 × 844 points, processor four times slower, 150 ms delay, 200 kB/s down, empty cache. Nine openings of each view, none left out. [Program](evidence/page_speed.mjs).

| View | Largest element, middle | Worst | **Figures readable**, middle | Worst | Shift |
|---|---|---|---|---|---|
| Projects | 0.68 s | 0.69 s | 3.09 s | 3.12 s | 0 |
| One project | 0.68 s | 0.69 s | 3.53 s | 3.55 s | 0 |
| Units | 0.69 s | 0.73 s | 3.60 s | 3.67 s | 0 |
| Double counting | 0.68 s | 0.70 s | 3.51 s | 3.55 s | 0 |
| Methodologies | 0.70 s | 1.03 s | 3.63 s | **4.17 s** | 0 |
| **Limit** | 2.5 s | 2.5 s | 4.0 s | 4.0 s | 0.1 |

**Do not read the first column alone.** The largest element is a sentence that explains the page. It is there after 0.7 s, but **the figures come three seconds later**, when code, sign-in and data have arrived. The third column is what a person waits for.

**One of 45 openings took longer than 4.0 s.** Another program started its own browser on the laptop during it. The opening stays in the table.

### The first measurement missed the limit

The largest element first appeared after **2.74 to 2.83 s**. The note at the top was drawn once by the outline and again by the loaded page, and a browser counts the second drawing. Now it is one element from the start. This changes when the note appears, and not when the figures do.

## Older pages (P7)

Main and P10 ran side by side, and seven openings each took turns. [Program](evidence/older_pages.mjs).

| Page | Page complete: main | P10 | Change | Largest element: main | P10 |
|---|---|---|---|---|---|
| Command Center | 3.83 s | 3.82 s | −0.3 % | 0.67 s | 0.67 s |
| Carbon Ledger | 3.69 s | 3.68 s | −0.1 % | 0.65 s | 0.64 s |
| Evidence Vault | 3.57 s | 3.58 s | +0.3 % | 0.63 s | 0.63 s |
| Compliance | 3.70 s | 3.68 s | −0.7 % | **2.79 s** | 0.63 s |
| Climate | 3.67 s | 3.67 s | 0 % | 0.63 s | 0.63 s |
| Decarbonization | 4.98 s | 4.98 s | 0 % | **2.75 s** | 0.63 s |
| Earth Observatory | 5.47 s | 5.48 s | +0.3 % | 0.64 s | 0.64 s |
| Industrial Monitoring | 3.66 s | 3.69 s | +0.9 % | 0.63 s | 0.63 s |

- No page became more than 0.9 % slower. The limit is 10 %.
- **Compliance and Decarbonization missed the limit of 2.5 s on `main`.** They had the same double note, and got the same repair. Their figures do not come sooner.
- Decarbonization and the Observatory need about 5 s until they are complete. That was so before P10 and is not repaired.

## Not measured

A real phone, a public server, many people at the same time, and months of use.
