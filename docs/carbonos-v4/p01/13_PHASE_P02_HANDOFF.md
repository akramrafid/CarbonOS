# 13. Hand-over to P02

**P02 has not been started.** This page says what it needs.

## Can P02 start?

The code is ready for it. The P01 gate is not passed yet; see [12](12_P01_ACCEPTANCE_REPORT.md). The owner decides whether P02 may start while the outside actions are still open. None of them blocks the P02 code.

## Scope of P02, from the P00 roadmap

| Item | Start here |
|---|---|
| H-02: shared factors and correlated uncertainty | `accounting.py`, `combine_sum` and the uncertainty summary. Then remove the text `uncertaintyNote` from the web app |
| H-05: on-site generation and exports in the energy balance | `energy_consumption_summary` |
| M-01: several small structural changes together | `evaluate_base_year_recalculation` |
| M-02: unknown uncertainty of one scope | `combine_scope123_uncertainty` |
| M-03: equity share for Scope 3 | `calculate_scope3` |
| M-04: base-year trigger from recorded events | `ledger.py` |
| M-06: retire a factor; rate limits on ledger routes | `ledger_router.py`, `ratelimit.py` |
| Row-level security in PostgreSQL | New migration |
| Separate database role for migrations | Deployment and migration |

### Left for other phases

| Item | Phase |
|---|---|
| Six workspace sections draw their text only after all data has arrived (4.2 to 4.4 s on a slow phone profile) | P03 |
| The coverage read is close to its limit with 20 people (482 ms of 500 ms) | P02 or P11 |
| The first Copilot question uses about 4 GB on a Mac | P04 |

## Rules that P02 must keep

1. A change to a calculation means a new methodology version. Locked reports keep their old version and figures.
2. `tests/fixtures/esg/locked_snapshot_v1_3.json` must stay readable, with the same hash. Add a snapshot locked under 1.4 before you change the method.
3. H-02 changes the ± ranges on the demonstration. `independent_totals.py` has no uncertainty yet. Add it there first, from a worked example by hand.
4. Pure accounting tests go in files without a database, and are listed in `tests/mutation/pyproject.toml`. Otherwise they do not count in the mutation score.
5. A new route needs an entry in `tests/test_esg_cross_tenant_sweep.py` if it takes an id.
6. New public wording must pass `npm run check:claims`, and its status comes from `inference/capabilities.json`.

## Needed from people

| Need | For |
|---|---|
| An approved Bangladesh grid factor with its document (B-05) | Real reports. The code can be finished without it |
| A second person for the expected totals | Closes a P01 limit; also checks the P02 uncertainty |
| A decision about the branch of PR 2 | See [01](01_BASELINE_AND_BRANCH_RECONCILIATION.md) |

## Known traps

- SQLite has one writer. Long writes in a request make every other writer wait.
- `npm run build` writes to `.next`; browser tests build to `.next-e2e`. They can run side by side.
- `src/views` allows at most 400 lines in a file. `ReportsPanel.jsx` is at 399. Split it before adding to it.
- mutmut needs Linux; run it in CI.
