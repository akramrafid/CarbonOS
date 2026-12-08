"""
Phase P2.0 — Universal dMRV Spine Service Layer.
Enforces:
  - Project type <-> methodology compatibility
  - Monitoring period state machine & immutable restatement cloning
  - Dual-control internal approval (preparer != approver)
  - Fail-closed QA blocker gates before lock
  - Canonical SHA-256 period lock hashing
  - Strictly read-only, SHA-256-hashed, time-boxed VVB access grants
"""
import datetime
import hashlib
import json
import secrets
from typing import Any, Dict, List, Optional, Tuple
from fastapi import HTTPException
from sqlalchemy.orm import Session

from .auth import CarbonUser
from .evidence_vault import (
    SHA256_RE,
    VALID_ARTIFACT_TYPES,
    build_lineage_ref,
    canonical_json_sha256,
    store_evidence_bytes,
    verify_artifact_integrity,
)
from .project_models import (
    DmrvEvidenceArtifact,
    DmrvMethodologyProfile,
    DmrvMonitoringPeriod,
    DmrvProject,
    DmrvQaFinding,
    DmrvVvbAccessGrant,
    DmrvVvbReviewComment,
)

PROJECT_METHODOLOGY_MAP = {
    "ARR": {"VM0047"},
    "MANGROVE": {"VM0033"},
    "BIOCHAR": {"VM0044", "PURO_BIOCHAR"},
    "GROUPED_SOLAR": {"AMS_ID", "ACM0002"},
}

LOCKED_PERIOD_STATES = frozenset({"APPROVED_INTERNAL", "VVB_IN_REVIEW", "VERIFIED", "RESTATED"})
VALID_QA_SEVERITIES = frozenset({"BLOCKER", "WARNING", "INFO"})
VALID_VVB_COMMENT_TYPES = frozenset({"CAR", "CL", "FAR", "OBSERVATION"})

DEFAULT_METHODOLOGY_PROFILES: List[Dict[str, Any]] = [
    {
        "methodology_code": "VM0047",
        "project_type": "ARR",
        "version": "1.0",
        "standard_body": "Verra VCS",
        "title": "Afforestation, Reforestation, and Revegetation (ARR) Using Dynamic Baselines",
        "parameters": {
            "pools": ["AGB", "BGB", "DEADWOOD", "LITTER", "SOC_30CM"],
            "allometry": "Chave_2014_or_Local_BD",
            "soil_core_depth_cm": 30,
            "requires_epoch_delta": True,
            "target_precision_ci": 0.90,
            "target_rme_pct": 10.0,
            "required_artifacts": ["FIELD_SHEET", "GPS_TRACK", "LAND_RECORD"],
        },
    },
    {
        "methodology_code": "VM0033",
        "project_type": "MANGROVE",
        "version": "2.1",
        "standard_body": "Verra VCS",
        "title": "Methodology for Tidal Wetland and Seagrass Restoration",
        "parameters": {
            "pools": ["AGB", "BGB", "DEADWOOD", "LITTER", "SOC_100CM"],
            "allometry": "Komiyama_Mangrove",
            "soil_core_depth_cm": 100,
            "salinity_ch4_threshold_ppt": 18.0,
            "requires_epoch_delta": True,
            "required_artifacts": ["FIELD_SHEET", "LAB_CERT", "GPS_TRACK"],
        },
    },
    {
        "methodology_code": "VM0044",
        "project_type": "BIOCHAR",
        "version": "1.1",
        "standard_body": "Verra VCS",
        "title": "Methodology for Biochar Utilization in Soil and Non-Soil Applications",
        "parameters": {
            "max_hc_org_molar_ratio": 0.70,
            "requires_heavy_metals_pass": True,
            "requires_pah_pass": True,
            "requires_fpic_agreement": True,
            "required_artifacts": ["LAB_CERT", "MOU_PDF", "PHOTO", "GPS_TRACK"],
        },
    },
    {
        "methodology_code": "PURO_BIOCHAR",
        "project_type": "BIOCHAR",
        "version": "2022-v3",
        "standard_body": "Puro.earth",
        "title": "Puro Standard Biochar Carbon Removal Methodology",
        "parameters": {
            "max_hc_org_molar_ratio": 0.70,
            "requires_heavy_metals_pass": True,
            "requires_pah_pass": True,
            "required_artifacts": ["LAB_CERT", "PHOTO", "GPS_TRACK"],
        },
    },
    {
        "methodology_code": "AMS_ID",
        "project_type": "GROUPED_SOLAR",
        "version": "18.0",
        "standard_body": "UNFCCC CDM / Verra",
        "title": "Grid Connected Renewable Electricity Generation (Small-Scale Grouped Solar <= 15 MW)",
        "parameters": {
            "max_instance_mw": 15.0,
            "grid_factor_kind": "combined_margin",
            "requires_valid_meter_calibration": True,
            "required_artifacts": ["METER_CSV", "LAB_CERT"],
        },
    },
    {
        "methodology_code": "ACM0002",
        "project_type": "GROUPED_SOLAR",
        "version": "21.0",
        "standard_body": "UNFCCC CDM / Verra",
        "title": "Grid-Connected Electricity Generation from Renewable Sources (Large-Scale)",
        "parameters": {
            "grid_factor_kind": "combined_margin",
            "requires_valid_meter_calibration": True,
            "required_artifacts": ["METER_CSV", "LAB_CERT"],
        },
    },
]


def bootstrap_default_methodology_profiles(db: Session) -> List[DmrvMethodologyProfile]:
    existing = {
        row.methodology_code: row
        for row in db.query(DmrvMethodologyProfile).all()
    }
    created = False
    for spec in DEFAULT_METHODOLOGY_PROFILES:
        if spec["methodology_code"] not in existing:
            row = DmrvMethodologyProfile(
                methodology_code=spec["methodology_code"],
                project_type=spec["project_type"],
                version=spec["version"],
                standard_body=spec["standard_body"],
                title=spec["title"],
                parameters_json=json.dumps(spec["parameters"], sort_keys=True),
                is_active=True,
            )
            db.add(row)
            existing[spec["methodology_code"]] = row
            created = True
    if created:
        db.commit()
    return sorted(existing.values(), key=lambda r: r.methodology_code)


def _assert_tenant(entity, user: CarbonUser, label: str = "resource") -> None:
    if user.is_platform_operator:
        return
    if getattr(entity, "organization_id", None) != user.organization_id:
        raise HTTPException(status_code=404, detail=f"{label} not found in your organization")


def _get_project_scoped(db: Session, user: CarbonUser, project_id: str) -> DmrvProject:
    proj = db.query(DmrvProject).filter(DmrvProject.id == project_id).first()
    if not proj:
        raise HTTPException(status_code=404, detail="dMRV project not found")
    _assert_tenant(proj, user, "dMRV project")
    return proj


def _get_period_scoped(db: Session, user: CarbonUser, period_id: str) -> DmrvMonitoringPeriod:
    period = db.query(DmrvMonitoringPeriod).filter(DmrvMonitoringPeriod.id == period_id).first()
    if not period:
        raise HTTPException(status_code=404, detail="Monitoring period not found")
    _assert_tenant(period, user, "Monitoring period")
    return period


def create_project(
    db: Session,
    user: CarbonUser,
    project_code: str,
    project_name: str,
    project_type: str,
    methodology_code: str,
    registry_target: str = "Verra VCS",
    country: str = "BD",
    division_district: Optional[str] = None,
    aoi_geojson: Optional[str] = None,
    crediting_start_date: Optional[datetime.date] = None,
    crediting_end_date: Optional[datetime.date] = None,
) -> DmrvProject:
    ptype = (project_type or "").strip().upper()
    mcode = (methodology_code or "").strip().upper()
    if ptype not in PROJECT_METHODOLOGY_MAP:
        raise HTTPException(status_code=422, detail=f"Unsupported project_type '{ptype}'. Allowed: {sorted(PROJECT_METHODOLOGY_MAP.keys())}")
    if mcode not in PROJECT_METHODOLOGY_MAP[ptype]:
        raise HTTPException(
            status_code=422,
            detail=f"Methodology '{mcode}' is incompatible with project_type '{ptype}'. Allowed: {sorted(PROJECT_METHODOLOGY_MAP[ptype])}",
        )
    if crediting_start_date and crediting_end_date and crediting_end_date <= crediting_start_date:
        raise HTTPException(status_code=422, detail="crediting_end_date must be strictly after crediting_start_date")
    if aoi_geojson:
        try:
            parsed = json.loads(aoi_geojson)
            if not isinstance(parsed, dict) or parsed.get("type") not in {"Polygon", "MultiPolygon", "Feature", "FeatureCollection"}:
                raise ValueError("Invalid GeoJSON geometry type")
        except Exception as err:
            raise HTTPException(status_code=422, detail=f"Invalid aoi_geojson: {err}")

    code_clean = (project_code or "").strip()
    if not code_clean:
        raise HTTPException(status_code=422, detail="project_code is required")
    dup = db.query(DmrvProject).filter(
        DmrvProject.organization_id == user.organization_id,
        DmrvProject.project_code == code_clean,
    ).first()
    if dup:
        raise HTTPException(status_code=409, detail=f"project_code '{code_clean}' already exists in this organization")

    bootstrap_default_methodology_profiles(db)
    profile = db.query(DmrvMethodologyProfile).filter(DmrvMethodologyProfile.methodology_code == mcode).first()

    proj = DmrvProject(
        organization_id=user.organization_id,
        created_by=user.sub,
        project_code=code_clean,
        project_name=project_name.strip(),
        project_type=ptype,
        methodology_code=mcode,
        methodology_profile_id=profile.id if profile else None,
        registry_target=registry_target.strip() or "Verra VCS",
        country=(country or "BD").strip().upper()[:8],
        division_district=division_district.strip() if division_district else None,
        aoi_geojson=aoi_geojson,
        crediting_start_date=crediting_start_date,
        crediting_end_date=crediting_end_date,
        status="ACTIVE",
    )
    db.add(proj)
    db.commit()
    db.refresh(proj)
    return proj


def create_monitoring_period(
    db: Session,
    user: CarbonUser,
    project_id: str,
    start_date: datetime.date,
    end_date: datetime.date,
    period_index: Optional[int] = None,
    quantification_payload: Optional[Dict[str, Any]] = None,
) -> DmrvMonitoringPeriod:
    proj = _get_project_scoped(db, user, project_id)
    if end_date <= start_date:
        raise HTTPException(status_code=422, detail="Monitoring period end_date must be strictly after start_date")

    existing_active = db.query(DmrvMonitoringPeriod).filter(
        DmrvMonitoringPeriod.project_id == proj.id,
        DmrvMonitoringPeriod.state != "RESTATED",
    ).all()
    for p in existing_active:
        if start_date < p.end_date and end_date > p.start_date:
            raise HTTPException(
                status_code=409,
                detail=f"Monitoring period [{start_date}, {end_date}] overlaps active period #{p.period_index} [{p.start_date}, {p.end_date}].",
            )

    if period_index is None:
        max_idx = max((p.period_index for p in existing_active), default=0)
        period_index = max_idx + 1
    elif period_index <= 0:
        raise HTTPException(status_code=422, detail="period_index must be >= 1")

    period = DmrvMonitoringPeriod(
        organization_id=proj.organization_id,
        project_id=proj.id,
        period_index=period_index,
        revision_number=1,
        start_date=start_date,
        end_date=end_date,
        state="DRAFT",
        prepared_by=user.sub,
        quantification_json=json.dumps(quantification_payload, sort_keys=True) if quantification_payload is not None else None,
    )
    db.add(period)
    db.commit()
    db.refresh(period)
    return period


def register_evidence_artifact(
    db: Session,
    user: CarbonUser,
    period_id: str,
    artifact_type: str,
    file_name: str,
    content_type: str = "application/octet-stream",
    content_bytes: Optional[bytes] = None,
    external_uri: Optional[str] = None,
    expected_sha256: Optional[str] = None,
    captured_at: Optional[datetime.datetime] = None,
    gps_lat: Optional[float] = None,
    gps_lng: Optional[float] = None,
    device_id: Optional[str] = None,
    metadata: Optional[Dict[str, Any]] = None,
) -> DmrvEvidenceArtifact:
    period = _get_period_scoped(db, user, period_id)
    if period.state in LOCKED_PERIOD_STATES:
        raise HTTPException(
            status_code=409,
            detail=f"Cannot attach evidence to locked monitoring period (state={period.state}). Create a restatement revision instead.",
        )

    atype = (artifact_type or "").strip().upper()
    if atype not in VALID_ARTIFACT_TYPES:
        raise HTTPException(status_code=422, detail=f"Invalid artifact_type '{atype}'. Allowed: {sorted(VALID_ARTIFACT_TYPES)}")

    if content_bytes is not None:
        try:
            storage_uri, digest, byte_size = store_evidence_bytes(
                organization_id=period.organization_id,
                project_id=period.project_id,
                file_name=file_name,
                content=content_bytes,
                expected_sha256=expected_sha256,
            )
        except ValueError as err:
            raise HTTPException(status_code=400, detail=str(err))
    else:
        if not external_uri or not expected_sha256:
            raise HTTPException(status_code=422, detail="Either raw content_bytes or (external_uri + expected_sha256) is required.")
        norm_hash = expected_sha256.strip().lower()
        if not SHA256_RE.match(norm_hash):
            raise HTTPException(status_code=422, detail="expected_sha256 must be a 64-character lowercase hex SHA-256 digest.")
        storage_uri = external_uri.strip()
        digest = norm_hash
        byte_size = 0

    artifact = DmrvEvidenceArtifact(
        organization_id=period.organization_id,
        project_id=period.project_id,
        period_id=period.id,
        artifact_type=atype,
        file_name=file_name.strip(),
        content_type=content_type or "application/octet-stream",
        byte_size=byte_size,
        storage_uri=storage_uri,
        sha256=digest,
        captured_at=captured_at,
        gps_lat=gps_lat,
        gps_lng=gps_lng,
        device_id=device_id,
        metadata_json=json.dumps(metadata, sort_keys=True) if metadata else None,
        uploaded_by=user.sub,
        immutable=True,
    )
    db.add(artifact)
    db.commit()
    db.refresh(artifact)
    return artifact


def create_qa_finding(
    db: Session,
    user: CarbonUser,
    period_id: str,
    rule_code: str,
    severity: str,
    message: str,
    field_ref: Optional[str] = None,
) -> DmrvQaFinding:
    period = _get_period_scoped(db, user, period_id)
    if period.state in LOCKED_PERIOD_STATES:
        raise HTTPException(status_code=409, detail=f"Cannot create QA finding on locked period (state={period.state})")
    sev = (severity or "").strip().upper()
    if sev not in VALID_QA_SEVERITIES:
        raise HTTPException(status_code=422, detail=f"Invalid QA severity '{sev}'. Allowed: {sorted(VALID_QA_SEVERITIES)}")

    finding = DmrvQaFinding(
        organization_id=period.organization_id,
        period_id=period.id,
        rule_code=rule_code.strip().upper(),
        severity=sev,
        field_ref=field_ref,
        message=message.strip(),
        status="OPEN",
        raised_by=user.sub,
    )
    db.add(finding)
    db.commit()
    db.refresh(finding)
    return finding


def resolve_qa_finding(
    db: Session,
    user: CarbonUser,
    finding_id: str,
    resolution_note: str,
    new_status: str = "RESOLVED",
) -> DmrvQaFinding:
    finding = db.query(DmrvQaFinding).filter(DmrvQaFinding.id == finding_id).first()
    if not finding:
        raise HTTPException(status_code=404, detail="QA finding not found")
    _assert_tenant(finding, user, "QA finding")
    period = _get_period_scoped(db, user, finding.period_id)
    if period.state in LOCKED_PERIOD_STATES:
        raise HTTPException(status_code=409, detail=f"Cannot modify QA finding on locked period (state={period.state})")

    st = (new_status or "RESOLVED").strip().upper()
    if st not in {"RESOLVED", "WAIVED"}:
        raise HTTPException(status_code=422, detail="Resolution status must be RESOLVED or WAIVED")
    if finding.severity == "BLOCKER" and st == "WAIVED":
        raise HTTPException(status_code=422, detail="BLOCKER QA findings cannot be waived; they must be RESOLVED with evidence.")
    if not (resolution_note or "").strip():
        raise HTTPException(status_code=422, detail="resolution_note is required")

    finding.status = st
    finding.resolver_sub = user.sub
    finding.resolution_note = resolution_note.strip()
    finding.resolved_at = datetime.datetime.utcnow()
    db.commit()
    db.refresh(finding)
    return finding


def submit_period_for_qa(
    db: Session,
    user: CarbonUser,
    period_id: str,
    quantification_payload: Optional[Dict[str, Any]] = None,
) -> DmrvMonitoringPeriod:
    period = _get_period_scoped(db, user, period_id)
    if period.state != "DRAFT":
        raise HTTPException(status_code=409, detail=f"Only DRAFT periods can be submitted for QA (current={period.state})")
    if quantification_payload is not None:
        period.quantification_json = json.dumps(quantification_payload, sort_keys=True)
    period.state = "SUBMITTED_QA"
    period.prepared_by = user.sub
    period.submitted_at = datetime.datetime.utcnow()
    db.commit()
    db.refresh(period)
    return period


def approve_period_internal(
    db: Session,
    user: CarbonUser,
    period_id: str,
    approval_note: str = "",
) -> DmrvMonitoringPeriod:
    if not user.can("review"):
        raise HTTPException(status_code=403, detail=f"Forbidden: role '{user.role}' lacks 'review' permission")

    period = _get_period_scoped(db, user, period_id)
    if period.state != "SUBMITTED_QA":
        raise HTTPException(status_code=409, detail=f"Only SUBMITTED_QA periods can be approved internally (current={period.state})")

    # Hard Gate 1: Dual-Control Separation of Duties
    if period.prepared_by and period.prepared_by == user.sub:
        raise HTTPException(
            status_code=409,
            detail="DualControlViolation: the preparer who submitted this monitoring period cannot internally approve it.",
        )

    # Hard Gate 2: Zero Open BLOCKER QA Findings
    open_blockers = db.query(DmrvQaFinding).filter(
        DmrvQaFinding.period_id == period.id,
        DmrvQaFinding.severity == "BLOCKER",
        DmrvQaFinding.status == "OPEN",
    ).all()
    if open_blockers:
        codes = [f.rule_code for f in open_blockers]
        raise HTTPException(
            status_code=422,
            detail={
                "error": "OpenQaBlockers",
                "message": "Monitoring period cannot be locked while BLOCKER QA findings remain OPEN.",
                "blocker_rule_codes": codes,
            },
        )

    # Hard Gate 3: Substantiating Immutable Evidence Required & Verified Intact
    artifacts = db.query(DmrvEvidenceArtifact).filter(DmrvEvidenceArtifact.period_id == period.id).order_by(DmrvEvidenceArtifact.id).all()
    if not artifacts:
        raise HTTPException(
            status_code=422,
            detail="MissingEvidence: at least one immutable SHA-256 evidence artifact must be attached before internal approval.",
        )
    for art in artifacts:
        check = verify_artifact_integrity(art.storage_uri, art.sha256)
        if not check["intact"]:
            raise HTTPException(
                status_code=422,
                detail=f"EvidenceIntegrityFailure on artifact {art.id}: {check['detail']}",
            )

    proj = _get_project_scoped(db, user, period.project_id)
    all_findings = db.query(DmrvQaFinding).filter(DmrvQaFinding.period_id == period.id).order_by(DmrvQaFinding.id).all()
    lock_payload = {
        "project_id": proj.id,
        "project_type": proj.project_type,
        "methodology_code": proj.methodology_code,
        "period_id": period.id,
        "period_index": period.period_index,
        "revision_number": period.revision_number,
        "start_date": period.start_date.isoformat(),
        "end_date": period.end_date.isoformat(),
        "prepared_by": period.prepared_by,
        "approved_by": user.sub,
        "quantification": json.loads(period.quantification_json) if period.quantification_json else None,
        "evidence": [{"id": a.id, "type": a.artifact_type, "sha256": a.sha256} for a in artifacts],
        "qa_findings": [{"id": f.id, "rule_code": f.rule_code, "severity": f.severity, "status": f.status} for f in all_findings],
    }

    period.locked_sha256 = canonical_json_sha256(lock_payload)
    period.state = "APPROVED_INTERNAL"
    period.approved_by = user.sub
    period.approved_at = datetime.datetime.utcnow()
    period.approval_note = (approval_note or "").strip() or None
    db.commit()
    db.refresh(period)
    return period


def open_vvb_review(db: Session, user: CarbonUser, period_id: str) -> DmrvMonitoringPeriod:
    if not user.can("review"):
        raise HTTPException(status_code=403, detail="Review permission required to open VVB review")
    period = _get_period_scoped(db, user, period_id)
    if period.state != "APPROVED_INTERNAL":
        raise HTTPException(status_code=409, detail=f"Period must be APPROVED_INTERNAL before opening VVB review (current={period.state})")
    period.state = "VVB_IN_REVIEW"
    db.commit()
    db.refresh(period)
    return period


def restate_period(
    db: Session,
    user: CarbonUser,
    period_id: str,
    reason: str,
) -> DmrvMonitoringPeriod:
    if not user.can("review"):
        raise HTTPException(status_code=403, detail="Review permission required to initiate period restatement")
    if not (reason or "").strip():
        raise HTTPException(status_code=422, detail="restatement_reason is required")

    orig = _get_period_scoped(db, user, period_id)
    if orig.state not in {"APPROVED_INTERNAL", "VVB_IN_REVIEW", "VERIFIED"}:
        raise HTTPException(status_code=409, detail=f"Only locked periods can be restated (current={orig.state})")

    # Keep original immutable (locked_sha256 preserved); mark state RESTATED and create revision N+1
    orig.state = "RESTATED"
    clone = DmrvMonitoringPeriod(
        organization_id=orig.organization_id,
        project_id=orig.project_id,
        period_index=orig.period_index,
        revision_number=orig.revision_number + 1,
        parent_period_id=orig.id,
        start_date=orig.start_date,
        end_date=orig.end_date,
        state="DRAFT",
        prepared_by=user.sub,
        restatement_reason=reason.strip(),
        quantification_json=orig.quantification_json,
    )
    db.add(clone)
    db.commit()
    db.refresh(clone)
    return clone


def issue_vvb_access_grant(
    db: Session,
    user: CarbonUser,
    project_id: str,
    vvb_organization: str,
    vvb_reviewer_email: str,
    accreditation_ref: Optional[str] = None,
    period_id: Optional[str] = None,
    expires_hours: int = 168,
) -> Tuple[DmrvVvbAccessGrant, str]:
    if not user.can("review"):
        raise HTTPException(status_code=403, detail="Review or admin permission required to issue VVB access grant")
    proj = _get_project_scoped(db, user, project_id)
    if period_id:
        p = _get_period_scoped(db, user, period_id)
        if p.project_id != proj.id:
            raise HTTPException(status_code=422, detail="period_id does not belong to the specified project")
    if expires_hours < 1 or expires_hours > 2160:
        raise HTTPException(status_code=422, detail="expires_hours must be between 1 and 2160 (90 days)")

    raw_token = f"vvb_{secrets.token_urlsafe(32)}"
    token_hash = hashlib.sha256(raw_token.encode("utf-8")).hexdigest()

    grant = DmrvVvbAccessGrant(
        organization_id=proj.organization_id,
        project_id=proj.id,
        period_id=period_id,
        vvb_organization=vvb_organization.strip(),
        vvb_reviewer_email=vvb_reviewer_email.strip().lower(),
        accreditation_ref=accreditation_ref.strip() if accreditation_ref else None,
        token_sha256=token_hash,
        issued_by=user.sub,
        expires_at=datetime.datetime.utcnow() + datetime.timedelta(hours=expires_hours),
        is_revoked=False,
    )
    db.add(grant)
    db.commit()
    db.refresh(grant)
    return grant, raw_token


def revoke_vvb_access_grant(db: Session, user: CarbonUser, grant_id: str) -> DmrvVvbAccessGrant:
    if not user.can("review"):
        raise HTTPException(status_code=403, detail="Review or admin permission required to revoke VVB grant")
    grant = db.query(DmrvVvbAccessGrant).filter(DmrvVvbAccessGrant.id == grant_id).first()
    if not grant:
        raise HTTPException(status_code=404, detail="VVB access grant not found")
    _assert_tenant(grant, user, "VVB access grant")
    grant.is_revoked = True
    grant.revoked_at = datetime.datetime.utcnow()
    grant.revoked_by = user.sub
    db.commit()
    db.refresh(grant)
    return grant


def authenticate_vvb_token(db: Session, raw_token: str) -> DmrvVvbAccessGrant:
    if not raw_token or not raw_token.startswith("vvb_"):
        raise HTTPException(status_code=401, detail="Invalid or missing VVB read-only token")
    token_hash = hashlib.sha256(raw_token.strip().encode("utf-8")).hexdigest()
    grant = db.query(DmrvVvbAccessGrant).filter(DmrvVvbAccessGrant.token_sha256 == token_hash).first()
    if not grant:
        raise HTTPException(status_code=401, detail="Unrecognized VVB read-only token")
    if grant.is_revoked:
        raise HTTPException(status_code=403, detail="VVB access grant has been revoked")
    if grant.expires_at <= datetime.datetime.utcnow():
        raise HTTPException(status_code=401, detail="VVB access grant has expired")

    grant.access_count = (grant.access_count or 0) + 1
    grant.last_accessed_at = datetime.datetime.utcnow()
    db.commit()
    db.refresh(grant)
    return grant


def get_vvb_audit_pack(db: Session, grant: DmrvVvbAccessGrant) -> Dict[str, Any]:
    proj = db.query(DmrvProject).filter(DmrvProject.id == grant.project_id).first()
    if not proj:
        raise HTTPException(status_code=404, detail="Scoped project not found")
    profile = (
        db.query(DmrvMethodologyProfile).filter(DmrvMethodologyProfile.id == proj.methodology_profile_id).first()
        if proj.methodology_profile_id
        else None
    )
    q_periods = db.query(DmrvMonitoringPeriod).filter(DmrvMonitoringPeriod.project_id == proj.id)
    if grant.period_id:
        q_periods = q_periods.filter(DmrvMonitoringPeriod.id == grant.period_id)
    periods = q_periods.order_by(DmrvMonitoringPeriod.period_index, DmrvMonitoringPeriod.revision_number).all()

    period_packs = []
    for p in periods:
        arts = db.query(DmrvEvidenceArtifact).filter(DmrvEvidenceArtifact.period_id == p.id).all()
        findings = db.query(DmrvQaFinding).filter(DmrvQaFinding.period_id == p.id).all()
        comments = db.query(DmrvVvbReviewComment).filter(DmrvVvbReviewComment.period_id == p.id).order_by(DmrvVvbReviewComment.created_at).all()
        period_packs.append({
            "period_id": p.id,
            "period_index": p.period_index,
            "revision_number": p.revision_number,
            "parent_period_id": p.parent_period_id,
            "start_date": p.start_date.isoformat(),
            "end_date": p.end_date.isoformat(),
            "state": p.state,
            "prepared_by": p.prepared_by,
            "approved_by": p.approved_by,
            "approved_at": p.approved_at.isoformat() if p.approved_at else None,
            "locked_sha256": p.locked_sha256,
            "restatement_reason": p.restatement_reason,
            "quantification": json.loads(p.quantification_json) if p.quantification_json else None,
            "evidence": [
                {
                    **build_lineage_ref(a),
                    "integrity_check": verify_artifact_integrity(a.storage_uri, a.sha256),
                }
                for a in arts
            ],
            "qa_findings": [
                {
                    "id": f.id,
                    "rule_code": f.rule_code,
                    "severity": f.severity,
                    "field_ref": f.field_ref,
                    "message": f.message,
                    "status": f.status,
                    "resolver_sub": f.resolver_sub,
                    "resolution_note": f.resolution_note,
                }
                for f in findings
            ],
            "vvb_comments": [
                {
                    "id": c.id,
                    "vvb_organization": c.vvb_organization,
                    "reviewer_email": c.reviewer_email,
                    "comment_type": c.comment_type,
                    "finding_ref": c.finding_ref,
                    "body": c.body,
                    "created_at": c.created_at.isoformat(),
                }
                for c in comments
            ],
        })

    return {
        "access_mode": "VVB_READ_ONLY",
        "verification_notice": "DRAFT / PENDING INDEPENDENT VVB VERIFICATION — NOT ISSUED CREDITS",
        "grant": {
            "grant_id": grant.id,
            "vvb_organization": grant.vvb_organization,
            "vvb_reviewer_email": grant.vvb_reviewer_email,
            "accreditation_ref": grant.accreditation_ref,
            "expires_at": grant.expires_at.isoformat(),
            "access_count": grant.access_count,
        },
        "project": {
            "id": proj.id,
            "project_code": proj.project_code,
            "project_name": proj.project_name,
            "project_type": proj.project_type,
            "methodology_code": proj.methodology_code,
            "registry_target": proj.registry_target,
            "country": proj.country,
            "division_district": proj.division_district,
            "status": proj.status,
        },
        "methodology_profile": {
            "methodology_code": profile.methodology_code,
            "version": profile.version,
            "standard_body": profile.standard_body,
            "title": profile.title,
            "parameters": json.loads(profile.parameters_json),
        } if profile else None,
        "monitoring_periods": period_packs,
    }


def post_vvb_review_comment(
    db: Session,
    grant: DmrvVvbAccessGrant,
    period_id: str,
    comment_type: str,
    body: str,
    finding_ref: Optional[str] = None,
) -> DmrvVvbReviewComment:
    period = db.query(DmrvMonitoringPeriod).filter(DmrvMonitoringPeriod.id == period_id).first()
    if not period or period.project_id != grant.project_id:
        raise HTTPException(status_code=404, detail="Monitoring period not in scope of this VVB access grant")
    if grant.period_id and grant.period_id != period.id:
        raise HTTPException(status_code=403, detail="VVB grant is scoped to a different monitoring period")
    ctype = (comment_type or "OBSERVATION").strip().upper()
    if ctype not in VALID_VVB_COMMENT_TYPES:
        raise HTTPException(status_code=422, detail=f"Invalid comment_type '{ctype}'. Allowed: {sorted(VALID_VVB_COMMENT_TYPES)}")
    if not (body or "").strip():
        raise HTTPException(status_code=422, detail="Comment body is required")

    comment = DmrvVvbReviewComment(
        organization_id=grant.organization_id,
        project_id=grant.project_id,
        period_id=period.id,
        grant_id=grant.id,
        vvb_organization=grant.vvb_organization,
        reviewer_email=grant.vvb_reviewer_email,
        comment_type=ctype,
        finding_ref=finding_ref,
        body=body.strip(),
    )
    db.add(comment)
    db.commit()
    db.refresh(comment)
    return comment
