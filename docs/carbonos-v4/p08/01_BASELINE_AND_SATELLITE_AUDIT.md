# 01. Starting point and audit of the old satellite features

| | |
|---|---|
| Baseline | `30d14f9aba165014687a1662687113c2d15a42a6`, the last commit of P07 (PR 17, CI green) |
| Branch | `upgrade/carbonos-v4-p08`, stacked on `upgrade/carbonos-v4-p07` |
| Pull requests 10 to 17 | Open, not merged, not changed |
| Database | Migration 0022 adds two tables. No existing table, value or total changes |

P01 is **BLOCKED**. P02 to P07 are **CONDITIONAL PASS**. P08 changes neither.

## What was there

| Old feature | What was wrong | Now |
|---|---|---|
| Climate Atlas (`/carbon-monitoring`) | Biomass and carbon per hectare from a model that had learned from made-up values | Removed. The address leads to the Earth Observatory |
| Service routes behind it (`/api/carbon/analyze`, `/baseline`, `/pixel-inspect`) | The same figures, available without the page | Refused with 409 `NO_TESTED_MODEL`. `CARBON_RESEARCH_MODEL=1` opens them for tests on one machine |
| Baseline from "matched plots" | The plots were generated, not observed | Refused. Real comparison: [08](08_CONTROL_MATCHING_AND_COUNTERFACTUALS.md) |
| Difference between two forest inventories (`/forestry/.../epoch-deltas`) | Deductions that are not in VM0047 v1.1 or VM0033 v2.1, and a baseline typed in by the user | Refused with 409 "Not creditable" |
| Biochar | Tonnes removed, from a form with a few numbers | No tonnes. A list of missing evidence: [12](12_BIOCHAR_AND_SOLAR_CORRECTIONS.md) |
| Solar | "Emission reduction" from metered energy | Metered energy only. Avoided emissions belong to the plan of P06 |
| Rice page | Named AMS-III.AU, inactive since March 2023 | Names VM0051 v1.1 |

## What was kept

- The rules of P01: standing stock is never a credit, and access follows membership.
- The tables of the old module and their history. Nothing was deleted from the database.
- The ledger, forecasts, plans and compliance records of P02 to P07.

## Faults of P08 found during its own regression

These were in P08 commits and were corrected before the pull request.

| Fault | Effect | Correction |
|---|---|---|
| Migration 0017 did not know that the two new tables are created later | **A new PostgreSQL database could not be created.** SQLite and existing databases were not affected | The list was extended. The full suite on PostgreSQL covers it |
| The refusal of the old routes came before the question who is asking | Somebody without a login got 409 instead of 401. No data was shown | The login is checked first |
| The cache of opened images counted images, not memory | Twelve images of the largest site would take about 230 MB | Limited to 96 MB |
| Red for loss and green for gain in the change map | Practically the same colour for people with red-green blindness | Other colours, measured for every pair ([16](16_PREMIUM_CLIMATE_ATLAS.md)) |

## Faults older than P08

| Fault | Effect | Correction |
|---|---|---|
| The Command Center added a "Z" to every time of the last activities. PostgreSQL already sends a time zone, so the time became invalid | **On PostgreSQL the first page of the workspace stopped with "This view stopped working".** Present since P03. Not seen, because all browser tests used SQLite. The local demonstration uses SQLite and was not affected | The page uses the shared function for times. A test sends times with and without a zone. In CI one of the three screen sizes now runs on PostgreSQL |
| Visitors of the demonstration who arrived shortly after each other cost two workspaces each | Waits of up to half a minute in tests with many visitors | One workspace each ([19](19_PERFORMANCE_AND_RESOURCE_USE.md)) |
| Visitors who closed the page while waiting still got a workspace | The people behind them waited for it: 21 s after 12 such visits | Nothing is made for somebody who has left; now 2 s |
| In the check of a bill, the focus jumped to the next "Confirm" button when the answer of the server arrived, even while somebody was typing the next value | The rest of the text was lost. **A space could have confirmed a value nobody had looked at.** Present since P01 | The focus moves only when nobody is in another field. A test types during a slow answer |
