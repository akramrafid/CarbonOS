# 04. How measures influence each other

Two measures that each save 10 % rarely save 20 % together. The engine has no table of corrections for this. **The overlap follows from the balance** in [03](03_ENERGY_AND_EMISSIONS_SCENARIO_ENGINE.md), because each combination is worked out as a whole.

## The rules

| Pair | What happens |
|---|---|
| Two measures on the same use | They multiply: 1 − (1 − a)(1 − b) |
| Less steam needed, better boiler | The boiler saves on what is left |
| Waste water, solar heat, heat pump | They share one amount of hot water, in this order. It is never covered twice |
| Heat pump and solar power | The extra electricity is there before the sun covers it |
| Less electricity needed, solar power | More of the sun is exported or lost |
| Old and new panels | The old ones supply first |
| Refrigerant repair, other refrigerant | They multiply |
| Energy management | Acts on what all others leave |

## What excludes or needs what

| Rule | Reason |
|---|---|
| New boiler, or tuning and economizer of the old one | Their savings belong to the boiler that is replaced |
| Two variants of one measure at one site | One of them |
| Energy management needs meters that work by then | Nothing to manage without figures |
| Solar panels and collectors share the roof | Area |
| Solar power within the connection | kW |
| Days of standstill per year | Limit of the site, if it is entered |

Sites share only money. They share no energy.

## Unknown influence

A kind of measure that the model cannot place in the balance is not calculated at all (`NOT_MODELLED`, `UNKNOWN_MEASURE`). It is **never treated as independent**. If a person marks such a measure as "required", the whole plan stops.

## In the demonstration

| | tCO₂e in ten years |
|---|---|
| Sum of the twelve chosen measures, each alone | 11,861.2 |
| All together | **11,589.2** |
| Overlap | 272.0 |

The largest pair: boiler tuning and heat from waste water, 83.6 t. The page lists the pairs under "Cost curve". Pairs do not have to add up to the whole overlap, because three measures can overlap as well.

## What is not covered

The library knows the influences above. In a real plant there may be others: less waste heat from motors changes the air conditioning, for example. This one is left out, and nobody outside has checked whether another matters more. That is the work of an engineer on site.
