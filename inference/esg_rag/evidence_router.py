"""HTTP layer for source documents (mounted under /api/esg). Rules are in evidence_service."""
import datetime as dt
import hashlib
from typing import Literal, Optional

from fastapi import APIRouter, Depends, File, HTTPException, Path, UploadFile
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from . import document_store, evidence_service as es
from .auth import Principal, require
from .bill_router import (MAX_UPLOAD_BYTES, _download_type, _original_response, _preview_response, _safe_download_name,
                          _validate_upload_signature, scanned)
from .database import get_db
from .demo import enforce_demo_upload_limits
from .ledger import audit
from .ledger_models import DOCUMENT_SENSITIVITY, DOCUMENT_STATUSES, DOCUMENT_TYPES, Bill, EvidenceDocument
from .ledger_router import Limit, Offset, _list, out, run
from .ratelimit import limited

router = APIRouter(tags=["ESG Evidence"])
DocumentType, Status, Sensitivity = Literal[DOCUMENT_TYPES], Literal[DOCUMENT_STATUSES], Literal[DOCUMENT_SENSITIVITY]


class DocumentIn(BaseModel):
    document_type: DocumentType
    facility_id: Optional[str] = Field(None, max_length=36)
    sensitivity: Sensitivity = "confidential"
    source_note: Optional[str] = Field(None, max_length=500)
    period_start: Optional[dt.date] = None
    period_end: Optional[dt.date] = None
    supersedes_id: Optional[str] = Field(None, max_length=36)


class DecisionIn(BaseModel):
    comment: Optional[str] = Field(None, max_length=2000)


def _row(doc: EvidenceDocument) -> dict:
    return {**out(doc), "pages": None}


@router.get("/evidence-documents")
def list_documents(status: Optional[Status] = None, document_type: Optional[DocumentType] = None,
                   facility_id: Optional[str] = None, limit: int = Limit, offset: int = Offset,
                   p: Principal = Depends(require("read", facility=True)), db: Session = Depends(get_db)):
    filters = [column == value for column, value in ((EvidenceDocument.status, status), (EvidenceDocument.document_type, document_type),
                                                     (EvidenceDocument.facility_id, facility_id)) if value]
    listing = _list(db, EvidenceDocument, p, limit, offset, *filters, order=(EvidenceDocument.created_at.desc(), EvidenceDocument.id))
    bills = [d["bill_id"] for d in listing["items"] if d["bill_id"]]
    posted = dict(db.query(Bill.id, Bill.posted_at).filter(Bill.organization_id == p.organization_id, Bill.id.in_(bills)).all())
    return {**listing, "items": [{**d, "pages": None, "posted_at": posted.get(d["bill_id"])} for d in listing["items"]]}


@router.post("/evidence-documents", status_code=201)
def create_document(body: DocumentIn, p: Principal = Depends(limited("upload", "write", facility=True)), db: Session = Depends(get_db)):
    """Step one of an upload: what the document is. It stays a DRAFT until its file arrives."""
    return _row(run(es.create, db, p, body.model_dump()))


@router.post("/evidence-documents/{evidence_id}/file", status_code=202)
def attach_file(evidence_id: str, file: UploadFile = File(...), p: Principal = Depends(limited("upload", "write", facility=True)),
                db: Session = Depends(get_db)):
    """Step two: the file. It is checked, stored and queued; the reading service reads it in a process of its own."""
    run(es._get, db, EvidenceDocument, p, evidence_id)
    data = file.file.read(MAX_UPLOAD_BYTES + 1)
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(413, "Files are limited to 15 MB", headers={"X-Error-Code": "FILE_TOO_LARGE"})
    if not _validate_upload_signature(data):
        raise HTTPException(415, "Only PDF, PNG, JPEG, TIFF and WEBP files are accepted", headers={"X-Error-Code": "FILE_TYPE"})
    enforce_demo_upload_limits(db, p, len(data))
    name = _safe_download_name(file.filename, "document")
    return _row(run(es.attach, db, p, evidence_id, data, name, _download_type(data)[1], scanned(data)))


@router.get("/evidence-documents/{evidence_id}")
def get_document(evidence_id: str, p: Principal = Depends(require("read", facility=True)), db: Session = Depends(get_db)):
    found = run(es.detail, db, p, evidence_id)
    return {**found, "document": _row(found["document"])}


@router.post("/evidence-documents/{evidence_id}/{decision}")
def decide(evidence_id: str, decision: Literal["approve", "reject", "archive"], body: DecisionIn = DecisionIn(),
           p: Principal = Depends(require("read", facility=True)), db: Session = Depends(get_db)):
    return _row(run(es.decide, db, p, evidence_id, decision, body.comment))


def _file(db, p, evidence_id: str) -> tuple:
    doc = run(es._get, db, EvidenceDocument, p, evidence_id)
    content = document_store.read_document(p.organization_id, doc.sha256) if doc.sha256 else None
    if not content:
        raise HTTPException(404, "The original file is not stored")
    audit(db, p, "evidence_document.read", "evidence_document", doc.id, {"sha256": hashlib.sha256(content).hexdigest()})
    return doc, content


@router.get("/evidence-documents/{evidence_id}/file")
def get_file(evidence_id: str, p: Principal = Depends(require("read", facility=True)), db: Session = Depends(get_db)):
    doc, content = _file(db, p, evidence_id)
    db.commit()
    return _original_response(content, doc.filename)


@router.get("/evidence-documents/{evidence_id}/file/pages/{page}")
def get_page(evidence_id: str, page: int = Path(..., ge=1, le=es.MAX_PAGES), p: Principal = Depends(limited("preview", "read", facility=True)),
             db: Session = Depends(get_db)):
    """One page of the original as a newly drawn picture; the uploaded bytes themselves never open in the browser."""
    doc, content = _file(db, p, evidence_id)
    bill = db.get(Bill, doc.bill_id) if doc.bill_id else None
    stored = bill.document if bill else doc.pages
    response = _preview_response(content, page, bill.source if bill else (stored or {}).get("source", "pdf_text"), stored)
    db.commit()
    return response
