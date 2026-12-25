"""
The Decarbonization Studio and the ledger. One direction only: the base year is read from an approved calculation, and nothing
is ever written back. calculate() and sensitivity() store nothing; save() adds a new version and changes no earlier one.
"""
import datetime as dt
import hashlib
import io
import json
import multiprocessing
import threading
from collections import OrderedDict, defaultdict
from concurrent.futures import ProcessPoolExecutor
from concurrent.futures.process import BrokenProcessPool
from functools import lru_cache
from pathlib import Path

from sqlalchemy import func

from . import accounting, climate_series as cs
from . import decarb_plan as dp
from .decarb_tables import DecarbReview, DecarbScenario
from .evidence_service import CodedError
from .ledger import SafeCsvWriter, _assert_independent_reviewer, _get, _jsonable, _need, _serialize, audit, canonical_json, period_coverage
from .ledger_models import ActivityRecord, CalculationLine, Facility, ReportingPeriod
from .models import generate_uuid

NOTICE = ("Planning document. These figures are estimates from stated assumptions. They are not a measured saving, not a verified reduction, "
          "not a carbon credit and not part of the emissions inventory or of any locked report.")
OWN_POWER = ("captive_generation_output", "storage_discharge")


@lru_cache(maxsize=1)
def demo_plan() -> dict:
    return json.loads((Path(__file__).resolve().parent / "decarb_demo.json").read_text(encoding="utf-8"))


# --- the base year ------------------------------------------------------------------------------------

def _by_month(records) -> list:
    """Quantity for each calendar month. A record over several months is spread by days: only the shape of the year depends on it."""
    out = [0.0] * 12
    for r in records:
        days = (r.activity_end - r.activity_start).days + 1
        for i in range(days):
            out[(r.activity_start + dt.timedelta(days=i)).month - 1] += float(r.quantity) / days
    return out


def baseline(db, principal, period_id: str) -> dict:
    """The base year of a plan as the ledger has it: approved records and the valid calculation of a whole year."""
    _need(principal, "read")
    period = _get(db, ReportingPeriod, principal, period_id)
    rates, problems = cs.Rates(db, principal), []
    run = rates.runs.get(period.id)
    if run is None:
        problems.append({"code": rates.problem.get(period.id, "NO_CALCULATION")})
    if (period.end_date - period.start_date).days + 1 not in (365, 366):
        problems.append({"code": "BASE_PERIOD_NOT_A_YEAR"})
    gaps = [{"facility_id": s["facility_id"], "activity_type": s["activity_type"], "month": m["month"], "status": m["status"]}
            for s in period_coverage(db, principal, period.id)["series"] for m in s["months"] if m["status"] != "approved"]
    if gaps:
        problems.append({"code": "BASE_PERIOD_INCOMPLETE", "count": len(gaps), "months": gaps[:6]})
    lines = db.query(CalculationLine).filter(CalculationLine.organization_id == principal.organization_id, CalculationLine.run_id == run.id) \
        .order_by(CalculationLine.id).all() if run else []
    records = {r.id: r for r in db.query(ActivityRecord).filter(
        ActivityRecord.organization_id == principal.organization_id, ActivityRecord.period_id == period.id, ActivityRecord.status == "APPROVED")}
    names = {f.id: f.name for f in db.query(Facility).filter(Facility.organization_id == principal.organization_id)}
    held = defaultdict(lambda: defaultdict(list))
    for l in lines:
        held[l.facility_id][(records[l.activity_id].activity_type if l.activity_id in records else None, l.method)].append(l)
    memo = defaultdict(lambda: defaultdict(list))
    for r in records.values():
        if r.activity_type in accounting.MEMO_ACTIVITY_TYPES:
            memo[r.facility_id][r.activity_type].append(r)
    sites = []
    for fid, found in sorted(held.items(), key=lambda x: (names.get(x[0], ""), x[0])):
        kg = lambda *keys: sum(float(l.emissions_kg) for k in keys for l in found.get(k, ()))
        rows = lambda key: [records[l.activity_id] for l in found.get(key, ())]
        power, gas = rows(("electricity", "location")), found.get(("natural_gas", "direct"), [])
        kwh, m3 = sum(float(r.quantity) for r in power), sum(float(l.quantity) for l in gas)
        market = found.get(("electricity", "market"), [])
        bought_green = any((l.details or {}).get("market_level") == "contractual_instrument" for l in market)
        has_market = run.scope2_market_kg is not None and not bought_green and {l.activity_id for l in market} == {r.id for r in power}
        energy = [(l.details or {}).get("energy_gj_ncv") for l in gas]
        cold = defaultdict(lambda: [0.0, 0.0])
        for l in found.get(("refrigerant", "direct"), ()):
            name = (l.details or {}).get("refrigerant") or "?"
            cold[name][0] += float(l.quantity) * float(l.inclusion_share)
            cold[name][1] += float(l.emissions_kg)
        scope1 = kg(*(k for k in found if k[1] == "direct"))
        steam = [k for k in found if k[0] in ("purchased_steam", "purchased_heat")]
        other2 = [kg(*(k for k in steam if k[1] == m)) for m in ("location", "market")]
        sites.append({
            "id": fid, "name": names.get(fid, fid), "purchased_kwh": _by_month(power), "own_solar_kwh": _by_month(memo[fid]["onsite_renewable_generation"]),
            "gas_m3": _by_month(rows(("natural_gas", "direct"))), "gas_gj": None if None in energy or not energy else sum(map(float, energy)),
            "refrigerants": {k: v for k, v in sorted(cold.items()) if v[0] > 0 and v[1] > 0},
            "other_scope1_kg": scope1 - kg(("natural_gas", "direct")) - sum(v[1] for v in cold.values() if v[0] > 0 and v[1] > 0),
            "other_scope2_kg": other2,
            "rate_location": kg(("electricity", "location")) / kwh if kwh else None,
            "rate_market": kg(("electricity", "market")) / kwh if kwh and has_market else None,
            "rate_gas": kg(("natural_gas", "direct")) / m3 if m3 else None, "contracts_for_electricity": bought_green,
            "scope1_kg": scope1, "scope2_location_kg": kg(("electricity", "location")) + other2[0],
            "scope2_market_kg": kg(("electricity", "market")) + other2[1] if has_market or not kwh else None,
            "own_generation": any(memo[fid][t] for t in OWN_POWER) or ("diesel", "direct") in found,
            "share_not_whole": any(float(l.inclusion_share) != 1 for ls in found.values() for l in ls)})
    if run and not sites:
        problems.append({"code": "NO_RECORDS"})
    total = lambda key: None if any(s[key] is None for s in sites) else sum(s[key] for s in sites)
    stated = run.uncertainty or {} if run else {}
    out = dp.clean({
        "period": {"id": period.id, "name": period.name, "start_date": str(period.start_date), "end_date": str(period.end_date), "revision": period.revision},
        "status": period.status, "calculation_run_id": run.id if run else None, "input_sha256": run.input_sha256 if run else None,
        "methodology_version": run.methodology_version if run else None, "origin": cs.data_origin(db, principal), "sites": sites, "problems": problems,
        "totals": {k: total(k) for k in ("scope1_kg", "scope2_location_kg", "scope2_market_kg")} if sites else None,
        "accounting_uncertainty": {k: {"status": stated[k]["status"], "uncertainty_pct": stated[k].get("uncertainty_pct")}
                                   for k in ("scope1", "scope2_location", "scope2_market") if k in stated}}, digits=13)
    return {**out, "sha256": dp.sha(out)}


# --- what the page starts with ------------------------------------------------------------------------

def blank_plan(period_id=None) -> dict:
    """Nothing is filled in for a real organization: the engine holds no typical price or saving."""
    year = dt.date.today().year + 1
    return {"period_id": period_id, "first_year": year, "years": 10, "basis": "location", "currency": "BDT", "currencies": {}, "rate_basis": "real",
            "sites": {}, "measures": [], "economy": {}, "limits": {"budget": None, "yearly_budgets": None, "target_pct": None, "target_year": year + 3},
            "objective": "max_reduction"}


def _demo_inputs(sites, period_id) -> dict:
    """The illustrative plan of the fictional company, with the ids of this workspace."""
    plan = json.loads(json.dumps({k: v for k, v in demo_plan().items() if not k.startswith("_")}))
    ids = {s["name"]: s["id"] for s in sites}
    given = lambda v, source=demo_plan()["_source"]: {"value": v, "class": dp.WEAK, "source": source} if not isinstance(v, dict) else v
    plan["period_id"] = period_id
    plan["economy"] = {k: given(v) for k, v in plan["economy"].items()}
    plan["sites"] = {ids[name]: {k: given(v) for k, v in values.items()} for name, values in plan["sites"].items() if name in ids}
    plan["measures"] = [{**m, "facility_id": ids[m["facility_id"]], "values": {k: given(v) for k, v in m["values"].items()}} for m in plan["measures"] if m["facility_id"] in ids]
    return plan


def context(db, principal, period_id=None) -> dict:
    _need(principal, "read")
    _process()
    periods = db.query(ReportingPeriod).filter(ReportingPeriod.organization_id == principal.organization_id).order_by(ReportingPeriod.end_date.desc()).all()
    listed = [{"id": p.id, "name": p.name, "start_date": p.start_date, "end_date": p.end_date, "status": p.status} for p in periods]
    whole = [p for p in periods if (p.end_date - p.start_date).days + 1 in (365, 366)]
    chosen = period_id or next((p.id for p in whole if p.status == "LOCKED"), whole[0].id if whole else None)
    base = baseline(db, principal, chosen) if chosen else None
    origin = cs.data_origin(db, principal)
    start = _demo_inputs(base["sites"], chosen) if base and origin == "FICTIONAL_DEMONSTRATION" else blank_plan(chosen)
    return {"periods": listed, "baseline": base, "inputs": start, "origin": origin, "library": {**dp.LIBRARY, "sha256": dp.LIBRARY_SHA256}, "ranges": dp.RANGES,
            "notice": NOTICE, "economy": dp.ECONOMY, "saved": db.query(func.count(DecarbScenario.id)).filter(
                DecarbScenario.organization_id == principal.organization_id).scalar()}


# --- calculating --------------------------------------------------------------------------------------

class Tables:
    """The worked-out combinations of recent plans. The key holds the organization, the base year and every assumption that the
    figures depend on, so a changed assumption can never meet an old figure. Limits and objective are applied afterwards."""

    def __init__(self, size=24):
        self.size, self.held, self.lock = size, OrderedDict(), threading.Lock()

    def key(self, organization_id: str, base: dict, inputs: dict) -> str:
        limits = {"target_year": inputs["limits"]["target_year"]}
        return dp.sha([organization_id, base["sha256"], {k: v for k, v in inputs.items() if k not in ("limits", "objective")}, limits,
                       dp.LIBRARY_SHA256, dp.dm.MODEL, dp.opt.SOLVER])

    def get(self, key, make):
        with self.lock:
            if key in self.held:
                self.held.move_to_end(key)
                return self.held[key], True
        made = make()
        with self.lock:
            self.held[key] = made
            while len(self.held) > self.size:
                self.held.popitem(last=False)
        return made, False


TABLES = Tables()


_apart = {"pool": None, "lock": threading.Lock(), "answers": OrderedDict()}


def _process() -> ProcessPoolExecutor:
    """The process for what-if questions, started when somebody opens the page: it needs a second or two to load.
    ponytail: one worker process; more of them if readers ever queue."""
    with _apart["lock"]:
        if _apart["pool"] is None:
            _apart["pool"] = ProcessPoolExecutor(1, mp_context=multiprocessing.get_context("spawn"))
            _apart["pool"].submit(dp.sha, "load the engine")
        return _apart["pool"]


def _sensitivity(organization_id: str, base: dict, inputs: dict) -> dict:
    """About twenty plans for one answer. They are worked out in a process of their own, because Python has one core for all
    requests of a process: in here, four busy readers made every accounting request three times slower.
    The page asks for these cases and the reader then saves the same plan: both wait for one calculation. The key holds everything
    the cases depend on, limits and objective included. A calculation that failed is not kept."""
    key = dp.sha([organization_id, base["sha256"], inputs, dp.LIBRARY_SHA256, dp.dm.MODEL, dp.opt.SOLVER])
    pool, held, future = _process(), _apart["answers"], None
    try:
        with _apart["lock"]:
            future = held.get(key)
            if future is None:
                future = held[key] = pool.submit(dp.sensitivity, base, inputs)
            held.move_to_end(key)
            while len(held) > TABLES.size:
                held.popitem(last=False)
        return future.result()
    except Exception as e:
        with _apart["lock"]:
            if held.get(key) is future:
                held.pop(key, None)
            if isinstance(e, BrokenProcessPool) and _apart["pool"] is pool:
                _apart["pool"] = None  # start a new one next time
        if not isinstance(e, BrokenProcessPool):
            raise
        return dp.sensitivity(base, inputs)  # the worker was stopped from outside: answer from here


def _check(inputs: dict) -> None:
    limits = inputs["limits"]
    if not inputs["first_year"] <= limits["target_year"] < inputs["first_year"] + inputs["years"]:
        raise CodedError(422, "TARGET_YEAR_OUTSIDE_PLAN", "The target year must be one of the years of the plan")


def calculate(db, principal, inputs: dict) -> dict:
    """The scenario, worked out here. Stores nothing."""
    _need(principal, "read")
    _check(inputs)
    base, reused = baseline(db, principal, inputs["period_id"]), []

    def cached(plan):
        tables, hit = TABLES.get(TABLES.key(principal.organization_id, base, inputs), plan.tables)
        reused.append(hit)
        return tables

    result = dp.run(base, inputs, cached)
    return {**result, "result_sha256": dp.sha(result), "reused_combinations": bool(reused and reused[0]), "notice": NOTICE,
            "calculated_at": dt.datetime.now(dt.timezone.utc).isoformat()}


def sensitivity(db, principal, inputs: dict) -> dict:
    _need(principal, "read")
    _check(inputs)
    return {**_sensitivity(principal.organization_id, baseline(db, principal, inputs["period_id"]), inputs), "calculated_at": dt.datetime.now(dt.timezone.utc).isoformat()}


# --- versions -----------------------------------------------------------------------------------------

def _latest(db, principal, plan_key: str):
    return db.query(DecarbScenario).filter(DecarbScenario.organization_id == principal.organization_id, DecarbScenario.plan_key == plan_key) \
        .order_by(DecarbScenario.version.desc()).first()


def save(db, principal, name: str, inputs: dict, note=None, plan_key=None, base_version=None, result_sha256=None) -> DecarbScenario:
    """A new plan, or the next version of one. The figures are worked out here again and never taken from the request."""
    _need(principal, "write")
    _check(inputs)
    base = baseline(db, principal, inputs["period_id"])
    result = dp.run(base, inputs)
    if result["status"] != "OPTIMAL":
        raise CodedError(409, "PLAN_WITHOUT_RESULT", "There is no result to save: " + ", ".join(r["code"] for r in result["reasons"]))
    digest = dp.sha(result)
    if result_sha256 and result_sha256 != digest:
        raise CodedError(409, "PLAN_RESULT_CHANGED", "Records or assumptions changed since this result was shown; calculate it again")
    content = _jsonable({"notice": NOTICE, "baseline": base, "inputs": inputs, "result": result, "sensitivity": _sensitivity(principal.organization_id, base, inputs)})
    _serialize(db, principal)  # only now: nobody waits for the calculation
    before = _latest(db, principal, plan_key) if plan_key else None
    if plan_key and before is None:
        raise CodedError(404, "PLAN_NOT_FOUND", "This plan does not exist")
    if before and before.version != base_version:
        raise CodedError(409, "PLAN_CHANGED_MEANWHILE", f"Somebody saved version {before.version} of this plan. Load it before saving yours")
    row = DecarbScenario(
        organization_id=principal.organization_id, plan_key=plan_key or generate_uuid(), version=before.version + 1 if before else 1, name=name.strip(), note=note,
        period_id=inputs["period_id"], data_class="PLANNING_ONLY", data_origin=base["origin"], scenario_sha256=result["fingerprints"]["scenario"],
        result_sha256=digest, content=content, content_sha256=hashlib.sha256(canonical_json(content).encode()).hexdigest(), created_by=principal.sub)
    db.add(row)
    db.flush()
    audit(db, principal, "decarb_scenario.save", "decarb_scenario", row.id, {
        "plan_key": row.plan_key, "version": row.version, "scenario_sha256": row.scenario_sha256, "data_class": row.data_class})
    db.commit()
    return row


def brief(row: DecarbScenario, review=None) -> dict:
    r = row.content["result"]
    p = r["portfolio"]
    return {"id": row.id, "plan_key": row.plan_key, "version": row.version, "name": row.name, "note": row.note, "period_id": row.period_id,
            "data_class": row.data_class, "data_origin": row.data_origin, "created_by": row.created_by, "created_at": row.created_at,
            "scenario_sha256": row.scenario_sha256, "objective": row.content["inputs"]["objective"], "currency": r["currency"], "basis": r["basis"],
            "budget": row.content["inputs"]["limits"]["budget"], "evidence_status": r["evidence"]["status"],
            "summary": {k: p[k] for k in ("measures", "capex", "npv", "avoided_kg", "cost_per_tonne", "target_year")},
            "review": review and {k: getattr(review, k) for k in ("decision", "comment", "reviewed_by", "reviewed_at")}}


def listing(db, principal, limit: int, offset: int) -> dict:
    _need(principal, "read")
    q = db.query(DecarbScenario, DecarbReview).outerjoin(DecarbReview, (DecarbReview.scenario_id == DecarbScenario.id)
                                                         & (DecarbReview.organization_id == DecarbScenario.organization_id)) \
        .filter(DecarbScenario.organization_id == principal.organization_id)
    rows = q.order_by(DecarbScenario.created_at.desc(), DecarbScenario.id).limit(limit).offset(offset).all()
    return {"total": q.count(), "items": [brief(s, r) for s, r in rows]}


def _review_of(db, principal, scenario_id):
    return db.query(DecarbReview).filter(DecarbReview.organization_id == principal.organization_id, DecarbReview.scenario_id == scenario_id).first()


def detail(db, principal, scenario_id: str) -> dict:
    _need(principal, "read")
    row = _get(db, DecarbScenario, principal, scenario_id)
    now = baseline(db, principal, row.period_id)
    return {**brief(row, _review_of(db, principal, row.id)), "content_sha256": row.content_sha256, "result_sha256": row.result_sha256, **row.content,
            "base_year_changed": now["sha256"] != row.content["baseline"]["sha256"], "newest_version": _latest(db, principal, row.plan_key).version}


def verify(db, principal, scenario_id: str) -> dict:
    """Work the stored version out again from its own stored base year and assumptions."""
    _need(principal, "read")
    row = _get(db, DecarbScenario, principal, scenario_id)
    again = dp.run(row.content["baseline"], row.content["inputs"])
    intact = hashlib.sha256(canonical_json(row.content).encode()).hexdigest() == row.content_sha256
    same_program = again["fingerprints"]["library"] == row.content["result"]["fingerprints"]["library"] and all(
        again["fingerprints"][k] == row.content["result"]["fingerprints"][k] for k in ("model", "solver"))
    return {"id": row.id, "content_intact": intact, "same_program": same_program, "reproduced": dp.sha(again) == row.result_sha256,
            "stored_sha256": row.result_sha256, "recalculated_sha256": dp.sha(again)}


def review(db, principal, scenario_id: str, decision: str, comment: str) -> DecarbReview:
    """A second person states that the assumptions were looked at, or sends the version back. Nothing is approved for spending."""
    _need(principal, "review")
    row = _get(db, DecarbScenario, principal, scenario_id)
    _assert_independent_reviewer(db, principal, row.created_by, "plan")
    _serialize(db, principal)
    if _review_of(db, principal, row.id):
        raise CodedError(409, "PLAN_ALREADY_REVIEWED", "This version was already reviewed. Save a new version to have it looked at again")
    made = DecarbReview(organization_id=principal.organization_id, scenario_id=row.id, decision=decision, comment=comment.strip(),
                        prepared_by=row.created_by, reviewed_by=principal.sub)
    db.add(made)
    db.flush()
    audit(db, principal, "decarb_scenario.review", "decarb_scenario", row.id, {"decision": decision, "version": row.version})
    db.commit()
    return made


# --- export -------------------------------------------------------------------------------------------

def export(db, principal, scenario_id: str, fmt: str):
    """(text, sha256). Both formats start with the notice, and neither has the shape of an inventory export."""
    d = detail(db, principal, scenario_id)
    r, inputs, base = d["result"], d["inputs"], d["baseline"]
    head = {"document": "CARBONOS_PLANNING_SCENARIO", "data_class": "PLANNING_ONLY", "notice": NOTICE, "plan": d["name"], "version": d["version"],
            "plan_key": d["plan_key"], "scenario_sha256": d["scenario_sha256"], "result_sha256": d["result_sha256"], "content_sha256": d["content_sha256"],
            "data_origin": d["data_origin"], "evidence_status": d["evidence_status"], "review": d["review"], "created_by": d["created_by"], "created_at": d["created_at"]}
    if fmt == "json":
        text = json.dumps(_jsonable({**head, "baseline": base, "inputs": inputs, "result": r, "sensitivity": d["sensitivity"]}), ensure_ascii=False, indent=1)
    else:
        text = _csv(head, r, inputs, base, d["sensitivity"])
    return text, hashlib.sha256(text.encode()).hexdigest()


def _csv(head: dict, r: dict, inputs: dict, base: dict, cases: dict) -> str:
    out = io.StringIO()
    w, p, places = SafeCsvWriter(out), r["portfolio"], {s["id"]: s["name"] for s in base["sites"]}
    kinds = {c["id"]: c for c in r["candidates"]}
    show = lambda x: x["value"] if x["value"] is not None else x["reason"]
    block = lambda title, columns, rows: ([w.writerow([]), w.writerow([title]), w.writerow(columns)], [w.writerow(["" if v is None else v for v in row]) for row in rows])
    for k, v in head.items():
        w.writerow([k, json.dumps(_jsonable(v), ensure_ascii=False) if isinstance(v, dict) else "" if v is None else str(v)])
    block("PLANNING ESTIMATE", ["figure", "value", "unit"], [
        ["base_year", f"{base['period']['name']} ({base['status']})", ""], ["base_year_emissions", r["base_year_kg"] / 1000, f"tCO2e, Scope 1 and Scope 2 {r['basis']}-based"],
        ["investment", p["capex"], r["currency"]], ["replacements", p["replacements"], r["currency"]], ["net_present_value", p["npv"], f"{r['currency']}, real prices"],
        ["internal_rate_of_return", show(p["irr"]), "per year, real"], ["payback", show(p["payback"]), "years"], ["discounted_payback", show(p["discounted_payback"]), "years"],
        ["avoided_over_the_plan", p["avoided_kg"] / 1000, "tCO2e, modelled"], ["avoided_scope_1", p["avoided_scope1_kg"] / 1000, "tCO2e, modelled"],
        ["avoided_scope_2_location", p["avoided_scope2_location_kg"] / 1000, "tCO2e, modelled"],
        ["avoided_scope_2_market", None if p["avoided_scope2_market_kg"] is None else p["avoided_scope2_market_kg"] / 1000, "tCO2e, modelled; another view, never added"],
        ["cost_per_tonne", show(p["cost_per_tonne"]), f"{r['currency']} for 1 tCO2e, average over the plan"], ["scope_3", r["scope3"], ""], ["carbon_price", r["carbon_price"], ""]])
    alone = {x["id"]: x for x in r["curve"]["alone"]}
    step = {x["id"]: x for x in r["curve"]["in_portfolio"]}
    block("MEASURES", ["id", "measure", "facility", "order_year", "chosen", "eligible", "reasons", "avoided_alone_tco2e", "avoided_in_portfolio_tco2e", "investment", "cost_per_tonne_alone"], [
        [i, dp.KINDS.get(c["kind"], {}).get("name", c["kind"]), places.get(c["facility_id"]), inputs["first_year"] - 1 + c["order_year"], c.get("chosen", False), c["eligible"],
         "; ".join(x["code"] + (f" {x['key']}" if x.get("key") else "") for x in c["reasons"]), alone[i]["avoided_kg"] / 1000 if i in alone else None,
         step[i]["avoided_kg"] / 1000 if i in step else None, alone[i]["capex"] if i in alone else None, show(alone[i]["cost_per_tonne"]) if i in alone else None] for i, c in kinds.items()])
    block("YEARS", ["year", "reference_tco2e", "scenario_tco2e", "scope1_tco2e", "scope2_location_tco2e", "scope2_market_tco2e", "purchased_kwh", "solar_used_on_site_kwh",
                    "solar_exported_kwh", "solar_lost_kwh", "gas_m3"], [
        [y["year"], y["reference_kg"] / 1000, y["scenario_kg"] / 1000, y["scope1_kg"] / 1000, y["scope2_location_kg"] / 1000, None if y["scope2_market_kg"] is None else y["scope2_market_kg"] / 1000,
         y["purchased"], y["self_used"], y["exported"], y["lost"], y["gas_m3"]] for y in p["path"]])
    block("CASH FLOW (real prices)", ["moment", "investment", "replacement", "yearly", "net", "cumulative"], [[c[k] for k in ("moment", "investment", "replacement", "yearly", "net", "cumulative")] for c in p["cash"]])
    block("SENSITIVITY (cases, not probabilities)", ["assumption", "side", "net_present_value", "avoided_tco2e", "investment", "still_within_the_limits", "same_measures_best"], [
        [c["name"], c["side"], c["npv"], None if c["avoided_kg"] is None else c["avoided_kg"] / 1000, c["capex"], c["still_fits"], c["same_choice"]] for c in cases["cases"]])
    given = [(places.get(s, s), k, v) for s, values in inputs["sites"].items() for k, v in values.items()] + [("economy", k, v) for k, v in inputs["economy"].items()] \
        + [(m["id"], k, v) for m in inputs["measures"] for k, v in m["values"].items()]
    block("ASSUMPTIONS", ["where", "assumption", "value", "class_of_evidence", "source", "date"], [[a, k, v.get("value"), v.get("class"), v.get("source"), v.get("date")] for a, k, v in given])
    block("MEASUREMENT AND VERIFICATION PLAN (not started)", ["id", "option", "boundary", "instruments", "normalise", "baseline", "reporting", "interval"],
          [[m[k] for k in ("id", "option", "boundary", "instruments", "normalise", "baseline", "reporting", "interval")] for m in r["mv_plan"]])
    block("LIMITS", ["code"], [[x["code"]] for x in r["limitations"]])
    return out.getvalue()
