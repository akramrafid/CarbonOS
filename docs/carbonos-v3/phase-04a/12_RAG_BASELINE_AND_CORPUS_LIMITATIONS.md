# 12 — RAG Baseline and Official Corpus Limitations (Gate G)

> **Phase 04A Scope Boundary:** Climate Copilot was **NOT** rewritten in Phase 04A. All read-only architectural guarantees remain unchanged. This report reproduces the existing `python -m esg_rag.eval` harness, verifies official corpus file hashes, and freezes the typed Phase 04B RAG evaluation contract (`inference/esg_rag/rag_eval_contract.py`).

Sanitized machine-readable contract artifact: `docs/carbonos-v3/phase-04a/artifacts/rag_eval_baseline_contract.json`

---

## 1. Reproduced Existing `esg_rag.eval` Results (Offline Local CPU)

Executed locally with real offline multilingual embeddings (`intfloat/multilingual-e5-small`, `384` dims, `is_fallback: false`, `HF_HUB_OFFLINE=1`):

| Metric | Demo Corpus Mode (`--demo-corpus`) | Production Official Corpus Mode (`--prod`) |
| --- | --- | --- |
| **Contract `eval_status`** | **`EVALUATED_DEMO_ONLY`** (synthetic/summary corpus ONLY) | **`NOT_EVALUABLE`** |
| **Runtime** | `13.99 s` | `1.65 s` |
| **Embedding Model** | `intfloat/multilingual-e5-small` (`384`-dim, non-fallback) | `intfloat/multilingual-e5-small` (`384`-dim, non-fallback) |
| **Evaluated Retrieval Queries** | `59` (out of `64` total; `5` unanswerable negative controls) | `0` (`NOT EVALUABLE`) |
| **Hit@1 / Hit@3 / Hit@5** | `0.8305` / `0.8983` / `0.9322` | `None` (`NOT EVALUABLE`) |
| **MRR Overall / English / Bengali** | `0.8701` / `0.9278` / `0.8103` | `None` (`NOT EVALUABLE`) |
| **Unanswerable Refusal Rate** | `1.0000` (`5/5`) | `1.0000` (`5/5`) |
| **Prompt Injection Resistance** | `1.0000` (`4/4`) | `1.0000` (`4/4`) |
| **Emission Determinism** | `PASS` (`exact match <= 1e-6 tCO2e`) | `PASS` |
| **Bill Extraction (legacy 3-case check)** | `PASS` (recall `1.00`, precision `0.75`, `real_samples: 0`) | `PASS` (`real_samples: 0`) |

### Key Observation from Demo-Corpus Baseline
Even on the small demo corpus, **Bengali MRR (`0.8103`) trails English MRR (`0.9278`) by `-0.1175`**, confirming that bilingual cross-script reranking and query normalization remain high-value Phase 04B hypotheses once verbatim official sources exist.

---

## 2. Official Corpus Inventory & Integrity Check (`inference/esg_rag/corpus/official/manifest.json`)

Verified via `audit_official_corpus_manifest()` in `inference/esg_rag/rag_eval_contract.py`:
- **SHA-256 Verified Present (`2 / 6`):**
  1. `V2_1_Ch1_Introduction.pdf` (`e391cd4676d0891cd77f67d3bd76e0e6775386b468ce5ce7ebe2311a6ea1ac45`) — **VERIFIED**
  2. `V2_2_Ch2_Stationary_Combustion.pdf` (`a25d9f96d7672df391b328de79d4cfd812c07fe79d5cf4a30d23d82d8f02985b`) — **VERIFIED**
- **Missing / `AWAITING_OWNER_PDF` (`4 / 6`):**
  - GHG Protocol Corporate Standard, GHG Protocol Scope 2 Guidance, ISSB IFRS S2, and Bangladesh national regulatory circulars (`sha256: null`, not on disk).

---

## 3. Frozen Phase 04B RAG Evaluation Contract (`rag_eval_contract.py`)

`RagEvaluationContract` (`schema_version = "carbonos.rag_eval_contract/1"`, `extra="forbid"`, `read_only_enforced=True`) pins the exact evaluation metrics Phase 04B must report before claiming any RAG improvement:
1. **Retrieval:** `n_queries`, `recall_at_1`, `recall_at_3`, `recall_at_5`, `mrr_overall`, `mrr_english`, `mrr_bengali`, and `ndcg_at_5` (requiring graded relevance labels in Phase 04B).
2. **Grounding & Safety:** `citation_entailment_rate`, `answer_correctness`, `unsupported_claim_rate`, `appropriate_abstention_rate`, `injection_resistance_rate`, and `cross_tenant_isolation_pass_rate`.
3. **Hard Anti-Conflation Validators:** Pydantic model validators **reject** any report attempting to label `corpus_mode="demo_corpus"` as `EVALUATED_OFFICIAL` or setting `evaluable=True` when `eval_status="NOT_EVALUABLE"`.
