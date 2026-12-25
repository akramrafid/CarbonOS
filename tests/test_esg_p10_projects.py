"""P10 through the API: projects, evidence, reviews, units and the reviewer from outside. On PostgreSQL every request runs under
row-level security as the service's own role."""
import csv
import datetime as dt
import hashlib
import io
import itertools
import json
import os
import re
import sys
import threading
import unittest
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).parent))
from esg_harness import TEST_DB, ESGApiTestCase, auth, token  # noqa: E402  (configures the environment first)

from sqlalchemy import text  # noqa: E402
from sqlalchemy.exc import DBAPIError  # noqa: E402
from esg_rag import carbon_rules as cr, carbon_service as cs  # noqa: E402
from esg_rag.carbon_tables import STAGES, CarbonEvent, CarbonGrant, CarbonLot, CarbonOpinion, CarbonProject, CarbonRecord  # noqa: E402
from esg_rag.climate_tables import ClimateForecast  # noqa: E402
from esg_rag.compliance_service import sha  # noqa: E402
from esg_rag.decarb_tables import DecarbScenario  # noqa: E402
from esg_rag.geo_tables import GeoRecord, GeoReview  # noqa: E402
from esg_rag.ledger_models import ActivityRecord, EvidenceDocument, Facility, LegalEntity, ReportingPeriod, _now  # noqa: E402
from esg_rag.models import ESGMembership, FacilityAssignment  # noqa: E402
from esg_rag.ratelimit import BUCKETS  # noqa: E402

C = "/api/esg/carbon"
RICE = "VM0051-1.1"  # read here, in force, and nothing is stored that could be lost
D = dt.date


class CarbonCase(ESGApiTestCase):
    """Org A runs projects: two people write, two review. Org B is outside."""

    def setUp(self):
        super().setUp()
        for b in ("calculate", "supplier", "plan"):
            BUCKETS[b]._hits.clear()
        for sub, role in (("writer", "data_contributor"), ("writer-2", "data_contributor"), ("reviewer", "sustainability_controller"), ("reviewer-2", "auditor"), ("viewer", "executive_viewer")):
            self.member(self.org_a, sub, role)
        self.member(self.org_b, "reviewer-b", "auditor")
        with self.Session() as db:
            entity = LegalEntity(organization_id=self.org_a, name="LE", country="BD")
            db.add(entity)
            db.flush()
            self.fac, self.fac2 = (Facility(organization_id=self.org_a, legal_entity_id=entity.id, name=n, country="BD", grid_region="BD") for n in ("F1", "F2"))
            db.add_all([self.fac, self.fac2])
            db.commit()
            self.fac, self.fac2 = self.fac.id, self.fac2.id

    def member(self, org, sub, role, facilities=None):
        with self.Session() as db:
            db.add(ESGMembership(organization_id=org, user_sub=sub, role=role, facility_access="ALL" if facilities is None else "ASSIGNED"))
            for f in facilities or ():
                db.add(FacilityAssignment(organization_id=org, user_sub=sub, facility_id=f, created_by="test"))
            db.commit()

    def call(self, who, method, path, body=None, status=None, email=None, raw=False):
        """The answer, or the code of the refusal when `status` is a refusal."""
        headers = {"Authorization": f"Bearer {token(who, email=email, email_verified=True) if email else token(who)}"}
        r = self.client.request(method, C + path, json=body, headers=headers)
        if status is None:
            self.assertIn(r.status_code, (200, 201), f"{method} {path} as {who}: {r.text[:600]}")
        else:
            self.assertEqual(r.status_code, status, f"{method} {path} as {who}: {r.text[:600]}")
        return r if raw else r.json() if r.status_code < 400 else r.headers.get("x-error-code")

    def document(self, name="paper.pdf", org=None, status="APPROVED", facility=None):
        with self.Session() as db:
            digest = hashlib.sha256(name.encode()).hexdigest()
            known = db.query(EvidenceDocument.id).filter_by(organization_id=org or self.org_a, sha256=digest).scalar()
            if known:
                return known
            d = EvidenceDocument(organization_id=org or self.org_a, facility_id=facility, document_type="other", origin="upload", filename=name, media_type="application/pdf", size_bytes=1, sha256=digest,
                                 status=status, file_status="NOT_RETAINED", uploaded_by="somebody", reviewed_by="reviewer" if status in ("APPROVED", "REJECTED") else None)
            db.add(d)
            db.commit()
            return d.id

    def activity(self, quantity="100", quality="billed", status="APPROVED", facility=None, first=D(2025, 1, 1), last=D(2025, 1, 31), kind="electricity"):
        with self.Session() as db:
            from esg_rag.ledger_models import ReportingPeriod
            period = db.query(ReportingPeriod).filter_by(organization_id=self.org_a).first()
            if period is None:
                period = ReportingPeriod(organization_id=self.org_a, name="2025", start_date=D(2025, 1, 1), end_date=D(2025, 12, 31), boundary_method="operational_control", created_by="t")
                db.add(period)
                db.flush()
            r = ActivityRecord(organization_id=self.org_a, facility_id=facility or self.fac, period_id=period.id, activity_type=kind, quantity=quantity, unit="kWh", quantity_raw=quantity, unit_raw="kWh", source_type="manual", activity_start=first, activity_end=last, data_quality=quality, status=status,
                               created_by="somebody")
            db.add(r)
            db.commit()
            return r.id

    def site(self, key="site-1", square=(90.0, 22.0, 90.01, 22.01)):
        w, s, e, n = square
        content = {"geometry": {"type": "Polygon", "coordinates": [[[w, s], [e, s], [e, n], [w, n], [w, s]]]}}
        with self.Session() as db:
            db.add(GeoRecord(organization_id=self.org_a, kind="SITE", site_id=key, record_key=key, version=1, title="Plot of a farmer", data_class="STATEMENT", data_origin="APPROVED_RECORDS", content=content, content_sha256=sha(content), created_by="somebody"))
            db.commit()
        return key

    def body(self, **kw):
        return {"name": "Rice", "summary": "Dry spells in rice fields", "category": "AGRICULTURE", "start_date": "2025-01-01", "participants": [{"name": "Cooperative", "role": "OWNER"}], **kw}

    def project(self, who="writer", **kw):
        return self.call(who, "POST", "/projects", self.body(**kw))["id"]

    def get(self, project, who="writer"):
        return self.call(who, "GET", f"/projects/{project}")

    def accept(self, record, who="reviewer", decision="ACCEPTED", status=None):
        return self.call(who, "POST", f"/records/{record}/decision", {"decision": decision, "comment": "checked"}, status)

    def link(self, project, source, source_id, who="writer", status=None, accept=True, **kw):
        r = self.call(who, "POST", f"/projects/{project}/evidence", {"source": source, "source_id": source_id, "purpose": "CONDITION", **kw}, status)
        if status is None and accept:
            self.accept(r["id"])
        return r

    def judged(self, project):
        """The key of an accepted opinion of a specialist."""
        return self.link(project, "DOCUMENT", self.document(f"opinion {project}.pdf"), specialist="A soil scientist")["record_key"]

    def step(self, project, to, who="reviewer", status=None):
        return self.call(who, "POST", f"/projects/{project}/step", {"to": to, "reason": "next step"}, status)

    def blockers(self, project, to, who="reviewer"):
        return next(s["blockers"] for s in self.get(project, who)["steps"] if s["to"] == to)

    def fill(self, project, leave=()):
        """Everything that an internal review needs, with evidence. `leave` names the parts that stay open."""
        method = cr.rules()["methods"][RICE]
        proof = [self.judged(project)]
        value = lambda c: c["expect"]["max"] if isinstance(c["expect"], dict) else c["expect"]
        put = lambda part, body: self.call("writer", "PUT", f"/projects/{project}/{part}", body)["id"]
        done = {"PROJECT": self.get(project)["project"]["id"]}
        if "METHOD" not in leave:
            done["METHOD"] = put("method", {"method_id": RICE, "answers": {c["id"]: {"value": value(c), "evidence": [] if leave == "PROOF" else proof} for c in method["checks"]}})
        if "BASELINE" not in leave:
            done["BASELINE"] = put("baseline", {"parts": {k: {"text": "stated", "evidence": proof} for k in ("HISTORY", "WITHOUT_PROJECT", "RULES", "ALTERNATIVES")}})
        if "ADDITIONALITY" not in leave:
            steps = [s for x in method["additionality"]["steps"] for s in (x if isinstance(x, list) else [x])]
            done["ADDITIONALITY"] = put("additionality", {"steps": {s: {"supports": True, "value": 0, "text": "stated", "evidence": proof} for s in steps}})
        if "RISK" not in leave:
            done["RISK"] = put("risk", {"risks": {k: {"text": "looked at", "evidence": proof} for k in cs.RISKS}})
        if "PERIOD" not in leave:
            self.call("writer", "POST", f"/projects/{project}/periods", {"name": "2025", "first": "2025-01-01", "last": "2025-12-31"})
        for kind, i in done.items():
            if f"accept {kind}" not in leave:
                self.accept(i)
        return done

    def interest(self, project, who="reviewer", conflict=False):
        self.call(who, "POST", f"/projects/{project}/interest", {"conflict": conflict, "text": "none that I know"})

    def reviewed(self, project):
        self.fill(project)
        self.step(project, "IN_PREPARATION", "writer")
        self.step(project, "UNDER_INTERNAL_REVIEW", "writer")
        self.interest(project)
        return self.step(project, "INTERNALLY_REVIEWED")

    def file(self, project):
        return self.call("writer", "POST", f"/projects/{project}/files", {"title": "File"})

    def grant(self, project, file=None, email="office@b.example", accept=True, days=30):
        file = file or self.file(project)
        g = self.call("user-a", "POST", f"/projects/{project}/invitations", {"dossier_id": file["id"], "reviewer_name": "Body B", "reviewer_email": email, "days": days})
        if accept:
            self.call("user-b", "POST", "/reviews/answer", {"token": g["token"], "accept": True}, email=email)
        return g

    def lot(self, project, first=1, last=1000, who="writer", status=None, accept=True, key=None, **kw):
        body = {"programme": "VCS", "registry_reference": "1234", "issuance_reference": "I-1", "prefix": "VCS-1", "first_no": first, "last_no": last, "quantity": last - first + 1, "vintage_start": "2025-01-01", "vintage_end": "2025-12-31",
                "holder": "Cooperative", "evidence_id": getattr(self, "paper", None) or self.document("registry.pdf"), "client_key": key or f"lot-{first}-{last}-{len(kw)}", **kw}
        self.paper = body["evidence_id"]
        r = self.call(who, "POST", f"/projects/{project}/units", body, status)
        if status is None and accept:
            self.call("reviewer", "POST", f"/units/{r['id']}/decision", {"decision": "ACCEPTED", "comment": "as on the document"})
        return r

    def entry(self, lot, first, last, kind="RETIRED", who="writer", status=None, key=None, **kw):
        return self.call(who, "POST", f"/units/{lot}/entries", {"kind": kind, "first_no": first, "last_no": last, "effective_on": "2026-01-15", "counterpart": "Somebody", "reason": "for 2025", "registry_reference": "R-1", "evidence_id": self.paper,
                                                                "client_key": key or f"entry-{kind}-{first}-{last}", **kw}, status)


class Lifecycle(CarbonCase):
    def test_the_whole_way_and_no_further_than_an_outside_document_allows(self):
        p = self.project()
        d = self.reviewed(p)
        self.assertEqual((d["stage"], d["assessment"]["verdict"], d["additionality"]["state"], d["additionality"]["decided_by"]), ("INTERNALLY_REVIEWED", "APPLICABLE", "READY_FOR_OUTSIDE_REVIEW", "OUTSIDE_BODY"))
        self.assertEqual(d["outside"], {"VALIDATION": "NONE_RECORDED", "VERIFICATION": "NONE_RECORDED"})  # an internal review changes nothing here
        self.assertEqual((d["creditable_tco2e"], d["creditable_reason"]), (None, "NOT_CALCULATED_HERE"))
        self.assertEqual(self.call("viewer", "GET", "/projects")["validated_outside"], 0)
        self.assertEqual(self.step(p, "WITH_OUTSIDE_REVIEWER", status=409), "NO_OUTSIDE_REVIEWER_INVITED")
        self.grant(p)
        self.step(p, "WITH_OUTSIDE_REVIEWER")
        self.assertEqual(self.step(p, "MONITORING", status=409), "NO_OUTSIDE_VALIDATION_RECORDED")
        said = {"type": "VALIDATION", "result": "NEGATIVE", "body": "Body B", "accreditation": "as stated", "statement_date": "2026-01-01"}
        self.assertEqual(self.call("writer", "POST", f"/projects/{p}/statements", {**said, "evidence_id": self.document("draft.pdf", status="NEEDS_REVIEW")}, 409), "PROOF_NOT_ACCEPTED")
        self.accept(self.call("writer", "POST", f"/projects/{p}/statements", {**said, "evidence_id": self.document("no.pdf")})["id"])
        self.assertEqual(self.step(p, "MONITORING", status=409), "NO_OUTSIDE_VALIDATION_RECORDED")
        yes = self.call("writer", "POST", f"/projects/{p}/statements", {**said, "result": "POSITIVE", "evidence_id": self.document("yes.pdf")})
        self.assertEqual(self.step(p, "MONITORING", status=409), "NO_OUTSIDE_VALIDATION_RECORDED")  # nobody confirmed it yet
        self.accept(yes["id"])
        self.assertEqual(self.step(p, "MONITORING")["stage"], "MONITORING")
        self.assertEqual(self.call("viewer", "GET", "/projects")["validated_outside"], 1)
        self.assertEqual(self.step(p, "CLOSED", status=403), None)  # an administrator closes
        self.step(p, "CLOSED", "user-a")
        for part, body in (("periods", {"name": "x", "first": "2026-01-01", "last": "2026-02-01"}), ("actions", {"title": "x", "text": "too late", "severity": "MUST_FIX"})):
            self.assertEqual(self.call("user-a", "POST", f"/projects/{p}/{part}", body, 409), "PROJECT_IS_OVER")

    def test_every_missing_piece_stops_the_review_by_its_name(self):
        for leave, code in (("METHOD", "METHOD_MISSING"), ("BASELINE", "BASELINE_MISSING"), ("ADDITIONALITY", "ADDITIONALITY_MISSING"), ("RISK", "RISK_MISSING"), ("PERIOD", "PERIOD_MISSING")):
            p = self.project()
            self.fill(p, leave=(leave,))
            self.step(p, "IN_PREPARATION", "writer")
            self.assertEqual(self.blockers(p, "UNDER_INTERNAL_REVIEW"), [code])
            self.assertEqual(self.step(p, "UNDER_INTERNAL_REVIEW", status=409), code)

    def test_what_nobody_accepted_does_not_pass(self):
        for kind in ("METHOD", "BASELINE", "ADDITIONALITY", "RISK"):
            p = self.project()
            self.fill(p, leave=(f"accept {kind}",))
            self.step(p, "IN_PREPARATION", "writer")
            self.step(p, "UNDER_INTERNAL_REVIEW", "writer")
            self.interest(p)
            self.assertEqual(self.blockers(p, "INTERNALLY_REVIEWED"), [f"{kind}_NOT_ACCEPTED"])

    def test_answers_without_evidence_never_become_applicable(self):
        p = self.project()
        self.fill(p, leave="PROOF")
        self.assertEqual(self.get(p)["assessment"]["verdict"], "POTENTIALLY_APPLICABLE")
        self.step(p, "IN_PREPARATION", "writer")
        self.step(p, "UNDER_INTERNAL_REVIEW", "writer")
        self.interest(p)
        self.assertEqual(self.step(p, "INTERNALLY_REVIEWED", status=409), "METHOD_NOT_SHOWN_TO_APPLY")

    def test_corrections_and_interest_stop_the_review(self):
        p = self.project()
        self.fill(p)
        self.step(p, "IN_PREPARATION", "writer")
        self.step(p, "UNDER_INTERNAL_REVIEW", "writer")
        self.assertEqual(self.step(p, "INTERNALLY_REVIEWED", status=409), "INTEREST_NOT_DECLARED")
        self.interest(p, "reviewer-2", conflict=True)
        self.assertEqual(self.step(p, "INTERNALLY_REVIEWED", "reviewer-2", 409), "INTEREST_DECLARED")
        self.interest(p)
        action = self.call("reviewer-2", "POST", f"/projects/{p}/actions", {"title": "Fix", "text": "The map is missing", "severity": "MUST_FIX"})
        self.assertEqual(self.step(p, "INTERNALLY_REVIEWED", status=409), "CORRECTIONS_OPEN")
        self.assertEqual(self.accept(action["id"], "reviewer-2", status=403), None)
        answer = self.call("writer", "POST", f"/projects/{p}/answers", {"action_key": action["record_key"], "text": "Added now"})
        self.assertEqual(self.step(p, "INTERNALLY_REVIEWED", status=409), "CORRECTIONS_OPEN")  # an answer nobody accepted
        self.accept(answer["id"])
        self.step(p, "INTERNALLY_REVIEWED")

    def test_the_author_never_closes_the_review(self):
        p = self.call("user-a", "POST", "/projects", self.body())["id"]
        self.fill(p)
        self.step(p, "IN_PREPARATION", "writer")
        self.step(p, "UNDER_INTERNAL_REVIEW", "writer")
        self.interest(p, "user-a")
        r = self.call("user-a", "POST", f"/projects/{p}/step", {"to": "INTERNALLY_REVIEWED", "reason": "mine"}, 403, raw=True)
        self.assertIn("Separation of duties", r.json()["detail"])

    def test_steps_outside_the_table_are_refused_from_every_stage(self):
        """C5: every pair of stages. The stage is written into the history directly, so that each one can be the start."""
        for now in STAGES:
            p = self.project()
            with self.Session() as db:
                db.add(CarbonEvent(organization_id=self.org_a, project_id=p, seq=99, subject="PROJECT", subject_id=p, code=f"TO_{now}", content={}, actor="somebody"))
                db.commit()
            for to in STAGES:
                if to not in cs.NEXT[now]:
                    with self.subTest(f"{now} to {to}"):
                        self.assertEqual(self.step(p, to, "user-a", 409) or "PLAIN", "STEP_DOES_NOT_FOLLOW")

    def test_records_are_fixed_while_somebody_reviews_them(self):
        p = self.project()
        self.reviewed(p)
        d = self.get(p)
        self.assertEqual(self.call("writer", "PUT", f"/projects/{p}/baseline", {"base_version": 1, "parts": {}}, 409), "RECORDS_ARE_FIXED")
        self.step(p, "IN_PREPARATION", "writer")
        self.call("writer", "PUT", f"/projects/{p}/baseline", {"base_version": 1, "parts": {"HISTORY": {"text": "other", "evidence": []}}})
        self.assertEqual(self.get(p)["baseline"]["record"]["version"], 2)
        old = self.call("writer", "GET", f"/records/{d['baseline']['record']['id']}")
        self.assertEqual((old["state"], len(old["versions"]), old["content_intact"]), ("SUPERSEDED", 2, True))
        self.assertEqual(self.accept(old["id"], "reviewer-2", status=409), "DECIDED_ALREADY")

    def test_nobody_overwrites_a_newer_version(self):
        p = self.project()
        self.call("writer", "PUT", f"/projects/{p}/baseline", {"parts": {}})
        self.assertEqual(self.call("writer-2", "PUT", f"/projects/{p}/baseline", {"parts": {}}, 409), "RECORD_CHANGED_MEANWHILE")
        first = self.get(p)["baseline"]["record"]["id"]
        self.call("writer-2", "PUT", f"/projects/{p}/baseline", {"base_version": 1, "parts": {}})
        self.assertEqual(self.accept(first, status=409), "NOT_THE_NEWEST_VERSION")

    def test_decisions_need_a_second_person_with_the_right(self):
        p = self.call("user-a", "POST", "/projects", self.body())["id"]
        i = self.get(p)["project"]["id"]
        self.accept(i, "user-a", status=403)
        self.accept(i, "writer", status=403)
        self.accept(i, "viewer", status=403)
        self.accept(i)
        self.assertEqual(self.accept(i, "reviewer-2", "RETURNED", 409), "DECIDED_ALREADY")

    def test_a_viewer_changes_nothing(self):
        p = self.project()
        for path, body in (("", self.body()), (f"/{p}/periods", {"name": "x", "first": "2025-01-01", "last": "2025-02-01"}), (f"/{p}/comments", {"text": "hello"}), (f"/{p}/step", {"to": "WITHDRAWN", "reason": "no more"}),
                           (f"/{p}/files", {"title": "x"}), (f"/{p}/interest", {"conflict": False, "text": "none"})):
            self.call("viewer", "POST", f"/projects{path}", body, 403)

    def test_the_same_project_twice_is_one_project(self):
        a = self.call("writer", "POST", "/projects", self.body(client_key="client-key-1"))["id"]
        self.assertEqual(self.call("writer", "POST", "/projects", self.body(client_key="client-key-1"))["id"], a)
        self.assertEqual(self.call("writer", "GET", "/projects")["total"], 1)

    def test_search_and_filters(self):
        self.project(name="Rice north")
        self.project(name="Kiln", category="BIOCHAR")
        names = lambda q: [i["name"] for i in self.call("viewer", "GET", f"/projects{q}")["items"]]
        self.assertEqual((names("?q=NORTH"), names("?category=BIOCHAR"), names("?stage=CLOSED"), len(names(""))), (["Rice north"], ["Kiln"], [], 2))

    def test_history_names_every_step_in_order(self):
        p = self.project()
        self.reviewed(p)
        h = self.call("viewer", "GET", f"/projects/{p}/history?limit=200")
        self.assertEqual([e["seq"] for e in h["items"]], list(range(h["total"], 0, -1)))
        self.assertEqual([e["code"] for e in h["items"] if e["code"].startswith("TO_")][::-1], ["TO_DRAFT", "TO_IN_PREPARATION", "TO_UNDER_INTERNAL_REVIEW", "TO_INTERNALLY_REVIEWED"])
        with self.client as c:
            self.assertTrue(c.get("/api/esg/audit-events/verify", headers=auth("user-a")).json()["valid"])


class Evidence(CarbonCase):
    def why(self, project, i=0):
        e = self.get(project)["evidence"][i]
        return e["counts"], e["why_not"]

    def test_only_accepted_and_measured_records_count(self):
        """E1. Every way to bring in something that is no evidence."""
        p = self.project()
        with self.Session() as db:
            f = ClimateForecast(organization_id=self.org_a, target="activity:electricity", last_month=D(2025, 12, 1), horizon=1, model_id="m", model_version="1", request_sha256="c", data_sha256="d", content_sha256="s", content={}, data_origin="APPROVED_RECORDS", created_by="somebody")
            period = ReportingPeriod(organization_id=self.org_a, name="2025", start_date=D(2025, 1, 1), end_date=D(2025, 12, 31), boundary_method="operational_control", created_by="somebody")
            db.add_all([f, period])
            db.flush()
            s = DecarbScenario(organization_id=self.org_a, plan_key="k", version=1, name="A plan", period_id=period.id, data_origin="APPROVED_RECORDS", scenario_sha256="a", result_sha256="b", content={}, content_sha256="s", created_by="somebody")
            db.add(s)
            db.commit()
            forecast, plan = f.id, s.id
        cases = [("ACTIVITY", self.activity(status="SUBMITTED"), "NOT_ACCEPTED_YET"), ("ACTIVITY", self.activity(quality="estimated"), "ESTIMATED"), ("ACTIVITY", self.activity(status="REJECTED"), "NO_LONGER_VALID"),
                 ("DOCUMENT", self.document("a.pdf", status="NEEDS_REVIEW"), "NOT_ACCEPTED_YET"), ("DOCUMENT", self.document("b.pdf", status="REJECTED"), "NO_LONGER_VALID"), ("FORECAST", forecast, "FORECAST_NOT_MEASURED"), ("PLAN", plan, "PLAN_NOT_MEASURED")]
        for source, i, reason in cases:
            r = self.link(p, source, i)  # even though a second person accepts the link
            e = next(e for e in self.get(p)["evidence"] if e["id"] == r["id"])
            self.assertEqual((source, e["counts"], e["why_not"]), (source, False, reason))
        good = self.link(p, "ACTIVITY", self.activity(), accept=False)
        find = lambda: next(e for e in self.get(p)["evidence"] if e["id"] == good["id"])
        self.assertEqual((find()["counts"], find()["why_not"]), (False, "NOT_ACCEPTED_YET"))
        self.accept(good["id"])
        self.assertEqual((find()["counts"], find()["why_not"]), (True, None))

    def test_a_changed_source_stops_counting_and_the_report_says_so(self):
        """E2."""
        p, a = self.project(), self.activity()
        e = self.link(p, "ACTIVITY", a)
        w = self.call("writer", "POST", f"/projects/{p}/periods", {"name": "2025", "first": "2025-01-01", "last": "2025-12-31"})
        r = self.call("writer", "POST", f"/projects/{p}/reports", {"period_key": w["record_key"], "text": "ok", "figures": [{"evidence_key": e["record_key"], "figure": "electricity"}]})
        x = r["content"]["figures"][0]
        self.assertEqual((float(x["value"]), x["unit"], x["counts"], x["source_id"]), (100.0, "kWh", True, a))
        self.assertEqual((r["content"]["reduction_tco2e"], r["content"]["gaps"]), (None, []))
        self.assertTrue(self.call("viewer", "GET", f"/records/{r['id']}/trace")["all_good"])
        with self.Session() as db:
            db.execute(text("UPDATE esg_activity_record SET quantity = 101 WHERE id = :i"), {"i": a})
            db.commit()
        t = self.call("viewer", "GET", f"/records/{r['id']}/trace")
        self.assertEqual((t["all_good"], t["report_intact"], t["figures"][0]["matches_evidence"], t["figures"][0]["source_unchanged"]), (False, True, True, False))
        self.assertEqual(self.why(p), (False, "SOURCE_CHANGED"))
        self.assertEqual(self.accept(self.link(p, "ACTIVITY", self.activity(status="SUBMITTED"), accept=False)["id"])["state"], "ACCEPTED")

    def test_a_changed_source_cannot_be_accepted(self):
        p, a = self.project(), self.activity()
        e = self.link(p, "ACTIVITY", a, accept=False)
        with self.Session() as db:
            db.execute(text("UPDATE esg_activity_record SET quantity = 101 WHERE id = :i"), {"i": a})
            db.commit()
        self.assertEqual(self.accept(e["id"], status=409), "SOURCE_CHANGED")

    def test_nobody_types_a_figure(self):
        p = self.project()
        e = self.link(p, "ACTIVITY", self.activity())
        w = self.call("writer", "POST", f"/projects/{p}/periods", {"name": "2025", "first": "2025-01-01", "last": "2025-12-31"})["record_key"]
        early = self.call("writer", "POST", f"/projects/{p}/periods", {"name": "2026", "first": "2026-01-01", "last": "2026-12-31"})["record_key"]
        ask = lambda figures, status, period=w, **kw: self.call("writer", "POST", f"/projects/{p}/reports", {"period_key": period, "text": "x", "figures": figures, **kw}, status)
        good = {"evidence_key": e["record_key"], "figure": "electricity"}
        ask([{**good, "value": "5"}], 422)
        ask([good], 422, reduction_tco2e=5)
        self.assertEqual(ask([{**good, "figure": "gas"}], 422), "FIGURE_NOT_IN_EVIDENCE")
        self.assertEqual(ask([{**good, "evidence_key": "nothing"}], 422), "FIGURE_NOT_IN_EVIDENCE")
        self.assertEqual(ask([good], 422, early), "EVIDENCE_OUTSIDE_PERIOD")
        self.assertEqual(ask([good, good], 409), "FIGURE_COUNTED_TWICE")
        other = self.link(p, "ACTIVITY", e["content"]["source_id"])
        self.assertEqual(ask([good, {**good, "evidence_key": other["record_key"]}], 409), "FIGURE_COUNTED_TWICE")

    def test_damage_in_the_database_is_noticed(self):
        """E3: every field of a stored record, changed below the program."""
        p = self.project()
        r = self.call("writer", "PUT", f"/projects/{p}/baseline", {"parts": {"HISTORY": {"text": "bare", "evidence": []}}})
        self.assertTrue(r["content_intact"])
        with self.Session() as db:
            off = "ALTER TABLE esg_carbon_record DISABLE TRIGGER USER" if TEST_DB else "DROP TRIGGER trg_esg_carbon_record_no_update"
            db.execute(text(off))
            db.execute(text("UPDATE esg_carbon_record SET content = :c WHERE id = :i"), {"c": json.dumps({"parts": {"HISTORY": {"text": "green", "evidence": []}}}), "i": r["id"]})
            if TEST_DB:
                db.execute(text("ALTER TABLE esg_carbon_record ENABLE TRIGGER USER"))
            db.commit()
        self.assertFalse(self.call("writer", "GET", f"/records/{r['id']}")["content_intact"])

    def test_evidence_of_others_is_not_named(self):
        p, q = self.project(), self.project()
        foreign = self.link(q, "DOCUMENT", self.document("q.pdf"))["record_key"]
        self.assertEqual(self.call("writer", "PUT", f"/projects/{p}/baseline", {"parts": {"HISTORY": {"text": "x", "evidence": [foreign]}}}, 422), "EVIDENCE_NOT_IN_PROJECT")
        self.assertEqual(self.link(p, "DOCUMENT", self.document("b.pdf", org=self.org_b), status=404), None)
        r = self.project(facility_id=self.fac)
        self.assertEqual(self.link(r, "ACTIVITY", self.activity(facility=self.fac2), status=422), "EVIDENCE_OF_ANOTHER_FACILITY")

    def test_choices_of_every_source_open(self):
        for source in cs.ce.SOURCES:
            self.assertIn("items", self.call("viewer", "GET", f"/evidence-choices?source={source}"))


class Integrity(CarbonCase):
    def codes(self, who="viewer"):
        return Counter((f["code"], f["level"]) for f in self.call(who, "GET", "/integrity")["items"])

    def test_one_measurement_for_two_projects_stops_both(self):
        a, b, activity, doc = self.project(), self.project(category="METHANE"), self.activity(), self.document()
        for p in (a, b):
            self.accept(self.get(p)["project"]["id"])
            self.link(p, "DOCUMENT", doc)
        self.assertEqual(self.codes(), {("EVIDENCE_USED_BY_TWO_PROJECTS", "NOTE"): 1})  # one permit for two projects is normal
        self.step(a, "IN_PREPARATION", "writer")
        for p in (a, b):
            self.link(p, "BILL", self.bill(activity))
        self.assertEqual(self.codes()[("EVIDENCE_USED_BY_TWO_PROJECTS", "BLOCKS")], 1)
        self.assertEqual(self.step(b, "IN_PREPARATION", "writer", 409), "INTEGRITY_FINDINGS_OPEN")

    def bill(self, activity):
        from esg_rag.ledger_models import Bill, BillValue
        with self.Session() as db:
            found = db.query(Bill).filter_by(organization_id=self.org_a).first()
            if found:
                return found.id
            b = Bill(organization_id=self.org_a, facility_id=self.fac, status="POSTED", source="manual", filename="bill.pdf", document_sha256="b" * 64, document={}, created_by="t", findings=[])
            db.add(b)
            db.flush()
            db.add(BillValue(organization_id=self.org_a, bill_id=b.id, parameter_key="kwh", source="derived", status="derived", activity_id=activity))
            db.commit()
            return b.id

    def test_outlines_on_the_same_ground(self):
        self.site("one")
        self.site("two", (90.005, 22.0, 90.015, 22.01))
        self.site("far", (91.0, 22.0, 91.01, 22.01))
        a, b, c = (self.project(site_id=s) for s in ("one", "two", "far"))
        found = [f for f in self.call("viewer", "GET", "/integrity")["items"]]
        self.assertEqual([(f["code"], f["level"], set(f["subjects"])) for f in found], [("PROJECT_OUTLINES_OVERLAP", "BLOCKS", {a, b})])
        self.assertNotRegex(json.dumps(found), r"90\.0|22\.0")

    def test_periods_never_share_a_day(self):
        p = self.project()
        add = lambda first, last, status=None, **kw: self.call("writer", "POST", f"/projects/{p}/periods", {"name": "x", "first": first, "last": last, **kw}, status)
        add("2025-01-01", "2025-06-30", client_key="period-key-1")
        add("2025-01-01", "2025-06-30", client_key="period-key-1")
        self.assertEqual(add("2025-06-30", "2025-12-31", 409), "PERIODS_OVERLAP")
        self.assertEqual(add("2024-12-31", "2024-12-31", 409), "PERIOD_BEFORE_PROJECT_START")
        self.assertEqual(add("2025-09-01", "2025-08-01", 409), "PERIOD_ENDS_BEFORE_IT_STARTS")
        add("2025-07-01", "2025-12-31")
        self.assertEqual(len(self.get(p)["periods"]), 2)

    def test_a_registry_number_belongs_to_one_project(self):
        a, b = self.project(), self.project()
        body = {"programme": "VCS", "reference": "VCS 1234", "status_on_document": "Under validation", "evidence_id": self.document()}
        self.call("writer", "POST", f"/projects/{a}/references", body)
        self.assertEqual(self.call("writer", "POST", f"/projects/{b}/references", {**body, "reference": "vcs1234"}, 409), "REGISTRY_REFERENCE_USED_TWICE")

    def test_units_given_away_against_the_own_inventory(self):
        self.activity()
        p = self.project(facility_id=self.fac)
        lot = self.lot(p)
        self.assertNotIn(("REDUCTION_ALSO_IN_OWN_INVENTORY", "WARNING"), self.codes())
        self.entry(lot["id"], 1, 10)
        self.assertIn(("REDUCTION_ALSO_IN_OWN_INVENTORY", "WARNING"), self.codes())
        self.assertIn(("VINTAGE_OUTSIDE_MONITORED_PERIODS", "WARNING"), self.codes())


class Units(CarbonCase):
    def test_a_block_and_what_happened_to_it(self):
        p = self.project()
        lot = self.lot(p)["id"]
        self.entry(lot, 1, 100)
        e = self.entry(lot, 201, 300, "TRANSFERRED")
        i = {x["kind"]: x["id"] for x in e["entries"]}
        self.call("reviewer", "POST", f"/entries/{i['RETIRED']}/decision", {"decision": "ACCEPTED", "comment": "checked"})
        u = self.call("viewer", "GET", f"/units?project_id={p}")
        self.assertEqual([(x["retired_quantity"], x["waiting_quantity"], x["left_quantity"], [(r["first_no"], r["last_no"]) for r in x["left"]]) for x in u["items"]], [(100, 100, 800, [(101, 200), (301, 1000)])])
        self.assertEqual((u["summary"]["nature"], u["summary"]["unit"]), ("RECORDED_FROM_REGISTRY_DOCUMENT", "tCO2e"))
        self.call("reviewer", "POST", f"/entries/{i['TRANSFERRED']}/decision", {"decision": "RETURNED", "comment": "not on the document"})
        self.assertEqual(self.call("viewer", "GET", "/units")["summary"]["left_quantity"], 900)
        self.entry(lot, 201, 300, "CANCELLED")  # what was returned is free again

    def test_no_unit_is_used_twice(self):
        p = self.project()
        lot = self.lot(p)["id"]
        self.entry(lot, 100, 200)
        for first, last, kind in ((100, 200, "RETIRED"), (200, 250, "TRANSFERRED"), (50, 100, "CANCELLED"), (120, 130, "RETIRED"), (1, 1000, "RETIRED")):
            self.assertEqual(self.entry(lot, first, last, kind, status=409, key=f"again-{first}-{last}-{kind}"), "UNITS_USED_ALREADY")
        for first, last in ((1000, 1001), (0, 1)):
            self.assertEqual(self.entry(lot, first, last, status=409), "UNITS_NOT_CONFIRMED")
        self.assertEqual(self.entry(lot, 20, 10, status=422), "RANGE_NOT_READABLE")
        self.entry(lot, 150, 160, "REVERSED")  # a loss concerns units that were used, too
        self.assertEqual(self.entry(lot, 160, 170, "REVERSED", status=409), "UNITS_USED_ALREADY")

    def test_no_number_is_recorded_twice_however_it_is_written(self):
        a, b = self.project(), self.project()
        self.lot(a, 1, 1000)
        for n, kw in enumerate(({}, {"prefix": "vcs\u20131"}, {"prefix": " VCS - 1 "}, {"programme": "vcs"}, {"prefix": "\uff36\uff23\uff33-1"})):
            for project in (a, b):
                self.assertEqual(self.lot(project, 1000, 1200, status=409, key=f"other-key-{n}-{project[:8]}", **kw), "SERIALS_RECORDED_ALREADY")
        self.lot(b, 1001, 1200)
        self.lot(b, 1, 1000, prefix="VCS-2")

    def test_the_same_request_is_one_entry(self):
        p = self.project()
        a = self.lot(p, key="the-same-key", accept=False)
        self.assertEqual(self.lot(p, key="the-same-key", accept=False)["id"], a["id"])
        self.assertEqual(self.lot(p, 1, 999, key="the-same-key", status=409), "KEY_USED_FOR_SOMETHING_ELSE")
        self.call("reviewer", "POST", f"/units/{a['id']}/decision", {"decision": "ACCEPTED", "comment": "checked"})
        one, two = self.entry(a["id"], 1, 10), self.entry(a["id"], 1, 10)
        self.assertEqual(([e["id"] for e in one["entries"]], len(two["entries"])), ([e["id"] for e in two["entries"]], 1))
        self.assertEqual(self.entry(a["id"], 1, 11, key="entry-RETIRED-1-10", status=409), "KEY_USED_FOR_SOMETHING_ELSE")

    def test_wrong_blocks(self):
        p = self.project()
        self.assertEqual(self.lot(p, quantity=999, status=422), "QUANTITY_DOES_NOT_FIT_RANGE")
        self.assertEqual(self.lot(p, 10, 5, quantity=1, status=422), "RANGE_NOT_READABLE")
        self.assertEqual(self.lot(p, evidence_id=None, status=422), "PROOF_NEEDED")
        self.assertEqual(self.lot(p, evidence_id=self.document("d.pdf", status="NEEDS_REVIEW"), status=409), "PROOF_NOT_ACCEPTED")
        self.assertEqual(self.lot(p, evidence_id=self.document("o.pdf", org=self.org_b), status=404), None)
        self.assertEqual(self.lot(p, prefix="SIM-1", status=422, evidence_id=self.document("x.pdf")), "SIMULATED_ONLY_IN_EXAMPLE")
        self.assertEqual(self.lot(p, vintage_end="2024-01-01", status=422), "PERIOD_ENDS_BEFORE_IT_STARTS")
        self.lot(p, first=-1, status=422)
        self.lot(p, last=10 ** 15, status=422)
        lot = self.lot(p)["id"]
        self.assertEqual(self.entry(lot, 1, 2, status=422, effective_on="2999-01-01"), "DATE_NOT_POSSIBLE")
        self.assertEqual(self.entry(lot, 1, 2, status=422, effective_on="2024-12-31"), "DATE_NOT_POSSIBLE")
        self.assertEqual(self.entry(lot, 1, 2, "TRANSFERRED", status=422, counterpart=None), "NEW_HOLDER_NEEDED")
        self.assertEqual(self.entry(lot, 1, 2, status=422, evidence_id=None), "PROOF_NEEDED")

    def test_two_people_take_a_mistake_back(self):
        p = self.project()
        lot = self.lot(p)["id"]
        e = self.entry(lot, 1, 10)["entries"][0]["id"]
        back = lambda who, path, status=None: self.call(who, "POST", f"/{path}/take-back", {"reason": "typing error"}, status)
        self.assertEqual(back("reviewer", f"entries/{e}", 409), "NOT_CONFIRMED")
        self.call("reviewer", "POST", f"/entries/{e}/decision", {"decision": "ACCEPTED", "comment": "checked"})
        self.assertEqual(back("reviewer", f"entries/{e}")["state"], "VOID_PROPOSED")
        self.assertEqual(back("reviewer", f"entries/{e}", 403), "SECOND_PERSON_NEEDED")
        self.assertEqual(self.call("viewer", "GET", "/units")["summary"]["retired_quantity"], 10)
        self.assertEqual(back("reviewer", f"units/{lot}")["state"], "VOID_PROPOSED")
        self.assertEqual(back("reviewer-2", f"units/{lot}", 409), "BLOCK_HAS_ENTRIES")
        self.assertEqual(back("reviewer-2", f"entries/{e}")["state"], "VOIDED")
        self.assertEqual(back("reviewer-2", f"units/{lot}")["state"], "VOIDED")
        self.lot(p, key="after-the-mistake")  # the numbers can be written down correctly now
        self.call("writer", "POST", f"/units/{lot}/take-back", {"reason": "mine"}, 403)

    def test_the_same_person_never_confirms(self):
        p = self.project()
        lot = self.lot(p, who="user-a", accept=False)["id"]
        self.call("user-a", "POST", f"/units/{lot}/decision", {"decision": "ACCEPTED", "comment": "mine"}, 403)
        self.call("reviewer", "POST", f"/units/{lot}/decision", {"decision": "ACCEPTED", "comment": "checked"})
        self.assertEqual(self.call("reviewer-2", "POST", f"/units/{lot}/decision", {"decision": "RETURNED", "comment": "late"}, 409), "DECIDED_ALREADY")
        e = self.entry(lot, 1, 2, who="user-a")["entries"][0]["id"]
        self.call("user-a", "POST", f"/entries/{e}/decision", {"decision": "ACCEPTED", "comment": "mine"}, 403)


class Outside(CarbonCase):
    def opine(self, grant, sha256, who="reviewer-b", status=None, **kw):
        return self.call(who, "POST", f"/reviews/{grant}/opinion", {"dossier_sha256": sha256, "conclusion": "FINDINGS_OPEN", "comment": "read it", "findings": ["no permit"], "conflict": False, "interest": "none", **kw}, status)

    def test_an_opinion_comes_from_another_organization_and_stays_there(self):
        """R2."""
        p = self.project()
        file = self.file(p)
        g = self.grant(p, file)
        got = self.call("reviewer-b", "GET", f"/reviews/{g['id']}")
        self.assertEqual((got["content_sha256"], sha(got["content"])), (file["content_sha256"],) * 2)
        self.assertEqual(self.opine(g["id"], "0" * 64, status=409), "ANOTHER_FILE")
        self.assertEqual(self.opine(g["id"], file["content_sha256"], status=409, conflict=True), "INTEREST_DECLARED")
        o = self.opine(g["id"], file["content_sha256"])
        self.assertEqual((o["version"], o["intact"], o["is"]), (1, True, "OPINION_OF_AN_OUTSIDE_PERSON_NOT_ACCREDITED_VERIFICATION"))
        self.assertEqual(self.opine(g["id"], file["content_sha256"], conclusion="NO_FURTHER_COMMENTS")["version"], 2)
        d = self.get(p)
        self.assertEqual([x["conclusion"] for x in d["opinions"]], ["FINDINGS_OPEN", "NO_FURTHER_COMMENTS"])
        self.assertEqual((d["outside"]["VALIDATION"], d["stage"]), ("NONE_RECORDED", "DRAFT"))  # an opinion moves nothing
        for who in ("user-a", "reviewer", "writer"):
            self.opine(g["id"], file["content_sha256"], who, 404 if who != "writer" else 403)
        with self.Session() as db:
            self.assertEqual({(x.organization_id, x.created_by) for x in db.query(CarbonOpinion)}, {(self.org_b, "reviewer-b")})

    def test_a_member_of_both_is_not_outside(self):
        p = self.project()
        g = self.grant(p, accept=False)
        self.member(self.org_a, "user-b", "auditor")
        r = self.client.post(f"{C}/reviews/answer", json={"token": g["token"], "accept": True}, headers={"Authorization": f"Bearer {token('user-b', email='office@b.example', email_verified=True)}", "X-Organization-Id": self.org_b})
        self.assertEqual((r.status_code, r.headers["x-error-code"]), (404, "INVITATION_INVALID"))
        g = self.grant(self.project(), accept=False)
        with self.Session() as db:
            row = db.get(CarbonGrant, g["id"])
            row.status, row.reviewer_organization_id, row.accepted_by = "ACTIVE", self.org_b, "x"
            db.commit()
        r = self.client.post(f"{C}/reviews/{g['id']}/opinion", json={"dossier_sha256": g["dossier_sha256"], "conclusion": "COMMENTS_ONLY", "comment": "mine", "conflict": False, "interest": "none"}, headers=auth("user-b", self.org_b))
        self.assertEqual((r.status_code, r.headers["x-error-code"]), (403, "NOT_OUTSIDE"))

    def test_an_invitation_opens_for_the_invited_address_once_and_in_time(self):
        p = self.project()
        g = self.grant(p, accept=False)
        answer = lambda status, who="user-b", email="office@b.example", tok=g["token"], accept=True: self.call(who, "POST", "/reviews/answer", {"token": tok, "accept": accept}, status, email)
        self.assertEqual(answer(404, email="other@b.example"), "INVITATION_INVALID")
        self.assertEqual(answer(404, email=None), "INVITATION_INVALID")
        self.assertEqual(answer(404, who="user-a"), "INVITATION_INVALID")
        self.assertEqual(answer(404, tok="x" * 43), "INVITATION_INVALID")
        self.assertEqual(self.call("user-b", "POST", "/reviews/preview", {"token": g["token"]}, email="office@b.example")["owner_name"], "Org A")
        with mock.patch("esg_rag.carbon_outside._now", lambda: _now() + dt.timedelta(days=8)):
            self.assertEqual(answer(404), "INVITATION_INVALID")
        answer(200)
        self.assertEqual(answer(404), "INVITATION_INVALID")
        with self.Session() as db:
            self.assertNotIn(g["token"], str([vars(x) for x in db.query(CarbonGrant)]))

    def test_the_end_closes_the_file(self):
        p = self.project()
        g = self.grant(p)
        with mock.patch("esg_rag.carbon_outside._now", lambda: _now() + dt.timedelta(days=31)):
            self.assertEqual(self.call("reviewer-b", "GET", f"/reviews/{g['id']}", status=409), "ACCESS_ENDED")
        self.call("user-a", "POST", f"/reviews/{g['id']}/end")
        self.assertEqual(self.call("reviewer-b", "GET", f"/reviews/{g['id']}", status=409), "ACCESS_ENDED")
        self.assertEqual(self.opine(g["id"], g["dossier_sha256"], status=409), "ACCESS_ENDED")
        self.assertEqual(self.call("reviewer-b", "GET", f"/reviews/{g['id']}/export", status=409), "ACCESS_ENDED")
        self.assertEqual([x["open"] for x in self.call("reviewer-b", "GET", "/reviews")["items"]], [False])

    def test_the_file_names_no_place_and_no_person(self):
        """S5 and the file for others."""
        site = self.site()
        with self.Session() as db:
            i = db.query(GeoRecord.id).scalar()
        p = self.project(site_id=site, location="Behind the school of Ward 7")
        self.link(p, "GEO", i, status=422)  # an outline is no observation of its own
        with self.Session() as db:
            content = {"a": 1}
            scene = GeoRecord(organization_id=self.org_a, kind="SCENE", record_key="s", site_id=site, file_sha256="f", version=1, title="Plot of Rahima", data_class="PUBLIC_OBSERVATION", data_origin="APPROVED_RECORDS", content=content, content_sha256=sha(content), observed_on=D(2025, 5, 1), created_by="somebody")
            db.add(scene)
            db.flush()
            db.add(GeoReview(organization_id=self.org_a, record_id=scene.id, decision="ACCEPTED_INTERNALLY", comment="ok", prepared_by="somebody", reviewed_by="reviewer"))
            db.commit()
            scene = scene.id
        self.link(p, "GEO", scene)
        f = self.file(p)
        r = self.call("writer", "GET", f"/records/{f['id']}/export", raw=True)
        t = self.call("writer", "GET", f"/records/{f['id']}/export?format=csv", raw=True)
        for hidden in ("Ward 7", "Rahima", "farmer", site, '"writer"', '"reviewer"', '"somebody"'):
            self.assertNotIn(hidden, r.text + t.text)
        self.assertIn("no validation body", r.text)
        kept = json.loads(r.text)
        self.assertEqual(sha(kept["content"]), kept["content_sha256"])
        seen = self.get(p, "viewer")["project"]["content"]
        self.assertEqual((seen["location"], seen["site_id"], seen["hidden"]), (None, None, "LOCATION_PROTECTED"))
        self.assertEqual(self.get(p)["project"]["content"]["location"], "Behind the school of Ward 7")
        self.assertEqual(self.call("viewer", "GET", f"/records/{f['id']}/export", status=403), "EXPORT_NOT_ALLOWED")

    def test_a_table_program_runs_nothing_from_the_file(self):
        p = self.project()
        self.link(p, "DOCUMENT", self.document("=HYPERLINK(1)"))
        f = self.call("writer", "POST", f"/projects/{p}/files", {"title": "+cmd"})
        rows = list(csv.reader(io.StringIO(self.call("writer", "GET", f"/records/{f['id']}/export?format=csv", raw=True).text)))
        cells = [c for r in rows for c in r]
        self.assertFalse([c for c in cells if re.match(r"[=+@]", c)])
        self.assertTrue([c for c in cells if "HYPERLINK" in c])


class Prices(CarbonCase):
    PRICE = {"source": "Annual report of a market observer", "url": "https://example.org/report", "permission": "quoted with source", "observed_on": "2026-01-02", "programme": "VCS", "category": "AGRICULTURE", "vintage": 2024, "basis": "PUBLISHED_AVERAGE",
             "currency": "USD", "unit": "tCO2e", "price": "4.50"}
    PLAN = {"quantity_t": "1000", "price": "4", "currency": "USD", "delivered_pct": "80", "cost_each": "0.5", "cost_yearly": "1000", "fee_pct": "10", "first_cost": "5000", "discount_pct": "8", "years": 5}

    def test_without_an_accepted_observation_there_is_no_price(self):
        m = self.call("viewer", "GET", "/prices")
        self.assertEqual((m["state"], m["groups"], m["live"]), ("UNAVAILABLE", [], False))
        i = self.call("writer", "POST", "/prices", self.PRICE)["id"]
        self.assertEqual(self.call("viewer", "GET", "/prices")["state"], "UNAVAILABLE")
        self.assertEqual(self.call("viewer", "POST", "/scenarios", {**self.PLAN, "price_id": i}, 422), "PRICE_NOT_ACCEPTED")
        self.accept(i)
        m = self.call("viewer", "GET", "/prices")
        self.assertEqual((m["state"], [(g["low"], g["count"]) for g in m["groups"]]), ("OBSERVATIONS", [("4.50", 1)]))
        s = self.call("viewer", "POST", "/scenarios", {**self.PLAN, "price_id": i})
        self.assertEqual((s["nature"], s["assumptions"]["price_source"], float(s["assumptions"]["price"])), ("SCENARIO_NOT_EXPECTED_EARNINGS", "OBSERVATION", 4.5))

    def test_a_price_needs_its_source_and_day(self):
        for k in ("source", "url", "permission", "observed_on", "vintage", "currency"):
            self.call("writer", "POST", "/prices", {a: b for a, b in self.PRICE.items() if a != k}, 422)
        self.call("writer", "POST", "/prices", {**self.PRICE, "url": "javascript:alert(1)"}, 422)
        self.call("writer", "POST", "/prices", {**self.PRICE, "price": "-1"}, 422)
        self.assertEqual(self.call("writer", "POST", "/prices", {**self.PRICE, "observed_on": "2999-01-01"}, 422), "DATE_NOT_POSSIBLE")

    def test_units_and_currencies_are_brought_together(self):
        i = self.call("writer", "POST", "/prices", {**self.PRICE, "unit": "kgCO2e", "price": "0.0045", "fx": {"currency": "BDT", "rate": "120", "source": "Bank", "day": "2026-01-02"}})
        self.assertEqual((float(i["content"]["price_t"]), float(i["content"]["converted_t"])), (4.5, 540.0))

    def test_a_scenario_changes_nothing_else(self):
        p = self.project()
        before = self.get(p)
        s = self.call("writer", "POST", f"/projects/{p}/scenarios", {"name": "What if", "assumptions": self.PLAN})
        self.assertEqual((s["content"]["nature"], s["content"]["assumptions"]["price_source"]), ("SCENARIO_NOT_EXPECTED_EARNINGS", "ASSUMPTION"))
        after = self.get(p)
        self.assertEqual({k: v for k, v in after.items() if k != "scenarios"}, {k: v for k, v in before.items() if k != "scenarios"})
        self.assertEqual(self.call("viewer", "POST", "/scenarios", {**self.PLAN, "delivered_pct": "120"}, 422), "ASSUMPTION_OUT_OF_RANGE")


class Facilities(CarbonCase):
    """S2: people who are limited to one facility."""

    def setUp(self):
        super().setUp()
        self.member(self.org_a, "local", "facility_manager", [self.fac])
        self.member(self.org_a, "local-r", "auditor", [self.fac])

    def test_they_see_their_projects_only_and_no_totals(self):
        here, there, everywhere = self.project(facility_id=self.fac), self.project(facility_id=self.fac2), self.project()
        self.assertEqual([i["id"] for i in self.call("local", "GET", "/projects")["items"]], [here])
        for p in (there, everywhere):
            for path in ("", "/history"):
                self.call("local", "GET", f"/projects/{p}{path}", status=404)
        with self.Session() as db:
            content = {"a": 1}
            g = GeoRecord(organization_id=self.org_a, kind="SCENE", record_key="s", site_id="s", file_sha256="f", version=1, title="Whole estate", data_class="PUBLIC_OBSERVATION", data_origin="APPROVED_RECORDS", content=content, content_sha256=sha(content), observed_on=D(2025, 5, 1), created_by="somebody")
            db.add(g)
            db.commit()
            g = g.id
        self.link(here, "GEO", g, accept=False)
        self.file(here)
        self.assertNotIn("Whole estate", json.dumps([self.get(here, "local"), self.call("local", "GET", f"/projects/{here}/history")]))
        self.assertEqual(self.link(here, "GEO", g, "local", 403), "FACILITY_ACCESS_ONLY")

    def test_steps_that_compare_all_projects_are_closed(self):
        self.call("local", "POST", "/projects", self.body(), 422)
        self.call("local", "POST", "/projects", self.body(facility_id=self.fac2), 404)
        p = self.call("local", "POST", "/projects", self.body(facility_id=self.fac))["id"]
        for method, path, body in (("POST", f"/projects/{p}/step", {"to": "IN_PREPARATION", "reason": "go on"}), ("POST", f"/projects/{p}/files", {"title": "x"}), ("GET", "/prices", None), ("GET", "/reviews", None)):
            self.assertEqual(self.call("local", method, path, body, 403), "FACILITY_ACCESS_ONLY")
        self.assertEqual(self.lot(p, who="local", status=403), "FACILITY_ACCESS_ONLY")

    def test_the_rules_hold_without_the_routes(self):
        """The routes refuse first. The functions behind them refuse on their own, too."""
        from esg_rag import carbon_ledger, carbon_outside, carbon_prices
        from esg_rag.auth import Principal
        p = self.project(facility_id=self.fac)
        me = Principal(sub="local", organization_id=self.org_a, role="org_owner", is_demo=False, is_platform_operator=False, facilities=frozenset({self.fac}))
        with self.Session() as db:
            for fn, args in ((cs.step, (p, "IN_PREPARATION", "go on")), (cs.freeze, (p, "x")), (cs.trace, ("x",)), (cs.outside, (p, "STATEMENT", {})), (carbon_ledger.propose_lot, (p, {})), (carbon_outside.invite, (p, {})),
                             (carbon_prices.market, ()), (carbon_prices.observe, ({},)), (carbon_prices.calculate, ({},))):
                with self.subTest(fn.__name__), self.assertRaises(cs.CodedError) as e:
                    fn(db, me, *args)
                self.assertEqual(e.exception.code, "FACILITY_ACCESS_ONLY")

    @unittest.skipUnless(TEST_DB, "row-level security: PostgreSQL only")
    def test_the_database_refuses_a_block_from_them(self):
        from esg_rag import tenancy
        p = self.project(facility_id=self.fac)
        self.lot(p, accept=False)
        with self.ServiceSession() as db:
            tenancy.bind(db, user_sub="local", organization_id=self.org_a, facilities=f"|{self.fac}|")
            row = db.query(CarbonLot).one()
            new = {c.name: getattr(row, c.name) for c in CarbonLot.__table__.columns}
            db.add(CarbonLot(**{**new, "id": "n", "client_key": "another-key", "first_no": 5000, "last_no": 5000, "quantity": 1}))
            with self.assertRaisesRegex(DBAPIError, "row-level security"):
                db.flush()


class Example(CarbonCase):
    demo_a = True

    def test_nothing_in_an_example_becomes_evidence_or_a_real_unit(self):
        """R3 and E1 in an example workspace."""
        p = self.project()
        self.link(p, "DOCUMENT", self.document())
        self.assertEqual([(e["counts"], e["why_not"]) for e in self.get(p)["evidence"]], [(False, "EXAMPLE_DATA")])
        self.fill(p, leave=("PERIOD",))
        d = self.get(p)
        self.assertEqual((d["assessment"]["verdict"], d["additionality"]["state"]), ("POTENTIALLY_APPLICABLE", "EVIDENCE_GAPS"))
        self.assertIn("does not exist", d["demonstration"])
        self.assertEqual(self.lot(p, evidence_id=None, status=422), "SIMULATED_NEEDS_MARK")
        self.assertEqual(self.lot(p, prefix="SIM-1", status=422), "SIMULATED_HAS_NO_PROOF")
        lot = self.lot(p, prefix="SIM-1", evidence_id=None)
        self.assertEqual(lot["nature"], "SIMULATED")
        self.assertEqual(self.call("viewer", "GET", "/units")["summary"]["nature"], "SIMULATED")
        for path in ("statements", "references"):
            body = {"type": "VALIDATION", "result": "POSITIVE", "body": "B", "accreditation": "x", "statement_date": "2026-01-01"} if path == "statements" else {"programme": "VCS", "reference": "1", "status_on_document": "x"}
            self.assertEqual(self.call("writer", "POST", f"/projects/{p}/{path}", {**body, "evidence_id": self.document("z.pdf")}, 409), "DEMONSTRATION_HAS_NO_OUTSIDE_BODY")


class LoadedExample(ESGApiTestCase):
    """The two invented projects of the demonstration."""

    def test_load_look_refuse_and_reset(self):
        with mock.patch.dict(os.environ, {"ESG_ACCESS_MODE": "isolated_demo"}):
            s = self.client.post("/api/esg/demo/session").json()
            as_ = lambda who: {"Authorization": f"Bearer {s['personas'][who]['token']}"}
            get = lambda path, who="contributor": self.client.get(C + path, headers=as_(who)).json()
            r = self.client.post(f"{C}/demonstration", headers=as_("contributor"))
            self.assertEqual(r.status_code, 201, r.text)
            self.assertEqual({t["attempt"]: t["refused"] for t in r.json()["tried"]}, {"THE_AUTHOR_CONFIRMS": "403", "THE_SAME_NUMBERS_AGAIN": "SERIALS_RECORDED_ALREADY", "THE_SAME_UNITS_AGAIN": "UNITS_USED_ALREADY",
                                                                                           "A_STATEMENT_OF_AN_OUTSIDE_BODY": "DEMONSTRATION_HAS_NO_OUTSIDE_BODY"})
            again = self.client.post(f"{C}/demonstration", headers=as_("contributor"))
            self.assertEqual((again.status_code, again.headers["x-error-code"]), (409, "EXAMPLE_LOADED_ALREADY"))
            coast = get(f"/projects/{r.json()['projects'][0]}")
            self.assertFalse([e for e in coast["evidence"] if e["counts"]])
            self.assertNotIn(coast["assessment"]["verdict"], ("APPLICABLE",))
            self.assertEqual((get("/projects")["validated_outside"], get("/prices")["state"], get("/units")["summary"]["nature"]), (0, "UNAVAILABLE", "SIMULATED"))
            self.assertTrue(all(x["prefix"].startswith("SIM-") for x in get("/units")["items"]))
            self.assertEqual([x["opinions"][0]["conclusion"] for x in get("/reviews", "supplier")["items"]], ["FINDINGS_OPEN"])
            self.assertEqual(self.client.post("/api/esg/demo/reset", headers=as_("owner")).status_code, 200)
            self.assertEqual((get("/projects")["all"], get("/reviews", "supplier")["items"]), (0, []))
            self.assertEqual(self.client.post(f"{C}/demonstration", headers=as_("contributor")).status_code, 201)


class NoIssuing(unittest.TestCase):
    def test_no_earlier_engine_knows_carbon_projects(self):
        """The ledger, the meters, the Observatory and the others give records to P10 and take nothing back."""
        users = sorted(f.name for f in Path(cs.__file__).parent.glob("*.py") if not f.name.startswith("carbon_") and re.search(r"\bcarbon_(evidence|integrity|ledger|market|outside|prices|router|rules|service|tables|demo)\b|esg_carbon", f.read_text(encoding="utf-8")))
        self.assertEqual(users, ["router.py", "tenancy.py"])

    def test_no_place_in_the_program_makes_a_number_or_an_issued_status(self):
        """R1. The only function that writes a block copies the numbers from the request."""
        root = Path(cs.__file__).parent
        sources = {f.name: f.read_text(encoding="utf-8") for f in root.glob("carbon_*.py")}
        self.assertGreater(len(sources), 9)
        for name, source in sources.items():
            self.assertNotRegex(source, r"""["'](TO_)?ISSUED["']""", name)
            if name != "carbon_ledger.py":
                self.assertNotRegex(source.replace("class CarbonLot(", ""), r"\bCarbonLot\(", name)
        self.assertEqual(sources["carbon_ledger.py"].count("CarbonLot("), 1)
        self.assertNotRegex(sources["carbon_ledger.py"], r"first_no\s*=\s*(max|last)|uuid|random|secrets|nextval")


@unittest.skipUnless(TEST_DB, "needs concurrent transactions: PostgreSQL only")
class AtTheSameMoment(CarbonCase):
    """C1, C2, C3: forty requests at once."""

    def together(self, n, make):
        gate = threading.Barrier(n)

        def send(i):
            who, path, body = make(i)
            gate.wait()
            return self.client.post(C + path, json=body, headers=auth(who))
        with ThreadPoolExecutor(n) as pool:
            answers = list(pool.map(send, range(n)))
        self.assertFalse([a.text for a in answers if a.status_code >= 500])
        return Counter(a.status_code for a in answers), answers

    def lot_body(self, i, first, last, key):
        return {"programme": "VCS", "registry_reference": "1", "issuance_reference": "1", "prefix": "P", "first_no": first, "last_no": last, "quantity": last - first + 1, "vintage_start": "2025-01-01", "vintage_end": "2025-12-31", "holder": "H",
                "evidence_id": self.paper, "client_key": key}

    def entry_body(self, i, first, last, key, kind="RETIRED"):
        return {"kind": kind, "first_no": first, "last_no": last, "effective_on": "2026-01-15", "counterpart": "X", "reason": "for 2025", "registry_reference": "R", "evidence_id": self.paper, "client_key": key}

    def test_forty_overlapping_blocks_in_two_projects_leave_one(self):
        self.paper = self.document()
        ps = [self.project(), self.project()]
        codes, _ = self.together(40, lambda i: (("writer", "writer-2")[i % 2], f"/projects/{ps[i % 2]}/units", self.lot_body(i, 100 + i, 200 + i, f"block-key-{i:03d}")))
        self.assertEqual(codes, {201: 1, 409: 39})

    def test_forty_uses_of_the_same_units_leave_one(self):
        lot = self.lot(self.project())["id"]
        codes, _ = self.together(40, lambda i: (("writer", "writer-2")[i % 2], f"/units/{lot}/entries", self.entry_body(i, 1 + i, 100 + i, f"entry-key-{i:03d}", ("RETIRED", "CANCELLED", "TRANSFERRED")[i % 3])))
        self.assertEqual(codes, {201: 1, 409: 39})

    def test_forty_uses_of_different_units_all_succeed_and_add_up(self):
        lot = self.lot(self.project())["id"]
        codes, _ = self.together(40, lambda i: ("writer", f"/units/{lot}/entries", self.entry_body(i, 1 + 10 * i, 10 + 10 * i, f"entry-key-{i:03d}")))
        self.assertEqual(codes, {201: 40})
        u = self.call("viewer", "GET", "/units")["summary"]
        self.assertEqual((u["left_quantity"], u["waiting_quantity"]), (600, 400))

    def test_the_same_request_forty_times_is_one_entry(self):
        lot = self.lot(self.project())["id"]
        codes, answers = self.together(40, lambda i: ("writer", f"/units/{lot}/entries", self.entry_body(i, 1, 10, "one-and-the-same")))
        self.assertEqual(codes, {201: 40})
        self.assertEqual(len({e["id"] for a in answers for e in a.json()["entries"]}), 1)

    def test_reviewers_at_once_give_one_decision_and_one_history(self):
        p = self.project()
        i = self.get(p)["project"]["id"]
        codes, _ = self.together(40, lambda n: (("reviewer", "reviewer-2")[n % 2], f"/records/{i}/decision", {"decision": ("ACCEPTED", "RETURNED")[n % 2], "comment": "at once"}))
        self.assertEqual(codes, {200: 1, 409: 39})
        with self.Session() as db:
            seq = sorted(e.seq for e in db.query(CarbonEvent).filter_by(project_id=p))
        self.assertEqual(seq, list(range(1, len(seq) + 1)))


if __name__ == "__main__":
    unittest.main()
