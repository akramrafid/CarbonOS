# 03. Which method forecasts?

## Result

The product uses **the same month of last year, corrected by the newest yearly change**. The correction fades by the factor 0.7 with every month ahead. In the code it is `fading_growth_1_0.7`.

Example: every month last year was 110, the newest month is 20 % above its month a year earlier. The next month is then 110 × (1 + 0.2 × 0.7) = 125.4, the one after 110 × (1 + 0.2 × 0.49) = 120.8.

If this method did worse than plain "same month last year" in the past of a series, that series gets the plain method. The page shows both and says which one was used and why.

## What was tried

Error of steps 1 to 6 compared with "same month last year", on the **172 customers of the selection half**. Below 1 is better.

| Method | Error | 95 % range | 1 month | 6 months |
|---|---|---|---|---|
| Last month repeated | 1.915 | 1.756–2.079 | 1.122 | 2.404 |
| **Same month last year** (reference) | **1** | | 1 | 1 |
| Average of 3 months | 1.960 | 1.794–2.133 | 1.415 | 2.229 |
| Average of 12 months | 1.474 | 1.380–1.574 | 1.411 | 1.537 |
| Straight line (drift) | 2.093 | 1.927–2.264 | 1.163 | 2.725 |
| Same month last year × growth of 3 months | 1.044 | 0.993–1.096 | 0.873 | 1.206 |
| … of 6 months | 1.035 | 0.983–1.089 | 0.889 | 1.206 |
| … of 12 months | 1.084 | 1.028–1.144 | 0.985 | 1.206 |
| Exponential smoothing | 1.878 | 1.719–2.039 | 1.144 | 2.325 |
| Smoothing with seasons | 1.006 | 0.962–1.055 | 0.972 | 1.014 |
| Average of growth and smoothing | 1.187 | 1.107–1.268 | 0.788 | 1.484 |
| Ridge regression with yearly waves | 1.060 | 0.999–1.129 | 0.925 | 1.199 |
| Robust trend with seasons | 1.002 | 0.942–1.065 | 0.904 | 1.115 |
| Holt-Winters, damped | 1.135 | 1.052–1.226 | 0.857 | 1.314 |
| Boosted trees over all customers | 0.946 | 0.904–0.990 | 0.834 | 1.083 |
| **Growth that fades: 1 month, 0.7** | **0.920** | **0.899–0.940** | **0.765** | **0.989** |
| The other eight variants of it | 0.922–0.948 | | 0.779–0.845 | 0.990–1.016 |

Files: [first run](evidence/forecast-selection.json), [second](evidence/forecast-selection-2.json), [third](evidence/forecast-selection-3.json).

## How the choice was made

| Step | What happened | Commit |
|---|---|---|
| Rules written, no result yet | The simplest method within one standard error of the best one wins. If that is the reference, there is no candidate | `7c5e7d5` |
| First run | Only boosted trees beat the reference. They learn from many customers at once. The product keeps organizations apart, and the only shared data are Portuguese, so it cannot use them. **No method that knows one customer only was better than the reference** | |
| Amendment 1 | A second family: growth that fades with distance. The first run had shown that recent growth helps at one month and hurts at six | `3abe4b4` |
| Second run | Fading growth, one month, 0.7 | |
| Amendment 2 | Three ways to use it and eight ways to form the range | `2ba44e3` |
| Third run | Use it unless it lost on this customer's own past; the range from the last twelve misses, as a share | |
| Frozen with hashes | | `593004e` |
| Confirmed once on other customers | [05](05_FORECAST_ACCURACY_AND_CALIBRATION.md) | `17cdfcb` |

**In total 24 methods, 3 ways of use and 8 kinds of range were tried on the selection half.** The best of many looks better than it is. That is why only the confirmation counts, on customers that had no part in the choice.

## Not used, and why

| Method | Reason |
|---|---|
| Neural networks | 24 to 48 values for each series cannot support a claim for them |
| Boosted trees in the product | See above. On the confirmation customers they were not better (0.944 against 0.915). On the US states they were (0.835 against 0.921). They stay a research result |
| Reconciliation across plants | Needs more history, [02](02_TIME_SERIES_DATA_CONTRACT.md) |
| Weather, production, prices | Not in the ledger. Using them would mean asking factories for more data first |
| Training on a graphics processor | Nothing to train |

## Literature

| Used for | Source |
|---|---|
| Comparison with the yearly change (MASE) | Hyndman, Koehler 2006, *International Journal of Forecasting* 22(4), [doi](https://doi.org/10.1016/j.ijforecast.2006.03.001) |
| Trends that are damped with distance | Gardner, McKenzie 1985, *Management Science* 31(10), [doi](https://doi.org/10.1287/mnsc.31.10.1237) |
| Tests that repeat the past | Tashman 2000, *International Journal of Forecasting* 16(4), [doi](https://doi.org/10.1016/S0169-2070%2800%2900065-0) |
| Ranges from past misses | Lei and others 2018, *Journal of the American Statistical Association* 113(523), [doi](https://doi.org/10.1080/01621459.2017.1307116) |
| Averages of forecasts | Clemen 1989, *International Journal of Forecasting* 5(4), [doi](https://doi.org/10.1016/0169-2070%2889%2990012-5) |

The authors and titles were checked against the publishers' register. The texts were not read again for this report. The exact combination used here is ours and is not taken from any of them.
