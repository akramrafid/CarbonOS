# 06. The choice checked a second way

## The second program

[decarb_reference.py](../../../tests/validation/decarb_reference.py) works out plans again: energy, emissions, money and choice. It imports nothing from CarbonOS and no numpy. It goes one combination, one year, one month and one hour at a time, and **tries every combination of all measures**. Its best plan is the best by definition.

**It was written in the same project by the same agent.** It finds programming errors. It does not find a wrong idea that both programs share. An outside check is open.

## Results

| Comparison | Size | Differences |
|---|---|---|
| Random plans, up to 12 measures | **2,100 plans, 3,042,346 combinations**; 440 plans with 12 measures, 448 with ties, 608 without a solution | **0** |
| Value of every single combination, not only the best | Test in the suite | 0 |
| 240 random plans | In the suite, at every CI run | 0 |
| Demonstration, 3 goals × 10 budgets | 373 × 380 = **141,740 pairs** compared without the solver | 0 of 30 |

Compared are: solvable or not, the measures chosen, investment, avoided emissions, present value, target year. The random plans vary sites, limits, goals, growth, prices, required measures, roof, connection and lead times.

Records: [random-comparison.json](evidence/random-comparison.json), [demonstration-optimum.json](evidence/demonstration-optimum.json).

**Above 12 measures** trying everything takes too long for thousands of plans. The demonstration has 19; there the second program works out every combination of each site, and all pairs are compared.

## Would the comparison notice an error?

Fourteen errors were planted, one at a time, and 120 plans compared each time. **All 14 were noticed.**

| Planted | Plans that differ, of 120 |
|---|---|
| Discounted one year too much | 78 |
| Replacement paid a year late | 17 |
| Savings start before the work is finished | 53 |
| Exported power counted as a reduction | 10 |
| Reduction claimed although the certificates are sold | 5 |
| Electricity of the heat pump forgotten | 28 |
| Savings of two measures added instead of multiplied | 13 |
| The same hot water covered twice | 1 |
| A better boiler changes nothing | 41 |
| Solar power used that the existing panels already supply | 12 |
| Combinations dropped that may still be needed | 1 |
| Budget exceeded | 2 |
| A tie decided the other way round | 7 |
| Smallest investment instead of smallest cost | 33 |

A first round found only 12. One error had been planted where it changes nothing. The other showed a real gap: the random plans had too few ties and never energy management with meters. Both kinds were added, and the 2,100 plans were run again.

The error "exported power counted" also breaks the energy balance. The engine now stops by itself in that case and shows no plan.

The weakest spot is the step that drops combinations: a mistake there changed only 1 of 120 plans. The 2,100 plans and the 141,740 pairs are the stronger proof for it.

Record: [planted-errors.json](evidence/planted-errors.json).

## Repeat

```bash
.venv/bin/python tests/validation/decarb_compare.py          # random plans and planted errors
.venv/bin/python -m unittest discover -s tests -p "test_esg_p06*.py"
.venv/bin/python docs/carbonos-v4/p06/evidence/reproduce.py   # the demonstration, byte for byte
```
