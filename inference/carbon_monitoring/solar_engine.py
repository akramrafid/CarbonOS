"""
Phase P2.3 — Grouped Factory Solar Digital MRV Engine (UNFCCC AMS-I.D / ACM0002 + Tool 07 CM).
Implements:
  - Grouped PoA eligibility & double-counting inclusion gate (I-REC, buyer Scope 3, carbon rights, additionality)
  - Blueprint Section 6.1 automated 6-rule QA/QC anomaly detection
  - Lightweight SHA-256 Merkle Root batch anchoring (Blueprint Sec 9.3-9.5)
  - Exact Decimal Tool 07 Combined Margin emission reduction math (ER_y = EG_PJ * EF_CM - PE - LE)
  - VVB risk-based sampling tier assignment (HIGH_RISK / MEDIUM_RISK / LOW_RISK)
"""
import datetime
import hashlib
import json
from decimal import Decimal, ROUND_HALF_UP
from typing import Any, Dict, List, Optional
from fastapi import HTTPException
from sqlalchemy.orm import Session

from .auth import CarbonUser
from .evidence_vault import canonical_json_sha256
from .solar_models import (
    SolarFactoryInstance,
    SolarGenerationInterval,
    SolarGroupedProgram,
)
from .spine_service import _assert_tenant, _get_project_scoped

D = Decimal
Q6 = D("0.000001")
Q4 = D("0.0001")
EXCLUDED_QA_FLAGS = frozenset({
    "CALIBRATION_EXPIRED",
    "EXCEEDS_NAMEPLATE",
    "NIGHTTIME_GEN",
    "METER_ROLLBACK_OR_RESET",
    "METER_INVERTER_MISMATCH",
})


def _q6(v: Decimal) -> Decimal:
    return v.quantize(Q6, rounding=ROUND_HALF_UP)


def _q4(v: Decimal) -> Decimal:
    return v.quantize(Q4, rounding=ROUND_HALF_UP)


def compute_merkle_root(leaf_hex_hashes: List[str]) -> Optional[str]:
    """
    Deterministic SHA-256 binary Merkle root over sorted interval payload digests (Blueprint Sec 9.3-9.5).
    """
    if not leaf_hex_hashes:
        return None
    layer = sorted(h.strip().lower() for h in leaf_hex_hashes)
    while len(layer) > 1:
        if len(layer) % 2 == 1:
            layer.append(layer[-1])
        next_layer = []
        for i in range(0, len(layer), 2):
            combined = (layer[i] + layer[i + 1]).encode("utf-8")
            next_layer.append(hashlib.sha256(combined).hexdigest())
        layer = next_layer
    return layer[0]


def create_grouped_program(
    db: Session,
    user: CarbonUser,
    project_id: str,
    ef_grid_cm_tco2e_mwh: float,
    grid_factor_source_ref: str,
    max_instance_kwp: float = 15000.0,
    earliest_commissioning_date: Optional[datetime.date] = None,
    grid_region: str = "BD-NATIONAL",
    ef_grid_om_tco2e_mwh: Optional[float] = None,
    ef_grid_bm_tco2e_mwh: Optional[float] = None,
    grid_factor_kind: str = "combined_margin",
    requires_prior_consideration: bool = True,
) -> SolarGroupedProgram:
    proj = _get_project_scoped(db, user, project_id)
    if proj.project_type != "GROUPED_SOLAR":
        raise HTTPException(status_code=422, detail=f"Project '{proj.project_code}' is not a GROUPED_SOLAR project.")
    if (grid_factor_kind or "").strip().lower() != "combined_margin":
        raise HTTPException(
            status_code=422,
            detail="UNFCCC Tool 07 requires 'combined_margin' (CM) grid emission factor; grid_average is prohibited for solar carbon crediting.",
        )
    if ef_grid_cm_tco2e_mwh <= 0 or ef_grid_cm_tco2e_mwh > 2.0:
        raise HTTPException(status_code=422, detail="ef_grid_cm_tco2e_mwh must be in (0, 2.0] tCO2e/MWh.")

    dup = db.query(SolarGroupedProgram).filter(SolarGroupedProgram.project_id == proj.id).first()
    if dup:
        raise HTTPException(status_code=409, detail="Grouped solar program already configured for this project.")

    prog = SolarGroupedProgram(
        organization_id=proj.organization_id,
        project_id=proj.id,
        methodology_code=proj.methodology_code,
        max_instance_kwp=float(max_instance_kwp),
        earliest_commissioning_date=earliest_commissioning_date,
        grid_region=grid_region.strip().upper(),
        ef_grid_cm_tco2e_mwh=float(ef_grid_cm_tco2e_mwh),
        ef_grid_om_tco2e_mwh=ef_grid_om_tco2e_mwh,
        ef_grid_bm_tco2e_mwh=ef_grid_bm_tco2e_mwh,
        grid_factor_source_ref=grid_factor_source_ref.strip(),
        grid_factor_kind="combined_margin",
        requires_prior_consideration=bool(requires_prior_consideration),
        created_by=user.sub,
    )
    db.add(prog)
    db.commit()
    db.refresh(prog)
    return prog


def register_factory_instance(
    db: Session,
    user: CarbonUser,
    project_id: str,
    cpa_code: str,
    factory_legal_name: str,
    installed_kwp: float,
    commissioning_date: datetime.date,
    inverter_model: str,
    meter_serial: str,
    calibration_expiry_date: datetime.date,
    carbon_rights_assigned: bool,
    no_irec_or_rec_declaration: bool,
    no_buyer_scope3_double_claim: bool,
    no_other_carbon_registry: bool,
    trade_license_no: Optional[str] = None,
    esg_facility_id: Optional[str] = None,
    ownership_model: str = "FACTORY_OWNED",
    grid_connection_type: str = "NET_METERING",
    meter_accuracy_class: str = "IEC_62053_22_0.5S",
    calibration_cert_artifact_id: Optional[str] = None,
    sld_artifact_id: Optional[str] = None,
    prior_consideration_artifact_id: Optional[str] = None,
    gps_lat: Optional[float] = None,
    gps_lng: Optional[float] = None,
) -> SolarFactoryInstance:
    proj = _get_project_scoped(db, user, project_id)
    prog = db.query(SolarGroupedProgram).filter(SolarGroupedProgram.project_id == proj.id).first()
    if not prog:
        raise HTTPException(status_code=404, detail="Configure SolarGroupedProgram before registering factory CPA instances.")

    if installed_kwp <= 0:
        raise HTTPException(status_code=422, detail="installed_kwp must be > 0.")

    deficiencies: List[str] = []
    if installed_kwp > prog.max_instance_kwp:
        deficiencies.append(f"EXCEEDS_METHODOLOGY_CAP ({installed_kwp} kWp > {prog.max_instance_kwp} kWp)")
    if prog.earliest_commissioning_date and commissioning_date < prog.earliest_commissioning_date:
        deficiencies.append(f"COMMISSIONED_BEFORE_CUTOFF ({commissioning_date} < {prog.earliest_commissioning_date})")
    if not carbon_rights_assigned:
        deficiencies.append("MISSING_CARBON_RIGHTS_ASSIGNMENT")
    if not no_irec_or_rec_declaration:
        deficiencies.append("MISSING_NO_IREC_DECLARATION")
    if not no_buyer_scope3_double_claim:
        deficiencies.append("MISSING_NO_BUYER_SCOPE3_DOUBLE_CLAIM_LETTER")
    if not no_other_carbon_registry:
        deficiencies.append("MISSING_NO_OTHER_REGISTRY_DECLARATION")
    if prog.requires_prior_consideration and not prior_consideration_artifact_id:
        deficiencies.append("MISSING_PRIOR_CONSIDERATION_ADDITIONALITY_PROOF")
    if calibration_expiry_date < datetime.date.today():
        deficiencies.append(f"METER_CALIBRATION_EXPIRED ({calibration_expiry_date})")

    status = "INCLUDED" if not deficiencies else "EXCLUDED"
    risk_tier = "HIGH_RISK" if (installed_kwp >= 1000.0 or status != "INCLUDED") else ("MEDIUM_RISK" if installed_kwp >= 250.0 else "LOW_RISK")

    inst = SolarFactoryInstance(
        organization_id=proj.organization_id,
        project_id=proj.id,
        program_id=prog.id,
        cpa_code=cpa_code.strip(),
        factory_legal_name=factory_legal_name.strip(),
        trade_license_no=trade_license_no,
        esg_facility_id=esg_facility_id,
        ownership_model=ownership_model.strip().upper(),
        grid_connection_type=grid_connection_type.strip().upper(),
        installed_kwp=float(installed_kwp),
        commissioning_date=commissioning_date,
        inverter_model=inverter_model.strip(),
        meter_serial=meter_serial.strip(),
        meter_accuracy_class=meter_accuracy_class.strip(),
        calibration_expiry_date=calibration_expiry_date,
        calibration_cert_artifact_id=calibration_cert_artifact_id,
        sld_artifact_id=sld_artifact_id,
        prior_consideration_artifact_id=prior_consideration_artifact_id,
        gps_lat=gps_lat,
        gps_lng=gps_lng,
        carbon_rights_assigned=bool(carbon_rights_assigned),
        no_irec_or_rec_declaration=bool(no_irec_or_rec_declaration),
        no_buyer_scope3_double_claim=bool(no_buyer_scope3_double_claim),
        no_other_carbon_registry=bool(no_other_carbon_registry),
        inclusion_status=status,
        inclusion_deficiencies_json=json.dumps(deficiencies) if deficiencies else None,
        vvb_risk_tier=risk_tier,
        created_by=user.sub,
    )
    db.add(inst)
    db.commit()
    db.refresh(inst)
    return inst


def ingest_generation_intervals(
    db: Session,
    user: CarbonUser,
    instance_id: str,
    records: List[Dict[str, Any]],
    period_id: Optional[str] = None,
) -> Dict[str, Any]:
    inst = db.query(SolarFactoryInstance).filter(SolarFactoryInstance.id == instance_id).first()
    if not inst:
        raise HTTPException(status_code=404, detail="Solar factory instance not found")
    _assert_tenant(inst, user, "Solar factory instance")

    now_utc = datetime.datetime.utcnow() + datetime.timedelta(minutes=5)
    prior_row = (
        db.query(SolarGenerationInterval)
        .filter(SolarGenerationInterval.instance_id == inst.id)
        .order_by(SolarGenerationInterval.interval_start_utc.desc())
        .first()
    )
    last_cum_kwh = prior_row.cumulative_meter_kwh if prior_row else None

    ingested = []
    flag_counts: Dict[str, int] = {}

    for rec in sorted(records, key=lambda r: r["interval_start_utc"]):
        start_utc: datetime.datetime = rec["interval_start_utc"]
        end_utc: datetime.datetime = rec["interval_end_utc"]
        if start_utc.tzinfo is not None:
            start_utc = start_utc.replace(tzinfo=None)
        if end_utc.tzinfo is not None:
            end_utc = end_utc.replace(tzinfo=None)

        if end_utc <= start_utc:
            raise HTTPException(status_code=422, detail="interval_end_utc must be strictly after interval_start_utc.")
        if end_utc > now_utc:
            raise HTTPException(status_code=422, detail=f"Future timestamp rejected: {end_utc.isoformat()}")

        dup = db.query(SolarGenerationInterval).filter(
            SolarGenerationInterval.instance_id == inst.id,
            SolarGenerationInterval.interval_start_utc == start_utc,
        ).first()
        if dup:
            raise HTTPException(status_code=409, detail=f"Duplicate interval timestamp rejected: {start_utc.isoformat()}")

        net_mwh = float(rec["net_mwh"])
        if net_mwh < 0:
            raise HTTPException(status_code=422, detail="Negative net_mwh generation rejected.")
        inv_mwh = rec.get("inverter_mwh")
        cum_kwh = rec.get("cumulative_meter_kwh")
        duration_h = (end_utc - start_utc).total_seconds() / 3600.0
        max_physical_mwh = (inst.installed_kwp / 1000.0) * duration_h * 1.05

        # Blueprint Section 6.1 Automated QA/QC Pipeline
        qa_flag = "OK"
        qa_detail = None

        bd_local_hour = (start_utc + datetime.timedelta(hours=6)).hour
        if end_utc.date() > inst.calibration_expiry_date:
            qa_flag = "CALIBRATION_EXPIRED"
            qa_detail = f"Meter calibration expired on {inst.calibration_expiry_date.isoformat()}; reading excluded conservatively."
        elif net_mwh > max_physical_mwh:
            qa_flag = "EXCEEDS_NAMEPLATE"
            qa_detail = f"Measured {net_mwh:.4f} MWh exceeds physical nameplate ceiling {max_physical_mwh:.4f} MWh."
        elif (bd_local_hour < 5 or bd_local_hour >= 20) and net_mwh > 0.0005:
            qa_flag = "NIGHTTIME_GEN"
            qa_detail = f"Non-zero solar generation ({net_mwh:.4f} MWh) at BD local hour {bd_local_hour:02d}:00."
        elif cum_kwh is not None and last_cum_kwh is not None and float(cum_kwh) < float(last_cum_kwh):
            qa_flag = "METER_ROLLBACK_OR_RESET"
            qa_detail = f"Cumulative register dropped from {last_cum_kwh} to {cum_kwh} kWh."
        elif inv_mwh is not None and net_mwh > 0.001:
            diff_pct = abs(net_mwh - float(inv_mwh)) / net_mwh
            if diff_pct > 0.05:
                qa_flag = "METER_INVERTER_MISMATCH"
                qa_detail = f"Meter ({net_mwh:.4f} MWh) vs Inverter ({float(inv_mwh):.4f} MWh) divergence {diff_pct*100:.1f}% > 5%."

        if cum_kwh is not None:
            last_cum_kwh = float(cum_kwh)

        payload_digest = canonical_json_sha256({
            "instance_id": inst.id,
            "meter_serial": inst.meter_serial,
            "start_utc": start_utc.isoformat(),
            "end_utc": end_utc.isoformat(),
            "net_mwh": net_mwh,
            "inverter_mwh": inv_mwh,
            "cumulative_meter_kwh": cum_kwh,
        })

        row = SolarGenerationInterval(
            organization_id=inst.organization_id,
            project_id=inst.project_id,
            period_id=period_id,
            instance_id=inst.id,
            interval_start_utc=start_utc,
            interval_end_utc=end_utc,
            net_mwh=net_mwh,
            inverter_mwh=float(inv_mwh) if inv_mwh is not None else None,
            irradiance_wm2=float(rec["irradiance_wm2"]) if rec.get("irradiance_wm2") is not None else None,
            cumulative_meter_kwh=float(cum_kwh) if cum_kwh is not None else None,
            source_type=str(rec.get("source_type", "SMART_METER_CSV")).upper(),
            qa_flag=qa_flag,
            qa_detail=qa_detail,
            raw_payload_sha256=payload_digest,
            device_signature_hex=rec.get("device_signature_hex"),
            recorded_by=user.sub,
        )
        db.add(row)
        ingested.append(row)
        flag_counts[qa_flag] = flag_counts.get(qa_flag, 0) + 1

    # Escalate VVB sampling risk tier if QA anomalies occurred (Blueprint Sec 8.2.1)
    if any(k != "OK" for k in flag_counts):
        inst.vvb_risk_tier = "HIGH_RISK"

    db.commit()
    return {
        "instance_id": inst.id,
        "cpa_code": inst.cpa_code,
        "ingested_count": len(ingested),
        "qa_flag_counts": flag_counts,
        "vvb_risk_tier": inst.vvb_risk_tier,
        "batch_merkle_root_sha256": compute_merkle_root([r.raw_payload_sha256 for r in ingested]),
    }


def calculate_grouped_solar_reductions(
    db: Session,
    user: CarbonUser,
    project_id: str,
    period_id: Optional[str] = None,
    project_emissions_tco2e: Decimal = D("0"),
    leakage_tco2e: Decimal = D("0"),
) -> Dict[str, Any]:
    """
    Deterministic Decimal UNFCCC AMS-I.D / ACM0002 calculation:
      ER_y = (Sum of clean MWh across INCLUDED CPAs) * EF_grid_CM - PE_y - LE_y
    Conservatively excludes all EXCLUDED factories and all QA-flagged intervals.
    """
    proj = _get_project_scoped(db, user, project_id)
    prog = db.query(SolarGroupedProgram).filter(SolarGroupedProgram.project_id == proj.id).first()
    if not prog:
        raise HTTPException(status_code=404, detail="SolarGroupedProgram not found for project.")

    ef_cm = D(str(prog.ef_grid_cm_tco2e_mwh))
    instances = db.query(SolarFactoryInstance).filter(SolarFactoryInstance.program_id == prog.id).order_by(SolarFactoryInstance.cpa_code).all()

    total_clean_mwh = D("0")
    total_excluded_mwh = D("0")
    all_leaf_hashes: List[str] = []
    cpa_breakdown = []

    for inst in instances:
        q = db.query(SolarGenerationInterval).filter(SolarGenerationInterval.instance_id == inst.id)
        if period_id:
            q = q.filter(SolarGenerationInterval.period_id == period_id)
        rows = q.all()

        clean_mwh = D("0")
        flagged_mwh = D("0")
        qa_counts: Dict[str, int] = {}
        for r in rows:
            all_leaf_hashes.append(r.raw_payload_sha256)
            qa_counts[r.qa_flag] = qa_counts.get(r.qa_flag, 0) + 1
            if inst.inclusion_status == "INCLUDED" and r.qa_flag == "OK":
                clean_mwh += D(str(r.net_mwh))
            else:
                flagged_mwh += D(str(r.net_mwh))

        total_clean_mwh += clean_mwh
        total_excluded_mwh += flagged_mwh

        cpa_be = clean_mwh * ef_cm
        cpa_breakdown.append({
            "instance_id": inst.id,
            "cpa_code": inst.cpa_code,
            "factory_legal_name": inst.factory_legal_name,
            "installed_kwp": inst.installed_kwp,
            "inclusion_status": inst.inclusion_status,
            "inclusion_deficiencies": json.loads(inst.inclusion_deficiencies_json) if inst.inclusion_deficiencies_json else [],
            "vvb_risk_tier": inst.vvb_risk_tier,
            "clean_creditable_mwh": str(_q4(clean_mwh)),
            "excluded_or_flagged_mwh": str(_q4(flagged_mwh)),
            "qa_flag_counts": qa_counts,
            "baseline_emissions_be_tco2e": str(_q6(cpa_be)),
        })

    baseline_be = total_clean_mwh * ef_cm
    net_draft_er = max(D("0"), baseline_be - project_emissions_tco2e - leakage_tco2e)

    return {
        "project_id": proj.id,
        "project_code": proj.project_code,
        "methodology_code": prog.methodology_code,
        "verification_status": "DRAFT_PENDING_VVB_VERIFICATION",
        "grid_factor": {
            "region": prog.grid_region,
            "factor_kind": prog.grid_factor_kind,
            "ef_grid_cm_tco2e_mwh": str(ef_cm),
            "source_ref": prog.grid_factor_source_ref,
        },
        "generation_summary": {
            "instances_total": len(instances),
            "instances_included": sum(1 for i in instances if i.inclusion_status == "INCLUDED"),
            "instances_excluded": sum(1 for i in instances if i.inclusion_status != "INCLUDED"),
            "clean_creditable_mwh": str(_q4(total_clean_mwh)),
            "excluded_or_flagged_mwh": str(_q4(total_excluded_mwh)),
        },
        "emissions_reductions_tco2e": {
            "baseline_emissions_be_tco2e": str(_q6(baseline_be)),
            "project_emissions_pe_tco2e": str(_q6(project_emissions_tco2e)),
            "leakage_le_tco2e": str(_q6(leakage_tco2e)),
            "net_draft_er_tco2e": str(_q6(net_draft_er)),
        },
        "integrity_anchoring": {
            "interval_leaf_count": len(all_leaf_hashes),
            "merkle_root_sha256": compute_merkle_root(all_leaf_hashes),
        },
        "cpa_instances": cpa_breakdown,
    }
