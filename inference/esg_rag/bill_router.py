"""
HTTP layer for dynamic bill parameters (mounted under /api/esg). Thin: validation via Pydantic, rules in
bill_service. Documents are read locally (pdfplumber / Tesseract); nothing is sent to an external service.
"""
import hashlib
import os
import re
from typing import List, Literal, Optional

from fastapi import APIRouter, Response, Depends, File, Form, HTTPException, Path as PathParam, Query, UploadFile
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from . import bill_extract as bx
from . import bill_service
from . import doc_extraction_adapters as doc_intel
from . import document_reader
from . import document_store
from . import malware_scan
from . import document_preview
from .bills import OCRUnavailable
from .auth import Principal, require, require_admin_or_platform_operator, require_platform_operator
from .ratelimit import limited
from .database import get_db
from .demo import enforce_demo_upload_limits
from .ledger_models import ActivityRecord, Bill, BillParameter, BillProfile, EvidenceDocument, ReportingPeriod
from .ledger_router import Limit, Offset, _list, out, run

router = APIRouter(tags=["ESG Bills"])
MAX_UPLOAD_BYTES = 15 * 1024 * 1024
_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
_SAFE_FILENAME_RE = re.compile(r"[^A-Za-z0-9._-]+")


def _validate_upload_signature(data: bytes) -> bool:
    """Validate uploaded bytes against strict PDF/image magic-byte signatures."""
    if not data or len(data) < 5:
        return False
    if data[:5] == b"%PDF-":
        return True
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return True
    if data[:3] == b"\xff\xd8\xff":
        return True
    if data[:4] == b"RIFF" and len(data) >= 12 and data[8:12] == b"WEBP":
        return True
    if data[:4] in (b"II*\x00", b"MM\x00*"):
        return True
    return False


def _safe_download_name(filename: Optional[str], fallback: str = "bill.pdf") -> str:
    base = os.path.basename((filename or "").replace("\\", "/")).strip()
    if len(base) > 65 and base[64] == "_" and _SHA256_RE.fullmatch(base[:64].lower()):
        base = base[65:]
    cleaned = _SAFE_FILENAME_RE.sub("_", base).strip("._")
    return (cleaned or fallback)[:120]


_DOCUMENT_TYPES = (
    (b"%PDF-", ".pdf", "application/pdf"),
    (b"\x89PNG\r\n\x1a\n", ".png", "image/png"),
    (b"\xff\xd8\xff", ".jpg", "image/jpeg"),
    (b"II*\x00", ".tif", "image/tiff"),
    (b"MM\x00*", ".tif", "image/tiff"),
)


def _download_type(data: bytes) -> tuple:
    """Extension and media type from the bytes, never from the uploaded name: an "invoice.hta" that starts with %PDF-
    is saved as invoice.pdf, so a polyglot cannot reach the user's desktop as something their OS would execute."""
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return ".webp", "image/webp"
    for magic, extension, media_type in _DOCUMENT_TYPES:
        if data.startswith(magic):
            return extension, media_type
    return ".bin", "application/octet-stream"


def scanned(data: bytes) -> str:
    """CLEAN or NOT_SCANNED. Infected files, and files that a required scanner did not answer for, go no further."""
    try:
        return malware_scan.scan(data)
    except malware_scan.ScanRefused as e:
        if e.code == "MALWARE_FOUND":
            raise HTTPException(422, "The malware scanner refused this file", headers={"X-Error-Code": e.code})
        raise HTTPException(503, "Uploads are closed: no malware scanner answers", headers={"X-Error-Code": e.code})


def _preview_response(content: bytes, page: int, source: str, document: Optional[dict]) -> Response:
    stored = (document or {}).get("pages") or []
    rotation = stored[page - 1].get("rotation", 0) if page <= len(stored) else 0
    try:
        preview = document_preview.render_page(content, page, source, rotation)
    except document_preview.PageNotFound:
        raise HTTPException(404, "No such page in this document")
    except document_preview.PreviewUnavailable:
        raise HTTPException(422, "This document cannot be previewed; download the original instead")
    except document_preview.PreviewBusy:
        raise HTTPException(503, "The preview renderer is busy; retry shortly", headers={"Retry-After": "5"})
    return Response(
        content=preview.png,
        media_type="image/png",
        headers={
            "X-Page-Count": str(preview.page_count),
            "X-Coord-Width": f"{preview.coord_width:.2f}",
            "X-Coord-Height": f"{preview.coord_height:.2f}",
            "Content-Security-Policy": "default-src 'none'; sandbox",
            "X-Content-Type-Options": "nosniff",
            "Cache-Control": "private, no-store",
        },
    )


def _original_response(content: bytes, filename: Optional[str]) -> Response:
    extension, media_type = _download_type(content)
    stem = os.path.splitext(_safe_download_name(filename, "document"))[0] or "document"
    return Response(content=content, media_type=media_type, headers={
        "X-Content-SHA256": hashlib.sha256(content).hexdigest(),
        "Content-Disposition": f'attachment; filename="{stem[:100]}{extension}"',
        "Content-Security-Policy": "sandbox",
        "X-Content-Type-Options": "nosniff",
        "Cache-Control": "private, no-store",
    })


def _extract_validated_sha256(bill: Bill) -> str:
    candidates = []
    if bill.filename and "_" in bill.filename:
        candidates.append(bill.filename.split("_", 1)[0])
    if getattr(bill, "document_sha256", None):
        candidates.append(bill.document_sha256)
    for cand in candidates:
        norm = (cand or "").strip().lower()
        if _SHA256_RE.fullmatch(norm):
            return norm
    raise HTTPException(404, "Source document not retained or invalid hash")


class YamlIn(BaseModel):
    yaml: str = Field(..., min_length=1, max_length=200_000)
    platform_wide: bool = False


class DocumentIn(BaseModel):
    # Text lines (manual entry, fixtures) or words with boxes from a local reader (pdf_text / ocr).
    source: Literal["pdf_text", "ocr", "manual"] = "manual"
    pages: List[dict] = Field(..., min_length=1, max_length=bill_service.MAX_PAGES)


class BillIn(BaseModel):
    facility_id: str
    filename: Optional[str] = Field(None, max_length=255)
    profile_id: Optional[str] = None  # a person routing the bill; otherwise APPROVED profiles are detected
    document: DocumentIn


class EnterValueIn(BaseModel):
    parameter_key: str = Field(..., max_length=100)
    value: str = Field(..., min_length=1, max_length=200)
    unit: Optional[str] = Field(None, max_length=30)
    group_index: str = Field("", max_length=200)
    comment: Optional[str] = Field(None, max_length=2000)


class ReviewValueIn(BaseModel):
    value: Optional[str] = Field(None, max_length=200)
    unit: Optional[str] = Field(None, max_length=30)
    comment: Optional[str] = Field(None, max_length=2000)


class MapIn(BaseModel):
    parameter_key: str = Field(..., max_length=100)
    group_index: str = Field("", max_length=200)


class AssignIn(BaseModel):
    profile_id: str


class PostIn(BaseModel):
    period_id: str
    separate_supply: bool = False  # a person states: this connection does not stand behind another recorded meter


def _bill_out(detail) -> dict:
    return {**out(detail["bill"]), "document": None, "values": [out(v) for v in detail["values"]]}


@router.post("/bill-parameters", status_code=201)
def load_parameters(body: YamlIn, p: Principal = Depends(require_admin_or_platform_operator()), db: Session = Depends(get_db)):
    return [out(r) for r in run(bill_service.load_parameters, db, p, body.yaml, body.platform_wide)]


@router.post("/bill-parameters/{row_id}/approve")
def approve_parameter(row_id: str, p: Principal = Depends(require_admin_or_platform_operator()), db: Session = Depends(get_db)):
    return out(run(bill_service.approve_definition, db, p, BillParameter, row_id))


@router.get("/bill-parameters")
def list_parameters(key: Optional[str] = None, status: Optional[str] = None, limit: int = Limit, offset: int = Offset,
                    p: Principal = Depends(require("read", facility=True)), db: Session = Depends(get_db)):
    q = db.query(BillParameter).filter(bill_service._visible(BillParameter, p))
    if key:
        q = q.filter(BillParameter.key == key)
    if status:
        q = q.filter(BillParameter.status == status)
    rows = q.order_by(BillParameter.key, BillParameter.version).limit(limit).offset(offset).all()
    return {"total": q.count(), "items": [out(r) for r in rows]}


@router.post("/bill-profiles", status_code=201)
def load_profiles(body: YamlIn, p: Principal = Depends(require_admin_or_platform_operator()), db: Session = Depends(get_db)):
    return [{**out(r), "definition": None} for r in run(bill_service.load_profiles, db, p, body.yaml, body.platform_wide)]


@router.post("/bill-profiles/load-repository", status_code=201)
def load_repository(p: Principal = Depends(require_platform_operator()), db: Session = Depends(get_db)):
    """Platform operators: load the repository's parameters and seed profiles as platform-wide DRAFT versions."""
    return run(bill_service.load_repository_definitions, db, p)


@router.post("/bill-profiles/{row_id}/approve")
def approve_profile(row_id: str, p: Principal = Depends(require_admin_or_platform_operator()), db: Session = Depends(get_db)):
    return {**out(run(bill_service.approve_definition, db, p, BillProfile, row_id)), "definition": None}


@router.get("/bill-profiles")
def list_profiles(status: Optional[str] = None, limit: int = Limit, offset: int = Offset,
                  p: Principal = Depends(require("read", facility=True)), db: Session = Depends(get_db)):
    q = db.query(BillProfile).filter(bill_service._visible(BillProfile, p))
    if status:
        q = q.filter(BillProfile.status == status)
    rows = q.order_by(BillProfile.profile_key, BillProfile.version).limit(limit).offset(offset).all()
    return {"total": q.count(), "items": [{**out(r), "definition": None} for r in rows]}


@router.post("/bills", status_code=201)
def create_bill(body: BillIn, p: Principal = Depends(require("write", facility=True)), db: Session = Depends(get_db)):
    try:
        doc = bx.document_from_layout(body.document.model_dump())
    except (ValueError, KeyError, TypeError) as e:
        raise HTTPException(422, f"Document: {e}")
    safe_name = _safe_download_name(body.filename, "bill.pdf") if body.filename else None
    bill = run(bill_service.create_bill, db, p, body.facility_id, doc, safe_name, body.profile_id)
    return _bill_out(run(bill_service.bill_detail, db, p, bill.id))


@router.post("/bills/upload", status_code=201)
def upload_bill(facility_id: str = Form(...), file: UploadFile = File(...), ocr: bool = Form(False),
                p: Principal = Depends(limited("upload", "write", facility=True)), db: Session = Depends(get_db)):
    """PDF text layer (pdfplumber) or local OCR (Tesseract ben+eng), read in memory: the file is not kept, its SHA-256
    and words are. A plain def, so parsing runs in the worker thread pool, not on the event loop."""
    run(bill_service.check_upload, db, p, facility_id)  # role and facility before any parsing
    data = file.file.read(MAX_UPLOAD_BYTES + 1)
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(413, "Bill files are limited to 15 MB")
    if not _validate_upload_signature(data):
        raise HTTPException(415, "Unsupported file format: only PDF, PNG, JPEG, TIFF, or WEBP utility bills are accepted")
    enforce_demo_upload_limits(db, p, len(data))
    scan_status = scanned(data)
    is_pdf = data[:5] == b"%PDF-"
    try:
        doc = document_reader.read(data, is_pdf, bill_service.MAX_PAGES, force_ocr=ocr)
    except document_reader.ReaderBusy:
        raise HTTPException(503, "Other documents are being read; retry shortly", headers={"Retry-After": "10", "X-Error-Code": "READER_BUSY"})
    except OCRUnavailable as e:
        raise HTTPException(422, f"OCR unavailable: {e}. Scanned bills require Tesseract (ben+eng). Please enter values manually via the intake wizard.")
    except document_reader.ReadFailed as e:  # say so, keep nothing
        raise HTTPException(422, "Could not read the document locally", headers={"X-Error-Code": e.code})
    file_sha256 = hashlib.sha256(data).hexdigest()
    # [COMMENTED OUT FOR PERSONAL REFERENCE — 12-char prefix matching risked spurious duplicate collisions]
    # prefix = file_sha256[:12]
    # existing = db.query(Bill).filter(
    #     Bill.organization_id == p.organization_id,
    #     Bill.filename.like(f"{prefix}_%")
    # ).first()
    existing = db.query(Bill).filter(
        Bill.organization_id == p.organization_id,
        Bill.filename.like(f"{file_sha256}_%")
    ).first()
    if existing:
        raise HTTPException(409, f"Duplicate bill: file already uploaded for this tenant as bill {existing.id}")
    safe_base = _safe_download_name(file.filename, "bill.pdf")
    name = f"{file_sha256}_{safe_base}"[:255]
    kept = document_store.is_retention_enabled()
    bill = run(bill_service.create_bill, db, p, facility_id, doc, name, evidence={
        "origin": "guided_intake", "scan_status": scan_status, "media_type": _download_type(data)[1], "size_bytes": len(data),
        "file_status": "RETAINED" if kept else "NOT_RETAINED"})
    if kept:
        document_store.save_document(p.organization_id, data, file_sha256)
        run(bill_service.log_document_retention, db, p, bill.id, file_sha256)
    return _bill_out(run(bill_service.bill_detail, db, p, bill.id))


@router.get("/bills")
def list_bills(facility_id: Optional[str] = None, status: Optional[str] = None, limit: int = Limit,
               offset: int = Offset, p: Principal = Depends(require("read", facility=True)), db: Session = Depends(get_db)):
    filters = [c for c in (Bill.facility_id == facility_id if facility_id else None,
                           Bill.status == status if status else None) if c is not None]
    listing = _list(db, Bill, p, limit, offset, *filters, order=Bill.created_at.desc())
    return {**listing, "items": [{**b, "document": None} for b in listing["items"]]}


@router.get("/bills/{bill_id}")
def get_bill(bill_id: str, p: Principal = Depends(require("read", facility=True)), db: Session = Depends(get_db)):
    record = db.query(EvidenceDocument.id).filter_by(organization_id=p.organization_id, bill_id=bill_id).scalar()
    return {**_bill_out(run(bill_service.bill_detail, db, p, bill_id)), "evidence_document_id": record}


@router.get("/bills/{bill_id}/gaps")
def get_bill_gaps(bill_id: str, p: Principal = Depends(require("read", facility=True)), db: Session = Depends(get_db)):
    """Structured gap analysis, low confidence fields, and calculation blockers for a bill."""
    return run(bill_service.bill_gaps, db, p, bill_id)


@router.post("/bills/{bill_id}/values", status_code=201)
def enter_bill_value(bill_id: str, body: EnterValueIn, p: Principal = Depends(require("write", facility=True)), db: Session = Depends(get_db)):
    """Enter a value for a missing field without an extracted row."""
    return out(run(bill_service.enter_value, db, p, bill_id, body.parameter_key, body.value,
                   body.unit, body.group_index, body.comment))


@router.post("/bill-values/{value_id}/map")
def map_value(value_id: int, body: MapIn, p: Principal = Depends(require("write", facility=True)), db: Session = Depends(get_db)):
    return out(run(bill_service.map_value, db, p, value_id, body.parameter_key, body.group_index))


@router.post("/bill-values/{value_id}/{action}")
def review_value(value_id: int, action: Literal["confirm", "correct", "reject"], body: ReviewValueIn = ReviewValueIn(),
                 p: Principal = Depends(require("write", facility=True)), db: Session = Depends(get_db)):
    return out(run(bill_service.review_value, db, p, value_id, action, body.value, body.unit, body.comment))


@router.post("/bills/{bill_id}/assign-profile")
def assign_profile(bill_id: str, body: AssignIn, p: Principal = Depends(require("write", facility=True)), db: Session = Depends(get_db)):
    bill = run(bill_service.assign_profile, db, p, bill_id, body.profile_id)
    return _bill_out(run(bill_service.bill_detail, db, p, bill.id))


@router.post("/bills/{bill_id}/post", status_code=201)
def post_bill(bill_id: str, body: PostIn, p: Principal = Depends(require("write", facility=True)), db: Session = Depends(get_db)):
    return [out(r) for r in run(bill_service.post_bill, db, p, bill_id, body.period_id, body.separate_supply)]


@router.get("/bill-analysis")
def bill_analysis(keys: str = Query(..., max_length=2000), group_by: str = Query("", max_length=200),
                  grain: Literal["month", "fiscal_year"] = "month", p: Principal = Depends(require("read", facility=True)),
                  db: Session = Depends(get_db)):
    """Aggregate any confirmed parameter, base or derived: ?keys=energy.kwh.register&group_by=facility,band."""
    key_list = [k.strip() for k in keys.split(",") if k.strip()]
    dims = [d.strip() for d in group_by.split(",") if d.strip()]
    return run(bill_service.analyse, db, p, key_list, dims, grain)


@router.get("/bills/{bill_id}/document")
def get_bill_document(bill_id: str, p: Principal = Depends(require("read", facility=True)), db: Session = Depends(get_db)):
    """Download or view retained source PDF with SHA-256 header."""
    bill = run(bill_service._get, db, Bill, p, bill_id)
    # file_sha256 = bill.filename.split("_")[0] if bill.filename and "_" in bill.filename else bill.document_sha256  # [COMMENTED OUT FOR PERSONAL REFERENCE — unvalidated split allowed arbitrary prefix/filename]
    file_sha256 = _extract_validated_sha256(bill)
    content = document_store.read_document(p.organization_id, file_sha256)
    if not content:
        raise HTTPException(404, "Source document not retained or deleted")
    run(bill_service.log_document_read, db, p, bill.id, hashlib.sha256(content).hexdigest())
    return _original_response(content, _safe_download_name(bill.filename, "bill"))


@router.get("/bills/{bill_id}/document/pages/{page}")
def get_bill_document_page(bill_id: str, page: int = PathParam(..., ge=1, le=bill_service.MAX_PAGES),
                           p: Principal = Depends(limited("preview", "read", facility=True)), db: Session = Depends(get_db)):
    """One page of the retained source document as a newly rendered PNG, for the Evidence Vault preview. The original
    bytes never reach the browser as a viewable document (see document_preview); download stays on /document."""
    bill = run(bill_service._get, db, Bill, p, bill_id)
    file_sha256 = _extract_validated_sha256(bill)
    content = document_store.read_document(p.organization_id, file_sha256)
    if not content:
        raise HTTPException(404, "Source document not retained or deleted")
    response = _preview_response(content, page, bill.source, bill.document)
    run(bill_service.log_document_read, db, p, bill.id, hashlib.sha256(content).hexdigest())
    return response


@router.delete("/bills/{bill_id}/document", status_code=200)
def delete_bill_document(bill_id: str, p: Principal = Depends(require("write")), db: Session = Depends(get_db)):
    """Hard-delete retained source document unless linked to a LOCKED or RESTATED reporting period."""
    bill = run(bill_service._get, db, Bill, p, bill_id)
    locked_link = (
        db.query(ActivityRecord.id)
        .join(ReportingPeriod, ReportingPeriod.id == ActivityRecord.period_id)
        .filter(
            ActivityRecord.organization_id == p.organization_id,
            ReportingPeriod.status.in_(("LOCKED", "RESTATED")),
            (
                (ActivityRecord.source_document_id == bill.id)
                | (ActivityRecord.idempotency_key.like(f"bill:{bill.id}:%"))
                | (ActivityRecord.source_ref.like(f"bill {bill.id} %"))
            ),
        )
        .first()
    )
    if locked_link:
        raise HTTPException(
            409,
            "Cannot delete source document linked to a LOCKED or RESTATED reporting period",
        )
    file_sha256 = _extract_validated_sha256(bill)
    deleted = document_store.delete_document(p.organization_id, file_sha256)
    if not deleted:
        raise HTTPException(404, "Source document not found or already deleted")
    db.query(EvidenceDocument).filter(EvidenceDocument.organization_id == p.organization_id, EvidenceDocument.sha256 ==
                                      file_sha256).update({"file_status": "DELETED"})
    run(bill_service.log_document_delete, db, p, bill.id, file_sha256)
    return {"deleted": True, "sha256": file_sha256}


class BillEstimateIn(BaseModel):
    allow_provisional: bool = False
    boundary_method: str = "operational_control"


@router.post("/bills/{bill_id}/estimate")
def estimate_bill_emissions(bill_id: str, body: Optional[BillEstimateIn] = None,
                            p: Principal = Depends(require("read", facility=True)), db: Session = Depends(get_db)):
    """Indicative carbon footprint calculation for a bill (solo users / screening).
    Deterministic Python calculation on confirmed/corrected/entered values.
    Does NOT mutate the ledger or create approved records."""
    allow_provisional = body.allow_provisional if body else False
    boundary_method = body.boundary_method if body else "operational_control"
    return run(bill_service.estimate_bill, db, p, bill_id,
               allow_provisional=allow_provisional, boundary_method=boundary_method)


@router.get("/document-intelligence/status")
def get_doc_intelligence_status(p: Principal = Depends(require("read", facility=True))):
    """Read-only feature availability and model readiness registry for Evidence Vault."""
    return doc_intel.get_document_intelligence_status().model_dump()


@router.get("/bills/{bill_id}/extraction-suggestions")
def get_bill_extraction_suggestions(
    bill_id: str,
    method: Optional[str] = Query(None, max_length=80),
    p: Principal = Depends(require("read", facility=True)),
    db: Session = Depends(get_db),
):
    """Read-only, tenant-scoped document intelligence proposals for Evidence Vault review.
    Every returned field is strictly unverified (`human_verification_status='unverified'`);
    this endpoint NEVER mutates bill values, ledger activities, or approvals."""
    if method is not None and method not in doc_intel.ADAPTERS:
        raise HTTPException(
            422,
            f"Unsupported extraction method '{method}'. Allowed: {', '.join(sorted(doc_intel.ADAPTERS))}",
        )
    bill = run(bill_service._get, db, Bill, p, bill_id)
    chosen = method or doc_intel.DEFAULT_METHOD
    if not bill.document or not isinstance(bill.document, dict) or not bill.document.get("pages"):
        return doc_intel.DocumentExtractionResult(
            status="unavailable",
            extraction_method=chosen,
            extraction_version="1.0.0",
            document_sha256=(bill.document_sha256 or "0" * 64)[:64],
            profile_key=bill.profile_key,
            warnings=["DOCUMENT_WORDS_UNAVAILABLE: no local text/OCR layer retained for this bill"],
        ).model_dump()
    try:
        doc = bx.document_from_layout(bill.document)
    except (ValueError, KeyError, TypeError):
        return doc_intel.DocumentExtractionResult(
            status="failed",
            extraction_method=chosen,
            extraction_version="1.0.0",
            document_sha256=(bill.document_sha256 or "0" * 64)[:64],
            profile_key=bill.profile_key,
            warnings=["DOCUMENT_LAYER_INVALID: stored text/OCR layer could not be parsed"],
        ).model_dump()
    profile = db.get(BillProfile, bill.profile_id) if bill.profile_id else None
    result = doc_intel.extract_document_suggestions(
        organization_id=p.organization_id,
        bill_id=bill.id,
        document_sha256=(bill.document_sha256 or "0" * 64)[:64],
        doc=doc,
        profile_def=profile.definition if profile else None,
        profile_key=bill.profile_key,
        method=chosen,
    )
    return result.model_dump()
