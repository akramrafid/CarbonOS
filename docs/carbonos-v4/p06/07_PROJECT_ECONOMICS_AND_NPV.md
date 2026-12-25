# 07. Money over time

**Every cost in the demonstration is invented. No real return is claimed for anybody.** This text is the specification; the second program uses it too.

## When money moves

| Event | Moment |
|---|---|
| Investment | Start of the year of the order |
| Saving | From the first **whole** year after the lead time. Part of a year is not counted, so a saving is never early |
| Yearly cost of the measure | From the same year on |
| Replacement | At the end of each lifetime inside the plan, at the full price or at a stated replacement cost |
| Remaining value at the end | None. A long-lived machine is therefore undervalued in a short plan |

Moment 0 is the start of year 1; moment *t* is the end of year *t*.

> flow(t) = energy cost of the reference − energy cost of the plan − yearly costs of the measures − investments − replacements

## Prices

All flows are in **real** prices, the prices of the first year. The person says whether the discount rate is real or nominal. For a nominal rate inflation must be entered:

> real rate = (1 + nominal) / (1 + inflation) − 1

Both ways give the same present value; a test checks it. "Change of energy prices" means above inflation.

There is **no default** for discount rate, prices, lifetime or growth. A missing one stops the plan or the measure.

## Figures

| Figure | Definition | Not defined when |
|---|---|---|
| Net present value | Σ flow(t) / (1 + r)ᵗ | – |
| Internal rate of return, real | Rate at which it is zero | The flows change sign not at all or more than once. Then no figure is shown, with the reason |
| Payback | First moment from which the sum of the flows stays positive | Not within the plan; or nothing was invested |
| Discounted payback | The same with discounted flows | The same |
| Cost per tonne | − net present value / tonnes avoided over the plan | Nothing is avoided, or emissions rise |
| The same with discounted tonnes | Tonnes discounted like money; only in the JSON export | The same |

**No value is given to avoided carbon.** No carbon price is assumed, and the page says so.

## Currencies

One currency per plan. A value in another one needs a rate, its date and its source; otherwise the measure is not eligible (`CURRENCY_WITHOUT_RATE`).

## The demonstration, step by step

Budget 60 million BDT, twelve measures, discount rate 8 % real, ten years.

| Moment | Investment and replacement | Yearly | Sum |
|---|---|---|---|
| Start of 2027 | −59.95 M | | −59.95 M |
| End of 2027 | | +1.48 M | −58.47 M |
| End of 2028 | −0.40 M | +17.88 M | −40.99 M |
| End of 2029 | | +17.88 M | −23.11 M |
| End of 2030 | −0.40 M | +17.88 M | −5.62 M |
| End of 2031 | −1.15 M | +17.88 M | +11.11 M |
| … | | | |
| End of 2036 | | +17.88 M | +97.92 M |

2027 brings little, because most of the work is finished during that year.

| Figure | Value | By hand |
|---|---|---|
| Payback | 4.3 years | 4 + 5.62 / 16.73 = 4.34 |
| Net present value | 41.8 M | Second program: equal |
| Rate of return, real | 19.8 % | Second program: value at this rate is 0 |
| Replacements | 4.55 M | Sum of the column |

## Checked by hand in the tests

Investment 1,000 with 300 a year; flows with two changes of sign; a plan without investment; real against nominal; a rate for another currency; a replacement in the middle of a plan. See `Money` in [test_esg_p06_engine.py](../../../tests/test_esg_p06_engine.py).

## Left out

Tax, depreciation, loans, subsidies, standstill of production (its days are limited and shown, their cost is not), demand charges, remaining value. **An investment decision needs them.** The figures are for a first choice.
