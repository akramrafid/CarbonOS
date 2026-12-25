# 16. Hand-over to P06

**P06 has not been started.**

## What P06 can build on

| Need | Use |
|---|---|
| Monthly history of consumption or emissions | `climate_series.build()`. It gives the reasons if there is none |
| An estimate of the coming months | `climate_service.compute()`. Take the range with it, never the middle alone |
| "What if nothing changes?" | The forecast is that, for at most twelve months. **It is not a path to 2030** |
| Unusual months to exclude or explain | `esg_climate_alert` |
| A chart with record, estimate and range | `TimeChart` |
| A new method with its proof | [08](08_MODEL_GOVERNANCE_AND_REGISTRY.md), "Changing a method" |

## Rules to keep

1. The rules of the [P04 hand-over](../p04/16_PHASE_P05_HANDOFF.md) stay in force.
2. A forecast, a scenario and a record are three different things. Each needs its own look and its own words.
3. Nothing that is estimated enters the ledger or a report.
4. Do not change `climate_forecast.py` or `climate_anomalies.py`. Their hashes tie them to the evaluation, and the service refuses to forecast with another version of the engine.
5. **Both confirmation halves are used up.** A new method needs new data. The best new data are real bills from Bangladesh.
6. Uncertainties of different kinds are not combined without a rule that can be defended.
7. A saving must not be calculated from the difference between a forecast and a record. The forecast misses by several percent without any measure.
8. New tables: `tenancy.OWNED`, a policy in a new migration, an entry in the sweep. An append-only table: also in the test helper of `test_esg_p01_ledger.py`.
9. New refusals need words in both languages; a test checks it.

## Ready for P06 when

| # | Criterion | State | Who |
|---|---|---|---|
| 1 | P05 pull request green on its last commit | See [14](14_FULL_REGRESSION_AND_CI_EVIDENCE.md) | |
| 2 | The owner has decided on the verdict of P05 | Open | Owner |
| 3 | Exposed keys of P01 replaced | Open | Account holders |
| 4 | Decision: may work continue while P01 is blocked? | Open | Owner |

Not needed to start, but without them P06 inherits the limits of P05:

| # | Input | Who |
|---|---|---|
| 5 | 24 to 48 months of approved bills from several factories in Bangladesh, with consent | Owner, pilot factories |
| 6 | A person outside the project who runs the frozen evaluation on them | Owner |
| 7 | Known events in these months (closures, new machines, gas rationing, wrong bills), to test the flags | Factories |
| 8 | An approved grid factor (B-05) | Owner, two reviewers |
| 9 | For any plan of measures: costs, lifetimes and savings with sources | Owner, engineers |

## Work left on purpose

| Item | Why |
|---|---|
| Eid, load shedding, gas rationing | Need local data. A correction without data would be a guess |
| Production volume as an input | Not in the ledger |
| Forecasts that agree between plants and total | Need longer histories |
| Notifications and a daily check | Need a schedule and a decision on who is told what |
| Learned detectors | Need labelled cases |
| The weak point before the 18th month ([06](06_ANOMALY_DETECTION_ENGINE.md)) | A change of the rules needs a new confirmation |
