# 06. Emission factors

Code: [`factor_service.py`](../../../inference/esg_rag/factor_service.py).

## Life of a factor

```
DRAFT --second person--> APPROVED --newer version--> SUPERSEDED
   \--second person--> REJECTED \--request + second person--> RETIRED
```

| Step | Rule |
|---|---|
| Draft | One person enters the value with its source |
| Decision | A different person approves or rejects. The database refuses the same person too |
| After the decision | Never edited. A change is a new version |
| New version | Replaces the older one if it covers all of its dates. Otherwise both stay valid, each for its own dates |
| Retirement | One person asks, with a reason. Another confirms |
| After retirement | New calculations stop with `FACTOR_RETIRED`. An older version does **not** come back by itself |

Before a decision, the page shows **where the factor is used** and **what would change** in each open period.

## What every factor keeps

Identifier and version, family, source, source version, document link, page and checksum, how the source calculated it, region, dates, unit, greenhouse gases and GWP basis, class of origin (published, derived, synthetic), uncertainty and its source, stated correlations, and who approved or retired it, when and why.

## Locked reports do not change

A locked report stores the version and value of every factor it used. Tests retire and replace a factor after a lock: the report keeps the same bytes and the same checksum, and still recalculates to the same figures.

## The Bangladesh rule

| Situation | Result |
|---|---|
| Real organisation, no approved grid factor | No Scope 2 figure. The period cannot be locked |
| Bangladesh grid factor without document link, page and checksum | `FACTOR_EVIDENCE_MISSING`. The period cannot be locked |
| Synthetic or test factor in a real organisation | Refused |
| The Shapla Textiles demonstration | Keeps its synthetic factor (0.64 kg/kWh), marked as synthetic on every page and in the report |

**There is still no approved Bangladesh grid factor in CarbonOS (B-05).** Real reports for Bangladesh stay blocked until somebody supplies one with its document. No value was invented to get around this.

## Rate limits

Calculation and impact assessment are limited to 60 requests a minute for each person. Demonstration sessions keep the limit from P01.

## Tests

`FactorLifecycleTest` (13 tests), `test_factor_versions_and_decisions_are_single`, `test_every_run_uses_one_version_of_a_factor`, and the browser journeys for retirement and for the Bangladesh rule.
