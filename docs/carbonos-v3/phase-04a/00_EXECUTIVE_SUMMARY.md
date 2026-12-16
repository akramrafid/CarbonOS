# 00 — CarbonOS 3.0 Phase 04A Executive Summary

**Phase:** CarbonOS 3.0 — Phase 04A: Scientific AI/ML Foundation, Evaluation Infrastructure and Evidence-Grounded Document Intelligence
**Branch:** `upgrade/carbonos-v3-phase-04a` (isolated worktree `E:\cos-phase-04a`; `main` untouched; zero deployments)
**Baseline:** `origin/main` `81085e8549b168357c52839517806d9756cca0f0` (0-byte tree diff vs Phase 03-R final HEAD `1b7de8065cea50fbe4419e432ad83cd8e63c47a1`, final code SHA `c366d2addf5a1d4a2c108d43ce8b9855c76ead9d`)
**Phase 04A Final Code SHA:** `f85eace9e412e6afa2240e9f544c9922c5b84536` (all 3 remote CI workflows `frontend-quality`, `esg-ci`, `phase03-qa` completed `success`)

---

## 1. Separated Acceptance Verdict (Engineering vs Model Readiness vs Production Readiness)

| Dimension | Verdict | Exact Grounding |
| --- | --- | --- |
| **Engineering Acceptance (Phase 04A)** | **PASS** | Verified Phase 03-R ancestry & CI runs; fixed Gate A `Origin` allow-list gap on CORS-simple `POST /api/esg/demo/session`; built reproducible offline evaluation harness (`doc_eval_harness.py`) & strict typed Pydantic v2 contracts (`extra="forbid"`, `human_verification_status="unverified"`); executed bounded pre-registered experiments on disjoint `val` / `test` splits + `repo_fixtures`; integrated lazy-loaded review-only Evidence Vault suggestions (`ExtractionSuggestionsPanel.jsx`) preserving PNG preview isolation & Gate H performance; passed **100% of required remote CI jobs** on exact final code SHA `f85eace9e412e6afa2240e9f544c9922c5b84536` (`81.93%` mutation, `434` Chromium E2E, `39` Firefox/WebKit E2E, `36` axe audits `0` violations, `36` Lighthouse runs `0` errors). |
| **Model Readiness — Controlled Synthetic Challenge (`carbonos-doc-intel-synth-bd-v1`)** | **PROMOTED AS DEFAULT (`candidate_b_layout_guarded_v1`)** | Passed `7/7` pre-registered promotion rules on `val` (`dF1 = +0.2033`, 95% CI `[+0.1221, +0.3049]`; `FPR_neg = 0.0000`) and generalized unchanged to disjoint held-out `test` (`F1 = 1.0000`, `dF1 = +0.2892` `[+0.2068, +0.3891]`, `FPR_neg = 0.0000`, `DocCrit = 1.0000`, `mean_iou = 0.9441`, `45/45` clean docs deterministic accounting exact match). Negative control `candidate_a_token_norm_v1` failed and was rejected (`FPR_neg` doubled to `1.0000`). |
| **Model Readiness — Real-World Utility Bills** | **`NOT_EVALUABLE`** | `real_consented_samples_count = 0` in `tests/fixtures/real_samples/`. Synthetic performance verifies deterministic software behavior only and MUST NOT be cited as real-world production utility-bill accuracy. |
| **Model Readiness — Production Official-Corpus RAG** | **`NOT_EVALUABLE`** | Only `2/6` official regulatory PDFs (`V2_1_Ch1_Introduction.pdf`, `V2_2_Ch2_Stationary_Combustion.pdf`) are SHA-256 verified on disk; `4/6` remain `AWAITING_OWNER_PDF`. Demo-corpus RAG (`Hit@5 = 0.9322`, `MRR = 0.8701`, `MRR_bn = 0.8103`) is reported strictly separately as `EVALUATED_DEMO_ONLY`. |
| **Production Deployment Readiness** | **BLOCKED (Unchanged External/Owner Gates)** | Hosted Render backend OOM/tier recovery, `4/6` operator-licensed regulatory PDFs, approved Bangladesh grid factor primary sources & second approver, live Copernicus/GEE credentials, WORM storage, malware scanning, DB role separation, real Safari & screen-reader walkthroughs, real-user field telemetry, and unresolved owner branding/domain/contact decisions remain explicitly open. |

---

## 2. Key Phase 04A Deliverables Index (`docs/carbonos-v3/phase-04a/`)

1. `00_EXECUTIVE_SUMMARY.md` — Executive summary & separated verdicts
2. `01_BASELINE_AND_INTEGRATION_VERIFICATION.md` — Gate A ancestry, CI audit, security fixes & owner approvals
3. `02_AI_CAPABILITY_INVENTORY_AND_THREAT_MODEL.md` — Gate B code/route inventory & threat model
4. `03_RESEARCH_MODEL_AND_LICENSE_REVIEW.md` — Gate C candidate models, licensing, compute/cost review
5. `04_DATASET_AND_CORPUS_REGISTRY.md` — Gate C dataset manifest, anti-leakage splits & official PDF SHA-256 audit
6. `05_EVALUATION_PROTOCOL_AND_FROZEN_SPLITS.md` — Gate D metric definitions, tolerances, denominators & promotion rules
7. `06_BASELINE_AND_CANDIDATE_RESULTS.md` — Gate E validation, frozen held-out test, repo fixtures & paired bootstrap CIs
8. `07_ERROR_ANALYSIS_AND_CALIBRATION.md` — Gate E negative findings (`candidate_a` rejection & initial `candidate_b` IoU rejection), error taxonomy & calibration policy
9. `08_DOCUMENT_INTELLIGENCE_ARCHITECTURE.md` — Layered offline-first contracts, adapters & tenant-scoped cache
10. `09_EVIDENCE_VAULT_INTEGRATION_AND_REVIEW.md` — Gate F Evidence Vault integration, lazy loading & EN/BN dark/light screenshots
11. `10_SECURITY_PRIVACY_AND_SCIENTIFIC_INTEGRITY.md` — Threat mitigations, RBAC/tenant/immutability tests & deterministic accounting evidence
12. `11_LATENCY_COST_AND_RESOURCE_REPORT.md` — CPU latency/memory/cost metrics + Gate H CI & local Lighthouse comparison
13. `12_RAG_BASELINE_AND_CORPUS_LIMITATIONS.md` — Gate G reproduced `esg_rag.eval` demo vs official baseline & Phase 04B contract
14. `13_FULL_REGRESSION_AND_REMOTE_CI.md` — Gate I exact-SHA remote CI runs, job IDs, test counts & skip inventory
15. `14_PHASE_04A_ACCEPTANCE_REPORT.md` — Formal Gate A–I acceptance table & production blockers register
16. `15_PHASE_04B_HANDOFF.md` — Scoped planning briefs for Phases 04B, 04C, and 04D (handoff plans only)
- Machine-readable artifacts: `artifacts/eval_doc_val.json`, `artifacts/eval_doc_test.json`, `artifacts/eval_doc_repo_fixtures.json`, `artifacts/rag_eval_baseline_contract.json`
- Real UI screenshots: `screenshots/evidence-suggestions-{en,bn}-{dark,light}.png`
