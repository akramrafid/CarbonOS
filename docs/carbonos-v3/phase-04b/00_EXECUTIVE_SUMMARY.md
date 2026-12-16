# Phase 04B — Executive Summary

**Phase:** CarbonOS 3.0 — Phase 04B: Evidence-Grounded Climate Copilot (Bilingual Hybrid RAG, Context Engineering, Read-Only Tools, and Rigorous Evaluation)  
**Branch:** `upgrade/carbonos-v3-phase-04b` (branched from verified `origin/main` integration SHA `a41e2546c0253c3c8918f0c73342ed8ea0da9282`; **`main` untouched**)  
**Final Code SHA:** `6c168191ad17c2eeb6e02619bc05fccb525995c5` (7 bisectable Conventional Commits; all 3 GitHub Actions workflows — `frontend-quality`, `esg-ci`, `phase03-qa` — `completed / success`)  
**Execution Boundary:** **STOP at Phase 04B acceptance gate.** No Phase 04C/04D work, no `main` merge, no force-push, and no production deployment executed.

---

## 1. Separated Gate Verdicts (No Collapsed Claims)

| Assessment Dimension | Classification | Concise Evidence Summary |
| --- | --- | --- |
| **Engineering** | **PASS** | All implementation, tests (`+16` ESG Python, `+3` JS, `+3` Chromium E2E), security controls, and exact-SHA CI (`frontend-quality` [`49901402139`](https://github.com/akramrafid/CarbonOS/actions/runs/49901402139), `esg-ci` [`49901402090`](https://github.com/akramrafid/CarbonOS/actions/runs/49901402090), `phase03-qa` [`49901402301`](https://github.com/akramrafid/CarbonOS/actions/runs/49901402301)) passed on `6c168191...` with zero regressions. |
| **Retrieval Readiness — `candidate_r2_cpu_bilingual_rerank` (`R2`) on `PARTIAL_OFFICIAL_IPCC_ONLY` (`2/6`) & `demo`** | **PROMOTED** | Single frozen held-out test (`n=74` independent needs, `author_constructed_not_blind`): **`nDCG@5 = 0.9407`** vs `B0 0.6359` (**`+0.3048`**, 95% cluster bootstrap CI `[+0.2193, +0.3939]`, `p = 0.000`), **`MRR = 0.9865`** (`EN = 0.9865`, `BN = 0.9865`, **`EN-BN gap = +0.0000`**), `Hit@5 = 1.0000`, warm `p95 = 82.4 ms <= 500 ms`, incremental RSS `+17.34 MiB <= 1024 MiB`. |
| **Retrieval Readiness — `candidate_r1_sparse_only` (Low-RAM Fallback)** | **RETAINED (LOW-RAM TIER)** | Held-out **`nDCG@5 = 0.9149`** (`+0.2790` vs `B0`, 95% CI `[+0.1973, +0.3650]`), `MRR = 0.9504`, `p95 = 6.2 ms`, **`88.5 MiB` total process RSS** with zero PyTorch footprint — suitable for 512 MiB container fallback when E5 (`~2.0 GiB` RSS) cannot fit. |
| **Retrieval Readiness — Full Official Regulatory Corpus (`6/6`)** | **`NOT_EVALUABLE`** | `4/6` primary standards remain `AWAITING_OWNER_PDF`: `Bangladesh_Updated_NDC_2021.pdf`, `ECR_2023_Gazette_Official.pdf`, `GHG_Protocol_Corporate_Standard.pdf`, `GHG_Protocol_Scope2_Guidance.pdf`. |
| **Generation & Tool Readiness — Deterministic Extractive Fallback & 5 Read-Only Tools** | **SAFETY PASS / ADVISORY ONLY** | Safety zero-tolerance passed: **`28/28` adversarial cases**, **`3/3` negative controls caught**, **`8/8` read-only tools (`0` DB writes)**, **`100%` citation validity (`0` fabricated IDs)**, **`100%` claim citation support (`351/351`)**. **Honest held-out negative finding:** unseen held-out abstention dropped to **`0.7500` (`6/8`, `< 0.90` validation target)** and table-row numerical consistency was **`0.8537` (`35/41`)** — preserved without retuning on `test`. |
| **Generation Readiness — Live External LLM Provider** | **`NOT_EVALUABLE`** | External LLM disabled by default (`\$0.00` external API spend); mock providers validate wiring/security only, never generation quality. |
| **Production Readiness** | **`BLOCKED`** | Blocked on carried-forward owner/operator prerequisites (4 missing official PDFs, external LLM terms/eval, held-out abstention hardening on a fresh split, real Bangladesh utility bills, grid factor sources + second approver, Render RAM tier recovery, live EO creds, WORM/malware/DB role hardening, physical Safari/screen-reader/RUM, branding/domain sign-off). |

---

## 2. Headline Numbers at a Glance

- **Reproduced Phase 04A Baseline (`eval.py` unchanged, real offline `intfloat/multilingual-e5-small`):** Exact match to 4 decimal places (`Hit@1 = 0.8305`, `Hit@3 = 0.8983`, `Hit@5 = 0.9322`, `MRR = 0.8701`, `EN = 0.9278`, `BN = 0.8103`, gap `+0.1175`; `5/5` refusals, `4/4` injection; prod `--prod` `0` queries `NOT_EVALUABLE`).
- **Frozen Phase 04B Benchmark (`carbonos.rag_benchmark/04b.1`, `author_constructed_not_blind`):** `164` independent information needs (`82` `val` + `82` held-out `test`, zero cluster/topic/question leakage) + `28` adversarial/isolation cases (`full_benchmark_sha256 = 70c498135145dd3ebb171cad30622fc4a7fe8bc60922472698233ed12c4304df`).
- **Primary Retrieval Lift (`test`, `n = 74` answerable):** `R2` lifted `nDCG@5` from `0.6359` (`B0`) -> **`0.9407`** (`+0.3048`), collapsed `EN - BN MRR gap` from `+0.2186` -> **`+0.0000`**, eliminated all `10` `B0` misses `@10` (`0` misses `@3`), and outperformed `R1` hybrid RRF by **`+0.1227` `nDCG@5`** (95% CI `[+0.0706, +0.1779]`).
- **Security & Isolation:** `28/28` adversarial cases + `3/3` negative controls + `8/8` read-only tool turns with `0` DB writes, `0` cross-tenant disclosures, `0` fabricated citations, `0` unauthorized tools, and `0` secrets found in code/artifacts.
- **Copilot UX & Accessibility:** Integrated into existing `/platform/esg?section=copilot` (lazy-loaded, `0 KB` initial bundle growth), `4` visually inspected EN/BN × Dark/Light real browser screenshots, **`36/36` `axe-core` audits with `0` violations**, `202` responsive screenshots with `0` overflow.
- **Cost & Hosting Finding:** `\$0.00` external API fees (note: zero API fees ≠ zero operating/compute cost). Full PyTorch + E5 RSS (`~2.0 GiB` on Windows CPU) exceeds Render Free 512 MiB, while the no-PyTorch sparse-only fallback operates at **`88.5–92.3 MiB` RSS** (`1.3–5.3 ms` retrieval `p95`).

---

## 3. Deliverable Index (`docs/carbonos-v3/phase-04b/`)

- `00_EXECUTIVE_SUMMARY.md` — Executive summary and separated readiness verdicts (this report)
- `01_BASELINE_AND_INTEGRATION_VERIFICATION.md` — Gate A SHAs, prior CI verification, baseline reproduction
- `02_RAG_ARCHITECTURE_AND_THREAT_MODEL.md` — Gate B architecture, 12 Pydantic v2 contracts, 11-threat model
- `03_RESEARCH_MODEL_AND_LICENSE_REVIEW.md` — Literature synthesis, model cards, license & cross-encoder rejections
- `04_CORPUS_REGISTRY_AND_INGESTION.md` — Gate C exact `6`-entry official manifest audit, versioned ingestion, `7` tests
- `05_FROZEN_EVALUATION_PROTOCOL.md` — Gate D split hashes, zero-leakage proof, graded rubric, predeclared gates
- `06_RETRIEVAL_BASELINE_AND_CANDIDATE_RESULTS.md` — Gate E `B0` / `R1` / `R2` results, bootstrap CIs, promotion decisions
- `07_BILINGUAL_ERROR_ANALYSIS_AND_ABLATIONS.md` — Sparse/dense/RRF/rerank ablations, single `val` refinement, failure taxonomy
- `08_CONTEXT_ENGINEERING_AND_CITATION_CONTRACT.md` — Gate F context budgets, refusal taxonomy, citation validator
- `09_READ_ONLY_TOOL_ARCHITECTURE.md` — Gate G fixed 5-tool allow-list, bounded orchestration, `8/8` tool eval
- `10_GROUNDING_AND_AGENT_EVALUATION.md` — Gate H grounding metrics & honest held-out abstention (`0.75`) / numeric (`0.8537`) analysis
- `11_SECURITY_PRIVACY_AND_TENANT_ISOLATION.md` — 5-layer defense-in-depth, `28/28` adversarial cases, `3/3` negative controls
- `12_COPILOT_INTEGRATION_AND_ACCESSIBILITY.md` — Gate I UI integration, 4 EN/BN dark/light screenshots, `axe-core` audit
- `13_LATENCY_MEMORY_COST_AND_PERFORMANCE.md` — Gate J CPU latency, RAM/RSS, scale/concurrency benchmark, 36-run CI Lighthouse
- `14_FULL_REGRESSION_AND_REMOTE_CI.md` — Gate K exact-SHA remote CI runs, independent per-suite counts, skip inventory
- `15_PHASE_04B_ACCEPTANCE_REPORT.md` — Gate-by-gate checklist, frozen criteria sign-off, explicit classifications
- `16_PHASE_04C_HANDOFF.md` — Carried-forward blockers register (`B-01`–`B-10`) and Phase 04C scoping boundaries
- `artifacts/` — 7 sanitized JSON evidence artifacts (zero verbatim copyrighted PDF dumps, zero secrets/PII)
- `screenshots/` — 4 full-page Chromium Copilot screenshots (`copilot-{en,bn}-{dark,light}.png`)
