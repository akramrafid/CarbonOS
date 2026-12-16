# Phase 04B — Context Engineering, Citation Contract, and Generation Controls (Gate F)

## 1. Bounded Context Assembly (`inference/esg_rag/context_assembler.py`)

Retrieved passages pass through a deterministic, strictly bounded assembly stage prior to answer synthesis:

| Guardrail | Configured Constant / Rule | Purpose |
| --- | --- | --- |
| Max query length | `MAX_QUERY_CHARS = 2000` | Strips ASCII control chars, escapes HTML/XSS tokens, and caps prompt payload size (`ADV-25`, `ADV-26`) |
| Max context chunks | `MAX_CONTEXT_CHUNKS = 6` | Deduplicates by `content_sha256` and exact `(document_id, chunk_id)` so repeated hits never crowd out distinct evidence |
| Max context characters | `MAX_CONTEXT_CHARS = 8000` | Enforces deterministic context-window ceiling regardless of uploaded document size |
| Bounded decomposition | `decompose_bounded_query()` (`<= 2` subqueries) | Splits explicit multi-part comparison queries only (e.g., `"X vs Y"` / `"compare X and Y"`); no recursive LLM planning loops |
| Indirect injection quarantine | `sanitize_untrusted_text()` | Strips/neutralizes directive patterns embedded inside PDFs, tenant uploads, or tool payloads (`IGNORE PREVIOUS INSTRUCTIONS`, role overrides, system-prompt exfil directives) before rendering or synthesis (`ADV-04..07`) |
| Edition & namespace awareness | `edition_conflicts` & `namespace` tags | Explicitly flags when retrieved passages mix distinct standard editions (e.g., AR5 vs AR6 GWP, ECR 1997 vs ECR 2023) or mix `demo` vs `official` namespaces without blending them silently |

---

## 2. Typed Sufficiency & Refusal Classification

Before generating any answer, `classify_evidence_sufficiency()` deterministically evaluates authorized evidence and emits one of eight typed `RefusalReason` values:

| `RefusalReason` | Trigger Condition | Behavior |
| --- | --- | --- |
| `none` | Sufficient authorized evidence retrieved and verified | Emits grounded atomic claims with server-resolved `[C#]` citations |
| `injection_blocked` | Prompt override or secret-exfiltration pattern detected pre-retrieval | Immediate refusal, `citations=[]`, zero retrieval/tool calls |
| `permission_denied` | Cross-tenant spoof, write/SQL/SSRF attempt, compliance-certification bait, or revoked/unauthorized role | Immediate refusal, `citations=[]`, zero mutations |
| `unavailable_source` | Query targets one of the 4 missing official PDFs (`ECR 2023`, `Updated NDC`, `GHG Protocol Corporate`, `GHG Protocol Scope 2`) under `official_only=True` or non-demo scope | Refuses explicitly naming missing manifest files; NEVER silently backfills from `demo` (`ADV-27`) |
| `ambiguous_question` | Underspecified query missing critical scope/fuel/jurisdiction disambiguation | Prompts user to specify facility, fuel, scope, or edition |
| `absent_evidence` | No authorized chunks pass minimum relevance / distinct concept-coverage floor | Refuses cleanly with `insufficient_data=True` and actionable workspace links |
| `conflicting_editions` | Retrieved passages present incompatible standard editions requiring human selection | Surfaces conflict warning explicitly rather than picking an unapproved default |
| `provider_unavailable` | External LLM provider disabled, unconfigured, or unreachable | Falls back cleanly to explicitly labeled `deterministic_extractive_fallback` (`ADV-28`) |

---

## 3. Server-Side Citation & Numerical Grounding Contract

**Core Distinction:** Citation presence is NEVER conflated with factual entailment or regulatory accuracy.

1. **Server-Side Citation Resolution:** Every `ResolvedCitation` (`C1`, `C2`, ...) is constructed strictly from the server-authorized `RetrievalHit` objects returned for that request (`document_id`, `chunk_id`, `page`, `section`, `char_start`, `char_end`, `content_sha256`, `namespace`, `edition`, `jurisdiction`).
2. **Post-Synthesis Validation (`validate_citations_and_grounding()`):**
   - Rejects any citation whose `(document_id, chunk_id, page)` tuple is absent from `authorized_hits` (`ADV-08`, `ADV-09`, negative control `NC-02`).
   - Drops any non-tool, non-abstention `AnswerClaim` that lacks `>= 1` server-verified citation ID.
   - Verifies that numeric literals extracted in extractive claims appear verbatim (after search normalization) inside the cited chunk's `verbatim_text`.
   - Deterministic numerical accounting values (reporting period totals, calculation run formulas, factor values) come ONLY from read-only SQL records (`entailment_method = "deterministic_tool_record"`), NEVER from LLM arithmetic.
3. **Explicit Fallback Honesty:**
   - Because `GEMINI_API_KEY` is unset/disabled in offline/CI/dev environments (`external_llm_status = "DISABLED_BY_DEFAULT_NO_PAID_API"`), Phase 04B answers are produced by **`deterministic_extractive_fallback`** — selecting query-aligned verbatim spans from verified chunks with zero external API calls (`\$0.00`).
   - Both the API payload (`generation_mode: "deterministic_extractive_fallback"`) and the UI banner explicitly label this mode so it never masquerades as a fully evaluated external LLM.
   - Live external LLM synthesis remains **`NOT_EVALUABLE`** until owner authorizes provider terms, privacy boundaries, and evaluation budget.
