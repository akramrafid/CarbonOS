"""
The fictional supplier of a demonstration workspace: a second organization that belongs to the same visitor.

Its identity follows from the visitor's workspace, so a reset or an expiry finds and removes it without a search across
organizations. Everything goes through the same services as real data, and nothing here can touch a real organization.
"""
import datetime as dt
import hashlib
import json
import shutil
import uuid
from functools import lru_cache
from pathlib import Path

from . import compliance_service, document_store, supplier_service, tenancy
from .auth import Principal
from .ledger import audit
from .ledger_models import EvidenceDocument
from .models import ESGMembership, ESGOrganization

SUFFIX = "-supplier"
_NAMESPACE = uuid.UUID("5f0b1c52-6a39-4c57-9a0f-0c7a6d1e7c21")


@lru_cache(maxsize=1)
def examples() -> dict:
    return json.loads((Path(__file__).resolve().parent / "compliance_demo.json").read_text(encoding="utf-8"))


def supplier_id(buyer_id: str) -> str:
    return str(uuid.uuid5(_NAMESPACE, buyer_id))


def _pdf(lines) -> bytes:
    """One page of plain text. Written by hand so the bytes are the same on every machine."""
    safe = lambda s: s.encode("ascii", "replace").decode().replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
    text = "BT /F1 12 Tf 50 780 Td 20 TL " + " ".join(f"({safe(s)}) Tj T*" for s in lines) + " ET"
    parts = ["<< /Type /Catalog /Pages 2 0 R >>", "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
             "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>",
             f"<< /Length {len(text)} >>\nstream\n{text}\nendstream", "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
    out, at = "%PDF-1.4\n", []
    for n, body in enumerate(parts, 1):
        at.append(len(out))
        out += f"{n} 0 obj\n{body}\nendobj\n"
    start = len(out)
    out += f"xref\n0 {len(parts) + 1}\n0000000000 65535 f \n" + "".join(f"{a:010d} 00000 n \n" for a in at) + f"trailer\n<< /Size {len(parts) + 1} /Root 1 0 R >>\nstartxref\n{start}\n%%EOF\n"
    return out.encode("ascii")


def principal(sub: str, buyer_id: str) -> Principal:
    return Principal(sub=sub + SUFFIX, organization_id=supplier_id(buyer_id), role="org_owner", is_demo=True, is_platform_operator=False, verified_email=examples()["supplier"]["email"])


def remove(db, buyer_id: str, delete_rows) -> None:
    """Empty the supplier before its buyer. delete_rows refuses every organization that is not a demonstration."""
    back = db.info.get(tenancy._KEY, {}).get("organization_id")
    sid = supplier_id(buyer_id)
    tenancy.enter(db, sid)
    if db.get(ESGOrganization, sid) is not None:
        delete_rows(db, sid)
    tenancy.enter(db, back or buyer_id)


def drop(db, buyer_id: str) -> None:
    """After remove(): the organization itself and its files."""
    sid = supplier_id(buyer_id)
    tenancy.enter(db, sid)
    org = db.get(ESGOrganization, sid)
    if org is not None and org.is_demo:
        db.delete(org)
        db.commit()
        shutil.rmtree(document_store.get_tenant_dir(sid), ignore_errors=True)


def seed(db, sub: str, owner: Principal, contributor: Principal, reviewer: Principal) -> None:
    """The supplier with two documents, an accepted relationship, and the buyer's reviewed profile. No request: the visitor makes it."""
    ex, supplier = examples(), principal(sub, owner.organization_id)
    day = dt.date.fromisoformat
    act = lambda who: tenancy.bind(db, user_sub=who.sub, organization_id=who.organization_id)
    before = dict(db.info.get(tenancy._KEY, {}))
    act(supplier)
    if db.get(ESGOrganization, supplier.organization_id) is None:
        db.add(ESGOrganization(id=supplier.organization_id, name=ex["supplier"]["name"], is_demo=True, created_by_sub=supplier.sub))
        db.flush()
    db.add(ESGMembership(organization_id=supplier.organization_id, user_sub=supplier.sub, role=supplier.role, verified_email=supplier.verified_email, canonical_email=supplier.verified_email))
    for d in ex["supplier"]["documents"]:
        content = _pdf(d["lines"])
        digest = hashlib.sha256(content).hexdigest()
        kept = document_store.save_document(supplier.organization_id, content, digest) is not None
        doc = EvidenceDocument(organization_id=supplier.organization_id, document_type="supplier_declaration", origin="demo_dataset", filename=d["filename"], media_type="application/pdf", size_bytes=len(content), sha256=digest,
                               language="en", period_start=day(d["period_start"]), period_end=day(d["period_end"]), status="NEEDS_REVIEW", file_status="RETAINED" if kept else "NOT_RETAINED", source_note=ex["_notice"], uploaded_by=supplier.sub)
        db.add(doc)
        db.flush()
        audit(db, supplier, "evidence_document.create", "evidence_document", doc.id, {"sha256": digest, "origin": "demo_dataset"})
    act(owner)
    token = supplier_service.invite(db, owner, ex["supplier"]["name"], ex["supplier"]["email"])["token"]
    db.flush()
    act(supplier)
    supplier_service.answer_invitation(db, supplier, token, True, supplier_service.CONSENT_VERSION)
    act(contributor)
    row = compliance_service.save_profile(db, contributor, ex["profile"])
    act(reviewer)
    compliance_service.review(db, reviewer, row.id, "REVIEWED", "Fictional review of the demonstration profile")
    tenancy.bind(db, **before)
