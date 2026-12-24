# 00. Executive summary

CarbonOS 4.0, phase P08: what can be seen from space and measured on the ground, how sure it is, and what is missing before anybody may speak of carbon.

## Verdict: **CONDITIONAL PASS**

The Earth Observatory works and is tested with **genuine satellite images**. **It shows no tonnes of carbon and no credits.** Nobody has measured trees for it, no specialist has checked it, and no real project or farmer has used it.

**P01 remains BLOCKED. P02 to P07 remain CONDITIONAL PASS.** The most urgent: the old OpenWeather and Blynk keys are still in the public history and must be replaced.

| Question | Answer |
|---|---|
| Are the images real? | Yes. Sentinel-2 and Landsat, with date, number, licence and hash. The ten of the demonstration are stored, not live |
| Does it measure carbon? | **No.** An index of green is not biomass. A model needs measured plots in the region; there are none |
| Can it say that forest was lost? | It marks places to look at. In tests some percent of the marks were false, and the cause is never visible |
| Did our own land-cover model work? | **No.** 34 % agreement in a region it had not seen; a published map reached 79 %. It was thrown away |
| Can it issue or promise credits? | **No.** The service refuses it, not only the page |
| What about the old carbon figures of the Climate Atlas? | They came from made-up training data. They were removed |
| Does a farmer see earnings? | No. There are none to show |
| Who sees where a farmer's land is? | Only people of the same organization who record or review |
| Does it work without a network? | The demonstration does. Field records can be saved offline and sent later |
| Did it cost anything? | No paid service, no GPU, no cloud |
| Is it ready for paying customers? | **No** |

## Each capability on its own

| Capability | Class |
|---|---|
| Reading Sentinel-2 and Landsat | Working with public archives |
| Areas, quality, indices | Verified internally by a second program |
| Change between dates | Working; false marks measured; no real clearings to test with |
| Land cover | Published map only; own model **rejected** |
| Tree equations | Four tested with weighed mangrove trees |
| Biomass and carbon from images | **NOT EVALUATED**, not offered |
| Comparison with control plots | Verified internally; no real project |
| Rice, mangroves, biochar | Collects evidence; no carbon figure |
| Radar, elevation, GEDI | Not connected |
| Summaries, exports | Working; can be worked out again |
| Carbon credits | **BLOCKED** |

"Verified internally" means tested by the team that built it.

## The demonstration

A public coast in the Sundarbans, 1,648 ha. Eight years apart, one image pair marks 23 ha as less green. After a check with a third image 9 ha remain, which is no more than the false marks in the tests. The page then says 2 of 13 steps are done and "Not creditable". That refusal is the point of the demonstration.

## What the owner has to do

1. Replace the exposed keys (P01).
2. Find a forestry partner who measures at least 30 plots, with position and date.
3. Name a remote-sensing specialist and a carbon specialist from outside.
4. Decide which comes first: forest, mangrove or rice. Each needs its own evidence and method.
5. Have the Bangla texts read by a fluent person, and the field page tried by farmers.

All open conditions of the eight phases: [22](22_P08_ACCEPTANCE_REPORT.md).

## Where to read more

| | |
|---|---|
| [01](01_BASELINE_AND_SATELLITE_AUDIT.md) Starting point | [13](13_DMRV_EVIDENCE_AND_PROVENANCE.md) Evidence and origin |
| [02](02_EARTH_OBSERVATION_DATA_SOURCES.md) Sources and licences | [14](14_GEOSPATIAL_SECURITY_AND_PRIVACY.md) Security and privacy |
| [03](03_GEOMETRY_AND_RASTER_CORRECTNESS.md) Shapes and pixels | [15](15_MODEL_EVALUATION_AND_SPATIAL_CV.md) Model tests |
| [04](04_CLOUD_MASKING_AND_TEMPORAL_PROCESSING.md) Clouds and dates | [16](16_PREMIUM_CLIMATE_ATLAS.md) The Atlas, with pictures |
| [05](05_LAND_COVER_AND_CHANGE_DETECTION.md) Land cover and change | [17](17_FARMER_AND_FIELD_WORKFLOWS.md) In the field |
| [06](06_FIELD_PLOTS_AND_BIOMASS_MODELS.md) Field plots and biomass | [18](18_PM_EXECUTIVE_DEMONSTRATION.md) The demonstration |
| [07](07_BIOMASS_CHANGE_AND_UNCERTAINTY.md) Change and uncertainty | [19](19_PERFORMANCE_AND_RESOURCE_USE.md) Speed |
| [08](08_CONTROL_MATCHING_AND_COUNTERFACTUALS.md) Comparison plots | [20](20_INDEPENDENT_NUMERICAL_VERIFICATION.md) Calculated a second way |
| [09](09_VM0047_METHODOLOGY_REVIEW.md) VM0047 | [21](21_FULL_REGRESSION_AND_CI.md) Tests and CI |
| [10](10_MANGROVE_AND_BLUE_CARBON.md) Mangroves | [22](22_P08_ACCEPTANCE_REPORT.md) **Acceptance report** |
| [11](11_AWD_RICE_AND_AGRICULTURAL_EVIDENCE.md) Rice | [23](23_PHASE_P09_HANDOFF.md) Hand-over to P09 |
| [12](12_BIOCHAR_AND_SOLAR_CORRECTIONS.md) Biochar and solar | [Evidence files](evidence/) |
