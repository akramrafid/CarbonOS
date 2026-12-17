# Phase 04B — Phase 04C Handoff and Carried-Forward Blockers Register

**STOP BOUNDARY ENFORCED:** Phase 04B ends at its acceptance gate. Phase 04C has NOT been started, `main` has NOT been modified or merged, and nothing has been deployed.

---

## 1. What Phase 04B Hands Off (Ready & Verified on `upgrade/carbonos-v3-phase-04b`)

1. **Versioned Corpus Registry & Ingestion (`inference/esg_rag/corpus_ingestion.py`, `rag_contracts.py`):**
   - Strict namespace separation (`official`, `tenant_private`, `demo`, `experimental`), verified SHA-256 ingestion for `2/6` official IPCC 2006 PDFs (`223` chunks, `79` tables) + `5` isolated demo files (`20` chunks), exact `(char_start, char_end)` verbatim preservation, IPCC space-grouped integer & Bangla digit normalization in `search_text`, idempotent re-ingestion, supersession, revocation, and fail-closed error handling.
2. **Promoted Bilingual Hybrid Retriever + CPU-Safe Reranker (`inference/esg_rag/bilingual_retrieval.py`):**
   - `candidate_r2_cpu_bilingual_rerank` promoted on `PARTIAL_OFFICIAL_IPCC_ONLY` and `demo` (`0.9407` held-out `nDCG@5`, `+0.3048` over `B0`, 95% CI `[+0.2193, +0.3939]`, `MRR = 0.9865`, **`EN-BN MRR gap = +0.0000`**, warm `p95 = 82.4 ms`, `+17.34 MiB` incremental RSS over `B0`).
   - `candidate_r1_sparse_only` retained as a documented low-RAM fallback (`0.9149` held-out `nDCG@5`, `p95 = 6.2 ms`, `88.5 MiB` total RSS with zero PyTorch footprint).
3. **Read-Only Copilot Tools, Context Engineering, & UI (`context_assembler.py`, `copilot_tools.py`, `EvidenceAssistantPanel.jsx`, `EvidenceAnswer.jsx`):**
   - Fixed 5-tool read-only allow-list (`8/8` tool accuracy, `0` DB writes), deterministic pre-retrieval policy guards, server-side citation resolution (`100%` citation validity, `0` fabricated IDs), `28/28` adversarial security cases + `3/3` negative controls caught, full EN/BN light/dark accessible UI (`0` axe violations).
4. **Frozen Evaluation Harness (`rag_eval_dataset.py`, `rag_eval_harness.py`, `rag_grounding_eval.py`):**
   - `164` independent needs (`82` val / `82` test, `author_constructed_not_blind`) + `28` adversarial cases, pinned SHA-256 split hashes, paired cluster bootstrap (`B=1000, seed=42`), deterministic CI smoke wired into `esg-ci.yml`.

---

## 2. Carried-Forward Unresolved Blockers Register (Production Readiness: `BLOCKED`)

Every prerequisite below remains **OPEN / BLOCKING** for production release or commercial compliance claims:

| ID | Blocker | Origin Phase | Required Owner / Operator Action |
| --- | --- | --- | --- |
| **B-01** | **4/6 Missing Official Regulatory PDFs** (`Bangladesh_Updated_NDC_2021.pdf`, `ECR_2023_Gazette_Official.pdf`, `GHG_Protocol_Corporate_Standard.pdf`, `GHG_Protocol_Scope2_Guidance.pdf`) | Phase 04A / 04B | Supply owner-authorized verbatim PDFs (respecting WRI/WBCSD copyright — private bucket/volume, not public git), record SHA-256 hashes in `manifest.json`, and run fresh independent official-corpus evaluation. |
| **B-02** | **External LLM Provider Authorization & Evaluation** | Phase 04B | Approve provider processing terms, privacy boundary, and API budget; then evaluate live LLM synthesis separately from deterministic extractive fallback (currently `NOT_EVALUABLE`). |
| **B-03** | **Held-Out Abstention & Table-Row Extraction Gaps (Fallback Mode)** | Phase 04B | Held-out abstention was `0.7500` (`6/8`, `< 0.90` target) due to generic climate keyword overlap (`aviation`, `emission`/`limit`), and numerical table-row consistency was `0.8537` (`35/41`). Add proper-noun/entity anchoring + structured table-row cell extraction on a **fresh** confirmatory split (current `test` split is now consumed). |
| **B-04** | **Independent Human-Reviewed / Blind Benchmark Adjudication** | Phase 04A / 04B | Current Phase 04B RAG benchmark is `author_constructed_not_blind`, and Phase 04A real utility bill extraction lacks owner-supplied real Bangladesh utility bills (DESCO, DPDC, Titas, BPDB, BREB). |
| **B-05** | **Bangladesh National Grid Emission Factor Sources & Second Approver** | Phase 01B / 04A | Supply official BPDB/SREDA/DoE primary generation-mix documents and execute independent dual-control approval by a second named approver. |
| **B-06** | **Render Hosting / RAM Recovery (`carbonos-inference`)** | Phase 03 / 04A / 04B | PyTorch + `multilingual-e5-small` requires `~2.0 GiB` RSS on Windows CPU (exceeds Render Free 512 MiB). Either upgrade inference hosting to `>= 2–4 GiB` RAM OR explicitly deploy the `candidate_r1_sparse_only` no-PyTorch profile (`~90–115 MiB` RSS) with full transparency. |
| **B-07** | **Live EO / Satellite Credentials & Validation** | Phase 04A | Supply production Copernicus CDSE / NASA Earthdata credentials and perform real field-plot dMRV calibration/validation. |
| **B-08** | **Security Infrastructure Hardening** | Phase 03 / 04A | Implement WORM immutable audit log storage, uploaded-file malware scanning (ClamAV/service), and least-privilege PostgreSQL DB role separation (read-only DB role for Copilot endpoints). |
| **B-09** | **Manual QA & Field Performance Gaps** | Phase 03 / 04B | Conduct physical macOS/iOS Safari testing (WebKit ≠ Safari), manual NVDA/VoiceOver screen-reader verification, Real User Monitoring (RUM) field Core Web Vitals, and close the open ESG mobile Lighthouse target (`Perf >= 90 / LCP <= 2.5 s`, currently governed by interim `>= 85 / <= 4.2 s`). |
| **B-10** | **Branding / Domain & Legal Governance** | Phase 02 / 03 | Finalize CarbonZero vs. CarbonOS domain/branding alignment and formal terms/privacy sign-off prior to external customer onboarding. |

---

## 3. Recommended Phase 04C Scope (Forecasting, Decarbonization Planning, or Corpus Closure)

> **Crucial Methodological Boundary:** Phase 04B RAG evaluation validates **retrieval, citation grounding, abstention, and read-only tool safety ONLY**. It provides **zero** validation for time-series emissions forecasting, abatement-cost optimization, marginal abatement cost curves (MACC), or scenario simulation.

**Recommended Sequencing Before/Into Phase 04C:**
1. **Owner Decision First:** Close **B-01** (4 official PDFs), **B-06** (inference tier: `>= 2 GiB` container vs `R1-sparse-only` low-RAM mode), and **B-02** (whether to authorize a live LLM provider or stay extractive-first).
2. **If proceeding to Phase 04C (Decarbonization / Scenario / Forecasting Intelligence):**
   - Establish a fresh, leak-free temporal backtesting protocol (walk-forward splits, naive seasonal/persistence baselines, uncertainty intervals, and deterministic accounting conservation invariants) rather than reusing RAG benchmarks.
   - Maintain the exact same strict read-only advisory boundary: forecasts and abatement scenarios are `MODEL_ESTIMATE` / `PLANNING_ONLY` and never mutate authoritative GHG ledgers or claim third-party verification.
   - Address **B-03** in a small scoped hygiene task (proper-noun abstention guard + table-row span extractor) evaluated on a brand-new unseen confirmatory split.
