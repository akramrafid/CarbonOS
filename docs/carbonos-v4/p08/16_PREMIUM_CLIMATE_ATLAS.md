# 16. The Earth Observatory

The old Climate Atlas was replaced. The new page has four views: **Atlas, field records, evidence, methods and tests**.

![What changed between two dates](evidence/screens/change-en-light-1440.png)

| Picture | English | Bangla |
|---|---|---|
| One date | [light](evidence/screens/atlas-en-light-1440.png) | [dark](evidence/screens/atlas-bn-dark-1440.png), [phone](evidence/screens/atlas-bn-light-390.png) |
| Two dates | [light](evidence/screens/compare-en-light-1440.png) | |
| What changed | [light](evidence/screens/change-en-light-1440.png) | [phone](evidence/screens/change-bn-light-390.png) |
| A cloudy date | [light](evidence/screens/clouds-en-light-1440.png) | |
| Field records | [light](evidence/screens/field-en-light-1440.png) | [phone](evidence/screens/field-bn-light-390.png) |
| Evidence and steps | [light](evidence/screens/evidence-en-light-1440.png) | [dark](evidence/screens/evidence-bn-dark-1440.png) |
| Methods and tests | [light](evidence/screens/methods-en-light-1440.png) | |

The pictures were taken without a network, so the background map is plain.

## What the Atlas offers

| Function | How |
|---|---|
| Site | List of the organization's sites; register a new one by clicking corners, typing them or loading a GeoJSON file |
| One date | Time line with slider and arrows. Cloudy dates stay visible and are marked |
| Layers | Natural colour, infrared, six indices, usable pixels, WorldCover 2021 |
| Two dates | Divider, by mouse, finger or keyboard, with its share in words |
| What changed | Classes in hectares, second later image as a check, warnings, save as a result |
| One place through time | Click, or read the middle of the map |
| Field markers | Only for people who may see positions |
| Origin | Drawer with date, product, licence, hash and "Check again" |
| Evidence | Ladder of 13 steps, results, summaries as JSON and CSV, comparison plots |
| Methods | Formulas, limits, tests with their failures, register of methodologies |

## States that are not a picture

| State | What appears |
|---|---|
| No image for this site | Outline and a search in the archives |
| Too cloudy | The image, the words "Too cloudy for figures", no figure. The layer "Usable pixels" shows which parts can be used |
| No permission for the place | Name and area, reason, no map |
| Archive does not answer | Message with the reason, "Try again" |
| No WebGL, or data saving | The same images without a map |
| No network | Stored images, plain background, no search |

Where a layer has no value, it is hatched. Missing pixels are never green and never zero. No heat map, no glow, no invented image.

## Look

The design system of P03 is unchanged: same type, colours, spacing and buttons. The map takes the width; figures stand beside it on a wide screen and below on a phone. The colours of each layer come from the service together with the legend, so that picture and legend cannot differ. The colours of the change map can be told apart with red-green blindness (smallest difference 9.1, needed 8, OKLab × 100), and every class is also named with its hectares. The first version did not pass: red for loss and green for gain differed by 1.2 only. This was found while writing this document, not by a test.

## Access

| | |
|---|---|
| Keyboard | All functions, including the divider, the time line and reading a place |
| Screen reader | Each picture has a sentence with site, layer and date; figures are also a table |
| Automatic check (axe, WCAG 2.2 AA) | No fault in Atlas, form, field and methods |
| Contrast | All pairs at least 4.5 : 1 |
| Phone, 390 px | No sideways scrolling |
| Real screen reader, real phones | **NOT EVALUATED** |
| Judgement of the design by a person | **NOT EVALUATED.** All visual review was by the author of the changes |

## What was left out

A 3D globe, animation between dates and a live world map. An animation would show states between two dates that nobody observed.
