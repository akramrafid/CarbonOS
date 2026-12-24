# 07. Change of biomass and its uncertainty

**There is no biomass change for any real place in CarbonOS.** The rules below are in the code and tested with worked examples. They wait for real, repeated plots.

## When a difference is allowed

Both estimates need a date, a mean, a standard error, a method, an outline and a unit. The difference is refused if

- the dates are in the wrong order,
- the methods differ (another equation or another version of a model),
- the outlines differ,
- the units differ.

## Errors that belong together

Two estimates of the same model share part of their error. The uncertainty of the difference is

> √(a² + b² − 2·r·a·b)

with the two standard errors a and b and the correlation r of their errors.

| r | a = b = 10 t/ha gives | Meaning |
|---|---|---|
| 0 | 14.1 | Independent errors |
| 0.8 | 6.3 | Mostly shared errors |
| Not known | 14.1, **marked as "correlation not known"** | The step "proven increase" on the way to a credit then stays open |

Adding both intervals would be too wide. Treating them as independent without saying so would be wrong in either direction.

## Words used

| Output | Meaning |
|---|---|
| Change and interval | Difference of two estimates |
| "Different from zero" | The 95 % interval does not contain zero |
| Never shown | "Removal", "captured carbon", "credit" |

## Not evaluated

| Question | State | What is needed |
|---|---|---|
| Accuracy of a change in Bangladesh | **NOT EVALUATED** | The same plots measured twice, some years apart |
| Interval coverage for a change | **NOT EVALUATED** | The same |
| Correlation of errors between dates | **NOT EVALUATED** | Repeated plots, or the published error model of an equation |
| Errors by forest type and plot size | **NOT EVALUATED** | Several forest types |

The change of an index ([05](05_LAND_COVER_AND_CHANGE_DETECTION.md)) is something else. It has no tonnes.
