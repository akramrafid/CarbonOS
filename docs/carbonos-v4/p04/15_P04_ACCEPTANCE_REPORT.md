# 15. P04 acceptance report

## Verdict: **CONDITIONAL PASS**

The software is built and tested. The proof on real documents and by independent people does not exist, because no real bill and no evaluator were available. One of our own targets for the Copilot was missed.

| Gate | Result | Why |
|---|---|---|
| Engineering | **Pass** | All suites, see [14](14_FULL_REGRESSION_AND_CI_EVIDENCE.md) |
| Scientific | **Conditional** | Sources have an edition, a hash and rights; no factor or value is made up. No approved grid factor for Bangladesh; four of the six planned sources cannot be cited yet |
| Safety | **Conditional** | No leak between organizations, no write to the ledger, no invented citation in the tests. **Unsupported answers 6.7–11.7 %, target 5 %.** No independent evaluation, no real malware scanner |
| Interface | **Conditional** | Both languages, keyboard and phone tested. No fluent Bangla reader, no real screen reader, no independent design approval |
| Real-world validation | **BLOCKED** | 0 of 200 real bills; 0 of 5 issuers |

**Earlier phases:**

| Phase | Verdict | P04 changes it? |
|---|---|---|
| P01 | **BLOCKED** | No. The exposed OpenWeather and Blynk keys count as compromised until they are replaced and the old ones are confirmed dead |
| P02 | **CONDITIONAL PASS** | No |
| P03 | **CONDITIONAL PASS** | No |

CarbonOS is not fully accepted, not ready for production and not assured by anybody outside. **Nothing was merged or deployed.** Only the owner can give the final acceptance.

## Conditions of P04

| # | Condition | Who | Until then |
|---|---|---|---|
| 1 | At least 200 consented bills from five issuers, labelled by two people | Owner, pilot factories | Accuracy NOT EVALUATED. A person confirms every value |
| 2 | An independent person writes and judges Copilot questions; at least 90 % refusals, at most 5 % unsupported answers | Owner | The Copilot stays "experimental" |
| 3 | Decisions on sources: whole IPCC chapters in the public repository, NDC 3.0, ECR 2023, licensed GHG Protocol texts | Owner | Only two IPCC chapters can be cited |
| 4 | Two people check the grid factor letter of 23 January 2025 | Carbon accountant and a second person | Real reports for Bangladesh stay blocked |
| 5 | A working malware scanner on the server | Whoever runs the server | A production service refuses uploads |
| 6 | Fluent review of the new Bangla texts | Reviewer | In use, marked here as unreviewed |
| 7 | Approval of provider, budget and data protection, if a language model is wanted | Owner | Off. Live generation NOT EVALUATED |

## The specification, point by point

| Requirement | State | Evidence |
|---|---|---|
| Documents with status, version, hash, uploader, reviewer | Met | [02](02_DOCUMENT_INGESTION_ARCHITECTURE.md) |
| Reading in the background, retries, queue limits | Met | [02](02_DOCUMENT_INGESTION_ARCHITECTURE.md) |
| No scanner, no claim of a scan | Met | [02](02_DOCUMENT_INGESTION_ARCHITECTURE.md) |
| Digital, scanned, turned and photographed pages; English and Bangla | Met on drawn pages | [04](04_OCR_DATASET_AND_EVALUATION.md) |
| Layouts of real issuers | **Drafts only.** Not one was checked on a real bill | [03](03_BANGLADESH_UTILITY_OCR_ENGINE.md) |
| Ambiguous numbers and dates are not guessed | Met | [03](03_BANGLADESH_UTILITY_OCR_ENGINE.md) |
| Real accuracy ≥ 97 %, wrong without review < 0.5 % | **NOT EVALUATED, BLOCKED** | [04](04_OCR_DATASET_AND_EVALUATION.md) |
| Second person before the ledger | Met, also in the database | [10](10_SECURITY_AND_PRIVACY_AUDIT.md) |
| Registry of sources with rights and replacement | Met | [05](05_CORPUS_GOVERNANCE_AND_LICENSING.md) |
| Official collection complete | **No.** 2 of the 6 planned are indexed | [05](05_CORPUS_GOVERNANCE_AND_LICENSING.md) |
| No retriever promoted by score alone | Met: the default is unchanged | [06](06_BILINGUAL_RETRIEVAL_ENGINE.md) |
| Citation leads to the exact page | Met | [07](07_CONTEXT_ENGINEERING_AND_CITATIONS.md) |
| The two sample questions, English and Bangla | Met | [08](08_CLIMATE_COPILOT_AND_TOOLS.md) |
| Copilot reads only | Met | [08](08_CLIMATE_COPILOT_AND_TOOLS.md) |
| Refusal ≥ 90 % | **Not proven**: 90, 86 and 92 % in three sets, two of which failed our own gate | [09](09_ABSTENTION_AND_GROUNDING_EVALUATION.md) |
| Unsupported answers ≤ 5 % | **Missed** | [09](09_ABSTENTION_AND_GROUNDING_EVALUATION.md) |
| Interface in the design of P03 | Met | [11](11_PREMIUM_FRONTEND_INTEGRATION.md) |
| Speed measured | Met | [12](12_LATENCY_MEMORY_AND_COST.md) |
| Optional offline segment | Met | [13](13_PM_DEMO_AND_OFFLINE_RELIABILITY.md) |

## Known limits

- The five issuers in the tests are fictional, and one agent wrote both the pages and the reader.
- Consumption printed in Bangla digits always needs a person.
- Photographs of only a part of a bill were not measured.
- A server finds slightly fewer fields than the laptop on which the result was measured (73 against 75 %).
- The Copilot has no reading comprehension. It can quote a true sentence that does not answer the question.
- Its official knowledge is two chapters of the IPCC guidelines. It cannot answer questions on Bangladesh law.
- No values are proposed for renewable records, meter lists and supplier declarations.
- Search compares at most 5,000 passages of an organization and says so if there are more.
- All tests were written by the author of the changes.

## Open from P01

| # | Action | Who |
|---|---|---|
| 1 | **Replace the exposed OpenWeather and Blynk keys** and confirm that the old ones are dead | Holder of the accounts |
| 2 | Protect `main`; turn on secret scanning and push protection | Repository administrator |
| 3 | Approve cost and address of the hosted demonstration. **With uploads it needs more memory than planned** ([12](12_LATENCY_MEMORY_AND_COST.md)) | Owner |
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

## Order of merging

PR 10, 11, 12, 13, then the P04 pull request, and only when the owner decides.
