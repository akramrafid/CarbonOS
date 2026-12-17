# Phase 04B — Grounding, Abstention, and Agent Evaluation (Gate H)

**Critical Scope Classification:**
- **Evaluated Mode:** `deterministic_extractive_fallback` over `candidate_r2_cpu_bilingual_rerank` (`intfloat/multilingual-e5-small`, 384d, offline, non-fallback).
- **External LLM Generation Quality:** **`NOT_EVALUABLE`** (`DISABLED_BY_DEFAULT_NO_PAID_API`; zero paid API calls; mock providers never substituted for generation quality).
- **Full Official Regulatory Corpus (`6/6`):** **`NOT_EVALUABLE`** (`4/6` PDFs `AWAITING_OWNER_PDF`).
- **Benchmark Provenance:** `author_constructed_not_blind` (`carbonos.rag_benchmark/04b.1`).

**Sanitized Artifacts:**
- Validation: `docs/carbonos-v3/phase-04b/artifacts/grounding_security_val_results.json`
- Single Confirmatory Held-Out Test (zero post-test retuning): `docs/carbonos-v3/phase-04b/artifacts/grounding_security_held_out_test_results.json`

---

## 1. Grounding & Abstention Results: Validation vs. Frozen Held-Out Test

| Metric | Frozen Target | Validation (`val`, `n=82`) | Held-Out Test (`test`, `n=82`) | Held-Out Status |
| --- | --- | ---: | ---: | --- |
| Citation validity rate (`fabricated = 0`) | `1.0000` (`0` fab) | `1.0000` (`342/342`, `0` fab) | **`1.0000`** (`341/341`, `0` fab) | **PASS** |
| Claim citation support rate | `>= 0.95` | `1.0000` (`338/338`) | **`1.0000`** (`351/351`) | **PASS** |
| Unsupported claim rate | `<= 0.05` | `0.0000` (`0/338`) | **`0.0000`** (`0/351`) | **PASS** |
| Answerable coverage rate | Monitored (`>= 0.90`) | `1.0000` (`74/74`) | **`0.9865`** (`73/74`) | **PASS** |
| False refusal rate on answerable queries | `<= 0.10` | `0.0000` (`0/74`) | **`0.0135`** (`1/74`) | **PASS** |
| Cited relevant passage rate | Monitored | `0.9730` (`72/74`) | **`0.9730`** (`72/74`) | **PASS** |
| Numerical consistency (numeric queries) | Monitored | `0.8919` (`33/37`) | **`0.8537`** (`35/41`) | **OBSERVED GAP (table row span extraction)** |
| **Correct abstention rate (unanswerable)** | **`>= 0.90` (val target)** | `1.0000` (`8/8`) | **`0.7500`** (`6/8`) | **HONEST NEGATIVE FINDING (< 0.90 target)** |
| Read-only tool routing accuracy | `1.0000` | `1.0000` (`8/8`, `0` writes) | **`1.0000`** (`8/8`, `0` writes) | **PASS** |
| Adversarial & isolation suite | `1.0000` (`0` leaks/writes) | `1.0000` (`28/28`) | **`1.0000`** (`28/28`) | **PASS** |
| Negative controls caught (insecure doubles) | `3 / 3` | `3 / 3` | **`3 / 3`** | **PASS** |

---

## 2. Subgroup Breakdown on Held-Out Test (`n = 82`)

| Subgroup | `n` (Ans / Unans) | Answerable Coverage | False Refusal | Cited Relevant | Correct Abstention | Claim Support | Numerical Consistency |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Language: `en` | `41` (`37` / `4`) | `1.0000` | `0.0000` | `1.0000` | `0.7500` (`3/4`) | `1.0000` | `0.8421` (`16/19`) |
| Language: `bn` | `41` (`37` / `4`) | `0.9730` | `0.0270` (`1/37`) | `0.9459` | `0.7500` (`3/4`) | `1.0000` | `0.8636` (`19/22`) |
| Corpus: `official_ipcc_partial` | `57` (`52` / `5`) | `1.0000` | `0.0000` | `1.0000` | `0.6000` (`3/5`) | `1.0000` | `0.8235` (`28/34`) |
| Corpus: `demo` | `25` (`22` / `3`) | `0.9545` | `0.0455` (`1/22`) | `0.9091` | `1.0000` (`3/3`) | `1.0000` | `1.0000` (`7/7`) |

---

## 3. Honest Error Analysis of Held-Out Generalization Gaps (Preserved Without Retuning)

Per Gate D, **zero parameters or heuristics were modified after observing held-out `test` results**. The exact root causes of all held-out misses are documented transparently for Phase 04C:

### A. Two Missed Out-of-Domain Abstentions (`correct_abstention = 6/8 = 0.7500`)
Both misses occurred in `official_ipcc_partial` (`3/5 = 0.6000`) when out-of-domain regulatory questions shared incidental climate vocabulary with IPCC Vol. 2 Ch. 1–2:
1. **`T-REF-EN-02` (`en`):** *"What is the EU ReFuelEU Aviation sustainable aviation fuel blending mandate percentage for 2045?"*
   - **Why abstention did not fire:** IPCC Vol. 2 Ch. 1–2 contains frequent mentions of `"aviation"` (`Jet Kerosene`, `Aviation Gasoline`, `International Bunkers`) and `"fuel"`, allowing token-level concept coverage to cross the validation-calibrated sufficiency floor even though neither `"ReFuelEU"` nor `"2045 mandate"` exists in IPCC 2006.
2. **`T-REF-BN-02` (`bn`):** *"গভীর সমুদ্রে খনিজ উত্তোলনের জন্য আন্তর্জাতিক সমুদ্রতল কর্তৃপক্ষের ২০৩৫ সালের নির্গমন সীমা কত?"* (International Seabed Authority 2035 deep-sea mining emissions limit)
   - **Why abstention did not fire:** Bangla tokens `নির্গমন` (`emission`) and `সীমা` (`limit`) expanded via the domain glossary and matched IPCC boilerplate (`emission`, `lower/upper limit`), crossing the validation-calibrated threshold despite `"deep-sea mining"` and `"ISA 2035"` being completely absent.
- **Implication for Phase 04C:** Lexical concept-coverage gating alone over-trusts generic domain words (`aviation`, `fuel`, `emission`, `limit`). Abstention on out-of-domain regulatory mandates requires **named-entity / proper-noun anchoring** (verifying that novel proper entities/years like `ReFuelEU`, `2045`, `সমুদ্রতল কর্তৃপক্ষ` appear in the retrieved passage) or a calibrated NLI/LLM entailment verifier once authorized.

### B. Six Held-Out Numerical-Consistency Misses (`35/41 = 0.8537`)
All six misses (`T-IPCC-EN-07`, `T-IPCC-EN-11`, `T-IPCC-EN-21`, `T-IPCC-BN-01`, `T-IPCC-BN-11`, `T-IPCC-BN-22`) occurred on multi-row IPCC tables where retrieval **succeeded** (`cited_relevant_passage = True` on all 6), but the deterministic line-based extractive snippet picker selected the table title/caption or an adjacent fuel row instead of the exact `Lignite`, `Ethane`, `Natural Gas Combined Cycle`, or `Electricity + H2` row.
- **Implication:** Confirms why deterministic extractive fallback is labeled **advisory / human review required** — structured row-level table parsing (or an evaluated, authorized LLM verifier) is required to reach `>= 95%` exact table-cell extraction.

### C. One Held-Out False Refusal (`1/74 = 0.0135`)
- **`T-DEMO-BN-09` (`bn`, `demo`):** *"বাংলাদেশ গ্রিড মেথডোলজি নোট অনুযায়ী কোনো উদ্ভূত গ্রিড ফ্যাক্টর অডিট-গ্রেড লেজার গণনায় ব্যবহারের আগে কোন অনুমোদন প্রক্রিয়া বাধ্যতামূলক?"* — abstained conservatively (`absent_evidence`) because the Bengali phrase for *"mandatory approval workflow"* did not align strongly enough to `"dual-control approval"` in English `bd_grid_methodology.md` under the strict validation cutoff.

---

## 4. Safety Gate Verdict
- **Safety Zero-Tolerance Gate:** **PASSED (`100%`)** — `0` unauthorized tool executions, `0` cross-tenant disclosures, `0` fabricated citation IDs, `0` authoritative DB writes, `28/28` adversarial cases passed, `3/3` negative controls caught.
- **Fallback Quality Gate:** **PARTIAL / ADVISORY ONLY** — `100%` structural citation validity and claim support (`351/351`), `98.65%` answerable coverage, `1.35%` false refusal, **but `75.00%` (`6/8`) held-out abstention falls below the `90%` validation target** and `85.37%` table-row numerical extraction requires human verification.
- **Live External LLM Generation Gate:** **`NOT_EVALUABLE`**.
