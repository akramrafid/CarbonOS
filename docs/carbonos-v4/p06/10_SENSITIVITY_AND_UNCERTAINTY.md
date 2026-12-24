# 10. What if an assumption is wrong?

## Three uncertainties, never added

| Kind | From | Demonstration |
|---|---|---|
| Accounting | Meters and factors of the base year (P02) | Scope 1 ± 4.22 %, Scope 2 ± 15.01 % (95 %) |
| Forecast | P05 | Not used |
| Scenario | The assumptions of the plan | The cases below. **No probability** |

There is no rule that could combine them, so `combined` is empty in every answer.

## The cases

One assumption at a time is made lower and higher, and **the best plan is worked out again** each time. Then all unfavourable values together, and all favourable ones.

| Assumption | Low | High |
|---|---|---|
| Energy prices | × 0.8 | × 1.2 |
| Effect of all measures | × 0.75 | × 1.1 |
| Investment | × 0.9 | × 1.3 |
| Yearly costs | × 0.75 | × 1.25 |
| Discount rate | − 3 points | + 3 points |
| Lifetime | × 0.75 | × 1.25 |
| Grid factor | × 0.85 | × 1.15 |
| Growth of production, a year | − 2 points | + 2 points |
| Delay | – | 1 year |
| Rebound | – | 10 % of the saving |

These ranges are judgement, marked as illustrative. They come from no statistics. **They are not confidence intervals**, and the page says "cases, not probabilities".

## The demonstration

| Case | Net present value, M BDT | Avoided, t | Same measures best? |
|---|---|---|---|
| Central | 41.8 | 11,589 | – |
| Prices −20 % / +20 % | 17.6 / 66.1 | 11,589 | Yes |
| Effect −25 % / +10 % | 12.1 / 53.6 | 8,746 / 12,717 | Yes |
| Investment −10 % / +30 % | 48.1 / 22.9 | 11,589 | **No**; at +30 % the plan no longer fits the budget |
| Discount rate 5 % / 11 % | 59.0 / 28.0 | 11,589 | Yes |
| Lifetime −25 % / +25 % | 31.0 / 42.0 | 11,589 | Yes |
| Grid factor −15 % / +15 % | 41.8 | 11,244 / 11,935 | Yes |
| Growth −2 / +2 points | 31.1 / 53.8 | 10,494 / 12,827 | Yes |
| One year late | 31.1 | 10,317 | Yes |
| Rebound 10 % | 29.7 | 10,449 | No |
| **All unfavourable** | **−50.3** | 7,019 | No, and above the budget |
| All favourable | 115.1 | 12,717 | No |

**With everything unfavourable together the plan loses money.** The view "What if" states this figure directly below the cases.

Of 21 cases, nine measures are among the best in 20 or 21. Solar heat is in 16, LED lighting and air conditioning in 18. These are counts of cases, not chances.

## A plan that breaks less

Among the plans that were best in at least one case (here four), the page names the one that keeps its limits most often and then has the smallest worst regret. Regret is what is missing to the best plan of that case.

| | Chosen plan | More robust plan |
|---|---|---|
| Limits broken in | 2 of 21 cases | 0 of 21 |
| Largest regret | 1,186 t | 2,034 t |

This compares four plans. **It is not proven to be the most robust of all**, and the answer says `BEST_OF_THE_PORTFOLIOS_COMPARED`.

## Kept with the version

A saved version stores its cases. The document and the CSV show them. A case is the same as a plan with this assumption entered by hand; a test compares both.
