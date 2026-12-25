"""
Phase P2.1 — Deterministic Boichitra Biochar Supply Chain & VM0044 / Puro.earth 2025 Engine.
Enforces strict mass-balance conservation (Feedstock -> Pyrolysis -> Soil Application)
and exact Decimal carbon removal calculations with fail-closed H/C_org <= 0.70 gating.
"""
import datetime
from decimal import Decimal, ROUND_HALF_UP
from typing import Any, Dict, List, Optional
from fastapi import HTTPException
from sqlalchemy.orm import Session

from .auth import CarbonUser
from .biochar_models import (
    BiocharAgreementRecord,
    BiocharFarmerProfile,
    BiocharFeedstockLot,
    BiocharLabCertificate,
    BiocharLandParcel,
    BiocharPyrolysisBatch,
    BiocharSoilApplication,
)
from .spine_service import _assert_tenant, _get_project_scoped

D = Decimal
CO2_PER_C = D("44") / D("12")
MAX_HC_ORG_RATIO = D("0.70")
DIESEL_EF_KG_PER_L = D("2.68")
FREIGHT_EF_KG_PER_TKM = D("0.105")
UNFLARED_CH4_PENALTY_TCO2E_PER_T_FEEDSTOCK = D("0.18")
Q6 = D("0.000001")
Q4 = D("0.0001")


def _q6(val: Decimal) -> Decimal:
    return val.quantize(Q6, rounding=ROUND_HALF_UP)


def _q4(val: Decimal) -> Decimal:
    return val.quantize(Q4, rounding=ROUND_HALF_UP)


def record_feedstock_lot(
    db: Session,
    user: CarbonUser,
    project_id: str,
    farmer_id: str,
    parcel_id: str,
    lot_code: str,
    feedstock_type: str,
    delivery_date: datetime.date,
    wet_mass_kg: float,
    moisture_pct: float,
    transport_km: float = 0.0,
    contamination_free: bool = True,
    land_use_change_free: bool = True,
    period_id: Optional[str] = None,
    load_receipt_artifact_id: Optional[str] = None,
) -> BiocharFeedstockLot:
    proj = _get_project_scoped(db, user, project_id)
    farmer = db.query(BiocharFarmerProfile).filter(
        BiocharFarmerProfile.id == farmer_id,
        BiocharFarmerProfile.project_id == proj.id,
    ).first()
    if not farmer:
        raise HTTPException(status_code=404, detail="Farmer not found in project")
    if farmer.file_check_status != "APPROVED":
        raise HTTPException(
            status_code=422,
            detail=f"GoldenRuleViolation: Cannot accept feedstock from unapproved farmer (status={farmer.file_check_status}).",
        )

    parcel = db.query(BiocharLandParcel).filter(
        BiocharLandParcel.id == parcel_id,
        BiocharLandParcel.farmer_id == farmer.id,
    ).first()
    if not parcel or parcel.land_category == "CATEGORY_C":
        raise HTTPException(status_code=422, detail="Feedstock must come from an eligible Category A or B parcel.")

    signed_ag = db.query(BiocharAgreementRecord).filter(
        BiocharAgreementRecord.farmer_id == farmer.id,
        BiocharAgreementRecord.parcel_id == parcel.id,
        BiocharAgreementRecord.fpic_decision == "AGREES",
    ).first()
    if not signed_ag:
        raise HTTPException(status_code=422, detail="GoldenRuleViolation: Signed bilingual Farmer Agreement required before logging feedstock delivery.")

    if not contamination_free or not land_use_change_free:
        raise HTTPException(status_code=422, detail="Feedstock must be contamination-free and free of land-use change / forest clearing.")
    if wet_mass_kg <= 0 or moisture_pct < 0 or moisture_pct >= 95:
        raise HTTPException(status_code=422, detail="Invalid wet_mass_kg or moisture_pct.")

    dry_kg = float(_q4(D(str(wet_mass_kg)) * (D("1") - D(str(moisture_pct)) / D("100"))))

    lot = BiocharFeedstockLot(
        organization_id=proj.organization_id,
        project_id=proj.id,
        period_id=period_id,
        farmer_id=farmer.id,
        parcel_id=parcel.id,
        lot_code=lot_code.strip(),
        feedstock_type=feedstock_type.strip().lower(),
        delivery_date=delivery_date,
        wet_mass_kg=float(wet_mass_kg),
        moisture_pct=float(moisture_pct),
        dry_mass_kg=dry_kg,
        transport_km=max(0.0, float(transport_km)),
        contamination_free=True,
        land_use_change_free=True,
        load_receipt_artifact_id=load_receipt_artifact_id,
        recorded_by=user.sub,
    )
    db.add(lot)
    db.commit()
    db.refresh(lot)
    return lot


def record_pyrolysis_batch(
    db: Session,
    user: CarbonUser,
    project_id: str,
    feedstock_lot_id: str,
    batch_serial: str,
    kiln_id: str,
    start_ts: datetime.datetime,
    end_ts: datetime.datetime,
    min_temp_c: float,
    peak_temp_c: float,
    mean_temp_c: float,
    residence_time_min: int,
    input_dry_kg: float,
    output_biochar_dry_kg: float,
    syngas_flared_verified: bool = True,
    aux_fuel_liters: float = 0.0,
    grid_kwh: float = 0.0,
    period_id: Optional[str] = None,
    thermocouple_artifact_id: Optional[str] = None,
) -> BiocharPyrolysisBatch:
    proj = _get_project_scoped(db, user, project_id)
    lot = db.query(BiocharFeedstockLot).filter(
        BiocharFeedstockLot.id == feedstock_lot_id,
        BiocharFeedstockLot.project_id == proj.id,
    ).first()
    if not lot:
        raise HTTPException(status_code=404, detail="Feedstock lot not found in project")

    if end_ts <= start_ts or residence_time_min <= 0:
        raise HTTPException(status_code=422, detail="Invalid pyrolysis timestamps or residence_time_min.")
    if input_dry_kg <= 0 or output_biochar_dry_kg <= 0 or output_biochar_dry_kg >= input_dry_kg:
        raise HTTPException(status_code=422, detail="Mass balance violation: 0 < output_biochar_dry_kg < input_dry_kg required.")

    prior_used = sum(
        D(str(b.input_dry_kg))
        for b in db.query(BiocharPyrolysisBatch).filter(BiocharPyrolysisBatch.feedstock_lot_id == lot.id).all()
    )
    if prior_used + D(str(input_dry_kg)) > D(str(lot.dry_mass_kg)) + D("0.01"):
        raise HTTPException(
            status_code=422,
            detail=f"MassBalanceViolation: feedstock lot '{lot.lot_code}' has {D(str(lot.dry_mass_kg)) - prior_used} dry kg remaining.",
        )

    dup = db.query(BiocharPyrolysisBatch).filter(BiocharPyrolysisBatch.batch_serial == batch_serial.strip()).first()
    if dup:
        raise HTTPException(status_code=409, detail=f"batch_serial '{batch_serial}' already exists.")

    yield_ratio = float(_q4(D(str(output_biochar_dry_kg)) / D(str(input_dry_kg))))
    batch = BiocharPyrolysisBatch(
        organization_id=proj.organization_id,
        project_id=proj.id,
        period_id=period_id or lot.period_id,
        feedstock_lot_id=lot.id,
        batch_serial=batch_serial.strip(),
        kiln_id=kiln_id.strip(),
        start_ts=start_ts,
        end_ts=end_ts,
        min_temp_c=float(min_temp_c),
        peak_temp_c=float(peak_temp_c),
        mean_temp_c=float(mean_temp_c),
        residence_time_min=int(residence_time_min),
        input_dry_kg=float(input_dry_kg),
        output_biochar_dry_kg=float(output_biochar_dry_kg),
        yield_ratio=yield_ratio,
        syngas_flared_verified=bool(syngas_flared_verified),
        aux_fuel_liters=max(0.0, float(aux_fuel_liters)),
        grid_kwh=max(0.0, float(grid_kwh)),
        thermocouple_artifact_id=thermocouple_artifact_id,
        recorded_by=user.sub,
    )
    db.add(batch)
    db.commit()
    db.refresh(batch)
    return batch


def record_lab_certificate(
    db: Session,
    user: CarbonUser,
    batch_id: str,
    lab_name: str,
    iso_17025_accred_no: str,
    sample_qr_code: str,
    analysis_date: datetime.date,
    organic_carbon_pct: float,
    h_c_org_molar_ratio: float,
    heavy_metals_pass: bool,
    pah_pass: bool,
    o_c_org_molar_ratio: Optional[float] = None,
    ash_pct: Optional[float] = None,
    ph: Optional[float] = None,
    ec_ds_m: Optional[float] = None,
    moisture_pct: float = 0.0,
    cert_artifact_id: Optional[str] = None,
) -> BiocharLabCertificate:
    batch = db.query(BiocharPyrolysisBatch).filter(BiocharPyrolysisBatch.id == batch_id).first()
    if not batch:
        raise HTTPException(status_code=404, detail="Pyrolysis batch not found")
    _assert_tenant(batch, user, "Pyrolysis batch")

    if organic_carbon_pct <= 0 or organic_carbon_pct > 100:
        raise HTTPException(status_code=422, detail="organic_carbon_pct must be in (0, 100].")
    if h_c_org_molar_ratio <= 0 or h_c_org_molar_ratio > 3.0:
        raise HTTPException(status_code=422, detail="h_c_org_molar_ratio must be in (0, 3.0].")

    cert = BiocharLabCertificate(
        organization_id=batch.organization_id,
        project_id=batch.project_id,
        batch_id=batch.id,
        lab_name=lab_name.strip(),
        iso_17025_accred_no=iso_17025_accred_no.strip(),
        sample_qr_code=sample_qr_code.strip(),
        analysis_date=analysis_date,
        organic_carbon_pct=float(organic_carbon_pct),
        h_c_org_molar_ratio=float(h_c_org_molar_ratio),
        o_c_org_molar_ratio=o_c_org_molar_ratio,
        ash_pct=ash_pct,
        ph=ph,
        ec_ds_m=ec_ds_m,
        moisture_pct=float(moisture_pct),
        heavy_metals_pass=bool(heavy_metals_pass),
        pah_pass=bool(pah_pass),
        cert_artifact_id=cert_artifact_id,
        recorded_by=user.sub,
    )
    db.add(cert)
    db.commit()
    db.refresh(cert)
    return cert


def record_soil_application(
    db: Session,
    user: CarbonUser,
    batch_id: str,
    parcel_id: str,
    applied_mass_dry_kg: float,
    application_rate_t_ha: float,
    applied_at: datetime.datetime,
    gps_lat: float,
    gps_lng: float,
    soil_temp_c: float = 25.0,
    period_id: Optional[str] = None,
    before_photo_id: Optional[str] = None,
    mixing_photo_id: Optional[str] = None,
    after_photo_id: Optional[str] = None,
    recipient_consent_id: Optional[str] = None,
) -> BiocharSoilApplication:
    batch = db.query(BiocharPyrolysisBatch).filter(BiocharPyrolysisBatch.id == batch_id).first()
    if not batch:
        raise HTTPException(status_code=404, detail="Pyrolysis batch not found")
    _assert_tenant(batch, user, "Pyrolysis batch")

    parcel = db.query(BiocharLandParcel).filter(
        BiocharLandParcel.id == parcel_id,
        BiocharLandParcel.project_id == batch.project_id,
    ).first()
    if not parcel:
        raise HTTPException(status_code=404, detail="Receiving land parcel not found in project")
    if parcel.land_category == "CATEGORY_C":
        raise HTTPException(status_code=422, detail="Biochar cannot be credited on Category C excluded land.")

    if applied_mass_dry_kg <= 0 or application_rate_t_ha <= 0:
        raise HTTPException(status_code=422, detail="applied_mass_dry_kg and application_rate_t_ha must be > 0.")
    if not (-90 <= gps_lat <= 90) or not (-180 <= gps_lng <= 180):
        raise HTTPException(status_code=422, detail="Invalid GPS coordinates.")

    prior_applied = sum(
        D(str(a.applied_mass_dry_kg))
        for a in db.query(BiocharSoilApplication).filter(BiocharSoilApplication.batch_id == batch.id).all()
    )
    if prior_applied + D(str(applied_mass_dry_kg)) > D(str(batch.output_biochar_dry_kg)) + D("0.01"):
        remaining = D(str(batch.output_biochar_dry_kg)) - prior_applied
        raise HTTPException(
            status_code=422,
            detail=f"MassBalanceViolation: batch '{batch.batch_serial}' only has {remaining} dry kg unapplied; cannot apply {applied_mass_dry_kg} kg.",
        )

    app_row = BiocharSoilApplication(
        organization_id=batch.organization_id,
        project_id=batch.project_id,
        period_id=period_id or batch.period_id,
        batch_id=batch.id,
        parcel_id=parcel.id,
        applied_mass_dry_kg=float(applied_mass_dry_kg),
        application_rate_t_ha=float(application_rate_t_ha),
        soil_temp_c=float(soil_temp_c),
        applied_at=applied_at,
        gps_lat=float(gps_lat),
        gps_lng=float(gps_lng),
        before_photo_id=before_photo_id,
        mixing_photo_id=mixing_photo_id,
        after_photo_id=after_photo_id,
        recipient_consent_id=recipient_consent_id,
        recorded_by=user.sub,
    )
    db.add(app_row)
    db.commit()
    db.refresh(app_row)
    return app_row


def calculate_batch_removals(
    db: Session,
    batch: BiocharPyrolysisBatch,
    grid_ef_kg_per_kwh: Optional[Decimal] = None,
    leakage_tco2e: Decimal = D("0"),
) -> Dict[str, Any]:
    lot = db.query(BiocharFeedstockLot).filter(BiocharFeedstockLot.id == batch.feedstock_lot_id).first()
    farmer = db.query(BiocharFarmerProfile).filter(BiocharFarmerProfile.id == lot.farmer_id).first() if lot else None
    parcel = db.query(BiocharLandParcel).filter(BiocharLandParcel.id == lot.parcel_id).first() if lot else None
    agreement = (
        db.query(BiocharAgreementRecord)
        .filter(BiocharAgreementRecord.farmer_id == farmer.id, BiocharAgreementRecord.parcel_id == parcel.id)
        .order_by(BiocharAgreementRecord.created_at.desc())
        .first()
        if farmer and parcel
        else None
    )
    lab = (
        db.query(BiocharLabCertificate)
        .filter(BiocharLabCertificate.batch_id == batch.id)
        .order_by(BiocharLabCertificate.created_at.desc())
        .first()
    )
    applications = (
        db.query(BiocharSoilApplication)
        .filter(BiocharSoilApplication.batch_id == batch.id)
        .order_by(BiocharSoilApplication.applied_at)
        .all()
    )

    blockers: List[str] = []
    if not farmer or farmer.file_check_status != "APPROVED":
        blockers.append("FARMER_FILE_NOT_APPROVED")
    if not parcel or parcel.land_category == "CATEGORY_C":
        blockers.append("PARCEL_INELIGIBLE_OR_CATEGORY_C")
    if not agreement or not agreement.irrevocable_carbon_rights_assigned:
        blockers.append("MISSING_SIGNED_FARMER_AGREEMENT")
    if not lab:
        blockers.append("MISSING_ISO17025_LAB_CERTIFICATE")
    else:
        hc = D(str(lab.h_c_org_molar_ratio))
        if hc > MAX_HC_ORG_RATIO:
            blockers.append(f"HC_ORG_EXCEEDS_0_70 ({hc})")
        if not lab.heavy_metals_pass:
            blockers.append("HEAVY_METALS_CHECK_FAILED")
        if not lab.pah_pass:
            blockers.append("PAH_CHECK_FAILED")

    total_applied_dry_kg = sum((D(str(a.applied_mass_dry_kg)) for a in applications), D("0"))
    if total_applied_dry_kg <= D("0"):
        blockers.append("NO_VERIFIED_SOIL_APPLICATION")

    input_t = D(str(batch.input_dry_kg)) / D("1000")
    transport_km = D(str(lot.transport_km)) if lot else D("0")
    e_transport_t = (input_t * transport_km * FREIGHT_EF_KG_PER_TKM) / D("1000")
    e_aux_fuel_t = (D(str(batch.aux_fuel_liters)) * DIESEL_EF_KG_PER_L) / D("1000")
    grid_kwh = D(str(batch.grid_kwh))
    if grid_kwh > 0 and grid_ef_kg_per_kwh is None:
        blockers.append("MISSING_GRID_EMISSION_FACTOR")  # there is no default: a guess would change the result
    e_grid_t = (grid_kwh * (grid_ef_kg_per_kwh or D("0"))) / D("1000")
    e_unflared_ch4_t = D("0") if batch.syngas_flared_verified else (input_t * UNFLARED_CH4_PENALTY_TCO2E_PER_T_FEEDSTOCK)
    e_project_t = e_transport_t + e_aux_fuel_t + e_grid_t + e_unflared_ch4_t

    f_perm = D("0")
    gross_stored_tco2e = D("0")
    net_draft_tco2e = D("0")

    if not blockers and lab is not None:
        hc = D(str(lab.h_c_org_molar_ratio))
        avg_soil_temp = sum((D(str(a.soil_temp_c)) for a in applications), D("0")) / D(len(applications))
        temp_adj = D("0.03") if avg_soil_temp > D("20") else D("0")
        raw_fp = D("1.04") - D("0.64") * hc - temp_adj
        f_perm = max(D("0.50"), min(D("0.89"), raw_fp.quantize(D("0.001"), rounding=ROUND_HALF_UP)))

        applied_t = total_applied_dry_kg / D("1000")
        c_frac = D(str(lab.organic_carbon_pct)) / D("100")
        gross_stored_tco2e = applied_t * c_frac * CO2_PER_C * f_perm
        net_draft_tco2e = max(D("0"), gross_stored_tco2e - e_project_t - leakage_tco2e)

    source_refs = [
        ref
        for ref in [
            agreement.signed_agreement_artifact_id if agreement else None,
            lot.load_receipt_artifact_id if lot else None,
            batch.thermocouple_artifact_id,
            lab.cert_artifact_id if lab else None,
            *[a.before_photo_id for a in applications],
            *[a.after_photo_id for a in applications],
            *[a.recipient_consent_id for a in applications],
        ]
        if ref
    ]

    return {
        "batch_id": batch.id,
        "batch_serial": batch.batch_serial,
        "methodology": "Verra VM0044 / Puro.earth Biochar 2025",
        "verification_status": "DRAFT_PENDING_VVB_VERIFICATION",
        "eligible": len(blockers) == 0,
        "blockers": blockers,
        "mass_balance": {
            "feedstock_dry_kg": str(_q4(D(str(batch.input_dry_kg)))),
            "biochar_output_dry_kg": str(_q4(D(str(batch.output_biochar_dry_kg)))),
            "yield_ratio": str(_q4(D(str(batch.yield_ratio)))),
            "applied_biochar_dry_kg": str(_q4(total_applied_dry_kg)),
            "unapplied_stock_dry_kg": str(_q4(D(str(batch.output_biochar_dry_kg)) - total_applied_dry_kg)),
        },
        "lab_quality": {
            "lab_name": lab.lab_name,
            "iso_17025_accred_no": lab.iso_17025_accred_no,
            "organic_carbon_pct": str(lab.organic_carbon_pct),
            "h_c_org_molar_ratio": str(lab.h_c_org_molar_ratio),
            "heavy_metals_pass": lab.heavy_metals_pass,
            "pah_pass": lab.pah_pass,
            "permanence_factor_f_perm": str(f_perm),
        } if lab else None,
        "emissions_and_removals_tco2e": {
            "gross_stored_tco2e": str(_q6(gross_stored_tco2e)),
            "project_transport_tco2e": str(_q6(e_transport_t)),
            "project_aux_fuel_tco2e": str(_q6(e_aux_fuel_t)),
            "project_grid_electricity_tco2e": str(_q6(e_grid_t)),
            "project_unflared_ch4_tco2e": str(_q6(e_unflared_ch4_t)),
            "project_emissions_total_tco2e": str(_q6(e_project_t)),
            "leakage_tco2e": str(_q6(leakage_tco2e)),
            "net_draft_removals_tco2e": str(_q6(net_draft_tco2e)),
        },
        "traceability": {
            "farmer_code": farmer.farmer_code if farmer else None,
            "parcel_code": parcel.parcel_code if parcel else None,
            "land_category": parcel.land_category if parcel else None,
            "high_risk_customary_flag": bool(parcel.high_risk_customary_flag) if parcel else False,
            "agreement_sha256": agreement.agreement_sha256 if agreement else None,
            "feedstock_lot_code": lot.lot_code if lot else None,
            "application_count": len(applications),
            "source_artifact_ids": source_refs,
        },
    }
