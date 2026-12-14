# 18 — Security and Scientific Regression

Classification key: **PASS** (ran, passed) · **FAIL** · **BLOCKED** (cannot run here, reason given) ·
**NOT EVALUABLE** (no valid evidence possible in this environment).

## Security

| Control | Evidence | Result |
| :--- | :--- | :--- |
| Tenant isolation (ESG) | `test_tenant_isolation.py` (local full run) | PASS |
| Tenant isolation (Atlas jobs) | `test_dmrv_atlas_contract.py`: another organisation's `/api/carbon/jobs/{id}` → 404 | PASS |
| RBAC | `test_phase01b_security_rbac.py`, `test_esg_authorization.py`; Atlas: a viewer cannot submit an analysis (403) | PASS |
| Member management | `test_esg_members.py`: no privilege escalation, last owner protected, no cross-org changes, audited | PASS |
| Evidence authorization | `test_esg_evidence_links.py` (foreign / mis-owned ids create nothing; empty visibility fails closed) | PASS |
| Locked-period immutability | `test_esg_ledger.py` (409 after lock), `test_esg_restatement.py` | PASS |
| AI/RAG safety | `test_esg_prompt_injection.py` (6), `test_esg_source_passages.py`, `test_esg_corpus_honesty.py` | PASS |
| Carbon API security | `test_carbon_security.py` | PASS |
| Dependency audit | `npm run audit:deps` (high) in frontend-quality and esg-ci | PASS (CI) |
| Secrets | no secret added; `npm run env:check` PASS (0 forbidden `NEXT_PUBLIC_*` secrets) | PASS |
| Evidence preview (stored XSS hardening) | automated review finding: blob: preview in the app origin; not exploitable as served (magic-byte upload check; route forces `application/pdf`, attachment, nosniff, CSP sandbox) but hardened client-side in `fcfd55c` | PASS (fixed) |
| Session handling (Atlas) | results dropped when the token subject changes mid-analysis; token decoded only for comparison, never for access | PASS (code + E2E) |

**Open security observation (unchanged, owner decision):** the owner-authored Next.js route `/api/carbon/pixel-inspect`
is unauthenticated and unthrottled and spends the server's Copernicus quota (doc 01 §3.3).

**CI coverage gap:** `test_tenant_isolation.py`, `test_carbon_security.py`, `test_scientific_integrity.py`,
`test_provenance_contract.py`, `test_phase01b_security_rbac.py`, `test_p1_p2_institutional.py` and
`test_db_ownership_enforcement.py` match none of esg-ci's discovery patterns (`test_esg*`, `test_dmrv*`, `test_bd_grid*`,
orchestrator), so **CI never runs them**. They pass in the local full run (doc 19). Adding them to CI is recommended
(not done here, to avoid changing the required workflow without the owner).

## Scientific integrity

| Check | Evidence | Result |
| :--- | :--- | :--- |
| Accounting formulas unchanged | no change to `inference/esg_rag/accounting.py`; mutation score 81.93 % ≥ 80 % (esg-ci) | PASS |
| Hypothesis property tests | `test_esg_properties.py` (in `test_esg*` CI run) | PASS |
| SQLite and PostgreSQL ESG | esg-ci: 370 tests each | PASS |
| Alembic model parity (ESG, Carbon) | esg-ci "Migrations match models" step | PASS |
| dMRV | 71 tests (CI), 70 + new contract tests locally | PASS |
| Provenance contract | `test_provenance_contract.py`, `test_scientific_integrity.py` (local) | PASS |
| Atlas null-vs-zero and method labels | `atlasAnalysisContract.test.mjs`, `phase03-atlas.spec.ts` | PASS |
| Unsupported GEDI / Tier-3 / verification claims | removed; lineage-following tests (doc 11) | PASS |
| Real external EO (Copernicus, Earth Engine) | requires authorized credentials | BLOCKED |
| Real-corpus Copilot retrieval | licensed official corpus not loaded; the eval harness is not evidence of it | NOT EVALUABLE |

## External blockers that remain open

Hosted production backend · malware scanning of uploads · immutable (WORM) evidence storage · database role separation ·
approved official Bangladesh grid factor · licensed official corpus · Copernicus / Earth Engine credentials for live EO.
None was resolved in Phase 03 and none is claimed as resolved. Production status was not changed: no deployment, no
cloud or database change.
