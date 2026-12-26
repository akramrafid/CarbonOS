import json
import os
import threading
import time
import datetime
import hashlib
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, Body
from fastapi.concurrency import run_in_threadpool
from fastapi.exceptions import RequestValidationError
from fastapi.responses import Response
from sqlalchemy import and_, or_
from sqlalchemy.orm import Session
from typing import List, Optional, Dict, Any

from .database import get_db
from .models import ESGDocument, ESGChunk, ESGQueryLog, EmissionFactorRecord, ESGOrganization, ESGMembership, generate_uuid
from .schemas import (
    QueryRequest,
    QueryResponse,
    IngestResponse,
    ExtractionResponse,
    Citation,
    OrganizationCreate,
)
from . import tenancy
from .auth import Identity, Principal, bind_identity, canonicalize_email, get_identity, require
from .ratelimit import limited
from .ledger import audit
from .config import CORPUS_TENANT_DOCS, CORPUS_REGULATORY, CORPUS_EMISSION_FACTORS, GLOBAL_CORPUS_OWNER
from .demo import enforce_demo_upload_limits
from .ingest import ingest_document, IngestRejected, MAX_UPLOAD_BYTES
from .retriever import retrieve
from .generator import generate_answer
from .factor_qa import detect_factor_intent, query_factor_registry, format_factor_qa_response
from .extractor import extract_footprint_from_text, detect_all_utility_segments

router = APIRouter(prefix="/api/esg", tags=["ESG RAG Intelligence"])

# [COMMENTED OUT FOR PERSONAL REFERENCE — moved to config.py]
# GLOBAL_CORPUS_OWNER = {CORPUS_REGULATORY: "global_regulatory", CORPUS_EMISSION_FACTORS: "global_ef"}


def _visible_documents(principal: Principal):
    return or_(
        and_(ESGDocument.tenant_id == principal.organization_id, ESGDocument.corpus == CORPUS_TENANT_DOCS),
        *(and_(ESGDocument.tenant_id == owner, ESGDocument.corpus == corpus)
          for corpus, owner in GLOBAL_CORPUS_OWNER.items()),
    )


async def _read_upload(file: UploadFile) -> bytes:
    content = await file.read(MAX_UPLOAD_BYTES + 1)
    if len(content) > MAX_UPLOAD_BYTES:
        raise HTTPException(413, f"File exceeds {MAX_UPLOAD_BYTES} bytes")
    return content


def _ingest(db: Session, content: bytes, filename: str, corpus: str, tenant_id: str):
    try:
        return ingest_document(db=db, file_bytes=content, filename=filename, corpus=corpus, tenant_id=tenant_id)
    except IngestRejected as e:
        raise HTTPException(422, str(e))

def _assess_corpus_grounding(
    citations_data: List[Dict[str, Any]],
    requested_corpus: str,
    is_demo: bool,
    insufficient_data: bool,
) -> tuple:
    """Classify citation provenance so regulatory answers never masquerade as official gazette text."""
    if insufficient_data or not citations_data:
        warn = None
        if not is_demo and requested_corpus in (CORPUS_REGULATORY, CORPUS_EMISSION_FACTORS, "all"):
            warn = (
                "No verified verbatim regulatory or emission-factor PDFs matched this query. "
                "Platform operators should index SHA-256 verified official PDFs via the official corpus pipeline."
            )
        return "INSUFFICIENT_EVIDENCE", warn

    summary_label = "CarbonOS summary (not the official text)"
    has_summary = False
    has_official = False
    all_tenant = True
    for c in citations_data:
        src = str(c.get("source") or "")
        sec = str(c.get("section") or "")
        status = str(c.get("source_status") or "")
        is_summary = (src == summary_label)
        is_tenant = (sec == f"Corpus: {CORPUS_TENANT_DOCS}")
        if not is_tenant:
            all_tenant = False
        if is_summary:
            has_summary = True
        elif not is_tenant and (bool(c.get("file_sha256")) or status in ("OFFICIAL_VERBATIM", "APPROVED", "VERIFIED")):
            has_official = True

    if all_tenant:
        return "TENANT_DOCUMENTS_ONLY", None
    if has_official and not has_summary:
        return "OFFICIAL_VERBATIM", None
    if has_official and has_summary:
        return (
            "MIXED_OFFICIAL_AND_SUMMARY",
            "Response combines official verbatim PDFs with non-official CarbonOS summary passages. "
            "Verify every regulatory claim directly against the official PDF.",
        )
    if has_summary:
        return (
            "SUMMARY_ONLY_NOT_OFFICIAL",
            "Retrieved passages are non-official CarbonOS summaries (not verbatim regulatory text). "
            "Confirm against official gazettes or primary standards before reporting.",
        )
    return "UNREVIEWED_SOURCES", None



@router.post("/organizations", status_code=201)
def create_organization(
    body: OrganizationCreate,
    identity: Identity = Depends(get_identity),
    db: Session = Depends(get_db),
):
    """Create a tenant organization; the caller becomes its owner."""
    if identity.is_demo:
        raise HTTPException(403, "Demo identities cannot provision new persistent organizations")
    if os.getenv("ESG_ENV") == "production" and body.is_demo:
        raise HTTPException(403, "Demo organizations cannot be created in production")
    org = ESGOrganization(id=generate_uuid(), name=body.name.strip(), is_demo=body.is_demo, created_by_sub=identity.sub)
    bind_identity(db, identity)
    tenancy.enter(db, org.id)
    db.add(org)
    db.flush()
    db.add(ESGMembership(
        organization_id=org.id,
        user_sub=identity.sub,
        role="org_owner",
        verified_email=identity.verified_email,
        canonical_email=canonicalize_email(identity.verified_email),
    ))
    db.commit()
    return {"id": org.id, "name": org.name, "is_demo": org.is_demo, "role": "org_owner"}


@router.get("/me")
def whoami(identity: Identity = Depends(get_identity)):
    """The caller's subject id (used by the UI for separation-of-duties hints; the API enforces it)."""
    return {"sub": identity.sub, "verified_email": identity.verified_email,
            "is_platform_operator": identity.is_platform_operator}


@router.get("/organizations")
def list_my_organizations(identity: Identity = Depends(get_identity), db: Session = Depends(get_db)):
    """Organizations the caller belongs to (for the organization switcher)."""
    bind_identity(db, identity)
    rows = (
        db.query(ESGMembership, ESGOrganization)
        .join(ESGOrganization, ESGOrganization.id == ESGMembership.organization_id)
        .filter(ESGMembership.user_sub == identity.sub, ESGOrganization.archived_at.is_(None))
        .order_by(ESGOrganization.name)
        .all()
    )
    return [{"id": o.id, "name": o.name, "is_demo": o.is_demo, "role": m.role, "facility_access": m.facility_access} for m, o in rows]

@router.get("/health")
def esg_health_check():
    """Health status of the ESG RAG subsystem."""
    return {
        "status": "healthy",
        "service": "CarbonOS ESG Multi-Corpus RAG",
        "version": "1.0.0",
        "corpora": ["regulatory", "emission_factors", "tenant_docs"],
        "timestamp": datetime.datetime.utcnow().isoformat()
    }

@router.get("/copilot/status")
def get_copilot_status(principal: Principal = Depends(require("read"))):
    """Report Phase 04B Climate Copilot retrieval readiness, corpus coverage, and fixed read-only tool allow-list."""
    from .copilot_tools import TIER_METHODS, build_copilot_readiness_state, configured_retrieval_tier
    from .ingest import describe_embedding
    # Never builds the index or loads a model just to report a status.
    tier = _LAZY_COPILOT[4] if _LAZY_COPILOT else configured_retrieval_tier()
    method, notice = _LAZY_COPILOT[2:4] if _LAZY_COPILOT else (TIER_METHODS[tier], None)
    info = describe_embedding() if tier == "r2" else {"model_name": "not used (sparse tier)", "is_fallback": False}
    from .corpus_governance import public_list
    return {**build_copilot_readiness_state(embedding_info=info, active_method=method, retrieval_tier=tier, retrieval_notice=notice).model_dump(),
            "sources": public_list(bool(principal.is_demo))}


_LAZY_COPILOT = None  # (retriever, coverage, method, notice, tier)
_LAZY_COPILOT_LOCK = threading.Lock()  # the first questions arrive in several threads; the index is built once


def _get_lazy_copilot_retriever():
    """The sparse tier (default) never loads the dense model; ESG_COPILOT_RETRIEVAL_TIER=r2 asks for it."""
    global _LAZY_COPILOT
    with _LAZY_COPILOT_LOCK:
        if _LAZY_COPILOT is None:
            from .bilingual_retrieval import BilingualCorpusRetriever
            from .copilot_tools import active_retrieval_method, configured_retrieval_tier
            from .corpus_ingestion import build_default_registry
            reg, cov = build_default_registry(include_official=True, include_demo=True)
            tier = configured_retrieval_tier()
            fast = os.getenv("ESG_FAST_EMBEDDING", "").strip().lower() in ("1", "true", "yes")
            retriever = BilingualCorpusRetriever(reg, use_dense_model=tier == "r2" and not fast)
            method, notice = active_retrieval_method(tier, retriever.embedding_info if tier == "r2" else None)
            _LAZY_COPILOT = (retriever, cov, method, notice, tier)
    return _LAZY_COPILOT


@router.post("/copilot/ask")
def copilot_ask(
    request: QueryRequest,
    principal: Principal = Depends(limited("ai", "read")),
    db: Session = Depends(get_db),
):
    """
    Phase 04B strictly read-only Climate Copilot endpoint returning a typed AdvisoryAnswerEnvelope
    with server-resolved citations, atomic claims, explicit refusal reasons, and bounded tool traces.
    Never modifies database state or trusts model/query arguments for tenant identity.
    """
    from .copilot_tools import run_bounded_copilot_turn
    retriever, coverage, method, notice, tier = _get_lazy_copilot_retriever()
    envelope = run_bounded_copilot_turn(
        query=request.query,
        principal=principal,
        db=db,
        retriever=retriever,
        coverage=coverage,
        retrieval_method=method,
        corpus_filter=request.corpus or "all",
        document_ids=request.document_ids,
        reporting_period_id=request.reporting_period_id,
        top_k=request.top_k or 5,
        official_only=bool(request.official_only),
    )
    payload = envelope.model_dump()
    payload["query_id"] = envelope.request_id
    payload["query"] = request.query
    payload["corpus"] = request.corpus or "all"
    payload["model_used"] = "carbonos-policy-guard" if envelope.insufficient_data else "deterministic-extractive-fallback"
    payload["answer_mode"] = "retrieval_only"
    payload["retrieval_tier"], payload["retrieval_notice"] = tier, notice
    payload["corpus_grounding_status"] = (
        "INSUFFICIENT_EVIDENCE"
        if envelope.insufficient_data
        else (
            "OFFICIAL_VERBATIM"
            if (envelope.citations and all(c.namespace == "official" for c in envelope.citations))
            else ("TENANT_DOCUMENTS_ONLY" if (envelope.citations and all(c.namespace == "tenant_private" for c in envelope.citations)) else "SUMMARY_ONLY_NOT_OFFICIAL")
        )
    )
    return payload


@router.post("/query", response_model=QueryResponse)
def esg_query(
    request: QueryRequest,
    principal: Principal = Depends(limited("ai", "read")),
    db: Session = Depends(get_db)
):
    """
    Query the ESG RAG system across regulatory, emission factors, and the caller's tenant corpus.
    Returns grounded answers with source citations. Factor questions query structured registry first.
    Enforces Phase 04B deterministic policy guards, read-only tool routing, and server-side coverage metadata.
    """
    start_time = time.time()
    tenant_id = principal.organization_id

    from .context_assembler import detect_policy_block
    from .corpus_ingestion import inspect_official_manifest
    _, official_cov = inspect_official_manifest()
    coverage_dict = official_cov.model_dump()

    # Deterministic pre-retrieval security & read-only guard outside any model.
    # Preserves legacy /query untrusted-data prompt-delimiting tests while blocking secret exfil,
    # write/SQL/SSRF attempts, and compliance-certification bait immediately (full injection
    # short-circuit is additionally enforced on POST /api/esg/copilot/ask).
    pol_reason, pol_msg = detect_policy_block(request.query)
    if pol_reason == "permission_denied" or (pol_reason == "injection_blocked" and "secret" in (pol_msg or "").lower()):
        latency = round((time.time() - start_time) * 1000, 2)
        return QueryResponse(
            query_id=f"guard-{int(start_time * 1000)}",
            document_ids=request.document_ids,
            query=request.query,
            answer=pol_msg or "Request blocked by read-only Climate Copilot policy.",
            confidence=0.0,
            citations=[],
            corpus=request.corpus or "all",
            model_used="carbonos-policy-guard",
            insufficient_data=True,
            latency_ms=latency,
            answer_mode="retrieval_only",
            corpus_grounding_status="POLICY_GUARD_BLOCKED",
            refusal_reason=pol_reason,
            limitations=[
                "Climate Copilot is strictly read-only and blocks prompt-override, secret-exfiltration, write, and compliance-certification requests."
            ],
            source_coverage=coverage_dict,
            read_only_enforced=True,
        )

    if request.document_ids is not None:
        visible = db.query(ESGDocument.id).filter(
            _visible_documents(principal),
            ESGDocument.id.in_(request.document_ids),
        ).all()
        if {row[0] for row in visible} != set(request.document_ids):
            raise HTTPException(404, "Selected source documents not found")

        retrieval_res = retrieve(
            query=request.query,
            corpus=request.corpus or "all",
            tenant_id=tenant_id,
            top_k=request.top_k or 5,
            db=db,
            document_ids=request.document_ids,
        )
        # [COMMENTED OUT FOR PERSONAL REFERENCE — replaced with demo-aware budget check]
        # gen_res = generate_answer(request.query, retrieval_res)
        gen_res = generate_answer(request.query, retrieval_res, is_demo=principal.is_demo)
        latency = round((time.time() - start_time) * 1000, 2)
        citations_data = retrieval_res.get("citations", [])
        log = ESGQueryLog(
            tenant_id=tenant_id,
            corpus=request.corpus or "all",
            query_text=request.query,
            answer_text=gen_res["answer"],
            confidence=retrieval_res.get("best_score", 0.0),
            citations=citations_data,
            retrieved_chunk_ids=[c.chunk_id for c in retrieval_res.get("chunks", []) if getattr(c, "chunk_id", "")],
            latency_ms=latency,
            llm_model=gen_res.get("model_used", "unknown"),
            verified_by_audit=False,
        )
        db.add(log)
        db.flush()
        audit(db, principal, "evidence.query_scoped", "query", log.id, {"document_ids": request.document_ids})
        db.commit()
        model_used = gen_res.get("model_used", "retrieval-only")
        g_status, g_warn = _assess_corpus_grounding(
            citations_data, request.corpus or "all", principal.is_demo, gen_res.get("insufficient_data", False)
        )
        return QueryResponse(
            query_id=log.id,
            document_ids=request.document_ids,
            query=request.query,
            answer=gen_res["answer"],
            confidence=round(retrieval_res.get("best_score", 0.0), 3),
            citations=[Citation(**c) for c in citations_data],
            corpus=request.corpus or "all",
            model_used=model_used,
            insufficient_data=gen_res.get("insufficient_data", False),
            latency_ms=latency,
            answer_mode="retrieval_only" if model_used in ("retrieval-only", "carbonos-policy-guard") else "supported_synthesis",
            retrieval_method=retrieval_res.get("retrieval_method", "bm25_vector_rrf"),
            candidate_count=retrieval_res.get("candidate_count", 0),
            candidate_limit_reached=retrieval_res.get("candidate_limit_reached", False),
            corpus_grounding_status=g_status,
            corpus_warning=g_warn,
        )

    # 1. Check if user query is asking about an emission factor
    factor_intent = detect_factor_intent(request.query)
    if factor_intent:
        factor_info, status_cat = query_factor_registry(db, principal, factor_intent["activity_type"])
        retrieval_res = retrieve(
            query=request.query,
            corpus="emission_factors",
            tenant_id=tenant_id,
            top_k=request.top_k or 3,
            min_confidence=0.25
        )
        text_context = ""
        if retrieval_res.get("chunks"):
            top_c = retrieval_res["chunks"][0]
            text_context = f"> \"{top_c.content[:400]}...\"\n[Source: {top_c.filename}, Page {top_c.page}]"

        factor_ans = format_factor_qa_response(request.query, factor_info, status_cat, text_context)
        latency = round((time.time() - start_time) * 1000, 2)
        citations_data = retrieval_res.get("citations", [])

        # Log query
        log = ESGQueryLog(
            tenant_id=tenant_id,
            corpus="emission_factors",
            query_text=request.query,
            answer_text=factor_ans["answer"],
            confidence=1.0 if status_cat == "APPROVED" else (0.85 if status_cat == "PROVISIONAL" else 0.4),
            citations=citations_data,
            latency_ms=latency,
            llm_model="carbonos-factor-registry",
            # verified_by_audit=(status_cat == "APPROVED")  # [COMMENTED OUT FOR PERSONAL REFERENCE — AI Q&A response is not an external audit assurance]
            verified_by_audit=False
        )
        db.add(log)
        db.commit()

        f_insuff = (status_cat == "NOT_FOUND" and not retrieval_res.get("chunks"))
        g_status, g_warn = (
            ("APPROVED_FACTOR_REGISTRY", None) if status_cat == "APPROVED"
            else ("PROVISIONAL_FACTOR_REGISTRY", "Factor is provisional and awaits independent dual-control approval.")
            if status_cat == "PROVISIONAL"
            else _assess_corpus_grounding(citations_data, "emission_factors", principal.is_demo, f_insuff)
        )
        return QueryResponse(
            query_id=log.id,
            query=request.query,
            answer=factor_ans["answer"],
            confidence=1.0 if status_cat == "APPROVED" else (0.85 if status_cat == "PROVISIONAL" else 0.4),
            citations=[Citation(**c) for c in citations_data],
            corpus="emission_factors",
            model_used="carbonos-factor-registry",
            insufficient_data=f_insuff,
            latency_ms=latency,
            corpus_grounding_status=g_status,
            corpus_warning=g_warn,
        )

    # 2. General methodology / regulatory query
    retrieval_res = retrieve(
        query=request.query,
        corpus=request.corpus or "all",
        tenant_id=tenant_id,
        top_k=request.top_k or 5
    )

    if retrieval_res.get("insufficient_data"):
        latency = round((time.time() - start_time) * 1000, 2)
        honest_answer = (
            f"I cannot find guidance on '{request.query}' in the verified corpus. "
            f"Please refer to your regulatory authority or enter the value manually in the ESG workspace (/platform/esg)."
        )
        log = ESGQueryLog(
            tenant_id=tenant_id,
            corpus=request.corpus or "all",
            query_text=request.query,
            answer_text=honest_answer,
            confidence=round(retrieval_res.get("best_score", 0.0), 3),
            citations=[],
            latency_ms=latency,
            llm_model="carbonos-policy-guard",
            verified_by_audit=False
        )
        db.add(log)
        db.commit()
        g_status, g_warn = _assess_corpus_grounding([], request.corpus or "all", principal.is_demo, True)
        return QueryResponse(
            query_id=log.id,
            query=request.query,
            answer=honest_answer,
            confidence=round(retrieval_res.get("best_score", 0.0), 3),
            citations=[],
            corpus=request.corpus or "all",
            model_used="carbonos-policy-guard",
            insufficient_data=True,
            latency_ms=latency,
            corpus_grounding_status=g_status,
            corpus_warning=g_warn,
        )

    # 3. Generate grounded answer
    # [COMMENTED OUT FOR PERSONAL REFERENCE — replaced with demo-aware budget check]
    # gen_res = generate_answer(request.query, retrieval_res)
    gen_res = generate_answer(request.query, retrieval_res, is_demo=principal.is_demo)
    latency = round((time.time() - start_time) * 1000, 2)
    citations_data = retrieval_res.get("citations", [])

    log = ESGQueryLog(
        tenant_id=tenant_id,
        corpus=request.corpus or "all",
        query_text=request.query,
        answer_text=gen_res["answer"],
        confidence=retrieval_res.get("best_score", 0.0),
        citations=citations_data,
        retrieved_chunk_ids=[c.chunk_id for c in retrieval_res.get("chunks", []) if getattr(c, "chunk_id", "")],
        latency_ms=latency,
        llm_model=gen_res.get("model_used", "unknown"),
        verified_by_audit=False
    )
    db.add(log)
    db.commit()

    model_used = gen_res.get("model_used", "gemini")
    g_status, g_warn = _assess_corpus_grounding(
        citations_data, request.corpus or "all", principal.is_demo, gen_res.get("insufficient_data", False)
    )
    return QueryResponse(
        query_id=log.id,
        query=request.query,
        answer=gen_res["answer"],
        confidence=round(retrieval_res.get("best_score", 0.0), 3),
        citations=[Citation(**c) for c in citations_data],
        corpus=request.corpus or "all",
        model_used=model_used,
        insufficient_data=gen_res.get("insufficient_data", False),
        latency_ms=latency,
        answer_mode="retrieval_only" if model_used in ("retrieval-only", "carbonos-policy-guard") else "supported_synthesis",
        corpus_grounding_status=g_status,
        corpus_warning=g_warn,
        refusal_reason="absent_evidence" if gen_res.get("insufficient_data", False) else "none",
        source_coverage=coverage_dict,
        generation_mode="deterministic_extractive_fallback" if model_used in ("retrieval-only", "carbonos-policy-guard") else "external_llm_provider",
        external_llm_status="DISABLED_OR_UNAVAILABLE" if model_used in ("retrieval-only", "carbonos-policy-guard") else "CONFIGURED_AUTHORIZED",
        read_only_enforced=True,
    )

@router.post("/extract-footprint", response_model=ExtractionResponse)
async def extract_footprint(
    file: Optional[UploadFile] = File(None),
    raw_text: Optional[str] = Form(None, max_length=250_000),
    filename: Optional[str] = Form("pasted_text", max_length=255),
    principal: Principal = Depends(limited("upload", "write")),
    db: Session = Depends(get_db)
):
    """
    HEURISTIC QUICK ESTIMATOR (UNVERIFIED INPUTS):
    Extracts activity quantities (diesel, petrol, LPG, electricity, …) with source snippets from an
    uploaded document or pasted text. Results are REVIEW_REQUIRED inputs, never verified values.

    SYSTEM OF RECORD NOTE:
    For figures approved by two people,
    use the bill intake pipeline (`/api/esg/bills/*`) which enforces profile anchoring, OCR pre-processing,
    field gap detection, and deterministic Python ledger calculations.

    Returns 422 when nothing readable or extractable is found — it never substitutes sample data.
    """
    tenant_id = principal.organization_id
    doc_text = ""
    target_filename = filename or "pasted_text"
    document_id = None

    if file:
        content_bytes = await _read_upload(file)
        enforce_demo_upload_limits(db, principal, len(content_bytes))
        # Ingest document into the caller's tenant corpus so it's searchable via RAG
        result = await run_in_threadpool(_ingest, db, content_bytes, file.filename, CORPUS_TENANT_DOCS, tenant_id)
        target_filename = result.document.filename
        document_id = result.document.id
        doc_text = "\n".join([f"[Page {p['page']}] {p['text']}" for p in result.pages])
    elif raw_text and raw_text.strip():
        doc_text = raw_text[:200_000]
    else:
        raise HTTPException(422, "Provide a document or text to extract from")

    if not doc_text.strip():
        raise HTTPException(422, "No readable text found in the document (scanned PDFs need OCR, which is not supported yet). Enter values manually.")

    started = time.time()
    extracted = extract_footprint_from_text(doc_text)
    params = {k: float(v or 0) for k, v in extracted.get("parameters", {}).items()}
    if not any(params.values()):
        raise HTTPException(422, "No activity quantities were found in the document. Enter values manually.")

    log = ESGQueryLog(
        tenant_id=tenant_id,
        corpus=CORPUS_TENANT_DOCS,
        query_text=f"Extract activity data from {target_filename}",
        answer_text=extracted.get("summary", ""),
        confidence=extracted.get("overall_confidence") or 0.0,
        citations=[{"source": target_filename, "snippet": d.get("raw_snippet", "")} for d in extracted.get("details", [])],
        latency_ms=round((time.time() - started) * 1000, 2),
        llm_model=extracted.get("method", "regex"),
        verified_by_audit=False
    )
    db.add(log)
    db.commit()

    # Extracted values are inputs awaiting human review. No footprint is computed or stored here.
    return ExtractionResponse(
        filename=target_filename,
        document_id=document_id,
        tenant_id=tenant_id,
        parameters=params,
        details=extracted.get("details", []),
        overall_confidence=extracted.get("overall_confidence"),
        extraction_method=extracted.get("method", "regex"),
        extracted_at=datetime.datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC"),
        summary=extracted.get("summary", ""),
    )

@router.post("/ingest", response_model=IngestResponse)
async def ingest_file(
    file: UploadFile = File(...),
    corpus: str = Form(CORPUS_TENANT_DOCS),
    principal: Principal = Depends(limited("upload", "write")),
    db: Session = Depends(get_db)
):
    """
    Ingest a PDF, XLSX, CSV, TXT, MD or DOCX file into the caller's tenant corpus.
    Global corpora (regulatory, emission_factors) are writable only by platform operators.
    """
    if corpus == CORPUS_TENANT_DOCS:
        tenant_id = principal.organization_id
    elif corpus in GLOBAL_CORPUS_OWNER and principal.is_platform_operator:
        tenant_id = GLOBAL_CORPUS_OWNER[corpus]
    elif corpus in GLOBAL_CORPUS_OWNER:
        raise HTTPException(403, "Only platform operators may write global corpora")
    else:
        raise HTTPException(422, "Unknown corpus")

    content = await _read_upload(file)
    enforce_demo_upload_limits(db, principal, len(content))
    from .bill_router import scanned
    await run_in_threadpool(scanned, content)
    doc, _pages, duplicate = await run_in_threadpool(_ingest, db, content, file.filename, corpus, tenant_id)

    return IngestResponse(
        document_id=doc.id,
        filename=doc.filename,
        corpus=doc.corpus,
        chunks_created=doc.chunk_count,
        tenant_id=doc.tenant_id,
        duplicate=duplicate,
        message=(f"Document '{doc.filename}' was already ingested; existing record returned." if duplicate
                 else f"Document '{doc.filename}' processed and indexed.")
    )

@router.get("/emission-factors")
def get_emission_factors(
    category: Optional[str] = None,
    region: Optional[str] = "Bangladesh",
    include_retired: bool = False,
    principal: Principal = Depends(require("read")),
    db: Session = Depends(get_db)
):
    """
    Query the legacy emission factor table. Citations are as recorded and not yet independently validated.
    RETIRED rows (withdrawn, kept for audit) are left out unless include_retired is set.
    """
    query = db.query(EmissionFactorRecord)
    if not include_retired:
        query = query.filter((EmissionFactorRecord.status.is_(None)) | (EmissionFactorRecord.status != "RETIRED"))
    if category:
        query = query.filter(EmissionFactorRecord.category.ilike(f"%{category}%"))
    if region:
        query = query.filter(EmissionFactorRecord.region.ilike(f"%{region}%"))

    factors = query.all()
    return [
        {
            "id": f.id,
            "category": f.category,
            "fuel_or_activity": f.fuel_or_activity,
            "region": f.region,
            "factor_value": f.factor_value,
            "unit": f.unit,
            "source_citation": f.source_citation,
            "year": f.year,
            "confidence_rating": f.confidence_rating,
            "status": f.status or "ACTIVE",
            "status_reason": f.status_reason,
        }
        for f in factors
    ]

def _registry_passage(principal: Principal, document_id: str, chunk_id: str) -> dict:
    """A passage of the shared references, which are not in the database. The same rule as for a search decides who sees it."""
    from .bilingual_retrieval import _is_chunk_authorized
    from .copilot_tools import build_query_context, source_status
    chunk = next((c for c in _get_lazy_copilot_retriever()[0].registry.active_chunks()
                  if c.chunk_id == chunk_id and c.document_id == document_id), None)
    if chunk is None or chunk.namespace == "tenant_private" or not _is_chunk_authorized(chunk, build_query_context(principal)):
        raise HTTPException(404, "Source passage not found")
    return {"document_id": chunk.document_id, "chunk_id": chunk.chunk_id, "source": chunk.filename, "corpus": chunk.corpus,
            "page": chunk.page_number, "section": chunk.section_heading, "source_status": source_status(chunk),
            "content": chunk.verbatim_text, "content_sha256": chunk.chunk_sha256, "document_sha256": chunk.file_sha256}


@router.get("/documents/{document_id}/chunks/{chunk_id}")
def read_source_passage(
    document_id: str,
    chunk_id: str,
    principal: Principal = Depends(require("read")),
    db: Session = Depends(get_db),
):
    """Read one SQL-authorized indexed passage; source text is data, never executable HTML."""
    row = (
        db.query(ESGChunk, ESGDocument)
        .join(ESGDocument, ESGChunk.document_id == ESGDocument.id)
        .filter(ESGDocument.id == document_id, ESGChunk.id == chunk_id, _visible_documents(principal))
        .first()
    )
    if row is None:
        return _registry_passage(principal, document_id, chunk_id)
    chunk, document = row
    return {
        "document_id": document.id,
        "chunk_id": chunk.id,
        "source": document.filename,
        "corpus": document.corpus,
        "page": chunk.page_number,
        "section": chunk.section_title,
        "source_status": (document.meta_info or {}).get("source_status", "UNREVIEWED"),
        "content": chunk.content,
        "content_sha256": hashlib.sha256(chunk.content.encode()).hexdigest(),
        "document_sha256": document.checksum,
    }


@router.get("/documents")
def list_documents(
    corpus: Optional[str] = None,
    principal: Principal = Depends(require("read")),
    db: Session = Depends(get_db)
):
    """List the caller's tenant documents plus global corpora, with provenance."""
    q = db.query(ESGDocument).filter(_visible_documents(principal))
    if corpus:
        q = q.filter(ESGDocument.corpus == corpus)

    docs = q.order_by(ESGDocument.created_at.desc()).all()
    return [
        {
            "id": d.id,
            "filename": d.filename,
            "corpus": d.corpus,
            "chunk_count": d.chunk_count,
            "file_size": d.file_size,
            "created_at": d.created_at.isoformat() if d.created_at else None,
            "meta_info": d.meta_info
        }
        for d in docs
    ]

@router.get("/corpus/status")
def get_corpus_status(
    principal: Principal = Depends(require("read")),
    db: Session = Depends(get_db),
):
    """Report official verbatim PDF grounding readiness vs non-official summary coverage."""
    import json as _json
    from .config import get_chroma_persist_dir
    from .hybrid_retriever import is_agent_authored_excluded
    from .reembed_corpus import OFFICIAL_MANIFEST

    docs = db.query(ESGDocument).filter(_visible_documents(principal)).all()
    official_sql = []
    summary_sql_count = 0
    tenant_count = 0
    for d in docs:
        meta = d.meta_info or {}
        if d.corpus == CORPUS_TENANT_DOCS:
            tenant_count += 1
        elif meta.get("verbatim") is True or meta.get("is_official") is True:
            official_sql.append({
                "id": d.id,
                "filename": d.filename,
                "corpus": d.corpus,
                "chunk_count": d.chunk_count,
                "publisher": meta.get("publisher"),
                "year": meta.get("year"),
                "file_sha256": meta.get("file_sha256") or d.checksum,
            })
        else:
            summary_sql_count += 1

    manifest_entries = 0
    if OFFICIAL_MANIFEST.is_file():
        try:
            mdata = _json.loads(OFFICIAL_MANIFEST.read_text(encoding="utf-8"))
            manifest_entries = len(mdata.get("documents", []))
        except (OSError, ValueError):
            manifest_entries = 0

    official_indexed_chunks = 0
    summary_indexed_chunks = 0
    persist_dir = get_chroma_persist_dir()
    for c_name in (CORPUS_REGULATORY, CORPUS_EMISSION_FACTORS):
        fpath = os.path.join(persist_dir, f"fallback_{c_name}.json")
        if os.path.isfile(fpath):
            try:
                recs = _json.loads(open(fpath, "r", encoding="utf-8").read())
                for rec in recs:
                    meta = rec.get("metadata") or {}
                    if meta.get("verbatim") is True or meta.get("is_official") is True:
                        official_indexed_chunks += 1
                    else:
                        summary_indexed_chunks += 1
            except (OSError, ValueError, TypeError):
                pass

    ready = (len(official_sql) > 0) or (official_indexed_chunks > 0)
    return {
        "grounding_readiness": "READY_OFFICIAL_CORPUS" if ready else "NO_OFFICIAL_REGULATORY_PDFS_INDEXED",
        "agent_authored_excluded_for_caller": is_agent_authored_excluded(tenant_is_demo=principal.is_demo),
        "is_demo_workspace": bool(principal.is_demo),
        "official_sql_documents": len(official_sql),
        "official_indexed_chunks": official_indexed_chunks,
        "official_manifest_entries": manifest_entries,
        "summary_documents_count": summary_sql_count,
        "summary_indexed_chunks": summary_indexed_chunks,
        "tenant_documents_count": tenant_count,
        "official_documents": official_sql,
        "guidance": (
            "Official verbatim regulatory/emission-factor PDFs are indexed and active."
            if ready
            else "No verbatim official regulatory PDFs are currently indexed. Platform operators should place "
                 "official gazette/methodology PDFs with SHA-256 hashes in inference/esg_rag/corpus/official/manifest.json "
                 "or upload via the operator official PDF pipeline."
        ),
    }


@router.get("/audit-trail")
def get_audit_trail(
    limit: int = 15,
    principal: Principal = Depends(require("review")),
    db: Session = Depends(get_db)
):
    """Retrieve the caller's tenant log of recent RAG queries and extractions."""
    limit = max(1, min(limit, 100))
    logs = db.query(ESGQueryLog).filter(
        ESGQueryLog.tenant_id == principal.organization_id
    ).order_by(ESGQueryLog.created_at.desc()).limit(limit).all()

    return [
        {
            "id": l.id,
            "query": l.query_text,
            "answer": l.answer_text,
            "confidence": l.confidence,
            "citations": l.citations,
            "model_used": l.llm_model,
            "verified": l.verified_by_audit,
            "created_at": l.created_at.isoformat() if l.created_at else None
        }
        for l in logs
    ]

@router.get("/atlas-benchmark/run")
def run_atlas_benchmark(principal: Principal = Depends(require("read"))):
    """
    Run the ATLAS invoice extraction & classification benchmark suite.
    """
    from .atlas_benchmark import run_atlas_eval_suite
    return run_atlas_eval_suite()

@router.post("/detect-utility-segments")
def esg_detect_utility_segments(
    payload: Dict[str, Any] = Body(default={}),
    principal: Principal = Depends(require("read")),
):
    """
    Detects utility line items present in the text (power, gas, diesel, steam, water, …) and applies
    rule factors marked UNVERIFIED. Non-energy and exported/avoided items are listed separately and
    never netted into inventory totals. Output is REVIEW_REQUIRED.
    """
    raw_text = payload.get("raw_text", "")
    client_id = payload.get("client_id", None)
    return detect_all_utility_segments(raw_text, client_id=client_id)




# Ledger routes (facilities, periods, factors, activities, calculations, snapshots) share the /api/esg prefix.
from .ledger_router import router as _ledger_router  # noqa: E402
router.include_router(_ledger_router)
# Dynamic bill parameters: profiles, bills, long-form values, analysis.
from .bill_router import router as _bill_router  # noqa: E402
router.include_router(_bill_router)
from .evidence_router import router as _evidence_router  # noqa: E402
router.include_router(_evidence_router)
from .climate_router import router as _climate_router  # noqa: E402
router.include_router(_climate_router)
from .decarb_router import router as _decarb_router  # noqa: E402
router.include_router(_decarb_router)
from .compliance_router import router as _compliance_router, suppliers as _supplier_router  # noqa: E402
router.include_router(_compliance_router)
from .geo_router import router as _geo_router  # noqa: E402
router.include_router(_geo_router)
router.include_router(_supplier_router)
from .meter_router import router as _meter_router  # noqa: E402
router.include_router(_meter_router)
from .carbon_router import router as _carbon_router  # noqa: E402
router.include_router(_carbon_router)

from .members import router as _members_router  # noqa: E402
router.include_router(_members_router)

from .demo import router as _demo_router  # noqa: E402
router.include_router(_demo_router)


def plain_refusals(app) -> None:
    """Refuse a malformed request in plain ASCII and without repeating its values. The answer of the framework repeats them, and fails with an
    internal error when they contain half of a surrogate pair or NaN."""
    @app.exception_handler(RequestValidationError)
    async def refuse(_, exc):
        detail = [{"type": e["type"], "loc": e["loc"], "msg": e["msg"]} for e in exc.errors()]
        return Response(json.dumps({"detail": detail}), 422, media_type="application/json")
