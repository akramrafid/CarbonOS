# 00. Executive summary

CarbonOS 4.0, phase P05: forecasts, unusual records and their review.

## Verdict: **CONDITIONAL PASS**

CarbonOS can now estimate the coming months from approved records and point out months that need a check. Both were tested on real public electricity data, with rules fixed beforehand. **Neither was ever tested on a factory in Bangladesh**, and nobody outside the project has checked them.

**P01 remains BLOCKED. P02, P03 and P04 remain CONDITIONAL PASS.** The most urgent: the old OpenWeather and Blynk keys are still in the public history and must be replaced.

| Question | Answer |
|---|---|
| How good are the forecasts? | On 150 electricity customers in Portugal, 8 % less error than "same month last year"; 28 % less for the next month, **practically nothing from six months on** |
| And in Bangladesh? | **Not known** |
| Do the ranges hold? | On public data 83 and 81 % of the results lay inside a range meant for 80 %. For a single factory this is not proven, so the range is marked provisional |
| Is it artificial intelligence? | No. It is last year's month, corrected by the newest yearly change. Learned methods were compared and are not used |
| When is there no forecast? | With fewer than 24 complete, approved months in a row, or without a valid calculation. The page says what is missing |
| How many false alarms? | About one flag in six years for each customer, on public electricity data |
| Does it find errors? | Planted ones: 87 to 100 % of the large ones, about two thirds of the small ones. Real ones: **not known** |
| Is a flag proof of fraud? | **No.** It is a question to a person |
| Can a forecast or flag change the ledger or a report? | No. Tests compare every row before and after |
| Is anything watched automatically? | No. Checks run when somebody asks for them |
| Is it ready for paying customers? | **No** |

## Each capability on its own

| Capability | Class |
|---|---|
| Monthly series from approved records | Verified internally |
| Forecast one to three months ahead | Experimental; internal test on public data passed |
| Forecast six to twelve months ahead | Experimental; **no better than last year's month** |
| 80 % range | Experimental, provisional |
| Rules for unusual records | Experimental; logic verified with planted faults |
| Work on a flag, with roles and history | Verified internally |
| Registry, saved forecasts, review on request | Verified internally |
| Forecast of the fictional company | Demonstration only |
| Accuracy in Bangladesh; detection of real faults | **Blocked**: no data |
| Scope 3 forecast | Not offered: records are not monthly |

"Verified internally" means tested by the team that built it.

## What the owner has to do

1. Replace the exposed keys (P01).
2. Get 24 to 48 months of real bills from several factories, with consent. The same bills serve P04.
3. Name a person outside the project who runs the frozen test on them.
4. Have the Bangla texts read by a fluent person.

All open conditions of the five phases: [15](15_P05_ACCEPTANCE_REPORT.md).

## Where to read more

| | |
|---|---|
| [01](01_BASELINE_AND_DEPENDENCY_AUDIT.md) Starting point | [09](09_SECURITY_AND_TENANT_ISOLATION.md) Security |
| [02](02_TIME_SERIES_DATA_CONTRACT.md) From records to series | [10](10_PREMIUM_FRONTEND_INTEGRATION.md) Interface, with pictures |
| [03](03_FORECASTING_MODEL_RESEARCH.md) Methods compared | [11](11_PM_DEMONSTRATION_AND_OFFLINE_MODE.md) The demonstration |
| [04](04_TEMPORAL_BACKTESTING_PROTOCOL.md) How it was tested | [12](12_PERFORMANCE_AND_RESOURCE_COST.md) Speed, memory, cost |
| [05](05_FORECAST_ACCURACY_AND_CALIBRATION.md) Accuracy of the forecasts | [13](13_INDEPENDENT_NUMERICAL_VERIFICATION.md) Numbers checked a second way |
| [06](06_ANOMALY_DETECTION_ENGINE.md) Unusual records | [14](14_FULL_REGRESSION_AND_CI_EVIDENCE.md) Tests and CI |
| [07](07_ALERT_LIFECYCLE_AND_EXPLANATIONS.md) From a flag to a decision | [15](15_P05_ACCEPTANCE_REPORT.md) **Acceptance report** |
| [08](08_MODEL_GOVERNANCE_AND_REGISTRY.md) Registry of methods | [16](16_PHASE_P06_HANDOFF.md) Hand-over to P06 |
