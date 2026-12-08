# 09 — Security Regression Test Report

**Commits:** `13bebf8`, `99dce45`, `d8b5e90`, `d476ffb`

---

## Automated Security Regression Suite Summary

| Test Suite | Tests Run | Result | Key Security Properties Verified |
|---|---:|:---:|---|
| `tests/test_phase01b_security_rbac.py` | 5 | **PASS** | Unauthenticated & expired JWT (`401`); router-level RBAC on all 5 bill-parameter/profile mutation & approval routes (`403` for viewer/contributor/non-operator); disguised `<script>` PDF upload rejected via magic-byte validation (`415`); cross-tenant bill download/delete blocked (`404`); `DELETE /api/esg/bills/{id}/document` blocked (`409 Conflict`) on `LOCKED` reporting periods; `vercel.json` CSP contains zero `localhost`/`127.0.0.1`. |
| `tests/test_esg_authorization.py` | 5 | **PASS** | Unauthenticated fail-closed (`401`); read-only role mutation block (`403`); cross-tenant isolation across gaps/values/estimates/documents/invitations; multi-account self-approval prevention; production missing `ESG_STORAGE_ENCRYPTION_KEY` fail-fast. |
| `tests/test_esg_security.py` | 14 | **PASS** | Every ESG route (except health/demo) requires auth; fails closed when auth unconfigured; invalid tokens rejected; client-supplied `tenant_id` ignored; cross-tenant RAG/document/audit isolation; path traversal containment; `supplier_collaborator` zero access; viewer/contributor RBAC. |
| `tests/test_esg_evidence_links.py` | 3 | **PASS** | Empty visibility fails closed; foreign/unknown/misowned `source_document_id` creates zero records or audit entries. |
| `tests/test_esg_hardening.py` | 5 | **PASS** | Tenant-scoped RAG prompt isolation; rate-limit sliding windows; CSV formula injection (`=`, `+`, `-`, `@`) neutralization. |
| `tests/test_esg_prompt_injection.py` | 6 | **PASS** | Direct action/exfiltration prompt injections refused pre-LLM; XML delimiter breakout escaped; local fallback directives quarantined; output guardrail blocks secret leaks (`Bearer`, `AIza`, private keys) and false assurance declarations. |
| `tests/test_tenant_isolation.py` | 4 | **PASS** | Cross-tenant vector/fallback store partition; tenantless query cannot read `tenant_docs`. |
| `tests/test_carbon_security.py` | 11 | **PASS** | Missing/empty/expired/tampered JWT (`401`); cross-org and cross-user IDOR (`403`); role permission forbidden (`403`); rate limit (`429`); thread-safe Grad-CAM isolation. |
| `tests/js/esgAuth.test.mjs` | 6 | **PASS** | Single-flight demo session dedup; malformed `502` rejection; `401/403/429/503` never fall back to offline demo; sign-out storage purge; expired session discard. |
| `npm run audit:deps` | 1 | **PASS** | **0 high / 0 critical** npm vulnerabilities across `package-lock.json`. |
