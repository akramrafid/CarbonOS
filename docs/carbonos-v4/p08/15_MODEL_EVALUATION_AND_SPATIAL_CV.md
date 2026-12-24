# 15. Model tests

Each plan was written before a result was seen and lies beside the result. All calculations ran on the laptop in minutes; no GPU, cloud or paid service was used.

## Land cover: own model rejected

**Question:** can a small model name the land cover of a 20 m pixel in a region it has never seen, better than simple rules and than a published map?

| | |
|---|---|
| Labels | Dynamic World expert consensus tiles, three experts per tile, CC BY 4.0 (doi 10.5281/zenodo.4766451) |
| Images | The Sentinel-2 scene of the same day for each tile. 239 tiles between 36° S and 36° N, 198 readable |
| Training | 188 tiles in 76 blocks of 10 × 10 degrees |
| Region kept aside | 84 to 96° E, 20 to 28° N: 8 tiles, **1 of them in Bangladesh**. Used once |
| Classes | Water, trees, low vegetation, wetland, cropland, built, bare |

### Choice, with whole blocks kept apart

![Agreement in training](evidence/plots/land-cover-training.svg)

| Method | Agreement | Mean F1 |
|---|---|---|
| Random forest (chosen) | 54.4 % | 0.488 (0.457 to 0.514) |
| Gradient boosting | 54.0 % | 0.486 |
| Fixed rules | 50.1 % | 0.417 |

### Why neighbouring pixels must not be split at random

The same model on the same sampled pixels, judged in two ways:

| | Blocks kept apart | Pixels split at random |
|---|---|---|
| Random forest, agreement | 47.2 % | 54.0 % |
| Gradient boosting, agreement | 46.6 % | **57.2 %** |

A random split would have promised up to 11 points too much.

### The region kept aside

![Agreement in the region kept aside](evidence/plots/land-cover.svg)

| | Agreement (95 %) | Mean F1 | Tile in Bangladesh |
|---|---|---|---|
| ESA WorldCover 2021 | **79.4 %** (70.9 to 86.2) | 0.514 | 78.5 % |
| Fixed rules | 58.4 % (46.6 to 71.0) | 0.418 | 29.6 % |
| Own random forest | 33.9 % (17.6 to 53.4) | 0.350 | 31.0 % |

| Class | Own model: precision, recall, F1, IoU | WorldCover: precision, recall, F1, IoU |
|---|---|---|
| Water | 0.87, 0.96, 0.91, 0.84 | 0.77, 0.93, 0.84, 0.72 |
| Trees | 0.68, 0.62, 0.65, 0.48 | 0.71, 0.98, 0.82, 0.70 |
| Low vegetation | 0.02, 0.20, 0.03, 0.02 | 0.11, 0.16, 0.13, 0.07 |
| Wetland | 0, 0, 0, 0 | 0, 0, 0, 0 |
| Cropland | 0.51, **0.06**, 0.11, 0.06 | 0.95, 0.74, 0.83, 0.71 |
| Built | 0.15, 0.76, 0.25, 0.14 | 0.83, 0.49, 0.62, 0.45 |
| Bare | 0.66, 0.40, 0.50, 0.34 | 0.76, 0.23, 0.35, 0.21 |

The model failed on cropland, the most common class of the region. **Decision: rejected and not part of the software.** The file with its numbers and the confusion matrices is in [result.json](evidence/landcover/result.json). It was not improved afterwards, because the region kept aside had then been seen.

**Limits:** eight tiles, one date each. WorldCover shows another year than the labels. A test in another year is not possible with these labels: **NOT EVALUATED**. The accuracy of any map in Bangladesh: **NOT EVALUATED**. The images were prepared with quality rules 1.0; the haze test came later.

Neural networks and pretrained encoders were not tried. A few hundred tiles of one date do not justify them, and there are no local labels to judge them.

## Other tests

| Test | Result | Document |
|---|---|---|
| Change map where nothing changed | Two failures, two corrections, then passed at new places; false marks of some percent remain possible | [05](05_LAND_COVER_AND_CHANGE_DETECTION.md) |
| Comparison plots without a project | False alarms 0 to 5.4 % | [08](08_CONTROL_MATCHING_AND_COUNTERFACTUALS.md) |
| Tree equations against weighed trees | Four usable, one refused | [06](06_FIELD_PLOTS_AND_BIOMASS_MODELS.md) |
| Biomass from images | **NOT EVALUATED.** No plots with position | [06](06_FIELD_PLOTS_AND_BIOMASS_MODELS.md) |
| Interval coverage with real plots | **NOT EVALUATED** | [07](07_BIOMASS_CHANGE_AND_UNCERTAINTY.md) |
| Errors by season, sensor and cloud | Only through the pairs of the change test. Otherwise **NOT EVALUATED** | |

## Running it again

```bash
python scripts/geo/landcover_fetch.py dw_expert_consensus_tiles.zip TILES
python scripts/geo/landcover_train.py choose TILES        # needs scikit-learn, which the service does not contain
python scripts/geo/landcover_train.py final TILES
python scripts/geo/matching_control.py fetch SEASONS && python scripts/geo/matching_control.py test SEASONS
python scripts/geo/allometry_test.py allom.xlsx inv.xlsx
python scripts/geo/change_control.py fetch PAIRS 4 && python scripts/geo/change_control.py test PAIRS 4
```
