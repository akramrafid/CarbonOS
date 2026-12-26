# 01. Audit of the credit functions that P10 found

Basis: `main` at `03f5520`, 25 December 2026. Every finding was read in the code on that commit. The state after the repair is in the last column of the first table.

## What was wrong

| # | Kind | Finding | Where | Repair |
|---|---|---|---|---|
| A1 | Invented permanence figure | A forest stratum got a buffer of 18 % when nobody entered one. No rule gives 18 %. The VCS programme takes it from a risk rating of the project | `forestry_router.py`, `forestry_engine.py`, `forestry_models.py` | No default. An empty value stays empty, and the research calculation refuses without a stated one |
| A2 | Unknown treated as zero | The change in the baseline and the leakage were 0 when nobody entered them. Both raise the result | `forestry_router.py`, `forestry_engine.py` | Both must be stated |
| A3 | Accreditation claimed by silence | A person who was registered as validator got the text "Verra VVB / ISO 14065" when nobody stated an accreditation | `router.py`, `models.py`, `provenance.py` | Must be stated. The answer says that the text is a statement and was not checked |
| A4 | Method claimed without support | A ring of 10 km around a project was described as leakage area "under Verra VM0047". VM0047 v1.1 treats leakage with the module VMD0054, not with a ring | `osm_intelligence.py`, `baseline.py` | Described as an area for looking at the surroundings. No method is claimed |
| A5 | Places of others revealed | The old project register compared a new outline with the projects of **all** organizations and answered "overlaps a project that is already recorded". By trying outlines, one could find where others work | `backend/national_registry_bridge/views.py` | Compared within the own organization only |
| A6 | Status that promises a verifier | The research calculation called its result `DRAFT_PENDING_VVB_VERIFICATION`. No verifier was ever asked | `forestry_engine.py` | `RESEARCH_ONLY_NOT_CREDITABLE` |

A1, A2 and A6 could not reach a customer: P08 closed this address (409, `NO_TESTED_MODEL`) unless a research switch is set. They are repaired because P10 builds on this ground.

## What was looked for, and what is there

| Risk named in the brief | Result |
|---|---|
| Unsupported calculation of credits | The amounts were withdrawn in P01 and P08. Old columns (`net_creditable_tco2e`, `conservative_creditable_tco2e`) stay in old rows, because signed records contain them. No answer returns them and nothing writes them |
| Misleading estimates | None shown. The forest and rice pages say "no tested model" |
| Wrong statements on eligibility | The Django register sorts projects by rules that an administrator typed. It says "Not a decision by any government body". Kept as history, not used by P10 |
| Two issuances of the same thing | No function issues. There was also no check of serial numbers, vintages or periods. P10 adds it ([08](08_INTEGRITY_CONTROLS.md)) |
| Unsupported assumptions on methods | A1, A2, A4. Also: old wind, solar and rice methods end or have ended ([04](04_METHODOLOGY_INVENTORY.md)) |
| Fake prices, projected income | None in the program, the pages or the example data |
| Unverified project data | The old register has no evidence and no second person. P10 does not take over its rows |
| Missing evidence requirements | None were defined for solar, efficiency, wastewater or landfill gas. P10 adds the sources and says which text was not read |
| Wrong assumptions on permanence | A1 |
| Double counting | A5 was the only check. Same period, same evidence and same registry reference were not compared |

## History kept

Nothing was deleted. The old columns, the read-only fields of the Django register (serial numbers, letters of authorization, adjustments) and the withdrawn addresses (410) stay as they are.

## Sources read for P10

Read on 25 December 2026. "Text read" means that the document itself was read. Everything else is a statement of the publisher's page. The full list of methods is in [04](04_METHODOLOGY_INVENTORY.md).

| Document | Version, date | Text read |
|---|---|---|
| VCS Standard, Verra | 4.7, 16 April 2024 | Yes |
| VCS Registration and Issuance Process, Verra | 4.6, 16 October 2024 | Yes |
| AFOLU Non-Permanence Risk Tool, Verra | 4.2, 3 May 2024 | Yes. Its tables are not copied here: copyright |
| VCS Version 5, Verra | Published December 2025, in force from **1 July 2027** | Notice of 27 October 2026 only |
| Additionality, A6.4-STAN-METH-003, UNFCCC | 03.0 | Yes |
| Non-permanence and reversals, A6.4-STAN-METH-007, UNFCCC | 02.0 | Yes |
| Landfill gas, A6.4-AMM-001, UNFCCC | 01.0, October 2025 | Yes |
| Grid electricity from renewable sources, A6.4-AMM-003, UNFCCC | Adopted July 2026 | **No**: the server refused |
| Bangladesh Carbon Market Framework | Draft approved by the Cabinet on 7 December 2026 | Press only (BSS; The Daily Star, 16 December 2026). **No register in operation was found** |
| Date when Bangladesh leaves the group of least developed countries | Moved to 24 November 2029 (UN General Assembly, 29 October 2026) | Press only. The UN pages refused |

Pages that refused an automatic reader were not opened by another way.
