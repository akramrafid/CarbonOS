# 18. Hand-over to P07

**P07 has not been started.**

## What P07 can build on

| Need | Use |
|---|---|
| The base year of a plan | `decarb_service.baseline()`. It gives the reasons if there is none |
| A plan from assumptions | `decarb_plan.run(baseline, inputs)`. No database, no clock; the same input gives the same bytes |
| Cases | `decarb_plan.sensitivity()` |
| A stored plan | `/api/esg/decarbonization/scenarios/{id}`; `/verify` works it out again |
| A new measure | An entry in `decarb_measures.json` with source, inputs and limits; its term in `decarb_model._year`; **the same in the second program**; words in both languages |
| Charts | `TimeChart`, `ColumnChart` |

## Rules to keep

1. The rules of the [P05 hand-over](../p05/16_PHASE_P06_HANDOFF.md) stay in force. The two files of P05 with fixed hashes are unchanged.
2. Record, forecast and scenario stay three things, with three looks and three kinds of words.
3. A scenario never becomes a result. A measured saving needs its own table, its own method and an outside check.
4. No price, tariff or typical saving in the library.
5. A new kind of measure without a place in the balance is refused, not treated as independent.
6. A plan that is too large is refused, not approximated.
7. Every change of model, library or solver gets a new version name. Old plans keep their figures.
8. Run [decarb_compare.py](../../../tests/validation/decarb_compare.py) with random plans and planted errors after every change of the calculation.
9. New tables: `tenancy.OWNED`, a policy in a new migration, an entry in the sweep, and the test helper of `test_esg_p01_ledger.py` if append-only.
10. Long calculations run in the separate process, so that the accounting does not wait.

## Ready for P07 when

| # | Criterion | State | Who |
|---|---|---|---|
| 1 | P06 pull request green on its last commit | See the pull request | |
| 2 | The owner has decided on the verdict of P06 | Open | Owner |
| 3 | Exposed keys of P01 replaced | Open | Account holders |
| 4 | Decision: may work continue while P01 is blocked? | Open | Owner |

Not needed to start, but without them P07 inherits the limits of P06:

| # | Input | Who |
|---|---|---|
| 5 | A site survey of one real factory, with consent | Owner, pilot factory |
| 6 | Offers from suppliers, tariffs, lifetimes, with dates | Owner, pilot factory |
| 7 | An outside engineer who checks library, model and one plan | Owner |
| 8 | An approved grid factor (B-05) | Owner, two reviewers |
| 9 | Somebody who knows IPMVP and has the full text | Owner |

## Work left on purpose

| Item | Why |
|---|---|
| The solver chooses the year of each measure | Multiplies the combinations. Today a person sets the year, or enters variants |
| Battery, kiln heat, electric process heat | Need loads by the hour or temperatures |
| Tax, loans, subsidies, standstill as cost | Need local rules and data |
| Probabilities | Need data on how costs and savings really spread |
| Scope 3 and the making of equipment | Not in the base year by month and plant |
| A finer permission for confidential offers | Needs a decision on who may see what |
| Measured savings after a pilot | Needs a pilot |
| The first sign-in to the demonstration under heavy load (SQLite) | [15](15_PERFORMANCE_AND_RESOURCE_USE.md): an honest message with "Try again"; PostgreSQL is not affected in the same way |
