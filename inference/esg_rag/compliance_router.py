"""HTTP layer of compliance work and the supplier network (mounted under /api/esg). Rules are in the two services."""
import datetime as dt
from typing import Annotated, Dict, List, Literal, Optional

from fastapi import APIRouter, Depends, HTTPException, Path, Query, Response
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from . import compliance_demo, compliance_service as service, supplier_service as suppliers_
from .auth import Principal, require
from .bill_router import _original_response
from .capabilities import capability
from .compliance_tables import LINK_LEVELS, REVIEW_DECISIONS, SUPPLIER_DECISIONS
from .database import get_db
from .footprint import RULES
from .ledger_router import Limit, Offset, run
from .ratelimit import limited
from .scope3 import CATEGORIES

router = APIRouter(prefix="/compliance", tags=["Compliance"])
suppliers = APIRouter(prefix="/suppliers", tags=["Supplier Network"])
Id = Annotated[str, Field(max_length=36)]
Short = Annotated[str, Field(max_length=200)]
Text = Annotated[str, Field(max_length=4000)]
Amount = Annotated[float, Field(ge=0, le=1e12)]
Percent = Annotated[float, Field(ge=0, le=1000)]
Key = Annotated[str, Field(pattern=r"^[a-z0-9_]{1,40}$")]


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class Versioned(Strict):
    base_version: Optional[int] = Field(None, ge=1)


# --- compliance ---------------------------------------------------------------------------------------------

class ProfileIn(Versioned):
    facts: Dict[Key, Optional[bool]] = Field(max_length=20)
    reasons: Dict[Key, Text] = Field(default_factory=dict, max_length=20)
    processes: Dict[Key, Optional[Amount]] = Field(default_factory=dict, max_length=20)
    publication_date: Optional[dt.date] = None


class AnswerIn(Versioned):
    period_id: Id
    applicability: Literal["APPLICABLE", "NOT_APPLICABLE"] = "APPLICABLE"
    omission: Optional[Literal["NOT_APPLICABLE", "LEGAL_PROHIBITION", "CONFIDENTIALITY", "INFORMATION_UNAVAILABLE"]] = None
    justification: Optional[Text] = None
    fields: Dict[Key, Text] = Field(default_factory=dict, max_length=10)
    documents: List[Id] = Field(default_factory=list, max_length=30)
    responsible: Optional[Short] = None


class ReviewIn(Strict):
    decision: Literal[REVIEW_DECISIONS]
    comment: str = Field(min_length=3, max_length=2000)


class SourceIn(Versioned):
    title: Optional[Short] = None
    publisher: Optional[Short] = None
    identifier: Optional[Short] = None
    version: Optional[Short] = None
    effective: Optional[dt.date] = None
    ended: Optional[dt.date] = None
    url: Optional[str] = Field(None, max_length=500, pattern=r"^https?://[^\s<>\"']+$")
    sha256: Optional[str] = Field(None, pattern=r"^[0-9a-f]{64}$")
    note: Optional[Text] = None


class CbamGood(Strict):
    name: Optional[Short] = None
    cn: str = Field(max_length=20)
    tonnes: Optional[Amount] = None
    source: Optional[Short] = None
    clinker_share: Optional[float] = Field(None, ge=0, le=1)
    nitrogen_kg_per_t: Optional[float] = Field(None, ge=0, le=1000)
    route: Optional[Literal["primary", "secondary"]] = None


class CbamPrecursor(Strict):
    name: Optional[Short] = None
    cn: str = Field(max_length=20)
    tonnes: Optional[Amount] = None
    country: Optional[str] = Field(None, pattern=r"^([A-Z]{2}|OTHER|UNKNOWN)$")
    basis: Literal["actual", "default"] = "default"
    direct_t_per_t: Optional[Amount] = None
    indirect_t_per_t: Optional[Amount] = None
    source: Optional[Short] = None


class CbamProcess(Strict):
    name: Short
    direct_t: Optional[Amount] = None
    source: Optional[Short] = None
    heat_in_t: Optional[Amount] = None
    heat_out_t: Optional[Amount] = None
    waste_gas_in_t: Optional[Amount] = None
    waste_gas_out_t: Optional[Amount] = None
    electricity_out_t: Optional[Amount] = None
    electricity_mwh: Optional[Amount] = None
    electricity_t_per_mwh: Optional[Amount] = None
    electricity_kind: Optional[Literal["grid_default", "direct_link", "purchase_agreement"]] = None
    electricity_source: Optional[Short] = None
    electricity_evidence: Optional[Short] = None
    n2o_included: bool = False
    pfc_included: bool = False
    co_products: bool = False
    goods: List[CbamGood] = Field(default_factory=list, max_length=60)
    precursors: List[CbamPrecursor] = Field(default_factory=list, max_length=60)


class Installation(Strict):
    name: Optional[Short] = None
    direct_t: Optional[Amount] = None
    source: Optional[Short] = None


class CbamIn(Strict):
    year: int = Field(ge=2020, le=2060)
    country: Literal["BD"] = "BD"
    period_start: Optional[dt.date] = None
    period_end: Optional[dt.date] = None
    period_reason: Optional[Text] = None
    installation: Installation = Installation()
    processes: List[CbamProcess] = Field(default_factory=list, max_length=30)


class StageIn(Strict):
    name: Short
    kind: Literal["facility", "material", "transport", "outsourced", "waste"]
    activity_types: Optional[List[Annotated[str, Field(max_length=50)]]] = Field(None, max_length=20)
    rule: Optional[Literal[RULES]] = None
    product_amount: Optional[Amount] = None
    facility_amount: Optional[Amount] = None
    other_products: Optional[List[Amount]] = Field(None, max_length=50)
    allocation_source: Optional[Short] = None
    justification: Optional[Text] = None
    quantity: Optional[Amount] = None
    unit: Optional[str] = Field(None, max_length=30)
    factor: Optional[Amount] = None
    factor_unit: Optional[str] = Field(None, max_length=60)
    factor_source: Optional[Short] = None
    evidence: Optional[Literal["document", "supplier_claim", "not_checked"]] = None
    uncertainty_pct: Optional[Percent] = None


class CutOff(Strict):
    what: Short
    reason: Optional[Text] = None


class FootprintIn(Strict):
    product_id: str = Field(pattern=r"^[A-Za-z0-9_.-]{1,40}$")
    product_name: Short
    facility_id: Id
    period_id: Id
    boundary: Literal["cradle_to_gate", "gate_to_gate"]
    basis: Literal["location", "market"] = "location"
    declared_unit: Optional[Short] = None
    output_quantity: Optional[Amount] = None
    output_source: Optional[Short] = None
    stages: List[StageIn] = Field(default_factory=list, max_length=60)
    cut_offs: List[CutOff] = Field(default_factory=list, max_length=30)


class SaveCbam(Versioned):
    record_key: str = Field(pattern=r"^[A-Za-z0-9_.-]{1,60}$")
    title: str = Field(min_length=1, max_length=200)
    period_id: Id
    inputs: CbamIn


class SaveFootprint(Versioned):
    title: str = Field(min_length=1, max_length=200)
    inputs: FootprintIn


class PackageIn(Versioned):
    framework: str = Field(max_length=40)
    period_id: Id
    title: str = Field(min_length=1, max_length=200)
    include_emissions: bool = True


Period = Query(None, max_length=36)


@router.get("/overview")
def overview(period_id: Optional[str] = Period, p: Principal = Depends(require("read")), db: Session = Depends(get_db)):
    return {**run(service.overview, db, p, period_id), "capability": capability("compliance_preparation")}


@router.get("/frameworks/{framework_id}")
def framework(framework_id: str, period_id: Optional[str] = Period, p: Principal = Depends(require("read")), db: Session = Depends(get_db)):
    """Every requirement of one framework version with what supports it and what is missing."""
    return run(service.matrix, db, p, framework_id, period_id)


@router.get("/sources")
def sources(p: Principal = Depends(require("read")), db: Session = Depends(get_db)):
    return run(service.sources, db, p)


@router.put("/sources/{source_id}", status_code=201)
def save_source(body: SourceIn, source_id: str = Path(pattern=r"^[a-z0-9-]{3,60}$"), p: Principal = Depends(require("write")), db: Session = Depends(get_db)):
    return service.brief(run(service.save_source, db, p, source_id, body.model_dump(exclude={"base_version"}), body.base_version))


@router.put("/profile", status_code=201)
def save_profile(body: ProfileIn, p: Principal = Depends(require("write")), db: Session = Depends(get_db)):
    return service.brief(run(service.save_profile, db, p, body.model_dump(exclude={"base_version"}), body.base_version))


@router.put("/answers/{requirement_id}", status_code=201)
def save_answer(requirement_id: str, body: AnswerIn, p: Principal = Depends(require("write")), db: Session = Depends(get_db)):
    return service.brief(run(service.save_answer, db, p, requirement_id, body.period_id, body.model_dump(exclude={"base_version", "period_id"}), body.base_version))


@router.get("/records")
def list_records(kind: Literal["PROFILE", "ANSWER", "SOURCE", "CBAM", "FOOTPRINT", "PACKAGE"] = "PACKAGE", limit: int = Limit, offset: int = Offset, p: Principal = Depends(require("read")), db: Session = Depends(get_db)):
    return run(service.listing, db, p, kind, limit, offset)


@router.get("/records/{record_id}")
def get_record(record_id: str, p: Principal = Depends(require("read")), db: Session = Depends(get_db)):
    return run(service.record, db, p, record_id)


@router.post("/records/{record_id}/review", status_code=201)
def review_record(record_id: str, body: ReviewIn, p: Principal = Depends(require("review")), db: Session = Depends(get_db)):
    return run(service.review, db, p, record_id, body.decision, body.comment)


@router.get("/records/{record_id}/export")
def export_record(record_id: str, format: Literal["json", "csv"] = "json", p: Principal = Depends(require("read")), db: Session = Depends(get_db)):
    text, digest, d = run(service.export, db, p, record_id, format)
    name = f"DRAFT-{'DEMONSTRATION-' if d['data_origin'] == 'FICTIONAL_DEMONSTRATION' else ''}{d['kind'].lower()}-v{d['version']}-{digest[:8]}.{format}"
    return Response(text, media_type="application/json" if format == "json" else "text/csv; charset=utf-8", headers={
        "Content-Disposition": f'attachment; filename="{name}"', "X-Content-SHA256": digest, "X-Data-Class": d["data_origin"], "Cache-Control": "private, no-store"})


@router.post("/cbam/calculate")
def cbam_calculate(body: CbamIn, p: Principal = Depends(limited("plan", "read")), db: Session = Depends(get_db)):
    """Embedded emissions, or the named reasons why there are none. Stores nothing."""
    return run(service.cbam_calculate, db, p, body.model_dump(mode="json"))


@router.post("/cbam", status_code=201)
def cbam_save(body: SaveCbam, p: Principal = Depends(limited("calculate", "write")), db: Session = Depends(get_db)):
    return service.brief(run(service.save_calculation, db, p, "CBAM", body.record_key, body.title, body.period_id, body.inputs.model_dump(mode="json"), body.base_version))


@router.post("/footprints/calculate")
def footprint_calculate(body: FootprintIn, p: Principal = Depends(limited("plan", "read")), db: Session = Depends(get_db)):
    return run(service.footprint_calculate, db, p, body.model_dump(mode="json"))


@router.post("/footprints", status_code=201)
def footprint_save(body: SaveFootprint, p: Principal = Depends(limited("calculate", "write")), db: Session = Depends(get_db)):
    i = body.inputs
    return service.brief(run(service.save_calculation, db, p, "FOOTPRINT", f"{i.product_id}/{i.facility_id}/{i.period_id}", body.title, i.period_id, i.model_dump(mode="json"), body.base_version))


@router.post("/packages", status_code=201)
def create_package(body: PackageIn, p: Principal = Depends(limited("calculate", "write")), db: Session = Depends(get_db)):
    return service.brief(run(service.create_package, db, p, body.framework, body.period_id, body.title, body.include_emissions, body.base_version))


@router.get("/scope3-quality")
def scope3_quality(period_id: str = Query(max_length=36), p: Principal = Depends(require("read")), db: Session = Depends(get_db)):
    return run(suppliers_.scope3_quality, db, p, period_id)


@router.get("/history")
def history(limit: int = Limit, offset: int = Offset, p: Principal = Depends(require("review")), db: Session = Depends(get_db)):
    return run(service.history, db, p, limit, offset)


@router.get("/demo-examples")
def demo_examples(p: Principal = Depends(require("read")), db: Session = Depends(get_db)):
    """Invented inputs a visitor can load into the forms. A real organization never gets them."""
    if not p.is_demo:
        raise HTTPException(404, "Not found")
    return {k: v for k, v in compliance_demo.examples().items() if k in ("_notice", "request", "answer", "cbam", "footprint")}


# --- supplier network ---------------------------------------------------------------------------------------

class InviteIn(Strict):
    supplier_name: str = Field(min_length=1, max_length=200)
    email: str = Field(min_length=3, max_length=320, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class TokenIn(Strict):
    token: str = Field(min_length=20, max_length=200)


class AcceptIn(TokenIn):
    accept: bool
    consent_version: Optional[str] = Field(None, max_length=20)


class EndIn(Strict):
    reason: str = Field(min_length=3, max_length=2000)


class LevelIn(Strict):
    level: Literal[LINK_LEVELS]
    note: str = Field(min_length=3, max_length=2000)


class ItemIn(Strict):
    code: Key
    label: str = Field(min_length=1, max_length=200)
    unit: str = Field(min_length=1, max_length=30)
    category: Optional[Literal[tuple(CATEGORIES)]] = None
    required: bool = True


class RequestIn(Strict):
    period_id: Id
    title: str = Field(min_length=1, max_length=200)
    boundary: Literal["cradle_to_gate", "gate_to_gate", "activity_only"]
    message: Optional[Text] = None
    due_date: Optional[dt.date] = None
    items: List[ItemIn] = Field(min_length=1, max_length=40)


class LineIn(Strict):
    """What a supplier states about one item. There is no field for a price, and none may be added in the notes."""
    item: Key
    facility: Optional[Short] = None
    product: Optional[Short] = None
    amount: Optional[Amount] = None
    unit: Optional[str] = Field(None, max_length=30)
    period_start: Optional[dt.date] = None
    period_end: Optional[dt.date] = None
    boundary: Optional[Literal["cradle_to_gate", "gate_to_gate", "activity_only"]] = None
    emissions_kg: Optional[Amount] = None
    methodology: Optional[Short] = None
    factor_source: Optional[Short] = None
    uncertainty_pct: Optional[Percent] = None
    verification: Literal["self_declared", "third_party"] = "self_declared"
    data_quality: Optional[Literal["measured", "calculated", "estimated"]] = None
    shared_site: bool = False
    allocation_basis: Optional[Short] = None
    allocation_share_pct: Optional[float] = Field(None, ge=0, le=100)
    joint_ownership: bool = False
    ownership_share_pct: Optional[float] = Field(None, ge=0, le=100)
    documents: List[Id] = Field(default_factory=list, max_length=20)


class ContentIn(Strict):
    lines: List[LineIn] = Field(min_length=1, max_length=200)
    note: Optional[Text] = None


class DraftIn(Versioned):
    content: ContentIn


class SubmitIn(Strict):
    content: ContentIn
    confidential: bool = False
    idempotency_key: str = Field(min_length=8, max_length=64, pattern=r"^[A-Za-z0-9_-]+$")


class ShareIn(Strict):
    link_id: Id
    document_id: Id
    confidential: bool = False


class DecisionIn(Strict):
    decision: Literal[SUPPLIER_DECISIONS]
    comment: str = Field(min_length=3, max_length=2000)


class ProposeIn(Strict):
    line: int = Field(ge=1, le=200)


@suppliers.get("")
def list_links(p: Principal = Depends(require("read")), db: Session = Depends(get_db)):
    return run(suppliers_.links, db, p)


@suppliers.post("/invitations", status_code=201)
def invite(body: InviteIn, p: Principal = Depends(limited("supplier", "admin")), db: Session = Depends(get_db)):
    """The token appears in this answer and never again. CarbonOS sends no email."""
    return run(suppliers_.invite, db, p, body.supplier_name, body.email)


@suppliers.post("/invitations/preview")
def preview_invitation(body: TokenIn, p: Principal = Depends(limited("supplier", "admin")), db: Session = Depends(get_db)):
    return run(suppliers_.preview, db, p, body.token)


@suppliers.post("/invitations/answer")
def answer_invitation(body: AcceptIn, p: Principal = Depends(limited("supplier", "admin")), db: Session = Depends(get_db)):
    return run(suppliers_.answer_invitation, db, p, body.token, body.accept, body.consent_version)


@suppliers.post("/links/{link_id}/end")
def end_link(link_id: str, body: EndIn, p: Principal = Depends(require("admin")), db: Session = Depends(get_db)):
    return run(suppliers_.end, db, p, link_id, body.reason)


@suppliers.post("/links/{link_id}/verification")
def set_verification(link_id: str, body: LevelIn, p: Principal = Depends(require("review")), db: Session = Depends(get_db)):
    return run(suppliers_.set_verification, db, p, link_id, body.level, body.note)


@suppliers.post("/links/{link_id}/requests", status_code=201)
def create_request(link_id: str, body: RequestIn, p: Principal = Depends(limited("supplier", "write")), db: Session = Depends(get_db)):
    return run(suppliers_.create_request, db, p, link_id, body.model_dump(mode="json"))


@suppliers.get("/requests")
def list_requests(p: Principal = Depends(require("read")), db: Session = Depends(get_db)):
    return run(suppliers_.requests, db, p)


@suppliers.get("/requests/{request_id}")
def get_request(request_id: str, p: Principal = Depends(require("read")), db: Session = Depends(get_db)):
    return run(suppliers_.request_detail, db, p, request_id)


@suppliers.put("/requests/{request_id}/draft", status_code=201)
def save_draft(request_id: str, body: DraftIn, p: Principal = Depends(require("write")), db: Session = Depends(get_db)):
    return run(suppliers_.save_draft, db, p, request_id, body.content.model_dump(mode="json"), body.base_version)


@suppliers.post("/requests/{request_id}/submissions", status_code=201)
def submit(request_id: str, body: SubmitIn, p: Principal = Depends(limited("supplier", "admin")), db: Session = Depends(get_db)):
    return run(suppliers_.submit, db, p, request_id, body.content.model_dump(mode="json"), body.confidential, body.idempotency_key)


@suppliers.post("/submissions/{submission_id}/decision", status_code=201)
def decide(submission_id: str, body: DecisionIn, p: Principal = Depends(require("review")), db: Session = Depends(get_db)):
    return run(suppliers_.decide, db, p, submission_id, body.decision, body.comment)


@suppliers.post("/decisions/{decision_id}/scope3", status_code=201)
def propose(decision_id: str, body: ProposeIn, p: Principal = Depends(require("write")), db: Session = Depends(get_db)):
    """One accepted line as a Scope 3 draft. It counts only after submission and review in the ledger."""
    return run(suppliers_.propose_scope3, db, p, decision_id, body.line)


@suppliers.post("/shares", status_code=201)
def share(body: ShareIn, p: Principal = Depends(limited("supplier", "admin")), db: Session = Depends(get_db)):
    return run(suppliers_.share, db, p, body.link_id, body.document_id, body.confidential)


@suppliers.post("/shares/{share_id}/revoke")
def unshare(share_id: str, p: Principal = Depends(require("admin")), db: Session = Depends(get_db)):
    return run(suppliers_.unshare, db, p, share_id)


@suppliers.get("/shares/{share_id}/file")
def shared_file(share_id: str, p: Principal = Depends(limited("preview", "read")), db: Session = Depends(get_db)):
    """One file at a time, each time checked again. There is no way to fetch several."""
    data, name = run(suppliers_.read_shared, db, p, share_id)
    return _original_response(data, name)
