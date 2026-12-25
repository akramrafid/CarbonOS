"""
The demonstration workspace: a fictional company, loaded from demo_fixture/ through the same service functions a
customer uses. Roles, separate reviewer, append-only audit trail, factor approval, bill reading and period locking
all apply, so the demonstration cannot show something the product would refuse.

demo_fixture/SHA256SUMS pins every file. A changed file stops the demonstration instead of showing unknown data.
"""
import calendar
import datetime as dt
import hashlib
import io
import json
import shutil
import time
from decimal import Decimal
from functools import lru_cache
from pathlib import Path

import yaml
from sqlalchemy import select

from . import bill_extract, bill_profiles, bill_service, compliance_demo, document_store, esg_metrics, evidence_service, factor_service, geo_service, ledger, tenancy
from .auth import Principal
from .database import Base, EsgBase
from .ledger_models import (ActivityRecord, Bill, BillParameter, BillProfile, EvidenceDocument,
                            Scope3Record)
from .models import ESGChunk, ESGDocument, ESGMembership, ESGOrganization, generate_uuid

FIXTURE_DIR = Path(__file__).resolve().parent / "demo_fixture"


class FixtureError(RuntimeError):
    pass


@lru_cache(maxsize=1)
def fixture() -> dict:
    """The dataset, after every file matched its pinned checksum."""
    sums = (FIXTURE_DIR / "SHA256SUMS").read_bytes()
    for line in sums.decode().splitlines():
        want, name = line.split(maxsplit=1)
        if hashlib.sha256((FIXTURE_DIR / name).read_bytes()).hexdigest() != want:
            raise FixtureError(f"Demonstration file {name} does not match SHA256SUMS")
    data = json.loads((FIXTURE_DIR / "fixture.json").read_text(encoding="utf-8"))
    return {**data, "sha256": hashlib.sha256(sums).hexdigest()}


def dataset() -> dict:
    f = fixture()
    return {"id": f["dataset"], "version": f["version"], "sha256": f["sha256"], "notice": f["notice"]}


def live_bill() -> dict:
    """The one bill the presenter uploads."""
    return next(b for b in fixture()["bills"] if b.get("upload_live"))


def seeded_bill_count() -> int:
    return sum(1 for b in fixture()["bills"] if not b.get("upload_live"))


@lru_cache(maxsize=None)
def _bill_document(name: str):
    data = (FIXTURE_DIR / "bills" / name).read_bytes()
    return data, bill_extract.document_from_pdf(io.BytesIO(data), max_pages=1, auto_ocr=False)


@lru_cache(maxsize=1)
def _parameter_yaml() -> str:
    """Only the parameters the two demonstration layouts use, taken from the repository catalogue."""
    layouts = yaml.safe_load((FIXTURE_DIR / "bill_profiles.yaml").read_text(encoding="utf-8"))
    used = {f["key"] for p in layouts["profiles"] for f in p["fields"]}
    catalogue = yaml.safe_load((bill_profiles.PROFILE_DIR / "parameters.yaml").read_text(encoding="utf-8"))
    catalogue["parameters"] = [p for p in catalogue["parameters"] if p["key"] in used]
    return yaml.safe_dump(catalogue, allow_unicode=True)


def subject(sub: str, person: str) -> str:
    return sub if person == "owner" else f"{sub}-{person}"


def _month_end(month: str) -> dt.date:
    y, m = int(month[:4]), int(month[5:])
    return dt.date(y, m, calendar.monthrange(y, m)[1])


def _dates(data: dict) -> dict:
    return {k: dt.date.fromisoformat(v) if k.endswith(("_date", "valid_from", "valid_to")) and v else v
            for k, v in data.items()}


def seed_demo_organization(db, sub: str, org_id: str = None) -> dict:
    """Load the fixture for one visitor. All or nothing: the services' commits become flushes until the end.

    With org_id, the workspace is replaced in the same transaction. Everybody else sees the old content until the new
    one is complete, and a load that fails leaves the old content and its files in place.

    A new workspace is unknown to everybody until it is returned. On SQLite, which has one writer, it is therefore stored in
    pieces, so that other people's saves come in between. What a failed load has stored is removed again.
    """
    fx = fixture()
    db.commit()
    pieces = org_id is None and db.get_bind().dialect.name == "sqlite"
    db.commit = _in_pieces(db) if pieces else db.flush  # ponytail: instance override, so 400 service calls share few transactions
    files = document_store.get_tenant_dir(org_id) if org_id else None
    aside = files.with_name(f"{files.name}.replaced") if files else None
    try:
        if org_id:
            compliance_demo.remove(db, org_id, _delete_rows)
            _delete_rows(db, org_id)
            shutil.rmtree(aside, ignore_errors=True)
            if files.is_dir():
                files.rename(aside)
        summary = _seed(db, fx, sub, org_id)
        del db.commit
        db.commit()
    except BaseException:
        vars(db).pop("commit", None)
        db.rollback()
        if files and aside.is_dir():
            shutil.rmtree(files, ignore_errors=True)
            aside.rename(files)
        if pieces:
            for left in db.scalars(select(ESGOrganization.id).where(ESGOrganization.is_demo.is_(True), ESGOrganization.created_by_sub == sub)).all():
                clean_demo_organization(db, left)
        raise
    if aside:
        shutil.rmtree(aside, ignore_errors=True)
    return summary


def _in_pieces(db, hold=0.3, gap=0.12):
    """A commit that stores for real when the writer was held for `hold` seconds, and then lets others in. A waiting connection of SQLite looks
    again every 100 ms at the latest, so the gap is a little longer."""
    since = [time.monotonic()]

    def commit():
        db.flush()
        if time.monotonic() - since[0] > hold:
            type(db).commit(db)
            time.sleep(gap)
            since[0] = time.monotonic()
    return commit


def _seed(db, fx: dict, sub: str, org_id) -> dict:
    org = db.get(ESGOrganization, org_id) if org_id else None
    if org is None:
        org = ESGOrganization(id=generate_uuid(), name=fx["organization"], is_demo=True, created_by_sub=sub)
        tenancy.enter(db, org.id)
        db.add(org)
    elif not org.is_demo:
        raise FixtureError("Demonstration data never goes into a real organization")
    org.name = fx["organization"]
    db.flush()
    who = {}
    for person, role in fx["people"].items():
        db.add(ESGMembership(organization_id=org.id, user_sub=subject(sub, person), role=role))
        who[person] = Principal(sub=subject(sub, person), organization_id=org.id, role=role, is_demo=True,
                                is_platform_operator=False)
    db.flush()
    owner, steward, contributor, reviewer = (who[k] for k in ("owner", "steward", "contributor", "reviewer"))

    entity = ledger.create_legal_entity(db, owner, dict(fx["legal_entity"]))
    facilities = {}
    for f in fx["facilities"]:
        data = {k: v for k, v in f.items() if k != "key"}
        data.update(legal_entity_id=entity.id, equity_share_pct=Decimal(f["equity_share_pct"]))
        facilities[f["key"]] = ledger.create_facility(db, owner, data).id
    periods = {}
    for p in fx["periods"]:
        data = _dates({k: v for k, v in p.items() if k not in ("key", "lock")})
        periods[p["key"]] = ledger.create_period(db, owner, data)

    for f in fx["factors"]:
        factor = factor_service.create_factor(db, owner, _dates(dict(f)))
        factor_service.approve_factor(db, steward, factor.id)
    for row in bill_service.load_parameters(db, owner, _parameter_yaml()):
        bill_service.approve_definition(db, steward, BillParameter, row.id)
    layouts = (FIXTURE_DIR / "bill_profiles.yaml").read_text(encoding="utf-8")
    for row in bill_service.load_profiles(db, owner, layouts):
        bill_service.approve_definition(db, steward, BillProfile, row.id)
    for c in fx["gas_certificates"]:
        cert = ledger.create_gas_certificate(db, contributor, _certificate(c, facilities))
        ledger.approve_gas_certificate(db, reviewer, cert.id)
    for e in fx["equipment"]:
        unit = ledger.create_equipment(db, owner, {"facility_id": facilities[e["facility"]], "equipment_ref": e["equipment_ref"],
                                                   "kind": e["kind"], "description": e["description"]})
        ledger.create_equipment_event(db, contributor, unit.id, {
            "event_type": "install", "event_date": dt.date.fromisoformat(e["install"]["event_date"]),
            "refrigerant": e["install"]["refrigerant"], "charge_kg": Decimal(e["install"]["charge_kg"])})

    def period_of(day: dt.date):
        return next(p for p in periods.values() if p.start_date <= day <= p.end_date)

    def finish(rec, state, comment=None):
        if state == "DRAFT":
            return
        ledger.submit_activity(db, contributor, rec.id)
        if state != "SUBMITTED":
            ledger.review_activity(db, reviewer, rec.id, state == "APPROVED", comment)

    billed = {(b["facility"], b["kind"], b["month"]) for b in fx["bills"]}
    kinds = {"electricity": "electricity", "natural_gas": "gas"}
    for series in fx["monthly"]:
        for month, value in series["values"].items():
            if value is None or (series["facility"], kinds.get(series["type"]), month) in billed:
                continue
            start = dt.date.fromisoformat(f"{month}-01")
            rec, _ = ledger.create_activity(db, contributor, {
                "facility_id": facilities[series["facility"]], "period_id": period_of(start).id,
                "activity_type": series["type"], "quantity": Decimal(value), "unit": series["unit"],
                "activity_start": start, "activity_end": _month_end(month), "meter_ref": series["meter_ref"],
                "source_type": "manual",
                "source_ref": f"{series['source']} {month} (fictional, figures only)",
                "data_quality": series["data_quality"]})
            finish(rec, fx["monthly_exceptions"].get(f"{series['facility']}/{series['type']}/{month}", "APPROVED"))

    for a in fx["other_activities"]:
        start, end = dt.date.fromisoformat(a["start"]), dt.date.fromisoformat(a["end"])
        data = {"facility_id": facilities[a["facility"]], "period_id": period_of(start).id, "activity_type": a["type"],
                "unit": a["unit"], "activity_start": start, "activity_end": end, "source_ref": f"{a['source_ref']} (fictional)",
                "source_type": "manual", "data_quality": a["data_quality"], "quantity": Decimal(a.get("quantity", "0"))}
        for key in ("meter_ref", "refrigerant"):
            if a.get(key):
                data[key] = a[key]
        if a.get("mass_balance"):
            data["mass_balance"] = {k: Decimal(v) for k, v in a["mass_balance"].items()}
        rec, _ = ledger.create_activity(db, contributor, data)
        finish(rec, a["state"], a.get("comment"))

    for b in fx["bills"]:
        if b.get("upload_live"):
            continue
        content, document = _bill_document(b["file"])
        digest = hashlib.sha256(content).hexdigest()
        bill = bill_service.create_bill(db, contributor, facilities[b["facility"]], document, f"{digest}_{b['file']}", evidence={
            "origin": "demo_dataset", "media_type": "application/pdf", "size_bytes": len(content),
            "file_status": "RETAINED" if document_store.is_retention_enabled() else "NOT_RETAINED"})
        if document_store.is_retention_enabled():
            document_store.save_document(org.id, content, digest)
            bill_service.log_document_retention(db, contributor, bill.id, digest)
        for v in bill_service.bill_detail(db, contributor, bill.id)["values"]:
            if v.status == "extracted":
                bill_service.review_value(db, contributor, v.id, "confirm")
        for rec in bill_service.post_bill(db, contributor, bill.id, period_of(dt.date.fromisoformat(f"{b['month']}-01")).id):
            finish(rec, "APPROVED")
        evidence_service.decide(db, reviewer, db.scalar(select(EvidenceDocument.id).where(EvidenceDocument.bill_id == bill.id)),
                                "approve", None)

    for s in fx["scope3"]:
        data = {k: v for k, v in s.items() if k not in ("period", "facility", "state")}
        data.update(period_id=periods[s["period"]].id, facility_id=facilities.get(s["facility"]),
                    quantity=Decimal(s["quantity"]), factor_kgco2e_per_unit=Decimal(s["factor_kgco2e_per_unit"]))
        rec = ledger.create_scope3_record(db, contributor, data)
        ledger.submit_scope3_record(db, contributor, rec.id)
        ledger.review_scope3_record(db, reviewer, rec.id, True, None)
    for m in fx["metrics"]:
        obs, _ = esg_metrics.create_observation(db, contributor, {
            "period_id": periods[m["period"]].id, "facility_id": facilities.get(m["facility"]), "metric_key": m["metric_key"],
            "dimensions": m["dimensions"], "value": Decimal(m["value"]), "evidence_ref": m["evidence_ref"]})
        esg_metrics.submit_observation(db, contributor, obs.id)
        esg_metrics.review_observation(db, reviewer, obs.id, True, None)

    for p in fx["periods"]:
        run = ledger.calculate_period(db, contributor, periods[p["key"]].id)
        if p["lock"]:
            ledger.lock_period(db, reviewer, periods[p["key"]].id, run.id)
    compliance_demo.seed(db, sub, owner, contributor, reviewer)
    geo_service.seed_demo(db, contributor, reviewer)

    return {"organization_id": org.id, "organization_name": org.name, "sub": sub, "facilities": facilities,
            "periods": {k: p.id for k, p in periods.items()}, "live_bill": live_bill_summary(facilities),
            "state_sha256": state_sha256(db, org.id)}


def _certificate(c: dict, facilities: dict) -> dict:
    data = _dates({k: v for k, v in c.items() if k != "facility"})
    for key in ("gcv", "ncv_to_gcv", "uncertainty_pct"):
        data[key] = Decimal(c[key])
    return {**data, "facility_id": facilities[c["facility"]]}


def live_bill_summary(facilities: dict) -> dict:
    b = live_bill()
    return {"filename": b["file"], "facility_id": facilities[b["facility"]], "month": b["month"], "language": b["language"]}


def state_sha256(db, org_id: str) -> str:
    """Fingerprint of the workspace's business content, without generated ids and times: equal after every reset."""
    rows = [["activity", a.activity_type, a.meter_ref, a.refrigerant, str(a.activity_start), str(a.activity_end),
             format(Decimal(a.quantity).normalize(), "f"), a.unit, a.status]
            for a in db.scalars(select(ActivityRecord).where(ActivityRecord.organization_id == org_id))]
    rows += [["scope3", s.category, format(Decimal(s.emissions_kg).normalize(), "f"), s.status]
             for s in db.scalars(select(Scope3Record).where(Scope3Record.organization_id == org_id))]
    rows += [["bill", b.filename, b.status] for b in db.scalars(select(Bill).where(Bill.organization_id == org_id))]
    rows.sort(key=lambda r: json.dumps(r))
    return hashlib.sha256(json.dumps(rows, ensure_ascii=False).encode()).hexdigest()


def _delete_rows(db, org_id: str) -> None:
    """Everything a demonstration organization owns. The database itself refuses this for real organizations."""
    org = db.get(ESGOrganization, org_id)
    if org is None or not org.is_demo:
        raise FixtureError("Only a demonstration workspace can be emptied")
    documents = select(ESGDocument.id).where(ESGDocument.tenant_id == org_id)
    db.execute(ESGChunk.__table__.delete().where(ESGChunk.document_id.in_(documents)))
    for table in reversed(EsgBase.metadata.sorted_tables):
        if "organization_id" in table.c:
            db.execute(table.delete().where(table.c.organization_id == org_id))
    for table in Base.metadata.sorted_tables:
        if "tenant_id" in table.c:
            db.execute(table.delete().where(table.c.tenant_id == org_id))
    db.expire_all()


def clean_demo_organization(db, org_id: str) -> None:
    """Remove a demonstration organization with its records and files. Does nothing to a real one."""
    org = db.get(ESGOrganization, org_id)
    if org is None or not org.is_demo:
        return
    compliance_demo.remove(db, org_id, _delete_rows)
    _delete_rows(db, org_id)
    db.delete(org)
    db.commit()
    compliance_demo.drop(db, org_id)
    shutil.rmtree(document_store.get_tenant_dir(org_id), ignore_errors=True)


def purge_expired(db, older_than: dt.timedelta, limit: int = 3) -> int:
    """Visitors never sign out, so each new session removes a few workspaces whose tokens expired long ago."""
    cutoff = dt.datetime.now(dt.timezone.utc).replace(tzinfo=None) - older_than  # the column holds naive UTC
    ids = db.scalars(select(ESGOrganization.id).where(
        ESGOrganization.is_demo.is_(True), ESGOrganization.created_by_sub.like("demo-%"),
        ESGOrganization.created_by_sub.not_like(f"%{compliance_demo.SUFFIX}"),  # it goes with its buyer
        ESGOrganization.created_at < cutoff).order_by(ESGOrganization.created_at).limit(limit)).all()
    for org_id in ids:
        tenancy.enter(db, org_id)
        clean_demo_organization(db, org_id)
    return len(ids)
