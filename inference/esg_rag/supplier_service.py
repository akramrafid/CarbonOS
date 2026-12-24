"""
The supplier network. A supplier works in its own organization; a buyer never enters it, and a supplier never enters the buyer's.

* A relationship starts with a secret invitation bound to a verified email address, and exists only after an administrator of the
  supplier has accepted it with the consent text. Either side can end it.
* What a supplier sends belongs to the supplier. The buyer reads it through the relationship while that is active
  (tenancy.py enforces the same in the database). Files need a permission of their own, for one document and one buyer.
* After the end the buyer keeps its own decisions with the figures it accepted, and nothing else.
* An accepted line may become a Scope 3 draft. It is then submitted and reviewed like every other record.
"""
import datetime as dt
import hashlib
import secrets
from decimal import Decimal

from sqlalchemy.exc import IntegrityError

from . import climate_series as cs, document_store, ledger, supplier_checks, tenancy
from .compliance_service import CONFIDENTIAL_ROLES, _latest, brief, save, sha
from .compliance_tables import SupplierDecision, SupplierLink, SupplierProposal, SupplierRequest, SupplierShare, SupplierSubmission
from .evidence_service import CodedError
from .ledger import _assert_independent_reviewer, _get, _jsonable, _need, _serialize, audit
from .ledger_models import EvidenceDocument, ReportingPeriod, _now
from .members import _aware, _hash
from .models import ESGOrganization

INVITE_TTL = dt.timedelta(days=7)
CONSENT_VERSION = "1"
CONSENT = {
    "en": ("The buyer can read what your organization submits to it, and only the documents you share with it one by one. Other buyers see none of it. You can end the "
           "relationship or take a document back at any time. The buyer then loses access to your submissions and files, and keeps its own record of the figures it accepted."),
    "bn": ("আপনার প্রতিষ্ঠান যা জমা দেয় ক্রেতা তা পড়তে পারে, আর শুধু সেই নথি যা আপনি আলাদা করে দেন। অন্য ক্রেতারা কিছুই দেখে না। যেকোনো সময় সম্পর্ক শেষ করা বা নথি ফিরিয়ে নেওয়া "
           "যায়। তখন ক্রেতা আপনার জমা ও ফাইল আর দেখতে পায় না, শুধু যে সংখ্যা সে গ্রহণ করেছিল তার নিজের নথি রাখে।")}
INVALID = "Invitation is invalid or has expired"


def _commit(db, code, message):
    """Two requests at the same moment: the database's unique keys decide, and the second gets a plain refusal."""
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise CodedError(409, code, message)


def _flush(db, code, message):
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise CodedError(409, code, message)


# --- the relationship ------------------------------------------------------------------------------------

def _link_out(l, side) -> dict:
    keys = ("id", "status", "buyer_name", "supplier_name", "verification", "invited_at", "accepted_at", "ended_at", "ended_reason", "consent_version")
    more = ("supplier_email", "expires_at", "verification_note", "verified_by", "invited_by") if side == "buyer" else ()
    out = {k: getattr(l, k) for k in keys + more}
    return {**out, "side": side, "expired": l.status == "INVITED" and _aware(l.expires_at) < _now()}


def invite(db, principal, name, email) -> dict:
    """The token is returned once and stored as a hash. Whoever holds the link still needs the invited, verified address."""
    _need(principal, "admin")
    org = db.get(ESGOrganization, principal.organization_id)
    token, email = secrets.token_urlsafe(32), email.strip().lower()
    _serialize(db, principal)
    same = db.query(SupplierLink).filter(SupplierLink.organization_id == principal.organization_id, SupplierLink.supplier_email == email, SupplierLink.status.in_(("INVITED", "ACTIVE"))).all()
    if any(l.status == "ACTIVE" or _aware(l.expires_at) >= _now() for l in same):
        raise CodedError(409, "SUPPLIER_ALREADY_INVITED", "This address already has an open invitation or relationship")
    link = SupplierLink(organization_id=principal.organization_id, buyer_name=org.name, supplier_name=name.strip(), supplier_email=email, status="INVITED", verification="NOT_CHECKED",
                        token_sha256=_hash(token), expires_at=_now() + INVITE_TTL, invited_by=principal.sub)
    db.add(link)
    db.flush()
    audit(db, principal, "supplier.invite", "supplier_link", link.id, {"supplier": link.supplier_name})
    db.commit()
    return {**_link_out(link, "buyer"), "token": token}


def _invited(db, principal, token):
    """The invitation this person holds. One answer for unknown, used, expired, ended or wrong-recipient tokens."""
    digest = _hash(token)
    bound = db.info.get(tenancy._KEY, {})
    tenancy.bind(db, **{**bound, "invitation_sha256": digest})
    link = db.query(SupplierLink).filter(SupplierLink.token_sha256 == digest).with_for_update().first()
    invalid = CodedError(404, "INVITATION_INVALID", INVALID)
    if link is None or link.status != "INVITED" or _aware(link.expires_at) < _now() or principal.verified_email is None or principal.verified_email != link.supplier_email:
        raise invalid
    if link.organization_id == principal.organization_id:
        raise invalid
    return link


def preview(db, principal, token) -> dict:
    _need(principal, "admin")
    link = _invited(db, principal, token)
    return {"buyer_name": link.buyer_name, "supplier_name": link.supplier_name, "expires_at": link.expires_at, "consent": CONSENT, "consent_version": CONSENT_VERSION}


def answer_invitation(db, principal, token, accept, consent_version=None) -> dict:
    """An administrator accepts for the organization they are signed in to, with the consent text they were shown."""
    _need(principal, "admin")
    if accept and consent_version != CONSENT_VERSION:
        raise CodedError(422, "CONSENT_NEEDED", "Read and accept the current consent text")
    link = _invited(db, principal, token)
    # The buyer's organization row is not visible here. A demonstration workspace is recognised by the caller's own flag and the inviter's subject.
    if principal.is_demo != str(link.invited_by).startswith("demo-"):
        raise CodedError(404, "INVITATION_INVALID", INVALID)
    link.supplier_organization_id, link.status = principal.organization_id, "ACTIVE" if accept else "DECLINED"
    if accept:
        link.accepted_by, link.accepted_at, link.consent_version = principal.sub, _now(), consent_version
    else:
        link.ended_by, link.ended_at = principal.sub, _now()
    _flush(db, "SUPPLIER_ALREADY_LINKED", "Your organization already works with this buyer")
    audit(db, principal, "supplier.accept" if accept else "supplier.decline", "supplier_link", link.id, {"buyer": link.buyer_name, "consent_version": consent_version})
    out = _link_out(link, "supplier")
    db.commit()
    return out


def _my_link(db, principal, link_id, side=None, active=True) -> tuple:
    link = db.query(SupplierLink).filter(SupplierLink.id == link_id).first()
    found = None if link is None else "buyer" if link.organization_id == principal.organization_id else "supplier" if link.supplier_organization_id == principal.organization_id else None
    if found is None or side and found != side:
        raise CodedError(404, "NOT_FOUND", "Not found")
    if active and link.status != "ACTIVE":
        raise CodedError(409, "RELATIONSHIP_NOT_ACTIVE", "This relationship is not active")
    return link, found


def links(db, principal) -> dict:
    """The relationships of this organization on both sides. There is no directory of organizations."""
    _need(principal, "read")
    rows = lambda column: db.query(SupplierLink).filter(column == principal.organization_id).order_by(SupplierLink.invited_at.desc(), SupplierLink.id).all()
    return {"suppliers": [_link_out(l, "buyer") for l in rows(SupplierLink.organization_id)], "buyers": [_link_out(l, "supplier") for l in rows(SupplierLink.supplier_organization_id)],
            "consent": CONSENT, "consent_version": CONSENT_VERSION}


def end(db, principal, link_id, reason) -> dict:
    """Either side ends it. The other side's submissions and files are closed from this moment."""
    _need(principal, "admin")
    link, side = _my_link(db, principal, link_id, active=False)
    if link.status not in ("ACTIVE", "INVITED") or side == "supplier" and link.status != "ACTIVE":
        raise CodedError(409, "RELATIONSHIP_NOT_ACTIVE", "This relationship is not active")
    if side == "supplier":
        for s in db.query(SupplierShare).filter(SupplierShare.organization_id == principal.organization_id, SupplierShare.link_id == link.id, SupplierShare.revoked_at.is_(None)):
            s.revoked_by, s.revoked_at = principal.sub, _now()
    link.status, link.ended_by, link.ended_at, link.ended_reason = "REVOKED", principal.sub, _now(), reason.strip()
    db.flush()
    audit(db, principal, "supplier.end", "supplier_link", link.id, {"side": side, "reason": link.ended_reason})
    out = _link_out(link, side)
    db.commit()
    return out


def set_verification(db, principal, link_id, level, note) -> dict:
    _need(principal, "review")
    link, _ = _my_link(db, principal, link_id, "buyer")
    link.verification, link.verification_note, link.verified_by = level, note.strip(), principal.sub
    audit(db, principal, "supplier.verification", "supplier_link", link.id, {"level": level, "note": link.verification_note})
    db.commit()
    return _link_out(link, "buyer")


# --- requests ---------------------------------------------------------------------------------------------

def _request_out(r, link=None) -> dict:
    return {**{k: getattr(r, k) for k in ("id", "link_id", "title", "due_date", "data_origin", "created_at")}, **r.content,
            "supplier_name": link.supplier_name if link else None, "buyer_name": link.buyer_name if link else None, "link_status": link.status if link else None}


def create_request(db, principal, link_id, data) -> dict:
    _need(principal, "write")
    link, _ = _my_link(db, principal, link_id, "buyer")
    period = _get(db, ReportingPeriod, principal, data["period_id"])
    codes = [i["code"] for i in data["items"]]
    if len(set(codes)) != len(codes):
        raise CodedError(422, "ITEM_TWICE", "Each item needs its own code")
    content = {"period_start": period.start_date, "period_end": period.end_date, "boundary": data["boundary"], "message": data.get("message"), "items": data["items"]}
    row = SupplierRequest(organization_id=principal.organization_id, link_id=link.id, period_id=period.id, title=data["title"].strip(), due_date=data.get("due_date"), content=_jsonable(content),
                          data_origin=cs.data_origin(db, principal), created_by=principal.sub)
    db.add(row)
    db.flush()
    audit(db, principal, "supplier_request.create", "supplier_request", row.id, {"title": row.title, "items": codes})
    db.commit()
    return _request_out(row, link)


def _submissions(db, request_ids) -> list:
    return db.query(SupplierSubmission).filter(SupplierSubmission.request_id.in_(request_ids)).order_by(SupplierSubmission.version).all() if request_ids else []


def _status(submissions, decisions) -> str:
    """The newest thing that happened decides. Nothing is stored that could disagree with the history."""
    if not submissions and not decisions:
        return "REQUESTED"
    newest = max([s.version for s in submissions] + [d.submission_version for d in decisions])
    decided = next((d for d in decisions if d.submission_version == newest), None)
    return decided.decision if decided else "SUBMITTED"


def requests(db, principal) -> dict:
    """What this organization asked for, and what it was asked for."""
    _need(principal, "read")
    out = {"sent": [], "received": []}
    for side, column in (("sent", SupplierLink.organization_id), ("received", SupplierLink.supplier_organization_id)):
        held = {l.id: l for l in db.query(SupplierLink).filter(column == principal.organization_id) if side == "sent" or l.status == "ACTIVE"}
        rows = db.query(SupplierRequest).filter(SupplierRequest.link_id.in_(held)).order_by(SupplierRequest.created_at.desc(), SupplierRequest.id).all() if held else []
        ids = [r.id for r in rows]
        subs = [s for s in _submissions(db, ids) if held[s.link_id].status == "ACTIVE"]
        decs = db.query(SupplierDecision).filter(SupplierDecision.request_id.in_(ids)).all() if ids else []
        for r in rows:
            mine, taken = [s for s in subs if s.request_id == r.id], [d for d in decs if d.request_id == r.id]
            out[side].append({**_request_out(r, held[r.link_id]), "status": _status(mine, taken), "versions": max([s.version for s in mine] + [d.submission_version for d in taken], default=0),
                              "overdue": bool(r.due_date and r.due_date < _now().date() and not mine and not taken)})
    return out


def _side(db, principal, request_id) -> tuple:
    """(request, link, side). A buyer still opens its request after the end; a supplier does not."""
    r = db.query(SupplierRequest).filter(SupplierRequest.id == request_id).first()
    if r is None:
        raise CodedError(404, "NOT_FOUND", "Not found")
    link, side = _my_link(db, principal, r.link_id, active=False)
    if side == "supplier" and link.status != "ACTIVE":
        raise CodedError(404, "NOT_FOUND", "Not found")
    return r, link, side


def _shared(db, link_id) -> dict:
    rows = db.query(SupplierShare).filter(SupplierShare.link_id == link_id).order_by(SupplierShare.granted_at)
    out = {}
    for s in rows:  # a document shared again counts with its newest permission
        out[s.document_id] = s
    return out


def _share_out(s, hidden=False) -> dict:
    if hidden:
        return {"id": s.id, "hidden": True, "document_type": s.document_type, "confidential": True}
    return {**{k: getattr(s, k) for k in ("id", "document_id", "filename", "document_type", "media_type", "size_bytes", "sha256", "scan_status", "period_start", "period_end", "confidential", "granted_at", "revoked_at")}, "hidden": False}


def _findings(db, principal, r, submission, shares) -> list:
    documents = {d: {"period_start": s.period_start, "period_end": s.period_end, "revoked": s.revoked_at is not None} for d, s in shares.items()}
    earlier = db.query(SupplierDecision).filter(SupplierDecision.organization_id == r.organization_id, SupplierDecision.link_id == r.link_id, SupplierDecision.decision == "ACCEPTED",
                                                SupplierDecision.submission_id != submission.id).all()
    return supplier_checks.check(r.content, submission.content["lines"], documents, [l for d in earlier for l in d.accepted])


def request_detail(db, principal, request_id) -> dict:
    """The whole exchange. Confidential answers are closed to everyone in the buyer's organization except the named roles."""
    _need(principal, "read")
    r, link, side = _side(db, principal, request_id)
    open_ = link.status == "ACTIVE"
    subs = _submissions(db, [r.id]) if open_ else []
    decs = db.query(SupplierDecision).filter(SupplierDecision.request_id == r.id).order_by(SupplierDecision.submission_version).all()
    shares = _shared(db, link.id) if open_ else {}
    may = side == "supplier" or principal.role in CONFIDENTIAL_ROLES
    versions = []
    for s in subs:
        shut = s.confidential and not may
        found = None if shut else _findings(db, principal, r, s, shares)
        versions.append({**{k: getattr(s, k) for k in ("id", "version", "confidential", "content_sha256", "data_origin", "created_at")}, "hidden": shut,
                         **({"created_by": s.created_by} if side == "supplier" else {}),
                         "content": None if shut else s.content, "findings": found, "quality": None if shut else supplier_checks.quality(found, s.content["lines"])})
    proposals = {(p.decision_id, p.line_no): p.scope3_record_id for p in db.query(SupplierProposal).filter(SupplierProposal.organization_id == principal.organization_id)} if side == "buyer" else {}
    decisions = []
    for d in decs:
        shut = d.confidential and not may
        decisions.append({**{k: getattr(d, k) for k in ("id", "submission_id", "submission_version", "submission_sha256", "decision", "comment", "decided_at", "confidential")}, "hidden": shut,
                          "findings": [] if shut else d.findings, "accepted": None if shut else d.accepted,
                          **({"decided_by": d.decided_by, "scope3": {} if shut else {n: proposals[(d.id, n)] for n in range(1, len(d.accepted or []) + 1) if (d.id, n) in proposals}} if side == "buyer" else {})})
    out = {"request": _request_out(r, link), "side": side, "status": _status(subs, decs), "versions": versions, "decisions": decisions, "consent": CONSENT,
           "documents": [_share_out(s, s.confidential and not may) for s in shares.values() if side == "supplier" or s.revoked_at is None]}
    if side == "buyer":
        out["request"]["created_by"] = r.created_by
    else:
        draft = _latest(db, principal, "SUPPLIER_DRAFT", r.id)
        out["draft"] = {**brief(draft), "content": draft.content} if draft else None
    return out


# --- the supplier's side -----------------------------------------------------------------------------------

def save_draft(db, principal, request_id, content, base_version=None) -> dict:
    """A contributor prepares; nothing leaves the supplier's organization."""
    r, link, side = _side(db, principal, request_id)
    if side != "supplier":
        raise CodedError(404, "NOT_FOUND", "Not found")
    row = save(db, principal, "SUPPLIER_DRAFT", r.id, r.title, content, base_version=base_version)
    return {**brief(row), "content": row.content}


def submit(db, principal, request_id, content, confidential, idempotency_key) -> dict:
    """An administrator sends a version. The same key gives the same version again, so a repeated click sends nothing twice."""
    _need(principal, "admin")
    r, link, side = _side(db, principal, request_id)
    if side != "supplier":
        raise CodedError(404, "NOT_FOUND", "Not found")
    _serialize(db, principal)
    content = _jsonable(content)
    mine = _submissions(db, [r.id])
    again = next((s for s in mine if s.idempotency_key == idempotency_key), None)
    if again:
        if again.content_sha256 != sha(content) or again.confidential != confidential:
            raise CodedError(409, "KEY_USED_FOR_OTHER_CONTENT", "This submission key was already used for different content")
        return {"id": again.id, "version": again.version, "repeated": True}
    decided = {d.submission_id: d.decision for d in db.query(SupplierDecision).filter(SupplierDecision.request_id == r.id)}
    if mine and mine[-1].id not in decided:
        raise CodedError(409, "STILL_UNDER_REVIEW", "The buyer has not decided about your last version yet")
    if mine and decided[mine[-1].id] in ("ACCEPTED", "REJECTED"):
        raise CodedError(409, "REQUEST_CLOSED", "The buyer has closed this request")
    shares = _shared(db, link.id)
    if any(d not in shares or shares[d].revoked_at for l in content["lines"] for d in l.get("documents") or []):
        raise CodedError(422, "DOCUMENT_NOT_SHARED", "Share each document you name with this buyer first")
    row = SupplierSubmission(organization_id=principal.organization_id, buyer_organization_id=r.organization_id, link_id=link.id, request_id=r.id, version=len(mine) + 1, idempotency_key=idempotency_key,
                             confidential=confidential, content=content, content_sha256=sha(content), data_origin=cs.data_origin(db, principal), created_by=principal.sub)
    db.add(row)
    _flush(db, "SUBMITTED_MEANWHILE", "Another version was sent at the same moment")
    audit(db, principal, "supplier_submission.send", "supplier_submission", row.id, {"request_id": r.id, "version": row.version, "sha256": row.content_sha256})
    out = {"id": row.id, "version": row.version, "repeated": False}
    db.commit()
    return out


def share(db, principal, link_id, document_id, confidential) -> dict:
    """Let one buyer read one document. The file stays in the supplier's store."""
    _need(principal, "admin")
    link, _ = _my_link(db, principal, link_id, "supplier")
    doc = _get(db, EvidenceDocument, principal, document_id)
    if not doc.sha256 or doc.status in ("REJECTED", "ARCHIVED", "SUPERSEDED", "DRAFT"):
        raise CodedError(409, "DOCUMENT_NOT_SHAREABLE", "This document has no valid file to share")
    row = SupplierShare(organization_id=principal.organization_id, buyer_organization_id=link.organization_id, link_id=link.id, document_id=doc.id, filename=doc.filename or "document", document_type=doc.document_type,
                        media_type=doc.media_type, size_bytes=doc.size_bytes, sha256=doc.sha256, scan_status=doc.scan_status, period_start=doc.period_start, period_end=doc.period_end,
                        confidential=confidential, granted_by=principal.sub)
    db.add(row)
    _flush(db, "ALREADY_SHARED", "This document is already shared with this buyer")
    audit(db, principal, "supplier_document.share", "supplier_share", row.id, {"document_id": doc.id, "sha256": doc.sha256, "buyer": link.buyer_name})
    out = _share_out(row)
    db.commit()
    return out


def unshare(db, principal, share_id) -> dict:
    _need(principal, "admin")
    row = _get(db, SupplierShare, principal, share_id)
    if row.revoked_at is None:
        row.revoked_by, row.revoked_at = principal.sub, _now()
        audit(db, principal, "supplier_document.unshare", "supplier_share", row.id, {"document_id": row.document_id})
        db.commit()
    return _share_out(row)


# --- the buyer's side --------------------------------------------------------------------------------------

def read_shared(db, principal, share_id) -> tuple:
    """(bytes, filename) of one shared file. The permission is looked up now, never remembered from an earlier answer."""
    _need(principal, "read")
    s = db.query(SupplierShare).filter(SupplierShare.id == share_id, SupplierShare.buyer_organization_id == principal.organization_id, SupplierShare.revoked_at.is_(None)).first()
    link = s and db.query(SupplierLink).filter(SupplierLink.id == s.link_id, SupplierLink.organization_id == principal.organization_id, SupplierLink.status == "ACTIVE").first()
    if link is None or s.confidential and principal.role not in CONFIDENTIAL_ROLES:
        raise CodedError(404, "NOT_FOUND", "Not found")
    data = document_store.read_document(s.organization_id, s.sha256)
    if not data or hashlib.sha256(data).hexdigest() != s.sha256:
        raise CodedError(404, "FILE_NOT_STORED", "The original file is not stored")
    name = s.filename
    audit(db, principal, "supplier_document.read", "supplier_share", s.id, {"sha256": s.sha256})
    db.commit()
    return data, name


def decide(db, principal, submission_id, decision, comment) -> dict:
    """A reviewer who did not write the request decides about the newest version, once."""
    _need(principal, "review")
    s = db.query(SupplierSubmission).filter(SupplierSubmission.id == submission_id, SupplierSubmission.buyer_organization_id == principal.organization_id).first()
    if s is None:
        raise CodedError(404, "NOT_FOUND", "Not found")
    r, link, _ = _side(db, principal, s.request_id)
    if link.status != "ACTIVE":
        raise CodedError(404, "NOT_FOUND", "Not found")
    if s.confidential and principal.role not in CONFIDENTIAL_ROLES:
        raise CodedError(403, "CONFIDENTIAL", "The supplier marked this answer as confidential")
    _assert_independent_reviewer(db, principal, r.created_by, "supplier request")
    _serialize(db, principal)
    versions = _submissions(db, [r.id])
    if versions[-1].id != s.id:
        raise CodedError(409, "NOT_THE_NEWEST_VERSION", "The supplier has sent a newer version")
    found = _findings(db, principal, r, s, _shared(db, link.id))
    if decision == "ACCEPTED" and any(f["blocking"] for f in found):
        raise CodedError(409, "OPEN_FINDINGS", "This answer has findings that stop acceptance: " + ", ".join(sorted({f["code"] for f in found if f["blocking"]})))
    row = SupplierDecision(organization_id=principal.organization_id, link_id=link.id, request_id=r.id, submission_id=s.id, submission_version=s.version, submission_sha256=s.content_sha256, decision=decision,
                           comment=comment.strip(), findings=_jsonable(found), accepted=s.content["lines"] if decision == "ACCEPTED" else None, confidential=s.confidential, requested_by=r.created_by, decided_by=principal.sub)
    db.add(row)
    _flush(db, "ALREADY_DECIDED", "This version was already decided")
    audit(db, principal, "supplier_decision.make", "supplier_decision", row.id, {"decision": decision, "request_id": r.id, "version": s.version, "sha256": s.content_sha256})
    out = {"id": row.id, "decision": decision, "findings": found}
    db.commit()
    return out


def propose_scope3(db, principal, decision_id, line_no) -> dict:
    """Turn one accepted line into a Scope 3 draft through the ledger's own service. Only a line with a stated emission rate can."""
    _need(principal, "write")
    d = _get(db, SupplierDecision, principal, decision_id)
    if d.confidential and principal.role not in CONFIDENTIAL_ROLES:
        raise CodedError(404, "NOT_FOUND", "Not found")
    if d.decision != "ACCEPTED" or not 1 <= line_no <= len(d.accepted):
        raise CodedError(409, "LINE_NOT_ACCEPTED", "Only an accepted line can become a draft")
    line, r = d.accepted[line_no - 1], _get(db, SupplierRequest, principal, d.request_id)
    if line.get("emissions_kg") is None or not line.get("amount"):
        raise CodedError(409, "NO_EMISSIONS_IN_LINE", "This line states no emissions. Add a Scope 3 record with an approved factor instead")
    item = next(i for i in r.content["items"] if i["code"] == line["item"])
    if not item.get("category"):
        raise CodedError(409, "NO_CATEGORY", "The request does not say which Scope 3 category this item belongs to")
    if db.query(SupplierProposal).filter(SupplierProposal.organization_id == principal.organization_id, SupplierProposal.decision_id == d.id, SupplierProposal.line_no == line_no).first():
        raise CodedError(409, "ALREADY_PROPOSED", "This line already became a draft")
    link = _get(db, SupplierLink, principal, d.link_id)
    # The ledger multiplies amount and factor again; the rate is the supplier's claim, and the source says so.
    rate = (Decimal(str(line["emissions_kg"])) / Decimal(str(line["amount"]))).quantize(Decimal("0.0000000001"))
    db.commit = db.flush  # the draft and the link to its line are one step
    try:
        rec = ledger.create_scope3_record(db, principal, {
            "period_id": r.period_id, "category": item["category"], "calculation_method": "supplier_specific", "supplier_name": link.supplier_name,
            "activity_description": f"{line.get('product') or item['label']} ({r.title})"[:500], "activity_start": dt.date.fromisoformat(line["period_start"]), "activity_end": dt.date.fromisoformat(line["period_end"]),
            "quantity": Decimal(str(line["amount"])), "unit": line["unit"], "factor_kgco2e_per_unit": rate,
            "factor_source": f"Supplier statement, not verified: {line.get('factor_source') or line.get('methodology')}"[:400] if line.get("verification") != "third_party" else f"Supplier statement: {line.get('factor_source')}"[:400],
            "source_ref": f"supplier answer {d.submission_sha256[:16]} line {line_no}", "uncertainty_pct": None if line.get("uncertainty_pct") is None else Decimal(str(line["uncertainty_pct"]))})
        db.add(SupplierProposal(organization_id=principal.organization_id, decision_id=d.id, line_no=line_no, scope3_record_id=rec.id, created_by=principal.sub))
        audit(db, principal, "supplier_decision.propose", "supplier_decision", d.id, {"line": line_no, "scope3_record_id": rec.id})
        del db.commit
        _commit(db, "ALREADY_PROPOSED", "This line already became a draft")
    except BaseException:
        vars(db).pop("commit", None)
        db.rollback()
        raise
    return {"scope3_record_id": rec.id, "status": rec.status, "emissions_kg": float(rec.emissions_kg)}


def scope3_quality(db, principal, period_id) -> dict:
    """The state of value-chain data for a period: every record and every supplier line with its remarks. No score."""
    _need(principal, "read")
    from . import scope3
    from .ledger_models import Scope3Record
    period = _get(db, ReportingPeriod, principal, period_id)
    may = principal.role in CONFIDENTIAL_ROLES
    records = db.query(Scope3Record).filter(Scope3Record.organization_id == principal.organization_id, Scope3Record.period_id == period.id).order_by(Scope3Record.category, Scope3Record.id).all()
    from_supplier = {p.scope3_record_id for p in db.query(SupplierProposal).filter(SupplierProposal.organization_id == principal.organization_id)}
    rows = []
    for x in records:
        remarks = [c for c, bad in (("NO_SOURCE_DOCUMENT", not x.source_document_id and not x.source_ref), ("UNCERTAINTY_NOT_STATED", x.uncertainty_pct is None),
                                    ("QUALITY_NOT_STATED", not x.data_quality), ("SPEND_BASED", x.calculation_method == "spend_based"), ("SUPPLIER_CLAIM", x.id in from_supplier and "not verified" in (x.factor_source or ""))) if bad]
        rows.append({"id": x.id, "category": x.category, "description": x.activity_description, "supplier": x.supplier_name, "method": x.calculation_method, "status": x.status,
                     "emissions_kg": float(x.emissions_kg), "remarks": remarks, "from_supplier": x.id in from_supplier})
    waiting = []
    held = {l.id: l for l in db.query(SupplierLink).filter(SupplierLink.organization_id == principal.organization_id)}
    asks = {r.id: r for r in db.query(SupplierRequest).filter(SupplierRequest.organization_id == principal.organization_id, SupplierRequest.period_id == period.id)}
    newest = {}
    for s in _submissions(db, list(asks)):
        if held[s.link_id].status == "ACTIVE":
            newest[s.request_id] = s
    for s in newest.values():
        shut = s.confidential and not may
        found = [] if shut else _findings(db, principal, asks[s.request_id], s, _shared(db, s.link_id))
        waiting.append({"request_id": s.request_id, "title": asks[s.request_id].title, "supplier": held[s.link_id].supplier_name, "version": s.version, "hidden": shut, "findings": found,
                        "quality": None if shut else supplier_checks.quality(found, s.content["lines"])})
    recorded = {x.category for x in records if x.status == "APPROVED"}
    return {"period": {"id": period.id, "name": period.name, "status": period.status}, "records": rows, "answers": waiting,
            "categories": [{"key": k, "name": v, "recorded": k in recorded, "records": sum(x.category == k for x in records)} for k, v in scope3.CATEGORIES.items()]}
