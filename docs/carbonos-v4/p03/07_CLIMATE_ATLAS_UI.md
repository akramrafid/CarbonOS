# 07. Climate Atlas

Only the interface changed. The satellite science belongs to P08.

## Before and after

| Before | Now |
|---|---|
| A small map between boxes | One map over the whole width, with one panel beside it, or below it on a phone |
| Layers, places and results in three places | The panel follows the place: facts, request, result, reading of one point |
| **Cells without a value were drawn as 0** | They stay empty, and the page says how many there are |
| Colours too close to each other at the light end | Ordered ramps from light to dark, checked for contrast |
| No way without a mouse | A list of places; arrow keys move the map, + and − zoom, and the reading uses the middle of the map |

The third line was a real error: a missing measurement looked like bare ground. The rules are in [mapShapes.js](../../../src/features/carbon-monitoring/mapShapes.js), the test is `atlasShapes.test.mjs`.

## What the page says

| Situation | On screen |
|---|---|
| Not signed in, or no satellite service | The map and the public facts about each place. The result area says that a sign-in is needed |
| Request running | "Waiting for the analysis server…". No figures and no moving "live" sign |
| Result | Value, range, satellite scenes with dates, source, model and what it was trained on |
| Estimate without a range | The page says that no range was given |
| Refused, unreachable, busy, failed, unreadable, empty or late answer | Seven different messages, never an old result |
| Background pictures missing | The outline of Bangladesh and its rivers stays, with a note |

The atlas is marked **Experimental** in the navigation and on the page. Biomass values are called model estimates. Nothing on the page is a carbon credit.

## Outside services

The background pictures come from Esri. Without a network they are missing and the page works on: outline, places and lists are part of the page. Real requests for satellite data need credentials that are not present here, so **results from the real service were NOT EVALUATED in P03**. The tests use answers in the real format that are marked as test data.
