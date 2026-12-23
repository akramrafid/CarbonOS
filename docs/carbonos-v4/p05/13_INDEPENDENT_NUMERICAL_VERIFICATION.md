# 13. Numbers checked a second way

## The second implementation

[climate_reference.py](../../../tests/validation/climate_reference.py) calculates forecasts, ranges, error measures and the first flag again. It imports nothing from CarbonOS, uses no numpy, works with exact fractions and looks up every month by its place in the calendar.

**It was written in the same project by the same agent.** It protects against programming errors. It does not protect against choosing a wrong method. An outside check is open ([15](15_P05_ACCEPTANCE_REPORT.md)).

| Comparison | Size | Result |
|---|---|---|
| Choice of method, forecasts, half-widths, seven error measures | 60 made-up series, 24 to 48 months, with zeros | Equal, relative difference below 1e-9 (measures 1e-6) |
| First unusual month, expected value, limit | 80 made-up series, half with a planted fault | Equal |

## By hand

Twelve months of 100, eleven of 110, then 120.

| Step | Calculation | Expected | Engine |
|---|---|---|---|
| Growth of the newest month | 120 / 100 − 1 | 0.2 | |
| 1 month ahead | 110 × (1 + 0.2 × 0.7) | 125.4 | 125.4 |
| 2 months | 110 × (1 + 0.2 × 0.49) | 120.78 | 120.78 |
| 3 months | 110 × (1 + 0.2 × 0.343) | 117.546 | 117.546 |
| Half-widths, second implementation | | 3.516 / 5.872 / 7.467 | equal |
| Same month last year, average miss | (11 × 10 + 20) / 12 | 10.833 | 10.833 |
| Its RMSE | √((11 × 100 + 400) / 12) | 11.180 | 11.180 |
| Range from nine misses 1 to 9 | 0.8 × 10 = the 8th | 8 | 8 |

```bash
.venv/bin/python tests/validation/climate_reference.py
.venv/bin/python -m unittest discover -s tests -p "test_esg_p05*.py"
```

## The confirmed figures again

`more_measures.py` calculates the relative error through another path of the engine. It gives 0.9152 and 0.9207, as in the confirmation run.

## Failure injection

| Case | What happens | Test |
|---|---|---|
| A month is missing | Refusal with the month; never zero | `test_a_missing_month_is_missing_and_never_zero` |
| Zeros in the history | No division, no invented percentage | `test_zeros_never_become_a_percentage_or_a_division` |
| Only zeros, no records | Refusal | `test_no_records_zero_history…` |
| Negative value | Refused before it is stored | `test_esg_p02_accounting_contract` |
| Same period twice | Second meter: flag. Same meter: refused by the ledger | `test_each_planted_fault_is_found_and_explained` |
| Half a month, one meter missing | Month not used | `test_a_month_counts_only_with_all_its_days_and_meters` |
| Change of ownership, sold plant | Named; leaves the total | `test_a_change_of_ownership_is_named…` |
| New emission factor | Quantity forecast unchanged | `test_a_new_factor_is_not_a_change_in_the_factory` |
| Unapproved record of 999,999 | Does not appear anywhere | `test_only_approved_records_count` |
| 23 months; 12 ahead with 24 months | Refusal | `test_horizon_follows_the_history` |
| One month ten times too large | Forecast follows the approved value, the flag warns | `test_one_outlier_does_not_become_the_forecast` |
| Later values changed | Earlier tests and flags stay equal | `NoLookingAhead`, four tests |
| Another organization | 404 | `test_esg_cross_tenant_sweep` |
| Engine file changed | Service refuses | `test_another_engine_than_the_evaluated_one_is_refused` |
| Eight equal requests at once | One saved row | `test_eight_requests_at_once_save_one_row` |
| Same request again | Same row | `test_saving_twice_gives_one_unchangeable_row` |
| Quiet data | No flag | `test_quiet_data_raise_no_alert…` |
| Flag closed by the wrong person | Refused | `test_who_may_do_what` |
| Locked report | Identical before and after everything | `test_locked_report_and_ledger_stay_the_same` |

**The outlier needs attention:** a wrong record that two people approved changes the forecast. The engine does not correct approved records on its own. The flag is the warning.

Made-up series test the program. They are no evidence for accuracy in a factory.
