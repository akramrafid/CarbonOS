# 05. The choice of measures

Solver `carbonos-pareto-enumeration-1.0`.

## The problem

For each measure *i* a decision xᵢ ∈ {0, 1}. The plan is one set of ones.

| Goal | Minimise | Limits |
|---|---|---|
| Largest reduction | − avoided emissions over the plan | Money |
| Best value | − net present value | Money |
| Reach the target | − net present value | Money, and emissions of the target year ≤ target |

"Money" is the investment for the whole plan and, if entered, for every single year. Replacements at the end of a lifetime are in the present value, not in the budget; the page shows them.

A target counts as a limit **only** for the third goal. For the others the page says whether it is reached.

Site rules: [04](04_MEASURE_INTERACTIONS.md). Measures marked "required" are fixed to 1.

## Why not a linear solver

The energy of a site is not linear in x: solar power depends on what the others leave, hot water is served in turn. A linear model would need approximations, and its "optimum" would be the optimum of the approximation. So:

1. **Every allowed combination of one site is worked out** by the full model. At most 2¹⁴ = 16,384.
2. A combination is dropped if another one of the same site is at least as good in every figure that counts: goal, second figure, investment, investment of every limited year, target year.
3. The rest is joined site by site. The best one within the limits is the answer.

**Why step 2 loses nothing.** Sites share only money, and all figures of sites add up. Take the best plan and suppose it uses a dropped combination *b*, beaten by *a*. Replace *b* by *a*: no figure gets worse and every limit still holds. So a best plan without *b* exists.

The answer therefore carries `OPTIMAL`, gap 0, `EVERY_COMBINATION_OF_EACH_SITE_CHECKED`. It is the best plan **within this model, these candidates and these assumptions**. It says nothing about measures nobody entered.

## Whole numbers

Before anything is compared, emissions are rounded to grams and money to hundredths. Sums and limits are then exact, and a budget is kept to the last hundredth. Ties are real ties and are decided in this order: lower investment, the other figure, fewer measures, order in the plan. The same input gives the same bytes.

## Limits of size

| Limit | Value |
|---|---|
| Measures at one site | 14 |
| Measures in one plan | 60 |
| Pairs while joining sites | 6,000,000 |

Above these the answer is `PLAN_TOO_LARGE`. **There is no fallback to an approximation.**

## When there is no plan

| Reason | The page also says |
|---|---|
| Required measures exclude each other | Which site |
| Budget below the required measures | How much is needed |
| Target out of reach | The largest reduction these measures give, with and without the budget |
| Target needs more money | How much |

## The budget curve

For the goal "largest reduction" one pass gives the best plan for **every** budget. In the demonstration it has 140 steps, from 0 to 179.8 million BDT. While the slider moves, the page shows the matching step of this list. Then the full answer arrives. No figure is worked out in the browser.

## In the demonstration

19 measures at two sites, 1,536 combinations, 753 of them allowed.

| Budget, million BDT | Measures | Investment | Avoided in 10 years | 2030 against 2024–25 | Net present value |
|---|---|---|---|---|---|
| 60 | 12 | 59.95 M | 11,589 t | −15.4 % | 41.8 M |
| 90 | 9 | 89.55 M | 15,024 t | −20.1 % | 57.0 M |
| No solution below | – | 127.5 M | – | −25 % (target) | – |

All costs are invented. With 90 million the plan has **fewer** measures: rooftop solar replaces four smaller ones. A list "cheapest first" would not find this.

## The greedy way is wrong

A test holds a small case in which "best ratio first" gives a worse plan than the solver ([test_esg_p06_engine.py](../../../tests/test_esg_p06_engine.py), `the_greedy_choice_is_not_the_best_choice`).
