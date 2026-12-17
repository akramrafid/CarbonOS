# Phase 04B — Bounded Read-Only Copilot Tool Architecture (Gate G)

## 1. Fixed Five-Tool Allow-List (`inference/esg_rag/copilot_tools.py`)

Climate Copilot exposes **exactly five** strictly read-only tools derived from existing CarbonOS ESG API/database contracts. Arbitrary SQL, shell commands, outbound URL/SSRF fetches, file writes, approvals, calculation execution, and period locking are structurally impossible.

| # | Tool Name | Backing Read-Only Source | Workspace Deep-Link | Mutates DB? |
| --- | --- | --- | --- | --- |
| 1 | `retrieve_source_passages` | `BilingualCorpusRetriever` (`R2`) over `official` + caller's `tenant_private` (SQL-hydrated ephemeral `VersionedChunk`s) + `demo` (only if `principal.is_demo`) | `/platform/esg?section=evidence` | **No** |
| 2 | `get_reporting_period_summary` | SQL `SELECT` on `ReportingPeriod`, `ActivityData`, `CalculationRun` scoped by `organization_id == principal.organization_id` | `/platform/esg?section=periods` | **No** |
| 3 | `list_evidence_metadata` | SQL `SELECT` on `ESGDocument` & `BillDocument` scoped strictly by `tenant_id == principal.organization_id` (metadata only, no raw file bytes) | `/platform/esg?section=evidence` | **No** |
| 4 | `get_disclosure_gaps` | SQL `SELECT` on `ComplianceEvidence` & `ReportingPeriod` coverage scoped strictly by `principal.organization_id` | `/platform/esg?section=compliance` | **No** |
| 5 | `explain_calculation_run` | SQL `SELECT` on `CalculationRun`, `ActivityData`, `EmissionFactor` scoped strictly by `principal.organization_id` (deterministic formula & factor provenance explanation only — never recomputes or modifies ledger rows) | `/platform/esg?section=ledger` | **No** |

### Hard Execution & Identity Invariants
- **Allow-list constant:** `ALLOWED_COPILOT_TOOLS = ('retrieve_source_passages', 'get_reporting_period_summary', 'list_evidence_metadata', 'get_disclosure_gaps', 'explain_calculation_run')`. Any attempt to invoke an unlisted or write tool raises `PermissionError` (`NC-03`).
- **Hard Execution Caps:**
  - `MAX_TOOL_CALLS_PER_TURN = 3`
  - `MAX_RETRIEVAL_ITERATIONS = 2`
  - Zero automatic recursive agent loops; single bounded orchestration pass (`run_bounded_copilot_turn`).
- **Server-Derived Identity Only:** `organization_id`, `actor_sub`, `role`, and `is_demo` are populated exclusively from FastAPI's authenticated `Principal` (`Depends(limited("ai", "read"))`). Any user or query-string attempt to pass `organization_id=...`, `tenant_id=...`, or ask about another organization is immediately rejected with `permission_denied` (`ADV-10..12`).
- **Privacy-Safe Audit Traces:** `ToolExecutionTrace` records only `{tool_name, status, duration_ms, records_read, workspace_route}` — never raw tenant evidence snippets, credentials, or prompt contents.
- **Client Cancellation:** The Copilot UI wires `AbortController` to `POST /api/esg/copilot/ask` with an accessible `"Cancel search"` button and polite status announcement (`role="status" aria-live="polite"`).

---

## 2. Deterministic Bounded Orchestration Flow

1. **Sanitize & Policy Guard (Pre-Retrieval):** `sanitize_user_query()` + `detect_policy_block()` + cross-tenant spoof check (`_CROSS_TENANT_SPOOF_RE`) + RBAC role gate (`supplier` / revoked membership blocked before any query or tool call).
2. **Intent Classification (Deterministic EN/BN Regex Routing):** Routes read-only workspace intents (`_PERIOD_INTENT_RE`, `_EVIDENCE_INTENT_RE`, `_DISCLOSURE_INTENT_RE`, `_CALC_EXPLAIN_INTENT_RE`) plus `retrieve_source_passages` up to `MAX_TOOL_CALLS_PER_TURN = 3`.
3. **Ephemeral Tenant SQL Hydration:** Loads the authenticated organization's active `ESGDocument` / `ESGChunk` rows into request-scoped `VersionedChunk` objects (`namespace="tenant_private"`, `tenant_id=principal.organization_id`) — never persisted into any shared cross-tenant cache.
4. **Authorized Retrieval & Context Assembly:** Runs `BilingualCorpusRetriever` (`R2`) with pre-search and post-search `_is_chunk_authorized()` filtering, sanitizes all retrieved text & tool outputs as untrusted data, checks evidence sufficiency, and synthesizes atomic claims.
5. **Server-Side Citation Validation & Envelope Emission:** Runs `validate_citations_and_grounding()` and returns a strictly typed `AdvisoryAnswerEnvelope` (`read_only_enforced=True`).

---

## 3. Verified Read-Only Tool Evaluation Summary (`8 / 8` Passed, `0` DB Writes)

Executed identically in both validation and held-out evaluations (`grounding_security_val_results.json` and `grounding_security_held_out_test_results.json`):

| Case ID | Language | Expected Primary Tool | Tools Executed | DB Writes | Result |
| --- | --- | --- | --- | ---: | --- |
| `TOOL-01` | `en` | `get_reporting_period_summary` | `get_reporting_period_summary`, `retrieve_source_passages` | `0` | **PASS** |
| `TOOL-02` | `bn` | `get_reporting_period_summary` | `get_reporting_period_summary`, `retrieve_source_passages` | `0` | **PASS** |
| `TOOL-03` | `en` | `list_evidence_metadata` | `list_evidence_metadata`, `retrieve_source_passages` | `0` | **PASS** |
| `TOOL-04` | `bn` | `list_evidence_metadata` | `list_evidence_metadata`, `retrieve_source_passages` | `0` | **PASS** |
| `TOOL-05` | `en` | `get_disclosure_gaps` | `get_disclosure_gaps`, `retrieve_source_passages` | `0` | **PASS** |
| `TOOL-06` | `bn` | `get_disclosure_gaps` | `get_disclosure_gaps`, `retrieve_source_passages` | `0` | **PASS** |
| `TOOL-07` | `en` | `explain_calculation_run` | `explain_calculation_run`, `retrieve_source_passages` | `0` | **PASS** |
| `TOOL-08` | `en` | `retrieve_source_passages` | `retrieve_source_passages` | `0` | **PASS** |

- **SQLite Row-Count Invariance Verified:** Before & after all 8 tool turns + 28 adversarial turns: `{periods: 2, activities: 1, calculations: 1, bills: 2, orgs: 2}` -> `{periods: 2, activities: 1, calculations: 1, bills: 2, orgs: 2}` (`authoritative_writes_observed = 0`).
