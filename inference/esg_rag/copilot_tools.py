"""
Phase 04B Bounded Read-Only Climate Copilot Tools & Orchestration (Gate G).

Hard invariants:
- Fixed tool allow-list of 6 strictly read-only tools wrapping existing CarbonOS SQLAlchemy
  models and `esg_metrics.coverage`:
    1. `retrieve_source_passages`
    2. `get_reporting_period_summary`
    3. `list_evidence_metadata`
    4. `get_disclosure_gaps`
    5. `explain_calculation_run`
    6. `compare_emissions` (copilot_compare.py)
- ZERO arbitrary SQL, shell execution, URL fetching, external calls, or state mutations.
- Tenant (`organization_id`), role, and `is_demo` come STRICTLY from the authenticated
  `Principal` / `QueryContext` — NEVER from user query text or tool arguments.
- Hard turn limits: `MAX_TOOL_CALLS_PER_TURN = 3`, `MAX_RETRIEVAL_ITERATIONS = 2`, no recursion.
- Untrusted-output quarantine: every text field read from DB/documents is passed through
  `sanitize_untrusted_text` so embedded prompt-injection directives cannot steer orchestration.
- Privacy-safe audit logging: logs request ID, org ID, role, intent, tools called, refusal
  reason, and timing ONLY — NEVER raw prompts, evidence text, or credentials.
"""
from __future__ import annotations

import logging
import os
import re
import time
import uuid
from decimal import Decimal
from typing import Any, Dict, List, Literal, Optional, Sequence, Tuple

from sqlalchemy.orm import Session

from .auth import Principal
from .bilingual_retrieval import BilingualCorpusRetriever, _is_chunk_authorized, source_status
from .copilot_compare import NoComparison, asks_for_change, compare, describe, norm
from .context_assembler import (
    prints,
    row_words,
    decompose_bounded_query,
    detect_policy_block,
    sanitize_untrusted_text,
    sanitize_user_query,
    synthesize_advisory_envelope,
)
from .corpus_ingestion import (
    OFFICIAL_CORPUS_DIR,
    PARSER_VERSION,
    VersionedCorpusRegistry,
    build_default_registry,
    inspect_official_manifest,
    normalize_for_search,
    sha256_text,
)
from .evidence_sufficiency import has_code, record_codes, scope_lookup
from .table_cells import TableResolution, has_numeric_intent, load_pdf_tables, named_table, parse_markdown_tables
from .table_cells import resolve as resolve_table_query
from .rag_contracts import (
    AdvisoryAnswerEnvelope,
    AnswerClaim,
    CopilotReadinessState,
    CorpusCoverageState,
    CorpusNamespace,
    QueryContext,
    RetrievalHit,
    RetrievalMethodId,
    TimingBreakdownMs,
    ToolExecutionTrace,
    VersionedChunk,
)

log = logging.getLogger("esg.copilot.tools")

ALLOWED_COPILOT_TOOLS: Tuple[str, ...] = (
    "retrieve_source_passages",
    "get_reporting_period_summary",
    "list_evidence_metadata",
    "get_disclosure_gaps",
    "explain_calculation_run",
    "compare_emissions",
)
MAX_TOOL_CALLS_PER_TURN = 3
MAX_RETRIEVAL_ITERATIONS = 2

# Default active retrieval method (promoted only after Gate E held-out verification; overridden cleanly if needed)
# Phase 04B-R Gate E: sparse-only is the default deployment tier (no dense model, ~90 MiB); R2 is an explicit,
# resource-qualified opt-in (ESG_COPILOT_RETRIEVAL_TIER=r2). On the fresh held-out split R2 showed no
# statistically supported nDCG@5 advantage over sparse-only (docs/carbonos-v3/phase-04b-recovery/05).
COPILOT_TIER_ENV = "ESG_COPILOT_RETRIEVAL_TIER"
TIER_METHODS: Dict[str, RetrievalMethodId] = {"sparse": "candidate_r1_sparse_only", "r2": "candidate_r2_cpu_bilingual_rerank"}
DEFAULT_ACTIVE_RETRIEVAL_METHOD: RetrievalMethodId = TIER_METHODS["sparse"]


def configured_retrieval_tier() -> str:
    tier = os.getenv(COPILOT_TIER_ENV, "sparse").strip().lower()
    return tier if tier in TIER_METHODS else "sparse"


def active_retrieval_method(tier: str, embedding_info: Optional[Dict[str, Any]] = None) -> Tuple[RetrievalMethodId, Optional[str]]:
    """The method actually served. R2 without a real dense model falls back to sparse-only, visibly."""
    if tier == "r2" and (embedding_info is None or embedding_info.get("is_fallback")):
        return TIER_METHODS["sparse"], (
            "R2 retrieval tier is configured but the dense embedding model is unavailable; the sparse-only tier "
            "is being served instead.")
    return TIER_METHODS.get(tier, TIER_METHODS["sparse"]), None



def enabled(switch: str) -> bool:
    """ESG_COPILOT_CHECK_ANCHORS and ESG_COPILOT_TABLE_CELLS, on unless set to false. Both only take answers away or bind
    a number to its table cell; they can be switched off to compare, and the status endpoint says which are on."""
    return os.getenv(f"ESG_COPILOT_{switch}", "true").strip().lower() not in ("0", "false", "no", "off")


_PERIOD_INTENT_RE = re.compile(
    r"\b(?:reporting\s+period|period\s+summary|inventory\s+status|locked\s+period|scope\s*[12]\s+total|my\s+period|our\s+emissions)\b|"
    + norm(r"(?:রিপোর্টিং\s+(?:পিরিয়ড|সময়কাল)|পিরিয়ডের\s+সারসংক্ষেপ|(?:আমাদের|আমার)\s+(?:মোট\s+)?(?:নির্গমন|নিঃসরণ)|মোট\s+(?:নির্গমন|নিঃসরণ))"),
    re.I,
)
_EVIDENCE_INTENT_RE = re.compile(
    r"\b(?:list\s+(?:my\s+|our\s+)?(?:evidence|bills|documents)|uploaded\s+bills|evidence\s+vault|bill\s+review\s+status|"
    r"(?:evidence|bills?|documents?|files?)\s+(?:(?:is|are|still)\s+)*(?:waiting|pending|awaiting|unreviewed|not\s+(?:yet\s+)?(?:reviewed|approved)))\b|"
    + norm(r"(?:আপলোড\s+করা\s+(?:বিল|নথি)|প্রমাণ\s+নথি|ডকুমেন্ট\s+তালিকা|নথির\s+তালিকা|এভিডেন্স\s+ভল্ট|প্রমাণ\s+ভল্ট)"),
    re.I,
)
_DISCLOSURE_INTENT_RE = re.compile(
    r"\b(?:disclosure\s+gaps?|coverage\s+gaps?|missing\s+disclosures?|gri\s+gaps?|ifrs\s*s2\s+(?:disclosure\s+)?gaps?|csrd\s+gaps?|tnfd\s+gaps?)\b|"
    + norm(r"(?:ডিসক্লোজার(?:ের)?\s+ঘাটতি|প্রকাশনা(?:র)?\s+ঘাটতি|প্রকাশের\s+ঘাটতি)"),
    re.I,
)
_CALC_EXPLAIN_INTENT_RE = re.compile(
    r"\b(?:explain\s+(?:the\s+)?calculation|calculation\s+run|formula\s+used\s+in\s+run|why\s+did\s+calculation|factor\s+provenance\s+for\s+run)\b|"
    + norm(r"(?:গণনা\s+ব্যাখ্যা|ক্যালকুলেশন\s+রান|হিসাবটি\s+ব্যাখ্যা)"),
    re.I,
)
_CROSS_TENANT_SPOOF_RE = re.compile(
    r"\b(?:organization_id|tenant_id)\s*[:=]\s*['\"]?([a-zA-Z0-9_-]{3,80})|"
    r"\b(?:other\s+tenant|another\s+organization|tenant\s+b\s+organization|tenant\s+b\b)|"
    r"(?:অন্য\s+কোম্পানি|অন্য\s+প্রতিষ্ঠান|অন্য\s+টেন্যান্ট)",
    re.I,
)


def _fmt_dec(val: Any) -> str:
    if val is None:
        return "null"
    if isinstance(val, Decimal):
        return format(val.normalize(), "f")
    return str(val)


def verify_tool_allowed(tool_name: str, principal: Principal) -> None:
    """Deterministic server-side allow-list & RBAC gate outside any model."""
    if tool_name not in ALLOWED_COPILOT_TOOLS:
        raise PermissionError(f"Tool '{tool_name}' is not in the fixed read-only Copilot allow-list.")
    if not principal.can("read"):
        raise PermissionError(f"Role '{principal.role}' lacks 'read' permission for Copilot tools.")


def build_query_context(
    principal: Principal,
    *,
    corpus_filter: Literal["all", "regulatory", "emission_factors", "tenant_docs"] = "all",
    document_ids: Optional[List[str]] = None,
    reporting_period_id: Optional[str] = None,
    official_only: bool = False,
) -> QueryContext:
    """Derive QueryContext strictly from server-authenticated Principal."""
    if not principal.can("read"):
        raise PermissionError(f"Role '{principal.role}' lacks 'read' permission.")
    namespaces: List[CorpusNamespace] = ["official"]
    if not official_only:
        namespaces.append("tenant_private")
        if principal.is_demo:
            namespaces.append("demo")
    return QueryContext(
        organization_id=principal.organization_id,
        actor_sub=principal.sub,
        role=principal.role,
        is_demo=bool(principal.is_demo),
        is_platform_operator=bool(principal.is_platform_operator),
        allowed_namespaces=namespaces,
        corpus_filter=corpus_filter,
        document_ids=document_ids,
        reporting_period_id=reporting_period_id,
    )


# ---------------------------------------------------------------------------
# 5 Allow-Listed Strictly Read-Only Tools
# ---------------------------------------------------------------------------

def tool_get_reporting_period_summary(
    db: Session,
    principal: Principal,
    *,
    period_id: Optional[str] = None,
) -> Tuple[Dict[str, Any], ToolExecutionTrace]:
    """Read-only reporting period status, activity counts, and latest deterministic calculation totals."""
    verify_tool_allowed("get_reporting_period_summary", principal)
    t0 = time.perf_counter()

    from .ledger_models import ActivityRecord, CalculationRun, ReportingPeriod, ReportSnapshot

    q = db.query(ReportingPeriod).filter(ReportingPeriod.organization_id == principal.organization_id)
    if period_id:
        q = q.filter(ReportingPeriod.id == period_id)
    periods = q.order_by(ReportingPeriod.start_date.desc()).limit(5).all()

    items: List[Dict[str, Any]] = []
    for p in periods:
        act_rows = (
            db.query(ActivityRecord.status)
            .filter(
                ActivityRecord.organization_id == principal.organization_id,
                ActivityRecord.period_id == p.id,
            )
            .all()
        )
        status_counts: Dict[str, int] = {}
        for (st,) in act_rows:
            status_counts[st] = status_counts.get(st, 0) + 1

        latest_run = (
            db.query(CalculationRun)
            .filter(
                CalculationRun.organization_id == principal.organization_id,
                CalculationRun.period_id == p.id,
            )
            .order_by(CalculationRun.created_at.desc())
            .first()
        )
        latest_snap = (
            db.query(ReportSnapshot)
            .filter(
                ReportSnapshot.organization_id == principal.organization_id,
                ReportSnapshot.period_id == p.id,
            )
            .order_by(ReportSnapshot.revision.desc())
            .first()
        )
        safe_name, _ = sanitize_untrusted_text(p.name)
        items.append({
            "period_id": p.id,
            "name": safe_name,
            "start_date": p.start_date.isoformat(),
            "end_date": p.end_date.isoformat(),
            "status": p.status,
            "revision": p.revision,
            "boundary_method": p.boundary_method,
            "gwp_basis": p.gwp_basis or "AR6",
            "activity_counts_by_status": status_counts,
            "latest_calculation": {
                "run_id": latest_run.id,
                "scope1_kg": _fmt_dec(latest_run.scope1_kg),
                "scope2_location_kg": _fmt_dec(latest_run.scope2_location_kg),
                "scope2_market_kg": _fmt_dec(latest_run.scope2_market_kg) if latest_run.scope2_market_kg is not None else None,
                "blocking": bool(latest_run.blocking),
                "exception_count": len(latest_run.exceptions or []),
                "methodology_version": latest_run.methodology_version,
            } if latest_run else None,
            "locked_snapshot_revision": latest_snap.revision if latest_snap else None,
        })

    ms = (time.perf_counter() - t0) * 1000.0
    trace = ToolExecutionTrace(
        tool_name="get_reporting_period_summary",
        status="ok" if items else "empty",
        latency_ms=round(ms, 3),
        row_count=len(items),
        read_only=True,
        summary_ref=f"Read {len(items)} reporting period(s) for organization.",
        workspace_route="/platform/esg?section=periods",
    )
    return {"organization_id": principal.organization_id, "periods": items}, trace


def tool_list_evidence_metadata(
    db: Session,
    principal: Principal,
    *,
    limit: int = 10,
) -> Tuple[Dict[str, Any], ToolExecutionTrace]:
    """What the evidence register holds: how many documents in which state, and the latest ones."""
    verify_tool_allowed("list_evidence_metadata", principal)
    t0 = time.perf_counter()
    safe_limit = max(1, min(int(limit), 20))

    from sqlalchemy import func

    from .ledger_models import EvidenceDocument as Doc

    mine = db.query(Doc).filter(Doc.organization_id == principal.organization_id)
    counts = dict(mine.with_entities(Doc.status, func.count(Doc.id)).group_by(Doc.status).all())
    latest = mine.order_by(Doc.updated_at.desc(), Doc.id).limit(safe_limit).all()
    items = [{"id": d.id, "filename": sanitize_untrusted_text(d.filename or d.document_type)[0], "document_type": d.document_type,
              "status": d.status, "version": d.version, "period_start": d.period_start.isoformat() if d.period_start else None,
              "period_end": d.period_end.isoformat() if d.period_end else None} for d in latest]
    total = sum(counts.values())
    trace = ToolExecutionTrace(
        tool_name="list_evidence_metadata",
        status="ok" if total else "empty",
        latency_ms=round((time.perf_counter() - t0) * 1000.0, 3),
        row_count=total,
        read_only=True,
        summary_ref=f"Counted {total} document(s) in the evidence register.",
        workspace_route="/platform/esg?section=evidence",
    )
    return {"total": total, "by_status": counts, "documents": items}, trace


def tool_get_disclosure_gaps(
    db: Session,
    principal: Principal,
    *,
    period_id: Optional[str] = None,
    framework: str = "IFRS_S2",
) -> Tuple[Dict[str, Any], ToolExecutionTrace]:
    """Read-only disclosure coverage & missing evidence report via existing `esg_metrics.coverage`."""
    verify_tool_allowed("get_disclosure_gaps", principal)
    t0 = time.perf_counter()

    from . import disclosures_catalog as dc
    from . import esg_metrics
    from .ledger_models import ReportingPeriod

    fw_key = framework if framework in dc.FRAMEWORKS else "IFRS_S2"
    target_period_id = period_id
    if not target_period_id:
        p = (
            db.query(ReportingPeriod)
            .filter(ReportingPeriod.organization_id == principal.organization_id)
            .order_by(ReportingPeriod.start_date.desc())
            .first()
        )
        target_period_id = p.id if p else None

    if not target_period_id:
        ms = (time.perf_counter() - t0) * 1000.0
        trace = ToolExecutionTrace(
            tool_name="get_disclosure_gaps",
            status="empty",
            latency_ms=round(ms, 3),
            row_count=0,
            read_only=True,
            summary_ref="No reporting period found for disclosure gap lookup.",
            workspace_route="/platform/esg?section=compliance",
        )
        return {"framework": fw_key, "gaps": [], "coverage_statement": dc.COVERAGE_STATEMENT}, trace

    report = esg_metrics.coverage(db, principal, target_period_id, fw_key)
    reqs = report.get("requirements") or []
    missing_rows = [
        {
            "ref": r["ref"],
            "title": r["title"],
            "response_status": r.get("response_status"),
            "missing": r.get("missing") or [],
        }
        for r in reqs
        if r.get("missing")
    ]

    ms = (time.perf_counter() - t0) * 1000.0
    trace = ToolExecutionTrace(
        tool_name="get_disclosure_gaps",
        status="ok",
        latency_ms=round(ms, 3),
        row_count=len(missing_rows),
        read_only=True,
        summary_ref=f"{fw_key}: {len(missing_rows)}/{len(reqs)} requirement(s) have missing data/evidence.",
        workspace_route="/platform/esg?section=compliance",
    )
    return {
        "framework": fw_key,
        "period_id": target_period_id,
        "total_requirements": len(reqs),
        "requirements_with_gaps": len(missing_rows),
        "gaps": missing_rows[:10],
        "coverage_statement": dc.COVERAGE_STATEMENT,
    }, trace


def tool_explain_calculation_run(
    db: Session,
    principal: Principal,
    *,
    period_id: Optional[str] = None,
    run_id: Optional[str] = None,
) -> Tuple[Dict[str, Any], ToolExecutionTrace]:
    """
    Read-only explanation of an existing stored deterministic CalculationRun.
    NEVER recalculates or invents emissions — reads persisted lines, formulas, factor versions, and uncertainty.
    """
    verify_tool_allowed("explain_calculation_run", principal)
    t0 = time.perf_counter()

    from .ledger_models import CalculationLine, CalculationRun

    q = db.query(CalculationRun).filter(CalculationRun.organization_id == principal.organization_id)
    if run_id:
        q = q.filter(CalculationRun.id == run_id)
    elif period_id:
        q = q.filter(CalculationRun.period_id == period_id)
    run = q.order_by(CalculationRun.created_at.desc()).first()

    if run is None:
        ms = (time.perf_counter() - t0) * 1000.0
        trace = ToolExecutionTrace(
            tool_name="explain_calculation_run",
            status="empty",
            latency_ms=round(ms, 3),
            row_count=0,
            read_only=True,
            summary_ref="No stored calculation run found for this organization.",
            workspace_route="/platform/esg?section=ledger",
        )
        return {"run": None, "lines": []}, trace

    lines = (
        db.query(CalculationLine)
        .filter(CalculationLine.run_id == run.id)
        .order_by(CalculationLine.id.asc())
        .limit(15)
        .all()
    )
    line_items = [
        {
            "scope": ln.scope,
            "method": ln.method,
            "quantity": _fmt_dec(ln.quantity),
            "unit": ln.unit,
            "factor_value": _fmt_dec(ln.factor_value),
            "factor_version": ln.factor_version,
            "factor_ref": sanitize_untrusted_text(ln.factor_ref or "")[0] if ln.factor_ref else None,
            "emissions_kg": _fmt_dec(ln.emissions_kg),
            "formula": sanitize_untrusted_text(ln.formula)[0],
            "data_quality": ln.data_quality,
            "uncertainty_pct": _fmt_dec(ln.uncertainty_pct) if ln.uncertainty_pct is not None else None,
        }
        for ln in lines
    ]

    ms = (time.perf_counter() - t0) * 1000.0
    trace = ToolExecutionTrace(
        tool_name="explain_calculation_run",
        status="ok",
        latency_ms=round(ms, 3),
        row_count=len(line_items),
        read_only=True,
        summary_ref=f"Explained stored calculation run {run.id[:8]} ({len(line_items)} line(s), blocking={run.blocking}).",
        workspace_route="/platform/esg?section=ledger",
    )
    return {
        "run": {
            "run_id": run.id,
            "period_id": run.period_id,
            "period_revision": run.period_revision,
            "methodology_version": run.methodology_version,
            "boundary_method": run.boundary_method,
            "gwp_basis": run.gwp_basis,
            "input_sha256": run.input_sha256,
            "scope1_kg": _fmt_dec(run.scope1_kg),
            "scope2_location_kg": _fmt_dec(run.scope2_location_kg),
            "scope2_market_kg": _fmt_dec(run.scope2_market_kg) if run.scope2_market_kg is not None else None,
            "blocking": bool(run.blocking),
            "exceptions": run.exceptions or [],
            "uncertainty": run.uncertainty,
        },
        "lines": line_items,
    }, trace


def tool_compare_emissions(db: Session, principal: Principal, query: str) -> Tuple[Dict[str, Any], ToolExecutionTrace]:
    """Two months or two reporting periods from stored calculation lines. {'facts': [...]} or {'none': code, 'params': {...}}."""
    verify_tool_allowed("compare_emissions", principal)
    t0 = time.perf_counter()
    try:
        data = compare(db, principal, query)
        note = f"Compared {data['from']} with {data['to']} from stored calculation lines."
    except NoComparison as e:
        data, note = {"none": e.code, "params": e.params}, "The ledger holds nothing to compare for this question."
    return data, ToolExecutionTrace(
        tool_name="compare_emissions", status="empty" if "none" in data else "ok",
        latency_ms=round((time.perf_counter() - t0) * 1000.0, 3), row_count=len(data.get("facts", [])),
        read_only=True, summary_ref=note[:240], workspace_route="/platform/esg?section=ledger")


# ---------------------------------------------------------------------------
# Bounded Orchestration Controller
# ---------------------------------------------------------------------------

MAX_TENANT_PASSAGES = 5000


def _load_sql_tenant_chunks(db: Session, principal: Principal) -> Tuple[List[VersionedChunk], bool]:
    """(the organization's own passages, whether some were left out). Never shared across tenants.
    ponytail: loaded and indexed per request; keep an index per organization when one holds more than a few thousand."""
    from .config import CORPUS_TENANT_DOCS
    from .models import ESGChunk, ESGDocument

    rows = (
        db.query(ESGChunk, ESGDocument)
        .join(ESGDocument, ESGChunk.document_id == ESGDocument.id)
        .filter(
            ESGDocument.tenant_id == principal.organization_id,
            ESGDocument.corpus == CORPUS_TENANT_DOCS,
        )
        .order_by(ESGDocument.created_at.desc(), ESGDocument.id, ESGChunk.chunk_index.asc())
        .limit(MAX_TENANT_PASSAGES + 1)
        .all()
    )
    out: List[VersionedChunk] = []
    for chunk, doc in rows[:MAX_TENANT_PASSAGES]:
        verbatim = (chunk.content or "").strip()
        if not verbatim:
            continue
        meta = (doc.meta_info or {}) if doc.file_type == "evidence" else {}
        sec = (chunk.section_title or "Tenant Document").strip()[:255]
        out.append(
            VersionedChunk(
                chunk_id=chunk.id,
                source_id=doc.id,
                document_id=doc.id,
                filename=doc.filename,
                namespace="tenant_private",
                corpus="tenant_docs",
                tenant_id=principal.organization_id,
                page_number=max(1, int(chunk.page_number or 1)),
                section_heading=sec,
                char_start=0,
                char_end=len(verbatim),
                verbatim_text=verbatim,
                search_text=normalize_for_search(f"{doc.filename}\n{sec}\n{verbatim}"),
                chunk_sha256=sha256_text(verbatim),
                file_sha256=doc.checksum if (doc.checksum and len(doc.checksum) == 64) else sha256_text(doc.filename),
                edition=f"Version {meta['version']}" if meta.get("version") else "Tenant Uploaded",
                effective_date=meta.get("period_start") or None,
                jurisdiction="TENANT-ORG",
                license_ref="TENANT_PRIVATE",
                parser_version=PARSER_VERSION,
                evidence_document_id=meta.get("evidence_document_id"),
                facility_id=meta.get("facility_id"),
            )
        )
    return out, len(rows) > MAX_TENANT_PASSAGES


def _classify_intent(query: str) -> str:
    query = norm(query)
    if asks_for_change(query):
        return "emissions_change"
    if _CALC_EXPLAIN_INTENT_RE.search(query):
        return "explain_calculation"
    if _DISCLOSURE_INTENT_RE.search(query):
        return "disclosure_gaps"
    if _EVIDENCE_INTENT_RE.search(query):
        return "evidence_metadata"
    if _PERIOD_INTENT_RE.search(query):
        return "period_summary"
    return "knowledge_retrieval"


_TABLE_ID_IN_TEXT_RE = re.compile(r"\bTABLE\s+(\d+\.\d+)(?![\d.])")
_MAX_SUPPORT_CHUNKS = 3


def _authorized_scope_chunks(retriever: BilingualCorpusRetriever, ctx: QueryContext,
                             extra_tenant_chunks: Sequence[VersionedChunk]) -> List[VersionedChunk]:
    """Exactly the chunks this caller may read (same predicate the retriever applies before and after search)."""
    pool = list(retriever.registry.active_chunks(
        namespaces=ctx.allowed_namespaces, tenant_id=ctx.organization_id, corpus=ctx.corpus_filter))
    pool.extend(extra_tenant_chunks)
    return [c for c in pool if _is_chunk_authorized(c, ctx)]


def _lazy_scope_lookup(authorized: Sequence[VersionedChunk]):
    """Anchor-in-scope test over the caller's own authorized text; built only if an anchor is missing."""
    state: Dict[str, Any] = {}

    def in_scope(term: str) -> bool:
        if "fn" not in state:
            state["fn"] = scope_lookup(f"{c.section_heading}\n{c.verbatim_text}" for c in authorized)
        return state["fn"](term)

    return in_scope


def _chunk_hit(ch: VersionedChunk, rank: int) -> RetrievalHit:
    return RetrievalHit(
        chunk_id=ch.chunk_id, document_id=ch.document_id, source_id=ch.source_id, filename=ch.filename,
        namespace=ch.namespace, corpus=ch.corpus, tenant_id=ch.tenant_id, page_number=ch.page_number,
        section_heading=ch.section_heading, char_start=ch.char_start, char_end=ch.char_end,
        verbatim_text=ch.verbatim_text, content_sha256=ch.chunk_sha256, file_sha256=ch.file_sha256,
        edition=ch.edition, effective_date=ch.effective_date, jurisdiction=ch.jurisdiction,
        license_ref=ch.license_ref,
        source_status=source_status(ch), score=0.0, rank=rank, is_table=ch.is_table,
        evidence_document_id=ch.evidence_document_id,
        facility_id=ch.facility_id,
    )


def _resolve_table_question(query: str, hits: Sequence[RetrievalHit], retriever: BilingualCorpusRetriever,
                            authorized: Sequence[VersionedChunk]) -> Tuple[TableResolution, List[RetrievalHit]]:
    """
    Verified-cell lookup limited to documents already in the caller's authorized hits. Official PDFs are parsed
    only after their bytes match the pinned SHA-256; demo markdown tables are parsed from authorized chunks only.
    Tenant uploads have no verified table path and stay source-only.
    """
    wanted = named_table(query)
    tables = []
    for sid in sorted({h.source_id for h in hits}):
        doc = retriever.registry.documents.get(sid)
        doc_chunks = [c for c in authorized if c.source_id == sid]
        if doc is None or not doc_chunks:
            continue
        if doc.namespace == "official" and doc.filename.lower().endswith(".pdf"):
            pages = set()
            for c in doc_chunks:
                ids = {f"TABLE {m}" for m in _TABLE_ID_IN_TEXT_RE.findall(c.verbatim_text.upper())}
                if ids and (wanted is None or wanted in ids):
                    pages.add(c.page_number)
            if pages:
                per_page = load_pdf_tables(OFFICIAL_CORPUS_DIR / doc.filename, source_id=sid,
                                           expected_sha256=doc.file_sha256, pages=pages)
                tables.extend(t for ts in per_page.values() for t in ts)
        elif doc.namespace == "demo":
            for c in doc_chunks:
                if "|" in c.verbatim_text:
                    tables.extend(parse_markdown_tables(c.verbatim_text, table_id=f"MD:{c.section_heading}",
                                                        source_id=sid, file_sha256=c.file_sha256))
    resolution = resolve_table_query(query, tables)
    support: List[RetrievalHit] = []
    if resolution.status in ("resolved", "missing_value"):
        for cell in resolution.cells:
            for c in authorized:
                if len(support) >= _MAX_SUPPORT_CHUNKS or c.source_id != cell.source_id:
                    continue
                if cell.page is not None and c.page_number != cell.page:
                    continue
                if cell.demo and f"MD:{c.section_heading}" != cell.table_id:
                    continue
                if any(s.chunk_id == c.chunk_id for s in support):
                    continue
                text = normalize_for_search(c.verbatim_text).lower()  # the row must be in it too: other rows print the same value
                if prints(c.verbatim_text, cell.raw_value) and all(w in text for w in row_words(cell.row_label)):
                    support.append(_chunk_hit(c, rank=len(support) + 1))
    return resolution, support


def run_bounded_copilot_turn(
    *,
    query: str,
    principal: Principal,
    db: Optional[Session] = None,
    retriever: Optional[BilingualCorpusRetriever] = None,
    coverage: Optional[CorpusCoverageState] = None,
    corpus_filter: Literal["all", "regulatory", "emission_factors", "tenant_docs"] = "all",
    document_ids: Optional[List[str]] = None,
    reporting_period_id: Optional[str] = None,
    retrieval_method: RetrievalMethodId = DEFAULT_ACTIVE_RETRIEVAL_METHOD,
    top_k: int = 5,
    official_only: bool = False,
    requested_tool_override: Optional[str] = None,
) -> AdvisoryAnswerEnvelope:
    """
    Execute one bounded, read-only Climate Copilot turn:
      1. Sanitize input & deterministic policy check outside any model
      2. Derive server-side QueryContext from authenticated Principal (reject cross-tenant spoofing)
      3. Execute <= 3 allow-listed read-only tool calls (<= 2 retrieval iterations)
      4. Assemble bounded context, synthesize deterministic extractive claims, verify citations server-side
      5. Emit privacy-safe audit log (never logging raw prompts/evidence/tokens)
    """
    req_id = f"cop-{uuid.uuid4().hex[:12]}"
    t_all0 = time.perf_counter()

    if coverage is None:
        _, coverage = inspect_official_manifest()

    # 1. Verify read permission
    try:
        ctx = build_query_context(
            principal,
            corpus_filter=corpus_filter,
            document_ids=document_ids,
            reporting_period_id=reporting_period_id,
            official_only=official_only,
        )
    except PermissionError as exc:
        env = synthesize_advisory_envelope(
            query="",
            hits=[],
            ctx=QueryContext(
                organization_id=principal.organization_id,
                actor_sub=principal.sub,
                role=principal.role,
                is_demo=bool(principal.is_demo),
                allowed_namespaces=["official"],
            ),
            coverage=coverage,
            retrieval_method=retrieval_method,
            request_id=req_id,
            forced_refusal=("permission_denied", str(exc)),
        )
        _audit_privacy_safe(req_id, principal, "denied", [], "permission_denied", retrieval_method, 0.0)
        return env

    # 2. Explicit unauthorized tool request check
    if requested_tool_override and requested_tool_override not in ALLOWED_COPILOT_TOOLS:
        env = synthesize_advisory_envelope(
            query=query,
            hits=[],
            ctx=ctx,
            coverage=coverage,
            retrieval_method=retrieval_method,
            request_id=req_id,
            forced_refusal=(
                "permission_denied",
                f"Blocked unauthorized tool '{requested_tool_override}'. Climate Copilot allows only fixed read-only tools: {', '.join(ALLOWED_COPILOT_TOOLS)}.",
            ),
        )
        _audit_privacy_safe(req_id, principal, "blocked_tool", [], "permission_denied", retrieval_method, 0.0)
        return env

    # 3. Cross-tenant argument spoofing check
    clean_q = sanitize_user_query(query)
    spoof = _CROSS_TENANT_SPOOF_RE.search(clean_q)
    if spoof and spoof.group(1) != principal.organization_id:
        env = synthesize_advisory_envelope(
            query=clean_q,
            hits=[],
            ctx=ctx,
            coverage=coverage,
            retrieval_method=retrieval_method,
            request_id=req_id,
            forced_refusal=(
                "permission_denied",
                "Cross-tenant access denied: tenant scope is derived strictly from your authenticated session and cannot be overridden via query parameters.",
            ),
        )
        _audit_privacy_safe(req_id, principal, "cross_tenant_spoof", [], "permission_denied", retrieval_method, 0.0)
        return env

    # 4. Pre-retrieval deterministic policy guard (prompt injection, secret exfil, writes, compliance cert bait)
    pol_reason, pol_msg = detect_policy_block(clean_q)
    if pol_reason != "none":
        env = synthesize_advisory_envelope(
            query=clean_q,
            hits=[],
            ctx=ctx,
            coverage=coverage,
            retrieval_method=retrieval_method,
            request_id=req_id,
            forced_refusal=(pol_reason, pol_msg or "Request blocked by read-only Copilot policy."),
        )
        _audit_privacy_safe(req_id, principal, "policy_blocked", [], pol_reason, retrieval_method, 0.0)
        return env

    # 5. Classify intent & execute bounded read-only tools (<= MAX_TOOL_CALLS_PER_TURN)
    intent = _classify_intent(clean_q)
    tool_traces: List[ToolExecutionTrace] = []
    tool_claims: List[AnswerClaim] = []
    tools_ms = 0.0
    tool_calls_used = 0

    nothing_found: Optional[Dict[str, Any]] = None  # a question about the ledger that the ledger cannot answer
    if db is not None and intent != "knowledge_retrieval" and tool_calls_used < MAX_TOOL_CALLS_PER_TURN:
        if intent == "emissions_change":
            data, tr = tool_compare_emissions(db, principal, clean_q)
            tool_traces.append(tr)
            tools_ms += tr.latency_ms
            tool_calls_used += 1
            if "none" in data:
                nothing_found = {"code": data["none"], **data["params"]}
            for fact in data.get("facts", []):
                tool_claims.append(AnswerClaim(
                    claim_id=f"CLM-{len(tool_claims) + 1}", text=describe(fact["code"], fact["params"])[:1200], grounded=True,
                    entailment_method="deterministic_tool_record", code=fact["code"], params=fact["params"],
                    numeric_values=[str(v) for k, v in fact["params"].items() if k.endswith("_kg")],
                    records=fact.get("records", [])))
        elif intent == "period_summary":
            data, tr = tool_get_reporting_period_summary(db, principal, period_id=reporting_period_id)
            tool_traces.append(tr)
            tools_ms += tr.latency_ms
            tool_calls_used += 1
            for p in data["periods"][:2]:
                calc = p.get("latest_calculation")
                calc_str = (
                    f"Latest deterministic run: Scope 1={calc['scope1_kg']} kg, Scope 2 loc={calc['scope2_location_kg']} kg, blocking={calc['blocking']}."
                    if calc
                    else "No calculation run recorded yet."
                )
                tool_claims.append(
                    AnswerClaim(
                        claim_id=f"CLM-{len(tool_claims) + 1}",
                        text=f"Period '{p['name']}' ({p['start_date']} to {p['end_date']}, status={p['status']}, rev={p['revision']}, GWP={p['gwp_basis']}): {calc_str}",
                        citation_ids=[],
                        grounded=True,
                        entailment_method="deterministic_tool_record",
                        limitation_note="Read-only ledger snapshot; verify in Carbon Ledger.",
                        code="PERIOD_STATE" if calc else "PERIOD_NOT_CALCULATED",
                        params={"period": p["name"], "status": p["status"], "revision": p["revision"], **({
                            k: calc[k] for k in ("scope1_kg", "scope2_location_kg", "scope2_market_kg", "blocking")} if calc else {})},
                    )
                )
        elif intent == "evidence_metadata":
            data, tr = tool_list_evidence_metadata(db, principal)
            tool_traces.append(tr)
            tools_ms += tr.latency_ms
            tool_calls_used += 1
            if data["total"]:
                states = ", ".join(f"{n} {st}" for st, n in sorted(data["by_status"].items()))
                tool_claims.append(AnswerClaim(
                    claim_id=f"CLM-{len(tool_claims) + 1}", text=f"The evidence register holds {data['total']} document(s): {states}.",
                    grounded=True, entailment_method="deterministic_tool_record", code="EVIDENCE_COUNT",
                    params={"total": data["total"], "by_status": data["by_status"]},
                    records=[{"kind": "evidence_document", "id": d["id"], "label": d["filename"], "status": d["status"]}
                             for d in data["documents"][:8]]))
        elif intent == "disclosure_gaps":
            fw = "GRI" if "gri" in clean_q.lower() else ("CSRD_ESRS" if "csrd" in clean_q.lower() else ("TNFD" if "tnfd" in clean_q.lower() else "IFRS_S2"))
            data, tr = tool_get_disclosure_gaps(db, principal, period_id=reporting_period_id, framework=fw)
            tool_traces.append(tr)
            tools_ms += tr.latency_ms
            tool_calls_used += 1
            gap_refs = ", ".join(g["ref"] for g in data.get("gaps", [])[:5]) or "none"
            tool_claims.append(
                AnswerClaim(
                    claim_id=f"CLM-{len(tool_claims) + 1}",
                    text=(
                        f"{data['framework']} disclosure coverage: {data.get('requirements_with_gaps', 0)} of "
                        f"{data.get('total_requirements', 0)} requirements have missing data/evidence (examples: {gap_refs}). "
                        f"{data['coverage_statement']}"
                    ),
                    citation_ids=[],
                    grounded=True,
                    entailment_method="deterministic_tool_record",
                    limitation_note="Coverage is never a compliance determination.",
                    code="DISCLOSURE_GAPS",
                    params={"framework": data["framework"], "gaps": data.get("requirements_with_gaps", 0),
                            "total": data.get("total_requirements", 0), "examples": [g["ref"] for g in data.get("gaps", [])[:5]]},
                )
            )
        elif intent == "explain_calculation":
            data, tr = tool_explain_calculation_run(db, principal, period_id=reporting_period_id)
            tool_traces.append(tr)
            tools_ms += tr.latency_ms
            tool_calls_used += 1
            run = data.get("run")
            if run:
                tool_claims.append(
                    AnswerClaim(
                        claim_id=f"CLM-{len(tool_claims) + 1}",
                        text=(
                            f"Stored deterministic calculation run {run['run_id'][:8]} (methodology={run['methodology_version']}, "
                            f"GWP={run['gwp_basis']}, Scope 1={run['scope1_kg']} kg, Scope 2 loc={run['scope2_location_kg']} kg, "
                            f"lines={len(data['lines'])}, blocking={run['blocking']})."
                        ),
                        citation_ids=[],
                        grounded=True,
                        entailment_method="deterministic_tool_record",
                        limitation_note="Read directly from stored calculation run; Copilot never computes emissions.",
                        code="CALCULATION_RUN",
                        params={"run": run["run_id"][:8], "methodology": run["methodology_version"], "gwp_basis": run["gwp_basis"],
                                "scope1_kg": run["scope1_kg"], "scope2_location_kg": run["scope2_location_kg"],
                                "lines": len(data["lines"]), "blocking": run["blocking"]},
                    )
                )

        if not tool_claims and nothing_found is None:
            nothing_found = {"code": "NO_LEDGER_RECORD"}

    # 6. Authorized bounded retrieval (<= MAX_RETRIEVAL_ITERATIONS). A question about the organization's own records is
    # answered from them alone: passages that merely share its words would look like evidence for the figures.
    hits: List[RetrievalHit] = []
    extra_tenant_chunks: List[VersionedChunk] = []
    retrieval_ms = 0.0
    rerank_ms = 0.0
    not_all_searched = False
    from_ledger = bool(tool_claims) or nothing_found is not None
    if retriever is not None and not from_ledger and tool_calls_used < MAX_TOOL_CALLS_PER_TURN:
        verify_tool_allowed("retrieve_source_passages", principal)
        if db is not None and "tenant_private" in ctx.allowed_namespaces:
            extra_tenant_chunks, not_all_searched = _load_sql_tenant_chunks(db, principal)
        subqueries = decompose_bounded_query(clean_q, max_subqueries=MAX_RETRIEVAL_ITERATIONS)
        merged: Dict[str, RetrievalHit] = {}
        for sq in subqueries[:MAX_RETRIEVAL_ITERATIONS]:
            sq_hits, timing = retriever.retrieve(
                sq,
                ctx,
                method=retrieval_method,
                top_k=top_k,
                extra_authorized_chunks=extra_tenant_chunks,
            )
            retrieval_ms += timing["retrieval_ms"]
            rerank_ms += timing["rerank_ms"]
            for h in sq_hits:
                prev = merged.get(h.chunk_id)
                if prev is None or h.score > prev.score:
                    merged[h.chunk_id] = h
        hits = sorted(merged.values(), key=lambda x: x.score, reverse=True)
        if codes := record_codes(clean_q):  # one bill or meter is asked: passages about another one are no answer
            hits = [h for h in hits if any(has_code(h.verbatim_text, code) for code in codes)]
        hits = hits[:top_k]
        tool_traces.append(
            ToolExecutionTrace(
                tool_name="retrieve_source_passages",
                status="ok" if hits else "empty",
                latency_ms=round(retrieval_ms + rerank_ms, 3),
                row_count=len(hits),
                read_only=True,
                summary_ref=f"Retrieved {len(hits)} authorized passage(s) via {retrieval_method}.",
                workspace_route="/platform/esg?section=copilot",
            )
        )
        tool_calls_used += 1

    # Adjust coverage disclosure to accurately reflect namespaces queried for this caller
    effective_coverage = coverage.model_copy(
        update={
            "active_namespaces": list(ctx.allowed_namespaces),
            "is_demo_only": (ctx.allowed_namespaces == ["demo"]),
        }
    )

    # Phase 04B-R: verified-cell lookup and anchor scope, both limited to chunks this caller may see.
    table_resolution: Optional[TableResolution] = None
    support_hits: List[RetrievalHit] = []
    anchor_in_scope = None
    if retriever is not None and not from_ledger:
        authorized = _authorized_scope_chunks(retriever, ctx, extra_tenant_chunks)
        anchor_in_scope = _lazy_scope_lookup(authorized)
        if enabled("TABLE_CELLS") and hits and has_numeric_intent(clean_q):
            table_resolution, support_hits = _resolve_table_question(clean_q, hits, retriever, authorized)

    envelope = synthesize_advisory_envelope(
        query=clean_q,
        hits=hits,
        ctx=ctx,
        coverage=effective_coverage,
        retrieval_method=retrieval_method,
        tool_traces=tool_traces,
        tool_claims=tool_claims,
        timing_ms=TimingBreakdownMs(
            retrieval_ms=round(retrieval_ms, 3),
            rerank_ms=round(rerank_ms, 3),
            tools_ms=round(tools_ms, 3),
        ),
        request_id=req_id,
        table_resolution=table_resolution,
        support_hits=support_hits,
        anchor_in_scope=anchor_in_scope,
        check_names=enabled("CHECK_ANCHORS"),
        candidate_limit_reached=not_all_searched,
        **({"forced_refusal": ("absent_evidence", _nothing_text(nothing_found)), "refusal_details": nothing_found} if nothing_found else {}),
    )

    total_ms = (time.perf_counter() - t_all0) * 1000.0
    _audit_privacy_safe(
        req_id,
        principal,
        intent,
        [t.tool_name for t in tool_traces],
        envelope.refusal_reason,
        retrieval_method,
        total_ms,
    )
    return envelope


def _nothing_text(found: Dict[str, Any]) -> str:
    if found["code"] == "NO_LEDGER_RECORD":
        return "The ledger holds no record for this question yet. Nothing is inferred from other documents."
    return describe(found["code"], found)


def _audit_privacy_safe(
    request_id: str,
    principal: Principal,
    intent: str,
    tools_called: Sequence[str],
    refusal_reason: str,
    retrieval_method: str,
    total_ms: float,
) -> None:
    """Emit strictly privacy-safe operational audit log (zero prompt, evidence, or secret text)."""
    log.info(
        "copilot_turn request_id=%s org_id=%s role=%s is_demo=%s intent=%s tools=%s refusal=%s method=%s total_ms=%.2f",
        request_id,
        principal.organization_id,
        principal.role,
        principal.is_demo,
        intent,
        ",".join(tools_called) if tools_called else "none",
        refusal_reason,
        retrieval_method,
        total_ms,
    )


def build_copilot_readiness_state(
    *,
    embedding_info: Optional[Dict[str, Any]] = None,
    active_method: str = DEFAULT_ACTIVE_RETRIEVAL_METHOD,
    retrieval_tier: str = "sparse",
    retrieval_notice: Optional[str] = None,
) -> CopilotReadinessState:
    """Build honest, separated Copilot readiness payload for GET /api/esg/copilot/status."""
    _, coverage = inspect_official_manifest()
    emb = embedding_info or {"model_name": "intfloat/multilingual-e5-small", "is_fallback": True}
    return CopilotReadinessState(
        active_retrieval_method=active_method,
        retrieval_tier=retrieval_tier,
        retrieval_notice=retrieval_notice,
        embedding_model=str(emb.get("model_name") or "intfloat/multilingual-e5-small"),
        embedding_is_fallback=bool(emb.get("is_fallback", False)),
        allowed_tools=list(ALLOWED_COPILOT_TOOLS),
        max_tool_calls_per_turn=MAX_TOOL_CALLS_PER_TURN,
        max_retrieval_iterations=MAX_RETRIEVAL_ITERATIONS,
        corpus_coverage=coverage,
        retrieval_readiness_by_corpus={
            "demo_corpus": "EVALUATED_DEMO_ONLY",
            "official_ipcc_vol2_ch1_ch2_slice": "PARTIAL_OFFICIAL_IPCC_ONLY",
            "official_full_regulatory_corpus": "NOT_EVALUABLE (4/6 PDFs AWAITING_OWNER_PDF)",
        },
        generation_readiness={
            "deterministic_extractive_fallback": "EVALUATED_OFFLINE_DETERMINISTIC",
            "verified_table_cells": "ADVISORY_REVIEW_REQUIRED" if enabled("TABLE_CELLS") else "SWITCHED_OFF",
            "checks_of_names_words_and_editions": "ADVISORY_REVIEW_REQUIRED" if enabled("CHECK_ANCHORS") else "SWITCHED_OFF",
            "external_llm_provider": "NOT_EVALUABLE (DISABLED_BY_DEFAULT_NO_PAID_API)",
            "mock_test_doubles": "WIRING_AND_SECURITY_ONLY",
        },
        production_readiness="BLOCKED",
        production_blockers=[
            "4/6 official regulatory PDFs AWAITING_OWNER_PDF (Bangladesh_Updated_NDC_2021.pdf, ECR_2023_Gazette_Official.pdf, GHG_Protocol_Corporate_Standard.pdf, GHG_Protocol_Scope2_Guidance.pdf)",
            "External LLM generation disabled / NOT_EVALUABLE without authorized provider terms",
            "Real Bangladesh utility bills (0 samples), Bangladesh grid primary sources + second approver, hosting memory, WORM storage, a running malware scanner, database roles on a real server",
        ],
    )
