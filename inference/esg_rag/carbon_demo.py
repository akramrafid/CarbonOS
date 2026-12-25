"""
Two invented projects for a demonstration workspace, made through the same functions that people use.

Nothing is written around the rules: the demonstration's own people propose and decide, and the refusals in the answer are real refusals
of real attempts. The satellite scene is a genuine public observation. The projects, the units and the opinion are invented, and
because the workspace is an example no evidence in it can ever count.
"""
import datetime as dt

from . import carbon_ledger, carbon_outside, carbon_service as cs, compliance_demo, demo_seed, tenancy
from .auth import Principal
from .carbon_tables import CarbonProject
from .evidence_service import CodedError
from .geo_tables import GeoRecord
from .ledger import DomainError
from .ledger_models import Bill, Facility
from .models import ESGMembership

KEY = "example-coast-0001"
NOTE = "Invented for the demonstration."


def _refused(db, what, fn, *args) -> dict:
    try:
        fn(*args)
    except DomainError as e:
        db.rollback()
        return {"attempt": what, "refused": getattr(e, "code", None) or str(e.status)}
    return {"attempt": what, "refused": None}


def load(db, p) -> dict:
    if cs._all(db, p, CarbonProject, client_key=KEY).first():
        raise CodedError(409, "EXAMPLE_LOADED_ALREADY", "The example projects are here already")
    sub = db.query(ESGMembership).filter(ESGMembership.organization_id == p.organization_id, ESGMembership.role == "org_owner").first().user_sub
    roles = demo_seed.fixture()["people"]
    owner, writer, reviewer = (Principal(sub=demo_seed.subject(sub, x), organization_id=p.organization_id, role=roles[x], is_demo=True, is_platform_operator=False) for x in ("owner", "contributor", "reviewer"))
    outsider, before = compliance_demo.principal(sub, p.organization_id), dict(db.info.get(tenancy._KEY, {}))

    def act(who):
        tenancy.bind(db, user_sub=who.sub, organization_id=who.organization_id)
        return who

    def accept(row):
        cs.decide(db, act(reviewer), row.id, "ACCEPTED", NOTE)
        act(writer)
        return row

    try:
        return _load(db, act, accept, owner, writer, reviewer, outsider)
    finally:
        tenancy.bind(db, **before)


def _load(db, act, accept, owner, writer, reviewer, outsider) -> dict:
    act(writer)
    site = cs._all(db, writer, GeoRecord, kind="SITE").order_by(GeoRecord.created_at, GeoRecord.id).first()
    scene = cs._all(db, writer, GeoRecord, kind="SCENE").order_by(GeoRecord.created_at, GeoRecord.id).first()
    plant = cs._all(db, writer, Facility).order_by(Facility.created_at, Facility.id).first()
    bill = cs._all(db, writer, Bill, facility_id=plant.id, status="POSTED").order_by(Bill.created_at, Bill.id).first()
    day = dt.date.fromisoformat

    # 1. A belt of mangroves: a method that was read here, a real satellite picture, and gaps that stay visible.
    coast = cs.create(db, writer, {"name": "Shapla coastal belt (fictional)", "summary": f"{NOTE} Planting of mangroves along a tidal bank.", "category": "MANGROVE", "start_date": "2025-01-01", "end_date": None, "client_key": KEY,
                                   "participants": [{"name": "Shapla Textiles (fictional)", "role": "DEVELOPER"}, {"name": "Village committee (fictional)", "role": "COMMUNITY"}], "location": None, "site_id": site.record_key if site else None})
    accept(cs.Facts(db, writer, coast).one("PROJECT"))
    cs.step(db, writer, coast.id, "IN_PREPARATION", NOTE)
    picture = accept(cs.link(db, writer, coast.id, {"source": "GEO", "source_id": scene.id, "purpose": "MONITORING", "note": "A genuine public satellite picture of another place and use."})) if scene else None
    named = [picture.record_key] if picture else []
    checks = cs.cr.rules()["methods"]["VM0033-2.1"]["checks"]
    cs.assess(db, writer, coast.id, "METHOD", {"method_id": "VM0033-2.1", "answers": {c["id"]: {"value": c["expect"] if isinstance(c["expect"], bool) else c["expect"]["max"], "note": NOTE, "evidence": named if n == 0 else []}
                                                                                      for n, c in enumerate(checks[:3])}})
    cs.assess(db, writer, coast.id, "BASELINE", {"parts": {"HISTORY": {"text": f"{NOTE} The bank was bare since a storm.", "evidence": named}, "WITHOUT_PROJECT": {"text": f"{NOTE} It would stay bare.", "evidence": []}}})
    cs.assess(db, writer, coast.id, "RISK", {"risks": {"LAND_RIGHTS": {"text": f"{NOTE} The right to plant is not documented.", "plan": "Ask the land office for a written statement.", "evidence": []},
                                                       "REVERSAL": {"text": f"{NOTE} A cyclone can take the young trees.", "plan": None, "evidence": []}}, "rating": None})
    window = cs.period(db, writer, coast.id, {"name": "First period (example)", "first": day("2025-01-01"), "last": day("2025-12-31"), "plan": NOTE})
    cs.report(db, writer, coast.id, {"period_key": window.record_key, "text": f"{NOTE} No field measurement exists, so the report holds no figure.", "figures": []})
    action = cs.ask(db, act(reviewer), coast.id, {"title": "Land rights are not shown", "text": "Please add the document that gives the right to plant.", "severity": "MUST_FIX", "about_key": None})
    cs.declare_interest(db, reviewer, coast.id, False, NOTE)

    # 2. Solar panels, whose electricity bill is also used by the first project: found, and shown as a finding.
    act(writer)
    solar = cs.create(db, writer, {"name": "Shapla rooftop solar (fictional)", "summary": f"{NOTE} Solar panels on the spinning mill.", "category": "RENEWABLE_ENERGY", "facility_id": plant.id, "start_date": "2025-07-01", "end_date": None,
                                   "client_key": KEY + "-b", "participants": [{"name": "Shapla Textiles (fictional)", "role": "OWNER"}], "location": None, "site_id": None})
    accept(cs.Facts(db, writer, solar).one("PROJECT"))
    cs.assess(db, writer, solar.id, "METHOD", {"method_id": "VMR0017-1.0", "answers": {}})
    if bill:
        for project in (solar, coast):
            cs.link(db, writer, project.id, {"source": "BILL", "source_id": bill.id, "purpose": "MONITORING", "note": NOTE})

    # 3. Simulated units. Every number starts with SIM-, and the second use of a unit is refused.
    block = {"programme": "EXAMPLE PROGRAMME", "registry_reference": "SIM-PROJECT", "issuance_reference": "SIM-BLOCK-1", "prefix": "SIM-EXAMPLE", "suffix": "", "first_no": 1, "last_no": 1000, "quantity": 1000,
             "vintage_start": day("2025-01-01"), "vintage_end": day("2025-12-31"), "holder": "Shapla Textiles (fictional)", "client_key": "example-block-0001"}
    use = {"kind": "RETIRED", "first_no": 1, "last_no": 200, "effective_on": day("2026-06-30"), "counterpart": None, "reason": NOTE, "registry_reference": "SIM-RETIREMENT-1", "client_key": "example-entry-0001"}
    lot = carbon_ledger.propose_lot(db, writer, coast.id, block)
    tried = [_refused(db, "THE_AUTHOR_CONFIRMS", carbon_ledger.decide, db, act(owner_like(writer, reviewer)), "LOT", lot.id, "ACCEPTED", NOTE)]
    carbon_ledger.decide(db, act(reviewer), "LOT", lot.id, "ACCEPTED", NOTE)
    act(writer)
    entry = carbon_ledger.propose_entry(db, writer, lot.id, use)
    carbon_ledger.decide(db, act(reviewer), "ENTRY", entry.id, "ACCEPTED", NOTE)
    act(writer)
    tried.append(_refused(db, "THE_SAME_NUMBERS_AGAIN", carbon_ledger.propose_lot, db, act(writer), solar.id, {**block, "first_no": 500, "last_no": 1499, "client_key": "example-block-0002"}))
    tried.append(_refused(db, "THE_SAME_UNITS_AGAIN", carbon_ledger.propose_entry, db, act(writer), lot.id, {**use, "first_no": 100, "last_no": 300, "client_key": "example-entry-0002"}))
    tried.append(_refused(db, "A_STATEMENT_OF_AN_OUTSIDE_BODY", cs.outside, db, act(writer), coast.id, "STATEMENT", {}))

    # 4. A frozen file for the second organization of the demonstration, and its opinion.
    file = cs.freeze(db, act(writer), coast.id, "Project file (example)")
    made = {"projects": [coast.id, solar.id], "tried": tried, "open_correction": action.id, "notice": cs.DEMO}  # read now: the reviewer from outside cannot see these rows
    digest = file.content_sha256
    token = carbon_outside.invite(db, act(owner), coast.id, {"dossier_id": file.id, "reviewer_name": "Outside reviewer (fictional)", "reviewer_email": outsider.verified_email, "days": 30})["token"]
    grant = carbon_outside.answer(db, act(outsider), token, True)
    carbon_outside.opine(db, act(outsider), grant["id"], {"dossier_sha256": digest, "conclusion": "FINDINGS_OPEN", "comment": f"{NOTE} The file shows gaps and no evidence that counts.",
                                                         "findings": ["The right to plant is not documented.", "No field measurement exists."], "conflict": False, "interest": NOTE})
    return made


def owner_like(author, reviewer) -> Principal:
    """The author with the rights of a reviewer: rights alone do not let anybody decide about an own entry."""
    return Principal(sub=author.sub, organization_id=author.organization_id, role=reviewer.role, is_demo=True, is_platform_operator=False)
