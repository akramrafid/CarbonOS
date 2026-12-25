"""HTTP layer of the Decarbonization Studio (mounted under /api/esg). Rules are in decarb_service and decarb_plan."""
from typing import Annotated, Dict, List, Literal, Optional, Union

from fastapi import APIRouter, Depends, Query, Response
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from . import decarb_service as service
from .auth import Principal, require
from .capabilities import capability
from .database import get_db
from .decarb_tables import DECISIONS
from .ledger_router import Limit, Offset, run
from .ratelimit import limited

router = APIRouter(prefix="/decarbonization", tags=["Decarbonization Studio"])
Money = Field(ge=0, le=1e13)
Key = Field(max_length=60)


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class Assumption(Strict):
    """A number, what kind of evidence it has, and where it comes from. Missing parts make the measure ineligible."""
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False, populate_by_name=True)
    value: Optional[Union[float, Literal["continuous", "two_shifts", "day"]]] = None
    evidence: Optional[str] = Field(None, alias="class", max_length=20)
    source: Optional[str] = Field(None, max_length=300)
    date: Optional[str] = Field(None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    currency: Optional[str] = Field(None, pattern=r"^[A-Z]{3}$")


class Rate(Strict):
    rate: Optional[float] = Field(None, gt=0, le=1e9)
    date: Optional[str] = Field(None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    source: Optional[str] = Field(None, max_length=300)


class MeasureIn(Strict):
    id: str = Field(pattern=r"^[A-Za-z0-9_-]{1,40}$")
    kind: str = Key
    facility_id: str = Field(max_length=36)
    order_year: int = Field(1, ge=1, le=30)
    use: Literal["optional", "required", "off"] = "optional"
    values: Dict[str, Assumption] = Field(default_factory=dict, max_length=30)


class Limits(Strict):
    budget: Optional[float] = Money
    yearly_budgets: Optional[List[Annotated[float, Money]]] = Field(None, max_length=30)
    target_pct: Optional[float] = Field(None, ge=0, le=100)
    target_year: int


class PlanIn(Strict):
    period_id: str = Field(max_length=36)
    first_year: int = Field(ge=2020, le=2060)
    years: int = Field(ge=1, le=30)
    basis: Literal["location", "market"] = "location"
    currency: str = Field("BDT", pattern=r"^[A-Z]{3}$")
    currencies: Dict[str, Rate] = Field(default_factory=dict, max_length=10)
    rate_basis: Literal["real", "nominal"] = "real"
    sites: Dict[str, Dict[str, Assumption]] = Field(default_factory=dict, max_length=50)
    measures: List[MeasureIn] = Field(default_factory=list, max_length=80)
    economy: Dict[str, Assumption] = Field(default_factory=dict, max_length=12)
    limits: Limits
    objective: Literal["max_reduction", "min_cost", "reach_target"] = "max_reduction"

    def plain(self) -> dict:
        out = self.model_dump(by_alias=True)
        drop = lambda a: {k: v for k, v in a.items() if v is not None}
        out["sites"] = {s: {k: drop(a) for k, a in values.items()} for s, values in out["sites"].items()}
        out["economy"] = {k: drop(a) for k, a in out["economy"].items()}
        for m in out["measures"]:
            m["values"] = {k: drop(a) for k, a in m["values"].items()}
        return out


class SaveIn(Strict):
    name: str = Field(min_length=1, max_length=120)
    note: Optional[str] = Field(None, max_length=2000)
    plan: PlanIn
    plan_key: Optional[str] = Field(None, max_length=36)
    base_version: Optional[int] = Field(None, ge=1)
    result_sha256: Optional[str] = Field(None, pattern=r"^[0-9a-f]{64}$")


class ReviewIn(Strict):
    decision: Literal[DECISIONS]
    comment: str = Field(min_length=3, max_length=2000)


@router.get("/context")
def context(period_id: Optional[str] = Query(None, max_length=36), p: Principal = Depends(require("read")), db: Session = Depends(get_db)):
    """Base year, measure library and the inputs the page starts with."""
    return {**run(service.context, db, p, period_id), "capability": capability("decarbonization_plans")}


@router.post("/calculate")
def calculate(body: PlanIn, p: Principal = Depends(limited("plan", "read")), db: Session = Depends(get_db)):
    """The best portfolio under the limits, or the reasons why there is none. Stores nothing."""
    return run(service.calculate, db, p, body.plain())


@router.post("/sensitivity")
def sensitivity(body: PlanIn, p: Principal = Depends(limited("calculate", "read")), db: Session = Depends(get_db)):
    return run(service.sensitivity, db, p, body.plain())


@router.get("/scenarios")
def list_scenarios(limit: int = Limit, offset: int = Offset, p: Principal = Depends(require("read")), db: Session = Depends(get_db)):
    return run(service.listing, db, p, limit, offset)


@router.post("/scenarios", status_code=201)
def save_scenario(body: SaveIn, p: Principal = Depends(limited("calculate", "write")), db: Session = Depends(get_db)):
    """A new plan, or with plan_key and base_version the next version. Earlier versions stay as they were."""
    row = run(service.save, db, p, body.name, body.plan.plain(), body.note, body.plan_key, body.base_version, body.result_sha256)
    return service.brief(row)


@router.get("/scenarios/{scenario_id}")
def get_scenario(scenario_id: str, p: Principal = Depends(require("read")), db: Session = Depends(get_db)):
    return run(service.detail, db, p, scenario_id)


@router.get("/scenarios/{scenario_id}/verify")
def verify_scenario(scenario_id: str, p: Principal = Depends(limited("calculate", "read")), db: Session = Depends(get_db)):
    return run(service.verify, db, p, scenario_id)


@router.get("/scenarios/{scenario_id}/export")
def export_scenario(scenario_id: str, format: Literal["json", "csv"] = "json", p: Principal = Depends(require("read")), db: Session = Depends(get_db)):
    text, digest = run(service.export, db, p, scenario_id, format)
    return Response(text, media_type="application/json" if format == "json" else "text/csv; charset=utf-8", headers={
        "Content-Disposition": f'attachment; filename="PLANNING-ONLY-scenario-{digest[:8]}.{format}"', "X-Content-SHA256": digest, "X-Data-Class": "PLANNING_ONLY"})


@router.post("/scenarios/{scenario_id}/review", status_code=201)
def review_scenario(scenario_id: str, body: ReviewIn, p: Principal = Depends(require("review")), db: Session = Depends(get_db)):
    row = run(service.review, db, p, scenario_id, body.decision, body.comment)
    return {k: getattr(row, k) for k in ("id", "scenario_id", "decision", "comment", "reviewed_by", "reviewed_at")}
