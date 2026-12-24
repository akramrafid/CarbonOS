# 20. Calculated a second way

"Independent" means here: **a second program**, written in another way, by the same author. A person from outside has not checked it.

## What was compared

| | Service | Second program |
|---|---|---|
| File | `geo_shapes.py`, `geo_raster.py`, `geo_biomass.py`, `geo_matching.py` | [geo_reference.py](../../../tests/validation/geo_reference.py) |
| Libraries | numpy, shapely, pyproj, OpenCV | **None.** Plain Python; the stored image files are read byte by byte |
| Position on the ground | PROJ | Series of Krüger |
| Area | Geodesic area | Equal-area cylinder |
| Share of an edge pixel | shapely | Clipping by Sutherland and Hodgman |
| Matching | Assignment by Jonker and Volgenant | Shortest paths by Bellman and Ford |

Tests: [test_esg_p08_reference.py](../../../tests/test_esg_p08_reference.py), 16 tests.

| Part | On what | Result |
|---|---|---|
| Area of the site, usable share, water, clouds | The genuine stored images, for two shapes | Area within 0.01 %, classes within 0.01 ha |
| Average NDVI and its spread on every date | The same | Agree to 0.00002 |
| Change between dates, with and without a second later image | The same, class by class, for two shapes | Within 0.06 ha: at most six pixels lie so close to a threshold that rounding decides |
| Published map, values of single pixels | The same | Agree |
| Formulas of the six indices | By hand | Agree |
| Position in UTM | 200 random places in Bangladesh | Within a millimetre |
| Tree plots with two circles, mean, interval, carbon, CO₂ | Worked examples | Agree |
| Change with errors that move together | Worked examples | Agree |
| Comparison plots: choice, weights, balance, slopes | Random examples | Agree |
| Agreement figures of the land-cover test | From the stored tables of counts | Agree |
| No training tile lies in the region kept aside | List of tiles | None |

## Cases made to mislead

| Case | Expected and found |
|---|---|
| A gap in the image | The area of the figure becomes smaller. It does not become greener |
| The same haze over everything | No change |
| Forest under thin haze | Neither water nor clear |
| A small circle inside a large one | Small trees count only for the small circle |
| Comparison plots that do not fit | Refused |

## Would an error be noticed?

[geo_planted.py](../../../tests/validation/geo_planted.py) puts one error at a time into a copy of the service and runs the tests.

| | |
|---|---|
| First run | 32 of 36 noticed. Tests were missing for the rest |
| After adding them, and two more errors | **38 of 38** |

Among them: every area 0.05 % too large, edge pixels counted whole, thin cloud used as ground, the brightness offset ignored, missing light read as black, loss and gain exchanged, two satellites compared, a density in the wrong unit, a carbon fraction nobody gave, "creditable" instead of "not creditable".

## Where the two programs share something

- The same author, and so perhaps the same misunderstanding of a source.
- The same stored images. If something was read wrongly from the archive, both programs would have the same error.
- The thresholds. Whether 0.15 is a good threshold is a question for the tests in [05](05_LAND_COVER_AND_CHANGE_DETECTION.md), not for this comparison.

## Not verified

| | |
|---|---|
| Interval coverage with real plots | **NOT EVALUATED.** No repeated plots |
| Biomass from images | **NOT EVALUATED** |
| Accuracy of the maps in Bangladesh | **NOT EVALUATED** |
| Method by a specialist | Open |
