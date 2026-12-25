# 08. Comparison plots: what would have happened anyway?

Implemented from the published text of **VM0047 v1.1, Appendix 1** (equations A1 to A8). Code: [geo_matching.py](../../../inference/esg_rag/geo_matching.py).

## Steps

| Step | Rule | From |
|---|---|---|
| Project plots | At least 30 | VM0047 |
| Possible comparison plots | Same administrative area, ecological region, ownership type and public programme, at most 100 km away, outside the project | VM0047, table A1 |
| A fact is not stated | **Refused.** It is not assumed to fit | Own rule |
| History | Index at three or more dates before the start | VM0047 |
| Choice | Nearest plots over all dates together, no plot used twice | VM0047 |
| Balance | Standardised difference at every date at most 0.25, otherwise refused | VM0047, A2 |
| Distance | Comparison plots nearer than a distance the user sets block the result, because the project may influence them | Own rule |
| Comparison | Slopes of both groups, test value 1.96. No clear difference means benchmark 1: nothing beyond the ordinary | VM0047, A5 to A8 |

The user provides the tables. CarbonOS does not search for comparison plots by itself, because ownership and programme cannot be seen from space.

## What the result does not say

- It compares a satellite index, not carbon.
- **It does not prove additionality.** A project may differ for reasons nobody recorded.
- Slope, height, soil and climate are not included. The user states where the table comes from.

## The test without a project

Hill forest in Bangladesh, Landsat, 2008 to 2025. In 300 random trials 30 plots were called "project" although there is none. A good method finds a difference in at most about 5 %.

![How often a difference is found where there is no project](evidence/plots/matching.svg)

| Plots | Neighbours | False alarms (95 %) |
|---|---|---|
| Close together, as in a real project | 1 | 2.3 % (0.6 to 4.0) |
| Close together | 5 | **5.4 %** (2.8 to 8.0) |
| Scattered | 1 | 0 % |
| Scattered | 5 | 0.7 % (0 to 1.6) |
| Close together, invented start in 2014 | 1 | 2.0 % (0.4 to 3.6) |

**Planted effect:** with 0.01 NDVI a year added to the project plots, the method found it in 96 % of the trials and measured 0.0101.

The form therefore starts with one neighbour. The plan was written before the images were read ([plan](evidence/matching/protocol.json), [result](evidence/matching/result.json), [program](../../../scripts/geo/matching_control.py)).

**Limits of this test:** one area, one land type, index only. Only 1 and 5 neighbours were tried. How strongly hidden differences act in a real project was not measured: **NOT EVALUATED**.

## What the software keeps

Settings, number of plots, hash of both tables, reasons for left-out plots, balance before and after, slopes and test value, as a stored result that cannot be changed.
