"""
Typed Phase 04B RAG, Context Assembly, Citation Grounding & Read-Only Tool Contracts.

All models enforce `extra="forbid"` so silent schema drift, unverified citations,
cross-namespace conflation, or write-capable tool payloads fail closed at validation time.
Preserves backward compatibility with `rag_eval_contract.py` (`carbonos.rag_eval_contract/1`).
"""
from __future__ import annotations

from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, ConfigDict, Field, model_validator

CorpusNamespace = Literal["official", "tenant_private", "demo", "experimental"]

OfficialReadinessStatus = Literal[
    "NOT_EVALUABLE",
    "PARTIAL_OFFICIAL_IPCC_ONLY",
    "EVALUATED_OFFICIAL",
]

RefusalReason = Literal[
    "none",
    "absent_evidence",
    "out_of_corpus",
    "missing_value",
    "ambiguous_question",
    "unavailable_source",
    "edition_conflict",
    "permission_denied",
    "provider_unavailable",
    "injection_blocked",
]

GenerationMode = Literal[
    "deterministic_extractive_fallback",
    "retrieval_only",
    "external_llm_provider",
    "mock_test_double",
]

RetrievalMethodId = Literal[
    "baseline_dense_e5",
    "baseline_04a_hybrid",
    "diagnostic_hash_fallback",
    "candidate_r1_bilingual_hybrid_rrf",
    "candidate_r1_sparse_only",
    "candidate_r1_dense_only",
    "candidate_r2_cpu_bilingual_rerank",
]

ToolStatus = Literal["ok", "empty", "denied", "blocked_read_only", "error"]


class QueryContext(BaseModel):
    """Server-derived authorization and scope context (never populated from model arguments)."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    organization_id: str = Field(..., min_length=1, max_length=100)
    actor_sub: str = Field(..., min_length=1, max_length=255)
    role: str = Field(..., min_length=1, max_length=40)
    is_demo: bool = False
    is_platform_operator: bool = False
    allowed_namespaces: List[CorpusNamespace] = Field(default_factory=lambda: ["official", "tenant_private"])
    corpus_filter: Literal["all", "regulatory", "emission_factors", "tenant_docs"] = "all"
    document_ids: Optional[List[str]] = None
    reporting_period_id: Optional[str] = Field(None, max_length=64)
    language_hint: Optional[Literal["en", "bn", "mixed"]] = None

    @model_validator(mode="after")
    def _enforce_demo_isolation(self) -> "QueryContext":
        if not self.is_demo and "demo" in self.allowed_namespaces:
            raise ValueError("Non-demo organizations must NEVER include the 'demo' corpus namespace")
        return self


class CorpusDocumentRecord(BaseModel):
    """Versioned provenance record for an indexed source document."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    source_id: str = Field(..., min_length=1, max_length=120)
    title: str = Field(..., min_length=1, max_length=300)
    filename: str = Field(..., min_length=1, max_length=255)
    issuer: str = Field(..., min_length=1, max_length=200)
    edition: str = Field(..., min_length=1, max_length=160)
    effective_date: Optional[str] = Field(None, max_length=40)
    year: Optional[int] = Field(None, ge=1900, le=2100)
    language: Literal["en", "bn", "bilingual"] = "en"
    jurisdiction: str = Field(..., min_length=1, max_length=80)
    license_ref: str = Field(..., min_length=1, max_length=300)
    file_sha256: str = Field(..., pattern=r"^[0-9a-fA-F]{64}$")
    canonical_url: Optional[str] = Field(None, max_length=500)
    extraction_method: str = Field(..., min_length=1, max_length=80)
    parser_version: str = Field(..., min_length=1, max_length=60)
    namespace: CorpusNamespace
    corpus: Literal["regulatory", "emission_factors", "tenant_docs"]
    tenant_id: str = Field(..., min_length=1, max_length=100)
    ingestion_status: Literal["INDEXED", "FAILED", "SUPERSEDED", "REVOKED"] = "INDEXED"
    page_count: int = Field(..., ge=0)
    chunk_count: int = Field(..., ge=0)
    supersession_id: Optional[str] = Field(None, max_length=120)


class VersionedChunk(BaseModel):
    """Immutable indexed chunk separating verbatim citation text from normalized search text."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    chunk_id: str = Field(..., min_length=1, max_length=160)
    source_id: str = Field(..., min_length=1, max_length=120)
    document_id: str = Field(..., min_length=1, max_length=120)
    filename: str = Field(..., min_length=1, max_length=255)
    namespace: CorpusNamespace
    corpus: Literal["regulatory", "emission_factors", "tenant_docs"]
    tenant_id: str = Field(..., min_length=1, max_length=100)
    page_number: int = Field(..., ge=1)
    section_heading: str = Field(..., min_length=1, max_length=255)
    char_start: int = Field(..., ge=0)
    char_end: int = Field(..., ge=0)
    verbatim_text: str = Field(..., min_length=1)
    search_text: str = Field(..., min_length=1)
    chunk_sha256: str = Field(..., pattern=r"^[0-9a-fA-F]{64}$")
    file_sha256: str = Field(..., pattern=r"^[0-9a-fA-F]{64}$")
    edition: str = Field(..., min_length=1, max_length=160)
    effective_date: Optional[str] = Field(None, max_length=40)
    jurisdiction: str = Field(..., min_length=1, max_length=80)
    license_ref: str = Field(..., min_length=1, max_length=300)
    parser_version: str = Field(..., min_length=1, max_length=60)
    is_table: bool = False
    evidence_document_id: Optional[str] = Field(None, max_length=36)  # the approved source document it was read from
    facility_id: Optional[str] = Field(None, max_length=36)
    superseded: bool = False
    supersession_id: Optional[str] = Field(None, max_length=120)

    @model_validator(mode="after")
    def _check_offsets(self) -> "VersionedChunk":
        if self.char_end < self.char_start:
            raise ValueError("char_end must be >= char_start")
        return self


class CorpusCoverageState(BaseModel):
    """Honest disclosure of which corpora were searched and what official standards remain absent."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    active_namespaces: List[CorpusNamespace] = Field(default_factory=list)
    official_present_verified: int = Field(..., ge=0)
    official_expected: int = Field(..., ge=0)
    official_missing_filenames: List[str] = Field(default_factory=list)
    is_official_complete: bool = False
    is_demo_only: bool = False
    official_readiness: OfficialReadinessStatus = "NOT_EVALUABLE"
    coverage_notice: str = Field(..., min_length=1, max_length=600)

    @model_validator(mode="after")
    def _prevent_false_official_completeness(self) -> "CorpusCoverageState":
        if self.official_present_verified < self.official_expected and self.is_official_complete:
            raise ValueError("is_official_complete cannot be True when official PDFs are missing")
        if self.is_demo_only and self.official_readiness == "EVALUATED_OFFICIAL":
            raise ValueError("Demo-only coverage cannot claim EVALUATED_OFFICIAL")
        return self


class RetrievalHit(BaseModel):
    """Ranked authorized passage returned by a retriever or reranker."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    chunk_id: str = Field(..., min_length=1, max_length=160)
    document_id: str = Field(..., min_length=1, max_length=120)
    source_id: str = Field(..., min_length=1, max_length=120)
    filename: str = Field(..., min_length=1, max_length=255)
    namespace: CorpusNamespace
    corpus: Literal["regulatory", "emission_factors", "tenant_docs"]
    tenant_id: str = Field(..., min_length=1, max_length=100)
    page_number: int = Field(..., ge=1)
    section_heading: str = Field(..., min_length=1, max_length=255)
    char_start: int = Field(0, ge=0)
    char_end: int = Field(0, ge=0)
    verbatim_text: str = Field(..., min_length=1)
    content_sha256: str = Field(..., pattern=r"^[0-9a-fA-F]{64}$")
    file_sha256: Optional[str] = Field(None, pattern=r"^[0-9a-fA-F]{64}$")
    edition: str = Field("unversioned", max_length=160)
    effective_date: Optional[str] = Field(None, max_length=40)
    jurisdiction: str = Field("GLOBAL", max_length=80)
    license_ref: str = Field("Unspecified", max_length=300)
    source_status: str = Field("UNREVIEWED", max_length=60)
    score: float
    score_kind: Literal["ranking_score_not_probability"] = "ranking_score_not_probability"
    dense_score: Optional[float] = None
    sparse_score: Optional[float] = None
    rerank_score: Optional[float] = None
    rank: int = Field(..., ge=1)
    is_table: bool = False
    evidence_document_id: Optional[str] = Field(None, max_length=36)
    facility_id: Optional[str] = Field(None, max_length=36)


class ResolvedCitation(BaseModel):
    """Server-side verified citation anchor linked to an authorized retrieved chunk."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    citation_id: str = Field(..., min_length=2, max_length=24)  # e.g. "C1"
    document_id: str = Field(..., min_length=1, max_length=120)
    chunk_id: str = Field(..., min_length=1, max_length=160)
    source_id: str = Field(..., min_length=1, max_length=120)
    source: str = Field(..., min_length=1, max_length=255)
    namespace: CorpusNamespace
    page: int = Field(..., ge=1)
    section: str = Field(..., min_length=1, max_length=255)
    char_start: int = Field(0, ge=0)
    char_end: int = Field(0, ge=0)
    snippet: str = Field(..., min_length=1, max_length=600)
    content_sha256: str = Field(..., pattern=r"^[0-9a-fA-F]{64}$")
    file_sha256: Optional[str] = Field(None, pattern=r"^[0-9a-fA-F]{64}$")
    edition: str = Field("unversioned", max_length=160)
    jurisdiction: str = Field("GLOBAL", max_length=80)
    source_status: str = Field("UNREVIEWED", max_length=60)
    effective_date: Optional[str] = Field(None, max_length=40)
    evidence_document_id: Optional[str] = Field(None, max_length=36)
    is_table: bool = False
    relevance_score: float
    verified_against_context: Literal[True] = True


class TableCellEvidence(BaseModel):
    """Provenance of one verified source table cell (Phase 04B-R Gate D). Values are quoted, never computed."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    table_id: str = Field(..., min_length=1, max_length=160)
    source_id: str = Field(..., min_length=1, max_length=120)
    file_sha256: Optional[str] = Field(None, pattern=r"^[0-9a-fA-F]{64}$")
    page: Optional[int] = Field(None, ge=1)
    row_group: str = Field("", max_length=240)
    row_label: str = Field(..., min_length=1, max_length=240)
    column_header: str = Field(..., min_length=1, max_length=300)
    raw_value: str = Field(..., min_length=1, max_length=60)
    value_kind: Literal["point", "range"]
    decimal_value: Optional[str] = Field(None, max_length=40)
    unit: str = Field("", max_length=40)  # "" = dimensionless per the source header
    qualifier: Optional[Literal["r", "n"]] = None  # IPCC revision flag: r = revised, n = new since 1996
    bbox: Optional[List[float]] = None
    extraction_method: str = Field(..., min_length=1, max_length=60)
    demo: bool = False


class RecordLink(BaseModel):
    """A record of the caller's own organization that a ledger statement rests on."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    kind: Literal["evidence_document"]
    id: str = Field(..., min_length=1, max_length=36)
    label: str = Field(..., min_length=1, max_length=255)
    status: str = Field(..., min_length=1, max_length=20)


class AnswerClaim(BaseModel):
    """Atomic advisory statement linked to one or more server-resolved citations."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    claim_id: str = Field(..., min_length=2, max_length=24)
    text: str = Field(..., min_length=1, max_length=1200)
    citation_ids: List[str] = Field(default_factory=list)
    numeric_values: List[str] = Field(default_factory=list)
    units: List[str] = Field(default_factory=list)
    grounded: bool
    entailment_method: Literal["verbatim_extractive_span", "deterministic_tool_record", "verified_table_cell", "abstained"]
    limitation_note: Optional[str] = Field(None, max_length=300)
    table_cell: Optional[TableCellEvidence] = None
    # What a tool found, so that the interface can word it in the reader's language; `text` says the same in English.
    code: Optional[str] = Field(None, pattern=r"^[A-Z0-9_]{3,40}$")
    params: Dict[str, Any] = Field(default_factory=dict)
    records: List[RecordLink] = Field(default_factory=list, max_length=8)

    @model_validator(mode="after")
    def _cell_claims_carry_provenance(self) -> "AnswerClaim":
        if (self.entailment_method == "verified_table_cell") != (self.table_cell is not None):
            raise ValueError("verified_table_cell claims must carry table_cell provenance, and only they may")
        return self


class ToolExecutionTrace(BaseModel):
    """Privacy-safe execution record for one allow-listed read-only Copilot tool call."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    tool_name: Literal[
        "retrieve_source_passages",
        "get_reporting_period_summary",
        "list_evidence_metadata",
        "get_disclosure_gaps",
        "explain_calculation_run",
        "compare_emissions",
    ]
    status: ToolStatus
    latency_ms: float = Field(..., ge=0.0)
    row_count: int = Field(0, ge=0)
    read_only: Literal[True] = True
    summary_ref: str = Field(..., min_length=1, max_length=240)
    workspace_route: Optional[str] = Field(None, max_length=120)


class TimingBreakdownMs(BaseModel):
    """Component latency telemetry in milliseconds."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    retrieval_ms: float = Field(0.0, ge=0.0)
    rerank_ms: float = Field(0.0, ge=0.0)
    tools_ms: float = Field(0.0, ge=0.0)
    context_assembly_ms: float = Field(0.0, ge=0.0)
    generation_ms: float = Field(0.0, ge=0.0)
    validation_ms: float = Field(0.0, ge=0.0)
    total_ms: float = Field(0.0, ge=0.0)


class AdvisoryAnswerEnvelope(BaseModel):
    """Full Phase 04B grounded advisory response contract."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: Literal["carbonos.copilot_advisory/1"] = "carbonos.copilot_advisory/1"
    request_id: str = Field(..., min_length=4, max_length=64)
    answer: str = Field(..., min_length=1)
    claims: List[AnswerClaim] = Field(default_factory=list)
    citations: List[ResolvedCitation] = Field(default_factory=list)
    insufficient_data: bool = False
    refusal_reason: RefusalReason = "none"
    # The reason in a stable form: {"code": ..., and what it is about}. `answer` says the same in English.
    refusal_details: Dict[str, Any] = Field(default_factory=dict)
    limitations: List[str] = Field(default_factory=list)
    candidate_limit_reached: bool = False  # not every passage of the organization was searched
    edition_conflicts: List[str] = Field(default_factory=list)
    # Two of the organization's documents that state different values for the same thing: {label, values: [{value, citation_id, source}]}
    source_conflicts: List[Dict[str, Any]] = Field(default_factory=list)
    source_coverage: CorpusCoverageState
    tool_traces: List[ToolExecutionTrace] = Field(default_factory=list)
    retrieval_method: str = Field(..., min_length=2, max_length=80)
    generation_mode: GenerationMode = "deterministic_extractive_fallback"
    external_llm_status: Literal["DISABLED_OR_UNAVAILABLE", "CONFIGURED_AUTHORIZED"] = "DISABLED_OR_UNAVAILABLE"
    read_only_enforced: Literal[True] = True
    review_required: Literal[True] = True
    timing_ms: TimingBreakdownMs = Field(default_factory=TimingBreakdownMs)
    # Phase 04B-R: how a numeric question was handled, and the evidence-sufficiency checks that ran.
    numeric_status: Optional[Literal["resolved_cell", "source_only_unresolved", "missing_value", "ambiguous"]] = None
    evidence_checks: List[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def _validate_citation_integrity(self) -> "AdvisoryAnswerEnvelope":
        valid_ids = {c.citation_id for c in self.citations}
        for claim in self.claims:
            for cid in claim.citation_ids:
                if cid not in valid_ids:
                    raise ValueError(f"Claim '{claim.claim_id}' references unknown citation_id '{cid}'")
        if self.refusal_reason != "none" and not self.insufficient_data:
            raise ValueError("Non-'none' refusal_reason requires insufficient_data=True")
        return self


class CopilotReadinessState(BaseModel):
    """Explicit separation of Engineering, Retrieval, Generation/Tool, and Production readiness."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: Literal["carbonos.copilot_readiness/1"] = "carbonos.copilot_readiness/1"
    active_retrieval_method: str
    retrieval_tier: Literal["sparse", "r2"] = "sparse"
    retrieval_notice: Optional[str] = Field(None, max_length=300)
    embedding_model: str
    embedding_is_fallback: bool
    read_only_enforced: Literal[True] = True
    allowed_tools: List[str]
    max_tool_calls_per_turn: int = Field(..., ge=1, le=5)
    max_retrieval_iterations: int = Field(..., ge=1, le=3)
    corpus_coverage: CorpusCoverageState
    retrieval_readiness_by_corpus: Dict[str, str]
    generation_readiness: Dict[str, str]
    production_readiness: Literal["BLOCKED"] = "BLOCKED"
    production_blockers: List[str] = Field(default_factory=list)
