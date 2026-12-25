"""
A reviewer from another organization reads one frozen project file and writes an opinion about it.

The opinion is stored under the reviewer's organization, with the reviewer's own sign-in, and names the fingerprint of the file. Nobody in
the owner's organization can write or change it, and a member of the owner's organization cannot give one. It is no accredited validation
or verification: CarbonOS does not know whether the reviewer is accredited.
"""
import datetime as dt
import secrets

from . import tenancy
from .carbon_service import EXAMPLE, OVER, _all, file_text, grant_out, opinion_out, project_of, stage_of, whole
from .carbon_tables import CarbonEvent, CarbonGrant, CarbonOpinion, CarbonRecord
from .compliance_service import sha
from .evidence_service import CodedError
from .ledger import _get, _jsonable, _need, _serialize, audit
from .ledger_models import _now
from .members import _aware, _hash
from .models import ESGMembership, ESGOrganization

ANSWER_WITHIN = dt.timedelta(days=7)
INVALID = "Invitation is invalid or has expired"


def invite(db, principal, project_id, data) -> dict:
    """The token is returned once and stored as a hash. Whoever holds the link still needs the invited, verified address."""
    _need(principal, "admin")
    whole(principal)
    p = project_of(db, principal, project_id)
    file = _get(db, CarbonRecord, principal, data["dossier_id"])
    if file.kind != "DOSSIER" or file.project_id != p.id:
        raise CodedError(422, "NOT_A_FILE", "Choose a frozen file of this project")
    _serialize(db, principal)
    if stage_of(_all(db, principal, CarbonEvent, project_id=p.id).order_by(CarbonEvent.seq).all()) in OVER:
        raise CodedError(409, "PROJECT_IS_OVER", "This project was closed or withdrawn")
    token, org = secrets.token_urlsafe(32), db.get(ESGOrganization, principal.organization_id)
    g = CarbonGrant(organization_id=principal.organization_id, project_id=p.id, dossier_id=file.id, dossier_sha256=file.content_sha256, owner_name=org.name, title=file.title, reviewer_name=data["reviewer_name"].strip(),
                    reviewer_email=data["reviewer_email"].strip().lower(), data_origin=p.data_origin, status="INVITED", token_sha256=_hash(token), expires_at=_now() + dt.timedelta(days=data["days"]), invited_by=principal.sub)
    db.add(g)
    db.flush()
    audit(db, principal, "carbon_grant.invite", "carbon_grant", g.id, {"project": p.id, "sha256": g.dossier_sha256, "until": g.expires_at})
    db.commit()
    return {**grant_out(g), "token": token}


def _member_of_owner(db, principal, g) -> bool:
    return db.query(ESGMembership.id).filter(ESGMembership.organization_id == g.organization_id, ESGMembership.user_sub == principal.sub).first() is not None


def _invited(db, principal, token):
    """One answer for unknown, used, expired, ended or wrong-recipient links."""
    _need(principal, "admin")
    digest = _hash(token)
    tenancy.bind(db, **{**db.info.get(tenancy._KEY, {}), "invitation_sha256": digest})
    g = db.query(CarbonGrant).filter(CarbonGrant.token_sha256 == digest).with_for_update().first()
    now = _now()
    if (g is None or g.status != "INVITED" or _aware(g.expires_at) < now or _aware(g.invited_at) + ANSWER_WITHIN < now or principal.verified_email is None or principal.verified_email != g.reviewer_email
            or g.organization_id == principal.organization_id or principal.is_demo != (g.data_origin == EXAMPLE) or _member_of_owner(db, principal, g)):
        raise CodedError(404, "INVITATION_INVALID", INVALID)
    return g


def preview(db, principal, token) -> dict:
    g = _invited(db, principal, token)
    return {k: getattr(g, k) for k in ("owner_name", "title", "reviewer_name", "expires_at", "data_origin")}


def answer(db, principal, token, accept) -> dict:
    g = _invited(db, principal, token)
    g.reviewer_organization_id, g.status = principal.organization_id, "ACTIVE" if accept else "DECLINED"
    if accept:
        g.accepted_by, g.accepted_at = principal.sub, _now()
    else:
        g.ended_by, g.ended_at = principal.sub, _now()
    db.flush()
    audit(db, principal, "carbon_grant.accept" if accept else "carbon_grant.decline", "carbon_grant", g.id, {"sha256": g.dossier_sha256})
    out = grant_out(g)
    db.commit()
    return out


def end(db, principal, grant_id) -> dict:
    """Either side ends it. The file is closed to the reviewer from this moment; opinions stay with both."""
    _need(principal, "admin")
    g = db.query(CarbonGrant).filter(CarbonGrant.id == grant_id).first()
    if g is None or principal.organization_id not in (g.organization_id, g.reviewer_organization_id):
        raise CodedError(404, "NOT_FOUND", "Not found")
    if g.status not in ("INVITED", "ACTIVE"):
        raise CodedError(409, "ACCESS_ENDED", "This access has ended already")
    g.status, g.ended_by, g.ended_at = "ENDED", principal.sub, _now()
    db.flush()
    audit(db, principal, "carbon_grant.end", "carbon_grant", g.id, {})
    out = grant_out(g)
    db.commit()
    return out


def inbox(db, principal) -> list:
    """Files that other organizations gave to this one."""
    _need(principal, "read")
    now, rows = _now(), db.query(CarbonGrant).filter(CarbonGrant.reviewer_organization_id == principal.organization_id).order_by(CarbonGrant.invited_at.desc(), CarbonGrant.id).all()
    mine = _all(db, principal, CarbonOpinion).order_by(CarbonOpinion.version).all()
    return [{**grant_out(g), "open": g.status == "ACTIVE" and _aware(g.expires_at) > now, "opinions": [opinion_out(o) for o in mine if o.grant_id == g.id]} for g in rows]


def _given(db, principal, grant_id) -> tuple:
    g = db.query(CarbonGrant).filter(CarbonGrant.id == grant_id, CarbonGrant.reviewer_organization_id == principal.organization_id).first()
    if g is None:
        raise CodedError(404, "NOT_FOUND", "Not found")
    if g.status != "ACTIVE" or _aware(g.expires_at) <= _now():
        raise CodedError(409, "ACCESS_ENDED", "This access has ended")
    file = db.query(CarbonRecord).filter(CarbonRecord.id == g.dossier_id, CarbonRecord.organization_id == g.organization_id, CarbonRecord.kind == "DOSSIER").first()
    if file is None or file.content_sha256 != g.dossier_sha256 or sha(file.content) != file.content_sha256:
        raise CodedError(409, "RECORD_DAMAGED", "The stored file does not match its fingerprint and is not given out")
    return g, file


def read(db, principal, grant_id) -> dict:
    _need(principal, "review")
    g, file = _given(db, principal, grant_id)
    return {**grant_out(g), "content_sha256": file.content_sha256, "content": file.content, "opinions": [opinion_out(o) for o in _all(db, principal, CarbonOpinion, grant_id=g.id).order_by(CarbonOpinion.version)]}


def download(db, principal, grant_id, fmt) -> tuple:
    _need(principal, "review")
    g, file = _given(db, principal, grant_id)
    _serialize(db, principal)
    audit(db, principal, "carbon_grant.export", "carbon_grant", g.id, {"format": fmt, "sha256": file.content_sha256})
    out = file_text(file, fmt)
    db.commit()
    return out


def opine(db, principal, grant_id, data) -> dict:
    _need(principal, "review")
    g, file = _given(db, principal, grant_id)
    if _member_of_owner(db, principal, g):
        raise CodedError(403, "NOT_OUTSIDE", "A member of the owner's organization cannot give an outside opinion")
    if data["conflict"]:
        raise CodedError(409, "INTEREST_DECLARED", "Somebody with an interest in the project gives no opinion about it")
    if data["dossier_sha256"] != file.content_sha256:
        raise CodedError(409, "ANOTHER_FILE", "The opinion names another file than the one you were given")
    _serialize(db, principal)
    content = _jsonable({"comment": data["comment"], "findings": data["findings"], "interest": {"conflict": False, "text": data["interest"]}, "signed_in_as_member_of": db.get(ESGOrganization, principal.organization_id).name})
    o = CarbonOpinion(organization_id=principal.organization_id, owner_organization_id=g.organization_id, project_id=g.project_id, grant_id=g.id, dossier_id=file.id, dossier_sha256=file.content_sha256,
                      version=_all(db, principal, CarbonOpinion, grant_id=g.id).count() + 1, conclusion=data["conclusion"], content=content, content_sha256=sha(content), reviewer_name=g.reviewer_name, created_by=principal.sub)
    db.add(o)
    db.flush()
    audit(db, principal, "carbon_opinion.write", "carbon_opinion", o.id, {"grant": g.id, "version": o.version, "conclusion": o.conclusion, "sha256": o.content_sha256})
    out = opinion_out(o)
    db.commit()
    return out
