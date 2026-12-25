# 01. Baseline and reuse audit

## Starting point

| Item | Value |
|---|---|
| P03 commit | `5cb24bdd4985acaed0575516bc4b45518370bc64`, checked before the branch was made |
| Branch | `upgrade/carbonos-v4-p04`, made from exactly that commit |
| Verdicts before P04 | P01 **BLOCKED**, P02 **CONDITIONAL PASS**, P03 **CONDITIONAL PASS**. P04 changes none of them |

Tests before any change:

| Suite | Result |
|---|---|
| Service, SQLite | 621 run, **1 failure**, 41 skipped |
| JavaScript | 201 of 201 |
| Orchestrator | 35 of 35 |
| `npm run check:claims` | No unsupported claim |

The one failure was a test that shared a request limiter with other tests. It is fixed in `9c12b1f`.

## What was already there

| Part | State found | What P04 did |
|---|---|---|
| Bill reader driven by profiles (`bill_extract.py`, `bill_profiles/`) | Usable. Digital PDFs were read well | Kept. Numbers that can be read in two ways are now refused (`24a5e63`) |
| Tesseract with Bangla and English | Worked on clean pages. Scans inside digital PDFs, turned pages and multi-page TIFF files were lost without a message | Every page is now read or reported (`4b5604f`) |
| Uploaded files | Encrypted store with content hashes. No record of the document itself: no status, version, owner or reviewer | New register with a life cycle and two people (`c95e4aa`) |
| Malware scanning | None | Connection to ClamAV; without a scanner a production service refuses uploads |
| Reading files | Inside the web service | In a separate process with limits (`document_reader.py`, `document_worker.py`) |
| Retrieval R1 (words only) and R2 (words, vectors, reranking) | Measured in V3 | R1 stays the default. See [06](06_BILINGUAL_RETRIEVAL_ENGINE.md) |
| Copilot tools, citations and refusals | Read-only and tested | Kept, with stricter refusals. See [08](08_CLIMATE_COPILOT_AND_TOOLS.md) |
| Official documents | Two of six planned were present | New source registry. See [05](05_CORPUS_GOVERNANCE_AND_LICENSING.md) |
| Real utility bills | **None** | Still none. See [04](04_OCR_DATASET_AND_EVALUATION.md) |

## The unmerged recovery branch of phase 04B

`origin/upgrade/carbonos-v3-phase-04b` (tip `3c15f32`, separated at `baa2a42`) was read file by file and **not merged**.

| Part | Decision | Why |
|---|---|---|
| Check that names in the question occur in the sources | Taken over (`d1aa44f`), behind the switch `ESG_COPILOT_CHECK_ANCHORS` | Only takes answers away |
| Numbers bound to a table cell with row, column, unit and page | Taken over, behind `ESG_COPILOT_TABLE_CELLS` | A number without its row was the main fault of V3 (35 of 41 consistent) |
| Its evaluation protocol and its two question sets | Taken over as development sets | Their results are known, so they prove nothing new |
| Its answer page, its page test, its resource benchmark | Not taken | P03 has a newer page; the benchmark measured an older service |

## Faults found and fixed

| Fault | Effect | Commit |
|---|---|---|
| `1.234` could be read as 1234 or as 1.234 and was guessed | Wrong consumption by a factor of 1000 | `24a5e63` |
| A scanned page inside a digital PDF was skipped silently | Missing values looked like values that are not on the bill | `4b5604f` |
| The last lines of every page were indexed twice | Distorted ranking | `0730868` |
| A question about one bill could be answered from another bill | A true sentence as the answer to a different question | `fcd8584` |
| Two factories' figures were reported as a contradiction | False alarm | `fcd8584` |
| Half a number (`bb, 29,000`) was read as a number | Wrong value with high confidence | `0388b3e` |
| **After a person corrected a misread number, the Copilot still quoted the misread one**, from an approved document | Wrong number with a citation. Found late, after the first push, while examining a failure on Linux. No question set covered it | `973931d` |
| OpenCV was missing in the list of required packages | On a fresh installation no document could be read. The development laptop had the package from earlier work. Found by CI | `3db0a5a` |
| A misread number in mixed Bangla and Latin digits was proposed as a value, marked as unsure | 39,700,800,801 BDT instead of 1,900,800 on Tesseract 5.3 | `3d2efba` |
| A close photograph of a few words was read as nonsense: "Units consumed" became digits. The stems of large letters were erased as table lines, a step new in P04 | Nothing was accepted, because the words were unsure. Found by CI | `e28c8c9` |
| A figure that could not be read was asked for twice on the page | Confusing | `2ab1118` |
| The Copilot gave "1 kg/TJ" as the CH4 factor "for boilers", though the fuel was not named | Unsupported number. Found by the frozen question set | `c370a06`, `041ec0f` |
