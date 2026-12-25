# 01. Baseline and architecture

## Baseline

| | |
|---|---|
| Starting commit | `12e895f4f24d8295079bb42d6abff41ffcdb4ea0`, the last commit of P01 (PR 11) |
| Branch | `upgrade/carbonos-v4-p02`, created from that commit |
| `main` | `f88ac45d34230e8a9a778dbf16fd83d9e63aef30`, unchanged |
| State of P01 | **BLOCKED** on owner actions. P02 does not change that. See [14](14_P02_ACCEPTANCE_REPORT.md) |
| Read before the work | P01 documents 12 and 13; the P00 audit, architecture, roadmap and risk register |

Before any change, the P01 tests of the ledger service were run again on the starting commit: 455 tests on SQLite (6 skipped) and 455 on PostgreSQL (2 skipped), all passed. That matches the P01 report.

## Defects P02 had to close

| Defect from P00 | State on the starting commit | Now |
|---|---|---|
| **H-02** A shared factor counted as a separate error on every line | Reproduced: twelve bills with one 10 % factor gave 2.9 % | Closed, [02](02_UNCERTAINTY_ENGINE_REPORT.md) |
| **H-05** Own generation and exports missing from the energy balance | Reproduced: 100 MWh reported, 140 expected | Closed, [03](03_INDUSTRIAL_ENERGY_BALANCE_REPORT.md) |
| **M-01** Several small changes never trigger a new base year | Reproduced: four changes of 4 % | Closed, [04](04_BASE_YEAR_AND_OWNERSHIP_REPORT.md) |
| **M-02** Unknown uncertainty of a scope dropped without a word | Reproduced | Closed, [02](02_UNCERTAINTY_ENGINE_REPORT.md) |
| **M-03** Scope 3 ignores the equity share | Confirmed | Closed, [05](05_SCOPE3_ACCOUNTING_REPORT.md) |
| **M-04** One administrator types in a base-year change | Confirmed | Closed, [04](04_BASE_YEAR_AND_OWNERSHIP_REPORT.md) |
| **M-06** A factor cannot be retired; no rate limits on the ledger | Confirmed | Closed, [06](06_FACTOR_GOVERNANCE_REPORT.md). Limits cover the two costly operations: calculation and impact assessment |

## Architecture now

```
Web app            shows what the service returns; calculates nothing
   |
ledger_router.py   who may do what; request limits
   |
ledger.py                 records, calculation runs, lock, reports
factor_service.py         life of an emission factor
base_year_service.py      base-year policy, changes, restatements
   |                      each write waits for its turn within the organisation
accounting.py  uncertainty.py  energy.py  base_year.py  scope3.py  replay.py
   |                      calculation only: no database, no network, no randomness
PostgreSQL                row-level security, append-only triggers, chain of checksums
```

The six calculation files read nothing from outside. They can be tested, and tested for weak tests, without a database.

## What changed in size

`git diff --stat 12e895f..HEAD` lists every file. New code is in the six files above, two migrations (`0016`, `0017`), two service files, `tenancy.py`, and five sections of the workspace. `accounting.py` became shorter, because energy, base year and Scope 3 moved to files of their own.

## Defects found during P02

These were not known before. All are fixed.

| Found by | Defect | Fix |
|---|---|---|
| API tests under the restricted database role | A customer's bill estimate stored a synthetic grid factor that **every** customer could see | `0831baa` |
| The same | The check that two operators are two people read the memberships of other organisations | `0831baa` |
| Concurrency tests | Two people could decide, lock or correct the same item at the same moment | `0831baa` |
| The second, separate calculation of the demonstration | The nameplate charge of a cooling unit counted as two errors although it is one register entry read twice: 4.24 % instead of 4.23 % | `57d6cff` |
| Hand-calculated test of all messages | Electricity marked with a generator counted as that generator's fuel, which could hide the notice "fuel record missing" | `c14b8e2` |
| Governance tests | A draft that a newer version already replaces could still be approved | `0e6e791` |
