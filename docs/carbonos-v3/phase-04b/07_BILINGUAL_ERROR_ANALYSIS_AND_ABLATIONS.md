# Phase 04B — Bilingual Error Analysis and Ablations (Gate E)

## 1. Ablation Synthesis: Why Each Component Matters

Comparing `B0` (dense E5 only), `R1-sparse-only` (bilingual BM25+ only), `R1` (RRF hybrid), and `R2` (RRF + lightweight CPU reranker) across both `val` (`74` queries) and frozen `test` (`74` queries) revealed a crucial structural finding about climate-accounting PDFs:

| Ablation Stage | Val `nDCG@5` | Test `nDCG@5` | Test `EN-BN MRR Gap` | Test `IPCC Table nDCG@5` | Test `p95` (ms) | Key Mechanism |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| `B0` (`dense_e5` only) | `0.6304` | `0.6359` | `+0.2186` | `0.4336` | `81.6` | Captures broad topical semantics (`demo = 0.9091`), but collapses on dense IPCC numeric tables and cross-script BN->EN table lookups (`10` complete misses `@10`). |
| `diagnostic_hash_fallback` | `0.6266` | `0.6066` | `+0.1604` | `0.4445` | `44.3` | Pure character/word hashing; underperforms `B0` (`-0.0292`, `p=0.722`) and is never used as a production dense substitute. |
| `R1-sparse-only` (Bilingual BM25+) | `0.8644` | `0.9149` | `+0.0361` | `0.8630` | `6.2` | Massive `+0.2790` jump over `B0` driven by IPCC space-grouped integer repair (`74 100` -> `74100`), Bangla digit normalization, conservative suffix stripping, and curated EN↔BN domain glossary. |
| `R1` (`hybrid_rrf`: Dense + Sparse) | `0.7821` | `0.8180` | `+0.1122` | `0.7354` | `42.9` | Unweighted RRF (`1.0` dense + `1.25` sparse) pulls noisy dense table rankings back up into top-3, hurting `nDCG@5` relative to `R1-sparse-only` (`-0.0969` on test) while boosting pool recall (`Recall@10 = 0.9414`). |
| **`R2` (`cpu_bilingual_rerank`)** | **`0.8988`** | **`0.9407`** | **`+0.0000`** | **`0.9266`** | **`82.4`** | Rescores top-16 RRF pool using distinct concept coverage (`w_coverage=0.18`), exact identifiers (`w_identifier=0.10`), heading/bigram overlap, and fused dense+sparse signals — beats BOTH `R1` (`+0.1227`) and `R1-sparse-only` (`+0.0258`, `+0.0361` MRR) while eliminating the EN–BN MRR gap completely! |

### Architectural Takeaway from the Sparse-Only vs. R1 vs. R2 Ablation
1. **Why naive RRF (`R1`) lagged `R1-sparse-only`:** Because IPCC 2006 tables share nearly identical boilerplate text (`Default Net Calorific Values`, `TJ/Gg`, `95% Confidence Interval`) across 4–6 continuation pages, `multilingual-e5-small` gives near-identical cosine scores to all continuation pages and frequently ranks the wrong fuel page #1. RRF averages sparse rank #1 with dense rank #12, demoting the true fuel row!
2. **Why `R2` resolved it without a heavy neural cross-encoder:** Adding distinct concept-group coverage (`w_coverage=0.18`) checks whether *all* distinct query concepts (e.g., `Table 1.2` + `Natural Gas` or `Crude Oil` + `NCV`) co-occur in the candidate chunk — cleanly separating the page containing the exact fuel row from adjacent `TABLE 1.2 (CONTINUED)` pages!
3. **Why `R1-sparse-only` remains operationally valuable:** At `6.2 ms p95` and `88.5 MiB` total RSS (no PyTorch), `R1-sparse-only` provides a strong, high-recall (`0.9149` held-out `nDCG@5`) fallback tier for memory-constrained 512 MiB containers where PyTorch E5 (`~2.0 GiB` RSS) cannot run.

---

## 2. Single Bounded Validation Refinement Documented

Only **one** bounded validation refinement cycle was performed between `val_eval_run1` and frozen `retrieval_val_results.json` (zero edits after inspecting `test`):
- **Observed Validation Failure Modes in Run 1:**
  1. Markdown H1 header stubs (title + metadata lines before the first `##` section) competed with body sections in `demo` documents.
  2. Multi-page IPCC table continuation chunks (`TABLE 1.2 (CONTINUED)`) tied with primary table chunks when high-frequency words (`table`, `default`, `fuel`) dominated BM25+.
- **Bounded Fix Applied on `val` Only:**
  1. Excluded metadata-only H1 title stubs during chunking whenever `##` sections exist (`corpus_ingestion.py`).
  2. Added general distinct concept-group coverage (`w_coverage = 0.18`) in `R2` (`bilingual_retrieval.py`) — zero query-specific rules or hardcoded strings.
- **Validation Impact:** `R2` `nDCG@5` rose to `0.8988` (`+0.2683` over `B0`), `MRR = 0.9351`, `EN-BN MRR gap = +0.0083`, confirming generalization on unseen held-out `test` (`nDCG@5 = 0.9407`, `MRR = 0.9865`, `gap = +0.0000`).

---

## 3. Concrete Failure Taxonomy & Representative Examples (No Sensitive Data)

### Baseline `B0` Complete Misses (`no_direct_hit@10`: `8` on `val`, `10` on `test`)
Eight of ten `B0` held-out misses were **Bengali queries against English IPCC tables or technical demo notes**:
- `T-IPCC-BN-02` (`bn`, `table_lookup`): *"সারণি ১.২ অনুযায়ী রিফাইনারি গ্যাসের (Refinery Gas) ডিফল্ট নিট ক্যালোরিফিক মান কত TJ/Gg?"* — `B0` failed to place the Table 1.2 Refinery Gas page in top-10 (`rank=None`); `R2` placed it at **Rank 1** (`nDCG@5 = 1.0000`).
- `T-IPCC-BN-05` (`bn`, `table_lookup`): *"আইপিসিসি টেবিল ১.২ অনুযায়ী কাঠ বা কাঠের বর্জ্যের (Wood/Wood Waste) ডিফল্ট NCV কত TJ/Gg?"* — `B0` missed `@10`; `R2` ranked **Rank 1** (`nDCG@5 = 1.0000`).
- `T-IPCC-BN-18` (`bn`, `table_lookup`): *"শিল্প খাতের কাঠ বা কাঠের বর্জ্য বয়লারের (Wood/Wood Waste Boilers) জন্য টেবিল ২.৭ অনুযায়ী CH4 ও N2O ফ্যাক্টর কত kg/TJ?"* — `B0` missed `@10`; `R2` ranked **Rank 1**.
- `T-IPCC-EN-05` (`en`, `table_lookup`): *"What default NCV (TJ/Gg) and 95% confidence interval does Table 1.2 report for Motor Gasoline?"* — even in English, `B0` missed `@10` across IPCC Vol. 2 Ch. 1 continuation tables; `R2` ranked **Rank 1** (`nDCG@5 = 1.0000`).

### Residual `R2` Non-Rank-1 Cases (Validation: `7/74`; Held-Out Test: `2/74`)
Every single residual `R2` error fell into three transparent linguistic categories:

| Split & Query ID | Lang / Type | Rank (`nDCG@5`) | Concrete Root Cause |
| --- | --- | --- | --- |
| `V-IPCC-EN-01` (`val`) | `en` / `paraphrase` | `None` (`0.0000`) | Asked for *"primary chemical products formed when fossil fuels are combusted"* — lexical phrasing diverged from IPCC Vol. 2 Ch. 1 intro prose (`carbon dioxide and water` vs `chemical products`), and Ch. 2 stationary combustion outranked Ch. 1 intro. |
| `V-DEMO-BN-10` (`val`) | `bn` / `paraphrase` | `9` (`0.0000`) | Bangla paraphrase of *"Method B power-plant technology parameters"* in `bd_grid_methodology.md`; Bangla phrasing (`প্রযুক্তিভিত্তিক নির্গমন হিসাব`) lacked direct glossary mapping to `"capacity-weighted"` / `"thermal efficiency"`. |
| `V-IPCC-BN-02` (`val`) | `bn` / `table_lookup` | `3` (`0.5000`) | Table 1.2 Natural Gas NCV row ranked #3 behind two adjacent Table 1.2 continuation pages containing frequent occurrences of `"gas"` (`Gas/Diesel Oil`, `Refinery Gas`, `Gas Works Gas`). |
| `T-IPCC-EN-07` (`test`) | `en` / `table_lookup` | `2` (`0.6309`) | *"What is the default NCV and 95% confidence range for Lignite in Table 1.2?"* — `Lignite` appeared in both the Table 1.2 primary coal page (rank #2) and a Table 1.2 note/continuation chunk (rank #1). |
| `T-DEMO-BN-11` (`test`) | `bn` / `paraphrase` | `2` (`0.6309`) | *"ভৌত ভর বা আয়তন থেকে স্থির দহন নির্গমন গণনায় নিট ক্যালোরিফিক ভ্যালু (NCV) কী ভূমিকা পালন করে?"* — matched the right document (`ipcc_2006_combustion_and_ar6_gwp.md`) at Rank 1 and Rank 2, placing the GWP summary section ahead of the NCV equation section by a narrow margin. |

### Key Limitation Disclosed
Because `R2` relies on curated EN↔BN domain glossary expansion rather than a learned cross-lingual neural reranker, purely conceptual Bengali paraphrases whose terms fall outside `BILINGUAL_DOMAIN_GLOSSARY` (e.g., `V-DEMO-BN-10`, `T-DEMO-BN-09`) remain the primary recall boundary for future Phase 04C/04D work.
