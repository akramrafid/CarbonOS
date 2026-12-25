"""HTTP layer of carbon projects (mounted under /api/esg/carbon). Rules are in carbon_service, carbon_ledger, carbon_outside and carbon_prices."""
import datetime as dt
from typing import Annotated, Dict, List, Literal, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from . import carbon_demo, carbon_evidence as ce, carbon_integrity as ci, carbon_ledger as ledger_, carbon_market as cm, carbon_outside as outside, carbon_prices as prices, carbon_rules as cr, carbon_service as service
from .auth import Principal, require
from .carbon_tables import CATEGORIES, CONCLUSIONS, ENTRY_KINDS, STAGES
from .database import get_db
from .ledger_models import _now
from .ledger_router import Limit, Offset, run
from .ratelimit import limited

router = APIRouter(prefix="/carbon", tags=["Carbon projects"])
Id = Annotated[str, Field(min_length=1, max_length=36)]
Key = Annotated[str, Field(min_length=8, max_length=64, pattern=r"^[A-Za-z0-9._-]+$")]
Name = Annotated[str, Field(min_length=1, max_length=200)]
Short = Annotated[str, Field(min_length=1, max_length=80)]
Why = Annotated[str, Field(min_length=3, max_length=2000)]
Words = Annotated[str, Field(max_length=4000)]
Number = Annotated[str, Field(pattern=r"^\d{1,12}(\.\d{1,6})?$")]  # digits as text: no rounding on the way
Serial = Annotated[int, Field(ge=0, lt=ci.MOST)]
Keys = Annotated[List[Id], Field(max_length=20)]
Sha = Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]
Read = Depends(require("read", facility=True))
Write = Depends(require("write", facility=True))
Review = Depends(require("review", facility=True))


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False, str_strip_whitespace=True)


class Participant(Strict):
    name: Name
    role: Literal["OWNER", "DEVELOPER", "LAND_HOLDER", "COMMUNITY", "FUNDER", "OPERATOR", "OTHER"]


class Description(Strict):
    name: Name
    summary: Words
    start_date: dt.date
    end_date: Optional[dt.date] = None
    participants: Annotated[List[Participant], Field(min_length=1, max_length=30)]
    location: Optional[Annotated[str, Field(max_length=300)]] = None
    site_id: Optional[Id] = None


class ProjectIn(Description):
    category: Literal[CATEGORIES]
    facility_id: Optional[Id] = None
    client_key: Optional[Key] = None


class Versioned(Strict):
    base_version: Optional[Annotated[int, Field(ge=1)]] = None  # the version on the screen; empty for the first


class DescriptionIn(Versioned):
    description: Description


class Answer(Strict):
    value: bool | Annotated[float, Field(ge=0, le=1e9)] | None = None
    note: Optional[Words] = None
    evidence: Keys = []


class MethodIn(Versioned):
    method_id: Short
    answers: Annotated[Dict[Annotated[str, Field(max_length=40)], Answer], Field(max_length=40)] = {}


class Part(Strict):
    text: Words
    evidence: Keys = []


class BaselineIn(Versioned):
    parts: Dict[Literal["HISTORY", "WITHOUT_PROJECT", "RULES", "ALTERNATIVES", "BARRIERS", "CONTROLS"], Part]


class Step(Strict):
    supports: Optional[bool] = None
    value: Optional[Annotated[float, Field(ge=0, le=100)]] = None
    text: Optional[Words] = None
    evidence: Keys = []


class AdditionalityIn(Versioned):
    steps: Annotated[Dict[Annotated[str, Field(max_length=40)], Step], Field(max_length=20)]


class Risk(Strict):
    text: Words
    plan: Optional[Words] = None
    evidence: Keys = []


class Rating(Strict):
    internal: Annotated[float, Field(ge=0, le=100)]
    external: Annotated[float, Field(ge=0, le=100)]
    natural: Annotated[float, Field(ge=0, le=100)]
    tool_version: Annotated[str, Field(max_length=20)]
    evidence_key: Optional[Id] = None


class RiskIn(Versioned):
    risks: Dict[Literal[service.RISKS], Risk]
    rating: Optional[Rating] = None


class PeriodIn(Versioned):
    name: Name
    first: dt.date
    last: dt.date
    plan: Optional[Words] = None
    client_key: Optional[Key] = None


class EvidenceIn(Strict):
    source: Literal[ce.SOURCES]
    source_id: Id
    first: Optional[dt.date] = None
    last: Optional[dt.date] = None
    purpose: Literal["BASELINE", "MONITORING", "ADDITIONALITY", "RISK", "OWNERSHIP", "CONDITION", "OTHER"]
    note: Optional[Words] = None
    specialist: Optional[Name] = None  # who judged it, when the document is the opinion of a specialist
    client_key: Optional[Key] = None


class Figure(Strict):
    evidence_key: Id
    figure: Short


class ReportIn(Versioned):
    period_key: Id
    text: Words
    figures: Annotated[List[Figure], Field(max_length=200)] = []


class DecisionIn(Strict):
    decision: Literal["ACCEPTED", "RETURNED"]
    comment: Why


class WhyIn(Strict):
    reason: Why


class StepIn(Strict):
    to: Literal[STAGES]
    reason: Why


class CommentIn(Strict):
    text: Why
    record_id: Optional[Id] = None


class InterestIn(Strict):
    conflict: bool
    text: Why


class AssignIn(Strict):
    person: Annotated[str, Field(min_length=1, max_length=255)]
    task: Why


class ActionIn(Strict):
    title: Name
    text: Why
    severity: Literal["MUST_FIX", "SHOULD_FIX"]
    about_key: Optional[Id] = None


class AnswerIn(Strict):
    action_key: Id
    text: Why
    evidence: Keys = []


class StatementIn(Strict):
    type: Literal["VALIDATION", "VERIFICATION"]
    result: Literal["POSITIVE", "QUALIFIED", "NEGATIVE"]
    body: Name
    accreditation: Name  # as the document states it; CarbonOS does not check it
    statement_date: dt.date
    evidence_id: Id
    note: Optional[Words] = None


class ReferenceIn(Strict):
    programme: Short
    reference: Annotated[str, Field(min_length=1, max_length=120)]
    status_on_document: Name
    evidence_id: Id


class DossierIn(Strict):
    title: Name


class LotIn(Strict):
    programme: Short
    registry_reference: Annotated[str, Field(min_length=1, max_length=120)]
    issuance_reference: Annotated[str, Field(min_length=1, max_length=120)]
    prefix: Annotated[str, Field(min_length=1, max_length=80)]
    suffix: Annotated[str, Field(max_length=120)] = ""
    first_no: Serial
    last_no: Serial
    quantity: Annotated[int, Field(ge=1, le=ci.MOST)]
    vintage_start: dt.date
    vintage_end: dt.date
    holder: Name
    evidence_id: Optional[Id] = None
    client_key: Key


class EntryIn(Strict):
    kind: Literal[ENTRY_KINDS]
    first_no: Serial
    last_no: Serial
    effective_on: dt.date
    counterpart: Optional[Name] = None
    reason: Why
    registry_reference: Annotated[str, Field(min_length=1, max_length=120)]
    evidence_id: Optional[Id] = None
    client_key: Key


class GrantIn(Strict):
    dossier_id: Id
    reviewer_name: Name
    reviewer_email: Annotated[str, Field(max_length=320, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")]
    days: Annotated[int, Field(ge=1, le=90)] = 30


class TokenIn(Strict):
    token: Annotated[str, Field(min_length=20, max_length=100)]


class TokenAnswerIn(TokenIn):
    accept: bool


class OpinionIn(Strict):
    dossier_sha256: Sha
    conclusion: Literal[CONCLUSIONS]
    comment: Why
    findings: Annotated[List[Why], Field(max_length=50)] = []
    conflict: bool
    interest: Why


class Exchange(Strict):
    currency: Annotated[str, Field(pattern=r"^[A-Z]{3}$")]
    rate: Number
    source: Name
    day: dt.date


class PriceIn(Strict):
    source: Name
    url: Annotated[str, Field(max_length=500, pattern=r"^https://[^\s]+$")]
    permission: Why  # why this figure may be kept here: the licence or the terms of the source
    observed_on: dt.date
    programme: Short
    category: Literal[CATEGORIES]
    vintage: Annotated[int, Field(ge=1990, le=2100)]
    basis: Literal["TRADE", "OFFER", "INDEX", "AUCTION", "PUBLISHED_AVERAGE"]
    currency: Annotated[str, Field(pattern=r"^[A-Z]{3}$")]
    unit: Literal[tuple(cm.TONNES)]
    price: Number
    fx: Optional[Exchange] = None
    client_key: Optional[Key] = None


class Assumptions(Strict):
    quantity_t: Number
    price: Number = "0"
    price_id: Optional[Id] = None
    currency: Annotated[str, Field(pattern=r"^[A-Z]{3}$")]
    delivered_pct: Number
    cost_each: Number
    cost_yearly: Number
    fee_pct: Number
    first_cost: Number
    discount_pct: Number
    spread_pct: Number = "20"
    years: Annotated[int, Field(ge=1, le=100)]


class ScenarioIn(Strict):
    name: Name
    assumptions: Assumptions
    client_key: Optional[Key] = None


def _data(body, *without) -> dict:
    return body.model_dump(mode="json", exclude={"base_version", "client_key", *without})


def _file(found) -> Response:
    media, name, text = found
    return Response(text.encode("utf-8"), media_type=f"{media}; charset=utf-8", headers={"Content-Disposition": f'attachment; filename="{name}"', "X-Content-Type-Options": "nosniff"})


# --- catalogue and overview -------------------------------------------------------------------------------------------------

@router.get("/methods")
def methods(p: Principal = Read):
    """The catalogue, with the state of each methodology today. It says what was read here and what was not."""
    today, r = _now().date(), cr.rules()
    return {**{k: r[k] for k in ("version", "checked_on", "note")}, "today": today, "items": [{"id": k, **m, "state": cr.state_on(m, today)} for k, m in r["methods"].items()]}


@router.get("/projects")
def projects(q: Optional[Annotated[str, Query(max_length=100)]] = None, category: Optional[Literal[CATEGORIES]] = None, stage: Optional[Literal[STAGES]] = None, limit: int = Limit, offset: int = Offset,
             p: Principal = Read, db: Session = Depends(get_db)):
    return run(service.portfolio, db, p, q, category, stage, limit, offset)


@router.get("/integrity")
def integrity(p: Principal = Read, db: Session = Depends(get_db)):
    """Records that may count the same thing twice, within what this person can see of this organization. No registry is asked."""
    found = run(service.findings_for, db, p) + run(ledger_.check, db, p)
    return {"scope": ci.SCOPE if p.facilities is None else "YOUR_FACILITIES_ONLY", "asked_a_registry": False, "items": found, "names": service.names(db, p, found)}


@router.get("/evidence-choices")
def evidence_choices(source: Literal[ce.SOURCES], facility_id: Optional[Annotated[str, Query(max_length=36)]] = None, p: Principal = Read, db: Session = Depends(get_db)):
    return {"items": run(ce.choices, db, p, source, facility_id)}


# --- a project -------------------------------------------------------------------------------------------------------------------

@router.post("/projects", status_code=201)
def create_project(body: ProjectIn, p: Principal = Write, db: Session = Depends(get_db)):
    return run(service.detail, db, p, run(service.create, db, p, body.model_dump(mode="json")).id)


@router.get("/projects/{project_id}")
def project(project_id: str, p: Principal = Read, db: Session = Depends(get_db)):
    return run(service.detail, db, p, project_id)


@router.get("/projects/{project_id}/history")
def project_history(project_id: str, limit: int = Limit, offset: int = Offset, p: Principal = Read, db: Session = Depends(get_db)):
    return run(service.history, db, p, project_id, limit, offset)


def _saved(db, p, row) -> dict:
    return run(service.record, db, p, row.id)


@router.put("/projects/{project_id}/description")
def describe(project_id: str, body: DescriptionIn, p: Principal = Write, db: Session = Depends(get_db)):
    return _saved(db, p, run(service.update, db, p, project_id, _data(body)["description"], body.base_version))


@router.put("/projects/{project_id}/method")
def choose_method(project_id: str, body: MethodIn, p: Principal = Write, db: Session = Depends(get_db)):
    return _saved(db, p, run(service.assess, db, p, project_id, "METHOD", _data(body), body.base_version))


@router.put("/projects/{project_id}/baseline")
def baseline(project_id: str, body: BaselineIn, p: Principal = Write, db: Session = Depends(get_db)):
    return _saved(db, p, run(service.assess, db, p, project_id, "BASELINE", _data(body), body.base_version))


@router.put("/projects/{project_id}/additionality")
def additionality(project_id: str, body: AdditionalityIn, p: Principal = Write, db: Session = Depends(get_db)):
    return _saved(db, p, run(service.assess, db, p, project_id, "ADDITIONALITY", _data(body), body.base_version))


@router.put("/projects/{project_id}/risk")
def risk(project_id: str, body: RiskIn, p: Principal = Write, db: Session = Depends(get_db)):
    return _saved(db, p, run(service.assess, db, p, project_id, "RISK", _data(body), body.base_version))


@router.post("/projects/{project_id}/periods", status_code=201)
def add_period(project_id: str, body: PeriodIn, p: Principal = Write, db: Session = Depends(get_db)):
    return _saved(db, p, run(service.period, db, p, project_id, {**_data(body), "first": body.first, "last": body.last}, client_key=body.client_key))


@router.put("/projects/{project_id}/periods/{period_key}")
def change_period(project_id: str, period_key: str, body: PeriodIn, p: Principal = Write, db: Session = Depends(get_db)):
    return _saved(db, p, run(service.period, db, p, project_id, {**_data(body), "first": body.first, "last": body.last}, key=period_key, base_version=body.base_version, client_key=body.client_key))


@router.post("/projects/{project_id}/evidence", status_code=201)
def add_evidence(project_id: str, body: EvidenceIn, p: Principal = Write, db: Session = Depends(get_db)):
    return _saved(db, p, run(service.link, db, p, project_id, _data(body), body.client_key))


@router.post("/projects/{project_id}/reports", status_code=201)
def add_report(project_id: str, body: ReportIn, p: Principal = Write, db: Session = Depends(get_db)):
    return _saved(db, p, run(service.report, db, p, project_id, _data(body)))


@router.put("/projects/{project_id}/reports/{report_key}")
def change_report(project_id: str, report_key: str, body: ReportIn, p: Principal = Write, db: Session = Depends(get_db)):
    return _saved(db, p, run(service.report, db, p, project_id, _data(body), body.base_version, report_key))


@router.post("/projects/{project_id}/statements", status_code=201)
def add_statement(project_id: str, body: StatementIn, p: Principal = Depends(require("write")), db: Session = Depends(get_db)):
    """What an outside validation or verification body wrote, with its own document."""
    return _saved(db, p, run(service.outside, db, p, project_id, "STATEMENT", _data(body)))


@router.post("/projects/{project_id}/references", status_code=201)
def add_reference(project_id: str, body: ReferenceIn, p: Principal = Depends(require("write")), db: Session = Depends(get_db)):
    """The number that a registry gave to the project, with the registry's document."""
    return _saved(db, p, run(service.outside, db, p, project_id, "REFERENCE", _data(body)))


@router.post("/projects/{project_id}/step")
def step(project_id: str, body: StepIn, p: Principal = Depends(require("read")), db: Session = Depends(get_db)):
    return run(service.step, db, p, project_id, body.to, body.reason)


@router.post("/projects/{project_id}/comments", status_code=201)
def add_comment(project_id: str, body: CommentIn, p: Principal = Read, db: Session = Depends(get_db)):
    run(service.comment, db, p, project_id, body.text, body.record_id)
    return {"saved": True}


@router.post("/projects/{project_id}/interest", status_code=201)
def interest(project_id: str, body: InterestIn, p: Principal = Review, db: Session = Depends(get_db)):
    run(service.declare_interest, db, p, project_id, body.conflict, body.text)
    return {"saved": True}


@router.post("/projects/{project_id}/assignments", status_code=201)
def assignment(project_id: str, body: AssignIn, p: Principal = Depends(require("admin")), db: Session = Depends(get_db)):
    run(service.assign, db, p, project_id, body.person, body.task)
    return {"saved": True}


@router.post("/projects/{project_id}/actions", status_code=201)
def add_action(project_id: str, body: ActionIn, p: Principal = Review, db: Session = Depends(get_db)):
    return _saved(db, p, run(service.ask, db, p, project_id, _data(body)))


@router.post("/projects/{project_id}/answers", status_code=201)
def add_answer(project_id: str, body: AnswerIn, p: Principal = Write, db: Session = Depends(get_db)):
    return _saved(db, p, run(service.answer, db, p, project_id, _data(body)))


# --- records and files ---------------------------------------------------------------------------------------------------------

@router.get("/records/{record_id}")
def record(record_id: str, p: Principal = Read, db: Session = Depends(get_db)):
    return run(service.record, db, p, record_id)


@router.post("/records/{record_id}/decision")
def decide(record_id: str, body: DecisionIn, p: Principal = Review, db: Session = Depends(get_db)):
    return run(service.decide, db, p, record_id, body.decision, body.comment)


@router.get("/records/{record_id}/trace")
def trace(record_id: str, p: Principal = Depends(require("read")), db: Session = Depends(get_db)):
    return run(service.trace, db, p, record_id)


@router.post("/projects/{project_id}/files", status_code=201)
def freeze(project_id: str, body: DossierIn, p: Principal = Depends(limited("calculate", "write")), db: Session = Depends(get_db)):
    return _saved(db, p, run(service.freeze, db, p, project_id, body.title))


@router.get("/records/{record_id}/export")
def export(record_id: str, format: Literal["json", "csv"] = "json", p: Principal = Depends(limited("calculate", "read")), db: Session = Depends(get_db)):
    return _file(run(service.export, db, p, record_id, format))


# --- units --------------------------------------------------------------------------------------------------------------------------

@router.get("/units")
def units(project_id: Optional[Annotated[str, Query(max_length=36)]] = None, p: Principal = Read, db: Session = Depends(get_db)):
    if project_id:
        run(service.project_of, db, p, project_id)
    return {"notice": service.NOTICE, "summary": run(ledger_.summary, db, p, project_id), "items": run(ledger_.book, db, p, project_id)}


@router.post("/projects/{project_id}/units", status_code=201)
def add_lot(project_id: str, body: LotIn, p: Principal = Depends(require("write")), db: Session = Depends(get_db)):
    lot = run(ledger_.propose_lot, db, p, project_id, body.model_dump())
    return run(ledger_.book, db, p, lot_id=lot.id)[0]


@router.post("/units/{lot_id}/entries", status_code=201)
def add_entry(lot_id: str, body: EntryIn, p: Principal = Write, db: Session = Depends(get_db)):
    entry = run(ledger_.propose_entry, db, p, lot_id, body.model_dump())
    return run(ledger_.book, db, p, lot_id=entry.lot_id)[0]


@router.post("/units/{lot_id}/decision")
def decide_lot(lot_id: str, body: DecisionIn, p: Principal = Review, db: Session = Depends(get_db)):
    run(ledger_.decide, db, p, "LOT", lot_id, body.decision, body.comment)
    return run(ledger_.book, db, p, lot_id=lot_id)[0]


@router.post("/entries/{entry_id}/decision")
def decide_entry(entry_id: str, body: DecisionIn, p: Principal = Review, db: Session = Depends(get_db)):
    run(ledger_.decide, db, p, "ENTRY", entry_id, body.decision, body.comment)
    return {"saved": True}


@router.post("/units/{lot_id}/take-back")
def take_back_lot(lot_id: str, body: WhyIn, p: Principal = Review, db: Session = Depends(get_db)):
    return {"state": run(ledger_.take_back, db, p, "LOT", lot_id, body.reason)}


@router.post("/entries/{entry_id}/take-back")
def take_back_entry(entry_id: str, body: WhyIn, p: Principal = Review, db: Session = Depends(get_db)):
    return {"state": run(ledger_.take_back, db, p, "ENTRY", entry_id, body.reason)}


# --- a reviewer from outside -------------------------------------------------------------------------------------------------------

@router.post("/projects/{project_id}/invitations", status_code=201)
def invite(project_id: str, body: GrantIn, p: Principal = Depends(limited("supplier", "admin")), db: Session = Depends(get_db)):
    return run(outside.invite, db, p, project_id, body.model_dump())


@router.post("/reviews/preview")
def preview(body: TokenIn, p: Principal = Depends(limited("supplier", "admin")), db: Session = Depends(get_db)):
    return run(outside.preview, db, p, body.token)


@router.post("/reviews/answer")
def answer_invitation(body: TokenAnswerIn, p: Principal = Depends(limited("supplier", "admin")), db: Session = Depends(get_db)):
    return run(outside.answer, db, p, body.token, body.accept)


@router.get("/reviews")
def reviews(p: Principal = Depends(require("read")), db: Session = Depends(get_db)):
    return {"items": run(outside.inbox, db, p)}


@router.get("/reviews/{grant_id}")
def review_file(grant_id: str, p: Principal = Depends(require("review")), db: Session = Depends(get_db)):
    return run(outside.read, db, p, grant_id)


@router.get("/reviews/{grant_id}/export")
def review_export(grant_id: str, format: Literal["json", "csv"] = "json", p: Principal = Depends(limited("calculate", "review")), db: Session = Depends(get_db)):
    return _file(run(outside.download, db, p, grant_id, format))


@router.post("/reviews/{grant_id}/opinion", status_code=201)
def opinion(grant_id: str, body: OpinionIn, p: Principal = Depends(limited("supplier", "review")), db: Session = Depends(get_db)):
    return run(outside.opine, db, p, grant_id, body.model_dump())


@router.post("/reviews/{grant_id}/end")
def end(grant_id: str, p: Principal = Depends(require("admin")), db: Session = Depends(get_db)):
    return run(outside.end, db, p, grant_id)


# --- prices and scenarios -------------------------------------------------------------------------------------------------------------

@router.get("/prices")
def market(p: Principal = Depends(require("read")), db: Session = Depends(get_db)):
    return run(prices.market, db, p)


@router.post("/prices", status_code=201)
def observe(body: PriceIn, p: Principal = Depends(require("write")), db: Session = Depends(get_db)):
    return _saved(db, p, run(prices.observe, db, p, {**body.model_dump(), "client_key": body.client_key}))


@router.post("/scenarios")
def try_scenario(body: Assumptions, p: Principal = Depends(limited("plan", "read")), db: Session = Depends(get_db)):
    """Calculate and store nothing."""
    return run(prices.calculate, db, p, body.model_dump())


@router.post("/projects/{project_id}/scenarios", status_code=201)
def keep_scenario(project_id: str, body: ScenarioIn, p: Principal = Depends(limited("plan", "write")), db: Session = Depends(get_db)):
    return _saved(db, p, run(prices.keep, db, p, project_id, body.name, body.assumptions.model_dump(), body.client_key))


# --- demonstration ---------------------------------------------------------------------------------------------------------------------

@router.post("/demonstration", status_code=201)
def demonstration(p: Principal = Depends(limited("plan", "write")), db: Session = Depends(get_db)):
    """Load two invented projects into a demonstration workspace."""
    if not p.is_demo:
        raise HTTPException(403, "Example projects exist only in a demonstration workspace", headers={"X-Error-Code": "SIMULATION_ONLY_IN_DEMO"})
    return run(carbon_demo.load, db, p)
