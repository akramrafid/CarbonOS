"""
Carbon projects of one organization: what was stated, what has evidence, who decided, and what still blocks the next step.

* Records are versions. A decision belongs to one version and comes from a second person.
* Every assessment is worked out from the stored records when it is read. Nobody can type a verdict.
* An internal review is an internal review. "Validated" and "verified" exist only as statements of an outside body, recorded with its document.
* No function here returns an amount of reductions, removals or credits.
"""
import csv
import datetime as dt
import io
import json
import uuid
from collections import defaultdict

from sqlalchemy import func

from . import carbon_evidence as ce, carbon_integrity as ci, carbon_rules as cr, climate_series as cs, geo_shapes as gs
from .carbon_tables import CarbonEntry, CarbonEvent, CarbonGrant, CarbonLot, CarbonOpinion, CarbonProject, CarbonRecord
from .compliance_service import sha
from .evidence_service import CodedError
from .geo_tables import GeoRecord
from .ledger import SafeCsvWriter, _assert_independent_reviewer, _get, _jsonable, _need, _serialize, audit
from .ledger_models import ContractualInstrument, EvidenceDocument, Facility, ReportingPeriod, _now
from .models import ESGOrganization

NOTICE = ("CarbonOS is no carbon registry, no validation body and no issuer of credits. A project recorded here is not registered with any carbon standard, "
          "and an internal review is no validation and no verification.")
DEMO = "FICTIONAL DEMONSTRATION DATA. This project does not exist and no outside body has looked at it."
EXAMPLE = "FICTIONAL_DEMONSTRATION"
CORE = ("PROJECT", "METHOD", "BASELINE", "ADDITIONALITY", "RISK")  # fixed while somebody reviews them
ONE = CORE  # one series of versions for each project; every other kind may have several
FIELDS = ("DRAFT", "IN_PREPARATION")
OVER = ("WITHDRAWN", "CLOSED")
NEXT = {"DRAFT": ("IN_PREPARATION", "WITHDRAWN"), "IN_PREPARATION": ("UNDER_INTERNAL_REVIEW", "SUSPENDED", "WITHDRAWN"),
        "UNDER_INTERNAL_REVIEW": ("INTERNALLY_REVIEWED", "IN_PREPARATION", "SUSPENDED", "WITHDRAWN"), "INTERNALLY_REVIEWED": ("WITH_OUTSIDE_REVIEWER", "IN_PREPARATION", "SUSPENDED", "WITHDRAWN"),
        "WITH_OUTSIDE_REVIEWER": ("MONITORING", "IN_PREPARATION", "SUSPENDED", "WITHDRAWN"), "MONITORING": ("CLOSED", "SUSPENDED", "WITHDRAWN"), "SUSPENDED": ("IN_PREPARATION", "WITHDRAWN"),
        "WITHDRAWN": (), "CLOSED": ()}
REVIEWER_STEPS = ("INTERNALLY_REVIEWED",)
ADMIN_STEPS = ("WITHDRAWN", "CLOSED")
MOST_PROJECTS, MOST_RECORDS = 2000, 5000  # for an organization; for a project


# --- reading -----------------------------------------------------------------------------------------------------------

def _all(db, principal, model, **where):
    return db.query(model).filter(model.organization_id == principal.organization_id).filter_by(**where)


def project_of(db, principal, project_id) -> CarbonProject:
    return _get(db, CarbonProject, principal, project_id)


def newest(rows) -> list:
    out = {}
    for r in sorted(rows, key=lambda r: r.version):
        out[r.kind, r.record_key] = r
    return sorted(out.values(), key=lambda r: (r.created_at, r.id))


def stage_of(events) -> str:
    return next((e.code[3:] for e in reversed(events) if e.code.startswith("TO_")), "DRAFT")


def by_subject(events) -> dict:
    out = defaultdict(list)
    for e in events:
        out[e.subject_id].append(e)
    return out


def standing(events) -> str:
    """WAITING, ACCEPTED, RETURNED or VOIDED, from the decisions about one record, block or entry."""
    return said({e.code for e in events})


def said(codes) -> str:
    return next((c for c in ("VOIDED", "RETURNED", "ACCEPTED") if c in codes), "WAITING")


def _event_out(e) -> dict:
    return {k: getattr(e, k) for k in ("id", "seq", "subject", "subject_id", "code", "content", "evidence_id", "actor", "created_at")}


def brief(r, about=(), latest=True) -> dict:
    return {**{k: getattr(r, k) for k in ("id", "project_id", "kind", "record_key", "version", "title", "data_origin", "content_sha256", "created_by", "created_at")},
            "state": standing(about) if latest else "SUPERSEDED", "decisions": [_event_out(e) for e in about if e.code in ("ACCEPTED", "RETURNED")]}


def whole(principal) -> None:
    """For steps that compare all projects. Somebody who sees one facility would miss the other half of a clash."""
    if principal.facilities is not None:
        raise CodedError(403, "FACILITY_ACCESS_ONLY", "Your access is limited to single facilities")


def precise(principal) -> bool:
    """Who may see places: the rule of the Earth Observatory."""
    return principal.can("write") or principal.can("review")


def shown(principal, r) -> dict:
    """The content for this reader. Totals of the whole organization are not for people who are limited to facilities."""
    c = r.content
    if hidden(principal, r):
        return {**c, "figures": [], "label": None, "hidden": "FACILITY_ACCESS_ONLY"}
    if r.kind == "REPORT" and principal.facilities is not None:
        return {**c, "figures": [{**x, "value": None, "hidden": "FACILITY_ACCESS_ONLY"} if x["source"] in ce.WHOLE else x for x in c["figures"]]}
    if r.kind == "PROJECT" and not precise(principal):
        return {**c, "site_id": None, "location": None, "hidden": "LOCATION_PROTECTED"}
    if r.kind == "DOSSIER":
        if principal.facilities is not None:
            return {"title": c["title"], "hidden": "FACILITY_ACCESS_ONLY"}
        return {k: v for k, v in c.items() if k not in ("records", "history")} | {"records": len(c["records"])}
    return c


def hidden(principal, r) -> bool:
    return r.kind == "EVIDENCE" and principal.facilities is not None and r.content["source"] in ce.WHOLE


def row_out(principal, r, about=(), latest=True) -> dict:
    out = {**brief(r, about, latest), "content": shown(principal, r)}
    return {**out, "title": r.content["source"]} if hidden(principal, r) else out


# --- writing -----------------------------------------------------------------------------------------------------------

def say(db, principal, project_id, subject, subject_id, code, content=None, evidence_id=None) -> CarbonEvent:
    """One line in the history of a project. The caller holds the organization's lock and commits."""
    seq = None
    if project_id:
        seq = (db.query(func.max(CarbonEvent.seq)).filter(CarbonEvent.organization_id == principal.organization_id, CarbonEvent.project_id == project_id).scalar() or 0) + 1
    e = CarbonEvent(organization_id=principal.organization_id, project_id=project_id, seq=seq, subject=subject, subject_id=subject_id, code=code, content=_jsonable(content or {}), evidence_id=evidence_id, actor=principal.sub)
    db.add(e)
    db.flush()
    audit(db, principal, f"carbon_{subject.lower()}.{code.lower()}", f"carbon_{subject.lower()}", subject_id, {"project": project_id})
    return e


def save(db, principal, project, kind, title, content, key=None, base_version=None, client_key=None, permission="write", commit=True) -> CarbonRecord:
    """A new version. `base_version` is the version the person had on the screen; somebody else's newer one is not overwritten."""
    _need(principal, permission)
    _serialize(db, principal)
    if client_key:
        done = _all(db, principal, CarbonRecord, client_key=client_key).first()
        if done:
            if done.kind != kind or done.project_id != (project.id if project else None):
                raise CodedError(409, "KEY_USED_FOR_SOMETHING_ELSE", "This key was used for another record")
            return done  # the same request sent twice
    events = _all(db, principal, CarbonEvent, project_id=project.id).order_by(CarbonEvent.seq).all() if project else []
    stage = stage_of(events)
    if project and stage in OVER:
        raise CodedError(409, "PROJECT_IS_OVER", "This project was closed or withdrawn. Its records stay as they are")
    if kind in CORE and stage not in FIELDS:
        raise CodedError(409, "RECORDS_ARE_FIXED", "While the project is reviewed, its description and assessments stay fixed. Send it back to preparation first")
    if project and _all(db, principal, CarbonRecord, project_id=project.id).count() >= MOST_RECORDS:
        raise CodedError(409, "TOO_MANY_RECORDS", f"A project keeps at most {MOST_RECORDS} records")
    key = key or (project.id if kind in ONE else str(uuid.uuid4()))
    before = _all(db, principal, CarbonRecord, kind=kind, record_key=key).order_by(CarbonRecord.version.desc()).first()
    if before and before.project_id != (project.id if project else None):
        raise CodedError(404, "NOT_FOUND", "Not found")
    if (before.version if before else None) != base_version:
        raise CodedError(409, "RECORD_CHANGED_MEANWHILE", "Somebody saved a newer version. Load it before saving yours")
    content = _jsonable(content)
    r = CarbonRecord(organization_id=principal.organization_id, project_id=project.id if project else None, kind=kind, record_key=key, version=before.version + 1 if before else 1, title=title.strip()[:200],
                     data_origin=cs.data_origin(db, principal), content=content, content_sha256=sha(content), client_key=client_key, created_by=principal.sub)
    db.add(r)
    db.flush()
    audit(db, principal, f"carbon_{kind.lower()}.save", "carbon_record", r.id, {"project": r.project_id, "version": r.version, "sha256": r.content_sha256})
    if commit:
        db.commit()
    return r


def _checked_place(db, principal, data):
    if data.get("facility_id"):
        _get(db, Facility, principal, data["facility_id"])
    if data.get("site_id"):
        whole(principal)
        if _all(db, principal, GeoRecord, kind="SITE", record_key=data["site_id"]).first() is None:
            raise CodedError(404, "SITE_NOT_FOUND", "This site does not exist here")


def create(db, principal, data) -> CarbonProject:
    _need(principal, "write")
    if principal.facilities is not None and not data.get("facility_id"):
        raise CodedError(422, "FACILITY_NEEDED", "Choose one of your facilities")
    _checked_place(db, principal, data)
    _serialize(db, principal)
    key = data.pop("client_key", None)
    done = key and _all(db, principal, CarbonProject, client_key=key).first()
    if done:
        return done
    if _all(db, principal, CarbonProject).count() >= MOST_PROJECTS:
        raise CodedError(409, "TOO_MANY_PROJECTS", f"An organization keeps at most {MOST_PROJECTS} projects")
    p = CarbonProject(organization_id=principal.organization_id, facility_id=data.get("facility_id"), category=data["category"], data_origin=cs.data_origin(db, principal), client_key=key, created_by=principal.sub)
    db.add(p)
    db.flush()
    say(db, principal, p.id, "PROJECT", p.id, "TO_DRAFT")
    save(db, principal, p, "PROJECT", data["name"], {k: v for k, v in data.items() if k not in ("facility_id", "category")})
    return p


def update(db, principal, project_id, data, base_version) -> CarbonRecord:
    p = project_of(db, principal, project_id)
    _checked_place(db, principal, data)
    return save(db, principal, p, "PROJECT", data["name"], data, base_version=base_version)


def _own_evidence(db, principal, project, ids):
    """Evidence that is named in an assessment must be linked to the same project."""
    ids = {i for i in ids if i}
    if ids and _all(db, principal, CarbonRecord, project_id=project.id, kind="EVIDENCE").filter(CarbonRecord.record_key.in_(ids), CarbonRecord.version == 1).count() < len(ids):
        raise CodedError(422, "EVIDENCE_NOT_IN_PROJECT", "Link the evidence to this project first")


def _named(node) -> list:
    if isinstance(node, dict):
        return [i for k, v in node.items() for i in (v if k == "evidence" and isinstance(v, list) else [v] if k == "evidence_key" and v else _named(v))]
    return [i for v in node for i in _named(v)] if isinstance(node, list) else []


def assess(db, principal, project_id, kind, data, base_version=None) -> CarbonRecord:
    """METHOD, BASELINE, ADDITIONALITY or RISK: what people state, with the evidence they name. The verdict is worked out when it is read."""
    p = project_of(db, principal, project_id)
    if kind == "METHOD":
        method = cr.rules()["methods"].get(data["method_id"])
        if method is None:
            raise CodedError(422, "METHOD_NOT_KNOWN", "Choose a methodology of the catalogue")
        known = {c["id"] for c in method["checks"]}
        if set(data["answers"]) - known:
            raise CodedError(422, "CONDITION_NOT_KNOWN", "An answer belongs to no condition of this methodology")
        data = {**data, "rules_version": cr.rules()["version"]}
    _own_evidence(db, principal, p, _named(data))
    return save(db, principal, p, kind, {"METHOD": data.get("method_id")}.get(kind) or kind.capitalize(), data, base_version=base_version)


def period(db, principal, project_id, data, key=None, base_version=None, client_key=None) -> CarbonRecord:
    p = project_of(db, principal, project_id)
    _need(principal, "write")
    _serialize(db, principal)
    if key is None or base_version is not None:
        facts = Facts(db, principal, p)
        rows = [r for r in facts.periods() if r[0] != key]
        found = [f for f in ci.periods(rows + [(key or "NEW", data["first"], data["last"])], facts.start(), False) if f["level"] == ci.BLOCKS and (key or "NEW") in f["subjects"]]
        same = client_key and _all(db, principal, CarbonRecord, client_key=client_key).first()
        if found and not same:
            raise CodedError(409, found[0]["code"], {"PERIODS_OVERLAP": "This period shares days with another monitoring period of the project", "PERIOD_BEFORE_PROJECT_START": "This period begins before the project"}.get(found[0]["code"], "The period ends before it starts"))
    return save(db, principal, p, "PERIOD", data["name"], data, key=key, base_version=base_version, client_key=client_key)


def link(db, principal, project_id, data, client_key=None) -> CarbonRecord:
    """Evidence: a pointer to a record of another section. What it says and whether it may count is read there."""
    p = project_of(db, principal, project_id)
    _need(principal, "write")
    source = ce.resolve(db, principal, data["source"], data["source_id"], data.get("first"), data.get("last"))
    if p.facility_id and source["facility_id"] and source["facility_id"] != p.facility_id:
        raise CodedError(422, "EVIDENCE_OF_ANOTHER_FACILITY", "This record belongs to another facility than the project")
    content = {**source, "asked_first": data.get("first"), "asked_last": data.get("last"), "purpose": data["purpose"], "note": data.get("note"), "specialist": data.get("specialist"), "linked_at": _now()}
    return save(db, principal, p, "EVIDENCE", source["label"] or data["source"], content, client_key=client_key)


def decide(db, principal, record_id, decision, comment) -> dict:
    """A second person accepts one version or returns it. The database refuses the author."""
    _need(principal, "review")
    r = _get(db, CarbonRecord, principal, record_id)
    if r.kind == "DOSSIER":
        raise CodedError(409, "FILE_IS_NOT_DECIDED", "A frozen file is given to a reviewer. It is not accepted here")
    _assert_independent_reviewer(db, principal, r.created_by, "record")
    _serialize(db, principal)
    about = _all(db, principal, CarbonEvent, subject_id=r.id).all()
    if standing(about) != "WAITING":
        raise CodedError(409, "DECIDED_ALREADY", "Somebody decided about this version already")
    if _all(db, principal, CarbonRecord, kind=r.kind, record_key=r.record_key).filter(CarbonRecord.version > r.version).first():
        raise CodedError(409, "NOT_THE_NEWEST_VERSION", "A newer version exists. Decide about that one")
    if decision == "ACCEPTED" and r.kind == "EVIDENCE" and ce.changed(db, principal, r.content):
        raise CodedError(409, "SOURCE_CHANGED", "The source changed after it was linked. Link it again")
    say(db, principal, r.project_id, "RECORD", r.id, decision, {"comment": comment, "version": r.version, "sha256": r.content_sha256})
    db.commit()
    return record(db, principal, r.id)


def comment(db, principal, project_id, text, subject_id=None) -> None:
    p = project_of(db, principal, project_id)
    if not (principal.can("write") or principal.can("review")):
        _need(principal, "write")
    if subject_id:
        r = _get(db, CarbonRecord, principal, subject_id)
        if r.project_id != p.id:
            raise CodedError(404, "NOT_FOUND", "Not found")
    _serialize(db, principal)
    say(db, principal, p.id, "RECORD" if subject_id else "PROJECT", subject_id or p.id, "COMMENT", {"text": text})
    db.commit()


def declare_interest(db, principal, project_id, conflict, text) -> None:
    """Before somebody reviews a project they say whether they have an interest in it. A declared interest closes the review to them."""
    _need(principal, "review")
    p = project_of(db, principal, project_id)
    _serialize(db, principal)
    say(db, principal, p.id, "PROJECT", p.id, "INTEREST_DECLARED", {"conflict": conflict, "text": text})
    db.commit()


def assign(db, principal, project_id, person, task) -> None:
    from .models import ESGMembership
    _need(principal, "admin")
    p = project_of(db, principal, project_id)
    if db.query(ESGMembership).filter(ESGMembership.organization_id == principal.organization_id, ESGMembership.user_sub == person).first() is None:
        raise CodedError(422, "NOT_A_MEMBER", "This person is not a member of the organization")
    _serialize(db, principal)
    say(db, principal, p.id, "PROJECT", p.id, "ASSIGNED", {"person": person, "task": task})
    db.commit()


def ask(db, principal, project_id, data) -> CarbonRecord:
    """A reviewer asks for a correction. It stays open until an answer was accepted by somebody other than its author."""
    return save(db, principal, project_of(db, principal, project_id), "ACTION", data["title"], data, permission="review")


def answer(db, principal, project_id, data) -> CarbonRecord:
    p = project_of(db, principal, project_id)
    if _all(db, principal, CarbonRecord, project_id=p.id, kind="ACTION", record_key=data["action_key"]).first() is None:
        raise CodedError(404, "NOT_FOUND", "Not found")
    _own_evidence(db, principal, p, _named(data))
    return save(db, principal, p, "ANSWER", "Answer", data)


def outside(db, principal, project_id, kind, data) -> CarbonRecord:
    """STATEMENT: what a validation or verification body wrote. REFERENCE: the number of the project in a registry. Both need the body's own document,
    accepted by a second person, and neither exists for an example."""
    whole(principal)
    p = project_of(db, principal, project_id)
    _need(principal, "write")
    if p.data_origin == EXAMPLE:
        raise CodedError(409, "DEMONSTRATION_HAS_NO_OUTSIDE_BODY", "An example project has no outside statement and no registry number")
    doc = _get(db, EvidenceDocument, principal, data["evidence_id"])
    if doc.status != "APPROVED":
        raise CodedError(409, "PROOF_NOT_ACCEPTED", "The document of the outside body was not accepted by a second person yet")
    if kind == "REFERENCE":
        _serialize(db, principal)
        others = [(r.project_id, r.content["programme"], r.content["reference"]) for r in newest(_all(db, principal, CarbonRecord, kind="REFERENCE")) if r.project_id != p.id]
        if ci.references(others + [(p.id, data["programme"], data["reference"])]):
            raise CodedError(409, "REGISTRY_REFERENCE_USED_TWICE", "This registry number belongs to another project here")
    return save(db, principal, p, kind, data.get("body") or data["programme"], {**data, "document_sha256": doc.sha256})


# --- everything known about one project -----------------------------------------------------------------------------------

class Facts:
    """The records of one project, read once, and what follows from them."""

    def __init__(self, db, principal, project, records=None, events=None):
        self.db, self.principal, self.project = db, principal, project
        self.records = newest(records if records is not None else _all(db, principal, CarbonRecord, project_id=project.id).all())
        self.events = events if events is not None else _all(db, principal, CarbonEvent, project_id=project.id).order_by(CarbonEvent.seq).all()
        self.about = by_subject(self.events)
        self.stage = stage_of(self.events)
        self._usable = None

    def of(self, kind) -> list:
        return [r for r in self.records if r.kind == kind]

    def one(self, kind):
        return next(iter(self.of(kind)), None)

    def accepted(self, r) -> bool:
        return r is not None and standing(self.about.get(r.id, [])) == "ACCEPTED"

    def start(self):
        c = self.one("PROJECT")
        return dt.date.fromisoformat(c.content["start_date"]) if c and c.content.get("start_date") else None

    def periods(self) -> list:
        return [(r.record_key, dt.date.fromisoformat(r.content["first"]), dt.date.fromisoformat(r.content["last"])) for r in self.of("PERIOD") if standing(self.about.get(r.id, [])) != "RETURNED"]

    def usable(self) -> dict:
        """{key of the evidence: record} for what may count: fit, accepted by a second person, and its source still says the same."""
        if self._usable is None:
            rows = [r for r in self.of("EVIDENCE") if r.content["fitness"] == ce.USABLE and self.accepted(r)]
            with ce.loaded(self.db, self.principal, [r.content for r in rows]):
                self._usable = {r.record_key: r for r in rows if not ce.changed(self.db, self.principal, r.content)}
        return self._usable

    def backing(self, keys) -> dict:
        rows = [self.usable()[k] for k in keys or [] if k in self.usable()]
        return {"evidence": bool(rows), "specialist": any(r.content.get("specialist") for r in rows)}

    def method(self):
        r = self.one("METHOD")
        return r and cr.rules()["methods"].get(r.content["method_id"])

    def assessment(self, day) -> dict:
        r, method = self.one("METHOD"), self.method()
        answers = {k: {"value": a.get("value"), **self.backing(a.get("evidence"))} for k, a in (r.content["answers"] if r else {}).items()}
        start = self.start()
        return {"method_id": r.content["method_id"] if r else None, **cr.assess(method, self.project.category, answers, day), "deadlines": cr.deadlines(self.project.category, start, day) if start else [],
                "rules_version": cr.rules()["version"], "day": day}

    def additionality(self) -> dict:
        r = self.one("ADDITIONALITY")
        facts = {k: {**{n: s.get(n) for n in ("supports", "value")}, **self.backing(s.get("evidence"))} for k, s in (r.content["steps"] if r else {}).items()}
        return cr.additionality(self.method(), facts)

    def permanence(self) -> dict:
        r = self.one("RISK")
        rating = (r.content.get("rating") or None) if r else None
        return cr.permanence(self.method(), {**rating, **self.backing([rating.get("evidence_key")])} if rating else None)

    def baseline(self) -> dict:
        r = self.one("BASELINE")
        parts = {k: {"stated": bool((p or {}).get("text")), **self.backing((p or {}).get("evidence"))} for k, p in (r.content["parts"] if r else {}).items()}
        missing = [k for k in ("HISTORY", "WITHOUT_PROJECT", "RULES", "ALTERNATIVES") if not parts.get(k, {}).get("evidence")]
        return {"state": "NOT_EVALUATED" if not any(p["stated"] for p in parts.values()) else "EVIDENCE_GAPS" if missing else "REQUIRES_SPECIALIST_REVIEW", "missing": missing, "parts": parts}

    def risks(self) -> dict:
        """The eight kinds of risk: described, backed by evidence, or not looked at. No probability is worked out."""
        r = self.one("RISK")
        rows = (r.content.get("risks") or {}) if r else {}
        return {k: {"state": "NOT_ASSESSED" if not (rows.get(k) or {}).get("text") else "WITH_EVIDENCE" if self.backing(rows[k].get("evidence"))["evidence"] else "STATED_ONLY",
                    "text": (rows.get(k) or {}).get("text"), "plan": (rows.get(k) or {}).get("plan")} for k in RISKS}

    def open_actions(self) -> list:
        closed = {r.content["action_key"] for r in self.of("ANSWER") if self.accepted(r)}
        return [r for r in self.of("ACTION") if r.record_key not in closed]

    def outside_status(self) -> dict:
        found = {"VALIDATION": "NONE_RECORDED", "VERIFICATION": "NONE_RECORDED"}
        for r in self.of("STATEMENT"):
            if self.accepted(r):
                found[r.content["type"]] = f"STATEMENT_{r.content['result']}"
        return found


RISKS = ("ENVIRONMENT", "OPERATION", "GOVERNANCE", "LAND_RIGHTS", "DISCONTINUATION", "LEAKAGE", "REVERSAL", "MONITORING_GAP")


def findings_for(db, principal, projects=None, facts=None) -> list:
    """Everything that may be counted twice, over all projects this person can see."""
    projects = projects if projects is not None else _all(db, principal, CarbonProject).all()
    records, events = defaultdict(list), defaultdict(list)
    for r in _all(db, principal, CarbonRecord).filter(CarbonRecord.kind.in_(("PROJECT", "PERIOD", "EVIDENCE", "REFERENCE", "METHOD"))):
        records[r.project_id].append(r)
    for e in _all(db, principal, CarbonEvent).order_by(CarbonEvent.seq):
        events[e.project_id].append(e)
    known = {p.id: Facts(db, principal, p, records[p.id], events[p.id]) for p in projects}
    alive = {k: f for k, f in known.items() if f.stage != "WITHDRAWN"}
    out, day = [], lambda v: dt.date.fromisoformat(v) if v else None
    for f in alive.values():
        method = f.method()
        out += ci.periods(f.periods(), f.start(), bool(method and method["permanence"] == "RATING"))
    out += ci.references([(k, r.content["programme"], r.content["reference"]) for k, f in alive.items() for r in f.of("REFERENCE")])
    out += ci.evidence([{"id": r.id, "project": k, "source": r.content["source"], "source_id": r.content["source_id"], "sha256": r.content["sha256"], "first": day(r.content["first"]), "last": day(r.content["last"]),
                         "facility": r.content["facility_id"]} for k, f in alive.items() for r in f.of("EVIDENCE")])
    out += ci.same_place([(k, f.project.facility_id, f.project.category) for k, f in alive.items()])
    out += _places(db, principal, alive)
    out += _claims(db, principal, alive)
    owner = {**{k: k for k in known}, **{i: r.project_id for rows in records.values() for r in rows for i in (r.id, r.record_key)}, **dict(db.query(CarbonLot.id, CarbonLot.project_id).filter(CarbonLot.organization_id == principal.organization_id).tuples())}
    for f in out:
        f["projects"] = sorted({owner[s] for s in f["subjects"] if s in owner})
    return sorted(out, key=lambda f: ((ci.BLOCKS, ci.WARNING, ci.NOTE).index(f["level"]), f["code"], f["subjects"]))


def names(db, principal, findings) -> dict:
    """What the projects in these findings are called, for a person of this organization. Never part of a file that goes outside."""
    wanted = {p for f in findings for p in f.get("projects", ())}
    return {r.project_id: r.title for r in newest(_all(db, principal, CarbonRecord, kind="PROJECT").filter(CarbonRecord.project_id.in_(wanted)))} if wanted else {}


def _places(db, principal, facts) -> list:
    """Projects on the same ground, by the outlines of the Earth Observatory. The answer names projects, never a place."""
    if principal.facilities is not None:
        return []
    wanted = {k: f.one("PROJECT").content.get("site_id") for k, f in facts.items() if f.one("PROJECT") and f.one("PROJECT").content.get("site_id")}
    shapes = {}
    for r in _all(db, principal, GeoRecord, kind="SITE").filter(GeoRecord.record_key.in_(set(wanted.values()))).order_by(GeoRecord.version):
        shapes[r.record_key] = gs.read(r.content["geometry"])
    out, keys = [], sorted(wanted)
    for i, a in enumerate(keys):  # ponytail: every pair; a spatial index if an organization ever has thousands of outlines
        rest = {b: shapes[wanted[b]] for b in keys[i + 1:] if wanted[b] in shapes}
        for c in gs.conflicts(shapes[wanted[a]], rest) if wanted[a] in shapes else []:
            out.append(ci.finding("PROJECTS_ON_SAME_LAND" if c["kind"] == "SAME_LAND" else "PROJECT_OUTLINES_OVERLAP", ci.BLOCKS, a, c["key"], ha=round(c["ha"], 2)))
    return out


def _claims(db, principal, facts) -> list:
    lots = [x for x in _all(db, principal, CarbonLot) if x.project_id in facts]
    out = []
    for x in lots:
        f = facts[x.project_id]
        out += ci.vintage(x.id, x.vintage_start, x.vintage_end, [(a, b) for _, a, b in f.periods()])
    if not lots or principal.facilities is not None:
        return out
    gone = {e.subject_id for f in facts.values() for e in f.events if e.code in ("RETURNED", "VOIDED")}
    used = defaultdict(int)
    for e in _all(db, principal, CarbonEntry).filter(CarbonEntry.kind.in_(("TRANSFERRED", "RETIRED"))):
        if e.id not in gone:
            used[e.lot_id] += e.last_no - e.first_no + 1
    places = {i for i, in db.query(Facility.id).filter(Facility.organization_id == principal.organization_id)}
    inventory = [(p.id, places, p.start_date, p.end_date) for p in _all(db, principal, ReportingPeriod)]
    papers = [(c.id, c.facility_id, c.generation_start, c.generation_end) for c in _all(db, principal, ContractualInstrument) if c.status == "APPROVED"]
    energy = {k for k, f in facts.items() if f.project.category == "RENEWABLE_ENERGY"}
    return out + ci.claims([(x.id, facts[x.project_id].project.facility_id, x.vintage_start, x.vintage_end, used[x.id]) for x in lots if x.id not in gone], inventory, []) \
        + ci.claims([(x.id, facts[x.project_id].project.facility_id, x.vintage_start, x.vintage_end, 0) for x in lots if x.id not in gone and x.project_id in energy], [], papers)


def touching(findings, facts) -> list:
    """The findings that name this project, one of its records or one of its blocks."""
    ids = {facts.project.id} | {r.id for r in facts.records} | {r.record_key for r in facts.records} | {x for e in facts.events for x in (e.subject_id,) if e.subject in ("LOT", "ENTRY")}
    return [f for f in findings if ids & set(f["subjects"]) or facts.project.id in f["detail"].get("projects", [])]


def blockers(f, to, principal, findings, day) -> list:
    """Why a step is not possible now. Empty when it is."""
    out = []
    if to not in NEXT[f.stage]:
        return ["STEP_DOES_NOT_FOLLOW"]
    if to in ("SUSPENDED", "WITHDRAWN", "CLOSED") or to == "IN_PREPARATION" and f.stage != "DRAFT":
        return out
    if any(x["level"] == ci.BLOCKS for x in findings):
        out.append("INTEGRITY_FINDINGS_OPEN")
    if to == "IN_PREPARATION" and not f.accepted(f.one("PROJECT")):
        out.append("DESCRIPTION_NOT_ACCEPTED")
    if to == "UNDER_INTERNAL_REVIEW":
        out += [f"{k}_MISSING" for k in ("METHOD", "BASELINE", "ADDITIONALITY", "RISK") if f.one(k) is None]
        if f.method() and cr.state_on(f.method(), day) != "ACTIVE":
            out.append("METHOD_NOT_IN_FORCE")
        if not f.periods():
            out.append("PERIOD_MISSING")
    if to == "INTERNALLY_REVIEWED":
        if f.assessment(day)["verdict"] != "APPLICABLE":
            out.append("METHOD_NOT_SHOWN_TO_APPLY")
        if f.additionality()["state"] != "READY_FOR_OUTSIDE_REVIEW":
            out.append("ADDITIONALITY_NOT_SHOWN")
        if f.baseline()["missing"]:
            out.append("BASELINE_WITHOUT_EVIDENCE")
        if f.permanence()["state"] not in ("NO_STORAGE", "RATED_BY_OFFICIAL_TOOL"):
            out.append("PERMANENCE_NOT_RATED")
        if any(r["state"] == "NOT_ASSESSED" for r in f.risks().values()):
            out.append("RISKS_NOT_ASSESSED")
        out += [f"{k}_NOT_ACCEPTED" for k in CORE if not f.accepted(f.one(k))]
        if f.open_actions():
            out.append("CORRECTIONS_OPEN")
        said = [e for e in f.events if e.code == "INTEREST_DECLARED" and e.actor == principal.sub]
        if not said:
            out.append("INTEREST_NOT_DECLARED")
        elif said[-1].content["conflict"]:
            out.append("INTEREST_DECLARED")
    if to == "WITH_OUTSIDE_REVIEWER" and not _all(f.db, f.principal, CarbonGrant, project_id=f.project.id).filter(CarbonGrant.status.in_(("INVITED", "ACTIVE"))).first():
        out.append("NO_OUTSIDE_REVIEWER_INVITED")
    if to == "MONITORING" and f.outside_status()["VALIDATION"] != "STATEMENT_POSITIVE":
        out.append("NO_OUTSIDE_VALIDATION_RECORDED")
    return out


def _allowed_to(principal, to) -> bool:
    return principal.can("review") if to in REVIEWER_STEPS else principal.can("admin") if to in ADMIN_STEPS else principal.can("write") or principal.can("review")


def step(db, principal, project_id, to, reason, day=None) -> dict:
    whole(principal)
    p = project_of(db, principal, project_id)
    _need(principal, "review" if to in REVIEWER_STEPS else "admin" if to in ADMIN_STEPS else "write" if principal.can("write") else "review")
    _serialize(db, principal)
    f = Facts(db, principal, p)
    if to in REVIEWER_STEPS:
        for author in {p.created_by} | {r.created_by for r in f.records if r.kind in CORE}:
            _assert_independent_reviewer(db, principal, author, "project")
    why = blockers(f, to, principal, touching(findings_for(db, principal), f), day or _now().date())
    if why:
        raise CodedError(409, why[0], "This step is not possible yet: " + ", ".join(why))
    say(db, principal, p.id, "PROJECT", p.id, f"TO_{to}", {"from": f.stage, "reason": reason})
    db.commit()
    return detail(db, principal, p.id)


# --- what the pages show ----------------------------------------------------------------------------------------------------

def _evidence_out(f, r) -> dict:
    counts = r.record_key in f.usable()
    why = None if counts else r.content["fitness"] if r.content["fitness"] != ce.USABLE else "NOT_ACCEPTED_YET" if not f.accepted(r) else "SOURCE_CHANGED"
    return {**row_out(f.principal, r, f.about.get(r.id, [])), "counts": counts, "why_not": why}


def detail(db, principal, project_id, day=None) -> dict:
    _need(principal, "read")
    p, day = project_of(db, principal, project_id), day or _now().date()
    f = Facts(db, principal, p)
    findings = touching(findings_for(db, principal), f)
    rows = lambda kind: [row_out(principal, r, f.about.get(r.id, [])) for r in f.of(kind)]
    one = lambda kind: next(iter(rows(kind)), None)
    grants = _all(db, principal, CarbonGrant, project_id=p.id).order_by(CarbonGrant.invited_at).all() if principal.facilities is None else []
    said = db.query(CarbonOpinion).filter(CarbonOpinion.owner_organization_id == principal.organization_id, CarbonOpinion.project_id == p.id).order_by(CarbonOpinion.created_at).all() if principal.facilities is None else []
    return {"notice": NOTICE, "demonstration": DEMO if p.data_origin == EXAMPLE else None, "id": p.id, "facility_id": p.facility_id, "category": p.category, "data_origin": p.data_origin, "created_by": p.created_by, "created_at": p.created_at,
            "stage": f.stage, "steps": [{"to": to, "allowed": _allowed_to(principal, to) and principal.facilities is None, "blockers": blockers(f, to, principal, findings, day)} for to in NEXT[f.stage]],
            "project": one("PROJECT"), "method": one("METHOD"), "assessment": f.assessment(day), "baseline": {"record": one("BASELINE"), **f.baseline()}, "additionality": {"record": one("ADDITIONALITY"), **f.additionality()},
            "risk": {"record": one("RISK"), "rows": f.risks(), "permanence": f.permanence()}, "periods": rows("PERIOD"), "evidence": [_evidence_out(f, r) for r in f.of("EVIDENCE")], "reports": rows("REPORT"),
            "actions": [{**x, "open": any(o.id == x["id"] for o in f.open_actions())} for x in rows("ACTION")], "answers": rows("ANSWER"), "statements": rows("STATEMENT"), "references": rows("REFERENCE"), "scenarios": rows("SCENARIO"),
            "dossiers": rows("DOSSIER"), "outside": f.outside_status(), "findings": findings, "names": names(db, principal, findings), "grants": [grant_out(g) for g in grants], "opinions": [opinion_out(o) for o in said], "creditable_tco2e": None, "creditable_reason": "NOT_CALCULATED_HERE"}


def grant_out(g) -> dict:
    return {k: getattr(g, k) for k in ("id", "project_id", "dossier_id", "dossier_sha256", "owner_name", "title", "reviewer_name", "status", "data_origin", "expires_at", "invited_at", "accepted_at", "ended_at")}


def opinion_out(o) -> dict:
    return {**{k: getattr(o, k) for k in ("id", "grant_id", "dossier_id", "dossier_sha256", "version", "conclusion", "content", "content_sha256", "reviewer_name", "created_at")}, "intact": sha(o.content) == o.content_sha256,
            "is": "OPINION_OF_AN_OUTSIDE_PERSON_NOT_ACCREDITED_VERIFICATION"}


def portfolio(db, principal, search=None, category=None, stage=None, limit=50, offset=0) -> dict:
    """The list. One query for projects, one for descriptions, one for steps, whatever the number of projects."""
    _need(principal, "read")
    projects = _all(db, principal, CarbonProject).order_by(CarbonProject.created_at.desc(), CarbonProject.id).all()
    names, stages, count = {}, {}, defaultdict(int)
    for r in db.query(CarbonRecord.project_id, CarbonRecord.title, CarbonRecord.version).filter(CarbonRecord.organization_id == principal.organization_id, CarbonRecord.kind == "PROJECT").order_by(CarbonRecord.version):
        names[r.project_id] = r.title
    for e in db.query(CarbonEvent.project_id, CarbonEvent.code).filter(CarbonEvent.organization_id == principal.organization_id, CarbonEvent.code.like("TO!_%", escape="!")).order_by(CarbonEvent.seq):
        stages[e.project_id] = e.code[3:]
    for project_id, in db.query(CarbonRecord.project_id).filter(CarbonRecord.organization_id == principal.organization_id, CarbonRecord.kind == "EVIDENCE"):
        count[project_id] += 1
    wanted = (search or "").strip().casefold()
    hit = [p for p in projects if (not wanted or wanted in names.get(p.id, "").casefold()) and category in (None, p.category) and stage in (None, stages.get(p.id))]
    said = _all(db, principal, CarbonRecord, kind="STATEMENT").join(CarbonEvent, (CarbonEvent.organization_id == CarbonRecord.organization_id) & (CarbonEvent.subject_id == CarbonRecord.id)).filter(CarbonEvent.code == "ACCEPTED")
    validated = {r.project_id for r in said if (r.content["type"], r.content["result"]) == ("VALIDATION", "POSITIVE")}
    return {"notice": NOTICE, "data_origin": cs.data_origin(db, principal), "total": len(hit), "all": len(projects), "limit": limit, "offset": offset, "by_stage": {s: sum(stages.get(p.id) == s for p in projects) for s in NEXT},
            "validated_outside": len(validated), "items": [{"id": p.id, "name": names.get(p.id), "category": p.category, "facility_id": p.facility_id, "stage": stages.get(p.id), "evidence": count[p.id], "data_origin": p.data_origin, "created_at": p.created_at,
                                                            "outside_validation": p.id in validated} for p in hit[offset:offset + limit]]}


def record(db, principal, record_id) -> dict:
    _need(principal, "read")
    r = _get(db, CarbonRecord, principal, record_id)
    versions = _all(db, principal, CarbonRecord, kind=r.kind, record_key=r.record_key).order_by(CarbonRecord.version).all()
    about = by_subject(_all(db, principal, CarbonEvent).filter(CarbonEvent.subject_id.in_([v.id for v in versions])).order_by(CarbonEvent.created_at, CarbonEvent.seq).all())
    out = {**row_out(principal, r, about.get(r.id, []), versions[-1].id == r.id), "content_intact": sha(r.content) == r.content_sha256,
           "comments": [_event_out(e) for e in about.get(r.id, []) if e.code == "COMMENT"], "versions": [{"id": v.id, "version": v.version, "created_by": v.created_by, "created_at": v.created_at, "sha256": v.content_sha256} for v in versions]}
    if r.kind == "EVIDENCE":
        out["source_changed"] = ce.changed(db, principal, r.content)
    return out


def history(db, principal, project_id, limit=100, offset=0) -> dict:
    _need(principal, "read")
    p = project_of(db, principal, project_id)
    q = _all(db, principal, CarbonEvent, project_id=p.id)
    titles = {r.id: (r.kind, r.content["source"] if hidden(principal, r) else r.title, r.version) for r in _all(db, principal, CarbonRecord, project_id=p.id)}
    return {"total": q.count(), "items": [{**_event_out(e), "about": dict(zip(("kind", "title", "version"), titles.get(e.subject_id, (None, None, None))))} for e in q.order_by(CarbonEvent.seq.desc()).limit(limit).offset(offset)]}


# --- monitoring reports ----------------------------------------------------------------------------------------------------

def report(db, principal, project_id, data, base_version=None, key=None) -> CarbonRecord:
    """Figures are picked from linked evidence and copied by the service. Nobody can type one, and none of them is a reduction."""
    p = project_of(db, principal, project_id)
    f = Facts(db, principal, p)
    window = next((r for r in f.of("PERIOD") if r.record_key == data["period_key"]), None)
    if window is None:
        raise CodedError(422, "PERIOD_MISSING", "Choose a monitoring period of this project")
    linked, figures, picked = {r.record_key: r for r in f.of("EVIDENCE")}, [], []
    for want in data["figures"]:
        r = linked.get(want["evidence_key"])
        source = r and next((x for x in r.content["figures"] if x["key"] == want["figure"]), None)
        if source is None:
            raise CodedError(422, "FIGURE_NOT_IN_EVIDENCE", "A figure must come from evidence that is linked to this project")
        c = r.content
        if c["last"] and (c["last"] < window.content["first"] or c["first"] > window.content["last"]):
            raise CodedError(422, "EVIDENCE_OUTSIDE_PERIOD", "This evidence lies outside the monitoring period")
        counts = r.record_key in f.usable()
        figures.append({**source, "evidence_key": r.record_key, "evidence_id": r.id, "source": c["source"], "source_id": c["source_id"], "source_sha256": c["sha256"], "first": c["first"], "last": c["last"], "versions": c["versions"],
                        "counts": counts, "why_not": None if counts else c["fitness"] if c["fitness"] != ce.USABLE else "NOT_ACCEPTED_YET" if not f.accepted(r) else "SOURCE_CHANGED"})
        picked.append({"id": r.id, "project": p.id, "source": c["source"], "source_id": c["source_id"], "sha256": c["sha256"], "first": dt.date.fromisoformat(c["first"]) if c["first"] else None,
                       "last": dt.date.fromisoformat(c["last"]) if c["last"] else None, "facility": c["facility_id"], "key": want["figure"]})
    unique = list({(x["id"], x["key"]): x for x in picked}.values())
    if len(unique) < len(picked) or any(x["code"] in ("METER_AND_BILL_FOR_THE_SAME_TIME", "EVIDENCE_LISTED_TWICE") for x in ci.evidence(list({x["id"]: x for x in picked}.values()))):
        raise CodedError(409, "FIGURE_COUNTED_TWICE", "The same amount stands in this report twice, for example as meter reading and as bill. Keep one of them")
    method = f.one("METHOD")
    content = {"period_key": data["period_key"], "first": window.content["first"], "last": window.content["last"], "text": data["text"], "figures": figures, "method_id": method.content["method_id"] if method else None,
               "rules_version": cr.rules()["version"], "description_version": f.one("PROJECT").version, "gaps": sorted({x["why_not"] for x in figures if x["why_not"]} | ({"NO_FIGURES"} if not figures else set())),
               "reduction_tco2e": None, "reduction_reason": "NOT_CALCULATED_HERE", "notice": NOTICE}
    return save(db, principal, p, "REPORT", f"{window.title}", content, key=key, base_version=base_version)


def trace(db, principal, record_id) -> dict:
    """Follow every figure of a report back to its source of today."""
    _need(principal, "read")
    whole(principal)
    r = _get(db, CarbonRecord, principal, record_id)
    if r.kind != "REPORT":
        raise CodedError(422, "NOT_A_REPORT", "Only a monitoring report has figures to follow")
    out = []
    for x in r.content["figures"]:
        e = db.query(CarbonRecord).filter(CarbonRecord.organization_id == principal.organization_id, CarbonRecord.id == x["evidence_id"]).first()
        ok = e is not None and sha(e.content) == e.content_sha256 and any(y["key"] == x["key"] and y["value"] == x["value"] and y["unit"] == x["unit"] for y in e.content["figures"])
        out.append({"key": x["key"], "value": x["value"], "unit": x["unit"], "source": x["source"], "source_id": x["source_id"], "evidence_id": x["evidence_id"], "matches_evidence": ok, "source_unchanged": ok and not ce.changed(db, principal, e.content)})
    return {"report_intact": sha(r.content) == r.content_sha256, "figures": out, "all_good": sha(r.content) == r.content_sha256 and all(x["matches_evidence"] and x["source_unchanged"] for x in out)}


# --- the frozen file ----------------------------------------------------------------------------------------------------------

def freeze(db, principal, project_id, title) -> CarbonRecord:
    """Everything about a project as it is now, under one fingerprint. People are numbered, places and files stay here."""
    p = project_of(db, principal, project_id)
    _need(principal, "write")
    whole(principal)
    d = detail(db, principal, p.id)
    people = {}
    who = lambda sub: people.setdefault(sub, f"Person {len(people) + 1}")

    def clean(node):
        if isinstance(node, dict):
            return {k: who(v) if k in ("created_by", "actor", "person") and isinstance(v, str) else clean(v) for k, v in node.items() if k not in ("site_id", "location")}
        return [clean(v) for v in node] if isinstance(node, list) else node

    f = Facts(db, principal, p)
    records = [without_place({**brief(r, f.about.get(r.id, [])), "content": shown(principal, r)}) for r in f.records if r.kind not in ("DOSSIER", "SCENARIO")]
    org = db.get(ESGOrganization, principal.organization_id)
    content = {"document": "CarbonOS project file", "notice": NOTICE, "demonstration": d["demonstration"], "organization": org.name, "project": {k: d[k] for k in ("id", "category", "data_origin", "stage")}, "title": title,
               **{k: d[k] for k in ("assessment", "outside", "findings", "creditable_tco2e", "creditable_reason")}, "baseline": {k: d["baseline"][k] for k in ("state", "missing")}, "additionality": {k: d["additionality"][k] for k in ("state", "steps", "decided_by")},
               "risk": {k: d["risk"][k] for k in ("rows", "permanence")}, "evidence": [{k: e[k] for k in ("id", "title", "content_sha256", "counts", "why_not")} | {k: e["content"].get(k) for k in ("source", "sha256", "nature", "state", "first", "last")} for e in map(without_place, d["evidence"])],
               "gaps": gaps(d), "records": clean(_jsonable(records)), "history": clean(_jsonable([_event_out(e) for e in f.events])), "units": unit_summary(db, principal, p.id), "frozen_at": _now()}
    return save(db, principal, p, "DOSSIER", title, content)


def without_place(row) -> dict:
    """The title of a satellite or field record can name a plot or a person. The file goes to somebody outside."""
    if row["kind"] != "EVIDENCE" or row["content"]["source"] not in ("GEO", "FIELD"):
        return row
    return {**row, "title": row["content"]["source"], "content": {**row["content"], "label": None}}


def gaps(d) -> list:
    """What is still missing, as codes: the honest part of the file."""
    out = [f"METHOD_{d['assessment']['verdict']}"] if d["assessment"]["verdict"] != "APPLICABLE" else []
    if d["baseline"]["missing"]:
        out.append("BASELINE_WITHOUT_EVIDENCE")
    if d["additionality"]["state"] != "READY_FOR_OUTSIDE_REVIEW":
        out.append("ADDITIONALITY_NOT_SHOWN")
    if d["risk"]["permanence"]["state"] not in ("NO_STORAGE", "RATED_BY_OFFICIAL_TOOL"):
        out.append("PERMANENCE_NOT_RATED")
    out += [f"RISK_{k}_NOT_ASSESSED" for k, r in d["risk"]["rows"].items() if r["state"] == "NOT_ASSESSED"]
    if not any(e["counts"] for e in d["evidence"]):
        out.append("NO_EVIDENCE_COUNTS_YET")
    return out + (["CORRECTIONS_OPEN"] if any(a["open"] for a in d["actions"]) else []) + [f"NO_OUTSIDE_{k}" for k, v in d["outside"].items() if v == "NONE_RECORDED"]


def unit_summary(db, principal, project_id=None) -> dict:
    from . import carbon_ledger
    return carbon_ledger.summary(db, principal, project_id)


def export(db, principal, record_id, fmt) -> tuple:
    """(media type, file name, text) of a frozen file. The fingerprint in it is the one that was stored."""
    _need(principal, "read")
    r = _get(db, CarbonRecord, principal, record_id)
    if r.kind != "DOSSIER":
        raise CodedError(422, "NOT_A_FILE", "Only a frozen file can be exported")
    whole(principal)
    if not precise(principal):
        raise CodedError(403, "EXPORT_NOT_ALLOWED", "Files are exported by people who record or review evidence")
    if sha(r.content) != r.content_sha256:
        raise CodedError(409, "RECORD_DAMAGED", "The stored file does not match its fingerprint and is not given out")
    _serialize(db, principal)
    audit(db, principal, "carbon_dossier.export", "carbon_record", r.id, {"format": fmt, "sha256": r.content_sha256})
    db.commit()
    return file_text(r, fmt)


def file_text(r, fmt) -> tuple:
    c, name = r.content, f"carbonos-project-file-{r.content_sha256[:12]}"
    if fmt == "json":
        return "application/json", f"{name}.json", json.dumps({"content_sha256": r.content_sha256, "content": c}, ensure_ascii=False, indent=1)
    out = io.StringIO()
    w = SafeCsvWriter(out)
    for k in ("document", "notice", "demonstration", "organization", "title", "frozen_at"):
        if c.get(k):
            w.writerow([k, c[k]])
    w.writerow(["content_sha256", r.content_sha256])
    for name_, rows, columns in (("GAPS", [{"code": g} for g in c["gaps"]], ["code"]), ("FINDINGS", c["findings"], ["code", "level", "scope"]),
                                 ("CONDITIONS", c["assessment"]["conditions"], ["id", "result", "value"]), ("ADDITIONALITY", c["additionality"]["steps"], ["step", "result"]),
                                 ("EVIDENCE", c["evidence"], ["title", "source", "nature", "state", "first", "last", "counts", "why_not", "sha256"]),
                                 ("HISTORY", c["history"], ["seq", "code", "subject", "actor", "created_at"])):
        w.writerow([])
        w.writerow([name_])
        w.writerow(columns)
        for row in rows:
            w.writerow([row.get(k) for k in columns])
    return "text/csv", f"{name}.csv", out.getvalue()
