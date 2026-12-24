"""
Compliance work of one organization: what may apply, what supports it, what is missing, and versioned packages.

Statuses come from compliance_engine, figures from the ledger, and both are read here, never typed. Nothing in this module
writes to the ledger, submits anything to anybody or states that an organization complies.
"""
import csv
import hashlib
import io
import json
from collections import defaultdict

from . import cbam, climate_series as cs, compliance_engine as ce, footprint
from .compliance_tables import ComplianceRecord, ComplianceReview, SupplierDecision, SupplierRequest
from .evidence_service import CodedError
from .ledger import SafeCsvWriter, _assert_independent_reviewer, _get, _jsonable, _need, _serialize, audit, canonical_json, period_coverage
from .ledger_models import ActivityRecord, AuditEvent, CalculationLine, EvidenceDocument, Facility, ReportingPeriod
from .models import ESGOrganization
from .supplier_checks import quality

NOTICE = ("Prepared from records in CarbonOS to help a person write a report. It is not a filing, not a declaration, not legal advice and not assurance, "
          "and it does not state that the organization complies with any law or standard.")
DEMO = "FICTIONAL DEMONSTRATION DATA. The company, its suppliers and every figure are invented."
LIFECYCLE = {"METHODOLOGY_REVIEWED": (None,), "APPROVED": ("METHODOLOGY_REVIEWED",), "ACTIVE": ("APPROVED",),
             "SUPERSEDED": (None, "METHODOLOGY_REVIEWED", "APPROVED", "ACTIVE"), "WITHDRAWN": (None, "METHODOLOGY_REVIEWED", "APPROVED", "ACTIVE")}
HISTORY = ("compliance_record", "supplier_link", "supplier_request", "supplier_submission", "supplier_decision", "supplier_share")
CONFIDENTIAL_ROLES = ("org_owner", "esg_admin", "sustainability_controller")  # who may see what a supplier marked confidential


def sha(content) -> str:
    return hashlib.sha256(canonical_json(_jsonable(content)).encode()).hexdigest()


# --- versions and reviews ------------------------------------------------------------------------------

def _rows(db, principal, kind=None, **where):
    q = db.query(ComplianceRecord).filter(ComplianceRecord.organization_id == principal.organization_id)
    if kind:
        q = q.filter(ComplianceRecord.kind == kind)
    return q.filter_by(**where)


def _latest(db, principal, kind, key):
    return _rows(db, principal, kind, record_key=key).order_by(ComplianceRecord.version.desc()).first()


def _reviews(db, principal, ids) -> dict:
    out = defaultdict(list)
    if ids:
        for r in db.query(ComplianceReview).filter(ComplianceReview.organization_id == principal.organization_id,
                                                   ComplianceReview.record_id.in_(ids)).order_by(ComplianceReview.reviewed_at, ComplianceReview.id):
            out[r.record_id].append(r)
    return out


def _newest(db, principal, kind) -> dict:
    """{key: (newest version, its reviews)}"""
    rows = {}
    for r in _rows(db, principal, kind).order_by(ComplianceRecord.version):
        rows[r.record_key] = r
    reviews = _reviews(db, principal, [r.id for r in rows.values()])
    return {k: (r, reviews[r.id]) for k, r in rows.items()}


def _state(reviews):
    return reviews[-1].decision if reviews else None


def save(db, principal, kind, key, title, content, period_id=None, base_version=None, permission="write") -> ComplianceRecord:
    """The next version. base_version is what the person had open: somebody else's newer version is never overwritten."""
    _need(principal, permission)
    if period_id:
        _get(db, ReportingPeriod, principal, period_id)
    _serialize(db, principal)
    before = _latest(db, principal, kind, key)
    if (before.version if before else None) != base_version:
        raise CodedError(409, "RECORD_CHANGED_MEANWHILE", "Somebody saved a newer version. Load it before saving yours")
    content = _jsonable(content)
    row = ComplianceRecord(organization_id=principal.organization_id, kind=kind, record_key=key, version=before.version + 1 if before else 1, title=title.strip()[:200],
                           period_id=period_id, data_origin=cs.data_origin(db, principal), content=content, content_sha256=sha(content), created_by=principal.sub)
    db.add(row)
    db.flush()
    audit(db, principal, f"compliance_{kind.lower()}.save", "compliance_record", row.id, {"key": key, "version": row.version, "sha256": row.content_sha256})
    db.commit()
    return row


def brief(row, reviews=()) -> dict:
    return {**{k: getattr(row, k) for k in ("id", "kind", "record_key", "version", "title", "period_id", "data_origin", "content_sha256", "created_by", "created_at")},
            "state": _state(list(reviews)) or "NOT_REVIEWED",
            "reviews": [{k: getattr(r, k) for k in ("decision", "comment", "reviewed_by", "reviewed_at")} for r in reviews]}


def record(db, principal, record_id) -> dict:
    _need(principal, "read")
    row = _get(db, ComplianceRecord, principal, record_id)
    return {**brief(row, _reviews(db, principal, [row.id])[row.id]), "content": row.content, "content_intact": sha(row.content) == row.content_sha256}


def listing(db, principal, kind, limit, offset) -> dict:
    _need(principal, "read")
    q = _rows(db, principal, kind)
    rows = q.order_by(ComplianceRecord.created_at.desc(), ComplianceRecord.id).limit(limit).offset(offset).all()
    reviews = _reviews(db, principal, [r.id for r in rows])
    extra = lambda r: {"status": r.content.get("result", {}).get("status")} if r.kind in ("CBAM", "FOOTPRINT") else {}
    return {"total": q.count(), "items": [{**brief(r, reviews[r.id]), **extra(r)} for r in rows]}


def review(db, principal, record_id, decision, comment) -> dict:
    """A second person's statement about one version. A source moves through its own steps; everything else is reviewed or returned."""
    _need(principal, "review")
    row = _get(db, ComplianceRecord, principal, record_id)
    _assert_independent_reviewer(db, principal, row.created_by, "record")
    _serialize(db, principal)
    done = _reviews(db, principal, [row.id])[row.id]
    if _latest(db, principal, row.kind, row.record_key).id != row.id:
        raise CodedError(409, "NOT_THE_NEWEST_VERSION", "A newer version exists. Review that one")
    if row.kind == "SOURCE":
        if decision not in LIFECYCLE or _state(done) not in LIFECYCLE[decision]:
            raise CodedError(409, "SOURCE_STEP_NOT_ALLOWED", "A source is checked, then approved by another person, then made active")
        if decision == "APPROVED" and done[-1].reviewed_by == principal.sub:
            raise CodedError(403, "TWO_PEOPLE_NEEDED", "The person who checked the method cannot also approve the source")
    elif decision not in ("REVIEWED", "RETURNED"):
        raise CodedError(422, "DECISION_NOT_ALLOWED", "Choose reviewed or returned")
    elif done:
        raise CodedError(409, "ALREADY_REVIEWED", "This version was already reviewed. Save a new version to have it looked at again")
    db.add(ComplianceReview(organization_id=principal.organization_id, record_id=row.id, decision=decision, comment=comment.strip(), prepared_by=row.created_by,
                            reviewed_by=principal.sub))
    audit(db, principal, f"compliance_{row.kind.lower()}.review", "compliance_record", row.id, {"decision": decision, "version": row.version})
    db.commit()
    return record(db, principal, row.id)


# --- sources -------------------------------------------------------------------------------------------

def sources(db, principal) -> dict:
    """The shipped registry, with the state each source has in this organization."""
    _need(principal, "read")
    cat, own = ce.catalogue(), _newest(db, principal, "SOURCE")
    items = []
    for sid in [*cat["sources"], *(k for k in own if k not in cat["sources"])]:
        row, reviews = own.get(sid, (None, []))
        shipped = cat["sources"].get(sid)
        items.append({**(shipped or row.content), "id": sid, "shipped": shipped is not None, "used_by": sorted({r["framework"] for r in cat["requirements"] if r["source"] == sid}),
                      "record": brief(row, reviews) if row else None, "state": _state(reviews) or (shipped["state"] if shipped else "DRAFT")})
    return {**cat["registry"], "items": items}


def save_source(db, principal, source_id, data, base_version=None):
    """A source as this organization uses it: a copy of the registry entry, or its own entry or newer version."""
    shipped = ce.catalogue()["sources"].get(source_id)
    given = {k: v for k, v in (data or {}).items() if v is not None}
    if not shipped and not {"title", "publisher", "identifier"} <= set(given):
        raise CodedError(422, "SOURCE_INCOMPLETE", "A new source needs a title, a publisher and an identifier")
    content = {**{k: v for k, v in (shipped or {}).items() if k != "state"}, **given, "id": source_id, "content_stored": False}
    return save(db, principal, "SOURCE", source_id, content["title"], content, base_version=base_version)


# --- what the ledger offers ----------------------------------------------------------------------------

def _run_of(db, principal, period):
    rates = cs.Rates(db, principal)
    return rates.runs.get(period.id), rates.problem.get(period.id)


def ledger_state(db, principal, period) -> dict:
    """State of each piece of ledger information for a period, from its valid calculation. No figure is worked out here."""
    run, problem = _run_of(db, principal, period)
    names = ("scope1", "scope2_location", "scope2_market", "scope3", "gases", "energy", "base_year", "consolidation", "methods")
    grid = {"approved_grid_factor": {"state": "BLOCKED", "detail": "GRID_FACTOR_NOT_APPROVED"}}
    if run is None:
        return {**{n: {"state": "MISSING" if problem == "NO_CALCULATION" else "BLOCKED", "detail": problem} for n in names}, **grid}
    late = period_coverage(db, principal, period.id)["missing"]
    basis = {"calculation_run_id": run.id, "locked": period.status == "LOCKED"}
    whole = {**basis, "state": "PARTIAL", "detail": "MONTHS_MISSING", "months": late} if late else {**basis, "state": "MET"}
    kg = lambda v: None if v is None else float(v)
    base = run.base_year or {}
    three = (run.scope3 or {}).get("status") == "INCLUDED"
    return {"scope1": {**whole, "kg": kg(run.scope1_kg)}, "scope2_location": {**whole, "kg": kg(run.scope2_location_kg)},
            "scope2_market": {**whole, "kg": kg(run.scope2_market_kg)} if run.scope2_market_kg is not None else {"state": "BLOCKED", "detail": "MARKET_INPUTS_MISSING"},
            "scope3": {**basis, "state": "MET", "kg": kg(run.scope3_kg)} if three else {"state": "MISSING", "detail": "NO_SCOPE3_RECORDS"},
            "gases": {"state": "BLOCKED", "detail": "GAS_SPLIT_NOT_CALCULATED"},  # the ledger adds up CO2e and keeps no total for each gas
            "energy": whole if run.energy else {"state": "BLOCKED", "detail": "ENERGY_NOT_CALCULATED"},
            "base_year": {**basis, "state": "MET"} if base.get("policy") else {"state": "MISSING", "detail": "NO_BASE_YEAR"},
            "consolidation": {**basis, "state": "MET", "value": run.boundary_method}, "methods": {**basis, "state": "MET", "value": run.methodology_version, "gwp_basis": run.gwp_basis}, **grid}


def _context(db, principal, period_id):
    period = _get(db, ReportingPeriod, principal, period_id) if period_id else None
    profile, seen = _newest(db, principal, "PROFILE").get("organization", (None, []))
    said = profile.content if profile else {}
    ctx = {"facts": said.get("facts") or {}, "fact_reasons": said.get("reasons") or {}, "profile_reviewed": _state(seen) == "REVIEWED", "period": None, "ledger": {}, "documents": [], "records": {},
           "sources": {k: _state(r) for k, (_, r) in _newest(db, principal, "SOURCE").items()}}
    if period:
        documents = db.query(EvidenceDocument).filter(EvidenceDocument.organization_id == principal.organization_id).order_by(EvidenceDocument.created_at, EvidenceDocument.id)
        ctx.update(period={"id": period.id, "name": period.name, "start_date": period.start_date, "end_date": period.end_date, "status": period.status, "revision": period.revision},
                   ledger=ledger_state(db, principal, period),
                   documents=[{"id": d.id, "type": d.document_type, "status": d.status, "period_start": d.period_start, "period_end": d.period_end, "filename": d.filename, "sha256": d.sha256}
                              for d in documents])
        made = [(r, v) for r, v in _newest(db, principal, "CBAM").values() if r.period_id == period.id]
        if made:
            row, reviews = made[-1]
            ok = row.content["result"]["status"] == "CALCULATED"
            ctx["records"]["CBAM"] = {"state": "BLOCKED" if not ok else "MET" if _state(reviews) == "REVIEWED" else "UNREVIEWED", "record_id": row.id}
    answers = {k: v for k, v in _newest(db, principal, "ANSWER").items() if period and v[0].period_id == period.id}
    return ctx, answers, (profile, seen)


def _evaluate(ctx, answers, framework, publication_date) -> list:
    when = ce.timing(framework, ctx["period"], publication_date)
    out, period_id = [], ctx["period"] and ctx["period"]["id"]
    for req in framework["requirements"]:
        row, reviews = answers.get(f"{period_id}/{req['id']}", (None, []))
        gone = ctx["sources"].get(req["source"]) in ("WITHDRAWN", "SUPERSEDED")
        state = {"REVIEWED": "REVIEWED", "RETURNED": "RETURNED"}.get(_state(reviews), "WAITING") if row else None
        found = ce.evaluate({**req, "verified": req["verified"] and not gone}, when, {**ctx, "answer": row.content if row else None, "answer_review": state})
        out.append({**{k: req[k] for k in ("ref", "title", "title_bn", "group", "duty", "addressee", "source", "provision", "page", "verified")}, "framework": framework["id"],
                    "framework_version": framework["version"], **found, "answer": {**brief(row, reviews), "content": row.content} if row else None})
    return out


def _publication(profile):
    return (profile.content.get("publication_date") if profile else None)


def overview(db, principal, period_id=None) -> dict:
    """Every framework with its timing and counts, the profile, and the worklist."""
    _need(principal, "read")
    cat = ce.catalogue()
    ctx, answers, (profile, seen) = _context(db, principal, period_id)
    frameworks, work = [], []
    for f in cat["by_framework"].values():
        rows = _evaluate(ctx, answers, f, _publication(profile))
        frameworks.append({**{k: f[k] for k in ("id", "family", "version", "name", "name_bn", "note", "note_bn", "kind", "sources", "start", "end")},
                           "timing": ce.timing(f, ctx["period"], _publication(profile)), "summary": ce.summary(rows)})
        work += [{k: r[k] for k in ("id", "framework", "ref", "title", "title_bn", "duty", "addressee", "class", "action", "missing", "responsible", "review", "applicability", "justification")}
                 for r in rows if r["class"] not in ("SUPPORTED", "NOT_APPLICABLE")]
    order = ("LEGAL_DUTY", "OPERATOR_DATA", "CONTRACT_REQUEST", "BUYER_REQUEST", "VOLUNTARY_STANDARD", "IMPORTER_DUTY", "UNCLEAR", "POLICY_OBJECTIVE")
    work.sort(key=lambda r: (order.index(r["duty"]), r["class"] == "SOURCE_NOT_VERIFIED"))
    said = profile.content if profile else {}
    return {"notice": NOTICE, "period": ctx["period"], "frameworks": frameworks, "worklist": work, "ledger": ctx["ledger"], "facts": cat["facts"], "fields": cat["fields"], "data_origin": cs.data_origin(db, principal),
            "catalogue": {"version": cat["version"], **cat["registry"]}, "profile": {**brief(profile, seen), "content": said} if profile else None,
            "bd_categories": ce.bd_categories(said.get("processes") or {}), "documents": ctx["documents"]}


def matrix(db, principal, framework_id, period_id) -> dict:
    _need(principal, "read")
    framework = ce.catalogue()["by_framework"].get(framework_id)
    if framework is None:
        raise CodedError(404, "FRAMEWORK_NOT_SUPPORTED", "This framework or version is not in the registry")
    ctx, answers, (profile, _) = _context(db, principal, period_id)
    rows = _evaluate(ctx, answers, framework, _publication(profile))
    used = ce.catalogue()["sources"]
    return {"notice": NOTICE, "framework": {k: v for k, v in framework.items() if k != "requirements"}, "timing": ce.timing(framework, ctx["period"], _publication(profile)), "period": ctx["period"],
            "requirements": rows, "summary": ce.summary(rows), "sources": [used[s] for s in framework["sources"]], "ledger": ctx["ledger"]}


# --- statements a person makes --------------------------------------------------------------------------

def save_profile(db, principal, data, base_version=None):
    unknown = set(data["facts"]) - set(ce.catalogue()["facts"])
    if unknown:
        raise CodedError(422, "FACT_UNKNOWN", f"Unknown statement: {sorted(unknown)[0]}")
    lacking = [f for f, v in data["facts"].items() if v is not None and not (data["reasons"].get(f) or "").strip()]
    if lacking:
        raise CodedError(422, "REASON_NEEDED", f"Give a reason for: {lacking[0]}")
    return save(db, principal, "PROFILE", "organization", "Profile", data, base_version=base_version)


def save_answer(db, principal, requirement_id, period_id, data, base_version=None):
    req = next((r for r in ce.catalogue()["requirements"] if r["id"] == requirement_id), None)
    if req is None:
        raise CodedError(404, "REQUIREMENT_UNKNOWN", "This requirement is not in the registry")
    allowed = {n.split(":")[1] for n in req["needs"] if n.startswith("entry:")}
    if set(data["fields"]) - allowed:
        raise CodedError(422, "FIELD_UNKNOWN", f"This requirement has no field '{sorted(set(data['fields']) - allowed)[0]}'")
    if data["applicability"] == "NOT_APPLICABLE" and not (data.get("justification") or "").strip():
        raise CodedError(422, "JUSTIFICATION_NEEDED", "Say why this requirement does not apply")
    for d in data["documents"]:
        _get(db, EvidenceDocument, principal, d)
    return save(db, principal, "ANSWER", f"{period_id}/{requirement_id}", req["ref"], {**data, "requirement_id": requirement_id, "framework": req["framework"]}, period_id, base_version)


# --- CBAM data and product footprints --------------------------------------------------------------------

def cbam_calculate(db, principal, data) -> dict:
    _need(principal, "read")
    return _jsonable(cbam.calculate(_jsonable(data)))


def _facility_emissions(db, principal, data) -> dict:
    """Fill in what the ledger has for the facility stages. A typed facility total is never used."""
    period = _get(db, ReportingPeriod, principal, data["period_id"])
    _get(db, Facility, principal, data["facility_id"])
    run, problem = _run_of(db, principal, period)
    kg = defaultdict(float)
    if run:
        kinds = dict(db.query(CalculationLine.activity_id, ActivityRecord.activity_type).join(ActivityRecord, ActivityRecord.id == CalculationLine.activity_id)
                     .filter(CalculationLine.organization_id == principal.organization_id, CalculationLine.run_id == run.id))
        for l in db.query(CalculationLine).filter(CalculationLine.organization_id == principal.organization_id, CalculationLine.run_id == run.id,
                                                  CalculationLine.facility_id == data["facility_id"], CalculationLine.method.in_(("direct", data.get("basis") or "location"))):
            kg[kinds[l.activity_id]] += float(l.emissions_kg)
    stages = []
    for s in data["stages"]:
        if s["kind"] == "facility":
            types = s.get("activity_types") or []
            s = {**s, "facility_kg": sum(kg[t] for t in types) if types and all(t in kg for t in types) else None}
        stages.append(s)
    return {**data, "stages": stages, "facility_types": sorted(kg), "calculation_run_id": run.id if run else None, "input_sha256": run.input_sha256 if run else None, "ledger_problem": problem,
            "period": {"name": period.name, "start_date": period.start_date, "end_date": period.end_date}}


def footprint_calculate(db, principal, data) -> dict:
    _need(principal, "read")
    filled = _facility_emissions(db, principal, data)
    result = footprint.calculate(filled)
    if filled["ledger_problem"]:
        result["problems"].append({"code": filled["ledger_problem"], "field": "facility_kg"})
        result["status"] = "NOT_CALCULABLE"
    return _jsonable({**result, "calculation_run_id": filled["calculation_run_id"], "input_sha256": filled["input_sha256"], "facility_types": filled["facility_types"]})


def save_calculation(db, principal, kind, key, title, period_id, inputs, base_version=None):
    """Inputs and result as one version. The result is worked out here again and never taken from the request."""
    work = cbam_calculate if kind == "CBAM" else footprint_calculate
    if kind == "FOOTPRINT" and inputs["period_id"] != period_id:
        raise CodedError(422, "PERIOD_DIFFERS", "The footprint belongs to another reporting period")
    return save(db, principal, kind, key, title, {"inputs": inputs, "result": work(db, principal, inputs)}, period_id, base_version)


# --- packages -------------------------------------------------------------------------------------------

def _supplier_lines(db, principal, period_id) -> dict:
    """Accepted supplier lines for the package. What a supplier marked confidential stays out and is counted."""
    rows = db.query(SupplierDecision, SupplierRequest).join(SupplierRequest, (SupplierRequest.id == SupplierDecision.request_id) & (SupplierRequest.organization_id == SupplierDecision.organization_id)) \
        .filter(SupplierDecision.organization_id == principal.organization_id, SupplierDecision.decision == "ACCEPTED", SupplierRequest.period_id == period_id).order_by(SupplierDecision.decided_at)
    lines, withheld = [], 0
    for d, r in rows:
        if d.confidential:
            withheld += len(d.accepted)
            continue
        lines += [{"request": r.title, "submission_sha256": d.submission_sha256, "version": d.submission_version, **l} for l in d.accepted]
    return {"lines": lines, "withheld_as_confidential": withheld, "quality": quality([], lines), "statement": "Claims of suppliers that a reviewer accepted for use. They are not verified by a third party unless a line says so."}


def create_package(db, principal, framework_id, period_id, title, include_emissions=True, base_version=None) -> ComplianceRecord:
    """Freeze the present state of one framework for one period. Open points come first, so no reader can miss them."""
    _need(principal, "write")
    m = matrix(db, principal, framework_id, period_id)
    if m["period"] is None:
        raise CodedError(422, "PERIOD_MISSING", "Choose a reporting period")
    if m["timing"]["state"] in ("ENDED", "NOT_YET", "DATE_MISSING"):
        raise CodedError(409, f"FRAMEWORK_{m['timing']['state']}", "This version of the framework does not apply to the dates of this report")
    org = db.get(ESGOrganization, principal.organization_id)
    documents = {d["id"]: d for d in _context(db, principal, period_id)[0]["documents"]}
    used = sorted({i for r in m["requirements"] for n in r["needs"] for i in n.get("documents") or []})
    keep = ("ref", "title", "provision", "page", "source", "verified", "duty", "addressee", "applicability", "class", "action", "missing", "valid_to", "review", "responsible", "justification")
    rows = [{**{k: r[k] for k in keep}, "answer": r["answer"] and {"version": r["answer"]["version"], "sha256": r["answer"]["content_sha256"], "state": r["answer"]["state"],
             **{k: r["answer"]["content"].get(k) for k in ("applicability", "justification", "fields", "documents")}}} for r in m["requirements"]]
    unresolved = [{k: r[k] for k in ("ref", "title", "class", "missing", "action")} for r in rows if r["class"] not in ("SUPPORTED", "NOT_APPLICABLE")]
    numbers = {k: v for k, v in m["ledger"].items() if k in ("scope1", "scope2_location", "scope2_market", "scope3")}
    run, _ = _run_of(db, principal, _get(db, ReportingPeriod, principal, period_id))
    made = {}
    for kind in ("CBAM", "FOOTPRINT"):
        made[kind.lower()] = [{**{k: brief(r, v)[k] for k in ("id", "version", "title", "content_sha256", "state")}, "status": r.content["result"]["status"]}
                              for r, v in _newest(db, principal, kind).values() if r.period_id == period_id]
    demo = cs.data_origin(db, principal) == "FICTIONAL_DEMONSTRATION"
    content = {
        "document": "CARBONOS_COMPLIANCE_PREPARATION", "notice": NOTICE, **({"demonstration": DEMO} if demo else {}),
        "status": "DRAFT_WITH_OPEN_POINTS" if unresolved else "DRAFT_FOR_REVIEW", "unresolved": unresolved,
        "organization": {"name": org.name}, "facilities": [{"name": f.name} for f in db.query(Facility).filter(Facility.organization_id == principal.organization_id).order_by(Facility.name)],
        "period": m["period"], "framework": {k: m["framework"][k] for k in ("id", "family", "version", "name", "note")}, "timing": m["timing"], "summary": m["summary"], "requirements": rows,
        "sources": [{k: s[k] for k in ("id", "title", "identifier", "version", "publisher", "effective", "url", "sha256", "retrieved", "read", "state")} for s in m["sources"]],
        "catalogue_version": ce.catalogue()["version"],
        "emissions": {"included": include_emissions, **({"figures_kg_co2e": {k: v.get("kg") for k, v in numbers.items()}, "states": {k: v["state"] for k, v in numbers.items()},
                                                         "uncertainty": run.uncertainty and {k: v for k, v in run.uncertainty.items() if k != "by_facility"} if run else None,
                                                         "methodology_version": run.methodology_version if run else None, "calculation_run_id": run.id if run else None,
                                                         "input_sha256": run.input_sha256 if run else None} if include_emissions else {})},
        "evidence": [{k: documents[i][k] for k in ("id", "type", "filename", "sha256", "status", "period_start", "period_end")} for i in used if i in documents],
        "supplier_data": _supplier_lines(db, principal, period_id), "calculations": made,
        "limitations": ["No outside person has reviewed this package.", "The descriptions of requirements are short summaries. The published text of the standard or law decides.",
                        "Emissions for each greenhouse gas on its own are not calculated.", "Bangla legal texts were read by machine and by a non-lawyer.",
                        "Accepted supplier figures are claims unless a line names a third-party verification."]}
    return save(db, principal, "PACKAGE", f"{period_id}/{framework_id}", title, content, period_id, base_version)


def export(db, principal, record_id, fmt):
    """(text, sha256, row). The stored version, never the present state."""
    d = record(db, principal, record_id)
    if d["kind"] not in ("PACKAGE", "CBAM", "FOOTPRINT"):
        raise CodedError(404, "NOT_EXPORTABLE", "Only packages and calculations can be exported")
    head = {"title": d["title"], "version": d["version"], "content_sha256": d["content_sha256"], "review_state": d["state"], "reviews": d["reviews"], "created_by": d["created_by"], "created_at": d["created_at"], "data_origin": d["data_origin"]}
    c = d["content"] if d["kind"] == "PACKAGE" else {
        "document": "CARBONOS_CBAM_SUPPORTING_DATA" if d["kind"] == "CBAM" else "CARBONOS_PRODUCT_FOOTPRINT_PREPARATION",
        "notice": NOTICE + (" It is supporting data for an EU importer and not a CBAM declaration; an accredited verifier has not checked it." if d["kind"] == "CBAM"
                            else " It claims no conformity with ISO 14067 or any other footprint standard."),
        **({"demonstration": DEMO} if d["data_origin"] == "FICTIONAL_DEMONSTRATION" else {}), **d["content"]}
    if fmt == "json":
        text = json.dumps(_jsonable({**{k: c[k] for k in ("document", "notice", "demonstration", "status", "unresolved") if k in c}, "version": head, **c}), ensure_ascii=False, indent=1)
    else:
        text = _csv(head, c, d["kind"])
    audit(db, principal, "compliance_record.export", "compliance_record", d["id"], {"format": fmt, "version": d["version"]})
    db.commit()
    return text, hashlib.sha256(text.encode()).hexdigest(), d


def _csv(head, c, kind) -> str:
    out = io.StringIO()
    w = SafeCsvWriter(out)
    for k in ("document", "notice", "demonstration", "status"):
        if k in c:
            w.writerow([k, c[k]])
    for k in ("title", "version", "content_sha256", "review_state", "data_origin", "created_by", "created_at"):
        w.writerow([k, str(head[k])])
    flat = lambda v: json.dumps(v, ensure_ascii=False) if isinstance(v, (dict, list)) else v

    def table(name, rows, columns):
        w.writerow([])
        w.writerow([name, len(rows)])
        w.writerow(columns)
        for r in rows:
            w.writerow([flat(r.get(x)) for x in columns])
    if kind == "PACKAGE":
        w.writerow(["framework", c["framework"]["name"], c["framework"]["version"]])
        w.writerow(["period", c["period"]["name"], str(c["period"]["start_date"]), str(c["period"]["end_date"])])
        table("OPEN POINTS", c["unresolved"], ["ref", "title", "class", "missing", "action"])
        table("REQUIREMENTS", c["requirements"], ["ref", "title", "applicability", "class", "review", "missing", "provision", "page", "source", "duty", "addressee", "valid_to", "responsible"])
        if c["emissions"]["included"]:
            table("EMISSIONS kg CO2e", [{"name": k, "kg": v, "state": c["emissions"]["states"][k]} for k, v in c["emissions"]["figures_kg_co2e"].items()], ["name", "kg", "state"])
        table("EVIDENCE", c["evidence"], ["type", "filename", "sha256", "status", "period_start", "period_end"])
        table("SOURCES", c["sources"], ["id", "title", "identifier", "effective", "url", "sha256", "read", "state"])
        table("SUPPLIER LINES", c["supplier_data"]["lines"], ["request", "item", "product", "amount", "unit", "emissions_kg", "verification", "submission_sha256"])
        w.writerow(["supplier lines withheld as confidential", c["supplier_data"]["withheld_as_confidential"]])
        table("LIMITATIONS", [{"text": t} for t in c["limitations"]], ["text"])
    else:
        r = c["result"]
        w.writerow(["result", r["status"]])
        table("OPEN POINTS", r["problems"], ["code", "process", "good", "precursor", "stage", "field"])
        table("RESULT", r.get("goods") or r.get("rows") or [], ["good", "cn", "tonnes", "direct", "indirect", "specific", "embedded_t", "default_share_pct"] if kind == "CBAM"
              else ["stage", "kind", "kg", "part_pct", "share_pct", "rule", "evidence"])
    return out.getvalue()


def history(db, principal, limit, offset) -> dict:
    """Who did what in this area, newest first, from the organization's audit chain."""
    _need(principal, "review")
    q = db.query(AuditEvent).filter(AuditEvent.organization_id == principal.organization_id, AuditEvent.entity_type.in_(HISTORY))
    rows = q.order_by(AuditEvent.id.desc()).limit(limit).offset(offset).all()
    return {"total": q.count(), "items": [{"id": e.id, "at": e.created_at, "actor": e.actor_sub, "action": e.action, "entity_type": e.entity_type, "entity_id": e.entity_id, "data": e.data} for e in rows]}
