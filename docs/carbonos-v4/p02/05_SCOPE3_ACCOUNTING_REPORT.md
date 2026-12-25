# 05. Scope 3

Code: [`scope3.py`](../../../inference/esg_rag/scope3.py). Basis: GHG Protocol Corporate Value Chain Standard and its Technical Guidance.

**CarbonOS does not calculate a complete Scope 3 inventory by itself.** It adds up what an organisation has recorded and approved, and lists what is missing.

## What counts

| Record | In the total | Shown |
|---|---|---|
| Approved | Yes | Yes |
| Draft or submitted | No | As waiting. The period cannot be locked |
| Rejected | No | In the history |
| Excluded by a second person, with a reason | No | In the report, with the reason |
| Category without a record | No | `NOT_RECORDED`, not zero |

## Rules

| Rule | Detail |
|---|---|
| Share | A record at a facility takes that facility's share on its dates, as in Scope 1 and 2. A record for the whole organisation is taken in full; under equity share it must say how the share was applied |
| Boundary | Categories 8, 13, 14 and 15 refuse a facility inside the boundary, because it is already in Scope 1 and 2 |
| Factor | An approved factor from the register, or a typed factor with its source. **There are no default values, for Bangladesh or any other country** |
| Units and dates | The unit must fit the factor. The dates must lie inside the period and the factor's validity |
| Duplicates | The same activity with overlapping dates is refused, also after a rejection and when sent twice at once |
| Sums | The categories add up to the organisation's total, exactly |

## Category 3: energy before it reaches the site

Category 3 is calculated from the approved fuel and electricity records, with approved factors for upstream emissions and for grid losses. Those factors must exclude combustion, which is already in Scope 1 or 2.

Energy without such a factor is listed as a gap. If somebody also types in Category 3 by hand, the report blocks.

The published example "Company A" (Technical Guidance, Example 3.1):

| | Expected | Result |
|---|---|---|
| Upstream emissions of electricity | 740,000 kg | 740,000 kg |
| Grid losses | 404,175 kg | 404,175 kg |
| Upstream emissions of heat | 2,500 kg | 2,500 kg |
| **Total** | **1,146,675 kg** | **1,146,675 kg** |

## Cases tested

Operational control, financial control, equity share, several sites, a site held in part, sums by category, duplicates, a missing factor, a withdrawn factor, a period that crosses a factor change, waiting and approved records. Tests: `Scope3Test` in `test_esg_p02_governance`, `ScopeThreeContract` in `test_esg_p02_contracts`, cases `S01` and `S02` of the separate calculation.

## Limits

- Completeness depends on the people who enter the records.
- Purchased goods, transport and the other categories need activity data and factors that the organisation provides.
- Two records that describe one purchase in different words are not recognised as duplicates.
