# 13. Evidence and origin of every result

## Two tables

| Table | Holds |
|---|---|
| `esg_geo_record` | Sites, images, results, field records, summaries. Each change is a new version |
| `esg_geo_review` | What a person decided about one version |

Both accept new rows only. Changing or deleting a row is refused by the database itself. They are separate from the greenhouse-gas ledger, which does not read them, and from a registry of credits, which does not exist.

## Classes of data

| Class | Example |
|---|---|
| Statement | Outline of a site |
| Public observation | Satellite image |
| Published map | WorldCover |
| Derived | Change map, comparison plots, summary |
| Field record | Tree plot, water level |

Each row also says whether it belongs to the fictional demonstration.

## States

Received → processed → quality passed or failed → result made → review requested → reviewed → **accepted internally** → externally verified. Also: rejected, replaced by a newer version.

| Rule | Enforced |
|---|---|
| Nobody decides about their own record | Service and database |
| Each step follows the one before | Service |
| **"Externally verified" needs the name of the outside body and its document, accepted by a second person** | Service and database |
| Only a summary can be externally verified, and never a demonstration | Service |
| Internal acceptance is never called verification | Texts and tests |

No record was ever externally verified.

## Working a result out again

A stored result keeps its input numbers, the hashes of the images, the hash of the outline and the version of the method. "Check again" calculates it anew and answers: the same, different, method changed, outline changed, or record damaged. **It never changes the stored result.** When the method went from 1.0 to 1.2, older results were not touched; a check says "the method has a newer version".

For a summary only the curve of plant green is worked out again. Change maps have their own check.

## From an image to a credit

| # | Step | How it is met |
|---|---|---|
| 1 | Boundary | No overlap with another own site |
| 2 | Land rights | Document, accepted by a second person |
| 3 | Methodology | In force and made for this land |
| 4 | Observations | Two comparable dates |
| 5 | Field plots | Accepted plots |
| 6 | Biomass model | Passed the test at new places, intervals honest |
| 7 | Increase | Difference above its uncertainty, correlation known |
| 8 | Comparison | Matched plots, clear difference |
| 9 to 11 | Additionality, leakage, permanence | Documents, accepted |
| 12 | Independent verification | **Outside CarbonOS** |
| 13 | Issued by a registry | **Outside CarbonOS** |

The list is worked out in the service ([geo_gate.py](../../../inference/esg_rag/geo_gate.py)), not in the page. The field for tonnes is always empty. If all own steps are done, the answer is "outside review can begin", and still **NOT CREDITABLE**.

## Summary

A snapshot of images with credits and hashes, curve, results, field records, missing steps and methods. As JSON or CSV. It contains the rounded position of the site (0.01 degrees, about 1 km), never the outline. Example: [JSON](evidence/demo/monitoring-summary.json), [CSV](evidence/demo/monitoring-summary.csv).
