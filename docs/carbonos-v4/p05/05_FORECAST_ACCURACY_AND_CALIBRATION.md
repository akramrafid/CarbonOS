# 05. How good are the forecasts?

**On public electricity data: 8 to 9 % less error than taking the same month of last year, mostly in the first three months. On factories in Bangladesh: NOT EVALUATED.**

## The one confirmation run

File: [forecast-confirmation.json](evidence/forecast-confirmation.json). Months 1 to 6 ahead.

| | 150 customers, Portugal | 51 US states |
|---|---|---|
| Error compared with "same month last year" | **0.915** (95 %: 0.889–0.943) | **0.921** (0.895–0.948) |
| Series on which it was better | 68 % | 75 % |
| MASE; reference method in brackets | **0.682** (0.745) | **1.204** (1.307) |
| Share of results inside the 80 % range | **83.0 %** (81.0–84.9) of 13,776 | **80.8 %** (80.0–81.6) of 28,611 |
| Width of the range, median | 19.3 % of the value | 15.8 % |
| Corrected method used (else the plain one) | 87 % | 70 % |

| Condition fixed beforehand, customers | Result |
|---|---|
| Upper end of the relative error below 1 | 0.943. **Met** |
| MASE below 1 | 0.682. **Met** |
| Coverage 75 to 85 % | 83.0 %. **Met** |

**On the US states the MASE is above 1.** It was no condition there, and the method still beat the reference. It means that the misses were larger than the usual change between two years, which is small for a whole state.

## How far ahead?

Error compared with "same month last year"; below 1 is better.

| Months ahead | Portugal | US states | Coverage, Portugal | Coverage, US |
|---|---|---|---|---|
| 1 | **0.717** | **0.840** | 82.4 % | 80.0 % |
| 3 | 0.954 | 0.913 | 83.0 % | 81.8 % |
| 6 | 0.997 | 0.976 | 83.8 % | 80.1 % |
| 12 | 1.034 | 1.004 | 80.8 % (71.8–89.7) | 78.9 % |

- **One month ahead there is a clear gain. From about six months on there is practically none.** The page says so next to every estimate made with this method.
- The coverage at twelve months in Portugal rests on few series and is uncertain.

## Other methods in the same run

| Method | Portugal | US states |
|---|---|---|
| Last month repeated | 1.796 | 1.424 |
| Boosted trees over many customers (not used) | 0.944 | **0.835** |
| The product, with its rule when to use the plain method | 0.919 | 0.920 |

## Further measures

Calculated after the confirmation and used for no decision: [forecast-more-measures.json](evidence/forecast-more-measures.json). Three numbers are the values for the best tenth, the middle and the worst tenth of the series.

| | Portugal | US states |
|---|---|---|
| RMSE compared with the reference | 0.936 | 0.934 |
| sMAPE | 3.6 / 5.5 / 14.6 % | 3.3 / 4.6 / 7.8 % |
| sMAPE of the reference | 3.5 / 6.2 / 19.7 % | 3.4 / 5.1 / 8.7 % |
| Relative error of single series | 0.73 / 0.93 / 1.07 | 0.80 / 0.94 / 1.05 |
| Bias, share of the average (10 %, middle, 90 %) | −2.6 / +1.9 / +6.2 % | −1.8 / +0.3 / +1.6 % |

Series differ widely. For about a third of the customers the corrected method was worse than the plain one. The rule that switches to the plain method lowers this risk; it does not remove it.

## The range

It comes from the last twelve misses of the same method on the same series, at the same distance, as a share of the forecast. The 80 % point of these misses is the half width. It never gets narrower with distance.

Eight ways were compared on the selection half. The aim was 80 %; most were too wide:

| Way | Coverage | Width |
|---|---|---|
| Absolute misses, all, rounded up | 87.6 % | 24.2 % |
| Absolute, last 12, rounded up | 87.0 % | 23.5 % |
| Relative, all, rounded up | 86.7 % | 22.8 % |
| Relative, last 12, rounded up | 86.2 % | 22.4 % |
| Absolute, all, interpolated | 85.6 % | 22.7 % |
| Relative, all, interpolated | 84.4 % | 21.4 % |
| Absolute, last 12, interpolated | 83.8 % | 20.8 % |
| **Relative, last 12, interpolated** | **82.2 %** | **19.9 %** |

**The range is marked "provisional" everywhere in the product.** The condition was met on public data, but one factory with 24 months has at most twelve past misses at one month ahead and seven at six. For one series, coverage is a hope and not a proof. The theory behind such ranges also assumes that the future resembles the past.

## Four kinds of uncertainty

| Kind | Where it comes from | Shown as |
|---|---|---|
| Accounting | Stated by the ledger for the newest period (P02), for example ±15 % | Its own line |
| Method | Past misses | The range |
| Missing data | Months without records | A list. Its size is **not estimated** |
| Assumptions about the future | None are made: no plan, no price, no new machine | Said in words |

**They are never put together into one percentage.** They are not independent, and no defensible rule for it was found.

## The demonstration

Shapla Textiles is fictional and smoother than any real plant: the range of July 2026 is 276 to 281 tCO₂e around 279. The page says that this narrow range says nothing about real factories. With 24 months, the past test of this plant has 57 comparisons at most.

## Not known

| Question | Why |
|---|---|
| Error on factories in Bangladesh | No data |
| Error on natural gas, diesel and other fuels | The public data are electricity only |
| Effect of holidays that move, such as Eid, of load shedding and of gas rationing | Not in the data. Eid moves by about eleven days a year, so "same month last year" can be wrong by design |
| Error after a new line or a closure | Such a step is reported as a flag ([06](06_ANOMALY_DETECTION_ENGINE.md)); the forecast follows only after a year |
| Error by quality of the data | The public data have no such mark |

**What is needed:** at least 24, better 48, months of approved bills from several factories, and a person outside the project who runs the frozen test.
