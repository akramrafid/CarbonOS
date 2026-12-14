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
| Evidence preview (stored XSS hardening) | Phase 03 recorded this as fixed by `fcfd55c` (PDF re-wrap). **Phase 03-R reopened it:** a same-origin blob in an unsandboxed iframe is not isolation, and route headers do not carry over to a blob. Fixed in `57fdfae`: server-rendered inert PNG pages, octet-stream download with a byte-derived name, PDFium lock, limits and 503, independent review findings resolved (`phase-03-recovery/01`) | PASS (fixed in 03-R; Firefox download NOT EVALUATED) |
| Session handling (Atlas) | results dropped when the token subject changes mid-analysis; token decoded only for comparison, never for access | PASS (code + E2E) |

**Open security observation (unchanged, owner decision):** the owner-authored Next.js route `/api/carbon/pixel-inspect`
is unauthenticated and unthrottled and spends the server's Copernicus quota (doc 01 §3.3).

**CI coverage gap:** `test_tenant_isolation.py`, `test_carbon_security.py`, `test_scientific_integrity.py`,
`test_provenance_contract.py`, `test_phase01b_security_rbac.py`, `test_p1_p2_institutional.py` and
`test_db_ownership_enforcement.py` match none of esg-ci's discovery patterns (`test_esg*`, `test_dmrv*`, `test_bd_grid*`,
orchestrator), so **CI never runs them**. They pass in the local full run (doc 19). Adding them to CI is recommended
(not done here, to avoid changing the required workflow without the owner).

**Phase 03-R: closed.** The 03-R brief asked for these modules to be required. They now run by name as a required
esg-ci `backend` step (`603db04`), with Django 6.1 pinned for the migration guard and a throwaway SQLite database.
That adds 37 unique tests, with no overlap with existing patterns. Remote: run `49220741935`, 37/37 OK; final-commit
run in `phase-03-recovery/00`. Details: `phase-03-recovery/03_CI_SEVEN_MODULES.md`.

**Phase 03-R Atlas boundary (`aa4c799`):** with no analysis selected, the Atlas header and two tabs showed LIVE
whenever the server answered. They now say "connected", and LIVE is kept for EO-verified runs. An offline-estimator
comment claiming IPCC Tier-3 grounding was corrected.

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
