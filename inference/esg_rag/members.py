"""
Organization membership administration and email invitations.

Invitations are bound to an email address and accepted only by a signed-in user whose token carries
that address as a *verified* email claim. The raw token is returned once to the inviter (no email is
sent by CarbonOS yet) and stored only as a SHA-256 hash.
"""
import datetime as dt
import hashlib
import os
import secrets
from typing import Annotated, List, Literal, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from . import tenancy
from .auth import Identity, Principal, canonicalize_email, get_identity, require
from .database import get_db
from .ledger import audit
from .ledger_models import Facility, Invitation, _now
from .models import (ALL, ASSIGNED, ESG_ROLES, EVERYWHERE_ROLES, FACILITY_ACCESS, FACILITY_ROLES, ESGMembership, ESGOrganization,
                     FacilityAssignment, usual_access)

router = APIRouter(tags=["ESG Members"])
INVITE_TTL = dt.timedelta(days=7)
Role = Literal[ESG_ROLES]
Access = Literal[FACILITY_ACCESS]


class InviteIn(BaseModel):
    email: str = Field(..., min_length=3, max_length=320, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    role: Role
    facility_access: Optional[Access] = None  # left out: the usual one of the role


class AcceptIn(BaseModel):
    token: str = Field(..., min_length=20, max_length=200)


class RoleIn(BaseModel):
    role: Optional[Role] = None
    facility_access: Optional[Access] = None


class FacilitiesIn(BaseModel):
    facility_ids: List[Annotated[str, Field(max_length=36)]] = Field(..., max_length=1000)


def _hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def _aware(t):
    return t if t is None or t.tzinfo else t.replace(tzinfo=dt.timezone.utc)  # SQLite drops tzinfo


def _check_grant(principal: Principal, role: str):
    if role == "org_owner" and principal.role != "org_owner":
        raise HTTPException(403, "Only an organization owner can grant the owner role")


def _access(role: str, asked: Optional[str], kept: Optional[str] = None) -> str:
    """Who decides about access sees everything. A new role that belongs to single facilities starts there. Nothing is widened unasked."""
    if role in EVERYWHERE_ROLES:
        if asked == ASSIGNED:
            raise HTTPException(422, "Owners and administrators see every facility", headers={"X-Error-Code": "ACCESS_OF_ADMINISTRATORS"})
        return ALL
    return asked or kept or usual_access(role)


def _facilities(db, org_id) -> dict:
    out = {}
    for sub, facility in db.query(FacilityAssignment.user_sub, FacilityAssignment.facility_id).filter(FacilityAssignment.organization_id == org_id).order_by(FacilityAssignment.facility_id):
        out.setdefault(sub, []).append(facility)
    return out


def _owner_count(db, org_id):
    return db.query(ESGMembership).filter(ESGMembership.organization_id == org_id,
                                          ESGMembership.role == "org_owner").count()


@router.get("/members")
def list_members(p: Principal = Depends(require("admin")), db: Session = Depends(get_db)):
    rows = db.query(ESGMembership).filter(ESGMembership.organization_id == p.organization_id) \
        .order_by(ESGMembership.created_at).all()
    places = _facilities(db, p.organization_id)
    return [
        {
            "id": m.id,
            "user_sub": m.user_sub,
            "role": m.role,
            "facility_access": m.facility_access,
            "facility_ids": places.get(m.user_sub, []),
            "invited_by_sub": m.invited_by_sub,
            "created_at": m.created_at,
        }
        for m in rows
    ]


@router.patch("/members/{member_id}")
def change_role(member_id: str, body: RoleIn, p: Principal = Depends(require("admin")), db: Session = Depends(get_db)):
    m = db.query(ESGMembership).filter(ESGMembership.id == member_id,
                                       ESGMembership.organization_id == p.organization_id).first()
    if m is None:
        raise HTTPException(404, "Member not found")
    role = body.role or m.role
    _check_grant(p, role)
    if m.role == "org_owner" and p.role != "org_owner":
        raise HTTPException(403, "Only an organization owner can change an owner's role")
    if m.role == "org_owner" and role != "org_owner" and _owner_count(db, p.organization_id) == 1:
        raise HTTPException(409, "An organization must keep at least one owner")
    access = _access(role, body.facility_access, m.facility_access if role == m.role or role not in FACILITY_ROLES else None)
    if role != m.role:
        audit(db, p, "member.role_change", "membership", m.id, {"user_sub": m.user_sub, "from": m.role, "to": role})
    if access != m.facility_access:
        audit(db, p, "member.access_change", "membership", m.id, {"user_sub": m.user_sub, "from": m.facility_access, "to": access})
    m.role, m.facility_access = role, access
    db.commit()
    return {"id": m.id, "user_sub": m.user_sub, "role": m.role, "facility_access": m.facility_access}


@router.put("/members/{member_id}/facilities")
def set_facilities(member_id: str, body: FacilitiesIn, p: Principal = Depends(require("admin")), db: Session = Depends(get_db)):
    """The facilities where this person works, as a whole list. It counts from their next request on."""
    m = db.query(ESGMembership).filter(ESGMembership.id == member_id, ESGMembership.organization_id == p.organization_id).with_for_update().first()
    if m is None:
        raise HTTPException(404, "Member not found")
    asked = set(body.facility_ids)
    known = {f for f, in db.query(Facility.id).filter(Facility.organization_id == p.organization_id, Facility.id.in_(asked))}
    if asked - known:
        raise HTTPException(404, "Facility not found")
    now = {a.facility_id: a for a in db.query(FacilityAssignment).filter(FacilityAssignment.organization_id == p.organization_id, FacilityAssignment.user_sub == m.user_sub)}
    for facility in sorted(asked - set(now)):
        db.add(FacilityAssignment(organization_id=p.organization_id, user_sub=m.user_sub, facility_id=facility, created_by=p.sub))
        audit(db, p, "member.facility_add", "membership", m.id, {"user_sub": m.user_sub, "facility_id": facility})
    for facility in sorted(set(now) - asked):
        db.delete(now[facility])
        audit(db, p, "member.facility_remove", "membership", m.id, {"user_sub": m.user_sub, "facility_id": facility})
    db.commit()
    return {"id": m.id, "user_sub": m.user_sub, "facility_access": m.facility_access, "facility_ids": sorted(asked)}


@router.delete("/members/{member_id}", status_code=204)
def remove_member(member_id: str, p: Principal = Depends(require("admin")), db: Session = Depends(get_db)):
    m = db.query(ESGMembership).filter(ESGMembership.id == member_id,
                                       ESGMembership.organization_id == p.organization_id).first()
    if m is None:
        raise HTTPException(404, "Member not found")
    if m.role == "org_owner" and p.role != "org_owner":
        raise HTTPException(403, "Only an organization owner can remove an owner")
    if m.role == "org_owner" and _owner_count(db, p.organization_id) == 1:
        raise HTTPException(409, "An organization must keep at least one owner")
    audit(db, p, "member.remove", "membership", m.id, {"user_sub": m.user_sub, "role": m.role})
    db.delete(m)
    db.commit()


@router.post("/invitations", status_code=201)
def invite(body: InviteIn, p: Principal = Depends(require("admin")), db: Session = Depends(get_db)):
    if os.getenv("ESG_REQUIRE_SSO_PROVISIONING", "").lower() == "true" and not p.is_demo:
        raise HTTPException(403, "In-app invitations are disabled when SSO/SCIM provisioning is enforced")
    _check_grant(p, body.role)
    token = secrets.token_urlsafe(32)
    inv = Invitation(organization_id=p.organization_id, email=body.email.strip().lower(), role=body.role, facility_access=_access(body.role, body.facility_access),
                     token_sha256=_hash(token), expires_at=_now() + INVITE_TTL, invited_by=p.sub)
    db.add(inv)
    db.flush()
    audit(db, p, "invitation.create", "invitation", inv.id, {"email": inv.email, "role": inv.role, "facility_access": inv.facility_access})
    db.commit()
    # The token is shown once; share it with the invitee over a trusted channel.
    return {"id": inv.id, "email": inv.email, "role": inv.role, "expires_at": inv.expires_at, "token": token}


@router.get("/invitations")
def list_invitations(p: Principal = Depends(require("admin")), db: Session = Depends(get_db)):
    rows = db.query(Invitation).filter(Invitation.organization_id == p.organization_id) \
        .order_by(Invitation.created_at.desc()).all()
    return [{"id": i.id, "email": i.email, "role": i.role, "facility_access": i.facility_access, "expires_at": i.expires_at, "accepted_at": i.accepted_at,
             "revoked_at": i.revoked_at} for i in rows]


@router.delete("/invitations/{inv_id}", status_code=204)
def revoke_invitation(inv_id: str, p: Principal = Depends(require("admin")), db: Session = Depends(get_db)):
    inv = db.query(Invitation).filter(Invitation.id == inv_id, Invitation.organization_id == p.organization_id).first()
    if inv is None:
        raise HTTPException(404, "Invitation not found")
    if inv.accepted_at is None and inv.revoked_at is None:
        inv.revoked_at = _now()
        audit(db, p, "invitation.revoke", "invitation", inv.id, {"email": inv.email})
        db.commit()


@router.post("/invitations/accept")
def accept_invitation(body: AcceptIn, identity: Identity = Depends(get_identity), db: Session = Depends(get_db)):
    # Row-level security shows the one invitation whose token the caller holds, and nothing else of that organization.
    tenancy.bind(db, user_sub=identity.sub, invitation_sha256=_hash(body.token))
    inv = db.query(Invitation).filter(Invitation.token_sha256 == _hash(body.token)).with_for_update().first()
    # One message for unknown, revoked, used, expired or wrong-recipient tokens: no oracle for guessing.
    invalid = HTTPException(404, "Invitation is invalid or has expired")
    if inv is None or inv.revoked_at or inv.accepted_at or _aware(inv.expires_at) < _now():
        raise invalid
    if identity.verified_email is None or identity.verified_email != inv.email:
        raise invalid
    tenancy.enter(db, inv.organization_id)
    org = db.get(ESGOrganization, inv.organization_id)
    if org is None or org.archived_at is not None:
        raise invalid
    if db.query(ESGMembership).filter(ESGMembership.organization_id == inv.organization_id,
                                      ESGMembership.user_sub == identity.sub).first():
        raise HTTPException(409, "You are already a member of this organization")
    m = ESGMembership(
        organization_id=inv.organization_id,
        user_sub=identity.sub,
        role=inv.role,
        facility_access=inv.facility_access,
        invited_by_sub=inv.invited_by,
        verified_email=identity.verified_email,
        canonical_email=canonicalize_email(identity.verified_email),
    )
    db.add(m)
    inv.accepted_by, inv.accepted_at = identity.sub, _now()
    db.flush()
    principal = Principal(sub=identity.sub, organization_id=inv.organization_id, role=inv.role, is_demo=org.is_demo,
                          is_platform_operator=identity.is_platform_operator, verified_email=identity.verified_email)
    audit(db, principal, "invitation.accept", "invitation", inv.id, {"membership_id": m.id})
    db.commit()
    return {"organization_id": org.id, "organization_name": org.name, "role": m.role}
