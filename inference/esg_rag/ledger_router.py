"""
HTTP layer for the ESG ledger (mounted under /api/esg). Thin: validation via Pydantic, rules in ledger.py.
Decimals are serialised as strings so no precision is lost to JSON floats.
"""
import datetime as dt
from decimal import Decimal
from typing import Annotated, Dict, List, Literal, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import PlainTextResponse, Response
from pydantic import BaseModel, ConfigDict, Field, condecimal
from sqlalchemy import case, or_
from sqlalchemy.orm import Session

from . import audit_chain, base_year, base_year_service, factor_service, ledger, scope3
from .auth import Principal, require
from .capabilities import MODEL, withdrawn
from .database import get_db
from .ratelimit import limited
from .ledger import DomainError
from .ledger_models import (
    ActivityRecord, AuditEvent, BaseYearChange, BaseYearPolicy, BaseYearRestatement, CalculationLine, CalculationRun, Equipment, Facility,
    FacilityOwnership, LegalEntity, PeriodRestatementRequest, ReportingPeriod, ReportSnapshot, Scope3Record,
)

router = APIRouter(tags=["ESG Ledger"])

Boundary = Literal["operational_control", "financial_control", "equity_share"]
NonNeg = condecimal(ge=0, max_digits=28, decimal_places=10)
Pct = condecimal(ge=0, le=1000, max_digits=12, decimal_places=6)  # 95 % half-width, % of the value
Decision = Literal["approve", "reject"]
Grade = Literal["metered", "billed", "estimated", "default"]


class LegalEntityIn(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    country: str = Field(..., pattern=r"^[A-Z]{2}$")
    registration_number: Optional[str] = Field(None, max_length=100)


class FacilityIn(BaseModel):
    legal_entity_id: str
    name: str = Field(..., min_length=1, max_length=200)
    country: str = Field(..., pattern=r"^[A-Z]{2}$")
    grid_region: str = Field(..., min_length=1, max_length=50)
    address: Optional[str] = Field(None, max_length=1000)
    time_zone: Optional[str] = Field(None, max_length=40)  # IANA name, for example Asia/Dhaka
    operational_control: bool = True
    financial_control: bool = True
    equity_share_pct: condecimal(ge=0, le=100, max_digits=7, decimal_places=4) = Decimal(100)
    # Joint financial control: the share consolidated under the financial control approach. Empty = not joint.
    joint_financial_share_pct: Optional[condecimal(gt=0, lt=100, max_digits=7, decimal_places=4)] = None


class EquipmentIn(BaseModel):
    facility_id: str
    # Unique per facility: 'G1' at two factories is two generators.
    equipment_ref: str = Field(..., min_length=1, max_length=100, pattern=r"^[A-Za-z0-9._/-]+$")
    kind: Literal["generator", "refrigeration"]
    description: Optional[str] = Field(None, max_length=500)
    fuel: Optional[Literal["diesel", "natural_gas", "furnace_oil", "petrol", "lpg"]] = None
    rated_kw: Optional[condecimal(gt=0, max_digits=12, decimal_places=3)] = None


class PeriodIn(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    start_date: dt.date
    end_date: dt.date
    boundary_method: Boundary
    # AR6 by default (IFRS S2: latest IPCC assessment); AR5 stays selectable.
    gwp_basis: Literal["AR5", "AR6"] = "AR6"


class GasComponentIn(BaseModel):
    gas: Literal["CO2", "CO2_biogenic", "CH4_fossil", "CH4_non_fossil", "N2O"]
    kg_per_unit: NonNeg
    uncertainty_pct: Optional[Pct] = None


class CorrelationIn(BaseModel):
    family: str = Field(..., min_length=1, max_length=120)  # the other factor family
    r: condecimal(ge=0, le=1, max_digits=5, decimal_places=4)
    reason: str = Field(..., min_length=1, max_length=1000)


class FactorIn(BaseModel):
    family: str = Field(..., min_length=1, max_length=80, pattern=r"^[A-Za-z0-9._-]+$")
    activity_type: str
    unit: str
    # CO2e-only factor value, or computed by the service from gas_components with gwp_basis.
    kgco2e_per_unit: Optional[NonNeg] = None
    gas_components: Optional[List[GasComponentIn]] = Field(None, max_length=5)
    uncertainty_pct: Optional[Pct] = None
    region: str = Field(..., min_length=1, max_length=50)
    # AR6 by default: IFRS S2 requires the latest IPCC assessment. AR5/AR4 stay selectable for restatement.
    gwp_basis: Literal["AR4", "AR5", "AR6"] = "AR6"
    method: Literal["direct", "location", "market", "scope3"]
    factor_kind: Optional[Literal["grid_average", "grid_combined_margin", "supplier_specific", "residual_mix", "upstream_fuel",
                                  "upstream_energy", "td_loss", "scope3_activity"]] = None
    valid_from: dt.date
    valid_to: Optional[dt.date] = None
    source_publisher: str = Field(..., min_length=1, max_length=200)
    source_document: str = Field(..., min_length=1, max_length=300)
    source_url: Optional[str] = Field(None, max_length=500)
    source_table_ref: Optional[str] = Field(None, max_length=200)
    source_file_sha256: Optional[str] = Field(None, pattern=r"^[0-9a-fA-F]{64}$")
    source_page_number: Optional[int] = Field(None, ge=1)
    source_year: int = Field(..., ge=1990, le=2100)
    source_version: Optional[str] = Field(None, max_length=100)
    methodology: Optional[str] = Field(None, max_length=4000)  # how the source calculated it, and what it includes
    uncertainty_source: Optional[str] = Field(None, max_length=1000)
    correlations: Optional[List[CorrelationIn]] = Field(None, max_length=20)
    licence_note: Optional[str] = Field(None, max_length=2000)
    provenance_class: Optional[Literal["SYNTHETIC", "PUBLISHED", "DERIVED_FROM_PUBLISHED"]] = "PUBLISHED"


class HeatingValueIn(BaseModel):
    gcv: condecimal(gt=0, max_digits=18, decimal_places=8)
    gcv_unit: Literal["MJ/m3", "kcal/m3", "Btu/scf"] = "MJ/m3"
    ncv_to_gcv: condecimal(gt=0, le=1, max_digits=7, decimal_places=6)
    reference_conditions: str = Field(..., min_length=1, max_length=100)
    source: str = Field(..., min_length=1, max_length=300)
    is_default: bool = False
    uncertainty_pct: Optional[Pct] = None


class MassBalanceIn(BaseModel):
    # Gas in cylinders and the gas flows of the record's dates. The equipment-charge terms of the balance are not
    # entered here: they come from the facility's dated equipment register (POST /equipment/{id}/events).
    stored_start_kg: NonNeg
    stored_end_kg: NonNeg
    purchased_kg: NonNeg
    returned_or_sold_kg: NonNeg = Decimal(0)


class EquipmentEventIn(BaseModel):
    event_type: Literal["install", "retire", "recharge"]
    event_date: dt.date
    refrigerant: Optional[str] = Field(None, max_length=30)  # install / recharge
    charge_kg: Optional[condecimal(gt=0, max_digits=28, decimal_places=6)] = None  # install: full charge; recharge: added
    source_ref: Optional[str] = Field(None, max_length=200)
    evidence_snippet: Optional[str] = Field(None, max_length=2000)


class GasCertificateIn(BaseModel):
    facility_id: str
    distributor: str = Field(..., min_length=1, max_length=100)
    certificate_ref: str = Field(..., min_length=1, max_length=200)
    gcv: condecimal(gt=0, max_digits=18, decimal_places=8)
    gcv_unit: Literal["MJ/m3", "kcal/m3", "Btu/scf"] = "MJ/m3"
    ncv_to_gcv: condecimal(gt=0, le=1, max_digits=7, decimal_places=6)
    reference_conditions: str = Field(..., min_length=1, max_length=100)
    valid_from: dt.date
    valid_to: dt.date
    uncertainty_pct: Optional[Pct] = None
    source_document_id: Optional[str] = Field(None, min_length=1, max_length=36)
    evidence_snippet: Optional[str] = Field(None, max_length=2000)


Evidence = Annotated[str, Field(min_length=1, max_length=2000)]


class ContractualInstrumentIn(BaseModel):
    facility_id: str
    period_id: str
    instrument_type: Literal["energy_attribute_certificate", "power_purchase_agreement"]
    instrument_ref: str = Field(..., min_length=1, max_length=200)  # certificate serial range or contract reference
    registry: Optional[str] = Field(None, max_length=100)
    generation_market: str = Field(..., min_length=1, max_length=50)  # grid region of the generating plant
    generation_technology: Optional[str] = Field(None, max_length=50)
    generation_start: dt.date
    generation_end: dt.date
    mwh: condecimal(gt=0, max_digits=28, decimal_places=6)
    emission_rate_kg_per_kwh: condecimal(ge=0, max_digits=18, decimal_places=8)
    applies_from: dt.date
    applies_to: dt.date
    quality_criteria: Dict[str, Evidence]  # Scope 2 Quality Criterion → the evidence that it is met
    uncertainty_pct: Optional[Pct] = None
    source_document_id: Optional[str] = Field(None, min_length=1, max_length=36)
    evidence_snippet: Optional[str] = Field(None, max_length=2000)


class VoidIn(BaseModel):
    reason: str = Field(..., min_length=1, max_length=2000)


class ActivityIn(BaseModel):
    facility_id: str
    period_id: str
    activity_type: str
    quantity: NonNeg
    unit: str = Field(..., max_length=10)
    activity_start: dt.date
    activity_end: dt.date
    meter_ref: Optional[str] = Field(None, max_length=100)
    separate_supply: Optional[bool] = None  # statement: this meter has its own connection and does not stand behind another one
    source_type: Literal["manual", "document", "csv"] = "manual"
    source_document_id: Optional[str] = Field(None, min_length=1, max_length=36)
    source_ref: Optional[str] = Field(None, max_length=200)
    evidence_snippet: Optional[str] = Field(None, max_length=2000)
    factor_id: Optional[str] = None
    market_factor_id: Optional[str] = None
    notes: Optional[str] = Field(None, max_length=2000)
    supersedes_id: Optional[str] = None
    idempotency_key: Optional[str] = Field(None, max_length=100)
    data_quality: Optional[Grade] = None
    uncertainty_pct: Optional[Pct] = None
    generator_ref: Optional[str] = Field(None, max_length=100)  # a registered generator at this facility
    heating_value: Optional[HeatingValueIn] = None
    volume_correction: Optional[condecimal(gt=0, max_digits=18, decimal_places=10)] = None
    refrigerant: Optional[str] = Field(None, max_length=30)
    mass_balance: Optional[MassBalanceIn] = None


class ActivityPatch(BaseModel):
    quantity: Optional[NonNeg] = None
    unit: Optional[str] = Field(None, max_length=10)
    activity_start: Optional[dt.date] = None
    activity_end: Optional[dt.date] = None
    meter_ref: Optional[str] = Field(None, max_length=100)
    separate_supply: Optional[bool] = None
    source_ref: Optional[str] = Field(None, max_length=200)
    evidence_snippet: Optional[str] = Field(None, max_length=2000)
    factor_id: Optional[str] = None
    market_factor_id: Optional[str] = None
    notes: Optional[str] = Field(None, max_length=2000)
    data_quality: Optional[Grade] = None
    uncertainty_pct: Optional[Pct] = None


class ReviewIn(BaseModel):
    comment: Optional[str] = Field(None, max_length=2000)


class LockIn(BaseModel):
    calculation_run_id: str


class RestateIn(BaseModel):
    reason: str = Field(..., min_length=1, max_length=2000)


class RestatementRequestIn(BaseModel):
    reason: str = Field(..., min_length=1, max_length=2000)
    trigger_category: Literal[
        "ERROR_CORRECTION", "STRUCTURAL_CHANGE", "METHODOLOGY_UPDATE", "AUDITOR_FINDING"
    ] = "ERROR_CORRECTION"


def out(row) -> dict:
    d = ledger.row_dict(row)
    return {k: (format(v, "f") if isinstance(v, Decimal) else v) for k, v in d.items()}


def run(fn, *args, **kwargs):
    try:
        return fn(*args, **kwargs)
    except DomainError as e:
        code = getattr(e, "code", None)
        raise HTTPException(e.status, e.message, headers={"X-Error-Code": code} if code else None)


def _list(db, model, principal, limit, offset, *filters, order=None):
    q = db.query(model).filter(model.organization_id == principal.organization_id, *filters)
    total = q.count()
    order = order if isinstance(order, tuple) else (model.id if order is None else order,)
    rows = q.order_by(*order).limit(limit).offset(offset).all()
    return {"total": total, "items": [out(r) for r in rows]}


Limit = Query(50, ge=1, le=200)
Offset = Query(0, ge=0)


@router.get("/activity-types")
def activity_types(p: Principal = Depends(require("read", facility=True))):
    """Inventory and memo activity types with canonical and accepted input units."""
    from . import accounting
    accepted = lambda canon: sorted(u for u, (dim, _) in accounting.UNITS.items() if dim == accounting.UNITS[canon][0])
    return {
        "inventory": [{"activity_type": k, "scope": scope, "canonical_unit": unit,
                       "accepted_units": ["m3"] if k == "natural_gas" else accepted(unit)}
                      for k, (scope, unit) in accounting.ACTIVITY_TYPES.items()],
        "memo": [{"activity_type": k, "canonical_unit": unit, "accepted_units": accepted(unit)}
                 for k, unit in accounting.MEMO_ACTIVITY_TYPES.items()],
        # Kinds a factor may declare per (activity type, method); empty list = leave factor_kind empty.
        "factor_kinds": {f"{k}:{m}": [kind for kind in accounting.allowed_factor_kinds(k, m) if kind]
                         for k, (scope, _) in accounting.ACTIVITY_TYPES.items()
                         for m in (("direct",) if scope == "1" else ("location", "market"))},
        "methodology_version": accounting.METHODOLOGY_VERSION,
    }


# --- structure ---------------------------------------------------------------------------

@router.post("/legal-entities", status_code=201)
def create_legal_entity(body: LegalEntityIn, p: Principal = Depends(require("read")), db: Session = Depends(get_db)):
    return out(run(ledger.create_legal_entity, db, p, body.model_dump()))


@router.get("/legal-entities")
def list_legal_entities(limit: int = Limit, offset: int = Offset, p: Principal = Depends(require("read")),
                        db: Session = Depends(get_db)):
    return _list(db, LegalEntity, p, limit, offset)


@router.post("/facilities", status_code=201)
def create_facility(body: FacilityIn, p: Principal = Depends(require("read")), db: Session = Depends(get_db)):
    return out(run(ledger.create_facility, db, p, body.model_dump()))


@router.get("/facilities")
def list_facilities(limit: int = Limit, offset: int = Offset, p: Principal = Depends(require("read", facility=True)),
                    db: Session = Depends(get_db)):
    return _list(db, Facility, p, limit, offset)


@router.post("/equipment", status_code=201)
def create_equipment(body: EquipmentIn, p: Principal = Depends(require("read")), db: Session = Depends(get_db)):
    return out(run(ledger.create_equipment, db, p, body.model_dump()))


@router.get("/equipment")
def list_equipment(facility_id: Optional[str] = None, kind: Optional[str] = None, limit: int = Limit,
                   offset: int = Offset, p: Principal = Depends(require("read")), db: Session = Depends(get_db)):
    filters = [c for c in (Equipment.facility_id == facility_id if facility_id else None,
                           Equipment.kind == kind if kind else None) if c is not None]
    return _list(db, Equipment, p, limit, offset, *filters, order=Equipment.equipment_ref)


@router.post("/equipment/{equipment_id}/events", status_code=201)
def create_equipment_event(equipment_id: str, body: EquipmentEventIn, p: Principal = Depends(require("read")),
                           db: Session = Depends(get_db)):
    return out(run(ledger.create_equipment_event, db, p, equipment_id, body.model_dump()))


@router.get("/equipment/{equipment_id}/events")
def list_equipment_events(equipment_id: str, limit: int = Limit, offset: int = Offset,
                          p: Principal = Depends(require("read")), db: Session = Depends(get_db)):
    from .ledger_models import EquipmentEvent
    return _list(db, EquipmentEvent, p, limit, offset, EquipmentEvent.equipment_id == equipment_id,
                 order=EquipmentEvent.event_date)


@router.post("/equipment-events/{event_id}/void")
def void_equipment_event(event_id: str, body: VoidIn, p: Principal = Depends(require("read")),
                         db: Session = Depends(get_db)):
    return out(run(ledger.void_equipment_event, db, p, event_id, body.reason))


@router.post("/gas-certificates", status_code=201)
def create_gas_certificate(body: GasCertificateIn, p: Principal = Depends(require("read")), db: Session = Depends(get_db)):
    return out(run(ledger.create_gas_certificate, db, p, body.model_dump()))


@router.post("/gas-certificates/{cert_id}/approve")
def approve_gas_certificate(cert_id: str, p: Principal = Depends(require("read")), db: Session = Depends(get_db)):
    return out(run(ledger.approve_gas_certificate, db, p, cert_id))


@router.post("/gas-certificates/{cert_id}/void")
def void_gas_certificate(cert_id: str, body: VoidIn, p: Principal = Depends(require("read")),
                         db: Session = Depends(get_db)):
    return out(run(ledger.void_gas_certificate, db, p, cert_id, body.reason))


@router.get("/gas-certificates")
def list_gas_certificates(facility_id: Optional[str] = None, limit: int = Limit, offset: int = Offset,
                          p: Principal = Depends(require("read")), db: Session = Depends(get_db)):
    from .ledger_models import GasCertificate
    filters = [GasCertificate.facility_id == facility_id] if facility_id else []
    return _list(db, GasCertificate, p, limit, offset, *filters, order=GasCertificate.valid_from)


@router.post("/contractual-instruments", status_code=201)
def create_contractual_instrument(body: ContractualInstrumentIn, p: Principal = Depends(require("read")),
                                  db: Session = Depends(get_db)):
    return out(run(ledger.create_contractual_instrument, db, p, body.model_dump()))


@router.post("/contractual-instruments/{instrument_id}/approve")
def approve_contractual_instrument(instrument_id: str, p: Principal = Depends(require("read")),
                                   db: Session = Depends(get_db)):
    return out(run(ledger.approve_contractual_instrument, db, p, instrument_id))


@router.post("/contractual-instruments/{instrument_id}/void")
def void_contractual_instrument(instrument_id: str, body: VoidIn, p: Principal = Depends(require("read")),
                                db: Session = Depends(get_db)):
    return out(run(ledger.void_contractual_instrument, db, p, instrument_id, body.reason))


@router.get("/contractual-instruments")
def list_contractual_instruments(period_id: Optional[str] = None, facility_id: Optional[str] = None,
                                 limit: int = Limit, offset: int = Offset,
                                 p: Principal = Depends(require("read")), db: Session = Depends(get_db)):
    from .ledger_models import ContractualInstrument
    filters = ([ContractualInstrument.period_id == period_id] if period_id else []) + \
        ([ContractualInstrument.facility_id == facility_id] if facility_id else [])
    return _list(db, ContractualInstrument, p, limit, offset, *filters, order=ContractualInstrument.applies_from)


@router.post("/periods", status_code=201)
def create_period(body: PeriodIn, p: Principal = Depends(require("read")), db: Session = Depends(get_db)):
    return out(run(ledger.create_period, db, p, body.model_dump()))


@router.get("/periods")
def list_periods(limit: int = Limit, offset: int = Offset, p: Principal = Depends(require("read", facility=True)),
                 db: Session = Depends(get_db)):
    return _list(db, ReportingPeriod, p, limit, offset, order=ReportingPeriod.start_date.desc())


# --- factors -----------------------------------------------------------------------------

def _factor_out(r) -> dict:
    return {**out(r), "is_global": r.organization_id is None}


@router.post("/factors", status_code=201)
def create_factor(body: FactorIn, platform_wide: bool = False, p: Principal = Depends(require("read")),
                  db: Session = Depends(get_db)):
    return _factor_out(run(factor_service.create_factor, db, p, body.model_dump(), platform_wide))


@router.post("/factors/global", status_code=201)
def create_global_factor(body: FactorIn, p: Principal = Depends(require("read")), db: Session = Depends(get_db)):
    return _factor_out(run(factor_service.create_factor, db, p, body.model_dump(), True))


@router.post("/factors/{factor_id}/approve")
def approve_factor(factor_id: str, body: ReviewIn = ReviewIn(), p: Principal = Depends(require("read")),
                   db: Session = Depends(get_db)):
    return _factor_out(run(factor_service.approve_factor, db, p, factor_id, body.comment))


@router.post("/factors/{factor_id}/reject")
def reject_factor(factor_id: str, body: ReviewIn, p: Principal = Depends(require("read")), db: Session = Depends(get_db)):
    return _factor_out(run(factor_service.reject_factor, db, p, factor_id, body.comment))


@router.post("/factors/{factor_id}/retirement")
def request_factor_retirement(factor_id: str, body: RestateIn, p: Principal = Depends(require("read")),
                              db: Session = Depends(get_db)):
    return _factor_out(run(factor_service.request_retirement, db, p, factor_id, body.reason))


@router.post("/factors/{factor_id}/retirement/{decision}")
def decide_factor_retirement(factor_id: str, decision: Decision, body: ReviewIn = ReviewIn(),
                             p: Principal = Depends(require("read")), db: Session = Depends(get_db)):
    return _factor_out(run(factor_service.decide_retirement, db, p, factor_id, decision == "approve", body.comment))


@router.get("/factors/{factor_id}/where-used")
def factor_where_used(factor_id: str, p: Principal = Depends(require("read")), db: Session = Depends(get_db)):
    return run(factor_service.where_used, db, p, factor_id)


@router.get("/factors/{factor_id}/impact")
def factor_impact(factor_id: str, action: Literal["approve", "retire"], p: Principal = Depends(limited("calculate", "read")),
                  db: Session = Depends(get_db)):
    """What approving or retiring the factor would change in the open periods. Nothing is stored."""
    return run(factor_service.impact, db, p, factor_id, action)


@router.get("/factors/global")
def list_global_factors(status: Optional[str] = None, activity_type: Optional[str] = None, limit: int = Limit,
                        offset: int = Offset, p: Principal = Depends(require("read")), db: Session = Depends(get_db)):
    from .ledger_models import EmissionFactor
    q = db.query(EmissionFactor).filter(EmissionFactor.organization_id.is_(None))
    if status:
        q = q.filter(EmissionFactor.status == status)
    if activity_type:
        q = q.filter(EmissionFactor.activity_type == activity_type)
    total = q.count()
    rows = q.order_by(EmissionFactor.family, EmissionFactor.version).limit(limit).offset(offset).all()
    return {"total": total, "items": [_factor_out(r) for r in rows]}


@router.get("/factors")
def list_factors(status: Optional[str] = None, activity_type: Optional[str] = None,
                 scope: Optional[Literal["global", "tenant"]] = None,
                 limit: int = Limit, offset: int = Offset,
                 p: Principal = Depends(require("read")), db: Session = Depends(get_db)):
    from .ledger_models import EmissionFactor
    q = ledger.visible_factors(db, p)
    if scope == "global":
        q = q.filter(EmissionFactor.organization_id.is_(None))
    elif scope == "tenant":
        q = q.filter(EmissionFactor.organization_id == p.organization_id)
    if status:
        q = q.filter(EmissionFactor.status == status)
    if activity_type:
        q = q.filter(EmissionFactor.activity_type == activity_type)
    total = q.count()
    rows = q.order_by(EmissionFactor.family, EmissionFactor.version).limit(limit).offset(offset).all()
    return {"total": total, "items": [_factor_out(r) for r in rows]}


# --- activities ---------------------------------------------------------------------------

@router.post("/activities")
def create_activity(body: ActivityIn, p: Principal = Depends(require("read")), db: Session = Depends(get_db)):
    rec, created = run(ledger.create_activity, db, p, body.model_dump())
    return {**out(rec), "created": created}


@router.patch("/activities/{rec_id}")
def update_activity(rec_id: str, body: ActivityPatch, p: Principal = Depends(require("read")),
                    db: Session = Depends(get_db)):
    return out(run(ledger.update_activity, db, p, rec_id, body.model_dump(exclude_unset=True)))


@router.post("/activities/{rec_id}/submit")
def submit_activity(rec_id: str, p: Principal = Depends(require("read")), db: Session = Depends(get_db)):
    return out(run(ledger.submit_activity, db, p, rec_id))


@router.post("/activities/{rec_id}/approve")
def approve_activity(rec_id: str, body: ReviewIn = ReviewIn(), p: Principal = Depends(require("read")),
                     db: Session = Depends(get_db)):
    return out(run(ledger.review_activity, db, p, rec_id, True, body.comment))


@router.post("/activities/{rec_id}/reject")
def reject_activity(rec_id: str, body: ReviewIn, p: Principal = Depends(require("read")),
                    db: Session = Depends(get_db)):
    return out(run(ledger.review_activity, db, p, rec_id, False, body.comment))


@router.get("/activities")
def list_activities(period_id: Optional[str] = None, facility_id: Optional[str] = None, status: Optional[str] = None,
                    activity_type: Optional[str] = None, q: Optional[str] = Query(None, max_length=200),
                    active_from: Optional[dt.date] = None, active_to: Optional[dt.date] = None,
                    sort: Literal["date", "-date", "-quantity", "status"] = "date",
                    limit: int = Limit, offset: int = Offset, p: Principal = Depends(require("read")),
                    db: Session = Depends(get_db)):
    """Filters, search and order apply to every record of the period, not to the page that is shown."""
    a = ActivityRecord
    filters = [c for c in (
        a.period_id == period_id if period_id else None,
        a.facility_id == facility_id if facility_id else None,
        a.status == status if status else None,
        a.activity_type == activity_type if activity_type else None,
        # What a record says about itself, as typed: "%" and "_" are ordinary characters here.
        or_(*(col.icontains(q.strip(), autoescape=True) for col in (a.meter_ref, a.source_ref, a.evidence_snippet)))
        if q and q.strip() else None,
        a.activity_end >= active_from if active_from else None,
        a.activity_start <= active_to if active_to else None,
    ) if c is not None]
    order = {
        "date": (a.activity_start,),
        "-date": (a.activity_start.desc(),),
        "-quantity": (a.unit, a.quantity.desc()),  # kWh and litres are never ranked against each other
        "status": (case({"REJECTED": 0, "SUBMITTED": 1, "DRAFT": 2, "APPROVED": 3}, value=a.status, else_=4), a.activity_start),
    }[sort]
    return _list(db, a, p, limit, offset, *filters, order=(*order, a.id))


# --- calculation, lock, report -------------------------------------------------------------

@router.post("/periods/{period_id}/calculate", status_code=201)
def calculate(period_id: str, p: Principal = Depends(limited("calculate", "read")), db: Session = Depends(get_db)):
    return out(run(ledger.calculate_period, db, p, period_id))


@router.get("/periods/{period_id}/coverage")
def period_coverage(period_id: str, p: Principal = Depends(require("read")), db: Session = Depends(get_db)):
    """Months with approved, pending, rejected or no data, per facility and activity type."""
    return run(ledger.period_coverage, db, p, period_id)


@router.get("/periods/{period_id}/calculations")
def list_calculations(period_id: str, limit: int = Limit, offset: int = Offset, p: Principal = Depends(require("read")),
                      db: Session = Depends(get_db)):
    """Runs for a period, newest first, so an approver can review the preparer's calculation."""
    return _list(db, CalculationRun, p, limit, offset, CalculationRun.period_id == period_id,
                 order=CalculationRun.created_at.desc())


@router.get("/periods/{period_id}/calculations/latest")
def latest_calculation(period_id: str, p: Principal = Depends(require("read")), db: Session = Depends(get_db)):
    """The newest run of a period with its lines, or null: one answer for the screens that open with it."""
    run(ledger._get, db, ReportingPeriod, p, period_id)  # 404 for a period of another organisation
    calc = (db.query(CalculationRun).filter_by(organization_id=p.organization_id, period_id=period_id)
            .order_by(CalculationRun.created_at.desc()).first())
    return _with_lines(db, calc) if calc else None


@router.get("/calculations/{run_id}")
def get_calculation(run_id: str, p: Principal = Depends(require("read")), db: Session = Depends(get_db)):
    return _with_lines(db, run(ledger._get, db, CalculationRun, p, run_id))


def _with_lines(db: Session, calc: CalculationRun) -> Response:
    lines = db.query(*CalculationLine.__table__.columns).filter(CalculationLine.run_id == calc.id).order_by(CalculationLine.id).all()
    scope12 = calc.scope1_kg + calc.scope2_location_kg
    # A run older than methodology 1.5 does not contain Scope 3, so it has no total over all scopes.
    total = None if calc.scope3 is None else scope12 + (calc.scope3_kg or 0)
    # Written here: the framework would walk every nested value of every line once more before writing it.
    return Response(ledger.canonical_json({
        **ledger.row_dict(calc), "total_scope1_2_location_kg": scope12, "total_location_based_kg": total,
        "lines": [dict(line._mapping) for line in lines]}), media_type="application/json")


@router.post("/periods/{period_id}/lock", status_code=201)
def lock_period(period_id: str, body: LockIn, p: Principal = Depends(require("read")), db: Session = Depends(get_db)):
    snap = run(ledger.lock_period, db, p, period_id, body.calculation_run_id)
    return {k: v for k, v in out(snap).items() if k != "content"}


@router.post("/periods/{period_id}/restate")
def restate_period(period_id: str, body: RestateIn, p: Principal = Depends(require("read")),
                   db: Session = Depends(get_db)):
    return out(run(ledger.restate_period, db, p, period_id, body.reason))


@router.post("/periods/{period_id}/restatement-requests", status_code=201)
def create_restatement_request(period_id: str, body: RestatementRequestIn,
                               p: Principal = Depends(require("read")), db: Session = Depends(get_db)):
    return out(run(ledger.create_restatement_request, db, p, period_id, body.reason, body.trigger_category))


@router.get("/periods/{period_id}/restatement-requests")
def list_restatement_requests(period_id: str, limit: int = Limit, offset: int = Offset,
                              p: Principal = Depends(require("read")), db: Session = Depends(get_db)):
    return _list(
        db,
        PeriodRestatementRequest,
        p,
        limit,
        offset,
        PeriodRestatementRequest.period_id == period_id,
        order=PeriodRestatementRequest.requested_at.desc(),
    )


@router.post("/restatement-requests/{request_id}/approve")
def approve_restatement_request(request_id: str, body: ReviewIn = ReviewIn(),
                                p: Principal = Depends(require("read")), db: Session = Depends(get_db)):
    return out(run(ledger.review_restatement_request, db, p, request_id, True, body.comment))


@router.post("/restatement-requests/{request_id}/reject")
def reject_restatement_request(request_id: str, body: ReviewIn,
                               p: Principal = Depends(require("read")), db: Session = Depends(get_db)):
    return out(run(ledger.review_restatement_request, db, p, request_id, False, body.comment))


@router.get("/periods/{period_id}/revisions/compare")
def compare_period_revisions(
    period_id: str,
    from_revision: Optional[int] = Query(None, ge=1),
    to_revision: Optional[int] = Query(None, ge=1),
    p: Principal = Depends(require("read")),
    db: Session = Depends(get_db),
):
    return run(ledger.compare_period_revisions, db, p, period_id, from_revision, to_revision)


@router.get("/periods/{period_id}/snapshots")
def list_snapshots(period_id: str, p: Principal = Depends(require("read")), db: Session = Depends(get_db)):
    rows = db.query(ReportSnapshot).filter(ReportSnapshot.organization_id == p.organization_id,
                                           ReportSnapshot.period_id == period_id) \
        .order_by(ReportSnapshot.revision).all()
    return [{k: v for k, v in out(s).items() if k != "content"} for s in rows]


@router.get("/snapshots/{snapshot_id}/export")
def export_snapshot(snapshot_id: str, format: Literal["json", "csv"] = "json", p: Principal = Depends(require("read")),
                    db: Session = Depends(get_db)):
    snap = run(ledger._get, db, ReportSnapshot, p, snapshot_id)
    body = ledger.export_snapshot(snap, format)
    media = "application/json" if format == "json" else "text/csv"
    return PlainTextResponse(body, media_type=media, headers={
        "Content-Disposition": f'attachment; filename="esg-report-{snap.period_id}-r{snap.revision}.{format}"',
        "X-Content-SHA256": snap.content_sha256,
    })


@router.get("/audit-events")
def list_audit_events(entity_id: Optional[str] = None, limit: int = Limit, offset: int = Offset,
                      p: Principal = Depends(require("review")), db: Session = Depends(get_db)):
    filters = [AuditEvent.entity_id == entity_id] if entity_id else []
    return _list(db, AuditEvent, p, limit, offset, *filters, order=AuditEvent.id.desc())


@router.get("/audit-events/verify")
def verify_audit_events(p: Principal = Depends(require("review")), db: Session = Depends(get_db)):
    """Recompute the audit hash chain and check every locked report against its own digest and recorded chain head."""
    return run(ledger.verify_audit_trail, db, p)


@router.get("/audit-events/export")
def export_audit_events(p: Principal = Depends(require("review")), db: Session = Depends(get_db)):
    """The whole chain, oldest first, for scripts/verify_audit_chain.py or an auditor's own tool."""
    rows = db.query(AuditEvent).filter(AuditEvent.organization_id == p.organization_id).order_by(AuditEvent.chain_seq)
    return {"format": "carbonos.audit-chain/1", "organization_id": p.organization_id,
            "events": [audit_chain.as_dict(e) for e in rows]}


# --- E/S/G metrics and disclosures -------------------------------------------------------------

from . import esg_metrics  # noqa: E402
from . import disclosures_catalog  # noqa: E402
from .ledger_models import MetricObservation  # noqa: E402
from .metrics_catalog import METRICS  # noqa: E402


class MetricIn(BaseModel):
    period_id: str
    facility_id: Optional[str] = None
    metric_key: str
    value: NonNeg
    dimensions: dict = Field(default_factory=dict)
    source_document_id: Optional[str] = Field(None, min_length=1, max_length=36)
    evidence_ref: Optional[str] = Field(None, max_length=200)
    evidence_snippet: Optional[str] = Field(None, max_length=2000)
    notes: Optional[str] = Field(None, max_length=2000)
    supersedes_id: Optional[str] = None
    idempotency_key: Optional[str] = Field(None, max_length=100)


class DisclosureIn(BaseModel):
    status: Literal["DRAFT", "IN_REVIEW", "NOT_APPLICABLE"]
    narrative: Optional[str] = Field(None, max_length=20000)
    applicability_rationale: Optional[str] = Field(None, max_length=4000)
    evidence_refs: list = Field(default_factory=list, max_length=50)


@router.get("/metric-definitions")
def metric_definitions(p: Principal = Depends(require("read"))):
    return [{"metric_key": k, **v} for k, v in METRICS.items()]


@router.post("/metrics")
def create_metric(body: MetricIn, p: Principal = Depends(require("read")), db: Session = Depends(get_db)):
    obs, created = run(esg_metrics.create_observation, db, p, body.model_dump())
    return {**out(obs), "created": created}


@router.post("/metrics/{obs_id}/submit")
def submit_metric(obs_id: str, p: Principal = Depends(require("read")), db: Session = Depends(get_db)):
    return out(run(esg_metrics.submit_observation, db, p, obs_id))


@router.post("/metrics/{obs_id}/approve")
def approve_metric(obs_id: str, body: ReviewIn = ReviewIn(), p: Principal = Depends(require("read")),
                   db: Session = Depends(get_db)):
    return out(run(esg_metrics.review_observation, db, p, obs_id, True, body.comment))


@router.post("/metrics/{obs_id}/reject")
def reject_metric(obs_id: str, body: ReviewIn, p: Principal = Depends(require("read")), db: Session = Depends(get_db)):
    return out(run(esg_metrics.review_observation, db, p, obs_id, False, body.comment))


@router.get("/metrics")
def list_metrics(period_id: Optional[str] = None, pillar: Optional[str] = None, limit: int = Limit,
                 offset: int = Offset, p: Principal = Depends(require("read")), db: Session = Depends(get_db)):
    filters = [MetricObservation.period_id == period_id] if period_id else []
    if pillar:
        filters.append(MetricObservation.metric_key.in_([k for k, v in METRICS.items() if v["pillar"] == pillar]))
    return _list(db, MetricObservation, p, limit, offset, *filters, order=MetricObservation.metric_key)


@router.get("/disclosure-frameworks")
def disclosure_frameworks(p: Principal = Depends(require("read"))):
    return [{"framework": k, "name": v["name"], "template_version": v["template_version"],
             "verification_status": v["verification_status"], "materiality": v["materiality"],
             "requirements": len(v["requirements"])} for k, v in disclosures_catalog.FRAMEWORKS.items()]


@router.get("/periods/{period_id}/disclosures/{framework}")
def disclosure_coverage(period_id: str, framework: str, format: Literal["json", "csv"] = "json",
                        p: Principal = Depends(require("read")), db: Session = Depends(get_db)):
    report = run(esg_metrics.coverage, db, p, period_id, framework)
    if format == "csv":
        return PlainTextResponse(esg_metrics.gap_report_csv(report), media_type="text/csv", headers={
            "Content-Disposition": f'attachment; filename="gap-report-{framework}-{period_id}.csv"'})
    return report


@router.put("/periods/{period_id}/disclosures/{framework}/{ref}")
def save_disclosure(period_id: str, framework: str, ref: str, body: DisclosureIn, p: Principal = Depends(require("read")),
                    db: Session = Depends(get_db)):
    return out(run(esg_metrics.save_response, db, p, period_id, framework, ref, body.model_dump()))


@router.post("/periods/{period_id}/disclosures/{framework}/{ref}/approve")
def approve_disclosure(period_id: str, framework: str, ref: str, p: Principal = Depends(require("read")),
                       db: Session = Depends(get_db)):
    return out(run(esg_metrics.approve_response, db, p, period_id, framework, ref))


@router.post("/periods/{period_id}/disclosures/{framework}/{ref}/publish")
def publish_disclosure(period_id: str, framework: str, ref: str, p: Principal = Depends(require("read")),
                       db: Session = Depends(get_db)):
    return out(run(esg_metrics.approve_response, db, p, period_id, framework, ref, True))

# --- Scope 3 (Cat 1-15), dated ownership, Ch. 5 base year, CBAM & EUDR/TNFD -------------------

class FacilityOwnershipIn(BaseModel):
    effective_from: dt.date
    effective_to: Optional[dt.date] = None
    operational_control: bool = True
    financial_control: bool = True
    equity_share_pct: condecimal(ge=0, le=100, max_digits=7, decimal_places=4) = Decimal(100)
    joint_financial_share_pct: Optional[condecimal(gt=0, lt=100, max_digits=7, decimal_places=4)] = None
    change_reason: Optional[str] = Field(None, max_length=1000)


class Scope3In(BaseModel):
    period_id: str
    facility_id: Optional[str] = None
    category: str
    calculation_method: Literal["supplier_specific", "hybrid", "average_data", "spend_based"]
    supplier_name: Optional[str] = Field(None, max_length=200)
    activity_description: str = Field(..., min_length=1, max_length=500)
    activity_start: Optional[dt.date] = None  # the whole reporting period when empty
    activity_end: Optional[dt.date] = None
    quantity: NonNeg
    unit: str = Field(..., min_length=1, max_length=30)
    # An approved factor from the register, or a typed factor with its source.
    factor_id: Optional[str] = Field(None, max_length=36)
    factor_kgco2e_per_unit: Optional[NonNeg] = None
    factor_source: Optional[str] = Field(None, max_length=400)
    gwp_basis: Optional[Literal["AR4", "AR5", "AR6"]] = None
    share_note: Optional[str] = Field(None, max_length=500)  # equity share without a facility: how the share was applied
    source_ref: Optional[str] = Field(None, max_length=200)
    source_document_id: Optional[str] = Field(None, min_length=1, max_length=36)
    data_quality: Optional[Grade] = None
    uncertainty_pct: Optional[Pct] = None


class BaseYearPolicyIn(BaseModel):
    base_year_period_id: str
    significance_threshold_pct: condecimal(gt=0, le=100, max_digits=6, decimal_places=2) = Decimal("5.0")
    cumulative_basis: Literal["gross", "net"] = "gross"
    # All empty: the figures come from the locked report of the base period. Scope 3 empty: not part of the base year.
    base_year_scope1_tco2e: Optional[NonNeg] = None
    base_year_scope2_tco2e: Optional[NonNeg] = None
    base_year_scope3_tco2e: Optional[NonNeg] = None
    evidence: Optional[str] = Field(None, max_length=2000)
    reason: Optional[str] = Field(None, max_length=2000)


Signed = condecimal(max_digits=22, decimal_places=6)


class BaseYearChangeIn(BaseModel):
    kind: Literal[base_year.KINDS]
    ownership_id: Optional[str] = Field(None, max_length=36)
    facility_id: Optional[str] = Field(None, max_length=36)
    effective_date: Optional[dt.date] = None  # taken from the ownership entry when there is one
    scope1_tco2e: Optional[Signed] = None  # empty = not known, which is not zero
    scope2_tco2e: Optional[Signed] = None
    scope3_tco2e: Optional[Signed] = None
    reason: str = Field(..., min_length=1, max_length=2000)
    evidence_ref: str = Field(..., min_length=1, max_length=2000)


class BaseYearEvaluateIn(BaseModel):
    model_config = ConfigDict(extra="forbid")  # `apply_restatement` is gone: a restatement needs two people
    structural_change_delta_tco2e: Signed
    reason: str = Field(..., min_length=1, max_length=1000)



class EudrTnfdIn(BaseModel):
    polygon_geojson: dict
    cutoff_date: str = "2020-12-31"


@router.post("/facilities/{facility_id}/ownership", status_code=201)
def add_facility_ownership(facility_id: str, body: FacilityOwnershipIn, p: Principal = Depends(require("read")),
                           db: Session = Depends(get_db)):
    return out(run(ledger.create_facility_ownership, db, p, facility_id, body.model_dump()))


@router.post("/facility-ownership/{ownership_id}/void")
def void_facility_ownership(ownership_id: str, body: RestateIn, p: Principal = Depends(require("read")),
                            db: Session = Depends(get_db)):
    return out(run(ledger.void_facility_ownership, db, p, ownership_id, body.reason))


@router.get("/facilities/{facility_id}/ownership")
def list_facility_ownership(facility_id: str, limit: int = Limit, offset: int = Offset,
                            p: Principal = Depends(require("read")), db: Session = Depends(get_db)):
    return _list(db, FacilityOwnership, p, limit, offset, FacilityOwnership.facility_id == facility_id,
                 order=FacilityOwnership.effective_from)


@router.get("/scope3/categories")
def list_scope3_categories(p: Principal = Depends(require("read"))):
    return {
        "categories": [{"key": k, "name": v} for k, v in scope3.CATEGORIES.items()],
        "methods": list(scope3.METHODS),
    }


@router.post("/scope3-records", status_code=201)
def create_scope3_record(body: Scope3In, p: Principal = Depends(require("read")), db: Session = Depends(get_db)):
    return out(run(ledger.create_scope3_record, db, p, body.model_dump()))


@router.get("/scope3-records")
def list_scope3_records(period_id: Optional[str] = None, category: Optional[str] = None,
                        limit: int = Limit, offset: int = Offset,
                        p: Principal = Depends(require("read")), db: Session = Depends(get_db)):
    filters = ([Scope3Record.period_id == period_id] if period_id else []) + \
        ([Scope3Record.category == category] if category else [])
    return _list(db, Scope3Record, p, limit, offset, *filters, order=Scope3Record.created_at)


@router.post("/scope3-records/{rec_id}/submit")
def submit_scope3_record(rec_id: str, p: Principal = Depends(require("read")), db: Session = Depends(get_db)):
    return out(run(ledger.submit_scope3_record, db, p, rec_id))


@router.post("/scope3-records/{rec_id}/approve")
def approve_scope3_record(rec_id: str, body: ReviewIn = ReviewIn(), p: Principal = Depends(require("read")),
                          db: Session = Depends(get_db)):
    return out(run(ledger.review_scope3_record, db, p, rec_id, True, body.comment))


@router.post("/scope3-records/{rec_id}/reject")
def reject_scope3_record(rec_id: str, body: ReviewIn, p: Principal = Depends(require("read")),
                         db: Session = Depends(get_db)):
    return out(run(ledger.review_scope3_record, db, p, rec_id, False, body.comment))


@router.post("/scope3-records/{rec_id}/exclude")
def exclude_scope3_record(rec_id: str, body: RestateIn, p: Principal = Depends(require("read")),
                          db: Session = Depends(get_db)):
    return out(run(ledger.exclude_scope3_record, db, p, rec_id, body.reason))


@router.put("/base-year-policy")
def propose_base_year_policy(body: BaseYearPolicyIn, p: Principal = Depends(require("read")), db: Session = Depends(get_db)):
    """Propose the next version of the policy; it applies after another administrator approves it."""
    return out(run(base_year_service.propose_policy, db, p, body.model_dump()))


@router.get("/base-year-policy")
def get_base_year_policy(p: Principal = Depends(require("read")), db: Session = Depends(get_db)):
    row = base_year_service.current(db, p)
    return out(row) if row else None  # an organisation that has not chosen a base year is a normal state, not an error


@router.get("/base-year-policy/versions")
def list_base_year_versions(limit: int = Limit, offset: int = Offset, p: Principal = Depends(require("read")),
                            db: Session = Depends(get_db)):
    versions = _list(db, BaseYearPolicy, p, limit, offset, order=BaseYearPolicy.version.desc())
    # The method of the locked report the figures started from; typed-in figures have none.
    methods = dict(db.query(ReportSnapshot.id, CalculationRun.methodology_version).join(
        CalculationRun, CalculationRun.id == ReportSnapshot.calculation_run_id).filter(
        ReportSnapshot.organization_id == p.organization_id,
        ReportSnapshot.id.in_([v["snapshot_id"] for v in versions["items"] if v["snapshot_id"]])).all())
    for v in versions["items"]:
        v["methodology_version"] = methods.get(v["snapshot_id"])
    return versions


@router.post("/base-year-policy/versions/{policy_id}/{decision}")
def review_base_year_policy(policy_id: str, decision: Decision, body: ReviewIn = ReviewIn(),
                            p: Principal = Depends(require("read")), db: Session = Depends(get_db)):
    return out(run(base_year_service.review_policy, db, p, policy_id, decision == "approve", body.comment))


@router.get("/base-year-policy/assessment")
def base_year_assessment(p: Principal = Depends(require("read")), db: Session = Depends(get_db)):
    """All approved changes against the threshold, and ownership changes that nobody has measured yet."""
    return run(base_year_service.assessment, db, p)


@router.post("/base-year-policy/evaluate")
def evaluate_base_year(body: BaseYearEvaluateIn, p: Principal = Depends(require("read")), db: Session = Depends(get_db)):
    """What if: one more change of this size, on top of the approved ones. Nothing is stored."""
    return run(base_year_service.what_if, db, p, body.structural_change_delta_tco2e, body.reason)


@router.post("/base-year-changes", status_code=201)
def create_base_year_change(body: BaseYearChangeIn, p: Principal = Depends(require("read")), db: Session = Depends(get_db)):
    return out(run(base_year_service.record_change, db, p, body.model_dump()))


@router.get("/base-year-changes")
def list_base_year_changes(limit: int = Limit, offset: int = Offset, p: Principal = Depends(require("read")),
                           db: Session = Depends(get_db)):
    return _list(db, BaseYearChange, p, limit, offset, order=BaseYearChange.effective_date.desc())


@router.post("/base-year-changes/{change_id}/{decision}")
def review_base_year_change(change_id: str, decision: Decision, body: ReviewIn = ReviewIn(),
                            p: Principal = Depends(require("read")), db: Session = Depends(get_db)):
    return out(run(base_year_service.review_change, db, p, change_id, decision == "approve", body.comment))


@router.post("/base-year-restatements", status_code=201)
def request_base_year_restatement(body: RestateIn, p: Principal = Depends(require("read")), db: Session = Depends(get_db)):
    return out(run(base_year_service.request_restatement, db, p, body.reason))


@router.get("/base-year-restatements")
def list_base_year_restatements(limit: int = Limit, offset: int = Offset, p: Principal = Depends(require("read")),
                                db: Session = Depends(get_db)):
    return _list(db, BaseYearRestatement, p, limit, offset, order=BaseYearRestatement.requested_at.desc())


@router.post("/base-year-restatements/{restatement_id}/{decision}")
def review_base_year_restatement(restatement_id: str, decision: Decision, body: ReviewIn = ReviewIn(),
                                 p: Principal = Depends(require("read")), db: Session = Depends(get_db)):
    return out(run(base_year_service.review_restatement, db, p, restatement_id, decision == "approve", body.comment))


@router.post("/periods/{period_id}/export/cbam")
def export_cbam_report(period_id: str, p: Principal = Depends(require("read")), db: Session = Depends(get_db)):
    """Withdrawn. The period, its calculation and its evidence are unchanged."""
    run(ledger._get, db, ReportingPeriod, p, period_id)
    raise withdrawn("cbam_export")


@router.post("/periods/{period_id}/eudr-tnfd-check")
def check_eudr_tnfd(period_id: str, body: EudrTnfdIn, p: Principal = Depends(require("read")),
                    db: Session = Depends(get_db)):
    run(ledger._get, db, ReportingPeriod, p, period_id)
    try:
        from carbon_monitoring.eudr_tnfd import evaluate_eudr_tnfd_compliance
        from carbon_monitoring.satellite import SatelliteEngine
    except ImportError:  # the ESG-only service has no satellite libraries
        raise HTTPException(503, "Satellite screening is not installed on this server")
    return evaluate_eudr_tnfd_compliance(body.polygon_geojson, satellite_engine=SatelliteEngine(),
                                         cutoff_date=body.cutoff_date)


@router.get("/capabilities")
def list_capabilities(p: Principal = Depends(require("read"))):
    """What this product does, does not do, and has withdrawn."""
    return MODEL
