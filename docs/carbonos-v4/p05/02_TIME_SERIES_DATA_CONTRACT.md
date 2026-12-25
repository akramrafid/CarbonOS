# 02. From records to monthly series

Code: [climate_series.py](../../../inference/esg_rag/climate_series.py). It only reads.

## Rules

| Rule | Consequence |
|---|---|
| Only approved records count | Drafts, submitted records, values read from a bill and answers of the Copilot are left out. A month that waits for approval is named "waiting" |
| A record counts for a month if it lies inside that month | A quarterly delivery is **not** divided by three. The series is then "not monthly" |
| A month counts if approved records cover every one of its days | Half a month is "partial" |
| A meter that is read before and after a month but not in it makes the month partial | A sum without one of its meters would look like a saving |
| **Missing is not zero** | A missing month stays missing. No value is filled in, anywhere |
| The model gets the unbroken run of months that ends with the newest usable one | A gap ends the run |
| At least **24** such months; 36 for twelve months ahead | Below that there is no forecast, and the page says what is missing |
| The forecast is about the physical quantity (kWh, m³, L) | Emissions are this quantity at the rate of the newest valid calculation. A new grid factor cannot look like a change in the factory |

## Each month has a state

| State | Meaning |
|---|---|
| usable | Complete and approved |
| partial | Some days or a meter are missing |
| waiting | A record exists and is not approved |
| not monthly | A record spans several months |
| missing | No record |

## Accounting changes

| Change | What happens |
|---|---|
| New emission factor | Past months are shown at the newest rate; the chart and the answer name the change |
| New method, warming potentials or boundary | Named as a limitation |
| Different ownership share | Named. The newest share is applied to the whole history |
| Sold or closed plant | Leaves the total after 24 months without a usable month, or at once if the newest calculation excludes it |
| Corrected record | The new value counts today. In the tests of the past the old value counts until the day the correction was approved |
| Calculation blocked, missing or older than the records | No forecast of emissions, with the reason. Consumption can still be forecast |
| Locked report | Its own stored calculation is used. It is never recalculated |

## What can be asked for

| Figure | State |
|---|---|
| Consumption of each kind of energy | Yes |
| Scope 1 | Yes, if every fuel has monthly records |
| Scope 2, location-based | Yes |
| Scope 2, market-based | Yes, except while supply contracts or certificates decide the rate: what will be bought next year is a decision and not a forecast |
| Scope 3 | **No.** The records are yearly or quarterly. The refusal says so |
| Whole organization or one plant | Both |

## The answer

`GET /api/esg/climate/forecast`, contract `carbonos-prediction/1`. A refusal has the same shape as a forecast.

| Part | Content |
|---|---|
| `kind`, `status`, `reasons` | Always `MODEL_ESTIMATE`; `FORECAST` or `DECLINED` with codes |
| `history` | Every month with its state. `value` at today's rate, `reported` as the ledger has it |
| `points` | Month, value, low, high, and what each of the two methods says |
| `data` | Origin (approved or **fictional**), hash, usable months, missing months, parts |
| `model`, `comparison` | Version, hash of the code, errors of both methods in the past of this series |
| `uncertainty` | Four kinds, separate ([05](05_FORECAST_ACCURACY_AND_CALIBRATION.md)) |
| `evaluation`, `limitations` | What was tested on which data, and what was not |

The hash covers target, months, values, rates and the values known at each earlier time. Two answers with the same hash saw the same data.

## Reasons for a refusal

`TOO_FEW_MONTHS`, `TOO_FEW_MONTHS_IN_PART`, `NOT_MONTHLY`, `NO_RECORDS`, `ZERO_HISTORY`, `SCOPE3_NOT_MONTHLY`, `HORIZON_TOO_LONG`, `NO_INTERVAL`, `NO_CALCULATION`, `CALCULATION_OUT_OF_DATE`, `CALCULATION_BLOCKED`, `MARKET_NOT_COMPLETE`, `MARKET_INSTRUMENTS`. The page words each one in both languages; a test fails if a code has no words.

## How totals fit together

**The forecast of a total is the forecast of the sum of its parts**, not a separate model of the reported total, and not a sum of separate forecasts.

1. Each part is one kind of energy at one plant. It appears once.
2. Consumption is turned into emissions part by part, at the part's own rate. This gives a monthly total.
3. The method is applied to this total.

| Question | Answer |
|---|---|
| Do plant forecasts add up to the total? | **Not exactly.** The same method on each plant and on the sum gives close, not equal, results. The page does not add them up and does not say they agree |
| Why not forecast the parts and add them? | The range of a sum cannot be found by adding ranges without knowing how the parts move together. Testing the sum itself avoids this |
| A plant has fewer months than the others? | No total. The refusal names the plant and offers a plant that has a complete history |
| Plants with different last months? | Only months that all parts have are used |
| Are the two Scope 2 figures added? | Never. They are two views of the same electricity |
| Business units? | Not offered. The ledger knows organization, legal entity and plant |

Methods that force plants and totals to agree need a history for every level that is long enough to estimate how their errors move together. Nobody has that yet with 24 months.
