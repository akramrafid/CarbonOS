# 22. P08 acceptance report

## Verdict: **CONDITIONAL PASS**

The software is built and tested: genuine satellite images with origin and hash, areas, quality, change, field records, evidence ladder, summaries that can be worked out again. **There is no biomass figure, no carbon figure and no credit, because there are no field plots, no tested local model, no real project and no outside review.**

| Gate | Result | Why |
|---|---|---|
| Engineering | **Pass** | All suites, see [21](21_FULL_REGRESSION_AND_CI.md) |
| Science | **Conditional** | Images, areas and change were checked by a second program and by tests at places where nothing changed. The own land-cover model failed and was rejected. Biomass, interval coverage and local accuracy: **NOT EVALUATED**. No specialist from outside |
| Carbon credits | **BLOCKED** | No methodology applied, no project, no outside validation or verification, no registry. The service refuses the state "creditable" |
| Pilot in Bangladesh | **BLOCKED** | No land, no plots, no consent, no specialist. Local quantities of carbon: **NOT EVALUATED** |
| Product | **Conditional** | Both languages, keyboard and phone tested automatically. No fluent Bangla reader, no farmer, no real screen reader, no independent judgement of the design |
| Security | **Pass in the tests** | No leak between organizations, also below the service in PostgreSQL. No penetration test from outside |

**Earlier phases:**

| Phase | Verdict | P08 changes it? |
|---|---|---|
| P01 | **BLOCKED** | No. The exposed OpenWeather and Blynk keys count as compromised until they are replaced and the old ones are confirmed dead |
| P02 to P07 | **CONDITIONAL PASS** | No |

Reading of bills is not tested with real bills, and the Copilot stays experimental. Forecasts are not validated on factories in Bangladesh. Plans for measures are illustrative. Compliance has no outside review and no real supplier.

CarbonOS is not fully accepted, not ready for production and not assured by anybody outside. **Nothing was merged, deployed or bought.** Only the owner can give the final acceptance.

## The specification, point by point

| Part | State | Evidence |
|---|---|---|
| A. Satellite sources | Met for Sentinel-2, Landsat, WorldCover. Sentinel-1, elevation, GEDI: described, **not connected** | [02](02_EARTH_OBSERVATION_DATA_SOURCES.md) |
| B. Shapes, areas, pixels | Met | [03](03_GEOMETRY_AND_RASTER_CORRECTNESS.md), [20](20_INDEPENDENT_NUMERICAL_VERIFICATION.md) |
| C. Clouds, quality, dates | Met. Tide unknown | [04](04_CLOUD_MASKING_AND_TEMPORAL_PROCESSING.md) |
| D. Land cover and change | Change: met, with a measured rate of false marks. Own land-cover model: **rejected**; WorldCover shown as a published map | [05](05_LAND_COVER_AND_CHANGE_DETECTION.md), [15](15_MODEL_EVALUATION_AND_SPATIAL_CV.md) |
| E. Field plots and biomass | Plots: met, four tree equations tested. Map model: **NOT EVALUATED**, gate in place | [06](06_FIELD_PLOTS_AND_BIOMASS_MODELS.md) |
| F. Change of biomass, uncertainty | Calculation met and checked; no real data. Interval coverage **NOT EVALUATED** | [07](07_BIOMASS_CHANGE_AND_UNCERTAINTY.md) |
| G. Comparison plots | Calculation met, tested at places without a project; no real project | [08](08_CONTROL_MATCHING_AND_COUNTERFACTUALS.md) |
| H. VM0047 | Read and mapped by a non-specialist | [09](09_VM0047_METHODOLOGY_REVIEW.md) |
| I. Mangroves | Evidence and missing pools; no carbon figure | [10](10_MANGROVE_AND_BLUE_CARBON.md) |
| J. Rice | Evidence only; no reduction figure | [11](11_AWD_RICE_AND_AGRICULTURAL_EVIDENCE.md) |
| K. Biochar | Corrected: no tonnes | [12](12_BIOCHAR_AND_SOLAR_CORRECTIONS.md) |
| L. Solar | Corrected: no double counting | [12](12_BIOCHAR_AND_SOLAR_CORRECTIONS.md) |
| M. Evidence and provenance | Met | [13](13_DMRV_EVIDENCE_AND_PROVENANCE.md) |
| Atlas | Met. First image on a slow phone after 4.0 s | [16](16_PREMIUM_CLIMATE_ATLAS.md), [19](19_PERFORMANCE_AND_RESOURCE_USE.md) |
| Farmer and field interface | Met in the tests; no farmer has used it | [17](17_FARMER_AND_FIELD_WORKFLOWS.md) |
| Demonstration, ten steps, without a network | Met | [18](18_PM_EXECUTIVE_DEMONSTRATION.md) |
| Refusals in the service, not only in words | Met | [13](13_DMRV_EVIDENCE_AND_PROVENANCE.md) |
| Earlier guarantees | Met | [21](21_FULL_REGRESSION_AND_CI.md) |

## Conditions of P08

| # | Condition | Who | Until then |
|---|---|---|---|
| 1 | At least 30 field plots in at least 5 areas in Bangladesh, with position and date, measured again later | Owner, forestry partner | No biomass from images |
| 2 | A designed sample of reference points for land cover in Bangladesh, judged by people who know the place | Owner, specialist | Local accuracy NOT EVALUATED |
| 3 | Real clearings and storms with dates | Specialist | Detection was tested only with planted ones |
| 4 | A remote-sensing specialist from outside checks quality, change and tests | Owner | Internal check only |
| 5 | A carbon specialist or verification body reads the mapping of VM0047, VM0033, VM0051 and VM0044 | Owner | Not to be used for a project |
| 6 | A pilot with real landholders and farmers, with consent, land rights and a data agreement | Owner, partner | Demonstration only |
| 7 | Decision, and an Earthdata account, if GEDI, radar or an elevation model is wanted | Owner | Not connected |
| 8 | Legal check of licences (Landsat through Planetary Computer, Esri background) and of data protection for positions | Owner | Offline demonstration does not need them |
| 9 | Fluent review of the new Bangla texts; a real screen reader, real phones outdoors, a projector | Reviewer, tester | NOT EVALUATED |
| 10 | Migration 0022 and the memory of about 450 MB on a real server | Whoever runs the server | Tested on the laptop and in CI |

## Known limits

- An area below about 30 m, or thinning under a closed canopy, is not found.
- Some percent of false marks remain in a change map. In the demonstration 0.6 % "less green" is inside that range and proves no loss.
- The cause of a change is unknown: storm, cutting, salt, tide.
- The state of the tide at the time of an image is unknown.
- Overlaps are found within one organization. Another organization is not told and not named.
- Drafts on the phone are not encrypted.
- Tests, second program and visual review are by the author of the changes.
- On SQLite only the service separates organizations; the second layer needs PostgreSQL.

## Open from P01

| # | Action | Who |
|---|---|---|
| 1 | **Replace the exposed OpenWeather and Blynk keys** and confirm that the old ones are dead | Holder of the accounts |
| 2 | Protect `main`; turn on secret scanning and push protection | Repository administrator |
| 3 | Approve cost and address of the hosted demonstration. **With uploads it needs more memory than planned** ([P04, 12](../p04/12_LATENCY_MEMORY_AND_COST.md)) | Owner |
| 4 | Fluent Bangla review, and a test with VoiceOver or NVDA by a person | Reviewers |
| 5 | A second person calculates the four expected totals | Anyone with a spreadsheet |

## Open from P02

| # | Condition | Who |
|---|---|---|
| 1 | A person outside the project checks the method | Independent carbon accountant or verifier |
| 2 | An approved Bangladesh grid factor (B-05). P04 found a candidate document and did not approve it | Owner, two reviewers |
| 3 | Fluent review of the P02 texts | Reviewer |
| 4 | Database roles and containers on a real server | Whoever runs the server |

## Open from P03

| # | Condition | Who |
|---|---|---|
| 1 | Fluent review of the Bangla texts | Reviewer |
| 2 | A person judges and accepts the design | Owner |
| 3 | A real screen reader, iPhone and Android phone | Tester |
| 4 | One rehearsal on the real projector | Presenter |

## Open from P04

| # | Condition | Who | Until then |
|---|---|---|---|
| 1 | At least 200 consented bills from five issuers, labelled by two people | Owner, pilot factories | Accuracy NOT EVALUATED. A person confirms every value |
| 2 | An independent person writes and judges Copilot questions; at least 90 % refusals, at most 5 % unsupported answers | Owner | The Copilot stays "experimental" |
| 3 | Decisions on sources: whole IPCC chapters in the public repository, NDC 3.0, ECR 2023, licensed GHG Protocol texts | Owner | Only two IPCC chapters can be cited |
| 4 | Two people check the grid factor letter of 23 January 2025 | Carbon accountant and a second person | Real reports for Bangladesh stay blocked |
| 5 | A working malware scanner on the server | Whoever runs the server | A production service refuses uploads |
| 6 | Fluent review of the new Bangla texts | Reviewer | In use, marked here as unreviewed |
| 7 | Approval of provider, budget and data protection, if a language model is wanted | Owner | Off. Live generation NOT EVALUATED |

## Open from P05

| # | Condition | Who | Until then |
|---|---|---|---|
| 1 | 24 to 48 months of approved bills from several factories in Bangladesh, with consent | Owner, pilot factories | Forecasts stay "experimental" |
| 2 | A person outside the project runs the frozen test on them | Owner | Not validated |
| 3 | Known events and faults in these months | Factories | Detection NOT EVALUATED |
| 4 | Fluent review of the Bangla texts, a real screen reader, real phones | Reviewer, tester | NOT EVALUATED |
| 5 | Decision on who is told about flags, if a daily check is wanted | Owner | Checks on request only |

## Open from P06

| # | Condition | Who | Until then |
|---|---|---|---|
| 1 | Site survey of a real factory, with consent | Owner, pilot factory | Plans are a demonstration |
| 2 | Offers, tariffs and lifetimes with dates | Owner, suppliers | Every invented value is marked illustrative |
| 3 | An outside engineer checks library, model and one plan | Owner | Not reviewed by an outside engineer |
| 4 | Somebody with the full IPMVP text checks the plan for measurement | Owner | A proposal |
| 5 | Fluent review, a real screen reader, real phones, a projector | Reviewer, tester | NOT EVALUATED |

## Open from P07

| # | Condition | Who | Until then |
|---|---|---|---|
| 1 | A lawyer in Bangladesh checks the entries for the Act, the Rules and the circulars | Owner | "Not checked by a lawyer" stands on the page |
| 2 | A GRI and IFRS practitioner checks the mapping, with access to the full IFRS S2 | Owner | 14 requirements stay "not verified" |
| 3 | A CBAM specialist or accredited verifier checks method and one real installation | Owner, exporter | Supporting data only |
| 4 | A footprint practitioner checks one product with a real production register | Owner, factory | A foundation |
| 5 | Two real organizations test the exchange with consent and their own data agreement | Owner, buyer, supplier | Demonstration only |
| 6 | Official texts for SREDA, NDC 3.0 and the grid letter; approval of the factor by two people | Owner | Unverified, inactive |
| 7 | Decision and licence, if a connection to Worldly is wanted | Owner | None |
| 8 | Fluent review of the new Bangla texts | Reviewer | In use, marked here as unreviewed |
| 9 | A real screen reader, real phones, a projector | Tester, presenter | NOT EVALUATED |

## Order of merging

PR 10, 11, 12, 13, 14, 15, 16, 17, then 18, and only when the owner decides.

**P03 to P07 should not run on PostgreSQL without P08.** The first page of the workspace stops there with an error ([01](01_BASELINE_AND_SATELLITE_AUDIT.md)). The correction is commit `3e2d470`.
