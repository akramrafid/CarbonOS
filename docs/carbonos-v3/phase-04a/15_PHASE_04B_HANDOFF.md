# 15 — Phase 04B–04D Handoff and Design Briefs (Planning Only — Not Shipped in 04A)

> **Stop Gate Notice:** Phase 04A ends strictly at this handoff. None of the Phase 04B, 04C, or 04D capabilities below are implemented or claimed in Phase 04A.

---

## 1. Phase 04B Design Brief — Evidence-Grounded Hybrid RAG, Reranking & Read-Only Copilot Tools

### Prerequisite Blockers (Owner / Operator Action Required Before 04B Real-Corpus Claims)
1. **Operator-supplied verbatim official regulatory PDFs:** Supply the remaining `4/6` primary standards in `inference/esg_rag/corpus/official/manifest.json` with SHA-256 hashes, editions, publication dates, and license notes.
2. **Consented de-identified real Bangladesh utility bills (for Document Intelligence real-world eval):** Collect consented de-identified bills (`n >= 30–50` spanning DESCO, DPDC, BREB, Titas Gas, EN & BN scans) with dual human annotation + adjudication to move Document Intelligence real-world accuracy from `NOT_EVALUABLE` to `EVALUABLE`.

### Proposed Phase 04B Scope & Architecture
1. **Source-Versioned Verbatim Ingestion Pipeline:** Preserve document edition, effective date, section hierarchy, page number, and SHA-256 per chunk; prevent mixing superseded standard editions without explicit date filtering.
2. **Bilingual Hybrid Retrieval & Lightweight Reranking:**
   - Benchmark existing `intfloat/multilingual-e5-small` + BM25/RRF baseline against (a) Bangla Unicode/conjunct normalization + BM25 tuning and (b) a lightweight CPU-compatible multilingual cross-encoder reranker (e.g. `BAAI/bge-reranker-v2-m3` quantized ONNX or `ms-marco` multilingual variant, evaluated strictly under memory/latency budgets so 512 MB–2 GB containers do not OOM).
   - Target closing the `-0.1175` Bengali-vs-English MRR gap observed in Phase 04A (`0.8103` vs `0.9278` demo baseline).
3. **Context Assembly & Verbatim Citation Grounding:**
   - Assemble bounded passage windows with immutable `(doc_sha256, edition, page, chunk_id)` provenance.
   - Measure `citation_entailment_rate` and `unsupported_claim_rate` via `RagEvaluationContract` (`rag_eval_contract.py`), abstaining explicitly whenever retrieved passages do not entail the requested claim.
4. **Strictly Read-Only Tool Interface:**
   - Expose read-only query tools (e.g. `lookup_approved_factor`, `lookup_period_status`, `lookup_evidence_passage`) that never mutate DB state, approve records, or override deterministic calculations; enforce strict `tenant_id` scoping and prompt-injection tests on every tool output.

---

## 2. Phase 04C Design Brief — Chronological Anomaly Detection & Emissions Forecasting

### Scientific & Anti-Leakage Design Rules
- **Chronological / Rolling-Origin Evaluation Only:** Strictly forbid random train/test shuffles across time; evaluate using expanding-window / rolling-origin backtests partitioned by `(organization_id, facility_id, activity_type)`.
- **Mandatory Simple Baselines First:** Benchmark every candidate model against (1) naive persistence (`y_t = y_{t-1}`), (2) seasonal naive (`y_t = y_{t-12}` for monthly bills), and (3) robust MAD / IQR / STL seasonal residual z-score anomaly detectors. Promote ML models ONLY if they beat seasonal baselines on rolling-origin MAE/sMAPE/Pinball loss across facilities.
- **Calibrated Uncertainty Intervals:** Use split conformal prediction or quantile regression evaluated strictly for empirical coverage (`80%` / `95%` prediction intervals) and interval sharpness — never arbitrary `±10%` bands.
- **Boundary Invariant:** Forecasted/anomalous signals are strictly advisory operational planning overlays and NEVER overwrite measured or deterministic ledger entries.

---

## 3. Phase 04D Design Brief — Source-Backed Factor Matching, Scope 3 Uncertainty & Constrained Decarbonization Optimization

### Scientific & Governance Design Rules
- **Candidate Factor Matching (Review-Only Suggestions):** Retrieve candidate factors solely from approved/cited registries (`EmissionFactor` + official sources) ranked by semantic + dimensional + geographic + vintage compatibility. A model may **suggest** candidate factor IDs with provenance citations; it may **NEVER** invent a factor, alter an approved factor, or bypass two-person approval (`MISSING_FACTOR` remains a hard blocker when no approved factor exists).
- **Scope 3 Uncertainty & Spend-to-Activity Hygiene:** Preserve explicit data-quality tiering (`supplier_specific > hybrid > average_data > spend_based`) with IPCC Approach 1 quadrature (`combine_scope123_uncertainty`), rejecting silent mixing of unverified spend-based estimates into assured totals.
- **Constrained Decarbonization Optimization:** Formulate abatement levers (solar PPA, boiler efficiency, fuel switching, VFD retrofits) as transparent deterministic MILP / linear marginal abatement cost curve (MACC) models with explicit user-editable cost, grid-factor, capex, and payback assumptions — explicitly labeled as scenario projections, never guaranteed financial or carbon-credit returns.

---

## 4. Recommended Next Owner Decisions

1. Confirm whether to proceed to **Phase 04B** (RAG + reranking + official corpus ingestion) after reviewing Phase 04A evidence.
2. Provide operator-licensed PDFs for the remaining `4/6` official standards in `inference/esg_rag/corpus/official/manifest.json` (plus Bangladesh grid factor primary sources & second approver).
3. Authorize collection/de-identification of consented real Bangladesh utility bills (`tests/fixtures/real_samples/`) to unlock real-world Document Intelligence evaluation and Tesseract `ben+eng` calibration.
4. Decide Render/hosting memory tier upgrade (`>= 1–2 GB RAM`) before enabling heavier multilingual rerankers or OCR workers in production.
