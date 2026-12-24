# 05. Land cover and change

## Land cover

**The software shows the published ESA WorldCover map of 2021, not a model of its own.** An own model was trained, tested once in the region of Bangladesh, and rejected, because it was worse than the published map and worse than simple rules. Details: [15](15_MODEL_EVALUATION_AND_SPATIAL_CV.md).

WorldCover is shown as a published map with its year, licence and stated accuracy (76.7 % worldwide). Its accuracy in Bangladesh was not measured: **NOT EVALUATED**.

## What the change map says

It marks places where the reflected light changed by more than the two images differ anyway. It does not name a cause.

| Class | Meaning |
|---|---|
| Less green, more green | The index fell or rose clearly on land |
| Land to water, water to land | Open water in one image only. The tide may be the reason |
| Not confirmed | Marked in the first comparison, not in a second later image |
| Not comparable | Cloud, shadow or no data in one of the images. Never counted as "no change" |

**Method `geo-raster-1.2`:** the common shift between both images (light, haze, season) is measured with the median and taken off. A pixel is marked if it differs by more than three times the usual spread and by at least 0.15. Groups below five pixels (0.05 ha at 10 m) are left out. The limits are our own choice.

A comparison is refused for different satellites, different grids or dates in the wrong order. With less than 60 % comparable land it gives no hectares.

## The test where nothing should have changed

Two images of the same place, 5 to 15 days apart, in winter. Whatever the map marks is false or very short-lived. The plan of each test was written before its images were read.

| Test | Place | Result | Consequence |
|---|---|---|---|
| 1 | Mangrove, hill forest, farmland | **Failed.** Up to 19.9 % of the mangrove marked within 5 days | The delivered classification misses clouds. Haze test added (1.1) |
| 2 | Two other mangrove places, two forests | **Failed by its own condition.** 58 % of a dark mangrove became "water" under thin haze | New rule for water (1.2) |
| 3 | Hill forest, rain forest, island shore; a mangrove place that turned out to be open sea | Forests at most 0.49 % and 0.34 %. Shore up to 8.4 %, where water really moves. **The sea place says nothing; choosing it was a mistake** | Repeated for mangrove |
| 4 | Two places with 89 % and 86 % mangrove | Without a warning at most 0.88 % and 0.45 %; with a warning 1.4 % and 3.9 % | Method kept |

![Share of land marked as changed although little time passed](evidence/plots/change-negative-control.svg)

The new version was also run on the images of tests 1 and 2. This is **not** a new test, because these images had led to the change. Highest values: mangrove 2.2 % (warned) and 2.8 %, hill forest 4.7 % and 3.0 %. **So false marks of some percent without a warning remain possible.**

**Planted clearings** in 21 pairs of forest images: 539 of 539 squares of 30 m and larger were found, 1 of 190 squares of 20 m. The clearings were simulated by replacing pixels with the light of bare soil. Real damage, thinning, storm damage and slow decline were not tested: **NOT EVALUATED**.

## The warning

If two images differ so much that the limit has to rise above 0.15, the page says: "The two images differ widely". In tests 3 and 4 the highest values in mangrove came with this warning.

## The example coast

| Comparison | Less green | More green | Land to water | Water to land | Not confirmed | Not comparable |
|---|---|---|---|---|---|---|
| 21 Feb 2018 to 9 Feb 2026 | 23 ha | 10 ha | 7 ha | 19 ha | | 58 ha |
| The same, seen again on 10 Feb 2024 | **9 ha** | 7 ha | 7 ha | 0.2 ha | 33 ha | 62 ha |
| Landsat, 21 Jan 2001 to 15 Jan 2016 | 16 ha | 24 ha | 26 ha | 9 ha | | 0 ha |
| 21 Feb 2018 to 14 Jul 2024 (cloudy) | No hectares: too little to compare | | | | | |

How to read it: 9 ha are 0.6 % of 1,648 ha. The test above found up to 0.9 % between images only days apart. **The map shows where to look. It does not prove a loss of 9 ha.** A visit or a better image decides.

"Water to land" fell from 19 ha to 0.2 ha with the second image. Most of it was probably the tide.

Earlier commits of P08 contain other figures for this comparison (28 ha instead of 23 ha). They were made with version 1.0.

## Evidence

[Plans and results](evidence/change/), [program](../../../scripts/geo/change_control.py), [figures of the example](evidence/demo/figures.json).
