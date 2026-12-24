# 04. Clouds, seasons and time

## What counts as usable

| Class | Rule | Used in figures |
|---|---|---|
| Clear ground, water | Class of the product | Yes |
| Cloud, thin cloud | Class of the product, **and** a haze test: blue − 0.5 × red − 0.08 > 0 (Zhu and Woodcock 2012) | No |
| Cloud shadow, snow, no data | Class of the product | No |
| Near cloud or shadow | Two pixels (40 m, Landsat 60 m) around both | No |

**Why the extra test:** the classification delivered with Sentinel-2 sometimes misses whole clouds. In the scene of 12 December 2023 over the Sundarbans clouds were marked as bare ground, and the first version of the change map reported them as change. The haze test was published for light at the top of the atmosphere; here it is applied to surface light, which is our own choice. It also removes some bright sand.

A date with less than 60 % usable land gives no figure. In the example coast this is the image of 14 July 2024 with 50 %. The page keeps the date in the time line, marked "Too cloudy for figures", and leaves a gap in the curve.

## Indices

| Index | Formula | Resolution (Sentinel-2) | It is not |
|---|---|---|---|
| NDVI | (NIR − red) / (NIR + red) | 10 m | Biomass. It stops rising in dense forest |
| EVI2 | 2.5 (NIR − red) / (NIR + 2.4 red + 1) | 10 m | Biomass |
| NDWI | (green − NIR) / (green + NIR), McFeeters 1996 | 10 m | Proof of irrigation |
| MNDWI | (green − SWIR1) / (green + SWIR1), Xu 2006 | 20 m | Proof of irrigation |
| NDMI | (NIR − SWIR1) / (NIR + SWIR1) | 20 m | Soil moisture |
| NBR | (NIR − SWIR2) / (NIR + SWIR2) | 20 m | Proof of fire |

**Open water:** (MNDWI > NDVI or MNDWI > EVI2) and EVI2 < 0.1, after Zou et al. 2018, with EVI2 in place of EVI. The simpler rule MNDWI > 0 took dark mangrove under haze for water ([05](05_LAND_COVER_AND_CHANGE_DETECTION.md)).

## Time

- Two dates are compared only for the same satellite, the same grid and the right order.
- If the dates lie more than 45 days apart within the year, the page warns that the seasons differ.
- The curve shows measured dates as points. Nothing is drawn between them as if it were known.
- Sentinel-2 and Landsat stand in one table but are not compared pixel by pixel, because their bands differ.
- The tide at the moment of the image is not known. For coasts this warning always appears.

A median over several scenes exists in the code (`composite`) and was used for the matching test. The page shows single dates only.

## Example coast, NDVI of the land

| Date | Satellite | Usable | Mean NDVI |
|---|---|---|---|
| 21 Jan 2001 | Landsat 5 | 100 % | 0.69 |
| 15 Jan 2016 | Landsat 8 | 100 % | 0.68 |
| 21 Feb 2018 | Sentinel-2 | 98 % | 0.75 |
| 11 Feb 2020 | Sentinel-2 | 98 % | 0.81 |
| 15 Feb 2022 | Sentinel-2 | 97 % | 0.82 |
| 10 Feb 2024 | Sentinel-2 | 97 % | 0.82 |
| 14 Jul 2024 | Sentinel-2 | 50 % | **No figure** |
| 16 Dec 2024 | Sentinel-2 | 98 % | 0.83 |
| 9 Feb 2026 | Sentinel-2 | 97 % | 0.80 |

The step from 2016 to 2018 is a change of satellite. It must not be read as growth.
