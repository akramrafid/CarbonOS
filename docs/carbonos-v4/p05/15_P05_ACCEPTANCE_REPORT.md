# 15. P05 acceptance report

## Verdict: **CONDITIONAL PASS**

The software is built and tested, and the conditions fixed beforehand were met on public data. There is no proof on factories in Bangladesh and no outside review. A full scientific PASS is therefore not given.

| Gate | Result | Why |
|---|---|---|
| Engineering | **Pass** | All suites, see [14](14_FULL_REGRESSION_AND_CI_EVIDENCE.md) |
| Scientific | **Conditional** | Rolling test without looking ahead, one confirmation on unused customers: relative error 0.915, MASE 0.682, coverage 83.0 %. Electricity in Portugal and the USA only; no gain from six months on; MASE 1.204 on the US states |
| Product | **Conditional** | Both languages, keyboard and phone tested. No fluent Bangla reader, no real screen reader, no independent design approval |
| Security | **Pass in the tests** | No leak between organizations, no write to the ledger, no outside service. No outside penetration test |
| Real-world validation | **BLOCKED** | No monthly records of a real factory in Bangladesh, no labelled faults |

**Earlier phases:**

| Phase | Verdict | P05 changes it? |
|---|---|---|
| P01 | **BLOCKED** | No. The exposed OpenWeather and Blynk keys count as compromised until they are replaced and the old ones are confirmed dead |
| P02 | **CONDITIONAL PASS** | No |
| P03 | **CONDITIONAL PASS** | No |
| P04 | **CONDITIONAL PASS** | No |

CarbonOS is not fully accepted, not ready for production and not assured by anybody outside. **Nothing was merged or deployed.** Only the owner can give the final acceptance.

## Each capability

| Capability | Class | Evidence |
|---|---|---|
| Monthly series from approved records | Verified internally | [02](02_TIME_SERIES_DATA_CONTRACT.md) |
| Forecast, one to three months | Experimental | [05](05_FORECAST_ACCURACY_AND_CALIBRATION.md) |
| Forecast, six to twelve months | Experimental, without a gain over last year's month | [05](05_FORECAST_ACCURACY_AND_CALIBRATION.md) |
| 80 % range | Experimental, provisional | [05](05_FORECAST_ACCURACY_AND_CALIBRATION.md) |
| Statistical rules | Experimental | [06](06_ANOMALY_DETECTION_ENGINE.md) |
| Rules on records, meters and evidence | Experimental; logic tested, limits set by judgement | [06](06_ANOMALY_DETECTION_ENGINE.md) |
| Work on a flag | Verified internally | [07](07_ALERT_LIFECYCLE_AND_EXPLANATIONS.md) |
| Registry, saved forecasts, review | Verified internally | [08](08_MODEL_GOVERNANCE_AND_REGISTRY.md) |
| Forecast for Shapla Textiles | Demonstration only | [11](11_PM_DEMONSTRATION_AND_OFFLINE_MODE.md) |
| Accuracy in Bangladesh | **Blocked** | No data |
| Detection of real faults | **Blocked** | No labelled cases |
| Boosted trees | Research only | [03](03_FORECASTING_MODEL_RESEARCH.md) |

## Conditions of P05

| # | Condition | Who | Until then |
|---|---|---|---|
| 1 | 24 to 48 months of approved bills from several factories in Bangladesh, with consent | Owner, pilot factories | Forecasts stay "experimental" |
| 2 | A person outside the project runs the frozen test on them | Owner | Not validated |
| 3 | Known events and faults in these months | Factories | Detection NOT EVALUATED |
| 4 | Fluent review of the new Bangla texts | Reviewer | In use, marked here as unreviewed |
| 5 | A real screen reader and real phones | Tester | NOT EVALUATED |
| 6 | Decision on who is told about flags, if a daily check is wanted | Owner | Checks on request only |

## The specification, point by point

| Requirement | State | Evidence |
|---|---|---|
| Approved records only; missing is not zero; 24 months | Met | [02](02_TIME_SERIES_DATA_CONTRACT.md) |
| Changes of factor, method, ownership; corrections | Met | [02](02_TIME_SERIES_DATA_CONTRACT.md) |
| Four baselines, candidates of five families | Met | [03](03_FORECASTING_MODEL_RESEARCH.md) |
| Horizons 1, 3, 6, 12, with refusal | Met | [03](03_FORECASTING_MODEL_RESEARCH.md) |
| Rolling test, no leak, separate confirmation | Met | [04](04_TEMPORAL_BACKTESTING_PROTOCOL.md) |
| MASE below 1 for a promoted method | Met on the customers. **Above 1 on the US states** | [05](05_FORECAST_ACCURACY_AND_CALIBRATION.md) |
| 80 % range covers 75 to 85 % | Met on public data | [05](05_FORECAST_ACCURACY_AND_CALIBRATION.md) |
| Performance by scope and by plant | By customer, on public data. By scope: **not possible**, the data are electricity | [05](05_FORECAST_ACCURACY_AND_CALIBRATION.md) |
| Four kinds of uncertainty, not combined | Met | [05](05_FORECAST_ACCURACY_AND_CALIBRATION.md) |
| Conditions to detect | Met. The change from month to month was measured and replaced | [06](06_ANOMALY_DETECTION_ENGINE.md) |
| Alerts with explanation, roles and history | Met | [07](07_ALERT_LIFECYCLE_AND_EXPLANATIONS.md) |
| Plants and totals | Met as a forecast of the sum. Business units are not in the ledger | [02](02_TIME_SERIES_DATA_CONTRACT.md) |
| Registry and diagnostics | Met, on request | [08](08_MODEL_GOVERNANCE_AND_REGISTRY.md) |
| Interface | Met | [10](10_PREMIUM_FRONTEND_INTEGRATION.md) |
| Demonstration, eight points | Met | [11](11_PM_DEMONSTRATION_AND_OFFLINE_MODE.md) |
| Independent reference, failure injection | Met. "Independent" means a second program, not a second person | [13](13_INDEPENDENT_NUMERICAL_VERIFICATION.md) |
| Speed measured | Met | [12](12_PERFORMANCE_AND_RESOURCE_COST.md) |
| Earlier guarantees | Met | [14](14_FULL_REGRESSION_AND_CI_EVIDENCE.md) |

## Known limits

- Moving holidays, load shedding and gas rationing are not modelled.
- The forecast follows approved records, also wrong ones. The flag is the only warning.
- With 24 months, one plant has at most twelve past misses at one month ahead, and seven at six months.
- An odd month shortly before the 18th can cause a wrong flag afterwards.
- The two groups of Portuguese customers cover the same years.
- 24 methods were tried. Only the confirmation is free of that choice, and it cannot be repeated on the same data.
- The fictional company is smoother than a real one. Its narrow range says nothing about real factories.
- All tests and the second program were written by the author of the changes.

## Open from P01

| # | Action | Who |
|---|---|---|
| 1 | **Replace the exposed OpenWeather and Blynk keys** and confirm that the old ones are dead | Holder of the accounts |
| 2 | Protect `main`; turn on secret scanning and push protection | Repository administrator |
| 3 | Approve cost and address of the hosted demonstration. **With uploads it needs more memory than planned** ([P04, 12](../p04/12_LATENCY_MEMORY_AND_COST.md)) | Owner |
| 4 | Fluent Bangla review, and a test with VoiceOver or NVDA by a person | Reviewers |
| 5 | A second person calculates the four expected totals | Anyone with a spreadsheet |

## Open from P02

| # | Condition | Who |
|---|---|---|
| 1 | A person outside the project checks the method | Independent carbon accountant or verifier |
| 2 | An approved Bangladesh grid factor (B-05). P04 found a candidate document and did not approve it | Owner, two reviewers |
| 3 | Fluent review of the P02 texts | Reviewer |
| 4 | Database roles and containers on a real server | Whoever runs the server |

## Open from P03

| # | Condition | Who |
|---|---|---|
| 1 | Fluent review of the Bangla texts | Reviewer |
| 2 | A person judges and accepts the design | Owner |
| 3 | A real screen reader, iPhone and Android phone | Tester |
| 4 | One rehearsal on the real projector | Presenter |

## Open from P04

| # | Condition | Who | Until then |
|---|---|---|---|
| 1 | At least 200 consented bills from five issuers, labelled by two people | Owner, pilot factories | Accuracy NOT EVALUATED. A person confirms every value |
| 2 | An independent person writes and judges Copilot questions; at least 90 % refusals, at most 5 % unsupported answers | Owner | The Copilot stays "experimental" |
| 3 | Decisions on sources: whole IPCC chapters in the public repository, NDC 3.0, ECR 2023, licensed GHG Protocol texts | Owner | Only two IPCC chapters can be cited |
| 4 | Two people check the grid factor letter of 23 January 2025 | Carbon accountant and a second person | Real reports for Bangladesh stay blocked |
| 5 | A working malware scanner on the server | Whoever runs the server | A production service refuses uploads |
| 6 | Fluent review of the new Bangla texts | Reviewer | In use, marked here as unreviewed |
| 7 | Approval of provider, budget and data protection, if a language model is wanted | Owner | Off. Live generation NOT EVALUATED |

## Order of merging

PR 10, 11, 12, 13, 14, then the P05 pull request, and only when the owner decides.
