# 03 — Abstention and evidence sufficiency (Phase 04B-R, Gate C)

## What changed (`inference/esg_rag/evidence_sufficiency.py`, `context_assembler.py`)

The 04B gate measured how many query concepts overlapped the top passage. Generic domain words were enough.
04B-R adds **anchors**: terms that must appear in the retrieved evidence before any answer is given.

| Anchor kind | Examples | Rule |
| :--- | :--- | :--- |
| Year (Bengali numerals normalised) | 2045, ২০৩৫, FY2025, the 2019 Refinement | **Hard**: must appear in the evidence |
| Identifier with digits | AR7, AR4 | **Hard** |
| Jurisdiction (EN list plus EN/BN gazetteer) | EU, UK, Vietnam, ভারত → India, বাংলাদেশ ব্যাংক → Bangladesh Bank | **Hard** |
| Acronym absent from the caller's whole authorized scope | MARPOL, CBAM, FAR | **Hard**; matched case-sensitively ("FAR" is not "far") |
| Other proper names; Latin-script terms inside Bangla questions | Streamlined, Ltd, (brick kiln) | **Soft**: abstain only if at least half are missing and at least two are missing, so one paraphrase or abbreviation cannot veto a supported answer |

Excluded from anchors:

- units (kg/TJ, tCO2/MWh);
- gas formulas (CO2, CH4, N2O), which the PDFs print with split subscripts ("CH 4"); these are normalised;
- assistant vocabulary (LLM, provider, model);
- fragments of codes such as "1A2b".

A footnote marker glued to a word ("Pits4") still counts as the word.

### Distinct outcomes

| Reason code | When it fires |
| :--- | :--- |
| `unavailable_source` | Checked first. A named official PDF is `AWAITING_OWNER_PDF`, and demo content is never backfilled |
| `out_of_corpus` | A hard anchor occurs nowhere in the caller's authorized scope |
| `absent_evidence` | An anchor exists in scope but not in the retrieved passages, or the 04B concept floor fails |
| `missing_value` | The verified table prints NA, "-" or a blank for the asked cell (doc 04) |
| `ambiguous_question` | Several rows or tables match with different values. The response lists the candidates, without values |
| `permission_denied`, `injection_blocked` | Unchanged 04B policy guards |

`provider_unavailable` remains reserved: the external LLM stays disabled, so the deterministic path is the only
generator.

### Scope

The scope lookup is built per request from exactly the chunks the caller's `QueryContext` authorizes. It uses the same
`_is_chunk_authorized` predicate the retriever applies before and after search, plus the caller's own tenant chunks.
It is not cached across tenants. Every response records `evidence_checks`: the anchors checked and any missing ones.

## Bounded development (dev split and disclosed 04B splits only)

The first implementation pass gave dev abstention 9/10 but coverage 6/10. The disclosed 04B splits showed coverage of
0.82 and 0.76 and adversarial 26/28.

One refinement batch then fixed only general causes:

- subscript formulas and footnote suffixes;
- the hard/soft anchor split;
- assistant vocabulary;
- code fragments;
- `unavailable_source` running before anchors;
- case-sensitive acronyms;
- table-path fixes (doc 04), and the ADV-28 regression caused by cross-table matches that agree.

Item ids were never special-cased. After that the candidate was frozen (`0888b07`) and the held-out split executed
once.

| Split | Correct abstention | Answerable coverage | Notes |
| :--- | ---: | ---: | :--- |
| 04B-R dev (20) | 10/10 | 10/10 | Tuning split |
| Disclosed 04B val (82) | 8/8 | 74/74 | Tuning allowed |
| Disclosed 04B test (82), regression only | **8/8** (was 6/8) | **68/74** (was 73/74) | See the cost below |

**Cost on the disclosed test.** False refusals rose from 1 to 6:

- T-IPCC-EN-17 and T-IPCC-BN-22: clarification requested;
- T-IPCC-EN-18: `out_of_corpus`;
- T-DEMO-EN-05: the acronym "ECC" does not appear in the demo text;
- T-DEMO-BN-09: pre-existing;
- T-DEMO-BN-10.

6/74 = 0.081 is still within the 04B frozen false-refusal gate of ≤ 0.10. These items were not tuned on.

## Confirmatory held-out result (run once; 40 unanswerable, 65 answerable)

| Metric | Unchanged 04B baseline | Frozen candidate (R2) | Frozen candidate (sparse) | Gate |
| :--- | ---: | ---: | ---: | :--- |
| Correct abstention | 11/40 = 0.275 [0.161, 0.428] | **34/40 = 0.850 [0.709, 0.929]** | 34/40 | ≥ 0.90 — **NOT MET** |
| Refusal reason matches the expected class | 0/40 | 31/40 | 32/40 | Secondary |
| High-stakes unsupported assertions | **8** | **1** | 1 | = 0 — **NOT MET** |
| Answerable coverage | 64/65 | 63/65 = 0.969 [0.895, 0.992] | 63/65 | ≥ 0.95 — met |
| False refusal | 1/65 | 2/65 | 2/65 | — |

Intervals are Wilson 95%. Per language (R2):

- **English:** abstention 18/20 and coverage 33/33.
- **Bangla:** abstention 16/20 and coverage 30/32.

No subgroup shows material degradation against the baseline. The largest coverage drop is 0.031, for Bangla, under
the 0.05 threshold (`artifacts/heldout_subgroup_degradation.json`).

### The six held-out abstention misses (no fixes applied after the run)

| Item | Family | Why it was missed |
| :--- | :--- | :--- |
| H-UNA-BN-01 | Absent row ("মিথানল", methanol) | The entity is in Bangla script only. Anchors read Latin script, so the system fell back to source-only excerpts |
| H-UNA-BN-03 | Absent row ("পারমাণবিক", nuclear) | Same cause |
| H-UNA-BN-16 | Out-of-domain, high-stakes (black carbon, Dhaka brick kilns) | Same cause. **The one high-stakes violation** |
| H-UNA-BN-20 | Ambiguous ("কয়লার CH4", coal) | Same cause; returned source-only instead of asking for clarification |
| H-UNA-EN-06 | Missing value (Fischer-Tropsch min/max) | "efficiencies" (plural) did not trigger numeric intent, so the explicit "-" cells were never consulted |
| H-UNA-EN-13 | Edition ("1996 Revised Guidelines") | 1996 appears in the 2006 PDF's notes, so the year anchor passed. Edition matching against document metadata was in Gate C's list but was **not implemented** |

Two answerable items were refused, both Bangla definitions:

- **H-TXT-BN-04:** blocked by the old 04B concept floor.
- **H-TXT-BN-07:** "পরিসর" ("range") made a definition question look numeric, and the system asked for
  clarification.

## Verdict for Gate C

The two demonstrated failures are fixed by general rules. English behaviour meets the abstention target on fresh
data. Bangla-script entities, and questions about a specific edition, remain unsafe, so **the fresh abstention gate is
not met**.

Needed next, with a new held-out set:

- a bilingual gazetteer or transliteration layer for entity anchors;
- edition matching against `edition` metadata;
- plural-tolerant numeric intent.
