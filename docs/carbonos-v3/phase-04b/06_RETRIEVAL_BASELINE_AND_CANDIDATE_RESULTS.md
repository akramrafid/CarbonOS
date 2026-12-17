# Phase 04B — Retrieval Baseline and Candidate Results (Gate E)

All primary retrieval results below were measured offline on CPU using the real `intfloat/multilingual-e5-small` dense model (`384`-dim, `is_fallback=false`, `HF_HUB_OFFLINE=1`). The deterministic hash fallback is reported strictly as a separate diagnostic (`diagnostic_hash_fallback`) and never substitutes for Baseline `B0`.

**Sanitized Machine-Readable Artifacts:**
- Validation split: `docs/carbonos-v3/phase-04b/artifacts/retrieval_val_results.json`
- Single confirmatory held-out test split: `docs/carbonos-v3/phase-04b/artifacts/retrieval_held_out_test_results.json`

---

## 1. Frozen Held-Out Test Split Results (`n = 74` Answerable Independent Needs; Single Run)

| Method | `nDCG@5` (Primary) | `nDCG@10` | `MRR` | `Hit@1` | `Hit@3` | `Hit@5` | `Recall@5` | `Recall@10` | `No-Hit@10` | `EN-BN MRR Gap` | Warm `p50 / p95` (ms) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `baseline_dense_e5` (`B0`) | `0.6359` | `0.6711` | `0.6470` | `0.5676` | `0.6757` | `0.7568` | `0.7007` | `0.7912` | `10` | `+0.2186` | `59.3 / 81.6` |
| `diagnostic_hash_fallback` (Diag) | `0.6066` | `0.6417` | `0.6004` | `0.4595` | `0.6892` | `0.7838` | `0.7237` | `0.8187` | `8` | `+0.1604` | `37.5 / 44.3` |
| `candidate_r1_dense_only` (Ablation) | `0.6359` | `0.6711` | `0.6470` | `0.5676` | `0.6757` | `0.7568` | `0.7007` | `0.7912` | `10` | `+0.2186` | `35.5 / 37.5` |
| `candidate_r1_sparse_only` (Ablation) | `0.9149` | `0.9235` | `0.9504` | `0.9054` | `1.0000` | `1.0000` | `0.9286` | `0.9538` | `0` | `+0.0361` | `3.6 / 6.2` |
| `candidate_r1_bilingual_hybrid_rrf` (`R1`) | `0.8180` | `0.8401` | `0.8340` | `0.7432` | `0.9054` | `0.9595` | `0.8746` | `0.9414` | `1` | `+0.1122` | `39.4 / 42.9` |
| **`candidate_r2_cpu_bilingual_rerank` (`R2`)** | **`0.9407`** | **`0.9518`** | **`0.9865`** | **`0.9730`** | **`1.0000`** | **`1.0000`** | **`0.9331`** | **`0.9662`** | **`0`** | **`+0.0000`** | **`70.9 / 82.4`** |

### Paired Cluster Bootstrap Uncertainty on Held-Out Test (`B = 1000`, `seed = 42`, `74` Independent Clusters)

| Comparison | Metric | Baseline Mean | Candidate Mean | Point Delta | 95% Bootstrap CI | One-Sided `p (<= 0)` | Supports Superiority? |
| --- | --- | ---: | ---: | ---: | --- | ---: | --- |
| `diagnostic_hash_fallback` vs `B0` | `nDCG@5` | `0.6359` | `0.6066` | `-0.0292` | `[-0.1203, +0.0691]` | `0.722` | **No** |
| `R1` (`hybrid_rrf`) vs `B0` | `nDCG@5` | `0.6359` | `0.8180` | `+0.1821` | `[+0.1292, +0.2383]` | `0.000` | **Yes** |
| `R1` (`hybrid_rrf`) vs `B0` | `MRR` | `0.6470` | `0.8340` | `+0.1870` | `[+0.1299, +0.2477]` | `0.000` | **Yes** |
| `R1-sparse-only` vs `B0` | `nDCG@5` | `0.6359` | `0.9149` | `+0.2790` | `[+0.1973, +0.3650]` | `0.000` | **Yes** |
| **`R2` (`cpu_bilingual_rerank`) vs `B0`** | **`nDCG@5`** | **`0.6359`** | **`0.9407`** | **`+0.3048`** | **`[+0.2193, +0.3939]`** | **`0.000`** | **Yes** |
| **`R2` (`cpu_bilingual_rerank`) vs `B0`** | **`MRR`** | **`0.6470`** | **`0.9865`** | **`+0.3395`** | **`[+0.2444, +0.4305]`** | **`0.000`** | **Yes** |
| **`R2` (`cpu_bilingual_rerank`) vs `B0`** | **`Hit@5`** | **`0.7568`** | **`1.0000`** | **`+0.2432`** | **`[+0.1486, +0.3514]`** | **`0.000`** | **Yes** |
| **`R2` vs `R1`** | **`nDCG@5`** | **`0.8180`** | **`0.9407`** | **`+0.1227`** | **`[+0.0706, +0.1779]`** | **`0.000`** | **Yes** |
| **`R2` vs `R1`** | **`MRR`** | **`0.8340`** | **`0.9865`** | **`+0.1525`** | **`[+0.0930, +0.2173]`** | **`0.000`** | **Yes** |

---

## 2. Held-Out Test Subgroup Breakdown (Language, Corpus, Question Type)

### By Language (`en` = 37, `bn` = 37)

| Method | `EN nDCG@5` | `BN nDCG@5` | `EN MRR` | `BN MRR` | `EN-BN MRR Gap` | `EN Hit@1` | `BN Hit@1` |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `B0` (`baseline_dense_e5`) | `0.7404` | `0.5313` | `0.7563` | `0.5377` | `+0.2186` | `0.6757` | `0.4595` |
| `R1-sparse-only` | `0.9366` | `0.8932` | `0.9685` | `0.9324` | `+0.0361` | `0.9459` | `0.8649` |
| `R1` (`hybrid_rrf`) | `0.8671` | `0.7688` | `0.8901` | `0.7779` | `+0.1122` | `0.8108` | `0.6757` |
| **`R2` (`cpu_bilingual_rerank`)** | **`0.9511`** | **`0.9303`** | **`0.9865`** | **`0.9865`** | **`+0.0000`** | **`0.9730`** | **`0.9730`** |

### By Corpus Scope (`official_ipcc_partial` = 52, `demo` = 22)

| Method | `IPCC Partial nDCG@5` | `IPCC Partial MRR` | `IPCC Partial Hit@5` | `Demo nDCG@5` | `Demo MRR` | `Demo Hit@5` |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `B0` (`baseline_dense_e5`) | `0.5203` | `0.5361` | `0.6923` | `0.9091` | `0.9091` | `0.9091` |
| `R1-sparse-only` | `0.8860` | `0.9391` | `1.0000` | `0.9832` | `0.9773` | `1.0000` |
| `R1` (`hybrid_rrf`) | `0.7698` | `0.7926` | `0.9615` | `0.9318` | `0.9318` | `0.9545` |
| **`R2` (`cpu_bilingual_rerank`)** | **`0.9226`** | **`0.9904`** | **`1.0000`** | **`0.9832`** | **`0.9773`** | **`1.0000`** |

### By Question Type (Held-Out Test)

| Question Type (`n`) | `B0 nDCG@5` | `R1 nDCG@5` | `R2 nDCG@5` | `R2 vs B0 Gain` | `R2 Hit@1` |
| --- | ---: | ---: | ---: | ---: | ---: |
| `table_lookup` (`31`) | `0.4336` | `0.7354` | **`0.9266`** | `+0.4930` | `0.9677` |
| `numeric_unit` (`12`) | `0.6011` | `0.8143` | **`0.9515`** | `+0.3504` | `1.0000` |
| `paraphrase` (`21`) | `0.8230` | `0.8772` | **`0.9369`** | `+0.1139` | `0.9524` |
| `exact_identifier` (`8`) | `0.9360` | `0.9424` | **`0.9736`** | `+0.0376` | `1.0000` |
| `edition_conflict` (`2`) | `0.8155` | `1.0000` | **`1.0000`** | `+0.1845` | `1.0000` |

**Zero subgroup regressions:** Every single language, corpus, and question-type subgroup improved strictly under `R2` relative to `B0`.

---

## 3. Validation Split Results (`n = 74` Answerable) & Historical 04A Demo Comparison

### Frozen Validation Summary (After Single Bounded Refinement)
- `B0`: `nDCG@5 = 0.6304`, `MRR = 0.6577` (`EN = 0.7487`, `BN = 0.5667`, gap `+0.1820`), `Hit@5 = 0.7973`, `p95 = 62.8 ms`.
- `R1-sparse-only`: `nDCG@5 = 0.8644` (`+0.2340`, 95% CI `[+0.1391, +0.3267]`), `MRR = 0.9104`, `p95 = 7.3 ms`.
- `R1`: `nDCG@5 = 0.7821` (`+0.1517`, 95% CI `[+0.0934, +0.2029]`), `MRR = 0.8126`, `p95 = 49.5 ms`.
- **`R2`**: `nDCG@5 = 0.8988` (`+0.2683` vs `B0`, 95% CI `[+0.1755, +0.3579]`; `+0.1166` vs `R1`, 95% CI `[+0.0704, +0.1713]`), `MRR = 0.9351` (`EN = 0.9392`, `BN = 0.9309`, gap `+0.0083`), `Hit@5 = 0.9730`, `p95 = 101.5 ms`.

### Historical Phase 04A Demo Regression Comparison (`58` Answerable Queries)

| Method | `Hit@1` | `Hit@3` | `Hit@5` | `MRR` | `EN MRR` | `BN MRR` | `EN-BN Gap` | `p95` (ms) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Phase 04A Reproduced (`eval.py` unchanged) | `0.8305` | `0.8983` | `0.9322` | `0.8701` | `0.9278` | `0.8103` | `+0.1175` | — |
| `R1` (`candidate_r1_bilingual_hybrid_rrf`) | `0.8448` | `0.9655` | `1.0000` | `0.9072` | `0.9149` | `0.8994` | `+0.0155` | `7.1` |
| **`R2` (`candidate_r2_cpu_bilingual_rerank`)** | `0.8448` | `0.9483` | **`1.0000`** | `0.9066` | `0.9052` | **`0.9080`** | **`-0.0029`** | `31.5` |

> **Honest Minor Discrepancy Recorded:** On the historical 58-query demo suite, `R2` cleared every frozen Phase 04A contract (`Hit@5 = 1.0000 >= 0.85`, `MRR = 0.9066 >= 0.75`, `BN MRR = 0.9080 >= 0.86`, `|gap| = 0.0029 < 0.1175`), while its historical demo `EN MRR` (`0.9052`) sat **`0.0026` below** the soft `0.9078` (`0.9278 - 0.02`) target due to 3 within-document section rank swaps (`RAG-EN-20`, `RAG-EN-25`, `RAG-EN-28` where the correct file ranked #1/#2 under section-level chunking vs coarse whole-file chunking in 04A). `R1` cleared all historical targets (`EN MRR = 0.9149`, `BN MRR = 0.8994`). On the independent frozen held-out test split, `R2` decisively beat `B0` (`+0.3048` `nDCG@5`) and `R1` (`+0.1227` `nDCG@5`) with `EN MRR = 0.9865` vs `B0 0.7563`.

---

## 4. Promotion Decision (Per Method & Corpus)

- **`candidate_r2_cpu_bilingual_rerank` (`R2`) — PROMOTED** for `PARTIAL_OFFICIAL_IPCC_ONLY` and `demo` scopes (`nDCG@5 = 0.9407` held-out, `+0.3048` over `B0`, 95% CI `[+0.2193, +0.3939]`, `EN-BN gap = 0.0000`, `p95 = 82.4 ms <= 500 ms`, incremental RSS `+17.34 MiB <= 1024 MiB`).
- **`candidate_r1_sparse_only` — RETAINED AS LOW-MEMORY OPERATIONAL FALLBACK** (`nDCG@5 = 0.9149` held-out, `p95 = 6.2 ms`, `88.5 MiB` total RSS with zero PyTorch footprint — explicitly reported when `ESG_FAST_EMBEDDING=1` or `torch` is unavailable).
- **`baseline_dense_e5` (`B0`) — SUPERSEDED** by `R2` (`0.6359` vs `0.9407` held-out `nDCG@5`).
- **Full Official Regulatory Corpus (`6/6`) — `NOT_EVALUABLE`** until the 4 missing official PDFs are supplied and independently evaluated.
