# 06. Demonstration data and numerical verification

## The dataset

"Shapla Textiles — Demonstration Only" is invented. It has no real customer, meter, account or utility. The files are in `inference/esg_rag/demo_fixture/`.

| Item | Content |
|---|---|
| Version | 1.0.0. The checksum is shown on every workspace screen (`d7128de095a2…`) |
| Factories | Shapla Spinning Mill (fictional), Shapla Dyeing Unit (fictional) |
| Years | FY2024-25, locked; FY2025-26, open |
| Records | 138 activity records, 6 Scope 3 records, 3 metrics |
| Bills | 6 PDF files, 3 in Bangla, each marked as a demonstration and with no utility's logo |
| Missing on purpose | Gas at the dyeing unit, February 2026; its electricity for June 2026 until the live bill is added |
| Rejected on purpose | Diesel at the dyeing unit, January to March 2026 |
| Waiting for review | Gas June 2026 and diesel April to June 2026 at the spinning mill |
| Grid factor | 0.64 kg CO2e/kWh, labelled "Demonstration value. Not official." |
| People | Contributor, reviewer, administrator, auditor |

## How the expected totals were made

[`scripts/demo/independent_totals.py`](../../../scripts/demo/independent_totals.py) calculates the totals from the dataset with its own code. It imports nothing from CarbonOS, and a test checks that. Its result is stored in `expected_totals.json`. CarbonOS must match it at four moments of the demonstration.

| Moment | Scope 1 (kg CO2e) | Scope 2, location (kg) | Scope 3, approved (kg) |
|---|---|---|---|
| FY2024-25, locked | 4,053,888.250373 | 4,214,112 | 4,179,300 |
| FY2025-26 at the start | 3,773,327.713872 | 4,208,032 | 4,308,840 |
| After the live bill | 3,773,327.713872 | 4,309,408 | 4,308,840 |
| After all waiting records are approved | 3,860,040.611224 | 4,309,408 | 4,308,840 |

Tolerance: 0.001 kg. The comparison also covers each factory and each activity type.

**The live bill by hand:** 158,400 kWh × 0.64 kg/kWh = **101,376 kg**. That is the difference between the second and third rows (4,309,408 − 4,208,032).

## What is checked, and where

| Check | Test |
|---|---|
| Totals at the four moments, by factory and activity | `tests/test_esg_demo_fixture.py` |
| The separate script shares no code with CarbonOS, and the stored result is current | same |
| The live bill is read exactly: value, unit, dates, account number | same |
| Missing months stay missing and are never zero | same |
| Reset restores the starting state | same |
| Totals on the screen equal the stored result | `scripts/demo/rehearse.mjs`, in each rehearsal |

## Limits

1. **The dataset and the separate calculation have the same author.** The specification asks for a second person. This is open. Reviewer's task: calculate the four rows above from `fixture.json` with a spreadsheet, without reading the script.
2. The plan asked for 24 closed months and one open month. The dataset has one locked year and one open year.
3. Diesel uses an assumed density of 0.845 kg per litre.
4. Months without a PDF are marked "figures only".
5. The ± ranges on the screen are too narrow (H-02). Every place that shows one says so. The correction is P02.
6. Agreement with the expected totals shows that the arithmetic is right for this dataset. It says nothing about the quality of a real factory's data.
