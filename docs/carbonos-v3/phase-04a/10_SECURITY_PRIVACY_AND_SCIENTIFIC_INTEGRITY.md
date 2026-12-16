# 10 — Security, Privacy and Scientific Integrity Verification (Gates A, D, F)

## 1. Security Controls Verified in Code & Automated Tests

| Security Control | Implementation Location | Verification Evidence | Result |
| --- | --- | --- | --- |
| **Origin Allow-List on CORS-Simple Demo Bootstrap (Gate A Fix)** | `inference/esg_rag/demo.py` (`_allowed_demo_origins()` in `POST /api/esg/demo/session`) | `tests/test_esg_phase04a_security.py::test_demo_session_rejects_untrusted_origin_and_allows_trusted_origin` | **PASS** (`403` for `https://evil.example`, `200` for `http://localhost:3000` & absent `Origin`) |
| **Authentication Required on Document Intelligence Routes** | `inference/esg_rag/bill_router.py` (`Depends(require("read"))`) | `tests/test_esg_phase04a_security.py::test_document_intelligence_status_requires_auth_and_enforces_review_only` | **PASS** (`401` unauthenticated) |
| **Cross-Tenant Isolation (DB & In-Memory Cache)** | `bill_service._get(db, Bill, p, bill_id)` + cache key `(organization_id, bill_id, doc_sha256, profile_sig, method)` | `tests/test_esg_phase04a_security.py` (Org B gets `404` on Org A's cached bill) + `tests/test_tenant_isolation.py` | **PASS** |
| **Role-Based Write Boundary (RBAC)** | `require("read")` on suggestions; `require("write")` on `POST /bills/{id}/values` | `tests/test_esg_phase04a_security.py` (`executive_viewer` & `auditor` read suggestions `200`, get `403` on value entry) + `tests/test_phase01b_security_rbac.py` | **PASS** |
| **Allow-Listed Extraction Methods & Strict Schema** | `bill_router.py` (`422` for unknown `?method=`), `doc_extraction_contract.py` (`extra="forbid"`, `Literal["unverified"]`) | `tests/test_esg_doc_intelligence_eval.py`, `tests/test_esg_phase04a_security.py` | **PASS** |
| **Posted Bill & Locked Period Immutability** | `bill_service.enter_value` (`409` on `POSTED`), `bill_router.delete_bill_document` (`409` on `LOCKED`/`RESTATED`) | `tests/test_esg_phase04a_security.py`, `tests/test_phase01b_security_rbac.py` | **PASS** |
| **Malicious / Polyglot Upload & Safe Preview Isolation** | `bill_router._validate_upload_signature`, `document_preview.py` (`PDFIUM_LOCK`, PNG re-render, `CSP: default-src 'none'; sandbox`), `DocumentReview.jsx` fail-closed PNG check | `tests/test_esg_phase04a_security.py`, `tests/e2e/phase03r-evidence-preview.spec.ts`, `tests/e2e/phase04a-evidence-suggestions.spec.ts` | **PASS** |
| **Prompt Injection & Untrusted Document Text Immunity** | Deterministic parsers + strict `Decimal`/`date`/Pydantic validation; zero code/instruction execution | `tests/test_esg_doc_intelligence_eval.py` (`0` injection breaches across `val` & `test`), `tests/test_esg_phase04a_security.py`, `tests/test_esg_prompt_injection.py` | **PASS** |
| **Zero Sensitive Document Contents in Standard Logs** | `esg.doc_intel` logger emits metadata only (`org_id`, `bill_id`, `method`, `status`, `fields`, `latency_ms`) | `tests/test_esg_phase04a_security.py` log-capture assertion (zero account IDs, bill text, or numbers in log output) | **PASS** |
| **Zero External Data Exfiltration / Paid API Calls** | Strictly local/offline CPU execution; `ocr_fallback.py` Vision-LLM disabled by default without dual env+terms gate | `eval_doc_*.json` (`external_api_calls: 0`, `cost_usd_per_document: 0.0`) | **PASS** |

---

## 2. Scientific Integrity & Deterministic Accounting Guarantees

1. **Zero Modification to Accounting Formulas:** `inference/esg_rag/accounting.py`, `gwp.py`, `ledger.py`, and Alembic migrations were **not altered** in Phase 04A. All existing property tests (`test_esg_properties.py`), accounting tests (`test_esg_accounting*.py`), and the `>= 80%` `mutmut` mutation gate remain fully enforced.
2. **End-to-End Deterministic Accounting Consistency Verified:** Across all `21` clean validation bills, `21` clean held-out test bills, and `3` clean repo-fixture bills (`45/45` clean bills), feeding `candidate_b_layout_guarded_v1` extracted consumption (`kWh`/`m3`) through `accounting.calculate()` with synthetic fixture factors matched ground-truth `tCO2e` within `<= 1e-6 tCO2e` (`100%` pass rate), while `6/6` negative/invalid/ambiguous/low-OCR consumption bills were safely blocked from emitting extracted consumption (`0` hallucinated emissions).
3. **Strict Review-Only & Honesty Invariants:**
   - Every proposal enforces `human_verification_status == "unverified"` and `human_review_required == True`.
   - `real_world_accuracy_claim == "NOT_EVALUABLE"` is schema-enforced until consented real bills are annotated.
   - `RagEvaluationContract` forbids labeling `demo_corpus` runs as `EVALUATED_OFFICIAL`.
