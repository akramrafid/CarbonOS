# Phase 04B — Acceptance Report (Gates A–K)

## 1. Gate-by-Gate Verification Matrix

| Gate | Requirement Summary | Status | Key Evidence Pointer |
| --- | --- | --- | --- |
| **Gate A** | Verified full baseline SHAs, prior CI, unchanged Phase 04A docs/accounting/auth, exact Phase 04A RAG reproduction | **PASS** | `01_BASELINE_AND_INTEGRATION_VERIFICATION.md`, `phase04a_reproduced_{demo,prod}_baseline.json` (`0.0000` delta) |
| **Gate B** | Primary literature review, model/license audit, zero unreviewed deps/vector stores, 12 strict Pydantic v2 contracts, threat model | **PASS** | `02_RAG_ARCHITECTURE_AND_THREAT_MODEL.md`, `03_RESEARCH_MODEL_AND_LICENSE_REVIEW.md`, `rag_contracts.py` |
| **Gate C** | Exact `6`-entry official manifest audit (`2/6` IPCC verified, `4/6` `AWAITING_OWNER_PDF`), strict namespace isolation, versioned idempotent ingestion + edge-case tests | **PASS (Partial Official `2/6`; Full Official `NOT_EVALUABLE`)** | `04_CORPUS_REGISTRY_AND_INGESTION.md`, `corpus_ingestion.py`, `tests/test_esg_rag_corpus_ingestion.py` (`7/7`) |
| **Gate D** | Independent frozen `val` (`82`) & held-out `test` (`82`) benchmark (`164` independent needs, `author_constructed_not_blind`, zero leakage, pinned SHA-256 hashes, single confirmatory test run) | **PASS** | `05_FROZEN_EVALUATION_PROTOCOL.md`, `rag_eval_dataset.py` |
| **Gate E** | Exact `B0` vs `R1` / ablations / `R2`, paired cluster bootstrap (`B=1000, seed=42`), single bounded `val` refinement, honest error analysis | **PASS (`R2` PROMOTED on `PARTIAL_OFFICIAL_IPCC_ONLY` & `demo`)** | `06_RETRIEVAL_BASELINE_AND_CANDIDATE_RESULTS.md`, `07_BILINGUAL_ERROR_ANALYSIS_AND_ABLATIONS.md` (`R2` held-out `nDCG@5 = 0.9407`, `+0.3048` vs `B0`, `EN-BN gap = 0.0000`) |
| **Gate F** | Bounded context assembly (`<=6` chunks, `<=8000` chars), refusal taxonomy, server-side citation/numeric validator, explicit extractive fallback labeling | **PASS (External LLM `NOT_EVALUABLE`)** | `08_CONTEXT_ENGINEERING_AND_CITATION_CONTRACT.md`, `context_assembler.py` |
| **Gate G** | Fixed 5-tool read-only allow-list, server-derived `Principal`, `<=3` calls / `<=2` iters, `0` DB writes, privacy-safe audit traces | **PASS** | `09_READ_ONLY_TOOL_ARCHITECTURE.md`, `copilot_tools.py` (`8/8` tools, `0` DB writes) |
| **Gate H** | Grounding, abstention, `28`-case adversarial/isolation suite + `3` negative controls caught | **SAFETY PASS / FALLBACK ABSTENTION GAP DISCLOSED** | `10_GROUNDING_AND_AGENT_EVALUATION.md`, `11_SECURITY_PRIVACY_AND_TENANT_ISOLATION.md` (`28/28` adv, `3/3` NC, `100%` citation validity & claim support; honest held-out abstention `0.7500` `< 0.90` & numeric `0.8537` preserved without test-set retuning) |
| **Gate I** | Integrated into existing Climate Copilot UI, EN/BN dark/light screenshots manually inspected, keyboard citation focus, `AbortController`, `0` axe violations | **PASS** | `12_COPILOT_INTEGRATION_AND_ACCESSIBILITY.md`, 4 screenshots under `screenshots/`, `36/36` CI axe audits (`0` violations) |
| **Gate J** | CPU latency, RSS, scale/concurrency benchmark, Render 512 MiB vs 2 GB RAM honesty, 36-run CI Lighthouse medians & ranges | **PASS (With Explicit Render RAM & `/platform/esg` Mobile TBT Notes)** | `13_LATENCY_MEMORY_COST_AND_PERFORMANCE.md`, `resource_concurrency_benchmark.json`, `phase03-qa` `49901402301` |
| **Gate K** | Full regression preserved independently, focused Conventional Commits, exact-SHA remote CI (`frontend-quality`, `esg-ci`, `phase03-qa`), zero secrets, `main` untouched | **PASS** | `14_FULL_REGRESSION_AND_REMOTE_CI.md` (`49901402139`, `49901402090`, `49901402301` all `completed / success` on `6c168191...`) |

---

## 2. Explicit Four-Axis Readiness Classification (Required by §12)

1. **Engineering:** **`PASS`**
   - Implementation, 16 new Python tests, 3 new JS tests, 3 new Chromium E2E runs, deterministic offline RAG CI smoke, 17 documentation reports, 7 sanitized JSON artifacts, 4 inspected UI screenshots, and all 3 exact-SHA GitHub Actions workflows (`frontend-quality`, `esg-ci`, `phase03-qa`) passed with zero regressions to accounting, authentication, authorization, or security invariants.
2. **Retrieval Readiness (Per Method & Corpus):**
   - `candidate_r2_cpu_bilingual_rerank` (`R2`) on **`PARTIAL_OFFICIAL_IPCC_ONLY` (`2/6`) & `demo`**: **`PROMOTED`** (`0.9407` held-out `nDCG@5`, `+0.3048` over `B0`, 95% CI `[+0.2193, +0.3939]`, `EN-BN MRR gap = +0.0000`, `p95 = 82.4 ms`, `+17.34 MiB` over `B0`). Note: minor historical 04A demo `EN MRR` (`0.9052` vs `0.9078` soft target, `-0.0026`) disclosed honestly in Doc 06.
   - `candidate_r1_sparse_only`: **`RETAINED AS LOW-RAM FALLBACK`** (`0.9149` held-out `nDCG@5`, `6.2 ms p95`, `88.5 MiB` total RSS with zero PyTorch).
   - `baseline_dense_e5` (`B0`): **`SUPERSEDED`** by `R2`.
   - **Full Official Regulatory Corpus (`6/6`):** **`NOT_EVALUABLE`** (`4/6` PDFs `AWAITING_OWNER_PDF`).
3. **Generation & Tool Readiness:**
   - **Read-Only Tool Safety & Structural Grounding:** **`PASS (ADVISORY / REVIEW-ONLY)`** (`8/8` tool accuracy, `0` DB writes, `28/28` adversarial security cases, `3/3` negative controls, `100%` citation validity, `100%` claim citation support).
   - **Deterministic Extractive Fallback Abstention & Numeric Table Fidelity:** **`PARTIAL / HUMAN REVIEW REQUIRED`** (held-out abstention `0.7500` `6/8` below `0.90` validation target; held-out numerical table consistency `0.8537` `35/41`).
   - **Live External LLM Generation:** **`NOT_EVALUABLE`** (disabled by default; `\$0.00` external API spend).
4. **Production Readiness:** **`BLOCKED`**
   - Remains explicitly `BLOCKED` until carried-forward owner/operator prerequisites (`B-01` through `B-10` in `16_PHASE_04C_HANDOFF.md`) are resolved. No commercial compliance, external audit assurance, or forecasting/optimization readiness is claimed.

---

## 3. Reproducible Verification Commands

```bash
# 1. Corpus, retrieval, grounding, and security unit tests (offline)
python -m unittest tests/test_esg_rag_corpus_ingestion.py tests/test_esg_rag_retrieval_eval.py tests/test_esg_copilot_tools_and_security.py -v

# 2. Reproduce Phase 04A baseline unchanged (requires cached intfloat/multilingual-e5-small)
PYTHONPATH=inference HF_HUB_OFFLINE=1 TRANSFORMERS_NO_TF=1 USE_TF=0 python -m esg_rag.eval --demo-corpus

# 3. Reproduce Phase 04B frozen retrieval evaluation (validation or single held-out test)
PYTHONPATH=inference HF_HUB_OFFLINE=1 TRANSFORMERS_NO_TF=1 USE_TF=0 python -m esg_rag.rag_eval_harness --split test

# 4. Reproduce Phase 04B grounding, tool, and 28-case adversarial evaluation
PYTHONPATH=inference HF_HUB_OFFLINE=1 TRANSFORMERS_NO_TF=1 USE_TF=0 python -m esg_rag.rag_grounding_eval --split test

# 5. Fast deterministic CI smoke (zero torch/network required)
PYTHONPATH=inference python -m esg_rag.rag_eval_harness --split val --hash-only --no-historical --methods diagnostic_hash_fallback candidate_r1_sparse_only candidate_r2_cpu_bilingual_rerank
PYTHONPATH=inference python -m esg_rag.rag_grounding_eval --split val --hash-only
```
