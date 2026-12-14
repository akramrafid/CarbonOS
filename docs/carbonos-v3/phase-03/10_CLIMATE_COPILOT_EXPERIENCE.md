# 10 — Climate Copilot Experience

Commit `5205359` (UI framing). Server boundaries verified in code, not only in copy:

| Boundary | Evidence |
| :--- | :--- |
| Read permission only | `POST /api/esg/query` depends on `limited("ai", "read")` (`inference/esg_rag/router.py:172-176`); it has no write path to the ledger, approvals or calculations |
| Tenant scope | Retrieval is called with `tenant_id=principal.organization_id`; explicitly selected documents must be visible to the caller or the request is refused with 404 (`router.py:183-191`) |
| Citation integrity | Passage hash and metadata require read permission; tenant ids and passage/document pairs cannot be swapped (`test_esg_source_passages.py`) |
| Prompt injection | Direct injection refused before the LLM; delimiter breakout escaped; injected directives quarantined; output guardrail blocks secret leaks and false assurance claims (`test_esg_prompt_injection.py`, 6 tests) |
| Honest fallback | Missing guidance yields an insufficient-data answer, not an invented one (`test_esg_rag_phase5.py::test_honest_fallback_when_guidance_missing`) |
| Corpus honesty | `test_esg_corpus_honesty.py`; the licensed official corpus is **not** loaded — an external blocker (doc 18) |

UI: a guide states the organisation searched and that the Copilot is read-only and treats document text as content,
not instructions. Questions about live figures link to the section that holds them, because the Copilot does not read
the ledger. **A successful eval harness is not evidence of real-corpus retrieval**; with no licensed corpus, retrieval
quality on real regulations is NOT EVALUABLE (doc 19).
