# 00. Executive summary

CarbonOS 4.0, phase P04: documents, Bangladesh utility bills and the Climate Copilot.

## Verdict: **CONDITIONAL PASS**

A bill can now go from a scan to an approved record, with two people in between, and a question gets an answer with its source or a reasoned refusal. This works in the tests. **It has never been tried on a real bill**, and nobody independent has judged the answers.

**P01 remains BLOCKED. P02 and P03 remain CONDITIONAL PASS.** The most urgent: the old OpenWeather and Blynk keys are still in the public history and must be replaced.

| Question | Answer |
|---|---|
| How accurate is the reading of real bills? | **Not known.** 0 of the 200 required bills exist. The acceptance on real bills is BLOCKED |
| And on drawn test pages? | No wrong value passed without a flag (0 of 605). About a third of the fields go to a person |
| Can it read Bangla digits? | Partly. The consumption on such pages always went to a person |
| Can AI change the emissions ledger? | No. It proposes; two people decide |
| Is the Copilot reliable? | Every number it gave from a table was right (70 of 70). It refused 86–92 % of the questions it cannot answer. **Unsupported answers were 7–12 %, the target is 5 %.** It stays "experimental" |
| Is a language model used? | No. No document leaves the computer |
| Which official sources can it cite? | Two chapters of the IPCC guidelines |
| Is it ready for paying customers? | **No** |

## What changed

| Before | Now |
|---|---|
| A bill was a file next to its values | Every document has a record: status, version, hash, uploader, reviewer, history |
| Scanned pages inside a PDF were lost without a message | Every page is read or reported |
| `1.234` was guessed | It is refused, and a person decides |
| Reading ran inside the web service | A separate, limited process. Answers stay fast meanwhile |
| Uploads were not scanned | A connection to ClamAV; without a scanner a production service refuses uploads |
| Bangladesh's climate plan of 2021 counted as current | NDC 3.0 of September 2025 is recorded as its successor |
| English refusals inside Bangla answers | Both languages throughout |
| First table question 7.4 s | 0.03 s |

## A finding that matters

The Department of Environment published grid emission factors in a letter of 23 January 2025: 0.62 tCO2/MWh for 2021-22. This is the first official document found for the open item B-05. **It is not in use.** Two people must first check that its method suits an inventory ([05](05_CORPUS_GOVERNANCE_AND_LICENSING.md)).

## What the owner has to do

1. Replace the exposed keys (P01).
2. Get 200 consented bills from five issuers. The guide is in [04](04_OCR_DATASET_AND_EVALUATION.md).
3. Name a person who evaluates the Copilot independently.
4. Decide on the sources, the grid factor letter first.

All open conditions of the four phases: [15](15_P04_ACCEPTANCE_REPORT.md).

## Where to read more

| | |
|---|---|
| [01](01_BASELINE_AND_REUSE_AUDIT.md) Starting point | [09](09_ABSTENTION_AND_GROUNDING_EVALUATION.md) Reliability of the Copilot |
| [02](02_DOCUMENT_INGESTION_ARCHITECTURE.md) Path of a document | [10](10_SECURITY_AND_PRIVACY_AUDIT.md) Security and privacy |
| [03](03_BANGLADESH_UTILITY_OCR_ENGINE.md) Reading bills | [11](11_PREMIUM_FRONTEND_INTEGRATION.md) Interface |
| [04](04_OCR_DATASET_AND_EVALUATION.md) Accuracy of the reading | [12](12_LATENCY_MEMORY_AND_COST.md) Speed, memory, cost |
| [05](05_CORPUS_GOVERNANCE_AND_LICENSING.md) Sources and rights | [13](13_PM_DEMO_AND_OFFLINE_RELIABILITY.md) The demonstration |
| [06](06_BILINGUAL_RETRIEVAL_ENGINE.md) Search | [14](14_FULL_REGRESSION_AND_CI_EVIDENCE.md) Tests and CI |
| [07](07_CONTEXT_ENGINEERING_AND_CITATIONS.md) Citations | [15](15_P04_ACCEPTANCE_REPORT.md) **Acceptance report** |
| [08](08_CLIMATE_COPILOT_AND_TOOLS.md) Copilot and tools | [16](16_PHASE_P05_HANDOFF.md) Hand-over to P05 |
