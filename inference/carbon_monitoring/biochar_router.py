"""
Phase P2.1 — Boichitra CHT Biochar FastAPI Router (/api/dmrv/v2/biochar).
Exposes Farmer Onboarding, CHT Land Category A/B/C Screening, CarbonZero File Check,
Bilingual Bangla/English Farmer Agreements, Feedstock -> Pyrolysis -> ISO 17025 Lab ->
GPS Soil Application, Deterministic VM0044/Puro Calculation, and QR Serial Traceability.
"""
import datetime
from decimal import Decimal
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from .auth import CarbonUser, require_permission
from .biochar_engine import (
    DEFAULT_GRID_EF_KG_PER_KWH,
    calculate_batch_removals,
    record_feedstock_lot,
    record_lab_certificate,
    record_pyrolysis_batch,
    record_soil_application,
)
from .biochar_models import (
    BiocharAgreementRecord,
    BiocharFarmerProfile,
    BiocharLandParcel,
    BiocharPyrolysisBatch,
)
from .biochar_onboarding import (
    build_bilingual_farmer_agreement_summary,
    register_farmer,
    register_land_parcel,
    run_farmer_file_check,
    sign_farmer_agreement,
)
from .database import get_db
from .spine_service import _assert_tenant, _get_project_scoped

router = APIRouter(prefix="/api/dmrv/v2/biochar", tags=["Boichitra CHT Biochar dMRV"])


# --- Request Schemas ---

class RegisterFarmerRequest(BaseModel):
    farmer_code: str = Field(..., min_length=2, max_length=64)
    full_name_en: str = Field(..., min_length=2, max_length=255)
    full_name_bn: Optional[str] = None
    guardian_name: str = Field(..., min_length=2, max_length=255)
    nid_number: str = Field(..., min_length=8, max_length=32)
    phone: Optional[str] = None
    para_village: str = Field(..., min_length=2, max_length=128)
    mouza: str = Field(..., min_length=2, max_length=128)
    upazila: str = Field(..., min_length=2, max_length=128)
    district: str = Field(..., min_length=2, max_length=64)
    payment_method: str = "MFS"
    payment_account_holder: str = Field(..., min_length=2, max_length=255)
    payment_account_number: str = Field(..., min_length=6, max_length=64)


class RegisterParcelRequest(BaseModel):
    parcel_code: str = Field(..., min_length=2, max_length=64)
    land_category: str = Field(..., description="CATEGORY_A | CATEGORY_B | CATEGORY_C")
    basis_of_right: str
    crop_type: str = "paddy"
    area_acres: float = Field(..., gt=0)
    polygon_geojson: str
    khatian_or_deed_ref: Optional[str] = None
    exclusion_reason: Optional[str] = None
    headman_cert_ref: Optional[str] = None
    circle_chief_countersigned: bool = False
    karbari_consent_recorded: bool = False
    counsel_or_council_confirmed: bool = False
    no_dispute_form4_signed: bool = False
    dispute_search_clear: bool = False
    no_forest_clearing_form5: bool = False
    no_other_carbon_program: bool = False
    baseline_residue_use: str = "open_burning"
    checklist_docs: Optional[Dict[str, str]] = None


class FileCheckRequest(BaseModel):
    reviewer_note: str = ""
    red_flags: Optional[List[str]] = None


class SignAgreementRequest(BaseModel):
    parcel_id: str
    fpic_meeting_date: datetime.date
    fpic_cooling_off_days: int = Field(..., ge=0)
    fpic_decision: str = "AGREES"
    signed_date: datetime.date
    signing_method: str = "SIGNATURE"
    fpic_language: str = "Bangla / Local CHT Language"
    witness_1_name: str
    witness_2_name: str
    benefit_share_pct: float = Field(..., gt=0, le=100)
    residue_floor_bdt_per_tonne: float = Field(0.0, ge=0)
    term_years: int = Field(10, ge=5, le=40)
    no_land_transfer_clause: bool = True
    irrevocable_carbon_rights_assigned: bool = True
    grievance_channel_explained: bool = True
    signed_agreement_artifact_id: Optional[str] = None


class FeedstockLotRequest(BaseModel):
    farmer_id: str
    parcel_id: str
    lot_code: str
    feedstock_type: str
    delivery_date: datetime.date
    wet_mass_kg: float = Field(..., gt=0)
    moisture_pct: float = Field(..., ge=0, lt=95)
    transport_km: float = Field(0.0, ge=0)
    contamination_free: bool = True
    land_use_change_free: bool = True
    period_id: Optional[str] = None
    load_receipt_artifact_id: Optional[str] = None


class PyrolysisBatchRequest(BaseModel):
    feedstock_lot_id: str
    batch_serial: str
    kiln_id: str
    start_ts: datetime.datetime
    end_ts: datetime.datetime
    min_temp_c: float
    peak_temp_c: float
    mean_temp_c: float
    residence_time_min: int = Field(..., gt=0)
    input_dry_kg: float = Field(..., gt=0)
    output_biochar_dry_kg: float = Field(..., gt=0)
    syngas_flared_verified: bool = True
    aux_fuel_liters: float = Field(0.0, ge=0)
    grid_kwh: float = Field(0.0, ge=0)
    period_id: Optional[str] = None
    thermocouple_artifact_id: Optional[str] = None


class LabCertificateRequest(BaseModel):
    lab_name: str
    iso_17025_accred_no: str
    sample_qr_code: str
    analysis_date: datetime.date
    organic_carbon_pct: float = Field(..., gt=0, le=100)
    h_c_org_molar_ratio: float = Field(..., gt=0, le=3.0)
    o_c_org_molar_ratio: Optional[float] = None
    ash_pct: Optional[float] = None
    ph: Optional[float] = None
    ec_ds_m: Optional[float] = None
    moisture_pct: float = Field(0.0, ge=0, lt=100)
    heavy_metals_pass: bool
    pah_pass: bool
    cert_artifact_id: Optional[str] = None


class SoilApplicationRequest(BaseModel):
    parcel_id: str
    applied_mass_dry_kg: float = Field(..., gt=0)
    application_rate_t_ha: float = Field(..., gt=0)
    soil_temp_c: float = 25.0
    applied_at: datetime.datetime
    gps_lat: float
    gps_lng: float
    period_id: Optional[str] = None
    before_photo_id: Optional[str] = None
    mixing_photo_id: Optional[str] = None
    after_photo_id: Optional[str] = None
    recipient_consent_id: Optional[str] = None


# --- Onboarding & Legal File Check ---

@router.post("/projects/{project_id}/farmers", status_code=201)
def api_register_farmer(
    project_id: str,
    body: RegisterFarmerRequest,
    db: Session = Depends(get_db),
    user: CarbonUser = Depends(require_permission("write")),
):
    f = register_farmer(
        db=db, user=user, project_id=project_id,
        farmer_code=body.farmer_code, full_name_en=body.full_name_en, full_name_bn=body.full_name_bn,
        guardian_name=body.guardian_name, nid_number=body.nid_number, phone=body.phone,
        para_village=body.para_village, mouza=body.mouza, upazila=body.upazila, district=body.district,
        payment_method=body.payment_method, payment_account_holder=body.payment_account_holder,
        payment_account_number=body.payment_account_number,
    )
    return {
        "id": f.id, "farmer_code": f.farmer_code, "full_name_en": f.full_name_en, "full_name_bn": f.full_name_bn,
        "district": f.district, "mouza": f.mouza, "nid_last4": f.nid_last4,
        "payment_account_masked": f.payment_account_masked, "file_check_status": f.file_check_status,
    }


@router.get("/projects/{project_id}/farmers")
def api_list_farmers(
    project_id: str,
    db: Session = Depends(get_db),
    user: CarbonUser = Depends(require_permission("read")),
):
    proj = _get_project_scoped(db, user, project_id)
    rows = db.query(BiocharFarmerProfile).filter(BiocharFarmerProfile.project_id == proj.id).all()
    return {
        "farmers": [
            {
                "id": f.id, "farmer_code": f.farmer_code, "full_name_en": f.full_name_en, "full_name_bn": f.full_name_bn,
                "district": f.district, "upazila": f.upazila, "mouza": f.mouza, "para_village": f.para_village,
                "file_check_status": f.file_check_status, "file_check_note": f.file_check_note,
            }
            for f in rows
        ]
    }


@router.post("/farmers/{farmer_id}/parcels", status_code=201)
def api_register_parcel(
    farmer_id: str,
    body: RegisterParcelRequest,
    db: Session = Depends(get_db),
    user: CarbonUser = Depends(require_permission("write")),
):
    p = register_land_parcel(
        db=db, user=user, farmer_id=farmer_id, parcel_code=body.parcel_code,
        land_category=body.land_category, basis_of_right=body.basis_of_right,
        crop_type=body.crop_type, area_acres=body.area_acres, polygon_geojson=body.polygon_geojson,
        khatian_or_deed_ref=body.khatian_or_deed_ref, exclusion_reason=body.exclusion_reason,
        headman_cert_ref=body.headman_cert_ref, circle_chief_countersigned=body.circle_chief_countersigned,
        karbari_consent_recorded=body.karbari_consent_recorded, counsel_or_council_confirmed=body.counsel_or_council_confirmed,
        no_dispute_form4_signed=body.no_dispute_form4_signed, dispute_search_clear=body.dispute_search_clear,
        no_forest_clearing_form5=body.no_forest_clearing_form5, no_other_carbon_program=body.no_other_carbon_program,
        baseline_residue_use=body.baseline_residue_use, checklist_docs=body.checklist_docs,
    )
    return {
        "id": p.id, "parcel_code": p.parcel_code, "land_category": p.land_category,
        "high_risk_customary_flag": p.high_risk_customary_flag, "area_acres": p.area_acres,
        "crop_type": p.crop_type, "exclusion_reason": p.exclusion_reason,
    }


@router.post("/farmers/{farmer_id}/file-check")
def api_file_check(
    farmer_id: str,
    body: FileCheckRequest,
    db: Session = Depends(get_db),
    user: CarbonUser = Depends(require_permission("review")),
):
    return run_farmer_file_check(db, user, farmer_id, body.reviewer_note, body.red_flags)


@router.post("/farmers/{farmer_id}/agreements", status_code=201)
def api_sign_agreement(
    farmer_id: str,
    body: SignAgreementRequest,
    db: Session = Depends(get_db),
    user: CarbonUser = Depends(require_permission("write")),
):
    ag = sign_farmer_agreement(
        db=db, user=user, farmer_id=farmer_id, parcel_id=body.parcel_id,
        fpic_meeting_date=body.fpic_meeting_date, fpic_cooling_off_days=body.fpic_cooling_off_days,
        fpic_decision=body.fpic_decision, signed_date=body.signed_date, signing_method=body.signing_method,
        fpic_language=body.fpic_language, witness_1_name=body.witness_1_name, witness_2_name=body.witness_2_name,
        benefit_share_pct=body.benefit_share_pct, residue_floor_bdt_per_tonne=body.residue_floor_bdt_per_tonne,
        term_years=body.term_years, no_land_transfer_clause=body.no_land_transfer_clause,
        irrevocable_carbon_rights_assigned=body.irrevocable_carbon_rights_assigned,
        grievance_channel_explained=body.grievance_channel_explained,
        signed_agreement_artifact_id=body.signed_agreement_artifact_id,
    )
    return {
        "id": ag.id, "farmer_id": ag.farmer_id, "parcel_id": ag.parcel_id,
        "template_version": ag.template_version, "agreement_sha256": ag.agreement_sha256,
        "signed_date": ag.signed_date.isoformat(), "no_land_transfer_clause": ag.no_land_transfer_clause,
    }


@router.get("/agreements/{agreement_id}/bilingual-summary")
def api_bilingual_agreement(
    agreement_id: str,
    db: Session = Depends(get_db),
    user: CarbonUser = Depends(require_permission("read")),
):
    ag = db.query(BiocharAgreementRecord).filter(BiocharAgreementRecord.id == agreement_id).first()
    if not ag:
        raise HTTPException(status_code=404, detail="Agreement not found")
    _assert_tenant(ag, user, "Agreement")
    farmer = db.query(BiocharFarmerProfile).filter(BiocharFarmerProfile.id == ag.farmer_id).first()
    parcel = db.query(BiocharLandParcel).filter(BiocharLandParcel.id == ag.parcel_id).first()
    return build_bilingual_farmer_agreement_summary(farmer, parcel, ag)


# --- Physical Biochar Supply Chain & Deterministic Calculation ---

@router.post("/projects/{project_id}/feedstock-lots", status_code=201)
def api_record_feedstock(
    project_id: str,
    body: FeedstockLotRequest,
    db: Session = Depends(get_db),
    user: CarbonUser = Depends(require_permission("write")),
):
    lot = record_feedstock_lot(
        db=db, user=user, project_id=project_id, farmer_id=body.farmer_id, parcel_id=body.parcel_id,
        lot_code=body.lot_code, feedstock_type=body.feedstock_type, delivery_date=body.delivery_date,
        wet_mass_kg=body.wet_mass_kg, moisture_pct=body.moisture_pct, transport_km=body.transport_km,
        contamination_free=body.contamination_free, land_use_change_free=body.land_use_change_free,
        period_id=body.period_id, load_receipt_artifact_id=body.load_receipt_artifact_id,
    )
    return {
        "id": lot.id, "lot_code": lot.lot_code, "wet_mass_kg": lot.wet_mass_kg,
        "moisture_pct": lot.moisture_pct, "dry_mass_kg": lot.dry_mass_kg,
    }


@router.post("/projects/{project_id}/batches", status_code=201)
def api_record_batch(
    project_id: str,
    body: PyrolysisBatchRequest,
    db: Session = Depends(get_db),
    user: CarbonUser = Depends(require_permission("write")),
):
    b = record_pyrolysis_batch(
        db=db, user=user, project_id=project_id, feedstock_lot_id=body.feedstock_lot_id,
        batch_serial=body.batch_serial, kiln_id=body.kiln_id, start_ts=body.start_ts, end_ts=body.end_ts,
        min_temp_c=body.min_temp_c, peak_temp_c=body.peak_temp_c, mean_temp_c=body.mean_temp_c,
        residence_time_min=body.residence_time_min, input_dry_kg=body.input_dry_kg,
        output_biochar_dry_kg=body.output_biochar_dry_kg, syngas_flared_verified=body.syngas_flared_verified,
        aux_fuel_liters=body.aux_fuel_liters, grid_kwh=body.grid_kwh,
        period_id=body.period_id, thermocouple_artifact_id=body.thermocouple_artifact_id,
    )
    return {
        "id": b.id, "batch_serial": b.batch_serial, "kiln_id": b.kiln_id,
        "input_dry_kg": b.input_dry_kg, "output_biochar_dry_kg": b.output_biochar_dry_kg,
        "yield_ratio": b.yield_ratio,
    }


@router.post("/batches/{batch_id}/lab-certificates", status_code=201)
def api_record_lab_cert(
    batch_id: str,
    body: LabCertificateRequest,
    db: Session = Depends(get_db),
    user: CarbonUser = Depends(require_permission("write")),
):
    c = record_lab_certificate(
        db=db, user=user, batch_id=batch_id, lab_name=body.lab_name,
        iso_17025_accred_no=body.iso_17025_accred_no, sample_qr_code=body.sample_qr_code,
        analysis_date=body.analysis_date, organic_carbon_pct=body.organic_carbon_pct,
        h_c_org_molar_ratio=body.h_c_org_molar_ratio, o_c_org_molar_ratio=body.o_c_org_molar_ratio,
        ash_pct=body.ash_pct, ph=body.ph, ec_ds_m=body.ec_ds_m, moisture_pct=body.moisture_pct,
        heavy_metals_pass=body.heavy_metals_pass, pah_pass=body.pah_pass, cert_artifact_id=body.cert_artifact_id,
    )
    return {
        "id": c.id, "batch_id": c.batch_id, "h_c_org_molar_ratio": c.h_c_org_molar_ratio,
        "organic_carbon_pct": c.organic_carbon_pct, "heavy_metals_pass": c.heavy_metals_pass, "pah_pass": c.pah_pass,
    }


@router.post("/batches/{batch_id}/applications", status_code=201)
def api_record_application(
    batch_id: str,
    body: SoilApplicationRequest,
    db: Session = Depends(get_db),
    user: CarbonUser = Depends(require_permission("write")),
):
    a = record_soil_application(
        db=db, user=user, batch_id=batch_id, parcel_id=body.parcel_id,
        applied_mass_dry_kg=body.applied_mass_dry_kg, application_rate_t_ha=body.application_rate_t_ha,
        soil_temp_c=body.soil_temp_c, applied_at=body.applied_at, gps_lat=body.gps_lat, gps_lng=body.gps_lng,
        period_id=body.period_id, before_photo_id=body.before_photo_id, mixing_photo_id=body.mixing_photo_id,
        after_photo_id=body.after_photo_id, recipient_consent_id=body.recipient_consent_id,
    )
    return {
        "id": a.id, "batch_id": a.batch_id, "parcel_id": a.parcel_id,
        "applied_mass_dry_kg": a.applied_mass_dry_kg, "application_rate_t_ha": a.application_rate_t_ha,
    }


@router.get("/batches/{batch_id}/calculate")
def api_calculate_batch(
    batch_id: str,
    grid_ef_kg_per_kwh: Optional[float] = None,
    leakage_tco2e: float = 0.0,
    db: Session = Depends(get_db),
    user: CarbonUser = Depends(require_permission("read")),
):
    batch = db.query(BiocharPyrolysisBatch).filter(BiocharPyrolysisBatch.id == batch_id).first()
    if not batch:
        raise HTTPException(status_code=404, detail="Pyrolysis batch not found")
    _assert_tenant(batch, user, "Pyrolysis batch")
    ef = Decimal(str(grid_ef_kg_per_kwh)) if grid_ef_kg_per_kwh is not None else DEFAULT_GRID_EF_KG_PER_KWH
    return calculate_batch_removals(db, batch, grid_ef_kg_per_kwh=ef, leakage_tco2e=Decimal(str(max(0.0, leakage_tco2e))))


@router.get("/trace/{batch_serial}")
def api_trace_serial(
    batch_serial: str,
    db: Session = Depends(get_db),
    user: CarbonUser = Depends(require_permission("read")),
):
    batch = db.query(BiocharPyrolysisBatch).filter(BiocharPyrolysisBatch.batch_serial == batch_serial.strip()).first()
    if not batch:
        raise HTTPException(status_code=404, detail="Biochar batch serial not found")
    _assert_tenant(batch, user, "Biochar batch")
    return calculate_batch_removals(db, batch)


@router.get("/projects/{project_id}/summary")
def api_project_biochar_summary(
    project_id: str,
    db: Session = Depends(get_db),
    user: CarbonUser = Depends(require_permission("read")),
):
    proj = _get_project_scoped(db, user, project_id)
    farmers = db.query(BiocharFarmerProfile).filter(BiocharFarmerProfile.project_id == proj.id).all()
    parcels = db.query(BiocharLandParcel).filter(BiocharLandParcel.project_id == proj.id).all()
    batches = db.query(BiocharPyrolysisBatch).filter(BiocharPyrolysisBatch.project_id == proj.id).all()

    batch_results = [calculate_batch_removals(db, b) for b in batches]
    total_net = sum((Decimal(r["emissions_and_removals_tco2e"]["net_draft_removals_tco2e"]) for r in batch_results), Decimal("0"))
    return {
        "project_id": proj.id,
        "project_code": proj.project_code,
        "verification_status": "DRAFT_PENDING_VVB_VERIFICATION",
        "farmers_total": len(farmers),
        "farmers_approved": sum(1 for f in farmers if f.file_check_status == "APPROVED"),
        "farmers_rejected_category_c": sum(1 for f in farmers if f.file_check_status == "REJECTED_CATEGORY_C"),
        "parcels_by_category": {
            "CATEGORY_A": sum(1 for p in parcels if p.land_category == "CATEGORY_A"),
            "CATEGORY_B": sum(1 for p in parcels if p.land_category == "CATEGORY_B"),
            "CATEGORY_C": sum(1 for p in parcels if p.land_category == "CATEGORY_C"),
        },
        "batches_total": len(batch_results),
        "batches_eligible": sum(1 for r in batch_results if r["eligible"]),
        "batches_blocked": sum(1 for r in batch_results if not r["eligible"]),
        "total_net_draft_removals_tco2e": str(total_net.quantize(Decimal("0.000001"))),
    }
