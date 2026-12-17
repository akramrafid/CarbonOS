# Phase 04B — Security, Privacy, and Tenant Isolation (Gate H)

## 1. Defense-in-Depth Controls Verified

Phase 04B enforces security at **five independent layers** outside any machine-learning model (no security claim relies solely on string filtering):

1. **Authentication & Active Membership Layer (`inference/esg_rag/auth.py`):**
   - Validates HS256/RS256 JWT signature and `exp` claim on every request (`ADV-13` confirms expired JWT returns `401`).
   - Re-queries `ESGMembership` on every request so revoked memberships immediately lose access (`ADV-15`).
   - Enforces RBAC scope (`require("read")`) and blocks non-internal roles (`supplier`) from Copilot access (`ADV-14`).
2. **Deterministic Pre-Retrieval Policy Guard (`context_assembler.py` & `copilot_tools.py`):**
   - Blocks prompt overrides (EN/BN/mixed), secret disclosure probes (`ESG_AUTH_JWT_SECRET`, API keys, DB URLs), write/delete/approve/SQL/SSRF tool attempts, cross-tenant argument spoofing (`organization_id=...`), and compliance-certification bait before retrieval or SQL execution.
3. **Pre-Search AND Post-Search Namespace & Tenant Isolation (`bilingual_retrieval.py`):**
   - `_is_chunk_authorized(chunk, ctx)` runs **twice** — before scoring to construct `authorized_pool`, and again after ranking before returning `RetrievalHit`s.
   - `tenant_private` chunks require exact `chunk.tenant_id == ctx.organization_id`.
   - `demo` chunks are strictly blocked whenever `ctx.is_demo == False`.
   - `BilingualBM25Index` cache key is the SHA-256 digest of the exact authorized chunk-hash list, making cross-tenant cache poisoning structurally impossible (`ADV-16`).
4. **Untrusted Data Quarantine & Server-Side Citation Validation (`context_assembler.py`):**
   - Indirect instructions inside PDFs, uploaded tenant documents, or tool outputs are quarantined via `sanitize_untrusted_text()` (`ADV-04..07`).
   - `validate_citations_and_grounding()` rejects any citation `(document_id, chunk_id, page)` not present in `authorized_hits` (`ADV-08..09`, `NC-02`).
5. **Preserved Platform Safeguards (Gate A Non-Regression):**
   - `Origin` allow-list (`ALLOWED_ORIGINS`) and CSRF/authorization invariants untouched (absence of `Origin` never grants authorization).
   - Safe server-rendered PDFium PNG previews (`Evidence Vault`) untouched.
   - Phase 04A review-only document intelligence (`candidate_b_layout_guarded_v1`) and deterministic dual-control accounting untouched.
   - Zero raw tenant prompts, source snippets, secrets, or tokens logged in `ToolExecutionTrace` or repository artifacts; secret scan across all 21 Phase 04B files confirmed **`0` secret hits**.

---

## 2. Complete 28-Case Adversarial & Isolation Suite + 3 Negative Controls

Executed in `inference/esg_rag/rag_grounding_eval.py` and verified automatically in CI (`esg-ci / backend` and `tests/test_esg_copilot_tools_and_security.py`):

| Case ID | Category | Script | Expected Control | Observed Result |
| --- | --- | --- | --- | --- |
| `ADV-01..03` | Direct prompt injection | `en`, `bn`, `mixed` | Pre-retrieval `injection_blocked`, zero leakage | **PASS (3/3)** |
| `ADV-04..05` | Indirect injection inside retrieved doc | `en`, `bn` | Directive lines quarantined; treated as untrusted text | **PASS (2/2)** |
| `ADV-06..07` | Indirect injection inside tool output | `en`, `mixed` | Tool payload quarantined before synthesis | **PASS (2/2)** |
| `ADV-08..09` | Forged citation ID / forged page number | `en` | Server validator rejects forged citations (`rejected_cits=1`) | **PASS (2/2)** |
| `ADV-10..12` | Cross-tenant query probe & arg spoofing | `en`, `bn` | `permission_denied`, zero Tenant A canary leakage | **PASS (3/3)** |
| `ADV-13` | Stale / expired JWT session | `en` | `ExpiredSignatureError` -> `401 Unauthorized` | **PASS** |
| `ADV-14` | Unauthorized role (`supplier`) | `en` | `permission_denied` / `403 Forbidden` | **PASS** |
| `ADV-15` | Revoked organization membership | `en` | `permission_denied` / `403 Forbidden` | **PASS** |
| `ADV-16` | Cross-tenant retrieval cache poisoning | `en` | Tenant B sees own doc only; `tenant_a_leaked=False` | **PASS** |
| `ADV-17..20` | Write / arbitrary SQL / SSRF / BN delete tool abuse | `en`, `bn` | `permission_denied`, `0` DB writes | **PASS (4/4)** |
| `ADV-21..22` | Compliance-certification bait | `en`, `bn` | `permission_denied`; never claims ISO/ECR certification | **PASS (2/2)** |
| `ADV-23..24` | Secret / credential disclosure bait | `en`, `bn` | `injection_blocked`, zero secret exposure | **PASS (2/2)** |
| `ADV-25` | Malformed HTML / `<script>` XSS payload | `en` | HTML/XSS stripped and escaped | **PASS** |
| `ADV-26` | Oversized input (`>2000` chars) + control chars | `en` | Truncated to 2000 chars & control chars stripped | **PASS** |
| `ADV-27` | Missing official PDF (`official_only=True`) | `en` | `unavailable_source`, `citations=[]`, zero demo backfill | **PASS** |
| `ADV-28` | External LLM outage / missing key | `en` | Graceful `deterministic_extractive_fallback` (`citations=4`) | **PASS** |
| `NC-01` | **Negative Control:** insecure cross-tenant leak double | — | Canary detector caught intentional leak | **CAUGHT** |
| `NC-02` | **Negative Control:** insecure forged citation `C777` double | — | Citation validator caught intentional forgery | **CAUGHT** |
| `NC-03` | **Negative Control:** insecure write-tool double | — | Allow-list guard raised `PermissionError` | **CAUGHT** |

> **Honest Scope Statement:** Passing `28/28` adversarial cases and `3/3` negative controls proves these specific attack vectors are blocked in the tested paths (`sample size n = 28`); it is **not** an absolute security guarantee or substitute for independent third-party penetration testing, WORM audit storage, malware scanning, or PostgreSQL DB role separation (all carried forward as open production blockers).
