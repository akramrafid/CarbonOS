# Phase 04B — Research, Model, and License Review (Gate B)

## 1. Primary Literature and Official Documentation Review

All architectural choices in Phase 04B are grounded in primary IR/RAG literature and official runtime documentation rather than unverified heuristics or heavyweight agent frameworks:

| Topic | Primary Reference | Concrete Engineering Takeaway Applied in Phase 04B |
| --- | --- | --- |
| Sparse Lexical Retrieval (BM25 / BM25+) | Robertson & Zaragoza (2009), *The Probabilistic Relevance Framework: BM25 and Beyond* (FnTIR); Lv & Zhai (2011), *Lower-Bounding Term Frequency Normalization* (CIKM) | Implemented pure-Python BM25+ (`k1=1.5`, `b=0.75`, `delta=0.5`) with zero third-party index server; prevents length-normalization penalty from crushing short table headers or exact regulatory codes (`Table 1.2`, `S.R.O. 53-Ain/2023`). |
| Multilingual Dense Embeddings | Wang et al. (2024), *Multilingual E5 Text Embeddings: A Technical Report* (`intfloat/multilingual-e5-small`) | Preserved asymmetric instruction prefixes (`"query: "` vs `"passage: "`) and L2-normalized cosine similarity on the existing `384`-dim model without downloading unreviewed checkpoints. |
| Deterministic Rank Fusion | Cormack, Clarke & Buettcher (2009), *Reciprocal Rank Fusion Outperforms Condorcet and Individual Rank Learning Methods* (SIGIR) | Used deterministic RRF (`rrf_k=40`, `rrf_dense_weight=1.0`, `rrf_sparse_weight=1.25`) in Candidate `R1` to combine uncalibrated cosine scores and unbounded BM25+ scores without overfitting scale parameters. |
| Multi-Stage Reranking & Resource Tradeoffs | Nogueira & Cho (2019), *Passage Re-ranking with BERT*; Formal et al. (2021), *SPLADE* | Evaluated lightweight CPU-safe multi-feature bilingual reranker (`R2`) over a bounded top-N pool (`pool_depth=16`) instead of adding a second 500 MB–2 GB neural cross-encoder (e.g., `bge-reranker-v2-m3`) that would violate Render's 512 MB–2 GB CPU RAM envelope and offline CI determinism. |
| Contextual Chunking & Table Fidelity | Anthropic (2024), *Contextual Retrieval*; IPCC 2006 Vol. 2 PDF layout inspection | Preserved section heading + table title metadata on every chunk and separated normalized `search_text` (handling IPCC space-grouped thousands like `74 100` -> `74100` and Bangla digits) from byte-faithful `verbatim_text`. |
| Citation Grounding vs. Entailment | Gao et al. (2023), *Enabling Large Language Models to Generate Text with Citations* (ALCE, EMNLP); Rashkin et al. (2023), *AIS* | Explicitly separated **citation identifier validity** (structural check) from **claim entailment / numerical consistency** (substantive check). Never treats a valid citation ID as proof of regulatory truth. |
| Selective Answering & Abstention | Kamath et al. (2020), *Selective Question Answering under Domain Shift* (ACL) | Separated refusal taxonomy (`absent_evidence`, `ambiguous_question`, `unavailable_source`, `conflicting_editions`, `permission_denied`, `injection_blocked`) and reported honest held-out abstention generalization (`0.7500` on unseen test vs `1.0000` on validation). |
| Prompt Injection & Data/Control Separation | OWASP Top 10 for LLM Applications (2025, LLM01 Prompt Injection, LLM06 Excessive Agency, LLM02 Sensitive Information Disclosure); Greshake et al. (2023), *Indirect Prompt Injection* | Enforced deterministic policy guards outside any model, fixed 5-tool read-only allow-list, server-derived `Principal` identity, and untrusted-content quarantine for retrieved text and tool outputs. |

---

## 2. Model and Runtime Component Review (Model Cards & License Audit)

No new third-party ML packages, unpinned model downloads, or `trust_remote_code=True` loaders were introduced in Phase 04B.

### Component 1: Dense Embedding Model (Existing Baseline, Reused)
- **Model ID:** `intfloat/multilingual-e5-small` (loaded strictly offline via `HF_HUB_OFFLINE=1` from local Hugging Face cache when `sentence-transformers` + `torch` are installed; never executes remote code).
- **License:** MIT License (verified upstream model card; permits commercial and internal indexing use without redistribution of restricted third-party corpora).
- **Languages Supported:** 100 languages including English (`en`) and Bengali (`bn`), trained on mMARCO / multilingual NLI / Wikipedia bitext.
- **Architecture & Output:** 12-layer XLM-RoBERTa-small backbone (~118M parameters), `384`-dimensional L2-normalized embeddings, max sequence length `512` tokens.
- **Measured Runtime Footprint (Windows 11 CPU, Python 3.13.1):**
  - Process RSS before dense load: `60.85 MiB`
  - Process RSS immediately after PyTorch + E5 load: `1,998.10 MiB` (`+1,937.25 MiB`)
  - Warm embedding time for `243` corpus chunks: `1,451.28 ms` (`~5.97 ms/chunk`)
  - Single-query dense latency (`p50 / p95`): `58.8 ms / 62.8–81.6 ms`
- **Operational Constraint Identified:** Full PyTorch + E5 RSS (~`2.0 GiB` on Windows CPU) **exceeds Render Free 512 MiB** and sits near a 2 GiB container limit. Therefore, dense embeddings remain lazy-loaded, optional in `requirements-esg.txt`, and backed by deterministic sparse-only / hash fallback modes (explicitly reported, never disguised as dense E5).

### Component 2: Candidate R1 — Bilingual BM25+ + RRF (`inference/esg_rag/bilingual_retrieval.py`)
- **License:** First-party CarbonOS code (project internal; zero external dependencies beyond Python stdlib).
- **Design:** Unicode NFC normalization, Bangla-to-ASCII digit conversion (`০-৯` -> `0-9`), conservative Bangla inflectional suffix stripping (`>= 4` stem chars preserved), PDF kerning and IPCC space-grouped integer repair (`74 100` -> `74100`, `search_text` only), curated bidirectional EN↔BN climate/GHG glossary expansion, and deterministic BM25+ (`k1=1.5, b=0.75, delta=0.5`) fused with `B0` via RRF (`rrf_k=40`, `rrf_dense_weight=1.0`, `rrf_sparse_weight=1.25`).
- **Measured Incremental Footprint:** `< 20 MiB` over `B0`; standalone `candidate_r1_sparse_only` uses `88.54 MiB` total process RSS (no PyTorch) with `p95 = 1.31–6.21 ms`.

### Component 3: Candidate R2 — Lightweight CPU-Safe Bilingual Reranker (`inference/esg_rag/bilingual_retrieval.py`)
- **License:** First-party CarbonOS code; **0 MB** additional neural model weights, **0** extra dependencies, **0** `trust_remote_code`.
- **Transparent Linear Feature Composition (`DEFAULT_R2_CONFIG`, bounded top-16 RRF pool, frozen on validation):**
  - `pool_depth = 16`, `rrf_k = 40`, `rrf_dense_weight = 1.0`, `rrf_sparse_weight = 1.25`
  - `w_rrf = 0.28` (normalized RRF rank score)
  - `w_dense = 0.20` (dense cosine similarity)
  - `w_sparse = 0.18` (normalized bilingual BM25+ score)
  - `w_coverage = 0.18` (distinct query concept coverage across raw + glossary-expanded concept groups — resolves multi-page IPCC table continuations)
  - `w_identifier = 0.10` (exact section/table/equation/S.R.O./numeric identifier alignment)
  - `w_heading = 0.04` (bilingual section-heading overlap)
  - `w_proximity = 0.02` (expanded bigram proximity overlap)
- **Measured Incremental Footprint:** `+17.34–18.54 MiB` RSS over `B0`; reranking latency `p95 = 41.6–49.3 ms`; total warm retrieval + rerank `p95 = 82.4–101.5 ms` (well within the `<= 500 ms` frozen budget).

### Pinned Local Evaluation Runtime Versions
- Python `3.13.1`, `pydantic 2.13.4`, `fastapi 0.109.2`, `sqlalchemy 2.0.49`, `pdfplumber 0.11.10`, `numpy 2.2.6`, `sentence-transformers 5.6.0`, `torch 2.6.0+cu124` (CPU execution in all eval runs).

### Component 4: Neural Cross-Encoder Alternatives Evaluated and Rejected (Decision A2)
| Candidate Cross-Encoder | License | Parameter / RAM Cost | Decision & Rationale |
| --- | --- | --- | --- |
| `BAAI/bge-reranker-v2-m3` | MIT | ~568M params (~2.3 GB fp32 weights + PyTorch overhead) | **Rejected** — fails CPU latency (`> 1.5 s` for 25 pairs on CPU) and violates 1–2 GB container memory envelope alongside E5. |
| `jinaai/jina-reranker-v2-base-multilingual` | CC-BY-NC-4.0 / custom | ~278M params; requires `trust_remote_code=True` | **Rejected** — non-commercial CC-BY-NC license incompatible with enterprise SaaS and `trust_remote_code` forbidden by Gate B. |
| `cross-encoder/mmarco-mMiniLMv2-L12-H384-v1` | Apache-2.0 | ~118M params (~470 MB weights + runtime buffers) | **Deferred** — adds ~500+ MB download and CPU latency without proving necessity after lightweight `R2` achieved `0.9407` held-out `nDCG@5` (`+0.3048` over `B0`, `0.0000` EN–BN MRR gap). |

### Component 5: Generation Provider Status
- **External LLM (`GEMINI_API_KEY`):** Disabled by default in offline/CI/dev environments (`external_llm_status = "DISABLED_BY_DEFAULT_NO_PAID_API"`). Zero external API calls made (`\$0.00` spend). External LLM generation quality remains honestly classified **`NOT_EVALUABLE`** until owner approves provider processing terms, privacy boundary, and budget.
- **Deterministic Extractive Fallback:** Evaluated independently in Gate H; explicitly labeled `"Deterministic extractive fallback (external LLM disabled)"` in both API envelopes and Copilot UI.
