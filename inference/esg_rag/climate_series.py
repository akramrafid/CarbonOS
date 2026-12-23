"""
From approved ledger records to monthly series. Reads only.

* Only APPROVED records count. A draft, a submitted record, a value read from a bill and an answer of the Copilot do not;
  a month that waits for approval is named as waiting.
* A record counts for a month if it lies inside that one calendar month, and a month counts if approved records cover each
  of its days. A quarterly delivery is not divided by three: the series is then "not monthly".
* A missing month stays missing. The model gets the unbroken run of months that ends with the newest usable one.
* What is forecast is the physical quantity (kWh, m3, L). Emissions are that quantity at the rate of the newest valid
  calculation, so an old change of factor, method or ownership cannot look like a change in the factory.
* Totals are sums of these parts, facility by facility. A total with an unusable part is not formed.
* A corrected value enters the past tests only from the day its correction was approved.
"""
import datetime as dt
import hashlib
from collections import defaultdict
from dataclasses import dataclass, field
from decimal import Decimal
from typing import Dict, List, Optional

import numpy as np

from . import accounting, climate_forecast as cf
from .ledger import _current_input_hash, _get, canonical_json
from .ledger_models import ActivityRecord, CalculationLine, CalculationRun, Facility, ReportingPeriod, ReportSnapshot
from .models import ESGOrganization

SCOPES = {  # target -> (scope of the activity types, calculation method, column of the run's uncertainty)
    "scope1": ("1", "direct"), "scope2_location": ("2", "location"), "scope2_market": ("2", "market")}
ACTIVITIES = {**{k: scope for k, (scope, _) in accounting.ACTIVITY_TYPES.items()}, **{k: None for k in accounting.MEMO_ACTIVITY_TYPES}}
TARGETS = tuple(SCOPES) + ("scope3",) + tuple(f"activity:{k}" for k in ACTIVITIES)
FORGOTTEN_AFTER = 24  # a series without a usable month for this long no longer takes part in a total


def month_of(day: dt.date) -> dt.date:
    return day.replace(day=1)


def add_months(month: dt.date, n: int) -> dt.date:
    y, m = divmod(month.year * 12 + month.month - 1 + n, 12)
    return dt.date(y, m + 1, 1)


def months_between(first: dt.date, last: dt.date) -> List[dt.date]:
    return [add_months(first, i) for i in range((last.year - first.year) * 12 + last.month - first.month + 1)]


@dataclass
class Cell:
    """One month of one series. status: usable, partial, not_monthly, waiting, missing."""
    status: str
    value: Optional[Decimal] = None
    records: List[ActivityRecord] = field(default_factory=list)


@dataclass
class Series:
    facility_id: str
    activity_type: str
    unit: str
    cells: Dict[dt.date, Cell]
    records: List[ActivityRecord]  # approved and superseded, for the versions known at an earlier time

    def usable(self) -> List[dt.date]:
        return [m for m, c in self.cells.items() if c.status == "usable"]

    def run(self) -> List[dt.date]:
        """The unbroken months that end with the newest usable one."""
        return unbroken(self.usable())


def unbroken(months: List[dt.date]) -> List[dt.date]:
    out = []
    for m in sorted(months, reverse=True):
        if out and add_months(m, 1) != out[-1]:
            break
        out.append(m)
    return out[::-1]


def _month_value(records, month: dt.date):
    """(status, value, records) of one month from the records in force that touch it."""
    end = add_months(month, 1) - dt.timedelta(days=1)
    touching = [r for r in records if r.activity_start <= end and r.activity_end >= month]
    if not touching:
        return Cell("missing")
    if any(r.activity_start < month or r.activity_end > end for r in touching):
        return Cell("not_monthly", None, touching)
    days = {r.activity_start + dt.timedelta(days=i) for r in touching for i in range((r.activity_end - r.activity_start).days + 1)}
    if len(days) < end.day:
        return Cell("partial", None, touching)
    return Cell("usable", sum((Decimal(r.quantity) for r in touching), Decimal(0)), touching)


def _missing_meter(cells: Dict[dt.date, Cell]) -> None:
    """A meter that has a reading before and after a month but not in it makes that month's sum too small. The same holds
    for the newest month if a meter of the month before is not in it yet."""
    months = [m for m, c in cells.items() if c.status == "usable"]
    meters = {m: {r.meter_ref for r in cells[m].records} for m in months}
    for before, m in zip(months, months[1:]):
        later = set().union(*(meters[x] for x in months if x > m)) if m != months[-1] else meters[before]
        if (meters[before] - meters[m]) & later:
            cells[m] = Cell("partial", None, cells[m].records)


def load(db, principal) -> Dict[tuple, Series]:
    """Every monthly series of the organization, up to the newest month that holds an approved record."""
    rows = db.query(ActivityRecord).filter(ActivityRecord.organization_id == principal.organization_id,
                                           ActivityRecord.status != "REJECTED").order_by(ActivityRecord.id).all()
    approved, waiting = defaultdict(list), defaultdict(set)
    for r in rows:
        key = (r.facility_id, r.activity_type)
        if r.status in ("APPROVED", "SUPERSEDED"):
            approved[key].append(r)
        else:
            waiting[key].update(months_between(month_of(r.activity_start), month_of(r.activity_end)))
    current = [r for rs in approved.values() for r in rs if r.status == "APPROVED"]
    if not current:
        return {}
    newest = max(month_of(r.activity_end) for r in current)
    out = {}
    for key, records in sorted(approved.items()):
        live = [r for r in records if r.status == "APPROVED"]
        if not live:
            continue
        cells = {m: _month_value(live, m) for m in months_between(min(month_of(r.activity_start) for r in live), newest)}
        _missing_meter(cells)
        for m, c in cells.items():
            if c.status in ("missing", "partial") and m in waiting[key]:
                cells[m] = Cell("waiting", None, c.records)
        out[key] = Series(*key, live[0].unit, cells, records)
    return out


def known_at(series: Series, months: List[dt.date]):
    """known(t): the first t values as they stood when the t-th was first complete. None if nothing was ever corrected."""
    inside = [r for r in series.records if months[0] <= r.activity_start and r.activity_end < add_months(months[-1], 1)]
    if all(r.status == "APPROVED" for r in inside):
        return None
    approved = {r.id: r.reviewed_at or r.created_at for r in inside}
    replaced = {r.supersedes_id: approved[r.id] for r in inside if r.supersedes_id in approved}

    def value(month, when):
        live = [r for r in inside if approved[r.id] <= when and not (r.id in replaced and replaced[r.id] <= when)]
        return _month_value(live, month).value

    times = sorted(set(approved.values()))
    first = [next(((t, v) for t in times if (v := value(m, t)) is not None), None) for m in months]
    if None in first:  # a month was complete only after a correction of another kind; use what is in force now
        first = [f or (times[-1], series.cells[m].value) for f, m in zip(first, months)]

    def known(t):
        when = max(f[0] for f in first[:t])
        return [value(m, when) if value(m, when) is not None else first[i][1] for i, m in enumerate(months[:t])]
    return known


# --- emission rates from the stored calculations -----------------------------------------------------

class Rates:
    """kg CO2e of each record from the calculation that is valid for its period: the locked one, or the newest one of an
    open period as long as nothing it used has changed since. Nothing is calculated here."""

    def __init__(self, db, principal):
        self.problem, self.runs, self.kg, self.lines = {}, {}, defaultdict(dict), defaultdict(list)
        self.periods = db.query(ReportingPeriod).filter(ReportingPeriod.organization_id == principal.organization_id) \
            .order_by(ReportingPeriod.start_date).all()
        for p in self.periods:
            run = db.query(CalculationRun).filter(CalculationRun.organization_id == principal.organization_id,
                                                  CalculationRun.period_id == p.id, CalculationRun.period_revision == p.revision)
            if p.status == "LOCKED":
                run = run.join(ReportSnapshot, (ReportSnapshot.calculation_run_id == CalculationRun.id)
                               & (ReportSnapshot.revision == p.revision)).first()
            else:
                run = run.order_by(CalculationRun.created_at.desc(), CalculationRun.id).first()
            if run is None:
                self.problem[p.id] = "NO_CALCULATION"
            elif p.status == "OPEN" and _current_input_hash(db, principal, p) != run.input_sha256:
                self.problem[p.id] = "CALCULATION_OUT_OF_DATE"
            elif run.blocking:
                self.problem[p.id] = "CALCULATION_BLOCKED"
            else:
                self.runs[p.id] = run
        ids = [r.id for r in self.runs.values()]
        for l in db.query(CalculationLine).filter(CalculationLine.organization_id == principal.organization_id,
                                                  CalculationLine.run_id.in_(ids)).order_by(CalculationLine.id) if ids else ():
            kg = self.kg[l.activity_id]
            kg[l.method] = kg.get(l.method, Decimal(0)) + Decimal(l.emissions_kg)
            self.lines[l.activity_id].append(l)
        self.excluded = {e["activity_id"] for r in self.runs.values() for e in r.excluded}

    def reported(self, cell: Cell, method: str) -> Optional[Decimal]:
        """Emissions of a month as the ledger has them, or None."""
        parts = [self.kg.get(r.id, {}).get(method) for r in cell.records]
        return None if not parts or None in parts else sum(parts, Decimal(0))

    def left_out(self, cell: Cell) -> bool:
        return bool(cell.records) and all(r.id in self.excluded for r in cell.records)

    def rate(self, series: Series, months: List[dt.date], method: str):
        """(kg per unit in the newest month with consumption, None) or (None, why not)."""
        for m in reversed(months):
            cell = series.cells[m]
            if cell.value:
                kg = self.reported(cell, method)
                if kg is not None:
                    return kg / cell.value, None
                problem = next((self.problem[r.period_id] for r in cell.records if r.period_id in self.problem), None)
                return None, problem or ("MARKET_NOT_COMPLETE" if method == "market" else "NO_CALCULATION")
        return None, "ZERO_HISTORY"


# --- one target ----------------------------------------------------------------------------------------

def _why(code, **data):
    return {"code": code, **data}


def _in_total(series: Series, scope: str, newest: dt.date) -> bool:
    return ACTIVITIES[series.activity_type] == scope and any(
        c.status != "missing" and m > add_months(newest, -FORGOTTEN_AFTER) for m, c in series.cells.items())


def build(db, principal, target: str, facility_id: Optional[str] = None) -> dict:
    """History of one target, or the reasons why there is none that a model may use."""
    if facility_id:
        _get(db, Facility, principal, facility_id)
    out = {"unit": None, "months": [], "values": None, "known": None, "history": [], "parts": [], "reasons": [], "limitations": [],
           "accounting_uncertainty": None, "records": [], "data_sha256": None}
    everything = load(db, principal)
    out["available"] = sorted({kind for _, kind in everything})
    if target == "scope3":
        return {**out, "reasons": [_why("SCOPE3_NOT_MONTHLY")]}
    everything = {k: s for k, s in everything.items() if facility_id in (None, k[0])}
    newest = max((max(s.cells) for s in everything.values()), default=None)
    if target in SCOPES:
        scope, method = SCOPES[target]
        parts, rates, out["unit"] = [s for s in everything.values() if _in_total(s, scope, newest)], Rates(db, principal), "kg CO2e"
        parts = [s for s in parts if not (s.usable() and rates.left_out(s.cells[s.usable()[-1]]))]
    else:
        kind = target.split(":", 1)[1]
        parts, rates, method, out["unit"] = [s for s in everything.values() if s.activity_type == kind], None, None, \
            accounting.canonical_unit(kind)
    if not parts:
        return {**out, "reasons": [_why("NO_RECORDS")]}

    common = set.intersection(*(set(s.usable()) for s in parts))
    run = unbroken(list(common))
    factor = []
    for s in parts:
        own = s.run()
        part = {"facility_id": s.facility_id, "activity_type": s.activity_type, "unit": s.unit, "usable_months": len(own),
                "last_month": str(own[-1]) if own else None, "months": [{"month": str(m), "status": c.status} for m, c in s.cells.items()
                                                                       if c.status != "usable"]}
        where = {"facility_id": s.facility_id, "activity_type": s.activity_type}
        late = [m for m, c in s.cells.items() if c.status != "usable" and (not own or m > add_months(own[0], -2))]
        short = len(own) < cf.MIN_MONTHS or len(run) < cf.MIN_MONTHS and any(m > own[-1] for m in late)
        if short and any(s.cells[m].status == "not_monthly" for m in late):
            out["reasons"].append(_why("NOT_MONTHLY", **where))
        elif short:
            out["reasons"].append(_why("TOO_FEW_MONTHS_IN_PART", have=len(own), need=cf.MIN_MONTHS, **where,
                                       months=[{"month": str(m), "status": s.cells[m].status} for m in late][:6]))
        rate = Decimal(1)
        if rates and own:
            rate, problem = rates.rate(s, own, method)
            if problem:
                out["reasons"].append(_why(problem, **where))
            else:
                part["kg_per_unit"] = float(rate)
                _changes(out, part, s, own, method, rates)
        factor.append(rate)
        out["parts"].append(part)

    first = min(min(s.cells) for s in parts)
    for m in months_between(first, newest):
        cells = [s.cells.get(m, Cell("missing")) for s in parts]
        states = {c.status for c in cells}
        status = next(x for x in ("not_monthly", "partial", "waiting", "missing", "usable") if x in states)
        ok = status == "usable" and None not in factor
        reported = [rates.reported(c, method) for c in cells] if rates else [c.value for c in cells]
        out["history"].append({"month": str(m), "status": status,
                               "value": float(sum(c.value * f for c, f in zip(cells, factor))) if ok else None,
                               "reported": float(sum(reported)) if status == "usable" and None not in reported else None})
    if len(run) < cf.MIN_MONTHS and not out["reasons"]:
        out["reasons"].append(_why("TOO_FEW_MONTHS", have=len(run), need=cf.MIN_MONTHS))
    if None in factor or not run:
        return {**out, "months": run}

    total = lambda month: sum(s.cells[month].value * f for s, f in zip(parts, factor))
    values = [total(m) for m in run]
    if not any(values):
        out["reasons"].append(_why("ZERO_HISTORY"))
    known = [known_at(s, run) for s in parts]
    if any(known):
        now = [[s.cells[m].value for m in run] for s in parts]
        out["known"] = lambda t: np.array([float(sum(v * f for v, f in zip(column, factor))) for column in zip(
            *(k(t) if k else n[:t] for k, n in zip(known, now)))])
        out["limitations"].append(_why("CORRECTED_VALUES"))
    if run[-1] < newest:
        out["limitations"].append(_why("NEWEST_MONTHS_NOT_USED", used_to=str(run[-1]), newest=str(newest)))
    out["records"] = sorted({r.id for s in parts for m in run for r in s.cells[m].records})
    if rates:
        out["accounting_uncertainty"] = _stated_uncertainty(rates, target, facility_id, run[-1])
    history_then = [[str(v) for v in k(t)] for k in known if k for t in range(cf.SEASON, len(run))]
    out["data_sha256"] = hashlib.sha256(canonical_json({
        "target": target, "facility_id": facility_id, "months": run, "values": [format(v.normalize(), "f") for v in values],
        "parts": [[s.facility_id, s.activity_type, format(f.normalize(), "f")] for s, f in zip(parts, factor)],
        "as_known_then": history_then}).encode()).hexdigest()
    return {**out, "months": run, "values": np.array([float(v) for v in values])}


def _changes(out, part, series, months, method, rates):
    """What changed in the accounting during the history. The model does not see these changes; the reader must."""
    lines = [l for m in months for r in series.cells[m].records for l in rates.lines.get(r.id, ()) if l.method == method]
    where = {"facility_id": series.facility_id, "activity_type": series.activity_type}
    if len({l.inclusion_share for l in lines}) > 1:
        out["limitations"].append(_why("OWNERSHIP_CHANGED", **where))
    if len({(l.factor_value, l.factor_ref) for l in lines}) > 1:
        out["limitations"].append(_why("FACTOR_CHANGED", **where))
    part["factor_ids"] = sorted({l.factor_id for l in lines if l.factor_id})
    if method == "market" and any((l.details or {}).get("market_level") == "contractual_instrument" for l in lines[-24:]):
        out["reasons"].append(_why("MARKET_INSTRUMENTS", **where))
    used = {r.period_id for m in months for r in series.cells[m].records} & set(rates.runs)
    for column, code in (("methodology_version", "METHOD_CHANGED"), ("gwp_basis", "GWP_CHANGED"), ("boundary_method", "BOUNDARY_CHANGED")):
        if len({getattr(rates.runs[p], column) for p in used}) > 1 and _why(code) not in out["limitations"]:
            out["limitations"].append(_why(code))


def _stated_uncertainty(rates, target, facility_id, month):
    """The 95 % uncertainty the ledger states for the newest period of the history. It is about measured consumption and
    factors, not about the future, and it is never added to the forecast interval."""
    run = next((rates.runs[p.id] for p in rates.periods if p.start_date <= month <= p.end_date and p.id in rates.runs), None)
    stated = (run.uncertainty or {}) if run else {}
    stated = (stated.get("by_facility", {}).get(facility_id) or {} if facility_id else stated).get(target)
    return {"status": stated["status"], "uncertainty_pct": stated.get("uncertainty_pct"), "calculation_run_id": run.id} if stated else None


def data_origin(db, principal) -> str:
    return "FICTIONAL_DEMONSTRATION" if db.get(ESGOrganization, principal.organization_id).is_demo else "APPROVED_RECORDS"
