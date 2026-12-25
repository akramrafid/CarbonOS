"""
ESG ledger domain service: facilities, reporting periods, factor governance, activity workflow,
calculation runs, period locking and immutable report snapshots.

Every function takes the authenticated Principal; the organization always comes from it.
Rules live here, not in route handlers. Every state change writes an AuditEvent in the same
transaction. Raises DomainError(status, message) for the HTTP layer to translate.
"""
import csv
import datetime as dt
import hashlib
import io
import json
import os
import re
from collections import Counter, defaultdict
from dataclasses import replace
from decimal import ROUND_HALF_UP, Decimal
from typing import Optional

from sqlalchemy import func, insert, or_, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from . import accounting, audit_chain, energy, gwp, meter_time, replay, scope3
from .auth import Principal, canonicalize_email
from .ledger_models import (
    ActivityRecord, AuditEvent, CalculationLine, CalculationRun, ContractualInstrument,
    BaseYearChange, EmissionFactor, Equipment, EquipmentEvent, Facility, FacilityOwnership, GasCertificate, Invitation, LegalEntity,
    MetricObservation, PeriodRestatementRequest, RESTATEMENT_TRIGGERS, ReportingPeriod, ReportSnapshot, Scope3Record, _now,
)
from .models import ESGMembership, ESGOrganization, ESGDocument
from .evidence import visible_document_filter

# /4: the uncertainty, energy_consumption, scope3 and base_year blocks of methodology 1.5. /3 had no scope3 lines.
REPORT_SCHEMA = "carbonos.esg.report/4"
DEMO_EXPORT_NOTICE = "DEMO WORKSPACE — SAMPLE DATA / NOT VERIFIED / NOT FOR REPORTING"
DISCLAIMERS = [
    "Internal calculation prepared with CarbonOS. Not externally assured or verified.",
    "Scope 3 emissions are not included in this report.",
    "Emission factors are those approved by the organization or platform; see each factor's source citation.",
    "Market-based Scope 2 follows the GHG Protocol Scope 2 Guidance hierarchy; where no contractual instrument, "
    "supplier-specific rate or residual mix applies, the location-based rate is used, as "
    "scope2_market_based_disclosure states.",
]


class DomainError(Exception):
    def __init__(self, status: int, message: str, code: Optional[str] = None):
        super().__init__(message)
        self.status = status
        self.message = message
        if code:
            self.code = code  # sent as X-Error-Code, so that a page can offer the next step


def _need(principal: Principal, permission: str):
    if not principal.can(permission):
        raise DomainError(403, f"Role '{principal.role}' lacks '{permission}' permission")


_SHA256_RE = re.compile(r"^[0-9a-fA-F]{64}$")


def _validate_sha256(val: Optional[str]) -> Optional[str]:
    if val is None or val == "":
        return None
    s = str(val).strip().lower()
    if not _SHA256_RE.match(s):
        raise DomainError(422, "source_file_sha256 must be a 64-character hex SHA-256 digest")
    return s


def _is_ancestor(inviter_of: dict, start: str, target: str, max_depth: int = 10) -> bool:
    cur = start
    seen = set()
    for _ in range(max_depth):
        parent = inviter_of.get(cur)
        if not parent or parent in seen:
            return False
        if parent == target:
            return True
        seen.add(parent)
        cur = parent
    return False


def _assert_independent_reviewer(
    db: Session,
    principal: Principal,
    creator_sub: str,
    noun: str = "record",
    check_org_lineage: bool = True,
):
    """Hardened dual-control check: blocks self-approval, invitation ancestry loops, and shared canonical email."""
    if creator_sub == principal.sub:
        raise DomainError(403, f"Separation of duties: you cannot approve a {noun} you created")

    if check_org_lineage:
        memberships = db.query(ESGMembership).filter(
            ESGMembership.organization_id == principal.organization_id
        ).all()
        accepted_invs = db.query(Invitation).filter(
            Invitation.organization_id == principal.organization_id,
            Invitation.accepted_by.isnot(None),
        ).all()
    else:
        memberships = db.query(ESGMembership).filter(
            ESGMembership.user_sub.in_([creator_sub, principal.sub])
        ).all()
        accepted_invs = []

    creator_emails = set()
    approver_emails = set()
    app_email = canonicalize_email(getattr(principal, "verified_email", None))
    if app_email:
        approver_emails.add(app_email)

    inviter_of = {}
    for inv in accepted_invs:
        if inv.accepted_by and inv.invited_by:
            inviter_of.setdefault(inv.accepted_by, inv.invited_by)

    for m in memberships:
        if m.invited_by_sub:
            inviter_of[m.user_sub] = m.invited_by_sub
        c_email = m.canonical_email or canonicalize_email(m.verified_email)
        if c_email:
            if m.user_sub == creator_sub:
                creator_emails.add(c_email)
            if m.user_sub == principal.sub:
                approver_emails.add(c_email)

    if creator_emails & approver_emails:
        raise DomainError(403, f"Separation of duties: approver and preparer of this {noun} share a verified email identity")

    if check_org_lineage:
        if _is_ancestor(inviter_of, principal.sub, creator_sub):
            raise DomainError(403, f"Separation of duties: an invited member cannot approve a {noun} created by their inviter")
        if _is_ancestor(inviter_of, creator_sub, principal.sub):
            raise DomainError(403, f"Separation of duties: an inviter cannot approve a {noun} created by a member they invited")


def audit(db: Session, principal: Principal, action: str, entity_type: str, entity_id: Optional[str], data=None):
    audit_chain.append(db, AuditEvent, organization_id=principal.organization_id, actor_sub=principal.sub,
                       action=action, entity_type=entity_type, entity_id=entity_id, data=_jsonable(data))


def _jsonable(obj):
    return json.loads(json.dumps(obj, default=_json_default)) if obj is not None else None


def _json_default(o):
    if isinstance(o, Decimal):
        return format(o, "f")
    if isinstance(o, (dt.date, dt.datetime)):
        return o.isoformat()
    raise TypeError(type(o).__name__)


def canonical_json(obj) -> str:
    return json.dumps(obj, default=_json_default, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def row_dict(row) -> dict:
    return {c.name: getattr(row, c.name) for c in row.__table__.columns}


def _serialize(db: Session, principal: Principal) -> None:
    """Take turns with every other writer of this organization until this transaction ends.

    Call it before reading what a decision depends on (is there an overlap? is it still a draft?), and after
    _open_period, so two transactions never wait for each other. Every write ends in the organization's audit chain and
    would wait there anyway; waiting first makes the check and the write one step.
    """
    audit_chain.lock(db, principal.organization_id)


def _fresh(db: Session, row):
    """The row as it is now, after waiting for a lock."""
    return db.query(type(row)).filter(type(row).id == row.id).populate_existing().one()


def _get(db: Session, model, principal: Principal, id: str):
    obj = db.query(model).filter(model.id == id, model.organization_id == principal.organization_id).first()
    if obj is None:
        raise DomainError(404, f"{model.__name__} not found")
    return obj


# --- organization structure -----------------------------------------------------------

def create_legal_entity(db, principal, data):
    _need(principal, "admin")
    le = LegalEntity(organization_id=principal.organization_id, **data)
    db.add(le)
    db.flush()
    audit(db, principal, "legal_entity.create", "legal_entity", le.id, data)
    db.commit()
    return le


def create_facility(db, principal, data):
    _need(principal, "admin")
    _get(db, LegalEntity, principal, data["legal_entity_id"])
    if data.get("time_zone") and not meter_time.known(data["time_zone"]):
        raise DomainError(422, "Unknown time zone; use a name such as Asia/Dhaka")
    fac = Facility(organization_id=principal.organization_id, **data)
    db.add(fac)
    db.flush()
    audit(db, principal, "facility.create", "facility", fac.id, data)
    db.commit()
    return fac


def create_period(db, principal, data):
    _need(principal, "admin")
    if data["boundary_method"] not in accounting.BOUNDARY_METHODS:
        raise DomainError(422, "Unknown boundary method")
    if data["end_date"] <= data["start_date"]:
        raise DomainError(422, "end_date must be after start_date")
    period = ReportingPeriod(organization_id=principal.organization_id, created_by=principal.sub, **data)
    db.add(period)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise DomainError(409, "A reporting period with this name already exists")
    audit(db, principal, "period.create", "reporting_period", period.id, data)
    db.commit()
    return period


# --- dated facility ownership, Scope 3 (Cat 1-15), and Ch. 5 base-year policy ----------

def create_facility_ownership(db, principal, facility_id, data):
    _need(principal, "admin")
    _get(db, Facility, principal, facility_id)
    if data.get("effective_to") and data["effective_to"] < data["effective_from"]:
        raise DomainError(422, "effective_to must be on or after effective_from")
    _serialize(db, principal)
    clash = next((o for o in _ownership_rows(db, principal) if o.facility_id == facility_id
                  and o.effective_from <= (data.get("effective_to") or dt.date.max)
                  and (o.effective_to or dt.date.max) >= data["effective_from"]), None)
    if clash:
        raise DomainError(409, f"Overlaps ownership entry {clash.id} ({clash.effective_from} to "
                               f"{clash.effective_to or 'open'}): void it, or choose dates outside it")
    row = FacilityOwnership(
        organization_id=principal.organization_id,
        facility_id=facility_id,
        created_by=principal.sub,
        **data,
    )
    db.add(row)
    db.flush()
    audit(db, principal, "facility_ownership.create", "facility_ownership", row.id,
          {"facility_id": facility_id, **data})
    db.commit()
    return row


def void_facility_ownership(db, principal, ownership_id, reason):
    """Withdraw a wrong entry; it stays on record. Runs calculated with it can no longer be locked."""
    _need(principal, "admin")
    _serialize(db, principal)
    row = _fresh(db, _get(db, FacilityOwnership, principal, ownership_id))
    if row.voided_at is not None:
        raise DomainError(409, "Ownership entry is already void")
    change = db.query(BaseYearChange.id).filter(BaseYearChange.ownership_id == row.id,
                                                BaseYearChange.status.in_(("PENDING", "APPROVED", "APPLIED"))).first()
    if change:
        raise DomainError(409, f"Base-year change {change[0]} rests on this entry; reject that change first")
    row.voided_by, row.voided_at, row.void_reason = principal.sub, _now(), reason
    audit(db, principal, "facility_ownership.void", "facility_ownership", row.id, {"reason": reason})
    db.commit()
    return row


def _ownership_rows(db, principal):
    return db.query(FacilityOwnership).filter(
        FacilityOwnership.organization_id == principal.organization_id, FacilityOwnership.voided_at.is_(None),
    ).order_by(FacilityOwnership.facility_id, FacilityOwnership.effective_from, FacilityOwnership.id).all()


def _ownership_spans(db, principal):
    return tuple(accounting.FacilityOwnershipPeriod(
        r.facility_id, r.effective_from, r.effective_to, r.operational_control, r.financial_control,
        Decimal(r.equity_share_pct), _dec(r.joint_financial_share_pct)) for r in _ownership_rows(db, principal))


def _accounting_facilities(facs):
    return {f.id: accounting.Facility(f.id, f.grid_region, f.operational_control, f.financial_control,
                                      Decimal(f.equity_share_pct), f.legal_entity_id,
                                      _dec(f.joint_financial_share_pct)) for f in facs}


def _scope3_calc(rec, period):
    """A stored record as the calculation reads it. Rows from before 0016 have no dates: they cover the period."""
    return scope3.Record(
        id=rec.id, category=rec.category, method=rec.calculation_method, description=rec.activity_description,
        quantity=Decimal(rec.quantity), unit=rec.unit, start=rec.activity_start or period.start_date,
        end=rec.activity_end or period.end_date, factor_value=_dec(rec.factor_kgco2e_per_unit),
        factor_source=rec.factor_source, factor_id=rec.factor_id, facility_id=rec.facility_id,
        uncertainty_pct=_dec(rec.uncertainty_pct), gwp_basis=rec.gwp_basis, share_note=rec.share_note,
        source_ref=rec.source_ref)


def _scope3_twin(db, period, rec):
    """Another live record for the same activity, facility, source and overlapping dates."""
    mine = _scope3_calc(rec, period)
    rows = db.query(Scope3Record).filter(
        Scope3Record.organization_id == rec.organization_id, Scope3Record.period_id == period.id,
        Scope3Record.category == rec.category, Scope3Record.status.in_(("DRAFT", "SUBMITTED", "APPROVED"))).all()
    for other in rows:
        o = _scope3_calc(other, period)
        if other.id != rec.id and scope3.duplicate_key(o) == scope3.duplicate_key(mine) \
                and o.start <= mine.end and mine.start <= o.end:
            return other
    return None


def create_scope3_record(db, principal, data):
    _need(principal, "write")
    period = _open_period(db, principal, data["period_id"])
    data = dict(data)
    if data.get("facility_id"):
        _get(db, Facility, principal, data["facility_id"])
    if data["category"] not in scope3.CATEGORIES:
        raise DomainError(422, f"Unknown Scope 3 category '{data['category']}'")
    if data["calculation_method"] not in scope3.METHODS:
        raise DomainError(422, f"Unknown Scope 3 calculation method '{data['calculation_method']}'")
    _check_source_document(db, principal, data.get("source_document_id"))
    start, end = data.get("activity_start") or period.start_date, data.get("activity_end") or period.end_date
    if end < start:
        raise DomainError(422, "activity_end must not be before activity_start")
    if start < period.start_date or end > period.end_date:
        raise DomainError(422, "The record's dates must fall inside the reporting period: enter each period's part on its own")
    data.update(activity_start=start, activity_end=end)
    if data.get("factor_id"):
        f = visible_factors(db, principal).filter(EmissionFactor.id == data["factor_id"]).first()
        if f is None or f.status != "APPROVED" or f.factor_kind != "scope3_activity":
            raise DomainError(422, "Select an approved Scope 3 activity factor, or enter a factor and its source")
        try:
            scale = accounting.convert(Decimal(1), data["unit"], f.unit)
        except accounting.UnitError as e:
            raise DomainError(422, str(e))
        data.update(factor_kgco2e_per_unit=Decimal(f.kgco2e_per_unit) * scale, gwp_basis=f.gwp_basis,
                    factor_source=f"{f.source_publisher}, {f.source_document} ({f.source_year})")
    elif data.get("factor_kgco2e_per_unit") is None or not (data.get("factor_source") or "").strip():
        raise DomainError(422, "Give a factor with its source, or select an approved factor")
    emissions_kg = (Decimal(str(data["quantity"])) * Decimal(str(data["factor_kgco2e_per_unit"]))).quantize(
        accounting.KG_PRECISION, rounding=ROUND_HALF_UP)
    rec = Scope3Record(organization_id=principal.organization_id, emissions_kg=emissions_kg, status="DRAFT",
                       created_by=principal.sub, **data)
    _serialize(db, principal)
    twin = _scope3_twin(db, period, rec)
    if twin:
        raise DomainError(409, f"Record {twin.id} already covers this activity, facility, source and dates")
    db.add(rec)
    db.flush()
    audit(db, principal, "scope3.create", "scope3_record", rec.id, data)
    db.commit()
    return rec


def submit_scope3_record(db, principal, rec_id):
    _need(principal, "write")
    rec = _get(db, Scope3Record, principal, rec_id)
    period = _open_period(db, principal, rec.period_id)
    _serialize(db, principal)
    rec = _fresh(db, rec)
    if rec.status not in ("DRAFT", "REJECTED", "EXCLUDED"):
        raise DomainError(409, f"Cannot submit a {rec.status} Scope 3 record")
    twin = _scope3_twin(db, period, rec)  # it may have been entered again while this one was rejected
    if twin:
        raise DomainError(409, f"Record {twin.id} already covers this activity, facility, source and dates")
    _transition(db, principal, rec, rec.status, {"status": "SUBMITTED", "submitted_at": _now()}, "scope3.submit")
    db.commit()
    db.refresh(rec)
    return rec


def review_scope3_record(db, principal, rec_id, approve: bool, comment: Optional[str]):
    _need(principal, "review")
    rec = _get(db, Scope3Record, principal, rec_id)
    _open_period(db, principal, rec.period_id)
    _assert_independent_reviewer(db, principal, rec.created_by, noun="Scope 3 record")
    if not approve and not (comment or "").strip():
        raise DomainError(422, "A rejection needs a comment")
    _transition(
        db,
        principal,
        rec,
        "SUBMITTED",
        {"status": "APPROVED" if approve else "REJECTED", "reviewed_by": principal.sub, "reviewed_at": _now(),
         "review_comment": comment},
        "scope3.approve" if approve else "scope3.reject",
        {"comment": comment},
    )
    db.commit()
    db.refresh(rec)
    return rec


def exclude_scope3_record(db, principal, rec_id, reason: str):
    """An independent reviewer leaves an unapproved record out of the inventory, with a reason the report prints."""
    _need(principal, "review")
    rec = _get(db, Scope3Record, principal, rec_id)
    _open_period(db, principal, rec.period_id)
    _assert_independent_reviewer(db, principal, rec.created_by, noun="Scope 3 record")
    if not (reason or "").strip():
        raise DomainError(422, "An exclusion needs a reason")
    if rec.status not in ("DRAFT", "SUBMITTED"):
        raise DomainError(409, f"Cannot exclude a {rec.status} Scope 3 record")
    _transition(db, principal, rec, rec.status,
                {"status": "EXCLUDED", "reviewed_by": principal.sub, "reviewed_at": _now(),
                 "review_comment": reason.strip()}, "scope3.exclude", {"reason": reason.strip()})
    db.commit()
    db.refresh(rec)
    return rec


# --- facility equipment register --------------------------------------------------------

def create_equipment(db, principal, data):
    """Register a generator or refrigeration unit. Its reference is unique per facility (409 otherwise)."""
    _need(principal, "admin")
    _get(db, Facility, principal, data["facility_id"])
    if data["kind"] != "generator" and data.get("fuel"):
        raise DomainError(422, "Only generators declare a fuel")
    eq = Equipment(organization_id=principal.organization_id, created_by=principal.sub, **data)
    db.add(eq)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise DomainError(409, f"Equipment '{data['equipment_ref']}' is already registered at this facility")
    audit(db, principal, "equipment.create", "equipment", eq.id, data)
    db.commit()
    return eq


def _refrigerant_key(name):
    return gwp.ALIASES.get(name, name)


def create_equipment_event(db, principal, equipment_id, data):
    """Append a dated install / retire / recharge event to a refrigeration unit's register."""
    _need(principal, "write")
    eq = _get(db, Equipment, principal, equipment_id)
    if eq.kind != "refrigeration":
        raise DomainError(422, "Register events apply to refrigeration units")
    kind, day = data["event_type"], data["event_date"]
    _serialize(db, principal)
    live = db.query(EquipmentEvent).filter(EquipmentEvent.equipment_id == eq.id, EquipmentEvent.voided_at.is_(None)).all()
    installs = [e for e in live if e.event_type == "install"]
    retired = next((e for e in live if e.event_type == "retire"), None)
    if kind == "retire":
        if data.get("refrigerant") or data.get("charge_kg") is not None:
            raise DomainError(422, "A retire event retires the whole unit: give no refrigerant or charge")
        if not any(e.event_date <= day for e in installs):
            raise DomainError(422, "Cannot retire a unit before it was installed")
    else:
        name = data.get("refrigerant")
        if not name or gwp.refrigerant_composition(name) is None:
            raise DomainError(422, f"Unknown refrigerant '{name}'")
        if data.get("charge_kg") is None:
            raise DomainError(422, f"A {kind} event needs charge_kg (> 0)")
        same_gas = [e for e in installs if _refrigerant_key(e.refrigerant) == _refrigerant_key(name)]
        if kind == "install" and same_gas:
            raise DomainError(409, f"{name} is already installed in {eq.equipment_ref}; void that event to correct it")
        if kind == "recharge" and not any(e.event_date <= day for e in same_gas):
            raise DomainError(422, f"{eq.equipment_ref} has no {name} installed on {day}")
    if retired is not None and (kind == "retire" or retired.event_date <= day):
        raise DomainError(409, f"{eq.equipment_ref} was retired on {retired.event_date}")
    event = EquipmentEvent(organization_id=principal.organization_id, equipment_id=eq.id, created_by=principal.sub, **data)
    db.add(event)
    db.flush()
    audit(db, principal, f"equipment_event.{kind}", "equipment_event", event.id, {**data, "equipment_id": eq.id})
    db.commit()
    return event


def void_equipment_event(db, principal, event_id, reason):
    _need(principal, "admin")
    event = _get(db, EquipmentEvent, principal, event_id)
    n = db.execute(update(EquipmentEvent).where(EquipmentEvent.id == event.id, EquipmentEvent.voided_at.is_(None))
                   .values(voided_at=_now(), voided_by=principal.sub, void_reason=reason)).rowcount
    if n != 1:
        db.rollback()
        raise DomainError(409, "Event is already void")
    audit(db, principal, "equipment_event.void", "equipment_event", event.id, {"reason": reason})
    db.commit()
    db.refresh(event)
    return event


def _load_register(db, principal):
    """Live (not voided) register events with their unit's facility, in date order."""
    return db.query(EquipmentEvent, Equipment.facility_id).join(
        Equipment, (Equipment.id == EquipmentEvent.equipment_id) & (Equipment.organization_id == EquipmentEvent.organization_id)
    ).filter(EquipmentEvent.organization_id == principal.organization_id, EquipmentEvent.voided_at.is_(None)) \
        .order_by(EquipmentEvent.event_date, EquipmentEvent.id).all()


def _register_charges(register, facility_id, refrigerant, start, end):
    """Full charge of this gas in service at the start of `start` and at the end of `end`: (start kg, end kg,
    kg recharged in the window, ids of the events used). An install or retire dated inside the window changes the
    end charge only, so filling a new unit from purchased gas nets to zero."""
    key = _refrigerant_key(refrigerant)
    events = [e for e, fac in register if fac == facility_id]
    retired = {e.equipment_id: e.event_date for e in events if e.event_type == "retire"}
    installs = [e for e in events if e.event_type == "install" and _refrigerant_key(e.refrigerant) == key]

    def charge(day, inclusive):
        return sum((Decimal(e.charge_kg) for e in installs
                    if (e.event_date <= day if inclusive else e.event_date < day)
                    and (e.equipment_id not in retired
                         or (retired[e.equipment_id] > day if inclusive else retired[e.equipment_id] >= day))),
                   Decimal(0))
    recharges = [e for e in events if e.event_type == "recharge" and _refrigerant_key(e.refrigerant) == key
                 and start <= e.event_date <= end]
    units = {e.equipment_id for e in installs}
    used = sorted({e.id for e in installs} | {e.id for e in recharges}
                  | {e.id for e in events if e.event_type == "retire" and e.equipment_id in units})
    return charge(start, False), charge(end, True), sum((Decimal(e.charge_kg) for e in recharges), Decimal(0)), used


# Activity types that may carry a generator_ref: generator fuels and the generator's own (memo) output.
GENERATOR_ACTIVITY_TYPES = ("diesel", "petrol", "lpg", "natural_gas", "furnace_oil", "captive_generation_output")


def _check_generator(db, principal, data):
    ref = data.get("generator_ref")
    if not ref:
        return
    if data["activity_type"] not in GENERATOR_ACTIVITY_TYPES:
        raise DomainError(422, f"generator_ref applies to generator fuel or captive_generation_output, "
                               f"not {data['activity_type']}")
    eq = db.query(Equipment).filter(Equipment.organization_id == principal.organization_id,
                                    Equipment.facility_id == data["facility_id"],
                                    Equipment.equipment_ref == ref).first()
    if eq is None or eq.kind != "generator":
        raise DomainError(422, f"Generator '{ref}' is not registered at this facility (POST /equipment)")


# --- gas-analysis certificates -----------------------------------------------------------

def create_gas_certificate(db, principal, data):
    """A distributor's gas-analysis certificate as DRAFT evidence; a second person approves it."""
    _need(principal, "write")
    _get(db, Facility, principal, data["facility_id"])
    if data["valid_to"] < data["valid_from"]:
        raise DomainError(422, "valid_to must not be before valid_from")
    try:
        gcv = accounting.heating_value_mj_per_m3(data.pop("gcv"), data.pop("gcv_unit"))
    except accounting.UnitError as e:
        raise DomainError(422, str(e))
    cert = GasCertificate(organization_id=principal.organization_id, gcv_mj_per_m3=gcv, status="DRAFT",
                          created_by=principal.sub, **data)
    db.add(cert)
    db.flush()
    audit(db, principal, "gas_certificate.create", "gas_certificate", cert.id, {**data, "gcv_mj_per_m3": gcv})
    db.commit()
    return cert


def approve_gas_certificate(db, principal, cert_id):
    _need(principal, "review")
    cert = _get(db, GasCertificate, principal, cert_id)
    _assert_independent_reviewer(db, principal, cert.created_by, noun="certificate")
    _serialize(db, principal)
    overlapping = db.query(GasCertificate.id).filter(
        GasCertificate.organization_id == principal.organization_id, GasCertificate.facility_id == cert.facility_id,
        GasCertificate.status == "APPROVED", GasCertificate.id != cert.id,
        GasCertificate.valid_from <= cert.valid_to, GasCertificate.valid_to >= cert.valid_from).first()
    if overlapping:
        raise DomainError(409, f"Validity overlaps approved certificate {overlapping[0]} for this facility: void it "
                               "first, so that one heating value applies to each day")
    n = db.execute(update(GasCertificate).where(GasCertificate.id == cert.id, GasCertificate.status == "DRAFT")
                   .values(status="APPROVED", approved_by=principal.sub, approved_at=_now())).rowcount
    if n != 1:
        db.rollback()
        raise DomainError(409, "Only DRAFT certificates can be approved")
    audit(db, principal, "gas_certificate.approve", "gas_certificate", cert.id)
    db.commit()
    db.refresh(cert)
    return cert


def void_gas_certificate(db, principal, cert_id, reason):
    """Withdraw a certificate entered wrongly: RETIRED and kept for audit; the next calculation no longer uses it."""
    _need(principal, "admin")
    if not (reason or "").strip():
        raise DomainError(422, "A void needs a reason")
    cert = _get(db, GasCertificate, principal, cert_id)
    previous = cert.status
    n = db.execute(update(GasCertificate).where(GasCertificate.id == cert.id, GasCertificate.status != "RETIRED")
                   .values(status="RETIRED")).rowcount
    if n != 1:
        db.rollback()
        raise DomainError(409, "The certificate is already void")
    audit(db, principal, "gas_certificate.void", "gas_certificate", cert.id,
          {"reason": reason, "previous_status": previous})
    db.commit()
    db.refresh(cert)
    return cert


def _approved_certificates(db, principal):
    return db.query(GasCertificate).filter(GasCertificate.organization_id == principal.organization_id,
                                           GasCertificate.status == "APPROVED") \
        .order_by(GasCertificate.facility_id, GasCertificate.valid_from.desc(), GasCertificate.id).all()


def _with_certificate(a, rec, certificates):
    """At facility level the distributor's certificate is preferred: an approved certificate whose validity covers
    the whole record replaces the record's heating value (latest valid_from wins)."""
    if rec.activity_type != "natural_gas":
        return a
    cert = next((c for c in certificates if c.facility_id == rec.facility_id
                 and c.valid_from <= rec.activity_start and rec.activity_end <= c.valid_to), None)
    if cert is None:
        return a
    return replace(a, heating_value=accounting.HeatingValue(
        Decimal(cert.gcv_mj_per_m3), Decimal(cert.ncv_to_gcv), cert.reference_conditions,
        f"gas certificate {cert.certificate_ref} ({cert.distributor}), valid {cert.valid_from}..{cert.valid_to}",
        False, _dec(cert.uncertainty_pct)))


# --- contractual instruments (market-based Scope 2, level 1) ------------------------------------

def create_contractual_instrument(db, principal, data):
    """Certificates or a PPA as DRAFT evidence, with the evidence for each Scope 2 Quality Criterion it meets; a second
    person approves it. It covers one facility inside one reporting period, so its MWh cannot be applied twice."""
    _need(principal, "write")
    _get(db, Facility, principal, data["facility_id"])
    period = _open_period(db, principal, data["period_id"])
    if not period.start_date <= data["applies_from"] <= data["applies_to"] <= period.end_date:
        raise DomainError(422, "applies_from..applies_to must lie inside the reporting period")
    if data["generation_end"] < data["generation_start"]:
        raise DomainError(422, "generation_end must not be before generation_start")
    allowed = accounting.QUALITY_CRITERIA + accounting.DIRECT_CONTRACT_CRITERIA
    unknown = sorted(set(data["quality_criteria"]) - set(allowed))
    if unknown:
        raise DomainError(422, f"Unknown quality criteria {', '.join(unknown)}; allowed: {', '.join(allowed)}")
    ref_key = accounting.instrument_ref_key(data["instrument_ref"])
    if not ref_key:
        raise DomainError(422, "instrument_ref is empty")
    claimed = db.query(ContractualInstrument.id).filter(
        ContractualInstrument.organization_id == principal.organization_id,
        ContractualInstrument.instrument_type == data["instrument_type"],
        ContractualInstrument.ref_key == ref_key,
        ContractualInstrument.status != "RETIRED").first()
    if claimed:
        raise DomainError(409, f"{data['instrument_ref']} is already entered ({claimed[0]}); an instrument is claimed once")
    inst = ContractualInstrument(organization_id=principal.organization_id, status="DRAFT", created_by=principal.sub,
                                 ref_key=ref_key, **data)
    db.add(inst)
    try:
        db.flush()
    except IntegrityError:  # entered concurrently: the partial unique index keeps the claim single
        db.rollback()
        raise DomainError(409, f"{data['instrument_ref']} is already entered; an instrument is claimed once")
    audit(db, principal, "contractual_instrument.create", "contractual_instrument", inst.id, data)
    db.commit()
    return inst


def approve_contractual_instrument(db, principal, inst_id):
    _need(principal, "review")
    inst = _get(db, ContractualInstrument, principal, inst_id)
    _open_period(db, principal, inst.period_id)
    _assert_independent_reviewer(db, principal, inst.created_by, noun="instrument")
    n = db.execute(update(ContractualInstrument).where(ContractualInstrument.id == inst.id,
                                                       ContractualInstrument.status == "DRAFT")
                   .values(status="APPROVED", approved_by=principal.sub, approved_at=_now())).rowcount
    if n != 1:
        db.rollback()
        raise DomainError(409, "Only DRAFT instruments can be approved")
    audit(db, principal, "contractual_instrument.approve", "contractual_instrument", inst.id)
    db.commit()
    db.refresh(inst)
    return inst


def void_contractual_instrument(db, principal, inst_id, reason):
    """Withdraw an instrument entered wrongly: RETIRED and kept for audit; the next calculation no longer uses it."""
    _need(principal, "admin")
    if not (reason or "").strip():
        raise DomainError(422, "A void needs a reason")
    inst = _get(db, ContractualInstrument, principal, inst_id)
    _open_period(db, principal, inst.period_id)
    previous = inst.status
    n = db.execute(update(ContractualInstrument).where(ContractualInstrument.id == inst.id,
                                                       ContractualInstrument.status != "RETIRED")
                   .values(status="RETIRED")).rowcount
    if n != 1:
        db.rollback()
        raise DomainError(409, "The instrument is already void")
    audit(db, principal, "contractual_instrument.void", "contractual_instrument", inst.id,
          {"reason": reason, "previous_status": previous})
    db.commit()
    db.refresh(inst)
    return inst


def _approved_instruments(db, principal, period):
    return db.query(ContractualInstrument).filter(ContractualInstrument.organization_id == principal.organization_id,
                                                  ContractualInstrument.period_id == period.id,
                                                  ContractualInstrument.status == "APPROVED") \
        .order_by(ContractualInstrument.applies_from, ContractualInstrument.id).all()


def _accounting_instrument(i):
    return accounting.Instrument(
        i.id, i.facility_id, i.instrument_type, i.instrument_ref, i.generation_market, Decimal(i.mwh),
        Decimal(i.emission_rate_kg_per_kwh), i.applies_from, i.applies_to,
        criteria=tuple(sorted(k for k, v in (i.quality_criteria or {}).items() if str(v).strip())),
        uncertainty_pct=_dec(i.uncertainty_pct))


# --- emission factors ------------------------------------------------------------------

def visible_factors(db, principal):
    return db.query(EmissionFactor).filter(
        or_(EmissionFactor.organization_id == principal.organization_id, EmissionFactor.organization_id.is_(None)))


# --- activity records -------------------------------------------------------------------

def _open_period(db, principal, period_id, exclusive=False):
    """The period, held open until this transaction ends: writers share it, locking it waits for all of them.

    Take this before the audit chain lock, never after, so two transactions cannot wait for each other.
    """
    _get(db, ReportingPeriod, principal, period_id)
    period = db.query(ReportingPeriod).filter(ReportingPeriod.id == period_id).populate_existing() \
        .with_for_update(read=not exclusive).one()
    if period.status != "OPEN":
        raise DomainError(409, "Reporting period is locked; restate it to make changes")
    return period


def _check_factor_ref(db, principal, factor_id, activity_type):
    if factor_id is None:
        return
    f = visible_factors(db, principal).filter(EmissionFactor.id == factor_id).first()
    if f is None or f.activity_type != activity_type:
        raise DomainError(422, "Selected factor not found for this activity type")


def _normalized(data):
    try:
        return accounting.normalize(Decimal(str(data["quantity"])), data["unit"], data["activity_type"])
    except accounting.UnitError as e:
        raise DomainError(422, str(e))


def _same_days(db, principal, rec_id, data, supersedes_id):
    """Live records for the same facility and activity on at least one of the same days. Callers hold _serialize."""
    q = db.query(ActivityRecord).filter(
        ActivityRecord.organization_id == principal.organization_id,
        ActivityRecord.facility_id == data["facility_id"],
        ActivityRecord.activity_type == data["activity_type"],
        ActivityRecord.status.notin_(("REJECTED", "SUPERSEDED")),
        ActivityRecord.activity_start <= data["activity_end"],
        ActivityRecord.activity_end >= data["activity_start"],
    )
    if rec_id:
        q = q.filter(ActivityRecord.id != rec_id)
    if supersedes_id:
        q = q.filter(ActivityRecord.id != supersedes_id)
    return q


def _overlap(db, principal, rec_id, data, supersedes_id):
    """A live record for the same facility, activity and meter on the same days."""
    q = _same_days(db, principal, rec_id, data, supersedes_id)
    if data["activity_type"] == "refrigerant":
        # The register's equipment charge is per facility and gas, so each gas has one balance per period: meters do
        # not separate refrigerant records, and two different gases never clash.
        gas = _refrigerant_key(data.get("refrigerant"))
        return next((r for r in q.order_by(ActivityRecord.id) if _refrigerant_key(r.refrigerant) == gas), None)
    return q.filter((ActivityRecord.meter_ref == data.get("meter_ref")) if data.get("meter_ref")
                    else ActivityRecord.meter_ref.is_(None)).first()


# Supplies whose meters can stand one behind the other: a bill for the main meter already contains every meter behind it.
METERED_SUPPLY = ("electricity", "natural_gas", "purchased_steam", "purchased_heat")


def _other_meter(db, principal, data, rec_id=None, supersedes_id=None, ignoring=()):
    """A record of ANOTHER meter for the same supply and days, unless a person stated that this meter is a connection of
    its own (`separate_supply`). The ledger cannot see how meters are wired, so it asks instead of adding them up."""
    if data["activity_type"] not in METERED_SUPPLY or data.get("separate_supply") or (
            data["activity_type"] == "electricity" and data.get("generator_ref")) or not Decimal(str(data["quantity"])):
        return None  # own generation is never bought, and nothing cannot be counted twice
    ref = data.get("meter_ref")
    q = _same_days(db, principal, rec_id, data, supersedes_id).filter(
        ActivityRecord.meter_ref.isnot(None) if ref is None else func.coalesce(ActivityRecord.meter_ref, "") != ref, ActivityRecord.quantity != 0)
    if data["activity_type"] == "electricity":
        q = q.filter(ActivityRecord.generator_ref.is_(None))
    return q.filter(ActivityRecord.id.notin_(list(ignoring))).order_by(ActivityRecord.id).first()


def _wired_behind(db, principal, data, rec_id=None, supersedes_id=None):
    """A person's statement of a separate connection does not count against the approved wiring of the meters."""
    if data["activity_type"] not in METERED_SUPPLY or not data.get("meter_ref") or not Decimal(str(data["quantity"])):
        return None
    from .meter_registry import wired_behind  # it uses this module
    others = {r for r, in _same_days(db, principal, rec_id, data, supersedes_id).filter(
        ActivityRecord.meter_ref.isnot(None), ActivityRecord.meter_ref != data["meter_ref"], ActivityRecord.quantity != 0).with_entities(ActivityRecord.meter_ref)}
    return next((w for r in sorted(others) if (w := wired_behind(db, principal, data["facility_id"], data["activity_type"], data["meter_ref"], r, data["activity_end"]))), None)


def _unexplained_meters(acts):
    """Approved records of several meters for one supply and the same days, where the later one has no statement. They were
    entered before the ledger asked; the report waits until a person has looked."""
    groups = defaultdict(list)
    for a in sorted(acts, key=lambda a: (a.created_at, a.id)):
        if a.activity_type in METERED_SUPPLY and a.quantity and not (a.activity_type == "electricity" and a.generator_ref):
            groups[a.facility_id, a.activity_type].append(a)
    out = []
    for (facility, kind), rows in groups.items():
        for i, later in enumerate(rows):
            before = next((b for b in rows[:i] if (b.meter_ref or "") != (later.meter_ref or "") and b.activity_start <= later.activity_end
                           and b.activity_end >= later.activity_start), None)
            if before and not later.separate_supply:
                out.append({"code": "METERS_NOT_EXPLAINED", "activity_id": later.id, "facility_id": facility, "activity_type": kind, "blocking": True,
                            "detail": f"Meter {later.meter_ref or 'not named'} and meter {before.meter_ref or 'not named'} (record {before.id}) cover the same "
                                      "days. If one stands behind the other, its use is counted twice. Replace the record: either with the statement that "
                                      "the meter is a separate connection, or with quantity 0 and the reading kept as a comparison"})
    return out


def _overlap_message(clash, data) -> str:
    if data["activity_type"] == "refrigerant":
        return (f"Overlaps existing record {clash.id} for the same facility and gas (possible double counting): one "
                "mass balance per gas and period. Supersede it or cover another period.")
    return (f"Overlaps existing record {clash.id} for the same facility, activity and meter (possible double "
            "counting). Use a different meter reference or supersede it.")


# Inventory terms entered on the record; the equipment-charge terms come from the dated register.
MASS_BALANCE_KEYS = ("stored_start_kg", "stored_end_kg", "purchased_kg", "returned_or_sold_kg")
CHARGE_KEYS = ("equipment_charge_start_kg", "equipment_charge_end_kg")


def _dec(v) -> Optional[Decimal]:
    return None if v is None else Decimal(str(v))


def _scope1_fields(data):
    """Validate heating value, refrigerant and generator fields; JSON parts are stored with decimal strings."""
    at = data["activity_type"]
    hv = data.get("heating_value")
    if hv is not None:
        if at != "natural_gas":
            raise DomainError(422, "A heating value applies to natural gas only")
        try:
            gcv = accounting.heating_value_mj_per_m3(hv["gcv"], hv["gcv_unit"])
        except accounting.UnitError as e:
            raise DomainError(422, str(e))
        data["heating_value"] = _jsonable({**hv, "gcv_mj_per_m3": gcv})
    if data.get("volume_correction") is not None and at != "natural_gas":
        raise DomainError(422, "A volume correction applies to natural gas only")
    if at == "electricity" and data.get("generator_ref"):
        raise DomainError(422, "Generator output is a memo item (captive_generation_output), never Scope 2 electricity")
    if at != "refrigerant" and (data.get("refrigerant") or data.get("mass_balance")):
        raise DomainError(422, "Refrigerant and mass balance apply to refrigerant records only")
    return data


def _refrigerant_fields(db, principal, data):
    """Refrigerant quantity = the mass balance, with the equipment charge taken from the facility's register."""
    if data["activity_type"] != "refrigerant":
        return data
    name, mb = data.get("refrigerant"), data.get("mass_balance")
    if not name or gwp.refrigerant_composition(name) is None:
        known = ", ".join(sorted(set(gwp.BLENDS) | set(gwp.ALIASES)))
        raise DomainError(422, f"Unknown refrigerant '{name}'. Known: {known}")
    if mb is None:
        raise DomainError(422, "A refrigerant record needs its mass balance (stored start/end, purchased, "
                               "returned or sold kg)")
    terms = {k: Decimal(str(mb.get(k) or 0)) for k in MASS_BALANCE_KEYS}
    start_kg, end_kg, recharged, used = _register_charges(_load_register(db, principal), data["facility_id"], name,
                                                          data["activity_start"], data["activity_end"])
    balance = accounting.MassBalance(**terms, equipment_charge_start_kg=start_kg, equipment_charge_end_kg=end_kg)
    net = balance.net_kg()
    if net < 0:  # rejected, never clamped to zero
        raise DomainError(422, f"DATA_INCONSISTENT: mass balance {balance.formula()} = {net} kg is negative. Check stock "
                               "counts, purchase and return records and the equipment register.")
    stored = {**terms, "equipment_charge_start_kg": start_kg, "equipment_charge_end_kg": end_kg,
              "recharged_kg": recharged, "register_event_ids": used}
    return {**data, "quantity": net, "unit": "kg", "mass_balance": _jsonable(stored)}


def _own_supply_clash(db, principal, data, rec_id=None):
    """Bought electricity never shares a meter with a generator, solar system or battery on the same days."""
    if data["activity_type"] == "electricity":
        others = accounting.OWN_SUPPLY_TYPES
    elif data["activity_type"] in accounting.OWN_SUPPLY_TYPES:
        others = ("electricity",)
    else:
        return None
    if not data.get("meter_ref"):
        return None
    q = db.query(ActivityRecord).filter(
        ActivityRecord.organization_id == principal.organization_id, ActivityRecord.facility_id == data["facility_id"],
        ActivityRecord.activity_type.in_(others), ActivityRecord.meter_ref == data["meter_ref"],
        ActivityRecord.status.notin_(("REJECTED", "SUPERSEDED")),
        ActivityRecord.activity_start <= data["activity_end"], ActivityRecord.activity_end >= data["activity_start"])
    return (q.filter(ActivityRecord.id != rec_id) if rec_id else q).first()


def refuse_double_counting(db, principal, data, rec_id=None, supersedes_id=None):
    clash = _overlap(db, principal, rec_id, data, supersedes_id)
    if clash:
        raise DomainError(409, _overlap_message(clash, data))
    other = _other_meter(db, principal, data, rec_id, supersedes_id)
    if other:
        raise DomainError(409, f"Record {other.id} of meter {other.meter_ref or 'not named'} covers the same supply and days. A meter behind it would be "
                               "counted twice (possible double counting). Keep the bill in the ledger and use the other reading as a comparison. Only a "
                               "meter with its own connection to the supplier may be added, with the statement separate_supply.", "OTHER_METER_SAME_DAYS")
    behind = _wired_behind(db, principal, data, rec_id, supersedes_id)
    if behind:
        raise DomainError(409, f"The approved wiring says that meter {behind[0]} stands behind meter {behind[1]}. Its use is already in the other record (double "
                               "counting). The statement separate_supply does not change that; if the wiring is wrong, correct the setting of the meter first.",
                          "METER_BEHIND_OTHER")
    own = _own_supply_clash(db, principal, data, rec_id)
    if own:
        raise DomainError(409, f"Meter {data['meter_ref']} already carries {own.activity_type} record {own.id}: electricity "
                               "from an own generator, solar system or battery is never also bought (double counting)")


def _same_request(db, principal, data):
    """The record a repeated request created; the key cannot be used for a different entry."""
    key = data.get("idempotency_key")
    if not key:
        return None
    rec = db.query(ActivityRecord).filter(ActivityRecord.organization_id == principal.organization_id,
                                          ActivityRecord.idempotency_key == key).first()
    if rec is None:
        return None
    same = all(getattr(rec, k) == data.get(k) for k in ("facility_id", "period_id", "activity_type", "activity_start",
                                                        "activity_end", "meter_ref"))
    if data["activity_type"] != "refrigerant":  # its quantity is calculated from the mass balance
        same = same and Decimal(rec.quantity_raw) == Decimal(str(data["quantity"])) and rec.unit_raw == data["unit"]
    if not same:
        raise DomainError(409, f"This idempotency key was used for a different entry ({rec.id})")
    return rec


def _check_source_document(db, principal, document_id):
    if document_id is None:
        return
    source = db.query(ESGDocument.id).filter(
        ESGDocument.id == document_id,
        visible_document_filter(principal.organization_id),
    ).first()
    if source is None:
        raise DomainError(404, "Source document not found")


def create_activity(db, principal, data):
    """Create a DRAFT activity record. Overlapping records for the same facility, activity and meter
    are rejected (prevents double counting); identical idempotency keys return the original."""
    _need(principal, "write")
    existing = _same_request(db, principal, data)
    if existing:
        return existing, False
    period = _open_period(db, principal, data["period_id"])
    _serialize(db, principal)
    existing = _same_request(db, principal, data)  # the first request may have finished while this one waited
    if existing:
        return existing, False
    _get(db, Facility, principal, data["facility_id"])
    _check_source_document(db, principal, data.get("source_document_id"))
    if data["activity_type"] not in accounting.ACTIVITY_TYPES and data["activity_type"] not in accounting.MEMO_ACTIVITY_TYPES:
        raise DomainError(422, "Unknown activity type")
    data = _refrigerant_fields(db, principal, _scope1_fields(dict(data)))
    _check_generator(db, principal, data)
    if data["activity_end"] < data["activity_start"]:
        raise DomainError(422, "activity_end must not be before activity_start")
    if data["activity_start"] < period.start_date or data["activity_end"] > period.end_date:
        raise DomainError(422, "Activity dates must fall inside the reporting period")
    for key in ("factor_id", "market_factor_id"):
        _check_factor_ref(db, principal, data.get(key), data["activity_type"])
    supersedes_id = data.get("supersedes_id")
    if supersedes_id:
        old = _get(db, ActivityRecord, principal, supersedes_id)
        if old.status != "APPROVED":
            raise DomainError(422, "Only an APPROVED record can be superseded")
        if (old.facility_id, old.period_id, old.activity_type) != (data["facility_id"], data["period_id"], data["activity_type"]):
            raise DomainError(422, "A correction keeps the facility, period and activity type of the record it replaces")
    refuse_double_counting(db, principal, data, None, supersedes_id)

    quantity = _normalized(data)
    rec = ActivityRecord(
        organization_id=principal.organization_id, quantity_raw=Decimal(str(data["quantity"])), unit_raw=data["unit"],
        quantity=quantity, unit=accounting.canonical_unit(data["activity_type"]), status="DRAFT",
        created_by=principal.sub,
        **{k: v for k, v in data.items() if k not in ("quantity", "unit")},
    )
    db.add(rec)
    db.flush()
    audit(db, principal, "activity.create", "activity_record", rec.id, data)
    db.commit()
    return rec, True


def update_activity(db, principal, rec_id, data):
    _need(principal, "write")
    rec = _get(db, ActivityRecord, principal, rec_id)
    period = _open_period(db, principal, rec.period_id)
    _serialize(db, principal)
    rec = _fresh(db, rec)  # it may have been submitted or approved while this request waited
    if rec.status not in ("DRAFT", "REJECTED"):
        raise DomainError(409, f"{rec.status} records cannot be edited; create a superseding record instead")
    before = row_dict(rec)
    merged = {**{k: before[k] for k in ("facility_id", "activity_type", "activity_start", "activity_end", "meter_ref",
                                        "refrigerant", "generator_ref", "separate_supply")},
              "quantity": before["quantity_raw"], "unit": before["unit_raw"], **data}
    if merged["activity_end"] < merged["activity_start"]:
        raise DomainError(422, "activity_end must not be before activity_start")
    if merged["activity_start"] < period.start_date or merged["activity_end"] > period.end_date:
        raise DomainError(422, "Activity dates must fall inside the reporting period")
    refuse_double_counting(db, principal, merged, rec.id, rec.supersedes_id)
    for key in ("factor_id", "market_factor_id"):
        if key in data:
            _check_factor_ref(db, principal, data[key], merged["activity_type"])
    rec.quantity = _normalized(merged)
    rec.quantity_raw, rec.unit_raw = Decimal(str(merged["quantity"])), merged["unit"]
    for k, v in data.items():
        if k not in ("quantity", "unit"):
            setattr(rec, k, v)
    rec.status = "DRAFT"
    audit(db, principal, "activity.update", "activity_record", rec.id,
          {"before": {k: before[k] for k in data if k in before} | {"quantity_raw": before["quantity_raw"], "unit_raw": before["unit_raw"]},
           "after": data})
    db.commit()
    return rec


def _transition(db, principal, rec, from_status, values, action, data=None):
    """Conditional status change: concurrent callers cannot both succeed (second gets 409)."""
    model = type(rec)
    n = db.execute(update(model).where(model.id == rec.id, model.status == from_status).values(**values)).rowcount
    if n != 1:
        db.rollback()
        raise DomainError(409, f"Record is no longer {from_status}")
    audit(db, principal, action, model.__tablename__.removeprefix("esg_"), rec.id, data)


def _counted_keys(rec):
    return {k: getattr(rec, k) for k in ("facility_id", "activity_type", "activity_start", "activity_end", "meter_ref", "refrigerant",
                                         "generator_ref", "separate_supply", "quantity")}


def submit_activity(db, principal, rec_id):
    _need(principal, "write")
    rec = _get(db, ActivityRecord, principal, rec_id)
    _open_period(db, principal, rec.period_id)
    _serialize(db, principal)
    rec = _fresh(db, rec)
    if rec.status not in ("DRAFT", "REJECTED"):
        raise DomainError(409, f"Cannot submit a {rec.status} record")
    # A rejected record does not block others, so the same meter and days may have been entered again since.
    refuse_double_counting(db, principal, _counted_keys(rec), rec.id, rec.supersedes_id)
    _transition(db, principal, rec, rec.status, {"status": "SUBMITTED", "submitted_at": _now()}, "activity.submit")
    db.commit()
    db.refresh(rec)
    return rec


def review_activity(db, principal, rec_id, approve: bool, comment: Optional[str]):
    _need(principal, "review")
    rec = _get(db, ActivityRecord, principal, rec_id)
    _open_period(db, principal, rec.period_id)
    _assert_independent_reviewer(db, principal, rec.created_by, noun="record")
    if not approve and not (comment or "").strip():
        raise DomainError(422, "A rejection needs a comment")
    _serialize(db, principal)  # also for a rejection: every writer takes this lock before a row, or two of them wait for each other
    if approve:  # the rule for several meters is younger than some submitted records, and two approvals may meet
        rec = _fresh(db, rec)
        other = rec.status == "SUBMITTED" and _other_meter(db, principal, _counted_keys(rec), rec.id, rec.supersedes_id)
        if other and other.status == "APPROVED":
            raise DomainError(409, f"Record {other.id} of meter {other.meter_ref or 'not named'} is approved for the same supply and days, and this "
                                   "record does not state that its meter is a separate connection (possible double counting)", "OTHER_METER_SAME_DAYS")
    _transition(db, principal, rec, "SUBMITTED",
                {"status": "APPROVED" if approve else "REJECTED", "reviewed_by": principal.sub,
                 "reviewed_at": _now(), "review_comment": comment},
                "activity.approve" if approve else "activity.reject", {"comment": comment})
    if approve and rec.supersedes_id:
        n = db.execute(update(ActivityRecord).where(ActivityRecord.id == rec.supersedes_id,
                                                    ActivityRecord.status == "APPROVED").values(status="SUPERSEDED")).rowcount
        if n != 1:  # another correction of the same record was approved first
            db.rollback()
            raise DomainError(409, f"Record {rec.supersedes_id} was already replaced; approving this one would count it twice")
        audit(db, principal, "activity.superseded", "activity_record", rec.supersedes_id, {"by": rec.id})
    db.commit()
    db.refresh(rec)
    return rec


def period_coverage(db, principal, period_id):
    """Which months have data, per facility and activity type. A month without a record is reported as missing,
    never as zero. Only series the organization has recorded at that facility are listed: nothing is assumed."""
    _need(principal, "read")
    period = _get(db, ReportingPeriod, principal, period_id)
    rows = db.query(ActivityRecord.facility_id, ActivityRecord.activity_type, ActivityRecord.period_id,
                    ActivityRecord.status, ActivityRecord.activity_start, ActivityRecord.activity_end).filter(
        ActivityRecord.organization_id == principal.organization_id, ActivityRecord.status != "SUPERSEDED").distinct().all()
    months, day = [], period.start_date
    while day <= period.end_date:
        end = min((day.replace(day=1) + dt.timedelta(days=32)).replace(day=1) - dt.timedelta(days=1),
                  period.end_date)
        months.append((day, end))
        day = end + dt.timedelta(days=1)
    days = {}  # (facility, type) -> {"approved" | "pending" | "rejected": set of days}
    states = {"APPROVED": "approved", "REJECTED": "rejected"}
    for r in rows:
        held = days.setdefault((r.facility_id, r.activity_type), {"approved": set(), "pending": set(), "rejected": set()})
        if r.period_id == period.id:
            held[states.get(r.status, "pending")].update(
                r.activity_start + dt.timedelta(days=i) for i in range((r.activity_end - r.activity_start).days + 1))
    today, series = dt.date.today(), []
    for (facility_id, activity_type), held in sorted(days.items()):
        cells = []
        for start, end in months:
            need = {start + dt.timedelta(days=i) for i in range((end - start).days + 1)}
            if need <= held["approved"] and not need & held["pending"]:
                status = "approved"
            elif need & held["pending"]:
                status = "pending"
            elif need & held["approved"]:
                status = "partial"
            elif need & held["rejected"]:
                status = "rejected"
            else:
                status = "missing" if start <= today else "not_due"
            cells.append({"month": start.strftime("%Y-%m"), "status": status})
        series.append({"facility_id": facility_id, "activity_type": activity_type, "months": cells})
    return {"period_id": period.id, "series": series,
            "missing": sum(c["status"] in ("missing", "partial", "rejected") for s in series for c in s["months"])}


# --- calculation, locking, snapshots ----------------------------------------------------------

def _calc_inputs(db, principal, period):
    acts = db.query(ActivityRecord).filter(ActivityRecord.organization_id == principal.organization_id,
                                           ActivityRecord.period_id == period.id,
                                           ActivityRecord.status == "APPROVED").order_by(ActivityRecord.id).all()
    facs = db.query(Facility).filter(Facility.organization_id == principal.organization_id).order_by(Facility.id).all()
    # RETIRED ones are read too: they are never used, and they stop the version they replaced from coming back.
    factors = visible_factors(db, principal).filter(EmissionFactor.status.in_(("APPROVED", "RETIRED"))) \
        .order_by(EmissionFactor.id).all()
    return acts, facs, factors


def _approved_metric_ids(db, principal, period):
    return [m.id for m in db.query(MetricObservation.id).filter(
        MetricObservation.organization_id == principal.organization_id, MetricObservation.period_id == period.id,
        MetricObservation.status == "APPROVED").order_by(MetricObservation.id)]


def _excluded_scope3_records(db, principal, period):
    return db.query(Scope3Record).filter(
        Scope3Record.organization_id == principal.organization_id, Scope3Record.period_id == period.id,
        Scope3Record.status == "EXCLUDED").order_by(Scope3Record.category, Scope3Record.id).all()


def _approved_scope3_records(db, principal, period):
    return db.query(Scope3Record).filter(
        Scope3Record.organization_id == principal.organization_id,
        Scope3Record.period_id == period.id,
        Scope3Record.status == "APPROVED",
    ).order_by(Scope3Record.category, Scope3Record.id).all()


def _current_input_hash(db, principal, period) -> str:
    """Hash of everything the calculation and its report depend on, read from the database now."""
    return _input_hash(period, *_calc_inputs(db, principal, period), _approved_metric_ids(db, principal, period),
                       _load_register(db, principal), _approved_certificates(db, principal),
                       _approved_instruments(db, principal, period),
                       [r.id for r in _approved_scope3_records(db, principal, period)],
                       _ownership_spans(db, principal),
                       [[r.id, r.review_comment] for r in _excluded_scope3_records(db, principal, period)],
                       base_year_service.state(db, principal))


def _input_hash(period, acts, facs, factors, metric_ids=(), register=(), certificates=(), instruments=(),
                scope3_ids=(), ownership=(), scope3_exclusions=(), base_year=None) -> str:
    payload = {
        "methodology": accounting.METHODOLOGY_VERSION,
        "boundary": period.boundary_method,
        "gwp_basis": period.gwp_basis,
        "activities": [[a.id, a.facility_id, a.activity_type, a.quantity, a.unit, a.activity_start, a.activity_end,
                        a.factor_id, a.market_factor_id, a.meter_ref, a.data_quality, a.uncertainty_pct,
                        a.generator_ref, a.heating_value, a.volume_correction, a.refrigerant, a.mass_balance]
                       for a in acts],
        "facilities": [[f.id, f.country, f.grid_region, f.operational_control, f.financial_control, f.equity_share_pct,
                        f.joint_financial_share_pct] for f in facs],
        "factors": [[f.id, f.version, f.kgco2e_per_unit, f.status, getattr(f, "source_file_sha256", None)] for f in factors],
        "metrics": list(metric_ids),  # approved E/S/G observations are immutable, so ids identify them
        "scope3_records": list(scope3_ids),
        "scope3_exclusions": list(scope3_exclusions),
        "base_year": base_year,  # policy version and changes: the report states them
        # Dated ownership decides which records count and at what share.
        "facility_ownership": [[o.facility_id, o.effective_from, o.effective_to, o.operational_control,
                                o.financial_control, o.equity_share_pct, o.joint_financial_share_pct] for o in ownership],
        # A voided or new register event changes refrigerant equipment charges, so it invalidates a run.
        "equipment_register": [[e.id, e.equipment_id, e.event_type, e.event_date, e.refrigerant, e.charge_kg]
                               for e, _ in register],
        "gas_certificates": [[c.id, c.facility_id, c.gcv_mj_per_m3, c.ncv_to_gcv, c.valid_from, c.valid_to]
                             for c in certificates],
        "contractual_instruments": [[i.id, i.facility_id, i.instrument_type, i.instrument_ref, i.generation_market,
                                     i.mwh, i.emission_rate_kg_per_kwh, i.applies_from, i.applies_to,
                                     i.quality_criteria, i.uncertainty_pct] for i in instruments],
    }
    return hashlib.sha256(canonical_json(payload).encode()).hexdigest()


def _accounting_activity(a):
    hv, mb = a.heating_value, a.mass_balance
    return accounting.Activity(
        a.id, a.facility_id, a.activity_type, Decimal(a.quantity), a.unit, a.activity_start, a.activity_end,
        a.factor_id, a.market_factor_id, meter_ref=a.meter_ref, data_quality=a.data_quality,
        uncertainty_pct=_dec(a.uncertainty_pct), generator_ref=a.generator_ref,
        heating_value=accounting.HeatingValue(
            Decimal(hv["gcv_mj_per_m3"]), Decimal(hv["ncv_to_gcv"]), hv["reference_conditions"], hv["source"],
            bool(hv.get("is_default")), _dec(hv.get("uncertainty_pct"))) if hv else None,
        volume_correction=_dec(a.volume_correction) or Decimal(1), refrigerant=a.refrigerant,
        mass_balance=accounting.MassBalance(
            **{k: Decimal(str(mb.get(k) or 0)) for k in MASS_BALANCE_KEYS + CHARGE_KEYS},
            recharged_kg=_dec(mb.get("recharged_kg")), register_event_ids=tuple(mb.get("register_event_ids") or ()))
        if mb else None)


def _with_register(a, rec, register, exceptions):
    """Refrigerant equipment charge as the register gives it now. A record approved against another register state
    is blocked (REFRIGERANT_REGISTER_CHANGED) until it is corrected, so what a reviewer approved is what is used."""
    if rec.activity_type != "refrigerant" or a.mass_balance is None or not rec.refrigerant:
        return a
    start_kg, end_kg, recharged, used = _register_charges(register, rec.facility_id, rec.refrigerant,
                                                          rec.activity_start, rec.activity_end)
    mb = a.mass_balance
    if (start_kg, end_kg) != (mb.equipment_charge_start_kg, mb.equipment_charge_end_kg):
        exceptions.append({"code": "REFRIGERANT_REGISTER_CHANGED", "activity_id": rec.id, "facility_id": rec.facility_id,
                           "activity_type": "refrigerant", "blocking": True,
                           "detail": f"Register now gives {start_kg} → {end_kg} kg {rec.refrigerant}; the record was "
                                     f"approved with {mb.equipment_charge_start_kg} → {mb.equipment_charge_end_kg} kg. "
                                     "Correct (supersede) the record."})
    return replace(a, mass_balance=replace(mb, equipment_charge_start_kg=start_kg, equipment_charge_end_kg=end_kg,
                                           recharged_kg=recharged, register_event_ids=tuple(used)))


def _accounting_factor(f):
    return accounting.Factor(
        f.id, f.version, f.family, f.activity_type, f.unit, Decimal(f.kgco2e_per_unit), f.region, f.gwp_basis,
        f.method, f.valid_from, f.valid_to, kind=f.factor_kind,
        gases=tuple(accounting.GasComponent(g["gas"], Decimal(g["kg_per_unit"]), _dec(g.get("uncertainty_pct")))
                    for g in (f.gas_components or [])),
        uncertainty_pct=_dec(f.uncertainty_pct), retired=f.status == "RETIRED",
        correlations=tuple((c["family"], Decimal(c["r"])) for c in f.correlations or []))


def _factor_exceptions(factors, used_ids, facs, is_demo):
    """Factors that must not reach a real report: test and synthetic values, and a Bangladesh grid value without the
    document it comes from."""
    if is_demo:
        return []
    out = []
    countries = {f.grid_region: f.country for f in facs}
    for f in factors:
        if f.status != "APPROVED":
            continue
        if f.provenance_class in ("TEST", "SYNTHETIC"):
            out.append({"code": f"{f.provenance_class}_FACTOR_NOT_ALLOWED", "factor_id": f.id, "blocking": True,
                        "detail": f"Factor '{f.family}' v{f.version} has provenance '{f.provenance_class}' and cannot be "
                                  "used outside a demonstration workspace."})
        bangladesh = f.region.upper().startswith("BD") or countries.get(f.region) == "BD"
        missing = [name for name, value in (("the document's SHA-256", f.source_file_sha256), ("page", f.source_page_number),
                                            ("URL", f.source_url)) if not value]
        if (f.id in used_ids and bangladesh and f.activity_type == "electricity"
                and f.factor_kind in ("grid_average", "residual_mix") and missing):
            out.append({"code": "FACTOR_EVIDENCE_MISSING", "factor_id": f.id, "blocking": True,
                        "detail": f"Bangladesh grid factor '{f.family}' v{f.version} lacks {', '.join(missing)}. A report "
                                  "needs the published document it was taken from"})
    return out


def _compute(db, principal, period, factor_rows=None):
    """Everything a calculation run stores, from the approved data as it is now. Writes nothing.
    `factor_rows` replaces the factor list, to see what a change of factors would do."""
    acts, facs, factors = _calc_inputs(db, principal, period)
    if factor_rows is not None:
        factors = factor_rows
    register = _load_register(db, principal)
    certificates = _approved_certificates(db, principal)
    instruments = _approved_instruments(db, principal, period)
    # Refrigerant records entered before methodology 1.2 hold opening/closing terms, not the 1.2 balance: block them.
    legacy = {a.id for a in acts if a.activity_type == "refrigerant" and a.mass_balance
              and not all(k in a.mass_balance for k in MASS_BALANCE_KEYS)}
    exceptions = [{"code": "MASS_BALANCE_LEGACY_FORMAT", "activity_id": a.id, "facility_id": a.facility_id,
                   "activity_type": a.activity_type, "blocking": True,
                   "detail": "Recorded before methodology 1.2 (opening/closing terms): supersede it with "
                             "stored start/end, purchased and returned/sold kg"} for a in acts if a.id in legacy]
    exceptions += _unexplained_meters(acts)
    ownership = _ownership_spans(db, principal)
    calc_facilities = _accounting_facilities(facs)
    calc_acts = [_with_certificate(_with_register(_accounting_activity(a), a, register, exceptions), a, certificates)
                 for a in acts if a.id not in legacy]
    calc_factors = [_accounting_factor(f) for f in factors]
    calc_instruments = [_accounting_instrument(i) for i in instruments]
    result = accounting.calculate(calc_acts, calc_facilities, calc_factors, period.boundary_method,
                                  gwp_basis=period.gwp_basis, instruments=calc_instruments, ownership=ownership)

    records, left_out = _approved_scope3_records(db, principal, period), _excluded_scope3_records(db, principal, period)
    waiting = dict(db.query(Scope3Record.category, func.count()).filter(
        Scope3Record.organization_id == principal.organization_id, Scope3Record.period_id == period.id,
        Scope3Record.status.in_(("DRAFT", "SUBMITTED"))).group_by(Scope3Record.category).all())
    chain = scope3.calculate([_scope3_calc(r, period) for r in records], calc_acts, calc_facilities, calc_factors,
                             period.boundary_method, result.gwp_basis, ownership, pending=waiting,
                             excluded=Counter(r.category for r in left_out))
    balance = energy.balance(calc_acts, calc_facilities, period.boundary_method, period.start_date, period.end_date,
                             ownership, tuple(calc_instruments))

    org = db.get(ESGOrganization, principal.organization_id)
    used = {l.factor_id for l in result.lines} | {l["factor_id"] for l in chain["lines"]}
    exceptions += _factor_exceptions(factors, used, facs, bool(org.is_demo))
    exceptions += [{"code": i["code"], "activity_id": None, "facility_id": i["facility_id"], "blocking": True,
                    "activity_type": i["activity_type"], "detail": i["detail"]} for i in balance["issues"] if i["blocking"]]
    exceptions = result.exceptions + chain["exceptions"] + exceptions
    return {
        "result": result, "scope3": chain, "energy": balance, "exceptions": exceptions,
        "blocking": any(e["blocking"] for e in exceptions),
        "combined": scope3.combined_uncertainty(result, chain),
        "input_sha256": _input_hash(period, acts, facs, factors, _approved_metric_ids(db, principal, period), register,
                                    certificates, instruments, [r.id for r in records], ownership,
                                    [[r.id, r.review_comment] for r in left_out], base_year_service.state(db, principal)),
    }


def calculate_period(db, principal, period_id):
    _need(principal, "write")
    period = _open_period(db, principal, period_id)
    c = _compute(db, principal, period)
    result = c["result"]
    run = CalculationRun(
        organization_id=principal.organization_id, period_id=period.id, period_revision=period.revision,
        methodology_version=result.methodology_version, boundary_method=result.boundary_method,
        input_sha256=c["input_sha256"], scope1_kg=result.scope1_kg,
        scope2_location_kg=result.scope2_location_kg, scope2_market_kg=result.scope2_market_kg,
        blocking=c["blocking"], exceptions=_jsonable(c["exceptions"]), excluded=result.excluded,
        memo=_jsonable(result.memo), by_facility=_jsonable(result.by_facility), created_by=principal.sub,
        gwp_basis=result.gwp_basis, uncertainty=_jsonable(result.uncertainty), scope3_kg=c["scope3"]["total_kg"],
        scope3=_jsonable(c["scope3"]), energy=_jsonable(c["energy"]), combined_uncertainty=_jsonable(c["combined"]),
        base_year=_jsonable(base_year_service.assessment(db, principal)),
    )
    db.add(run)
    db.flush()
    if result.lines:
        db.execute(insert(CalculationLine), [{**line.__dict__, "details": _jsonable(line.details), "run_id": run.id,
                                              "organization_id": principal.organization_id} for line in result.lines])
    audit(db, principal, "calculation.run", "calculation_run", run.id,
          {"period_id": period.id, "blocking": run.blocking, "input_sha256": run.input_sha256})
    db.commit()
    return run


def lock_period(db, principal, period_id, run_id):
    """Lock with an up-to-date, exception-free run prepared by someone else; writes the snapshot."""
    _need(principal, "lock")
    period = _open_period(db, principal, period_id, exclusive=True)
    # Ownership, factors and other inputs without a period: their writers need this lock before they can commit.
    audit_chain.lock(db, principal.organization_id)
    run = _get(db, CalculationRun, principal, run_id)
    if run.period_id != period.id or run.period_revision != period.revision:
        raise DomainError(409, "Calculation run does not belong to the current period revision")
    pending = db.query(ActivityRecord).filter(ActivityRecord.organization_id == principal.organization_id,
                                              ActivityRecord.period_id == period.id,
                                              ActivityRecord.status.in_(("DRAFT", "SUBMITTED"))).count()
    pending += db.query(MetricObservation).filter(MetricObservation.organization_id == principal.organization_id,
                                                  MetricObservation.period_id == period.id,
                                                  MetricObservation.status.in_(("DRAFT", "SUBMITTED"))).count()
    if pending:
        raise DomainError(409, f"{pending} activity record(s) or metric observation(s) are still DRAFT or SUBMITTED")
    pending3 = db.query(Scope3Record).filter(Scope3Record.organization_id == principal.organization_id,
                                             Scope3Record.period_id == period.id,
                                             Scope3Record.status.in_(("DRAFT", "SUBMITTED"))).count()
    if pending3:
        raise DomainError(409, f"{pending3} Scope 3 record(s) are still DRAFT or SUBMITTED: approve, reject or "
                               "exclude each with a reason before locking")
    if run.blocking:
        raise DomainError(409, "Calculation has blocking data-quality exceptions")
    if _current_input_hash(db, principal, period) != run.input_sha256:
        raise DomainError(409, "Data, ownership or factors changed since this calculation; recalculate before locking")
    _assert_independent_reviewer(db, principal, run.created_by, noun="calculation")

    n = db.execute(update(ReportingPeriod).where(ReportingPeriod.id == period.id, ReportingPeriod.status == "OPEN",
                                                 ReportingPeriod.revision == period.revision)
                   .values(status="LOCKED")).rowcount
    if n != 1:
        db.rollback()
        raise DomainError(409, "Period was locked or restated concurrently")
    content = canonical_json(_report_content(db, principal, period, run))
    snap = ReportSnapshot(organization_id=principal.organization_id, period_id=period.id, revision=period.revision,
                          calculation_run_id=run.id, content=content,
                          content_sha256=hashlib.sha256(content.encode()).hexdigest(),
                          prepared_by=run.created_by, approved_by=principal.sub)
    db.add(snap)
    db.flush()
    audit(db, principal, "period.lock", "reporting_period", period.id,
          {"snapshot_id": snap.id, "revision": period.revision, "content_sha256": snap.content_sha256})
    db.commit()
    return snap


def restate_period(db, principal, period_id, reason):
    """One person can never reopen a locked period: see create_restatement_request / review_restatement_request."""
    _get(db, ReportingPeriod, principal, period_id)
    raise DomainError(409, "A locked period is reopened by two people: submit a restatement request, "
                           "then an independent reviewer approves it")


def create_restatement_request(db, principal, period_id, reason: str, trigger_category: str = "ERROR_CORRECTION"):
    """Open a dual-control restatement request for a LOCKED reporting period."""
    if not (principal.can("admin") or principal.can("lock")):
        raise DomainError(403, f"Role '{principal.role}' lacks 'admin' or 'lock' permission to request restatement")
    clean_reason = (reason or "").strip()
    if not clean_reason:
        raise DomainError(422, "A restatement request needs a non-empty reason")
    if trigger_category not in RESTATEMENT_TRIGGERS:
        raise DomainError(422, f"trigger_category must be one of: {', '.join(RESTATEMENT_TRIGGERS)}")
    period = _get(db, ReportingPeriod, principal, period_id)
    _serialize(db, principal)
    period = _fresh(db, period)
    if period.status != "LOCKED":
        raise DomainError(409, "Only a LOCKED reporting period can be requested for restatement")
    existing = db.query(PeriodRestatementRequest).filter(
        PeriodRestatementRequest.organization_id == principal.organization_id,
        PeriodRestatementRequest.period_id == period.id,
        PeriodRestatementRequest.from_revision == period.revision,
        PeriodRestatementRequest.status == "PENDING",
    ).first()
    if existing is not None:
        raise DomainError(409, f"A pending restatement request ({existing.id}) already exists for revision {period.revision}")
    snap = db.query(ReportSnapshot).filter(
        ReportSnapshot.organization_id == principal.organization_id,
        ReportSnapshot.period_id == period.id,
        ReportSnapshot.revision == period.revision,
    ).first()
    req = PeriodRestatementRequest(
        organization_id=principal.organization_id,
        period_id=period.id,
        from_revision=period.revision,
        prior_snapshot_sha256=snap.content_sha256 if snap else None,
        trigger_category=trigger_category,
        reason=clean_reason,
        status="PENDING",
        requested_by=principal.sub,
    )
    db.add(req)
    db.flush()
    audit(db, principal, "period.restate_request", "period_restatement_request", req.id, {
        "period_id": period.id,
        "from_revision": period.revision,
        "trigger_category": trigger_category,
        "reason": clean_reason,
        "prior_snapshot_sha256": req.prior_snapshot_sha256,
    })
    db.commit()
    db.refresh(req)
    return req


def review_restatement_request(db, principal, request_id: str, approve: bool, comment: Optional[str] = None):
    """Independently approve or reject a pending period restatement request."""
    _need(principal, "review")
    req = _get(db, PeriodRestatementRequest, principal, request_id)
    _assert_independent_reviewer(db, principal, req.requested_by, noun="restatement request")
    if req.status != "PENDING":
        raise DomainError(409, f"Restatement request is already {req.status}")
    clean_comment = (comment or "").strip() or None
    if not approve:
        if not clean_comment:
            raise DomainError(422, "Rejecting a restatement request requires a review comment")
        n = db.execute(
            update(PeriodRestatementRequest)
            .where(PeriodRestatementRequest.id == req.id, PeriodRestatementRequest.status == "PENDING")
            .values(status="REJECTED", reviewed_by=principal.sub, reviewed_at=_now(), review_comment=clean_comment)
        ).rowcount
        if n != 1:
            db.rollback()
            raise DomainError(409, "Restatement request was already reviewed concurrently")
        audit(db, principal, "period.restate_rejected", "period_restatement_request", req.id, {
            "period_id": req.period_id,
            "from_revision": req.from_revision,
            "comment": clean_comment,
        })
        db.commit()
        db.refresh(req)
        return req

    next_rev = req.from_revision + 1
    p_updated = db.execute(
        update(ReportingPeriod)
        .where(
            ReportingPeriod.id == req.period_id,
            ReportingPeriod.organization_id == principal.organization_id,
            ReportingPeriod.status == "LOCKED",
            ReportingPeriod.revision == req.from_revision,
        )
        .values(status="OPEN", revision=next_rev)
    ).rowcount
    if p_updated != 1:
        db.rollback()
        raise DomainError(409, f"Period is no longer LOCKED at revision {req.from_revision}")

    r_updated = db.execute(
        update(PeriodRestatementRequest)
        .where(PeriodRestatementRequest.id == req.id, PeriodRestatementRequest.status == "PENDING")
        .values(
            status="APPROVED",
            to_revision=next_rev,
            reviewed_by=principal.sub,
            reviewed_at=_now(),
            review_comment=clean_comment,
        )
    ).rowcount
    if r_updated != 1:
        db.rollback()
        raise DomainError(409, "Restatement request was already reviewed concurrently")

    audit(db, principal, "period.restate_approved", "reporting_period", req.period_id, {
        "request_id": req.id,
        "from_revision": req.from_revision,
        "to_revision": next_rev,
        "trigger_category": req.trigger_category,
        "reason": req.reason,
        "prior_snapshot_sha256": req.prior_snapshot_sha256,
        "comment": clean_comment,
    })
    db.commit()
    db.refresh(req)
    return req


def _metric_delta(old_val, new_val):
    old_d = _dec(old_val)
    new_d = _dec(new_val)
    if old_d is None and new_d is None:
        return {"from": None, "to": None, "delta": None, "delta_pct": None}
    if old_d is None or new_d is None:
        return {
            "from": format(old_d, "f") if old_d is not None else None,
            "to": format(new_d, "f") if new_d is not None else None,
            "delta": None,
            "delta_pct": None,
        }
    diff = (new_d - old_d).quantize(Decimal("0.001"), rounding=ROUND_HALF_UP)
    pct = None
    if old_d != 0:
        pct = ((diff / old_d) * Decimal(100)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return {
        "from": format(old_d, "f"),
        "to": format(new_d, "f"),
        "delta": format(diff, "f"),
        "delta_pct": format(pct, "f") if pct is not None else None,
    }


def verify_audit_trail(db, principal):
    """Chain check plus, for each locked report, its digest and the chain head recorded when it was locked."""
    chain = audit_chain.verify_chain(db, AuditEvent, principal.organization_id)
    hashes = dict(db.query(AuditEvent.chain_seq, AuditEvent.event_hash)
                  .filter(AuditEvent.organization_id == principal.organization_id))
    reports = []
    for s in db.query(ReportSnapshot).filter(ReportSnapshot.organization_id == principal.organization_id) \
            .order_by(ReportSnapshot.created_at):
        content = json.loads(s.content)
        head = content.get("audit_chain_head")
        again = replay.replay(content)
        reports.append({
            "snapshot_id": s.id, "period_id": s.period_id, "revision": s.revision,
            "methodology_version": again["methodology_version"],
            "figures_reproduced": again["reproduced"],  # from the report's own lines, by its own methodology
            "figures_checked": len(again["checks"]),
            "figures_that_differ": [c for c in again["checks"] if not c["match"]],
            "content_matches_digest": hashlib.sha256(s.content.encode()).hexdigest() == s.content_sha256,
            # None: locked before the chain existed
            "chain_head_matches": None if head is None else hashes.get(head["sequence"]) == head["event_hash"]})
    return {"valid": chain["valid"] and all(r["content_matches_digest"] and r["chain_head_matches"] is not False
                                            and r["figures_reproduced"] is not False for r in reports),
            "chain": chain, "locked_reports": reports,
            "limitation": "Detects changes made through the application's database role. A database owner who drops the "
                          "triggers and recomputes the chain is detectable only against a chain head kept elsewhere."}


def compare_period_revisions(db, principal, period_id: str, from_revision: Optional[int] = None,
                             to_revision: Optional[int] = None) -> dict:
    """Compare two immutable locked ReportSnapshot revisions for a reporting period."""
    _need(principal, "read")
    period = _get(db, ReportingPeriod, principal, period_id)
    snaps = db.query(ReportSnapshot).filter(
        ReportSnapshot.organization_id == principal.organization_id,
        ReportSnapshot.period_id == period.id,
    ).order_by(ReportSnapshot.revision).all()
    available = [s.revision for s in snaps]
    if len(snaps) < 2:
        return {
            "period_id": period.id,
            "period_name": period.name,
            "comparable": False,
            "available_revisions": available,
            "message": "At least two locked snapshots are required to compare revisions.",
        }

    by_rev = {s.revision: s for s in snaps}
    s_from = by_rev.get(from_revision) if from_revision is not None else snaps[-2]
    s_to = by_rev.get(to_revision) if to_revision is not None else snaps[-1]
    if s_from is None or s_to is None:
        raise DomainError(404, f"Requested revision not found; available revisions: {available}")
    if s_from.revision == s_to.revision:
        raise DomainError(422, "Select two distinct snapshot revisions to compare")

    c_from = json.loads(s_from.content)
    c_to = json.loads(s_to.content)
    t_from = c_from.get("totals_tco2e") or {}
    t_to = c_to.get("totals_tco2e") or {}

    def _s12(totals):
        s1 = _dec(totals.get("scope1"))
        s2 = _dec(totals.get("scope2_location_based"))
        if s1 is None and s2 is None:
            return None
        return (s1 or Decimal(0)) + (s2 or Decimal(0))

    e_from = (c_from.get("energy_consumption") or {}).get("total_energy_mwh")
    e_to = (c_to.get("energy_consumption") or {}).get("total_energy_mwh")

    lo, hi = sorted((s_from.revision, s_to.revision))
    reqs = db.query(PeriodRestatementRequest).filter(
        PeriodRestatementRequest.organization_id == principal.organization_id,
        PeriodRestatementRequest.period_id == period.id,
        PeriodRestatementRequest.from_revision >= lo,
        PeriodRestatementRequest.from_revision < hi,
    ).order_by(PeriodRestatementRequest.from_revision, PeriodRestatementRequest.requested_at).all()

    return {
        "period_id": period.id,
        "period_name": period.name,
        "comparable": True,
        "available_revisions": available,
        "from_snapshot": {
            "id": s_from.id,
            "revision": s_from.revision,
            "content_sha256": s_from.content_sha256,
            "prepared_by": s_from.prepared_by,
            "approved_by": s_from.approved_by,
            "created_at": s_from.created_at.isoformat() if s_from.created_at else None,
        },
        "to_snapshot": {
            "id": s_to.id,
            "revision": s_to.revision,
            "content_sha256": s_to.content_sha256,
            "prepared_by": s_to.prepared_by,
            "approved_by": s_to.approved_by,
            "created_at": s_to.created_at.isoformat() if s_to.created_at else None,
        },
        "deltas": {
            "scope1_tco2e": _metric_delta(t_from.get("scope1"), t_to.get("scope1")),
            "scope2_location_tco2e": _metric_delta(t_from.get("scope2_location_based"), t_to.get("scope2_location_based")),
            "scope2_market_tco2e": _metric_delta(t_from.get("scope2_market_based"), t_to.get("scope2_market_based")),
            "scope3_tco2e": _metric_delta(t_from.get("scope3"), t_to.get("scope3")),
            "total_scope1_2_location_tco2e": _metric_delta(_s12(t_from), _s12(t_to)),
            "energy_total_mwh": _metric_delta(e_from, e_to),
        },
        "restatement_trail": [
            {
                "id": r.id,
                "from_revision": r.from_revision,
                "to_revision": r.to_revision,
                "trigger_category": r.trigger_category,
                "reason": r.reason,
                "status": r.status,
                "requested_by": r.requested_by,
                "reviewed_by": r.reviewed_by,
                "review_comment": r.review_comment,
            }
            for r in reqs
        ],
    }


def _t(kg):
    return None if kg is None else accounting.to_tonnes(Decimal(kg))


MARKET_HIERARCHY_TEXT = ("GHG Protocol Scope 2 Guidance (2015), market-based method: (1) contractual instruments that "
                         "meet the Scope 2 Quality Criteria; (2) a supplier-specific emission rate; (3) a residual mix; "
                         "(4) otherwise the grid-average emission rate, disclosed.")


def _market_disclosure(db, principal, period, lines, facilities):
    """What the market-based total rests on, by hierarchy level, and the statement the Scope 2 Guidance asks for when
    the grid average stands in for a residual mix."""
    kwh = {level: Decimal(0) for level in accounting.ELECTRICITY_MARKET_LEVELS}
    steam = {"supplier_specific": Decimal(0), "location_rate": Decimal(0)}  # GJ of purchased steam
    applied, regions = {}, set()
    for line in lines:
        level = (line.details or {}).get("market_level") if line.method == "market" else None
        if level is None:
            continue
        bucket = kwh if line.unit == "kWh" else steam
        bucket[level] = bucket.get(level, Decimal(0)) + Decimal(line.quantity)
        if line.unit != "kWh":
            continue
        if level == "contractual_instrument":
            iid = line.details["instrument_id"]
            applied[iid] = applied.get(iid, Decimal(0)) + Decimal(line.quantity)
        elif level == "grid_average":
            regions.add(facilities[line.facility_id].grid_region if line.facility_id in facilities else "unknown")
    total, fallback = sum(kwh.values(), Decimal(0)), kwh["grid_average"]
    share = (fallback / total * 100).quantize(accounting.PCT_PRECISION, rounding=ROUND_HALF_UP) if total else None
    fields = ("id", "facility_id", "instrument_type", "instrument_ref", "registry", "generation_market",
              "generation_technology", "generation_start", "generation_end", "mwh", "emission_rate_kg_per_kwh",
              "applies_from", "applies_to", "quality_criteria", "approved_by")
    return {
        "hierarchy": MARKET_HIERARCHY_TEXT,
        "kwh_by_level": kwh,
        "grid_average_fallback_kwh": fallback,
        "grid_average_fallback_share_pct": share,
        "steam_gj_by_level": steam,
        "statement": " ".join(s for s in (
            f"{format(fallback.normalize(), 'f')} kWh ({share} % of the electricity in the market-based total) use the "
            "grid-average emission rate: no qualifying contractual instrument, supplier-specific rate or residual mix "
            f"applies (no residual mix is available for {', '.join(sorted(regions))}). For this electricity the "
            "market-based and location-based results are equal, and the grid average may include renewable attributes "
            "that others have claimed." if fallback else "",
            f"{format(steam['location_rate'].normalize(), 'f')} GJ of purchased steam use the location-based rate: no "
            "supplier-specific rate was selected." if steam["location_rate"] else "") if s) or None,
        "instruments": [{**{k: getattr(i, k) for k in fields}, "kwh_applied": applied.get(i.id, Decimal(0)),
                         "kwh_not_applied": Decimal(i.mwh) * 1000 - applied.get(i.id, Decimal(0))}
                        for i in _approved_instruments(db, principal, period)],
    }


def _report_content(db, principal, period, run):
    org = db.get(ESGOrganization, principal.organization_id)
    lines = db.query(CalculationLine).filter(CalculationLine.run_id == run.id).order_by(CalculationLine.id).all()
    factor_ids = sorted({l.factor_id for l in lines if l.factor_id})  # refrigerant lines have no factor row
    factors = db.query(EmissionFactor).filter(EmissionFactor.id.in_(factor_ids)).order_by(EmissionFactor.id).all() if factor_ids else []
    facilities = {f.id: f for f in db.query(Facility).filter(Facility.organization_id == principal.organization_id)}
    market = _market_disclosure(db, principal, period, lines, facilities)
    ownership = _ownership_spans(db, principal)
    value_chain = run.scope3 or {}
    excluded3 = _excluded_scope3_records(db, principal, period)
    factor_ids3 = sorted({l["factor_id"] for l in value_chain["lines"] if l["factor_id"]} - set(factor_ids))
    if factor_ids3:
        factors += db.query(EmissionFactor).filter(EmissionFactor.id.in_(factor_ids3)).order_by(EmissionFactor.id).all()
    included = value_chain["status"] == "INCLUDED"
    is_demo = bool(org.is_demo)
    base_disclaimers = list(DISCLAIMERS)
    if included:
        base_disclaimers[1] = ("Scope 3 covers only the approved records and the derived category 3 lines listed in scope3. "
                               "A category marked NOT_RECORDED is not known, which is not zero.")
    base_disclaimers.append("Uncertainty is a 95 % interval from the approved data and factors. It does not cover missing "
                            "activities or a wrong choice of method, and an unknown input makes it UNKNOWN.")
    if excluded3:
        base_disclaimers.append(f"{len(excluded3)} Scope 3 record(s) were left out by an independent reviewer; "
                                "scope3_exclusions gives each reason.")
    disclaimers = [*base_disclaimers, DEMO_EXPORT_NOTICE] if is_demo else base_disclaimers
    report = {
        "schema": REPORT_SCHEMA,
        # [COMMENTED OUT FOR PERSONAL REFERENCE — added is_demo metadata for demo export labeling]
        # "organization": {"id": org.id, "name": org.name},
        "organization": {"id": org.id, "name": org.name, "is_demo": is_demo},
        "period": {"id": period.id, "name": period.name, "start_date": period.start_date, "end_date": period.end_date,
                   "boundary_method": period.boundary_method, "revision": period.revision},
        "methodology_version": run.methodology_version,
        "gwp_basis": run.gwp_basis,
        "calculation_run_id": run.id,
        "input_sha256": run.input_sha256,
        "prepared_by": run.created_by,
        "approved_by": principal.sub,
        "totals_tco2e": {
            "scope1": _t(run.scope1_kg),
            "scope2_location_based": _t(run.scope2_location_kg),
            "scope2_market_based": _t(run.scope2_market_kg),
            "scope2_market_based_status": ("MISSING_INPUTS" if run.scope2_market_kg is None else
                                           "GRID_AVERAGE_FALLBACK" if market["grid_average_fallback_kwh"] else
                                           "LOCATION_RATE_FALLBACK" if market["steam_gj_by_level"]["location_rate"]
                                           else "COMPLETE"),
            "scope3": _t(run.scope3_kg),
            "scope3_status": value_chain["status"],
        },
        "scope3_by_category": {c["category"]: _t(c["emissions_kg"]) for c in value_chain["categories"]
                               if c["emissions_kg"] is not None},
        "scope3": value_chain,
        "scope3_exclusions": [{"record_id": r.id, "category": r.category, "description": r.activity_description,
                               "unreviewed_estimate_tco2e": _t(r.emissions_kg), "reason": r.review_comment,
                               "prepared_by": r.created_by, "excluded_by": r.reviewed_by} for r in excluded3],
        "facility_ownership": [{**o.__dict__} for o in ownership],
        # State of the audit trail when this report was locked; compare it with /audit-events/verify.
        "audit_chain_head": audit_chain.chain_head(db, AuditEvent, principal.organization_id),
        "scope3_uncertainty_pct": (value_chain["uncertainty"] or {}).get("uncertainty_pct"),
        "combined_uncertainty_scope123": run.combined_uncertainty,
        "energy_consumption": run.energy,
        "base_year": run.base_year,
        "scope2_market_based_disclosure": market,
        "by_facility": [{"facility_id": fid, "facility_name": facilities[fid].name if fid in facilities else None,
                         **{k.replace("_kg", "_tco2e"): _t(v) for k, v in vals.items()}} for fid, vals in sorted(run.by_facility.items())],
        "lines": [{k: getattr(l, k) for k in ("activity_id", "facility_id", "scope", "method", "quantity", "unit",
                                              "inclusion_share", "factor_id", "factor_version", "factor_value",
                                              "factor_ref", "emissions_kg", "formula", "data_quality",
                                              "uncertainty_pct", "details")} for l in lines],
        "uncertainty": run.uncertainty,
        "factors_used": [{k: getattr(f, k) for k in ("id", "family", "version", "activity_type", "unit",
                                                     "kgco2e_per_unit", "region", "gwp_basis", "method", "factor_kind",
                                                     "source_publisher", "source_document", "source_url",
                                                     "source_table_ref", "source_year", "source_version",
                                                     "source_file_sha256", "source_page_number", "methodology",
                                                     "provenance_class", "valid_from", "valid_to", "is_custom",
                                                     "approved_by", "gas_components", "uncertainty_pct",
                                                     "uncertainty_source", "correlations")}
                         for f in factors],
        "esg_metrics": [{"metric_key": m.metric_key, "facility_id": m.facility_id, "dimensions": m.dimensions,
                         "value": m.value, "unit": m.unit, "observation_id": m.id, "approved_by": m.reviewed_by}
                        for m in db.query(MetricObservation).filter(
                            MetricObservation.organization_id == principal.organization_id,
                            MetricObservation.period_id == period.id, MetricObservation.status == "APPROVED")
                        .order_by(MetricObservation.metric_key, MetricObservation.id)],
        "exceptions": run.exceptions,
        "excluded": run.excluded,
        "memo_items": run.memo,
        # [COMMENTED OUT FOR PERSONAL REFERENCE — preserves disclaimers[0] while tagging demo exports]
        # "disclaimers": DISCLAIMERS,
        "disclaimers": disclaimers,
    }
    if is_demo:
        report["demo_notice"] = DEMO_EXPORT_NOTICE
    return report


class SafeCsvWriter:
    """csv.writer that neutralises spreadsheet formula injection: text cells starting with
    = + - @ (or tab/CR) are prefixed with an apostrophe so spreadsheets treat them as text."""

    def __init__(self, out):
        self._w = csv.writer(out, lineterminator="\n")

    def writerow(self, row):
        self._w.writerow([f"'{v}" if isinstance(v, str) and v[:1] in ("=", "+", "-", "@", "\t", "\r") else v
                          for v in row])


def export_snapshot(snap: ReportSnapshot, fmt: str) -> str:
    if fmt == "json":
        return snap.content
    if fmt != "csv":
        raise DomainError(422, "format must be json or csv")
    c = json.loads(snap.content)
    out = io.StringIO()
    w = SafeCsvWriter(out)
    if c.get("demo_notice"):
        w.writerow(["demo_notice", c["demo_notice"]])
    w.writerow(["organization", c["organization"]["name"]])
    w.writerow(["period", c["period"]["name"], c["period"]["start_date"], c["period"]["end_date"]])
    w.writerow(["boundary_method", c["period"]["boundary_method"], "revision", c["period"]["revision"]])
    w.writerow(["methodology_version", c["methodology_version"], "snapshot_sha256", snap.content_sha256])
    w.writerow(["prepared_by", c["prepared_by"], "approved_by", c["approved_by"]])
    for k, v in c["totals_tco2e"].items():
        w.writerow(["total_tco2e", k, "" if v is None else v])
    statement = (c.get("scope2_market_based_disclosure") or {}).get("statement")
    if statement:  # snapshots locked before report schema 2 have no market-based disclosure
        w.writerow(["scope2_market_based_disclosure", statement])
    for x in c.get("scope3_exclusions") or []:
        w.writerow(["scope3_exclusion", x["category"], x["description"], x["reason"], x["excluded_by"]])
    w.writerow([])
    cols = ["activity_id", "facility_id", "scope", "method", "quantity", "unit", "inclusion_share", "factor_id",
            "factor_version", "factor_value", "factor_ref", "emissions_kg", "formula", "data_quality", "uncertainty_pct"]
    w.writerow(cols)
    for line in c["lines"]:  # snapshots locked before methodology 1.1 lack the newer columns
        w.writerow(["" if line.get(k) is None else line[k] for k in cols])
    w.writerow([])
    for d in c["disclaimers"]:
        w.writerow(["disclaimer", d])
    return out.getvalue()


from . import base_year_service  # noqa: E402  (it uses the helpers above)
