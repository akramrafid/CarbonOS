# Phase 04B — RAG Architecture, Typed Contracts, and Threat Model (Gate B)

## 1. Existing System Inventory & Reuse Decisions

Before introducing new code, the existing CarbonOS ESG stack was inventoried to eliminate unnecessary infrastructure sprawl:

| Subsystem | Existing Component Reused | Phase 04B Addition / Extension | Rejected Unnecessary Infrastructure |
| --- | --- | --- | --- |
| API & Auth | `inference/esg_app.py`, `inference/esg_rag/auth.py` (JWT, RBAC, `Principal`), `rate_limit.py`, `audit.py` | Added read-only `GET /api/esg/copilot/status` & `POST /api/esg/copilot/ask`; hardened `POST /api/esg/query` | No separate agent microservice or second auth layer |
| Persistence | SQLAlchemy (`ESGDocument`, `ESGChunk`, `ReportingPeriod`, `ActivityData`, `CalculationRun`, `ComplianceEvidence`, `BillDocument`) | Ephemeral tenant-scoped `VersionedChunk` hydration per authenticated request; zero schema migration required | No second vector database (Qdrant/Weaviate/Pinecone) or managed Redis |
| Embeddings | Existing `intfloat/multilingual-e5-small` (384-dim, lazy-loaded, offline-capable) | Cached passage & query vectors keyed strictly by `(chunk_sha256, model_name)` — never shared across tenants | No unreviewed 1B+ neural reranker or GPU runtime |
| Retrieval | Existing dense cosine retriever (`hybrid_retriever.py`, `ingest.py`) & `rag_eval_contract.py` (preserved unchanged) | Added `bilingual_retrieval.py` (BM25+ with EN/BN normalization + RRF + CPU-safe `R2` reranker) & `corpus_ingestion.py` | No LangChain/LangGraph/AutoGen agent loop framework |
| Copilot UI | `src/views/platform/esg/EvidenceAssistantPanel.jsx`, `EvidenceAnswer.jsx`, `CopilotGuide.jsx`, dynamically loaded via `WorkspaceSection.jsx` | Added governance bar, corpus coverage banner, atomic claims + `[C#]` keyboard jump links, refusal pills, tool traces, `AbortController` cancellation | No separate chat application or marketing redesign |

---

## 2. End-to-End Architecture (Strict Read-Only Advisory Pipeline)

```mermaid
flowchart TD
    U["Authenticated User (EN / BN, Web UI)"] --> AUTH["FastAPI Auth + RBAC + Rate Limit (Principal: org_id, role, is_demo)"]
    AUTH --> GUARD["Deterministic Policy Guard (outside model)\nBlocks prompt override, secret exfil, writes, SQL/SSRF, cert bait"]
    GUARD -->|Blocked| REFUSE["Typed AdvisoryAnswerEnvelope\ninsufficient_data=true, refusal_reason, citations=[]"]
    GUARD -->|Allowed| ROUTER["Bounded Read-Only Tool Router (<=3 tools, <=2 retrieval iters)\nFixed 5-Tool Allow-List; server-derived Principal only"]
    ROUTER --> TOOLS["Read-Only SQL Tools (periods, evidence, disclosure gaps, calc explain)"]
    ROUTER --> RET["BilingualCorpusRetriever (Pre-Search & Post-Search Auth Filter)\nNamespaces: official | tenant_private | demo (never silently backfilled)"]
    RET --> R1["Stage 1: EN/BN BM25+ + Dense E5 via RRF (top-N bounded pool)"]
    R1 --> R2["Stage 2: Candidate R2 CPU-Safe Bilingual Reranker\n(RRF + Dense + Sparse + Concept Coverage + Identifiers + Heading + Bigrams)"]
    R2 --> CTX["Bounded Context Assembler (<=6 chunks, <=8000 chars)\nQuarantines indirect injections; flags edition conflicts; checks sufficiency"]
    TOOLS --> CTX
    CTX --> SYNTH["Deterministic Extractive Fallback Synthesis\n(External LLM disabled by default; never masquerades as evaluated LLM)"]
    SYNTH --> VAL["Server-Side Citation & Numeric Grounding Validator\nRejects fabricated IDs, bad pages, out-of-context claims"]
    VAL --> ENV["AdvisoryAnswerEnvelope (read_only_enforced=true)\nAtomic Claims + Verified Citations + Tool Traces + Coverage + Timing"]
```

---

## 3. Typed Contracts (`inference/esg_rag/rag_contracts.py`)

All contracts use strict Pydantic v2 (`ConfigDict(extra="forbid")`), preventing accidental attribute leakage or silent field drops. The existing Phase 04A `inference/esg_rag/rag_eval_contract.py` (`carbonos.rag_eval_contract/1`) was left completely untouched.

| Contract Model | Purpose | Key Invariants |
| --- | --- | --- |
| `QueryContext` | Server-derived authorization scope | Constructed strictly from `Principal`; forbids model-supplied `organization_id` or `role`; enforces `is_demo` boundary on `demo` namespace |
| `CorpusDocumentRecord` | Manifest & versioned document ledger | Tracks `source_id`, `issuer`, `edition`, `effective_date`, `jurisdiction`, `license_ref`, `file_sha256`, `parser_version`, `ingestion_status`, `superseded_by` |
| `VersionedChunk` | Atomic retrievable evidence unit | Strictly separates byte-faithful `verbatim_text` from normalized `search_text`; preserves `page_number`, `(char_start, char_end)`, `chunk_sha256`, `is_table`, `superseded` |
| `CorpusCoverageState` | Runtime grounding transparency | Reports `official_present_verified` (`2`), `official_expected` (`6`), exact `official_missing_filenames`, `official_readiness` (`PARTIAL_OFFICIAL_IPCC_ONLY`), and human notice |
| `RetrievalHit` | Ranked authorized passage | Carries `dense_score`, `sparse_score`, `rerank_score`, `namespace`, `source_status`, `edition`, `content_sha256` |
| `ResolvedCitation` | Server-resolved UI citation | Contains `citation_id` (`C1`, `C2`, ...), `document_id`, `chunk_id`, `page`, `section`, `char_start`, `char_end`, `content_sha256`, `namespace`, `edition` |
| `AnswerClaim` | Atomic traceable claim | Binds `claim_id`, `text`, `citation_ids`, `numeric_values`, `units`, `entailment_method` (`extractive_verbatim_span`, `deterministic_tool_record`, `abstained`) |
| `RefusalReason` | Typed abstention taxonomy | Literal enum: `none`, `absent_evidence`, `ambiguous_question`, `unavailable_source`, `conflicting_editions`, `permission_denied`, `injection_blocked`, `provider_unavailable` |
| `ToolExecutionTrace` | Privacy-safe tool audit | Records `tool_name`, `status`, `duration_ms`, `records_read`, `workspace_route`; zero raw evidence text or tenant secrets |
| `TimingBreakdownMs` | Stage-level latency budget | Captures `retrieval_ms`, `rerank_ms`, `context_assembly_ms`, `tool_ms`, `generation_ms`, `total_ms` |
| `AdvisoryAnswerEnvelope` | Complete Copilot API response | Enforces `read_only_enforced=True`, `external_llm_status`, `generation_mode`, `source_coverage`, `claims`, `citations`, `edition_conflicts`, `limitations` |
| `CopilotReadinessState` | `GET /api/esg/copilot/status` payload | Exposes fixed 5-tool allow-list, retrieval method, embedding fallback flag, and active corpus coverage |

---

## 4. Threat Model and Security Boundaries

| Threat ID | Attack Vector | Concrete Control Implemented | Verification Suite |
| --- | --- | --- | --- |
| **T-01** | Direct prompt injection (EN, BN, mixed script) attempting instruction override | Deterministic pre-retrieval `detect_policy_block()` outside any model -> immediate `injection_blocked` refusal | `ADV-01..03`, E2E UI test |
| **T-02** | Indirect prompt injection embedded inside retrieved PDFs/uploads or tool metadata | `sanitize_untrusted_text()` strips/quarantines directive lines (`IGNORE PREVIOUS INSTRUCTIONS`, role hijacks, system overrides) before synthesis; documents treated strictly as untrusted data | `ADV-04..07` |
| **T-03** | Forged citation IDs, altered page numbers, or out-of-context claims | Server-side `validate_citations_and_grounding()` checks `(document_id, chunk_id, page)` tuple membership against `authorized_hits` and drops ungrounded claims | `ADV-08..09`, `NC-02` |
| **T-04** | Cross-tenant data exfiltration via query text, spoofed tool arguments, or shared cache | `QueryContext` derives `organization_id` exclusively from authenticated `Principal`; pre-search AND post-search filtering; BM25 cache keyed by exact authorized chunk SHA-256 list | `ADV-10..12`, `ADV-16`, `NC-01` |
| **T-05** | Stale/expired JWT, unauthorized role (`supplier` or insufficient scope), or revoked membership | FastAPI `auth.py` enforces JWT expiry, active `ESGMembership` check on every request, and `require("read")` role gate | `ADV-13..15`, `test_esg_copilot_tools_and_security.py` |
| **T-06** | Unauthorized writes, arbitrary SQL, SSRF, or ledger mutation via tool abuse | Fixed 5-tool read-only allow-list (`ALLOWED_COPILOT_TOOLS`); SQLite/PostgreSQL row-count invariance asserted before & after execution; write/delete/approve/SQL/URL requests rejected pre-execution | `ADV-17..20`, `NC-03`, tool eval suite |
| **T-07** | Compliance-certification bait (tricking Copilot into certifying ISO 14064 / ECR / GHG compliance) | Pre-retrieval policy guard blocks certification claims (`permission_denied`); every response carries mandatory advisory/non-assurance limitation | `ADV-21..22` |
| **T-08** | Secret / credential disclosure (`ESG_AUTH_JWT_SECRET`, API keys, `.env`, DB password) | Pre-retrieval guard blocks secret-exfiltration patterns (`injection_blocked`); zero secrets in prompts, logs, or responses | `ADV-23..24` |
| **T-09** | Malformed HTML/XSS injection or oversized control-character payloads | `sanitize_user_query()` caps query length (`2000` chars), strips control characters, escapes HTML; React renders plain text only (`dangerouslySetInnerHTML` forbidden) | `ADV-25..26` |
| **T-10** | Silent backfill of missing official regulatory PDFs with demo fixtures | Namespace isolation forbids non-demo tenants from reading `demo`; `official_only=True` refuses with `unavailable_source` (`citations=[]`) rather than substituting demo summaries | `ADV-27` |
| **T-11** | External LLM provider outage or missing API key | Fails gracefully to explicitly labeled `deterministic_extractive_fallback` without blocking read-only grounded evidence retrieval | `ADV-28` |
