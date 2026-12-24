# 06. Field plots and biomass

**CarbonOS shows no biomass map.** An image gives an index of green leaves. Turning it into tonnes needs a model that was tested against measured plots at other places. No such plots with position and date were available for Bangladesh. The state is **NOT ESTIMABLE**, and the page says what is missing.

## What a plot record contains

Position, date, surveyor, nested circles with their areas and size limits, and for each tree species, diameter, height and wood density. Photos and documents can be attached. A plot counts only after a second person accepted it.

The service calculates dry biomass above ground in tonnes per hectare. Each tree counts for the circle in which trees of its size were searched. If a tree has no fitting circle, a missing height or a size outside the range of the equation, **the whole plot gives no result** and names the reason.

## Which equation

Equations were compared with 77 weighed trees from the Sundarbans that had not been used to make them ([data](https://doi.org/10.5281/zenodo.5544398), CC BY 4.0).

![Tree equations against weighed trees](evidence/plots/tree-equations.svg)

| Equation | Needs | Total mass, error (95 %) | Error of one tree | Offered |
|---|---|---|---|---|
| Mahmood et al. 2019 | Diameter, height, density | +1.0 % (−4.7 to +6.8) | 30 kg | Yes, recommended |
| Mahmood et al. 2019 | Diameter, height | −0.8 % (−8.3 to +7.6) | 42 kg | Yes |
| Mahmood et al. 2019 | Diameter | +1.3 % (−10.2 to +14.0) | 66 kg | Yes |
| Chave et al. 2014 | Diameter, height, density | −6.4 % (−11.6 to −1.0) | 31 kg | Yes |
| Komiyama et al. 2005 | Diameter, density | **+63.5 %** (+48.6 to +78.7) | 178 kg | **No** |

Komiyama 2005 is widely used for mangroves. Here it would have overstated the mass by more than half. This is why an equation may not be picked by name.

**Limits:** the equations are for trees of the Sundarbans. For hill forest, homestead trees or plantations they were not tested. Goran, with 2,236 of the 9,273 trees in the inventory below, has no weighed tree in the test.

## A real inventory

From the same data set: 140 plots with 9,273 trees. Mean 133.5 t/ha ± 9.7 (95 %, sampling only). The three salinity zones differ: 166, 141 and 94 t/ha. About 5 % of the mass is of species without a test.

The published file has **no coordinates and no dates**. It can therefore not be used to test a satellite model. It is not shown as data of any customer.

## The test a model has to pass

| Requirement | Limit | Origin |
|---|---|---|
| Accepted plots with position | At least 30 | Own limit, the same number as in VM0047 |
| Plot and image at most 12 months apart | 12 months | Own limit |
| Test at places the model has not seen | Whole blocks of 5 km left out, at least 5 blocks | Own limit |
| Better than the simple mean | Skill above 0 at new places | |
| Stated intervals are honest | 90 % intervals contain between 85 and 95 % of the plots, judged with the uncertainty of this share | P08 specification |
| Only real plots | Generated or demonstration plots never pass | |

With few plots the coverage cannot be decided. The answer is then "not decided", not "passed". The page also shows whether errors cluster in space and which range of index values the plots cover.

This test runs in the software. **It has never been passed with real data.** Bias, error, interval coverage, errors by forest type and plot size for Bangladesh: **NOT EVALUATED**.

## GEDI

A GEDI value is the output of a model for a circle of about 25 m. It is treated as "modelled", never as a field measurement. The rules for its quality flags follow the algorithm document (sensitivity above 0.98 as for evergreen broadleaf forest in South Asia, no water, inside the training range). No GEDI data were read. Nothing is filled in between footprints.

## From biomass to carbon

- Five pools stay apart: trees above ground, roots, dead wood, litter, soil. A pool without its own estimate is listed as "not estimated" and not added.
- **There is no built-in carbon share.** The user enters it with its source. The IPCC pages could not be read automatically, so CarbonOS does not quote a value from memory.
- CO₂ equivalent is carbon × 44/12.
- The answer always says: "stock at one date, not a removal".
