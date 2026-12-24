# 02. Satellite data: where it comes from

Every image in CarbonOS is a genuine public observation, read from an official or officially mirrored archive. If an archive does not answer, the page says so and shows no image.

## Sources in use

| Source | What | Read from | Resolution | Terms |
|---|---|---|---|---|
| Copernicus Sentinel-2 Level-2A | Surface reflectance, 7 bands and scene classification | Earth Search catalogue (Element 84), files in AWS Open Data | 10 m and 20 m | Free and open under EU law. Credit: "Contains modified Copernicus Sentinel data [year]" |
| Landsat Collection 2 Level-2, tier 1 | Surface reflectance, 6 bands and quality bits | Microsoft Planetary Computer | 30 m | Attribution requested. The catalogue's licence field only says "proprietary"; the pages of USGS could not be read automatically |
| ESA WorldCover 2021 v200 | Published land-cover map | AWS Open Data | 10 m | CC BY 4.0 (doi 10.5281/zenodo.7254221) |

No account, key or payment is needed for any of them.

## Sources not in use

| Source | State |
|---|---|
| NASA GEDI L4A (biomass from laser footprints) | **NOT EVALUATED.** Needs an Earthdata account. The rules for its quality flags are written and tested with example values only |
| Sentinel-1 radar | **NOT EVALUATED.** Useful under clouds and for flooded fields; needs its own processing and test |
| Copernicus elevation model | Reachable, not read. Slope and height are therefore missing in the matching of plots |
| Dynamic World | Not compared: the labels used for the test were made to test it |

## What is stored with every image

Mission, sensor and platform, product number and level, date and time, processing baseline, projection, grid and resolution, bands with their addresses, cloud share and sun height, usable share inside the site, licence and credit, time of download, hash of the numbers, hash of the file, hash of the site outline, and version of the method. The page shows them under "Where this image comes from", and "Check again" compares the stored file with its hash.

## What leaves the service

| Receiver | Gets | Does not get |
|---|---|---|
| Catalogue | A box rounded outwards to 0.05 degrees (about 5 km), dates, cloud limit | Outline, name of site, person or organization |
| Archive | Requests for parts of a public file. They show roughly which part of an image is read | The same |
| Esri, background of the map | Map squares near the place on the screen | Names, outline, position of records |

**The background of a private site is loaded only when somebody asks for it.** Public example areas load it at once. Without a network it is never asked for.

## When something goes wrong

| Case | Answer |
|---|---|
| No answer, or a fault of the archive | Three tries with growing pauses, 20 seconds each, then a message with the reason |
| "Too many requests" | Waits as long as the archive says, at most 20 seconds |
| A part of a band is missing | Nothing is stored |
| Bands on different grids, unknown projection, rotated image, other resolution | Refused |
| The catalogue points to an unknown server | Refused. Only five named hosts are ever contacted, and redirects are not followed |
| Live downloads switched off (`ESG_GEO_LIVE=false`) | Stored images still work. New ones are refused with this reason |

## Two traps in the Sentinel-2 archive

1. **Brightness offset.** Products since January 2022 carry an offset of −1000. The archive has usually taken it off already but still lists it. Taking it off twice makes every newer image darker. The service reads the note, then compares it with the pixels. Scenes where both disagree are refused, for example `S2B_45QYE_20250214_0_L2A`. In doubt a good scene is refused as well.
2. **The same day twice.** A scene can be delivered in several versions. The newest counts, and one day counts once.

## Lists with hashes

- [source-manifest.json](evidence/source-manifest.json): archives, the ten stored scenes with hashes, test data, methodologies.
- [tiles.json](evidence/landcover/tiles.json): the 239 label tiles and their scenes.
- The registry of methodologies is also shown in the product under "Methods and tests".

Checked on 25 December 2026.
