# 04. How the past was tested

The rules were written and committed before the first result: [protocol.json](evidence/protocol.json), [protocol-anomalies.json](evidence/protocol-anomalies.json). Later changes are amendments inside the file, each with its reason and its time.

## The test

1. Stand at the end of month 24. Use only the months up to then.
2. Forecast the next 1 to 12 months.
3. Compare with what came.
4. Go one month further and repeat, to the end of the series.

Months 1 to 6 decide. Months are never drawn at random.

## Who was used for what

| Group | Series | Role |
|---|---|---|
| Portugal, first half | 172 | Choosing: any number of runs |
| Portugal, second half | 150 | Confirming: **one run** |
| US states | 51 | Confirming in another country and at another scale: the same run |

A customer belongs to one half for good, by the hash of its name. Of the 370 customers, 48 had fewer than 30 unbroken months up to the end and were left out before any test.

The program refuses a second confirmation, and refuses the first if the engine, the data or the rules are not the frozen ones.

**The halves are different customers in the same years.** A strange year would affect both. The US states cover other years and lessen this problem.

## Against looking ahead

| Danger | Protection | Test |
|---|---|---|
| Later months | A method receives the months before its origin and nothing else | A spy model records what it gets; a change of later months leaves earlier tests equal, for every method |
| Later corrections | A corrected value counts only from the day its correction was approved | Two tests, engine and ledger |
| Later approval | A month becomes known when it was first complete | The same tests |
| Later factors | The forecast is about the quantity. All months use one rate, the newest | `test_a_new_factor_is_not_a_change_in_the_factory` |
| Later change of ownership | One share for the whole history, named in the answer | `test_a_change_of_ownership_is_named…` |
| Scaling over the whole series | There is none. The unit of the MASE uses months before the origin | Second implementation |
| Settings chosen on the test data | Two halves, hashes, one run | `Registry` tests |

## Measures

| Measure | Use |
|---|---|
| Relative error | Mean absolute error over that of "same month last year", averaged over customers as a geometric mean. **It decides** |
| MASE | Mean absolute error over the usual change between two years. Below 1 is required |
| Coverage and width of the 80 % range | 75 to 85 % is required |
| MAE, RMSE, sMAPE, bias | Shown in the product for each series, and in [05](05_FORECAST_ACCURACY_AND_CALIBRATION.md) |

Zeros: a measure that cannot be formed is left empty and never becomes 0. The 95 % ranges come from drawing customers again, because months of one customer are not independent.

## Conditions fixed beforehand

| Condition | If missed |
|---|---|
| Upper end of the relative error below 1 | Ship "same month last year" alone |
| MASE below 1 | The same |
| Coverage between 75 and 85 % | Mark the ranges as provisional |

## Repeat it

```bash
.venv/bin/python scripts/climate/evaluate.py repeat              # one to three minutes; prints the result and stores nothing
.venv/bin/python scripts/climate/evaluate_anomalies.py repeat
.venv/bin/python scripts/climate/more_measures.py
.venv/bin/python scripts/climate/month_changes.py
```

The printed result has to be compared with the stored file. That was done on 24 December 2026: every number was equal, only the stage name and the running time differed ([14](14_FULL_REGRESSION_AND_CI_EVIDENCE.md)).

The seeds are 20261224 and 20261225. The product itself uses no random numbers.
