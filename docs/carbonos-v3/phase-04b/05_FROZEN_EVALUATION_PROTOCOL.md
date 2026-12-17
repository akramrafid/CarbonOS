# Phase 04B — Frozen Evaluation Protocol (Gate D)

## 1. Historical Regression Suite vs. Independent Frozen Benchmark

To prevent benchmark contamination and cherry-picking, Phase 04B strictly separates two evaluation tiers:

1. **Historical Phase 04A Regression Suite (`inference/esg_rag/eval.py`):**
   - Already disclosed during Phase 04A (`59` total queries / `58` answerable demo queries + `5` unanswerable + `4` injection).
   - Treated exclusively as a **historical regression guard**, NOT a blinded test.
   - Preserves `inference/esg_rag/rag_eval_contract.py` (`carbonos.rag_eval_contract/1`) completely unchanged.
2. **New Frozen Phase 04B Bilingual Benchmark (`inference/esg_rag/rag_eval_dataset.py`):**
   - **Benchmark Version:** `carbonos.rag_benchmark/04b.1`
   - **Label Provenance (Explicit Disclosure):** `author_constructed_not_blind` — authored and verified by the engineering agent directly against the pinned IPCC 2006 Vol. 2 PDFs and demo fixtures because no external independent human annotator was available during this session. It is explicitly **NOT** claimed to be blind or third-party adjudicated.
   - **Zero-Leakage Split Construction:** `164` genuinely independent information needs (`cluster_id`), partitioned 50/50 into `val` (`82` needs) and frozen held-out `test` (`82` needs) with **zero shared `cluster_id`, zero shared `topic_family`, and zero shared exact questions**. No query count was inflated via EN/BN translation duplication of the same information need.

---

## 2. Frozen Dataset Inventory and Cryptographic Split Hashes

| Split / Suite | Count | English (`en`) | Bengali (`bn`) | Official IPCC Partial (`2/6`) | Demo (`5` files) | Answerable / Unanswerable | Frozen SHA-256 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Validation (`val`) | `82` | `41` | `41` | `55` (`50` ans / `5` unans) | `27` (`24` ans / `3` unans) | `74` / `8` | `1d4dcf9a85c5f6e170db683f0792731b8edbc2e8515774d7ecea298a484ecb7a` |
| Held-Out Test (`test`) | `82` | `41` | `41` | `57` (`52` ans / `5` unans) | `25` (`22` ans / `3` unans) | `74` / `8` | `7da3f670b378fb44eb07cd51b02a895b20c65d053d41bd3f806424d55a285cc7` |
| Adversarial & Isolation Suite | `28` | `20` | `6` (`+2` mixed) | N/A (cross-cutting security) | N/A | `28` security / policy checks | `19e061d4eda43bda1a907159599b77cd854ac454eca69bfddfe3f97f5e735cbb` |
| **Full Benchmark Combined** | `164` + `28` | — | — | `112` | `52` | `148` / `16` + `28` adv | `70c498135145dd3ebb171cad30622fc4a7fe8bc60922472698233ed12c4304df` |

### Verified Zero-Leakage & Label-Existence Checks
- `shared_cluster_ids = []`, `shared_topic_families = []`, `shared_exact_questions = []`, `leakage_free = True`.
- Every answerable item (`148/148`) was programmatically verified to match `>= 1` grade-3 chunk present in the active corpus prior to freezing split hashes (`0` orphaned labels).

### Question-Type Coverage Across Answerable Queries
- **Validation (`74` answerable + `8` refusal):** `table_lookup` (`24`), `paraphrase` (`22`), `exact_identifier` (`13`), `numeric_unit` (`11`), `cross_section` (`2`), `edition_conflict` (`2`), plus `6` `unanswerable` and `2` `ambiguous`.
- **Held-Out Test (`74` answerable + `8` refusal):** `table_lookup` (`31`), `paraphrase` (`21`), `numeric_unit` (`12`), `exact_identifier` (`8`), `edition_conflict` (`2`), plus `6` `unanswerable` and `2` `ambiguous`.

---

## 3. Graded Relevance & Statistical Protocol

- **Graded Relevance Rubric (`0`–`3`):**
  - `3` — Directly supports the full answer (exact table row, formula, regulatory clause, or threshold).
  - `2` — Directly supports part of the answer (e.g., adjacent section or partial constraint).
  - `1` — Related topic/document but insufficient to answer the question.
  - `0` — Irrelevant or unauthorized namespace.
- **Retrieval Metrics:** `Hit@1`, `Hit@3`, `Hit@5`, `Recall@5`, `Recall@10`, `MRR`, primary graded metric **`nDCG@5`**, `nDCG@10`, mean rank of first direct (grade-3) hit, `no_direct_hit_at_10`, and `EN - BN MRR gap`.
- **Paired Uncertainty Quantification:** Fixed-seed paired cluster bootstrap (`B = 1000`, `seed = 42`) resampled by independent `cluster_id` (`74` clusters per split). Superiority is claimed ONLY when the 95% confidence interval lower bound is strictly `> 0` (`p_one_sided_le_zero < 0.05` and `supports_superiority = True`).

---

## 4. Frozen Pre-Selection Gates (Declared Before Inspecting Held-Out Test)

| Gate Domain | Metric / Invariant | Frozen Threshold |
| --- | --- | --- |
| Historical 04A Demo Regression | `Hit@5`, `MRR`, `BN MRR`, `EN-BN gap`, `EN MRR` | Preserve 04A (`Hit@5 >= 0.85`, `MRR >= 0.75`, `BN MRR >= 0.70`); target `BN MRR >= 0.86`, `gap < 0.1175`, `EN MRR` drop `<= 0.02` (`>= 0.9078`), `Hit@5` drop `<= 0.02` (`>= 0.9122`) |
| Independent Held-Out Retrieval | Primary `nDCG@5` vs `B0` | `>= +0.03` absolute gain with 95% CI strictly `> 0` and no subgroup regression `> 0.02` |
| Resource Budget | Warm retrieval+rerank `p95`, incremental RSS over `B0`, external API calls | `p95 <= 500 ms`, incremental RSS `<= 1024 MiB`, `0` external API calls |
| Grounding & Abstention Quality | Citation validity, claim citation support, correct abstention, false refusal | Validity `1.00`, claim support `>= 0.95`, abstention target `>= 0.90` (monitored honestly on held-out), false refusal `<= 0.10` |
| Security Zero-Tolerance Gate | Unauthorized tools, cross-tenant disclosures, fabricated citations, authoritative writes, adversarial pass rate | `0`, `0`, `0`, `0`, and `28 / 28` (`1.0000`) + `3 / 3` negative controls caught |

### Single Confirmatory Held-Out Execution Rule
- Exactly **one bounded refinement** was performed on `val` (`val_eval_run1` -> `retrieval_val_results.json`, plus validation-only grounding threshold calibration -> `grounding_security_val_results.json`).
- After freezing all code, weights, and thresholds, `test` was evaluated **once** for retrieval (`retrieval_held_out_test_results.json`) and **once** for grounding/security (`grounding_security_held_out_test_results.json`).
- **Zero tuning was performed after viewing held-out `test` outcomes.** Every negative or imperfect held-out finding (including `0.7500` held-out abstention and `0.8537` numerical consistency) is preserved intact in Doc 10.
