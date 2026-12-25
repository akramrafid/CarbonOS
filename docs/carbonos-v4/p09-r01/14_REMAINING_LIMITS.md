# 14. What the software still cannot do

These are limits of the software. What is missing from outside stands in [15](15_EXTERNAL_DEPENDENCIES.md).

| # | Limit | Weight |
|---|---|---|
| 1 | **Unusual use is not found reliably.** In factories even the best of sixteen methods finds about half. The rule is off | High: no claim of "intelligent" detection is allowed |
| 2 | On a slow phone the first figures appear after about three seconds, because the program of the page has to arrive first | Medium |
| 3 | The report of the experimental rule takes about 1.2 s with minute values. It is asked only where a person switched the rule on | Low |
| 4 | Incidents reach nobody outside the page | High for real use; needs a decision |
| 5 | Archive files lie on the same computer. No backup, no way back into the database | High for production |
| 6 | On SQLite one writer at a time: several people who load an invented factory at the same moment wait for each other, and after 20 seconds one of them gets an error (seen with five at once; none on PostgreSQL). Access to single facilities has one lock instead of two there | Development only |
| 7 | The ledger, periods, factors and reports are not divided by facility. Limited people do not see them at all | Medium |
| 8 | No streaming; the pages ask again every minute | Low |
| 9 | No energy for each piece, no use of equipment, no comparison of factories | As in P09 |
| 10 | Load was measured on one laptop only | High for production |
| 11 | The timer covers the last seven days. If nobody runs the process for longer, older faults are found only by hand | Low |
