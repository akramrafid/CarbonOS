# 02. Claims and scientific remediation

## One list decides what may be said

[`inference/capabilities.json`](../../../inference/capabilities.json) holds one entry for each capability, with a status and a note in English and Bangla. Both back ends and the web app read this file.

| Status | Meaning | Entries |
|---|---|---|
| `VERIFIED` | Checked against an independent source | 1: the arithmetic on the demonstration dataset |
| `IMPLEMENTED_UNVERIFIED` | Works and is tested by us; nobody outside has checked it | 6 |
| `DEMONSTRATION` | Runs on fictional data | 1 |
| `EXPERIMENTAL` | Runs; the science or quality is not established | 7 |
| `BLOCKED` | Built once, withdrawn because the output was wrong. The API answers 410 with the reason | 3 |
| `UNAVAILABLE` | Does not exist | 9 |

The one `VERIFIED` entry covers arithmetic only. The separate calculation was written by the same author as the dataset, which the entry says.

## False claims removed (C-06)

| Where | What was said | Now |
|---|---|---|
| How it works | 50,000 readings an hour, LoRaWAN active, instant farmer payout, first registry in South Asia | Rewritten around the bill-to-ledger flow |
| Impact and registry pages | 1,420,950 issued offsets, DoE circular numbers, a JCM serial | Pages taken down. The addresses show one bilingual notice |
| Report generator and evidence window | An attestation from an assurance company we could not trace; "official verification under ISAE 3410" | Deleted |
| Sector pages | Connected SCADA and IoT, crediting, a method number that belongs to another activity | Status "not available" or "experimental" |
| Privacy and terms | Registry tracking, credit trading, "federal law" | What the product does today |
| Public folder | Logos of real organisations, a sample audit that named a real company | Deleted |
| Climate Atlas | Invented quarterly readings labelled "Active Measured Telemetry", a fixed yearly gain | Only what the analysis service returns |
| Dossier PDF | "[ELIGIBLE FOR ISSUANCE]", "Formally certified under automated Verra VM0047 dMRV protocol" | Deleted |
| Benchmark data | An "AAA" rating carrying another company's name | Deleted |
| Biomass model code | "IPCC Tier-3 / Verra VM0047" | "Modelled, no field calibration" |

13 prototype addresses that showed invented projects, credits, payouts or readings were taken down.

## The automated check

`npm run check:claims` reads every tracked source file, in English and Bangla, for twelve kinds of claim: government standing, approval, partnership, certification, issued credits, live sensors, payouts, assurance rating, compliance, perfection and price. It runs in CI. Eight lines are exempt, each with a written reason. A unit test feeds it the sentences that P01 removed and expects every one to be found.

It checks wording. It cannot tell whether a new, politely worded sentence is true; a person must still read new copy.

## Unsafe outputs withdrawn

| Output | Defect | Now | Test |
|---|---|---|---|
| CBAM export | C-01 | 410 on both services, with the reason | `test_p1_p2_institutional`, `test_dmrv_v2` |
| Net creditable forest carbon | C-02 | The field no longer exists. A baseline states that it is not a credit volume | `test_04_baseline_never_returns_a_credit_volume` |
| Simulated comparison plots | H-08 | Each baseline stores whether its donors were real or synthetic (migration 0007) | `test_05_api_baseline_persistence_and_endpoints` |
| Registry submission, JCM, BTR, Article 6, CAD Trust | H-07, H-09, M-14 | 410. They filled gaps with assumed values | `test_every_registry_output_is_withdrawn` |
| Unknown crop disease | H-10 | "Not identified" below 0.55 confidence or outside the known list; no treatment is prescribed | `test_only_known_labels_survive`, `p01Integrity.test.mjs` |
| Engine name, speed and cache labels | H-06 | Endpoint deleted | – |
| Biochar grid factor of 0.62 | M-13 | Grid power without an approved factor blocks the result | `test_dmrv_biochar` |
| Confidence of "0.88 minus cloud" | M-10 | Deleted | `test_dmrv_uncertainty` |
| "Deforestation-free verified" | M-12 | Called a screening result | `test_03_conformal_calibration_gating_and_eudr_tnfd` |
| Drone survey | new | Date and collector are required. Missing ones used to become "Certified UAV Surveyor" and today's date | `test_07_complete_verification_task_and_register_survey` |

**Limit:** the biomass model is still trained on synthetic data, and no field plot from Bangladesh has checked it. Every page and answer that uses it says so. Fixing it is P08.

## Browser calculators (H-11)

Of the twelve listed in P00, eleven are deleted. The last one, on the home page, multiplies one fictional bill by one fictional factor to explain the method. `test_esg_marketing_bill_demo` runs the Python engine on the same inputs and fails when the two differ. Without the accounting service, the workspace shows an error and no figures.
