"""
Phase P2.3 — Grouped Factory Solar Digital MRV Engine (UNFCCC AMS-I.D / ACM0002 + Tool 07 CM).
Implements:
  - Grouped PoA eligibility & double-counting inclusion gate (I-REC, buyer Scope 3, carbon rights, additionality)
  - Blueprint Section 6.1 automated 6-rule QA/QC anomaly detection
  - Lightweight SHA-256 Merkle Root batch anchoring (Blueprint Sec 9.3-9.5)
  - Metered generation only: no emission reduction is worked out here (P08)
  - VVB risk-based sampling tier assignment (HIGH_RISK / MEDIUM_RISK / LOW_RISK)
"""
import datetime
import hashlib
import json
from decimal import Decimal, ROUND_HALF_UP
from typing import Any, Dict, List, Optional
from zoneinfo import ZoneInfo

from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .auth import CarbonUser
from .evidence_vault import canonical_json_sha256
from .solar_models import (
    SolarFactoryInstance,
    SolarGenerationInterval,
    SolarGroupedProgram,
)
from .spine_service import _assert_tenant, _get_period_scoped, _get_project_scoped

SITE_ZONE = ZoneInfo("Asia/Dhaka")  # ponytail: every factory of these programmes is in Bangladesh; a zone per factory when one is not

D = Decimal
Q4 = D("0.0001")
EXCLUDED_QA_FLAGS = frozenset({
    "CALIBRATION_EXPIRED",
    "EXCEEDS_NAMEPLATE",
    "NIGHTTIME_GEN",
    "METER_ROLLBACK_OR_RESET",
    "METER_INVERTER_MISMATCH",
})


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


def _utc(moment: datetime.datetime) -> datetime.datetime:
    """UTC without a mark, as the column holds it. Before P09 the zone was cut off instead of converted."""
    if moment.tzinfo is None:
        raise HTTPException(status_code=422, detail="Every time needs its zone, for example 2026-03-01T12:00:00+06:00")
    if not 2000 <= moment.year < 2100:  # the first and last days of the calendar cannot be converted
        raise HTTPException(status_code=422, detail=f"Not a time of a meter reading: {moment.isoformat()}")
    return moment.astimezone(datetime.timezone.utc).replace(tzinfo=None)


def ingest_generation_intervals(
    db: Session,
    user: CarbonUser,
    instance_id: str,
    records: List[Dict[str, Any]],
    period_id: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Stores a batch completely or not at all. An interval that is already there with the same content has no effect, so a batch
    can be sent again after a lost answer; other content for the same time, or a partly shared time, is refused (409).
    """
    inst = db.query(SolarFactoryInstance).filter(SolarFactoryInstance.id == instance_id).with_for_update().first()  # one batch per meter at a time
    if not inst:
        raise HTTPException(status_code=404, detail="Solar factory instance not found")
    _assert_tenant(inst, user, "Solar factory instance")

    if period_id and _get_period_scoped(db, user, period_id).project_id != inst.project_id:
        raise HTTPException(status_code=422, detail="The monitoring period belongs to another project")
    records = sorted(({**r, "sent": (r["interval_start_utc"].isoformat(), r["interval_end_utc"].isoformat()),
                       "interval_start_utc": _utc(r["interval_start_utc"]), "interval_end_utc": _utc(r["interval_end_utc"])} for r in records),
                     key=lambda r: (r["interval_start_utc"], r["interval_end_utc"]))
    now_utc = datetime.datetime.utcnow() + datetime.timedelta(minutes=5)
    prior_row = (
        db.query(SolarGenerationInterval)
        .filter(SolarGenerationInterval.instance_id == inst.id, SolarGenerationInterval.interval_start_utc < records[0]["interval_start_utc"])
        .order_by(SolarGenerationInterval.interval_start_utc.desc())
        .first()
    )
    last_cum_kwh = prior_row.cumulative_meter_kwh if prior_row else None

    ingested = []
    batch: List[str] = []  # the digest of every reading of the batch, also of those already stored: a repeat has the same root
    repeated = 0
    flag_counts: Dict[str, int] = {}

    for rec in records:
        start_utc: datetime.datetime = rec["interval_start_utc"]
        end_utc: datetime.datetime = rec["interval_end_utc"]
        if end_utc <= start_utc:
            raise HTTPException(status_code=422, detail="interval_end_utc must be strictly after interval_start_utc.")
        if end_utc > now_utc:
            raise HTTPException(status_code=422, detail=f"Future timestamp rejected: {end_utc.isoformat()}")

        net_mwh = float(rec["net_mwh"])
        if net_mwh < 0:
            raise HTTPException(status_code=422, detail="Negative net_mwh generation rejected.")
        inv_mwh = rec.get("inverter_mwh")
        cum_kwh = rec.get("cumulative_meter_kwh")
        duration_h = (end_utc - start_utc).total_seconds() / 3600.0
        payload_digest = canonical_json_sha256({
            "instance_id": inst.id,
            "meter_serial": inst.meter_serial,
            "start_utc": start_utc.isoformat(),
            "end_utc": end_utc.isoformat(),
            "net_mwh": net_mwh,
            "inverter_mwh": inv_mwh,
            "cumulative_meter_kwh": cum_kwh,
        })
        batch.append(payload_digest)

        stored = ingested[-1] if ingested and ingested[-1].interval_end_utc > start_utc else db.query(SolarGenerationInterval).filter(
            SolarGenerationInterval.instance_id == inst.id,
            SolarGenerationInterval.interval_start_utc < end_utc,
            SolarGenerationInterval.interval_end_utc > start_utc,
        ).order_by(SolarGenerationInterval.interval_start_utc).first()
        if stored:
            if (stored.raw_payload_sha256, stored.irradiance_wm2, stored.source_type, stored.period_id) == (
                    payload_digest, rec.get("irradiance_wm2"), str(rec.get("source_type", "SMART_METER_CSV")).upper(), period_id):
                repeated += 1
                last_cum_kwh = stored.cumulative_meter_kwh if stored.cumulative_meter_kwh is not None else last_cum_kwh
                continue
            raise HTTPException(status_code=409, detail=f"{start_utc.isoformat()}Z to {end_utc.isoformat()}Z overlaps a stored interval "
                                f"({stored.interval_start_utc.isoformat()}Z to {stored.interval_end_utc.isoformat()}Z) with other content; nothing of this batch was stored")

        max_physical_mwh = (inst.installed_kwp / 1000.0) * duration_h * 1.05

        # Blueprint Section 6.1 Automated QA/QC Pipeline
        qa_flag = "OK"
        qa_detail = None

        local_start, local_end = (t.replace(tzinfo=datetime.timezone.utc).astimezone(SITE_ZONE) for t in (start_utc, end_utc))
        bd_local_hour = local_start.hour
        if (local_end - datetime.timedelta(microseconds=1)).date() > inst.calibration_expiry_date:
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
            reported_start=rec["sent"][0],
            reported_end=rec["sent"][1],
            recorded_by=user.sub,
        )
        db.add(row)
        ingested.append(row)
        flag_counts[qa_flag] = flag_counts.get(qa_flag, 0) + 1

    # Escalate VVB sampling risk tier if QA anomalies occurred (Blueprint Sec 8.2.1)
    if any(k != "OK" for k in flag_counts):
        inst.vvb_risk_tier = "HIGH_RISK"

    try:
        db.commit()
    except IntegrityError:  # another writer was faster; the database refuses an overlap whoever wrote it
        db.rollback()
        raise HTTPException(status_code=409, detail="Another writer stored readings for the same time at this moment; nothing of this batch was stored") from None
    return {
        "instance_id": inst.id,
        "cpa_code": inst.cpa_code,
        "ingested_count": len(ingested),
        "already_stored_count": repeated,
        "evidence_grade": "UNVERIFIED",  # a person sent the values; no device was identified
        "qa_flag_counts": flag_counts,
        "vvb_risk_tier": inst.vvb_risk_tier,
        "batch_merkle_root_sha256": compute_merkle_root(batch),
    }


def metered_generation(db: Session, user: CarbonUser, project_id: str, period_id: Optional[str] = None) -> Dict[str, Any]:
    """
    Metered generation of the included factories, without flagged intervals. No tonnes of CO2 (P08).

    The same kilowatt hours already lower a factory's purchased electricity (P02) and can be part of a plan (P06). Turning them into
    a reduction here as well would count them twice, and the grid factor of a program was entered without anybody's approval.
    """
    proj = _get_project_scoped(db, user, project_id)
    prog = db.query(SolarGroupedProgram).filter(SolarGroupedProgram.project_id == proj.id).first()
    if not prog:
        raise HTTPException(status_code=404, detail="SolarGroupedProgram not found for project.")

    instances = db.query(SolarFactoryInstance).filter(SolarFactoryInstance.program_id == prog.id).order_by(SolarFactoryInstance.cpa_code).all()

    total_clean_mwh = D("0")
    total_excluded_mwh = D("0")
    all_leaf_hashes: List[str] = []
    cpa_breakdown = []

    for inst in instances:
        q = db.query(SolarGenerationInterval).filter(SolarGenerationInterval.instance_id == inst.id)
        if period_id:
            q = q.filter(SolarGenerationInterval.period_id == period_id)
        rows = q.order_by(SolarGenerationInterval.interval_start_utc, SolarGenerationInterval.created_at, SolarGenerationInterval.id).all()

        counted_until = datetime.datetime.min
        clean_mwh = D("0")
        flagged_mwh = D("0")
        qa_counts: Dict[str, int] = {}
        for r in rows:
            all_leaf_hashes.append(r.raw_payload_sha256)
            # Rows from before P09 can share a time; the same generation then counts once and the rest is shown as excluded.
            flag = "OVERLAPS_COUNTED_INTERVAL" if r.qa_flag == "OK" and r.interval_start_utc < counted_until else r.qa_flag
            qa_counts[flag] = qa_counts.get(flag, 0) + 1
            if flag == "OK":
                counted_until = r.interval_end_utc
            if inst.inclusion_status == "INCLUDED" and flag == "OK":
                clean_mwh += D(str(r.net_mwh))
            else:
                flagged_mwh += D(str(r.net_mwh))

        total_clean_mwh += clean_mwh
        total_excluded_mwh += flagged_mwh

        cpa_breakdown.append({
            "instance_id": inst.id,
            "cpa_code": inst.cpa_code,
            "factory_legal_name": inst.factory_legal_name,
            "installed_kwp": inst.installed_kwp,
            "inclusion_status": inst.inclusion_status,
            "inclusion_deficiencies": json.loads(inst.inclusion_deficiencies_json) if inst.inclusion_deficiencies_json else [],
            "vvb_risk_tier": inst.vvb_risk_tier,
            "metered_mwh": str(_q4(clean_mwh)),
            "excluded_or_flagged_mwh": str(_q4(flagged_mwh)),
            "qa_flag_counts": qa_counts,
        })

    return {
        "project_id": proj.id,
        "project_code": proj.project_code,
        "methodology_code": prog.methodology_code,
        "verification_status": "NOT_VERIFIED",
        "grid_factor": {
            "region": prog.grid_region,
            "factor_kind": prog.grid_factor_kind,
            "ef_grid_cm_tco2e_mwh": str(prog.ef_grid_cm_tco2e_mwh),
            "approved": False,
            "source_ref": prog.grid_factor_source_ref,
        },
        "generation_summary": {
            "instances_total": len(instances),
            "instances_included": sum(1 for i in instances if i.inclusion_status == "INCLUDED"),
            "instances_excluded": sum(1 for i in instances if i.inclusion_status != "INCLUDED"),
            "metered_mwh": str(_q4(total_clean_mwh)),
            "excluded_or_flagged_mwh": str(_q4(total_excluded_mwh)),
        },
        "reduction_tco2e": None,
        "withheld_because": ["ELECTRICITY_ALREADY_COUNTED_IN_SCOPE_2", "GRID_FACTOR_NOT_APPROVED", "NO_INDEPENDENT_VERIFICATION"],
        "integrity_anchoring": {
            "interval_leaf_count": len(all_leaf_hashes),
            "merkle_root_sha256": compute_merkle_root(all_leaf_hashes),
        },
        "cpa_instances": cpa_breakdown,
    }
