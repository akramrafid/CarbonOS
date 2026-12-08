"""
Phase P2.0 — Universal dMRV Spine FastAPI Router (/api/dmrv/v2).
Exposes tenant-scoped Project, Methodology Profile, Monitoring Period, Immutable Evidence Vault,
QA Blocker Gates, Dual-Control Internal Approval, Period Restatement, and Strictly Read-Only VVB Portal.
"""
import datetime
import json
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, File, Form, Header, HTTPException, UploadFile
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from .auth import CarbonUser, require_permission
from .database import get_db
from .evidence_vault import build_lineage_ref, verify_artifact_integrity
from .project_models import (
    DmrvEvidenceArtifact,
    DmrvMonitoringPeriod,
    DmrvProject,
    DmrvQaFinding,
    DmrvVvbAccessGrant,
)
from .rate_limiter import rate_limit_upload
from .spine_service import (
    _assert_tenant,
    _get_period_scoped,
    _get_project_scoped,
    approve_period_internal,
    authenticate_vvb_token,
    bootstrap_default_methodology_profiles,
    create_monitoring_period,
    create_project,
    create_qa_finding,
    get_vvb_audit_pack,
    issue_vvb_access_grant,
    open_vvb_review,
    post_vvb_review_comment,
    register_evidence_artifact,
    resolve_qa_finding,
    restate_period,
    revoke_vvb_access_grant,
    submit_period_for_qa,
)

router = APIRouter(prefix="/api/dmrv/v2", tags=["Universal dMRV Spine"])

MAX_EVIDENCE_BYTES = 25 * 1024 * 1024  # 25 MB cap per uploaded artifact


# --- Request Schemas ---

class CreateProjectRequest(BaseModel):
    project_code: str = Field(..., min_length=2, max_length=64)
    project_name: str = Field(..., min_length=2, max_length=255)
    project_type: str = Field(..., description="ARR | MANGROVE | BIOCHAR | GROUPED_SOLAR")
    methodology_code: str = Field(..., description="VM0047 | VM0033 | VM0044 | PURO_BIOCHAR | AMS_ID | ACM0002")
    registry_target: str = "Verra VCS"
    country: str = "BD"
    division_district: Optional[str] = None
    aoi_geojson: Optional[str] = None
    crediting_start_date: Optional[datetime.date] = None
    crediting_end_date: Optional[datetime.date] = None


class CreatePeriodRequest(BaseModel):
    start_date: datetime.date
    end_date: datetime.date
    period_index: Optional[int] = None
    quantification_payload: Optional[Dict[str, Any]] = None


class RegisterExternalEvidenceRequest(BaseModel):
    artifact_type: str
    file_name: str
    content_type: str = "application/octet-stream"
    external_uri: str
    expected_sha256: str
    captured_at: Optional[datetime.datetime] = None
    gps_lat: Optional[float] = None
    gps_lng: Optional[float] = None
    device_id: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None


class CreateQaFindingRequest(BaseModel):
    rule_code: str = Field(..., min_length=2, max_length=64)
    severity: str = Field(..., description="BLOCKER | WARNING | INFO")
    message: str = Field(..., min_length=3)
    field_ref: Optional[str] = None


class ResolveQaFindingRequest(BaseModel):
    resolution_note: str = Field(..., min_length=3)
    status: str = "RESOLVED"


class SubmitPeriodRequest(BaseModel):
    quantification_payload: Optional[Dict[str, Any]] = None


class ApprovePeriodRequest(BaseModel):
    approval_note: str = ""


class RestatePeriodRequest(BaseModel):
    reason: str = Field(..., min_length=5)


class IssueVvbGrantRequest(BaseModel):
    vvb_organization: str = Field(..., min_length=2, max_length=255)
    vvb_reviewer_email: str = Field(..., min_length=5, max_length=255)
    accreditation_ref: Optional[str] = None
    period_id: Optional[str] = None
    expires_hours: int = Field(168, ge=1, le=2160)


class VvbCommentRequest(BaseModel):
    period_id: str
    comment_type: str = "CAR"  # CAR | CL | FAR | OBSERVATION
    finding_ref: Optional[str] = None
    body: str = Field(..., min_length=3)


# --- Serializers ---

def _serialize_project(p: DmrvProject) -> Dict[str, Any]:
    return {
        "id": p.id,
        "organization_id": p.organization_id,
        "created_by": p.created_by,
        "project_code": p.project_code,
        "project_name": p.project_name,
        "project_type": p.project_type,
        "methodology_code": p.methodology_code,
        "methodology_profile_id": p.methodology_profile_id,
        "registry_target": p.registry_target,
        "country": p.country,
        "division_district": p.division_district,
        "crediting_start_date": p.crediting_start_date.isoformat() if p.crediting_start_date else None,
        "crediting_end_date": p.crediting_end_date.isoformat() if p.crediting_end_date else None,
        "status": p.status,
        "created_at": p.created_at.isoformat() if p.created_at else None,
    }


def _serialize_period(p: DmrvMonitoringPeriod) -> Dict[str, Any]:
    return {
        "id": p.id,
        "organization_id": p.organization_id,
        "project_id": p.project_id,
        "period_index": p.period_index,
        "revision_number": p.revision_number,
        "parent_period_id": p.parent_period_id,
        "start_date": p.start_date.isoformat(),
        "end_date": p.end_date.isoformat(),
        "state": p.state,
        "prepared_by": p.prepared_by,
        "submitted_at": p.submitted_at.isoformat() if p.submitted_at else None,
        "approved_by": p.approved_by,
        "approved_at": p.approved_at.isoformat() if p.approved_at else None,
        "approval_note": p.approval_note,
        "restatement_reason": p.restatement_reason,
        "quantification": json.loads(p.quantification_json) if p.quantification_json else None,
        "locked_sha256": p.locked_sha256,
        "created_at": p.created_at.isoformat() if p.created_at else None,
    }


def _serialize_qa(f: DmrvQaFinding) -> Dict[str, Any]:
    return {
        "id": f.id,
        "period_id": f.period_id,
        "rule_code": f.rule_code,
        "severity": f.severity,
        "field_ref": f.field_ref,
        "message": f.message,
        "status": f.status,
        "raised_by": f.raised_by,
        "resolver_sub": f.resolver_sub,
        "resolution_note": f.resolution_note,
        "resolved_at": f.resolved_at.isoformat() if f.resolved_at else None,
        "created_at": f.created_at.isoformat() if f.created_at else None,
    }


# --- Methodology Profiles ---

@router.get("/methodology-profiles")
def list_methodology_profiles(
    db: Session = Depends(get_db),
    user: CarbonUser = Depends(require_permission("read")),
):
    profiles = bootstrap_default_methodology_profiles(db)
    return {
        "profiles": [
            {
                "id": pr.id,
                "methodology_code": pr.methodology_code,
                "project_type": pr.project_type,
                "version": pr.version,
                "standard_body": pr.standard_body,
                "title": pr.title,
                "parameters": json.loads(pr.parameters_json),
                "is_active": pr.is_active,
            }
            for pr in profiles
        ]
    }


# --- Projects ---

@router.post("/projects", status_code=201)
def api_create_project(
    body: CreateProjectRequest,
    db: Session = Depends(get_db),
    user: CarbonUser = Depends(require_permission("write")),
):
    proj = create_project(
        db=db,
        user=user,
        project_code=body.project_code,
        project_name=body.project_name,
        project_type=body.project_type,
        methodology_code=body.methodology_code,
        registry_target=body.registry_target,
        country=body.country,
        division_district=body.division_district,
        aoi_geojson=body.aoi_geojson,
        crediting_start_date=body.crediting_start_date,
        crediting_end_date=body.crediting_end_date,
    )
    return _serialize_project(proj)


@router.get("/projects")
def api_list_projects(
    project_type: Optional[str] = None,
    db: Session = Depends(get_db),
    user: CarbonUser = Depends(require_permission("read")),
):
    q = db.query(DmrvProject)
    if not user.is_platform_operator:
        q = q.filter(DmrvProject.organization_id == user.organization_id)
    if project_type:
        q = q.filter(DmrvProject.project_type == project_type.strip().upper())
    rows = q.order_by(DmrvProject.created_at.desc()).all()
    return {"projects": [_serialize_project(r) for r in rows]}


@router.get("/projects/{project_id}")
def api_get_project(
    project_id: str,
    db: Session = Depends(get_db),
    user: CarbonUser = Depends(require_permission("read")),
):
    proj = _get_project_scoped(db, user, project_id)
    return _serialize_project(proj)


# --- Monitoring Periods & Dual-Control Lifecycle ---

@router.post("/projects/{project_id}/periods", status_code=201)
def api_create_period(
    project_id: str,
    body: CreatePeriodRequest,
    db: Session = Depends(get_db),
    user: CarbonUser = Depends(require_permission("write")),
):
    period = create_monitoring_period(
        db=db,
        user=user,
        project_id=project_id,
        start_date=body.start_date,
        end_date=body.end_date,
        period_index=body.period_index,
        quantification_payload=body.quantification_payload,
    )
    return _serialize_period(period)


@router.get("/projects/{project_id}/periods")
def api_list_periods(
    project_id: str,
    db: Session = Depends(get_db),
    user: CarbonUser = Depends(require_permission("read")),
):
    proj = _get_project_scoped(db, user, project_id)
    periods = (
        db.query(DmrvMonitoringPeriod)
        .filter(DmrvMonitoringPeriod.project_id == proj.id)
        .order_by(DmrvMonitoringPeriod.period_index, DmrvMonitoringPeriod.revision_number)
        .all()
    )
    return {"periods": [_serialize_period(p) for p in periods]}


@router.post("/periods/{period_id}/submit")
def api_submit_period(
    period_id: str,
    body: SubmitPeriodRequest,
    db: Session = Depends(get_db),
    user: CarbonUser = Depends(require_permission("write")),
):
    period = submit_period_for_qa(db, user, period_id, body.quantification_payload)
    return _serialize_period(period)


@router.post("/periods/{period_id}/approve")
def api_approve_period(
    period_id: str,
    body: ApprovePeriodRequest,
    db: Session = Depends(get_db),
    user: CarbonUser = Depends(require_permission("review")),
):
    period = approve_period_internal(db, user, period_id, body.approval_note)
    return _serialize_period(period)


@router.post("/periods/{period_id}/open-vvb")
def api_open_vvb(
    period_id: str,
    db: Session = Depends(get_db),
    user: CarbonUser = Depends(require_permission("review")),
):
    period = open_vvb_review(db, user, period_id)
    return _serialize_period(period)


@router.post("/periods/{period_id}/restate", status_code=201)
def api_restate_period(
    period_id: str,
    body: RestatePeriodRequest,
    db: Session = Depends(get_db),
    user: CarbonUser = Depends(require_permission("review")),
):
    clone = restate_period(db, user, period_id, body.reason)
    return _serialize_period(clone)


# --- Immutable Evidence Vault ---

@router.post("/periods/{period_id}/evidence", status_code=201)
def api_register_external_evidence(
    period_id: str,
    body: RegisterExternalEvidenceRequest,
    db: Session = Depends(get_db),
    user: CarbonUser = Depends(require_permission("write")),
):
    art = register_evidence_artifact(
        db=db,
        user=user,
        period_id=period_id,
        artifact_type=body.artifact_type,
        file_name=body.file_name,
        content_type=body.content_type,
        external_uri=body.external_uri,
        expected_sha256=body.expected_sha256,
        captured_at=body.captured_at,
        gps_lat=body.gps_lat,
        gps_lng=body.gps_lng,
        device_id=body.device_id,
        metadata=body.metadata,
    )
    return build_lineage_ref(art)


@router.post("/periods/{period_id}/evidence/upload", status_code=201)
async def api_upload_evidence_bytes(
    period_id: str,
    artifact_type: str = Form(...),
    expected_sha256: Optional[str] = Form(None),
    gps_lat: Optional[float] = Form(None),
    gps_lng: Optional[float] = Form(None),
    device_id: Optional[str] = Form(None),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    user: CarbonUser = Depends(require_permission("write")),
    _rl: None = Depends(rate_limit_upload),
):
    content = await file.read(MAX_EVIDENCE_BYTES + 1)
    if len(content) > MAX_EVIDENCE_BYTES:
        raise HTTPException(status_code=413, detail="Evidence artifact exceeds 25 MB upload limit")
    art = register_evidence_artifact(
        db=db,
        user=user,
        period_id=period_id,
        artifact_type=artifact_type,
        file_name=file.filename or "evidence.bin",
        content_type=file.content_type or "application/octet-stream",
        content_bytes=content,
        expected_sha256=expected_sha256,
        gps_lat=gps_lat,
        gps_lng=gps_lng,
        device_id=device_id,
    )
    return build_lineage_ref(art)


@router.get("/periods/{period_id}/evidence")
def api_list_evidence(
    period_id: str,
    db: Session = Depends(get_db),
    user: CarbonUser = Depends(require_permission("read")),
):
    period = _get_period_scoped(db, user, period_id)
    arts = db.query(DmrvEvidenceArtifact).filter(DmrvEvidenceArtifact.period_id == period.id).all()
    return {"evidence": [build_lineage_ref(a) for a in arts]}


@router.get("/evidence/{artifact_id}/verify")
def api_verify_evidence(
    artifact_id: str,
    db: Session = Depends(get_db),
    user: CarbonUser = Depends(require_permission("read")),
):
    art = db.query(DmrvEvidenceArtifact).filter(DmrvEvidenceArtifact.id == artifact_id).first()
    if not art:
        raise HTTPException(status_code=404, detail="Evidence artifact not found")
    _assert_tenant(art, user, "Evidence artifact")
    check = verify_artifact_integrity(art.storage_uri, art.sha256)
    return {"artifact_id": art.id, **check}


# --- QA Findings & Blocker Gates ---

@router.post("/periods/{period_id}/qa-findings", status_code=201)
def api_create_qa_finding(
    period_id: str,
    body: CreateQaFindingRequest,
    db: Session = Depends(get_db),
    user: CarbonUser = Depends(require_permission("write")),
):
    finding = create_qa_finding(
        db=db,
        user=user,
        period_id=period_id,
        rule_code=body.rule_code,
        severity=body.severity,
        message=body.message,
        field_ref=body.field_ref,
    )
    return _serialize_qa(finding)


@router.post("/qa-findings/{finding_id}/resolve")
def api_resolve_qa_finding(
    finding_id: str,
    body: ResolveQaFindingRequest,
    db: Session = Depends(get_db),
    user: CarbonUser = Depends(require_permission("review")),
):
    finding = resolve_qa_finding(db, user, finding_id, body.resolution_note, body.status)
    return _serialize_qa(finding)


# --- VVB Access Grants (Tenant Admin / Reviewer Issuance) ---

@router.post("/projects/{project_id}/vvb-grants", status_code=201)
def api_issue_vvb_grant(
    project_id: str,
    body: IssueVvbGrantRequest,
    db: Session = Depends(get_db),
    user: CarbonUser = Depends(require_permission("review")),
):
    grant, raw_token = issue_vvb_access_grant(
        db=db,
        user=user,
        project_id=project_id,
        vvb_organization=body.vvb_organization,
        vvb_reviewer_email=body.vvb_reviewer_email,
        accreditation_ref=body.accreditation_ref,
        period_id=body.period_id,
        expires_hours=body.expires_hours,
    )
    return {
        "grant_id": grant.id,
        "project_id": grant.project_id,
        "period_id": grant.period_id,
        "vvb_organization": grant.vvb_organization,
        "vvb_reviewer_email": grant.vvb_reviewer_email,
        "expires_at": grant.expires_at.isoformat(),
        "access_token": raw_token,  # shown ONCE; only sha256 stored in DB
        "access_mode": "VVB_READ_ONLY",
    }


@router.post("/vvb-grants/{grant_id}/revoke")
def api_revoke_vvb_grant(
    grant_id: str,
    db: Session = Depends(get_db),
    user: CarbonUser = Depends(require_permission("review")),
):
    grant = revoke_vvb_access_grant(db, user, grant_id)
    return {"grant_id": grant.id, "is_revoked": grant.is_revoked, "revoked_at": grant.revoked_at.isoformat()}


# --- Strictly Read-Only VVB Portal Endpoints ---

def _require_vvb_grant(
    x_vvb_token: Optional[str] = Header(None, alias="X-VVB-Token"),
    db: Session = Depends(get_db),
) -> DmrvVvbAccessGrant:
    return authenticate_vvb_token(db, x_vvb_token or "")


@router.get("/vvb/audit-pack")
def api_vvb_audit_pack(
    grant: DmrvVvbAccessGrant = Depends(_require_vvb_grant),
    db: Session = Depends(get_db),
):
    return get_vvb_audit_pack(db, grant)


@router.post("/vvb/comments", status_code=201)
def api_vvb_post_comment(
    body: VvbCommentRequest,
    grant: DmrvVvbAccessGrant = Depends(_require_vvb_grant),
    db: Session = Depends(get_db),
):
    c = post_vvb_review_comment(
        db=db,
        grant=grant,
        period_id=body.period_id,
        comment_type=body.comment_type,
        body=body.body,
        finding_ref=body.finding_ref,
    )
    return {
        "id": c.id,
        "project_id": c.project_id,
        "period_id": c.period_id,
        "comment_type": c.comment_type,
        "finding_ref": c.finding_ref,
        "body": c.body,
        "vvb_organization": c.vvb_organization,
        "reviewer_email": c.reviewer_email,
        "created_at": c.created_at.isoformat(),
    }
@router.get("/system/readiness")
def get_dmrv_system_readiness(user: CarbonUser = Depends(require_permission("read"))):
    """Report pluggable worker queue & immutable evidence vault readiness for ops monitoring."""
    from .evidence_vault import vault_health_snapshot
    from .job_queue import queue_health_snapshot

    queue_status = queue_health_snapshot()
    vault_status = vault_health_snapshot()
    return {
        "status": "READY" if (queue_status.get("ready") and vault_status.get("ready")) else "DEGRADED",
        "queue": queue_status,
        "evidence_vault": vault_status,
        "checked_by": user.sub,
    }
