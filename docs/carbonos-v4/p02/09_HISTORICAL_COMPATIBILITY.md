# 09. Older reports

**No locked report changed.** Not a byte, not a checksum, not a figure.

## Proof

| What | How it was checked |
|---|---|
| A database written by the P01 code, with real 1.3 and 1.4 reports in the old schema | Kept as a test file, `ledger_schema_0015.sql.gz`. Synthetic content only |
| Upgrade | All stored values, over 1,000 rows, are the same before and after |
| Going back to `0015`, then forward again | The same values |
| Checksums of locked reports and audit chains | Valid after the upgrade |
| Databases | SQLite and PostgreSQL |

Tests: `test_esg_p02_migration`.

## Reports can be recalculated

A locked report is recalculated from its own lines, by the rules of its own version. No factor, ownership entry or present-day rule is read. Code: [`replay.py`](../../../inference/esg_rag/replay.py).

| Report | Locked by | Figures recalculated | Result |
|---|---|---|---|
| Methodology 1.3 | `f88ac45` | 7 | All the same |
| Methodology 1.4 | `12e895f` | 13 | All the same |
| Methodology 1.5 | `c14b8e2` | 31 | All the same |

The three files are in `tests/fixtures/esg/`. Their checksums are written in the test, so nobody can replace them unnoticed. In the workspace, "verify" does the same for each locked report.

## What changed in the method

| | 1.4 | 1.5 |
|---|---|---|
| Scope 1 and Scope 2 totals | – | **Calculated the same way** |
| ± of a total | Every line independent | Lines that share a source are wrong together |
| Unknown ± | Left out of the combination | Makes the total unknown |
| Energy balance | Without own generation and exports | Complete |
| Scope 3 | Added up beside the report | Part of the calculation, with shares and categories |
| Base year | One policy, one person | Versions, two people |
| Joint financial control | 0 or 100 % | The share the group consolidates |

An old report keeps its narrow ± range, because that is what was approved. The workspace shows the methodology version beside it.

## Rules for later phases

1. Never regenerate the three files.
2. A change of a figure needs a new methodology version, and a new frozen report before the change.
3. Do not edit migrations `0016` and `0017`. Add a new one.
