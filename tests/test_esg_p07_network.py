"""P07 through the API: the supplier network between two and three organizations, its permissions and what must never happen.

On PostgreSQL every request runs under row-level security as the service's own role, so these are also tests of the policies."""
import datetime as dt
import hashlib
import os
import sys
import threading
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).parent))
from esg_harness import ESGApiTestCase, TEST_DB, auth, token  # noqa: E402  (configures the environment first)

from sqlalchemy import text  # noqa: E402
from sqlalchemy.exc import DBAPIError, IntegrityError  # noqa: E402
from esg_rag import document_store, tenancy  # noqa: E402
from esg_rag.compliance_tables import SupplierLink  # noqa: E402
from esg_rag.models import ESGOrganization  # noqa: E402
from esg_rag.ledger_models import EvidenceDocument  # noqa: E402

S = "/suppliers"
PAPER = b"%PDF-1.4 supplier paper"


class NetworkCase(ESGApiTestCase):
    """Buyer A, buyer C and supplier B. Each has an owner; A also has a contributor, a reviewer, an auditor and a viewer."""

    def setUp(self):
        super().setUp()
        for sub, role in (("contrib-a", "data_contributor"), ("reviewer-a", "sustainability_controller"), ("auditor-a", "auditor"), ("viewer-a", "executive_viewer")):
            self.add_member(self.org_a, sub, role)
        self.add_member(self.org_b, "helper-b", "data_contributor")
        self.org_c = self.client.post("/api/esg/organizations", json={"name": "Org C"}, headers=auth("user-c")).json()["id"]
        self.add_member(self.org_c, "contrib-c", "data_contributor")
        self.add_member(self.org_c, "reviewer-c", "sustainability_controller")
        self.period = self.make_period("user-a")
        self.period_c = self.make_period("user-c")

    def make_period(self, who, year=2025):
        return self.call("POST", who, "/periods", {"name": str(year), "start_date": f"{year}-01-01", "end_date": f"{year}-12-31", "boundary_method": "operational_control"}, 201)["id"]

    def call(self, method, who, path, body=None, status=200, email=None, raw=False):
        headers = {"Authorization": f"Bearer {token(who, email=email, email_verified=True) if email else token(who)}"}
        res = self.client.request(method, f"/api/esg{path}", json=body, headers=headers)
        self.assertEqual(res.status_code, status, f"{method} {path} as {who}: {res.text[:400]}")
        if raw:
            return res
        return res.json() if status < 400 and res.content else res.headers.get("x-error-code")

    def invite(self, who="user-a", email="office@b.example", name="Supplier B"):
        return self.call("POST", who, f"{S}/invitations", {"supplier_name": name, "email": email}, 201)

    def accept(self, tok, who="user-b", email="office@b.example", status=200, accept=True, version="1"):
        return self.call("POST", who, f"{S}/invitations/answer", {"token": tok, "accept": accept, "consent_version": version}, status, email)

    def link(self, buyer="user-a"):
        made = self.invite(buyer)
        self.accept(made["token"])
        return made["id"]

    def ask(self, link, who="contrib-a", period=None, status=201, **kw):
        body = {"period_id": period or self.period, "title": "Yarn 2025", "boundary": "cradle_to_gate",
                "items": [{"code": "yarn", "label": "Cotton yarn", "unit": "kg", "category": "cat_1_purchased_goods"}], **kw}
        got = self.call("POST", who, f"{S}/links/{link}/requests", body, status)
        return got["id"] if status == 201 else got

    def document(self, org=None, sub="user-b", content=PAPER, end="2025-12-31", name="statement.pdf"):
        digest = hashlib.sha256(content).hexdigest()
        with mock.patch.dict(os.environ, {"ESG_RETAIN_SOURCE_DOCUMENTS": "true"}):
            document_store.save_document(org or self.org_b, content, digest)
        with self.Session() as db:
            doc = EvidenceDocument(organization_id=org or self.org_b, document_type="supplier_declaration", origin="upload", filename=name, media_type="application/pdf", size_bytes=len(content), sha256=digest,
                                   period_start=dt.date(2025, 1, 1) if end > "2025" else dt.date(2023, 1, 1), period_end=dt.date.fromisoformat(end), status="NEEDS_REVIEW", file_status="RETAINED", uploaded_by=sub)
            db.add(doc)
            db.commit()
            return doc.id

    def share(self, link, doc, status=201, **kw):
        return self.call("POST", "user-b", f"{S}/shares", {"link_id": link, "document_id": doc, **kw}, status)

    def line(self, doc, **kw):
        return {"item": "yarn", "facility": "Mill 1", "product": "Ne 30", "amount": 1000, "unit": "kg", "period_start": "2025-01-01", "period_end": "2025-12-31", "boundary": "cradle_to_gate", "emissions_kg": 3100,
                "methodology": "Own calculation", "factor_source": "Own meter readings", "uncertainty_pct": 20, "documents": [doc], **kw}

    def send(self, request, lines, key="key-00000001", status=201, who="user-b", confidential=False):
        return self.call("POST", who, f"{S}/requests/{request}/submissions", {"content": {"lines": lines}, "confidential": confidential, "idempotency_key": key}, status)

    def decide(self, submission, decision="ACCEPTED", who="reviewer-a", status=201):
        return self.call("POST", who, f"{S}/submissions/{submission}/decision", {"decision": decision, "comment": "Checked"}, status)

    def exchange(self, confidential=False, content=PAPER, **kw):
        """An open relationship with one sent answer: (link, request, submission, document, share)."""
        link, doc = self.link(), self.document(content=content)
        request = self.ask(link)
        share = self.share(link, doc)["id"]
        sent = self.send(request, [self.line(doc, **kw)], confidential=confidential)["id"]
        return link, request, sent, doc, share


class Workflow(NetworkCase):
    def test_from_invitation_to_a_reviewed_scope3_record(self):
        link, request, sent, doc, share = self.exchange()
        seen = self.call("GET", "reviewer-a", f"{S}/requests/{request}")
        self.assertEqual((seen["side"], seen["status"], [v["version"] for v in seen["versions"]]), ("buyer", "SUBMITTED", [1]))
        self.assertEqual([f["code"] for f in seen["versions"][0]["findings"]], ["CLAIM_NOT_VERIFIED"])
        self.assertNotIn("created_by", seen["versions"][0])  # the supplier's people are not the buyer's business
        res = self.call("GET", "reviewer-a", f"{S}/shares/{share}/file", raw=True)
        self.assertEqual((res.content, res.headers["x-content-sha256"]), (PAPER, hashlib.sha256(PAPER).hexdigest()))

        self.assertEqual(self.decide(sent, "MORE_EVIDENCE")["decision"], "MORE_EVIDENCE")
        self.assertEqual(self.call("GET", "user-b", f"{S}/requests/{request}")["status"], "MORE_EVIDENCE")
        second = self.send(request, [self.line(doc, emissions_kg=3200)], key="key-00000002")
        self.assertEqual(second["version"], 2)
        decision = self.decide(second["id"])["id"]
        self.assertEqual(self.send(request, [self.line(doc)], key="key-00000003", status=409), "REQUEST_CLOSED")

        made = self.call("POST", "contrib-a", f"{S}/decisions/{decision}/scope3", {"line": 1}, 201)
        self.assertEqual((made["status"], made["emissions_kg"]), ("DRAFT", 3200.0))
        self.assertEqual(self.call("POST", "contrib-a", f"{S}/decisions/{decision}/scope3", {"line": 1}, 409), "ALREADY_PROPOSED")
        with self.engine.connect() as c:
            row = c.execute(text("SELECT status, created_by, factor_source, supplier_name FROM esg_scope3_record")).one()
        self.assertEqual((row.status, row.created_by, row.supplier_name), ("DRAFT", "contrib-a", "Supplier B"))
        self.assertIn("not verified", row.factor_source)

        history = self.call("GET", "auditor-a", "/compliance/history")
        self.assertEqual({e["action"] for e in history["items"]} & {"supplier.invite", "supplier_request.create", "supplier_decision.make", "supplier_document.read"},
                         {"supplier.invite", "supplier_request.create", "supplier_decision.make", "supplier_document.read"})

    def test_scope3_quality_names_what_is_open_and_gives_no_score(self):
        _, request, *_ = self.exchange()
        q = self.call("GET", "viewer-a", f"/compliance/scope3-quality?period_id={self.period}")
        self.assertEqual([(a["request_id"], a["quality"]["with_remarks"]) for a in q["answers"]], [(request, 1)])
        self.assertEqual(len(q["categories"]), 15)
        self.assertNotIn("score", str(q).lower())

    def test_two_suppliers_of_one_buyer_and_one_supplier_of_two_buyers(self):
        first, other = self.link(), self.link("user-c")
        doc, secret = self.document(), self.document(content=PAPER + b" for C only", name="for-c.pdf")
        for_a, for_c = self.ask(first), self.ask(other, "contrib-c", self.period_c, title="Order of C")
        self.share(first, doc)
        share_c = self.share(other, secret)["id"]
        self.send(for_a, [self.line(doc)])
        sent_c = self.send(for_c, [self.line(secret, amount=77)], key="key-c-000001")["id"]
        listed = self.call("GET", "user-b", f"{S}/requests")
        self.assertEqual({r["title"] for r in listed["received"]}, {"Yarn 2025", "Order of C"})
        everything = str(self.call("GET", "user-a", f"{S}/requests")) + str(self.call("GET", "user-a", S)) + str(self.call("GET", "user-a", f"{S}/requests/{for_a}"))
        for word in ("Order of C", "Org C", "for-c.pdf", sent_c, self.org_c, self.org_b):
            self.assertNotIn(word, everything)
        for path in (f"{S}/requests/{for_c}", f"{S}/shares/{share_c}/file"):
            self.call("GET", "user-a", path, status=404)
        self.call("POST", "reviewer-a", f"{S}/submissions/{sent_c}/decision", {"decision": "REJECTED", "comment": "Refused"}, 404)
        # A document shared with one buyer cannot support an answer to the other.
        self.assertEqual(self.send(self.ask(first, title="Second"), [self.line(secret)], key="key-a-000002", status=422), "DOCUMENT_NOT_SHARED")


class Invitations(NetworkCase):
    def test_a_token_needs_the_invited_verified_address_and_works_once(self):
        made = self.invite()
        self.assertEqual(self.call("GET", "user-a", S)["suppliers"][0].get("token"), None)
        bad = [("user-c", "other@c.example"), ("user-b", None), ("user-b", "office@b.example.evil.example")]
        for who, email in bad:
            self.assertEqual(self.accept(made["token"], who, email, 404), "INVITATION_INVALID")
        self.assertEqual(self.accept("x" * 43, status=404), "INVITATION_INVALID")
        self.call("POST", "helper-b", f"{S}/invitations/answer", {"token": made["token"], "accept": True, "consent_version": "1"}, 403, "office@b.example")
        self.assertEqual(self.accept(made["token"], version="0", status=422), "CONSENT_NEEDED")
        self.assertEqual(self.call("POST", "user-b", f"{S}/invitations/preview", {"token": made["token"]}, 200, "office@b.example")["buyer_name"], "Org A")
        self.assertEqual(self.accept(made["token"])["status"], "ACTIVE")
        self.assertEqual(self.accept(made["token"], status=404), "INVITATION_INVALID")
        with self.engine.connect() as c:
            stored = str(c.execute(text("SELECT * FROM esg_supplier_link")).all()) + str(c.execute(text("SELECT data FROM esg_audit_event")).all())
        self.assertNotIn(made["token"], stored)

    def test_expired_declined_and_ended_invitations_are_closed(self):
        made = self.invite()
        with self.Session() as db:
            db.query(SupplierLink).update({"expires_at": dt.datetime.now(dt.timezone.utc) - dt.timedelta(seconds=1)})
            db.commit()
        self.assertEqual(self.accept(made["token"], status=404), "INVITATION_INVALID")
        again = self.invite()  # an expired one does not stand in the way
        self.assertEqual(self.accept(again["token"], accept=False)["status"], "DECLINED")
        self.assertEqual(self.accept(again["token"], status=404), "INVITATION_INVALID")
        third = self.invite()
        self.assertEqual(self.call("POST", "user-a", f"{S}/invitations", {"supplier_name": "B", "email": "Office@B.example"}, 409), "SUPPLIER_ALREADY_INVITED")
        self.call("POST", "user-a", f"{S}/links/{third['id']}/end", {"reason": "Wrong address"})
        self.assertEqual(self.accept(third["token"], status=404), "INVITATION_INVALID")

    def test_nobody_invites_or_accepts_for_themselves_and_demonstrations_stay_apart(self):
        own = self.invite(email="a@a.example")
        self.assertEqual(self.accept(own["token"], "user-a", "a@a.example", 404), "INVITATION_INVALID")
        for who in ("contrib-a", "reviewer-a", "viewer-a"):
            self.call("POST", who, f"{S}/invitations", {"supplier_name": "x", "email": "x@x.example"}, 403)
        with self.Session() as db:  # a demonstration organization is made as one: the database refuses to turn a real one into it
            demo = ESGOrganization(name="Demo", is_demo=True, created_by_sub="demo-owner")
            db.add(demo)
            db.commit()
            self.add_member(demo.id, "demo-owner", "org_owner")
        self.assertEqual(self.accept(self.invite()["token"], "demo-owner", status=404), "INVITATION_INVALID")


class Permissions(NetworkCase):
    def test_every_route_refuses_the_wrong_side_and_the_wrong_role(self):
        link, request, sent, doc, share = self.exchange()
        line = self.line(doc)
        for who in ("viewer-a", "auditor-a", "user-c", "contrib-c"):
            self.call("POST", who, f"{S}/links/{link}/requests", {"period_id": self.period, "title": "x", "boundary": "cradle_to_gate", "items": [{"code": "a", "label": "a", "unit": "kg"}]}, 403 if who.endswith("-a") else 404)
        self.call("POST", "user-b", f"{S}/links/{link}/requests", {"period_id": self.period, "title": "x", "boundary": "cradle_to_gate", "items": [{"code": "a", "label": "a", "unit": "kg"}]}, 404)
        self.send(request, [line], key="key-from-buyer", who="user-a", status=404)  # the buyer cannot answer its own request
        self.send(request, [line], key="key-from-helper", who="helper-b", status=403)  # a contributor prepares, an administrator sends
        self.call("PUT", "helper-b", f"{S}/requests/{request}/draft", {"content": {"lines": [line]}}, 201)
        self.assertIsNone(self.call("GET", "user-a", f"{S}/requests/{request}").get("draft"))
        self.decide(sent, who="contrib-a", status=403)
        self.decide(sent, who="user-b", status=404)
        self.decide(sent, who="reviewer-c", status=404)
        self.call("POST", "user-a", f"{S}/shares/{share}/revoke", status=404)
        self.call("POST", "user-a", f"{S}/shares", {"link_id": link, "document_id": doc}, 404)
        self.call("GET", "user-c", f"{S}/requests/{request}", status=404)
        self.call("GET", "user-a", f"/evidence-documents/{doc}", status=404)  # never by document id, even with a permission
        self.call("GET", "user-a", f"/evidence-documents/{doc}/file", status=404)

    def test_the_person_who_asked_does_not_decide(self):
        link, doc = self.link(), self.document()
        self.share(link, doc)
        sent = self.send(self.ask(link, "user-a"), [self.line(doc)])["id"]
        self.decide(sent, who="user-a", status=403)
        self.decide(sent, "INCOMPLETE")

    def test_confidential_answers_are_open_to_named_roles_only(self):
        link, request, sent, doc, share = self.exchange(confidential=True)
        secret = self.share(link, self.document(content=PAPER + b"2", name="formula.pdf"), confidential=True)["id"]
        for who in ("viewer-a", "auditor-a", "contrib-a"):
            seen = self.call("GET", who, f"{S}/requests/{request}")
            self.assertEqual((seen["versions"][0]["hidden"], seen["versions"][0]["content"]), (True, None))
            self.assertNotIn("formula.pdf", str(seen))
            self.call("GET", who, f"{S}/shares/{secret}/file", status=404)
        self.assertEqual(self.decide(sent, who="auditor-a", status=403), "CONFIDENTIAL")
        self.assertEqual(self.call("GET", "reviewer-a", f"{S}/requests/{request}")["versions"][0]["content"]["lines"][0]["amount"], 1000)
        decision = self.decide(sent)["id"]
        self.assertIsNone(self.call("GET", "contrib-a", f"{S}/requests/{request}")["decisions"][0]["accepted"])
        self.call("POST", "contrib-a", f"{S}/decisions/{decision}/scope3", {"line": 1}, 404)

    def test_a_document_taken_back_is_closed_at_once(self):
        link, request, sent, doc, share = self.exchange()
        self.call("GET", "reviewer-a", f"{S}/shares/{share}/file", raw=True)
        self.call("POST", "user-b", f"{S}/shares/{share}/revoke")
        self.call("GET", "reviewer-a", f"{S}/shares/{share}/file", status=404)
        self.assertEqual(self.call("GET", "reviewer-a", f"{S}/requests/{request}")["documents"], [])
        self.assertEqual(self.decide(sent, status=409), "OPEN_FINDINGS")
        self.share(link, doc)  # shared again with a new permission; the old one stays closed
        self.call("GET", "reviewer-a", f"{S}/shares/{share}/file", status=404)
        self.decide(sent)

    def test_the_end_of_a_relationship_closes_everything_but_the_buyers_own_decision(self):
        for ender in ("user-a", "user-b"):
            with self.subTest(ender):
                link, request, sent, doc, share = self.exchange(content=PAPER + ender.encode())
                self.decide(sent)
                self.call("POST", ender, f"{S}/links/{link}/end", {"reason": "Contract over"})
                seen = self.call("GET", "reviewer-a", f"{S}/requests/{request}")
                self.assertEqual((seen["versions"], seen["documents"], seen["status"]), ([], [], "ACCEPTED"))
                self.assertEqual(seen["decisions"][0]["accepted"][0]["amount"], 1000)
                self.call("GET", "reviewer-a", f"{S}/shares/{share}/file", status=404)
                self.call("GET", "user-b", f"{S}/requests/{request}", status=404)
                self.assertEqual(self.call("GET", "user-b", f"{S}/requests")["received"], [])
                self.assertEqual(self.ask(link, status=409), "RELATIONSHIP_NOT_ACTIVE")

    def test_a_file_is_refused_when_its_bytes_changed(self):
        *_, share = self.exchange()
        with mock.patch.object(document_store, "read_document", return_value=b"something else"):
            self.assertEqual(self.call("GET", "reviewer-a", f"{S}/shares/{share}/file", status=404), "FILE_NOT_STORED")


class Integrity(NetworkCase):
    def test_a_repeated_submission_is_one_submission(self):
        link, request, sent, doc, _ = self.exchange()
        again = self.send(request, [self.line(doc)])
        self.assertEqual((again["id"], again["repeated"]), (sent, True))
        self.assertEqual(self.send(request, [self.line(doc, amount=5)], status=409), "KEY_USED_FOR_OTHER_CONTENT")
        self.assertEqual(self.send(request, [self.line(doc)], key="key-00000009", status=409), "STILL_UNDER_REVIEW")

    def test_blocking_findings_stop_acceptance(self):
        link, doc, old = self.link(), self.document(), self.document(content=PAPER + b"old", end="2023-12-31", name="old.pdf")
        for d in (doc, old):
            self.share(link, d)
        cases = {"UNIT_DIFFERS": {"unit": "t"}, "PERIOD_OUTSIDE": {"period_end": "2026-03-31"}, "BOUNDARY_DIFFERS": {"boundary": "gate_to_gate"}, "METHOD_MISSING": {"methodology": None},
                 "FACTOR_WITHOUT_SOURCE": {"factor_source": None}, "EVIDENCE_MISSING": {"documents": []}, "SHARE_MISSING": {"joint_ownership": True}, "ALLOCATION_UNCLEAR": {"shared_site": True}}
        for n, (code, change) in enumerate(cases.items()):
            with self.subTest(code):
                sent = self.send(self.ask(link, title=code), [self.line(doc, **change)], key=f"key-case-{n:04}")["id"]
                self.assertEqual(self.decide(sent, status=409), "OPEN_FINDINGS")
                self.assertIn(code, [f["code"] for f in self.decide(sent, "INCOMPLETE")["findings"]])
        sent = self.send(self.ask(link, title="old"), [self.line(old)], key="key-case-old")["id"]
        self.assertIn("DOCUMENT_OUTDATED", [f["code"] for f in self.decide(sent)["findings"]])  # a remark: a person decided
        sent = self.send(self.ask(link, title="conflict"), [self.line(doc, emissions_kg=9000)], key="key-case-conflict")["id"]
        self.assertEqual(self.decide(sent, status=409), "OPEN_FINDINGS")

    def test_two_reviewers_at_the_same_moment_make_one_decision(self):
        self.add_member(self.org_a, "second-a", "sustainability_controller")
        *_, sent, _, _ = self.exchange()
        if not TEST_DB:  # one shared connection in memory: the second request simply comes later
            self.decide(sent)
            self.assertEqual(self.decide(sent, "REJECTED", "second-a", 409), "ALREADY_DECIDED")
            return
        found, gate = [], threading.Barrier(2)

        def one(who, decision):
            gate.wait()
            found.append(self.client.post(f"/api/esg{S}/submissions/{sent}/decision", json={"decision": decision, "comment": "At once"}, headers=auth(who)).status_code)
        threads = [threading.Thread(target=one, args=a) for a in (("reviewer-a", "ACCEPTED"), ("second-a", "REJECTED"))]
        [t.start() for t in threads]
        [t.join() for t in threads]
        self.assertEqual(sorted(found), [201, 409])

    def test_the_database_refuses_changes_to_the_exchange(self):
        *_, sent, _, _ = self.exchange()
        self.decide(sent)
        with self.engine.connect() as c:
            for t in ("esg_supplier_request", "esg_supplier_submission", "esg_supplier_decision"):
                for sql in (f"UPDATE {t} SET organization_id = organization_id", f"DELETE FROM {t}"):
                    with self.assertRaisesRegex(DBAPIError, "append-only"):
                        c.execute(text(sql))
                    c.rollback()
            with self.assertRaises(IntegrityError):  # the same person asking and deciding
                c.execute(text("INSERT INTO esg_supplier_decision (id, organization_id, link_id, request_id, submission_id, submission_version, submission_sha256, decision, comment, findings, confidential, requested_by, decided_by, decided_at) "
                               "SELECT 'x', organization_id, link_id, request_id, 'other', 9, submission_sha256, decision, comment, findings, confidential, requested_by, requested_by, decided_at FROM esg_supplier_decision"))
            c.rollback()

    def test_strict_input(self):
        link, doc = self.link(), self.document()
        request = self.ask(link)
        for bad in ({"price": 3}, {"amount": -1}, {"amount": "NaN"}, {"allocation_share_pct": 101}, {"verification": "certified"}):
            self.send(request, [self.line(doc, **bad)], status=422)
        self.send(request, [], status=422)


@unittest.skipUnless(TEST_DB, "row-level security exists on PostgreSQL only")
class Policies(NetworkCase):
    """The database on its own: what a session bound to one organization can see and change if a query forgets every filter."""

    def rows(self, org, table, **more):
        with self.ServiceSession() as db:
            tenancy.bind(db, organization_id=org, **more)
            return db.execute(text(f"SELECT count(*) FROM {table}")).scalar()

    def test_each_side_sees_its_part_only_while_the_relationship_is_active(self):
        link, request, sent, doc, share = self.exchange()
        self.decide(sent)
        tables = ("esg_supplier_link", "esg_supplier_request", "esg_supplier_submission", "esg_supplier_decision", "esg_supplier_share")
        for org in (self.org_a, self.org_b):
            self.assertEqual([self.rows(org, t) for t in tables], [1] * 5)
        self.assertEqual([self.rows(self.org_c, t) for t in tables], [0] * 5)
        self.assertEqual([self.rows("", t) for t in tables], [0] * 5)
        self.assertEqual((self.rows(self.org_a, "esg_evidence_document"), self.rows(self.org_b, "esg_evidence_document")), (0, 1))
        self.call("POST", "user-b", f"{S}/links/{link}/end", {"reason": "Over"})
        self.assertEqual([self.rows(self.org_a, t) for t in tables], [1, 1, 0, 1, 0])
        self.assertEqual([self.rows(self.org_b, t) for t in tables], [1, 0, 1, 0, 1])

    def test_no_side_writes_the_other_sides_rows(self):
        self.exchange()
        for org, sql in ((self.org_a, "UPDATE esg_supplier_share SET revoked_at = NULL, confidential = false"), (self.org_b, "UPDATE esg_supplier_link SET verification = 'EVIDENCE_CHECKED'"),
                         (self.org_c, "UPDATE esg_supplier_link SET status = 'REVOKED'"), (self.org_c, "UPDATE esg_supplier_share SET revoked_at = now()")):
            with self.subTest(sql), self.ServiceSession() as db:
                tenancy.bind(db, organization_id=org)
                try:
                    self.assertEqual(db.execute(text(sql)).rowcount, 0)
                except DBAPIError as e:
                    self.assertIn("row-level security", str(e))

    def test_a_token_opens_one_row_and_only_for_the_accepting_organization(self):
        made = self.invite()
        digest = hashlib.sha256(made["token"].encode()).hexdigest()
        self.invite(email="else@e.example", name="Else")
        self.assertEqual(self.rows(self.org_b, "esg_supplier_link"), 0)
        self.assertEqual(self.rows(self.org_b, "esg_supplier_link", invitation_sha256=digest), 1)
        for values in ("supplier_organization_id = '" + self.org_c + "', status = 'ACTIVE', accepted_by = 'x'", "status = 'INVITED', supplier_name = 'changed'"):
            with self.ServiceSession() as db, self.assertRaisesRegex(DBAPIError, "row-level security"):
                tenancy.bind(db, organization_id=self.org_b, invitation_sha256=digest)
                db.execute(text(f"UPDATE esg_supplier_link SET {values}"))


if __name__ == "__main__":
    unittest.main()
