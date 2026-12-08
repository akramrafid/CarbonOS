# 04 — Security, Provenance & Scientific Integrity Regression

**Scope:** Re-verification of all Phase 01B security, data provenance, scientific integrity, database ownership, and AI/RAG copilot boundaries after Phase 01B-R recovery fixes (`69e8927`, `28c837a`, `df9ebb6`).

---

## 1. Ten-Point Boundary Verification Matrix

| # | Requirement | Status | Automated & Architectural Evidence |
|---:|---|:---:|---|
| 1 | **5-dimension provenance contract intact** | **PASS** | `tests/js/provenanceContract.test.mjs` (`5/5` pass) + `tests/test_provenance_contract.py` (`4/4` pass). Live badges require `live_observed` + `connected` + `fresh`; synthetic/demo states cannot claim external verification. |
| 2 | **Unauthenticated demo mode never silently masquerades as production** | **PASS** | `tests/js/esgAuth.test.mjs` (`124/124` JS suite), `tests/e2e/esg-authenticity.spec.ts` (`DEMO DASHBOARD` & `DEMO SAMPLE — NOT CUSTOMER DATA` verified across all 3 viewports), `tests/e2e/esg-journey.spec.ts` (`signed-out visitor sees no workspace data`). |
| 3 | **Synthetic / demo / benchmark data never leaks into production states** | **PASS** | `tests/test_scientific_integrity.py` + `tests/test_esg_gas_e2e.py::test_test_factor_refused_for_non_demo_tenant` + `tests/js/provenanceContract.test.mjs`. |
| 4 | **Fail-closed auth & RBAC on ESG / bill / factor / period / disclosure / export endpoints** | **PASS** | `tests/test_phase01b_security_rbac.py` + `tests/test_esg_security.py` + `tests/test_esg_hardening.py` (`44/44` targeted suite in `logs/security-provenance-regression.log`) + live `GET /api/esg/organizations` returned `401` against PostgreSQL-backed `esg_app:app`. |
| 5 | **Tenant isolation on evidence downloads & uploads** | **PASS** | `tests/test_esg_bill_value_constraints.py::test_cross_tenant_bill_value_isolation_enforced_by_composite_fk`, `tests/test_esg_bill_gaps.py::test_tenant_isolation_on_gaps_and_values`, `tests/test_phase01b_security_rbac.py` (magic-byte `415` enforcement + cross-tenant `404`). |
| 6 | **Locked & restated period immutability** | **PASS** | `tests/test_phase01b_security_rbac.py` (`DELETE /bills/{id}/document` blocked with `409` on locked/posted periods) + `tests/test_esg_period_restatement.py` + `tests/e2e/esg-journey.spec.ts` (reproducible byte-identical CSV export from locked snapshot). |
| 7 | **ESG copilot read-only architectural boundary (not regex-only)** | **PASS** | See Section 2 below (`tests/test_esg_prompt_injection.py` + `tests/test_esg_hardening.py` + direct code audit of `generator.py` and `router.py`). |
| 8 | **No randomized fire alerts** | **PASS** | `tests/test_scientific_integrity.py` confirms `random_trigger_fire_alert` remains absent and `evaluate_fire_risk_signal` is purely deterministic. |
| 9 | **Synthetic ML/biomass models labelled non-assurance** | **PASS** | `tests/test_scientific_integrity.py` + `tests/test_dmrv_v2.py` (`16 passed, 1 skipped` in `logs/pytorch-dmrv.log`) confirm `origin: "synthetic"`, `vvb_eligible: false`, and `gated_insufficient_real_data`. |
| 10 | **Database ownership checks active (`farmers_ai.E001` & SQLAlchemy ownership guard)** | **PASS** | `backend/manage.py check` (`System check identified no issues (0 silenced)`), `backend/manage.py test farmers_ai national_registry_bridge` (`28/28` in `logs/django-tests.log`), and `tests/test_db_ownership_enforcement.py` (`4/4` pass). |

---

## 2. Architectural Audit of ESG Copilot Read-Only Enforcement

A direct code audit of `inference/esg_rag/router.py` (`POST /api/esg/query`, lines 172–217) and `inference/esg_rag/generator.py` (lines 1–281) confirms that read-only execution is enforced by **application architecture and endpoint permissions**, not merely by regex string matching:

1. **Zero Write Capability in `generator.py`:** `generator.py` imports no SQLAlchemy session, no database models, and no ledger/bill/factor mutation services. Its Gemini HTTP payload (`lines 166–177`) contains only `systemInstruction`, `contents`, and `generationConfig` — **no `tools` or `function_declarations`** are exposed to the LLM.
2. **Read-Only Route Permission & Tenant Filtering:** `POST /api/esg/query` requires `Depends(limited("ai", "read"))`, validates every requested `document_ids` entry against `_visible_documents(principal)` (returning `404` on cross-tenant IDs), and never mutates any accounting, factor, period, or bill table. The only write performed is appending an audit row to `ESGQueryLog` with `verified_by_audit=False`.
3. **Defense-in-Depth Guardrails:** Regex filters (`_DIRECT_INJECTION_PATTERNS`, `_CHUNK_INJECTION_LINE_RE`, `_SECRET_LEAK_RE`, `_FALSE_ASSURANCE_OUTPUT_RE`) and XML `<untrusted_document_chunk>` delimiter escaping operate strictly as secondary defense-in-depth over the architectural read-only boundary.

---

## 3. Honest Official Regulatory Corpus & Upload Storage Status

### Official Regulatory Corpus (`inference/esg_rag/corpus/official/`)

- Present files verified on disk: **2** official primary PDFs only (`V2_1_Ch1_Introduction.pdf` and `V2_2_Ch2_Stationary_Combustion.pdf` from IPCC 2006) plus `manifest.json`.
- Remaining corpus documents under `inference/esg_rag/corpus/` are summary `.md` reference files (`bangladesh_climate_regulatory.md`, `bd_grid_methodology.md`, `ghg_protocol_standards.md`, `ipcc_2006_combustion_and_ar6_gwp.md`, `dexterity_textiles_demo.md`).
- **Classification:** Full primary official regulatory corpus retrieval (verbatim Bangladesh DoE ECR 2023 gazettes, BPDB annual reports, licensed GHG Protocol standards) remains **`NOT EVALUABLE`** until operator-licensed primary PDFs are ingested.

### Upload Storage Production Readiness (`inference/esg_rag/document_store.py`, `ingest.py`)

- **Implemented & Verified:** Path-traversal-safe SHA-256 content-addressed paths (`_storage_path`), magic-byte content validation (`415`), per-tenant AES-GCM encryption at rest with tenant/document AAD binding when `ESG_STORAGE_ENCRYPTION_KEY` is configured (`document_store.py:32,96`), and locked-period deletion protection (`409`).
- **Production Gaps Remaining (Ops Prerequisite):** No ClamAV/malware scanning pipeline and no immutable S3 Object Lock (WORM) backing store are provisioned yet; local filesystem storage is suitable for local/staging verification only, not regulated production customer document retention.

---

## 4. Backend Recovery Readiness (Local vs. Staging vs. Production)

- **Local / Deployable Backend (`esg_app:app` + PostgreSQL 16.14):** **PASS** (`logs/local-backend-recovery.log`). Verified cold startup with Alembic `0001` → `0014`, `GET /healthz` (`200`, `X-Request-Id`), `GET /readyz` (`200`, `checks: {database: "ok", storage: "ok"}`), fail-closed unauthenticated `GET /api/esg/organizations` (`401`), explicit `POST /api/esg/demo/session` (`200`, isolated tenant), and authenticated `GET /api/esg/me` & `/api/esg/organizations` (`200`).
- **Production Hosted Inference (`https://carbonos-inference.onrender.com`):** **`PRODUCTION RECOVERY BLOCKED — OWNER AUTHORIZATION REQUIRED`**. Operator Render credentials, managed PostgreSQL provisioning, OIDC JWKS configuration, and Vercel env synchronization remain outside repository authority and were not altered during Phase 01B-R.
