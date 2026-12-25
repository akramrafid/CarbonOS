"""
ESG API authentication and tenant resolution. Deny by default.

Identity comes from a bearer JWT issued by an OIDC provider (verified via JWKS) or, for
development/test, an HS256 shared secret. The tenant is never taken from request input:
it is the organization the token subject is a member of (esg_membership table).
X-Organization-Id only selects among the caller's own memberships.
"""
import logging
import os
import secrets
import time
from dataclasses import dataclass
from functools import lru_cache
from typing import Optional

import jwt
from fastapi import Depends, Header, HTTPException
from sqlalchemy.orm import Session

from . import tenancy
from .database import get_db
from .models import ALL, ESGMembership, ESGOrganization, FacilityAssignment

log = logging.getLogger("esg.auth")

_ephemeral_demo_secret: Optional[str] = None


def get_access_mode() -> str:
    # Check production first so stray ESG_ACCESS_MODE=demo/isolated_demo can never downgrade production
    if os.getenv("ESG_ENV") == "production":
        return "protected"
    env_mode = os.getenv("ESG_ACCESS_MODE", "").strip().lower()
    if env_mode in ("protected", "isolated_demo", "demo", "local_dev", "private_single_tenant", "oidc"):
        return "isolated_demo" if env_mode == "demo" else env_mode
    # When ESG_ACCESS_MODE is not specified, fail-closed to protected
    return "protected"


def get_jwt_secret() -> str:
    global _ephemeral_demo_secret
    secret = os.getenv("ESG_AUTH_JWT_SECRET")
    if secret:
        return secret
    # If ESG_AUTH_JWT_SECRET was explicitly set to empty string, fail closed
    if os.environ.get("ESG_AUTH_JWT_SECRET") == "":
        return ""
    mode = get_access_mode()
    if mode in ("isolated_demo", "local_dev") and os.getenv("ESG_ENV") != "production":
        if not _ephemeral_demo_secret:
            _ephemeral_demo_secret = secrets.token_hex(32)
        return _ephemeral_demo_secret
    return ""


def mint_token(sub: str, exp_seconds: int = 7200, is_demo: bool = False, **extra) -> str:
    secret = get_jwt_secret()
    if not secret or len(secret) < 32:
        raise HTTPException(503, "Cannot mint token: JWT secret is not configured")
    now = int(time.time())
    claims = {
        "sub": sub,
        "exp": now + exp_seconds,
        "iat": now,
        "is_demo": is_demo,
        **extra,
    }
    issuer = os.getenv("ESG_AUTH_ISSUER")
    if issuer:
        claims["iss"] = issuer
    audience = os.getenv("ESG_AUTH_AUDIENCE")
    if audience:
        claims["aud"] = audience
    return jwt.encode(claims, secret, algorithm="HS256")

ROLE_PERMISSIONS = {
    "org_owner": {"read", "write", "review", "operate", "admin", "lock"},
    "esg_admin": {"read", "write", "review", "operate", "admin", "lock"},
    "data_contributor": {"read", "write", "operate"},
    "facility_manager": {"read", "write", "operate"},
    "facility_operator": {"read", "operate"},  # looks after incidents, changes no register and no setting
    "auditor": {"read", "review", "operate"},
    "sustainability_controller": {"read", "review", "operate", "lock"},
    "external_reviewer": {"read", "review", "operate"},
    "executive_viewer": {"read"},
    # A supplier works in its own organization (supplier_service.py). This role gives no access to a buyer's workspace.
    "supplier_collaborator": set(),
}


def canonicalize_email(email: Optional[str]) -> Optional[str]:
    """Normalize verified email for alias collision checks (plus-subaddress everywhere; dots only on Gmail)."""
    if not isinstance(email, str):
        return None
    cleaned = email.strip().lower()
    if "@" not in cleaned:
        return None
    local, domain = cleaned.rsplit("@", 1)
    if not local or not domain:
        return None
    local = local.split("+", 1)[0]
    if domain in ("gmail.com", "googlemail.com"):
        local = local.replace(".", "")
        domain = "gmail.com"
    return f"{local}@{domain}"


@dataclass(frozen=True)
class Principal:
    sub: str
    organization_id: str
    role: str
    is_demo: bool
    is_platform_operator: bool
    verified_email: Optional[str] = None
    facilities: Optional[frozenset] = None  # None: every facility of the organization; otherwise only these, possibly none

    def can(self, permission: str) -> bool:
        return permission in ROLE_PERMISSIONS.get(self.role, set())


@dataclass(frozen=True)
class Identity:
    sub: str
    is_platform_operator: bool
    # Only set when the identity provider asserts the address is verified (OIDC email_verified).
    verified_email: Optional[str] = None
    is_demo: bool = False


def _operator_subs() -> set:
    return {s.strip() for s in os.getenv("ESG_PLATFORM_OPERATOR_SUBS", "").split(",") if s.strip()}


@lru_cache(maxsize=4)
def _jwks_client(url: str) -> jwt.PyJWKClient:
    return jwt.PyJWKClient(url, cache_keys=True)


def _decode(token: str, leeway: int = 0) -> dict:
    jwks_url = os.getenv("ESG_AUTH_JWKS_URL")
    secret = get_jwt_secret()
    issuer = os.getenv("ESG_AUTH_ISSUER") or None
    audience = os.getenv("ESG_AUTH_AUDIENCE") or None
    options = {"require": ["exp", "sub"], "verify_aud": audience is not None}

    if jwks_url:
        key = _jwks_client(jwks_url).get_signing_key_from_jwt(token).key
        algorithms = ["RS256", "ES256"]
    elif secret:
        if len(secret) < 32:
            raise HTTPException(503, "ESG authentication is misconfigured")
        key, algorithms = secret, ["HS256"]
    else:
        # Fail closed: an unconfigured deployment must never serve tenant data.
        raise HTTPException(503, "ESG authentication is not configured")

    return jwt.decode(token, key, algorithms=algorithms, audience=audience, issuer=issuer, options=options, leeway=leeway)


def get_identity(authorization: Optional[str] = Header(None)) -> Identity:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(401, "Authentication required", headers={"WWW-Authenticate": "Bearer"})
    try:
        claims = _decode(authorization[7:].strip())
    except HTTPException:
        raise
    except Exception as e:  # any verification failure is a 401; never echo token details
        log.info("rejected ESG token: %s", type(e).__name__)
        raise HTTPException(401, "Invalid or expired token", headers={"WWW-Authenticate": "Bearer"})
    sub = str(claims["sub"])
    is_demo = bool(claims.get("is_demo", False))
    if os.getenv("ESG_ENV") == "production" and is_demo:
        raise HTTPException(401, "Demo tokens are rejected in production", headers={"WWW-Authenticate": "Bearer"})
    email = claims.get("email") if claims.get("email_verified") is True else None
    return Identity(sub=sub, is_platform_operator=sub in _operator_subs(),
                    verified_email=email.strip().lower() if isinstance(email, str) else None,
                    is_demo=is_demo)


def expired_demo_subject(authorization: Optional[str], seconds: int) -> str:
    """Subject of a demonstration token that this service signed and that expired at most `seconds` ago."""
    try:
        claims = _decode((authorization or "")[7:].strip(), leeway=seconds)
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(401, "Invalid or expired token", headers={"WWW-Authenticate": "Bearer"})
    if claims.get("is_demo") is not True or os.getenv("ESG_ENV") == "production":
        raise HTTPException(403, "Only a demonstration session can be renewed")
    return str(claims["sub"])


def bind_identity(db: Session, identity: Identity) -> None:
    """Row-level security for a signed-in person who has not entered an organization yet."""
    tenancy.bind(db, user_sub=identity.sub, operator="1" if identity.is_platform_operator else "")


def get_principal(
    identity: Identity = Depends(get_identity),
    x_organization_id: Optional[str] = Header(None),
    db: Session = Depends(get_db),
) -> Principal:
    bind_identity(db, identity)
    q = (
        db.query(ESGMembership, ESGOrganization)
        .join(ESGOrganization, ESGOrganization.id == ESGMembership.organization_id)
        .filter(ESGMembership.user_sub == identity.sub, ESGOrganization.archived_at.is_(None))
    )
    if x_organization_id:
        q = q.filter(ESGMembership.organization_id == x_organization_id)
    rows = q.all()

    if not rows:
        # Same response whether the org exists or not: no tenant enumeration.
        raise HTTPException(403, "No access to this organization")
    if len(rows) > 1:
        raise HTTPException(400, "X-Organization-Id header is required for users with several organizations")

    membership, org = rows[0]
    tenancy.enter(db, org.id)  # from the membership row, not from the header
    if identity.verified_email:
        c_email = canonicalize_email(identity.verified_email)
        if membership.verified_email != identity.verified_email or membership.canonical_email != c_email:
            membership.verified_email = identity.verified_email
            membership.canonical_email = c_email
            db.commit()
    facilities = None
    if membership.facility_access != ALL:
        facilities = frozenset(f for f, in db.query(FacilityAssignment.facility_id).filter(
            FacilityAssignment.organization_id == org.id, FacilityAssignment.user_sub == identity.sub))
        tenancy.limit(db, facilities)  # from here on this session sees nothing of another facility
    return Principal(
        facilities=facilities,
        sub=identity.sub,
        organization_id=org.id,
        role=membership.role,
        is_demo=bool(org.is_demo),
        is_platform_operator=identity.is_platform_operator,
        verified_email=identity.verified_email,
    )


def _only_facilities():
    return HTTPException(403, "Your access is limited to single facilities", headers={"X-Error-Code": "FACILITY_ACCESS_ONLY"})


def require(permission: str, facility: bool = False):
    """`facility`: this route answers for single facilities. All others work on the whole organization and are closed to people who
    are limited to facilities, so a new route is closed to them until somebody has thought about it."""
    def dependency(principal: Principal = Depends(get_principal)) -> Principal:
        if principal.facilities is not None and not facility:
            raise _only_facilities()
        if not principal.can(permission):
            raise HTTPException(403, f"Role '{principal.role}' lacks '{permission}' permission")
        return principal
    return dependency


def require_platform_operator():
    def dependency(principal: Principal = Depends(get_principal)) -> Principal:
        if principal.facilities is not None:
            raise _only_facilities()
        if not principal.is_platform_operator:
            raise HTTPException(403, "Only platform operators may perform this action")
        return principal
    return dependency


def require_admin_or_platform_operator():
    def dependency(principal: Principal = Depends(get_principal)) -> Principal:
        if principal.facilities is not None:
            raise _only_facilities()
        if not (principal.can("admin") or principal.is_platform_operator):
            raise HTTPException(403, f"Role '{principal.role}' lacks 'admin' permission")
        return principal
    return dependency
