# 08. The cost curve

"Cost per tonne" is: present value of all costs less all savings, divided by the tonnes avoided over the plan. Negative means that the savings are larger than the costs.

## Two lists, because one would mislead

| List | Question | Do the parts add up? |
|---|---|---|
| **Alone** | What does this measure do if it is the only one? | No. The overlap is counted twice |
| **In the plan** | What does it add after the cheaper ones? | **Yes, exactly** to the plan |

Order in the second list: cheapest first, site by site, never before a measure it needs. Another order would give other parts and the same sum. The page says which order it is.

| Demonstration | tCO₂e in ten years |
|---|---|
| Sum of "alone" | 11,861.2 |
| Sum of "in the plan" | 11,589.2 |
| The plan | 11,589.2 |

## Examples from the demonstration, invented costs

| Measure | Alone | In the plan | BDT per tonne, in the plan |
|---|---|---|---|
| Insulation | 1,424.8 t | 1,424.8 t | −7,794 |
| Boiler tuning | 775.6 t | 710.0 t | −6,652 |
| Heat from waste water | 3,100.8 t | 3,017.2 t | −4,548 |
| Solar heat | 1,679.5 t | 1,634.3 t | +6,975 |
| Meters | 0 t | 0 t | Not defined |
| Rooftop solar, spinning mill | 7,340.0 t | Not chosen | – |
| Heat pump | 834.8 t | Not chosen | – (alone +39,506) |

Meters avoid nothing by themselves and have no cost per tonne. The page writes that and draws no bar.

## Why the curve does not choose

**For measures with a negative cost, the order of the curve means little.** A small saving divided by few tonnes can look better than a large saving with many tonnes. This is known in the literature (Taylor 2012; Kesicki and Ekins 2012; of both only the abstracts were read). So:

- the solver never uses the curve;
- the page puts a warning beside it;
- the curve shows interactions, the budget and lead times only through the plan it belongs to.

An example is in the table of [05](05_OPTIMIZATION_MATHEMATICS.md): the plan for 90 million contains rooftop solar at −2,108 BDT per tonne and leaves out condensate return at −5,543.

## Checks

| Check | Result |
|---|---|
| Parts of the second list add up to the plan | Equal to the gram, in the suite |
| Each value "alone" against the second program | Equal |
| Zero, negative and undefined costs | Tests in both programs and in the browser |
