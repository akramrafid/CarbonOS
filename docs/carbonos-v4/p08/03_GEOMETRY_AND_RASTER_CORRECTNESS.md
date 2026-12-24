# 03. Outlines, areas and pixels

Code: [geo_shapes.py](../../../inference/esg_rag/geo_shapes.py), [geo_raster.py](../../../inference/esg_rag/geo_raster.py).

## Outlines

A wrong outline is refused with a reason. It is never repaired in silence, because a repaired outline is a different piece of land. No message contains a coordinate.

| Case | Answer |
|---|---|
| The line crosses itself | Refused |
| Latitude and longitude swapped | Recognised for places in Bangladesh and for impossible values, refused with a hint |
| Numbers that are not degrees, without a projection | Refused: "State the projection" |
| Another known projection is named | Converted |
| Holes, several parts | Supported, holes are taken out |
| Smaller than 0.02 ha (two pixels) or larger than 20,000 ha | Refused |
| More than 2,000 corners | Refused, before anything is calculated |
| Across the 180th meridian | Refused: not supported |
| The same land as another site of the organization | Refused |
| Overlap with another site of the organization | Allowed and shown; it blocks the first step to a credit |
| Overlap with land of **another** organization | **Not checked and not reported.** An answer would reveal somebody else's land |

## Area

Hectares are measured on the WGS84 ellipsoid with geodesic edges. Pixels are never counted as hectares: each pixel counts with the share that lies inside the outline, and the sum is scaled to the area on the ellipsoid. All classes of a map therefore add up to the area of the site. For the example coast this is 1,648 ha.

## Pixels

| Rule | How |
|---|---|
| Resolution stays as delivered | 20 m bands are never refined. An index that needs one is calculated at 20 m, with the 10 m bands averaged. The result states its resolution |
| Repeating a coarse pixel | For masks and classes only. It adds no detail |
| Missing stays missing | No filling, no zero. An average with one missing pixel is missing |
| Units | Stored numbers become reflectance with scale and offset of the product. Impossible values are missing |
| Alignment | Two images are compared only on the same grid. No image is shifted or resampled. If the archive delivers another tile, the pair is refused |
| Edge | The share of an edge pixel is exact |

## Limits

- The software cannot see whether an image lies some metres beside the truth. ESA states a typical error of a few metres for Sentinel-2; it was not measured here.
- WorldCover has a grid in degrees. Its hectares are scaled with the area of the site, not pixel by pixel. Within a site of this size the difference is below 0.1 %.
- A site is one window in one projection. Very long sites have to be divided.

## Tests

Known areas (one degree at the equator: 12,308.8 km²), swapped and broken outlines, holes, exact shares, sums, rotated and foreign images, missing pixels: [test_geo_core.py](../../../tests/test_geo_core.py). A second program with its own formulas compares projection, area, shares and indices: [20](20_INDEPENDENT_NUMERICAL_VERIFICATION.md).
