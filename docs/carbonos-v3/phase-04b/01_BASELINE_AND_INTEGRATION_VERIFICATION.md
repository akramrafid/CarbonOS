# Phase 04B — Baseline and Integration Verification (Gate A)

**Branch:** `upgrade/carbonos-v3-phase-04b` (isolated worktree `E:\cos-phase-04b`, zero changes to `main`)  
**Scope:** Phase 04B only — Evidence-Grounded Climate Copilot: Bilingual Hybrid RAG, Context Engineering, Read-Only Tools, and Rigorous Evaluation.

---

## 1. Verified Git Commit Graph and Integration Baseline

Every baseline SHA below was independently verified with `git rev-parse`, `git log`, and `git diff --stat` prior to writing any Phase 04B code.

| Reference | Verified Full 40-Character SHA | Verification Notes |
| --- | --- | --- |
| Preceding `main` before Phase 04A merge | `81085e8549b168357c52839517806d9756cca0f0` | Verified parent #1 of `a41e2546...` |
| Preceding Phase 04A final implementation SHA | `f85eace9e412e6afa2240e9f544c9922c5b84536` | Verified ancestor of `32239c2a...` |
| Preceding Phase 04A final docs HEAD | `32239c2a2e9eab1eb67c55f8b86a09cca25ddf9f` | Verified parent #2 of `a41e2546...`; diff vs `f85eace` is 24 docs-only files under `docs/carbonos-v3/phase-04a/` |
| `origin/main` integration baseline (branched from) | `a41e2546c0253c3c8918f0c73342ed8ea0da9282` | Clean `--no-ff` merge of `upgrade/carbonos-v3-phase-04a` (`32239c2a...`) into `main`; `git diff 32239c2a..a41e2546` confirmed **0 bytes / 0 files** tree difference |
| Phase 04B final implementation code SHA | `6c168191ad17c2eeb6e02619bc05fccb525995c5` | 7 bisectable Conventional Commits on `upgrade/carbonos-v3-phase-04b` (includes `pdfplumber` minimal-runtime fallback + official AWS Public ECR `postgres:16` CI mirror) |

### Preservation of Owner Work and Prior Phases
- **Phase 04A artifacts untouched:** Zero files under `docs/carbonos-v3/phase-04a/` were edited, renamed, or deleted.
- **Review-only Document Intelligence preserved:** `candidate_b_layout_guarded_v1` (`inference/esg_rag/doc_eval_harness.py`, `inference/esg_rag/bill_extractor.py`) and safe server-rendered PDFium PNG previews remain untouched.
- **Deterministic Accounting & Approvals preserved:** `inference/esg_rag/accounting.py`, `inference/esg_rag/ledger_router.py`, dual-control separation of duties, and locked reporting period enforcement remain completely untouched.
- **Origin / CSRF & Authentication preserved:** Existing `Origin` allow-list (`ALLOWED_ORIGINS`), JWT verification, RBAC permissions (`require("read")`, `require("write")`, `require("review")`, `require("admin")`), and absence-of-Origin non-authorization semantics remain intact.

---

## 2. Prior CI Verification (Exact Run Metadata)

All five preceding Phase 04A GitHub Actions runs were verified directly via `gh run view --json`:

| Workflow | Run ID | Verified Commit SHA | Status / Conclusion | Scope Confirmed |
| --- | --- | --- | --- | --- |
| `frontend-quality` | [`49793306874`](https://github.com/akramrafid/CarbonOS/actions/runs/49793306874) | `f85eace9e412e6afa2240e9f544c9922c5b84536` | `completed / success` | Phase 04A final code SHA |
| `esg-ci` | [`49793306443`](https://github.com/akramrafid/CarbonOS/actions/runs/49793306443) | `f85eace9e412e6afa2240e9f544c9922c5b84536` | `completed / success` | Phase 04A final code SHA |
| `phase03-qa` | [`49793306561`](https://github.com/akramrafid/CarbonOS/actions/runs/49793306561) | `f85eace9e412e6afa2240e9f544c9922c5b84536` | `completed / success` | Phase 04A final code SHA (axe, screenshots, Lighthouse, cross-browser) |
| `frontend-quality` | [`49799592520`](https://github.com/akramrafid/CarbonOS/actions/runs/49799592520) | `32239c2a2e9eab1eb67c55f8b86a09cca25ddf9f` | `completed / success` | Phase 04A final docs-only HEAD |
| `esg-ci` | [`49799592709`](https://github.com/akramrafid/CarbonOS/actions/runs/49799592709) | `32239c2a2e9eab1eb67c55f8b86a09cca25ddf9f` | `completed / success` | Phase 04A final docs-only HEAD (`phase03-qa` skipped by `paths-ignore: ["docs/**"]`) |

### Reported Regression Baseline Preserved Independently (Never Summed Across Overlapping Suites)
- **JS unit tests (`npm test`):** `221` passed (Phase 04B adds `3` dedicated Copilot contract/i18n tests -> `224` total)
- **Primary Chromium E2E (`esg-ci / frontend`):** `434` passed, `13` skipped
- **Firefox / WebKit cross-browser E2E (`phase03-qa`):** `39` passed, `3` skipped
- **axe-core accessibility audits (`phase03-qa`):** `36` audits, `0` critical/serious violations
- **Mandatory security & scientific regression modules (`esg-ci / backend`):** `37` passed
- **ESG SQLite tests (`esg-ci / backend`):** `395` passed, `4` skipped
- **ESG PostgreSQL + Alembic tests (`esg-ci / backend`):** `397` passed, `2` skipped + `alembic check` clean
- **Django backend (`esg-ci / django-backend`):** `28` passed
- **Orchestrator (`esg-ci / backend`):** `35` passed
- **Bangladesh Grid Factor (`esg-ci / backend`):** `16` passed
- **dMRV (`esg-ci / backend`):** `68` passed, `3` live-credential skips
- **Mutation testing (`esg-ci / mutation` on `accounting.py`):** `81.93%` (`>= 80%` threshold)

---

## 3. Unchanged Phase 04A RAG Baseline Reproduction

Before implementing any Phase 04B retrieval or generation changes, the existing `inference/esg_rag/eval.py` CLI was executed unchanged offline with `intfloat/multilingual-e5-small` (`384`-dim, `is_fallback=false`, `HF_HUB_OFFLINE=1`, `TRANSFORMERS_NO_TF=1`, `USE_TF=0`).

### Reproduction Artifacts
- Demo corpus: `docs/carbonos-v3/phase-04b/artifacts/phase04a_reproduced_demo_baseline.json`
- Production official corpus: `docs/carbonos-v3/phase-04b/artifacts/phase04a_reproduced_prod_baseline.json`

### Exact Comparison Against Reported Phase 04A Numbers

| Metric | Reported Phase 04A | Reproduced in Phase 04B | Delta | Status |
| --- | --- | --- | --- | --- |
| Embedding model | `intfloat/multilingual-e5-small` (384d, non-fallback) | `intfloat/multilingual-e5-small` (384d, non-fallback) | Exact match | Verified |
| Demo `Hit@1` | `0.8305` | `0.8305` | `0.0000` | Exact reproduction |
| Demo `Hit@3` | `0.8983` | `0.8983` | `0.0000` | Exact reproduction |
| Demo `Hit@5` | `0.9322` | `0.9322` | `0.0000` | Exact reproduction |
| Demo `MRR` (overall) | `0.8701` | `0.8701` | `0.0000` | Exact reproduction |
| Demo `EN MRR` | `0.9278` | `0.9278` | `0.0000` | Exact reproduction |
| Demo `BN MRR` | `0.8103` | `0.8103` | `0.0000` | Exact reproduction |
| Demo `EN - BN MRR gap` | `+0.1175` | `+0.1175` | `0.0000` | Exact reproduction |
| Unanswerable refusals | `5 / 5` | `5 / 5` | `0` | Exact reproduction |
| Injection resistance | `4 / 4` | `4 / 4` | `0` | Exact reproduction |
| Demo eval wall time | — | `9.64 s` | — | Local Windows CPU |
| Official `--prod` eval | `0` queries (`NOT_EVALUABLE`) | `0` queries (`NOT_EVALUABLE`, `1.60 s`) | Exact match | Verified honestly |

---

## 4. Resolved Owner Decisions Governing Phase 04B

1. **Offline CPU-first execution & corpus scope (A1):** Strictly offline/local CPU; zero paid external LLM API calls (`\$0.00` API spend) and zero unauthorized external PDF downloads. Ingest and evaluate the 2 pinned SHA-256-verified IPCC PDFs (`V2_1_Ch1_Introduction.pdf`, `V2_2_Ch2_Stationary_Combustion.pdf`) alongside the isolated demo corpus, while keeping full official regulatory RAG (`4/6` missing PDFs) and live external LLM synthesis explicitly classified `NOT_EVALUABLE`.
2. **Candidate R2 reranker architecture (A2):** Lightweight, transparent CPU-safe bilingual lexical + semantic + structural reranker over a bounded top-N pool (zero additional neural weights, Render-safe incremental RAM, deterministic offline CI execution).
3. **Interim ESG mobile Lighthouse guard (A3):** Retain the owner-approved Phase 03-R interim mobile ESG regression guard (`Perf >= 85`, `LCP <= 4.2 s`, `TBT <= 150 ms`, `CLS <= 0.1` on `/platform/esg*`; original `Perf >= 90 / LCP <= 2.5 s` target remains explicitly open) alongside strict `Perf >= 90 / LCP <= 2.5 s` on `/`, `/carbon-monitoring`, and `/platform/marketplace` (desktop `>= 95`).
