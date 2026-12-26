"""
No-login demonstration sessions for the ESG workspace.

Each visitor gets an isolated organization (is_demo=True) loaded by demo_seed.py, and signed two-hour tokens for four
people. The organization and the roles are never accepted from the client.
"""
import collections
import contextlib
import datetime
import logging
import os
import threading
import time
import uuid

from anyio import from_thread
from fastapi import APIRouter, BackgroundTasks, Depends, Header, HTTPException, Request, Response
from sqlalchemy.orm import Session
from starlette.requests import ClientDisconnect

from . import compliance_demo, demo_seed, tenancy
from .auth import Principal, expired_demo_subject, get_access_mode, mint_token, require
from .config import CORPUS_TENANT_DOCS
from .database import SessionLocal, get_db
from .ledger_models import EvidenceDocument
from .models import ESGDocument, ESGOrganization

log = logging.getLogger("esg.demo")

router = APIRouter(prefix="/demo", tags=["ESG No-Login Demo"])

TOKEN_SECONDS = 7200
PERSONAS = ("contributor", "reviewer", "owner", "auditor")
DISCLAIMER = ("DEMO WORKSPACE — SAMPLE DATA / NOT ASSURED. The company, factories, bills and readings are fictional. "
              "Records need a second person's approval, as in a real workspace.")


# [COMMENTED OUT FOR PERSONAL REFERENCE — decoupled from carbon_monitoring so standalone esg_app runs cleanly]
# from carbon_monitoring.rate_limiter import SlidingWindowRateLimiter as _RateLimiter
from .ratelimit import SlidingWindow as _SlidingWindow
_demo_session_limiter = _SlidingWindow(
    limit=max(1, int(os.getenv("ESG_DEMO_SESSION_RATE_LIMIT", "10"))),
    seconds=60.0,
)


_turns: collections.deque = collections.deque()  # who loads, and behind them who waits, in the order of arrival
_turn = threading.Condition()


@contextlib.contextmanager
def one_load_at_a_time(db: Session):
    """Load one workspace or one simulated factory at a time, first come first served, so a run of new visitors cannot keep every other
    write waiting.

    SQLite has one writer, and a waiting request looks again only every 100 ms. Workspaces loaded back to back took the
    lock each time before the others looked, until those failed with "database is locked". A plain lock has no order: a visitor
    could wait half a minute while others who came later were served.
    ponytail: one queue per process; PostgreSQL needs none, but there the work is Python and shares one core anyway.
    """
    me = object()
    with _turn:
        _turns.append(me)
        if not _turn.wait_for(lambda: _turns[0] is me, timeout=30):
            _turns.remove(me)
            raise HTTPException(503, "Many demonstrations are starting. Try again in a moment.", headers={"Retry-After": "10"})
    try:
        yield
        if db.get_bind().dialect.name == "sqlite":
            time.sleep(0.3)
    finally:
        with _turn:
            _turns.remove(me)
            _turn.notify_all()


def enforce_demo_upload_limits(db: Session, principal: Principal, file_size_bytes: int) -> None:
    """Apply demo-only upload kill-switch, per-file size cap, and per-demo-org file quota."""
    if not principal.is_demo:
        return
    if os.getenv("ESG_DEMO_UPLOADS_ENABLED", "true").strip().lower() in ("false", "0", "no", "off"):
        raise HTTPException(403, "Document uploads are disabled in demo mode on this deployment.")
    max_bytes = max(1, int(os.getenv("ESG_DEMO_MAX_UPLOAD_BYTES", str(5 * 1024 * 1024))))
    if file_size_bytes > max_bytes:
        limit_label = f"{max_bytes // (1024 * 1024)} MB" if max_bytes >= 1024 * 1024 else f"{max_bytes} bytes"
        raise HTTPException(413, f"Demo workspace uploads are limited to {limit_label} per file.")
    max_uploads = max(1, int(os.getenv("ESG_DEMO_MAX_UPLOADS_PER_ORG", "5")))
    documents = db.query(ESGDocument.id).filter(ESGDocument.tenant_id == principal.organization_id, ESGDocument.corpus ==
                                                CORPUS_TENANT_DOCS, ESGDocument.file_type != "evidence").count()
    # The documents that come with the dataset do not use up the visitor's allowance.
    evidence = db.query(EvidenceDocument.id).filter(EvidenceDocument.organization_id == principal.organization_id,
                                                    EvidenceDocument.sha256.isnot(None),
                                                    EvidenceDocument.origin != "demo_dataset").count()
    if documents + evidence >= max_uploads:
        raise HTTPException(
            429,
            f"Demo workspace upload quota reached ({max_uploads} files max). Reset the demo workspace to test additional files.",
            headers={"Retry-After": "60"},
        )


_spare: list = []  # workspaces that nobody has been given yet, oldest first: (sub, seeded)


def _load(db: Session) -> tuple:
    sub = f"demo-{uuid.uuid4().hex[:12]}"
    tenancy.bind(db, user_sub=sub, demo_maintenance="1")
    demo_seed.purge_expired(db, older_than=datetime.timedelta(seconds=2 * TOKEN_SECONDS))
    return sub, demo_seed.seed_demo_organization(db, sub=sub)


def _new_workspace(db: Session, gone=lambda: False) -> tuple:
    """A visitor who had to wait looks again whether a workspace was prepared meanwhile. Without this look every visit in a run of
    visitors cost two workspaces, their own and a prepared one, and the last ones waited half a minute. For somebody who has left
    the page while waiting nothing is loaded: the people behind would wait for it."""
    with one_load_at_a_time(db):
        if gone():
            raise HTTPException(503, "The visitor has left")
        return _take_spare(db) or _load(db)


def _keep_ready() -> int:
    """How many workspaces are kept ready: ESG_DEMO_PREPARE_NEXT is `true` for one, or a number up to 5; anything else is none."""
    asked = os.getenv("ESG_DEMO_PREPARE_NEXT", "").strip().lower()
    return 1 if asked == "true" else min(int(asked), 5) if asked.isdecimal() else 0


def prepare_spare() -> None:
    """Load the next visitors' workspaces now, so that they do not wait. A second one ready is for visitors who arrive together; it costs
    one load once, and after that every visit still costs one. People who wait come first: this waits until nobody does.

    ponytail: per process, kept in memory. After a restart an unused one is removed like any expired workspace.
    """
    if get_access_mode() != "isolated_demo":
        return
    try:
        while len(_spare) < _keep_ready():
            with _turn:
                if not _turn.wait_for(lambda: not _turns, timeout=60):
                    return  # the visitors who are waiting prepare the next one after their own
            with SessionLocal() as db, one_load_at_a_time(db):
                if len(_spare) < _keep_ready():
                    _spare.append(_load(db))
    except Exception:  # the next visitor's own request loads the workspace, and reports what is wrong
        log.exception("No demo workspace could be prepared")


def _take_spare(db: Session):
    """The prepared workspace, for exactly one visitor; its lifetime starts now. None when there is none."""
    try:
        sub, seeded = _spare.pop(0)
    except IndexError:
        return None
    tenancy.bind(db, user_sub=sub, organization_id=seeded["organization_id"])
    org = db.get(ESGOrganization, seeded["organization_id"])
    if org is None:  # removed as expired by another process
        return None
    org.created_at = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)  # the column holds naive UTC
    db.commit()
    return sub, seeded


def _runtime() -> str:
    """Where this service runs, shown in the workspace: the presenter's machine or a hosted server."""
    return "offline_local" if os.getenv("ESG_DEMO_RUNTIME", "").strip().lower() == "offline_local" else "hosted"


@router.get("/status")
def demo_status():
    """Whether demonstrations are enabled here, and which dataset they show."""
    mode = get_access_mode()
    enabled = mode in ("isolated_demo", "local_dev")
    return {
        "access_mode": mode,
        "demo_enabled": enabled,
        "label": "DEMO WORKSPACE — SAMPLE DATA / NOT ASSURED",
        "runtime": _runtime(),
        "dataset": demo_seed.dataset() if enabled else None,
    }


def _session_response(sub: str, seeded: dict) -> dict:
    roles = demo_seed.fixture()["people"]
    personas = {}
    for person in PERSONAS:
        person_sub = demo_seed.subject(sub, person)
        personas[person] = {"sub": person_sub, "role": roles[person],
                            "token": mint_token(sub=person_sub, exp_seconds=TOKEN_SECONDS, is_demo=True, email_verified=False)}
    other = compliance_demo.principal(sub, seeded["organization_id"])  # the fictional supplier: another organization of the same visitor
    personas["supplier"] = {"sub": other.sub, "role": other.role, "organization_id": other.organization_id, "organization_name": compliance_demo.examples()["supplier"]["name"],
                            "token": mint_token(sub=other.sub, exp_seconds=TOKEN_SECONDS, is_demo=True, email=other.verified_email, email_verified=True)}
    expires_at = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(seconds=TOKEN_SECONDS)
    return {
        "access_token": personas["owner"]["token"],
        "token": personas["owner"]["token"],
        "token_type": "bearer",
        "expires_in": TOKEN_SECONDS,
        "tenant_id": seeded["organization_id"],
        "organization_id": seeded["organization_id"],
        "organization_name": seeded["organization_name"],
        "role": roles["owner"],
        "reviewer_token": personas["reviewer"]["token"],
        "reviewer_role": roles["reviewer"],
        "is_demo": True,
        "expires_at": expires_at.isoformat(),
        "runtime": _runtime(),
        "dataset": demo_seed.dataset(),
        "personas": personas,
        "seed_summary": seeded,
        "disclaimer": DISCLAIMER,
    }


def _allowed_demo_origins() -> set:
    raw = os.getenv(
        "ALLOWED_ORIGINS",
        "http://localhost:5173,http://localhost:3000,http://127.0.0.1:3000",
    )
    return {o.strip().rstrip("/").lower() for o in raw.split(",") if o.strip()}


def _limit_new_sessions(request: Request) -> None:
    client_ip = request.client.host if (request.client and request.client.host) else "127.0.0.1"
    if os.getenv("TRUST_PROXY_HEADERS", "false").lower() == "true":
        forwarded = request.headers.get("X-Forwarded-For", "")
        hops = [h.strip() for h in forwarded.split(",") if h.strip()]
        if hops:
            client_ip = hops[-1]
    if not _demo_session_limiter.hit(client_ip):
        raise HTTPException(429, "Too many demo sessions created; retry in a minute", headers={"Retry-After": "60"})


async def _has_left(request: Request) -> bool:
    try:
        await request.body()  # the layers around the service hand over the empty body first, and only then that the visitor is gone
        return await request.is_disconnected()
    except ClientDisconnect:
        return True


@router.post("/session")
def create_demo_session(request: Request, background: BackgroundTasks, db: Session = Depends(get_db)):
    """
    Public unauthenticated bootstrap endpoint for zero-friction demo access.
    Only active when ESG_ACCESS_MODE is isolated_demo or local_dev.
    Enforces Origin allow-list whenever a browser Origin header is present (mitigating
    blind cross-site CORS-simple POST flooding of isolated demo tenants).
    Returns signed short-lived JWT tokens for an isolated demo tenant.
    """
    mode = get_access_mode()
    if mode not in ("isolated_demo", "local_dev"):
        raise HTTPException(403, "Demo session provisioning is disabled on this deployment.")

    origin = (request.headers.get("origin") or "").strip().rstrip("/").lower()
    if origin and origin not in _allowed_demo_origins():
        raise HTTPException(403, "Untrusted origin for demo session provisioning.")

    _limit_new_sessions(request)

    sub, seeded = _take_spare(db) or _new_workspace(db, gone=lambda: from_thread.run(_has_left, request))
    background.add_task(prepare_spare)
    log.info("Provisioned demo workspace org_id=%s sub=%s", seeded["organization_id"], sub)
    return _session_response(sub, seeded)


@router.post("/renew")
def renew_demo_session(request: Request, authorization: str = Header(""), db: Session = Depends(get_db)):
    """New tokens for a demonstration workspace that still exists, so an expired session loses no work."""
    sub = expired_demo_subject(authorization, TOKEN_SECONDS)
    if get_access_mode() not in ("isolated_demo", "local_dev"):
        raise HTTPException(403, "Demo sessions are disabled on this deployment.")
    _limit_new_sessions(request)
    tenancy.bind(db, user_sub=sub)
    org = db.query(ESGOrganization).filter_by(created_by_sub=sub, is_demo=True).first()
    if org is None:
        raise HTTPException(404, "This demonstration workspace no longer exists")
    return _session_response(sub, {"organization_id": org.id, "organization_name": org.name})


@router.post("/reset")
def reset_demo_session(
    principal: Principal = Depends(require("admin")),
    db: Session = Depends(get_db),
):
    """Put the demonstration workspace back to the dataset's starting state. Never available to a real organization."""
    if not principal.is_demo:
        raise HTTPException(403, "Reset operation is restricted to demo workspaces.")
    if principal.sub.endswith(compliance_demo.SUFFIX):
        raise HTTPException(403, "The fictional supplier is reset together with the factory's workspace.")
    with one_load_at_a_time(db):
        seeded = demo_seed.seed_demo_organization(db, sub=principal.sub, org_id=principal.organization_id)
    log.info("Reset demo workspace org=%s sub=%s", principal.organization_id, principal.sub)
    return _session_response(principal.sub, seeded)


@router.get("/sample-bill")
def sample_bill(scan: bool = False, principal: Principal = Depends(require("read"))):
    """The fictional bill the visitor uploads, as a file with text or as a scan. The page itself says it is not real."""
    if not principal.is_demo:
        raise HTTPException(403, "The sample bill is only for demo workspaces.")
    name = demo_seed.live_bill()["file"]
    if scan:
        name = name.replace(".pdf", "-scan.jpg")
    return Response((demo_seed.FIXTURE_DIR / "bills" / name).read_bytes(), media_type="image/jpeg" if scan else "application/pdf",
                    headers={"Content-Disposition": f'attachment; filename="{name}"', "X-Content-Type-Options": "nosniff"})
