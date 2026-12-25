"""P09-R01: people who are limited to single facilities. The role says what somebody may do, the assignment says where.
The sweep over every route is in test_esg_cross_tenant_sweep; here are the ways to get around the border."""
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(__file__))
from esg_harness import TEST_DB, auth, pdf_page  # noqa: E402
from test_esg_p09_meters import M, MeterCase  # noqa: E402
from sqlalchemy import select, text, update  # noqa: E402
from sqlalchemy.exc import DBAPIError, IntegrityError  # noqa: E402
from esg_rag import tenancy  # noqa: E402
from esg_rag.auth import ROLE_PERMISSIONS, Principal  # noqa: E402
from esg_rag.ledger_models import AuditEvent, Facility  # noqa: E402
from esg_rag.meter_registry import note  # noqa: E402
from esg_rag.meter_tables import Device, Incident, MeterPoint, MeterSetting, Reading  # noqa: E402
from esg_rag.models import ESG_ROLES, ESGMembership, FacilityAssignment  # noqa: E402

API = "/api/esg"


class FacilityAccess(MeterCase):
    """Two facilities. `here` has the people of these tests, `self.fac` has the meters."""

    def setUp(self):
        super().setUp()
        self.here = self.api("user-a", "POST", "/facilities", {**self.facility_body(), "name": "Here"}, 201)["id"]

    def facility_body(self):
        with self.Session() as db:
            f = db.get(Facility, self.fac)
            return {"legal_entity_id": f.legal_entity_id, "country": f.country, "grid_region": f.grid_region}

    def api(self, who, method, path, body=None, status=200, org=None):
        r = self.client.request(method, API + path, json=body, headers=auth(who, org))
        self.assertEqual(r.status_code, status, f"{method} {path} as {who}: {r.text}")
        return r.json() if r.content else None

    def refused(self, who, method, path, body=None, status=403, code="FACILITY_ACCESS_ONLY"):
        r = self.client.request(method, API + path, json=body, headers=auth(who))
        self.assertEqual((r.status_code, r.headers.get("X-Error-Code")), (status, code), f"{method} {path} as {who}: {r.text}")

    def person(self, sub, role, *facilities, access="ASSIGNED"):
        with self.Session() as db:
            m = ESGMembership(organization_id=self.org_a, user_sub=sub, role=role, facility_access=access)
            db.add(m)
            db.commit()
            i = m.id
        if facilities:
            self.api("user-a", "PUT", f"/members/{i}/facilities", {"facility_ids": list(facilities)})
        return i

    def incident(self, facility=None, subject=None):
        """One about a point at the facility; written directly, because this is about who may see it."""
        with self.Session() as db:
            from esg_rag.ledger_models import _now
            i = Incident(organization_id=self.org_a, facility_id=facility or self.fac, subject="POINT", subject_id=subject, origin="PHYSICAL", rule="LIMIT", rules_version="t", severity="high",
                         state="DETECTED", first_at=_now(), last_at=_now(), findings=1, details={}, detected_at=_now())
            db.add(i)
            db.commit()
            return i.id


class Border(FacilityAccess):
    def test_nothing_by_default(self):
        self.person("new", "facility_manager")
        self.assertEqual(self.api("new", "GET", "/facilities")["items"], [])
        self.assertEqual(self.api("new", "GET", "/meters/overview")["facilities"], [])
        self.assertEqual(self.api("new", "GET", "/evidence-documents")["total"], 0)
        for path in ("/legal-entities", "/activities", "/audit-events", "/members", "/base-year-policy", "/climate/alerts"):
            self.refused("new", "GET", path)

    def test_every_route_is_closed_until_it_is_opened(self):
        """Whoever adds a route has to decide. Which ones are open is written down here."""
        self.person("m", "auditor", self.here)
        opened = set()
        for path, ops in self.client.app.openapi()["paths"].items():
            for method in ops:
                url = path
                while "{" in url:
                    url = url[:url.index("{")] + "1" + url[url.index("}") + 1:]
                r = self.client.request(method.upper(), url, headers=auth("m"), json={})
                if r.headers.get("X-Error-Code") != "FACILITY_ACCESS_ONLY":
                    opened.add(f"{method.upper()} {path[len(API):]}")
        prefixes = {o.split(" ")[1].split("/")[1] for o in opened}
        self.assertEqual(prefixes - {"meters", "bills", "bill-values", "bill-analysis", "bill-parameters", "bill-profiles", "document-intelligence", "evidence-documents", "carbon"},
                         {"facilities", "periods", "activity-types",                    # lists the workspace needs; read only
                          "me", "organizations", "health", "invitations", "demo"})      # the person, not the organization
        self.assertEqual({o for o in opened if o.split(" ")[1].split("/")[1] in ("facilities", "periods", "activity-types", "organizations", "invitations")},
                         {"GET /facilities", "GET /periods", "GET /activity-types", "GET /organizations", "POST /organizations", "POST /invitations/accept"})
        carbon = {f"{m.upper()} {p[len(API):]}" for p, ops in self.client.app.openapi()["paths"].items() if p.startswith(f"{API}/carbon") for m in ops}
        self.assertEqual({o.replace("/carbon", "") for o in carbon - opened}, {  # they compare all projects, show totals of the organization, or give a file away
            "POST /projects/{project_id}/step", "POST /projects/{project_id}/statements", "POST /projects/{project_id}/references", "POST /projects/{project_id}/assignments", "POST /projects/{project_id}/files", "POST /projects/{project_id}/units",
            "POST /projects/{project_id}/invitations", "POST /projects/{project_id}/scenarios", "GET /records/{record_id}/trace", "GET /records/{record_id}/export", "POST /reviews/preview", "POST /reviews/answer", "GET /reviews", "GET /reviews/{grant_id}",
            "GET /reviews/{grant_id}/export", "POST /reviews/{grant_id}/opinion", "POST /reviews/{grant_id}/end", "GET /prices", "POST /prices", "POST /scenarios", "POST /demonstration"})
        self.assertNotIn("POST /meters/devices/{device_id}/keys", opened)
        self.assertNotIn("DELETE /bills/{bill_id}/document", opened)

    def test_a_manager_works_at_the_own_facility_only(self):
        self.person("manager", "facility_manager", self.here)
        body = {"origin": "PHYSICAL", "role": "GATEWAY", "maker": "TEST", "model": "T"}
        mine = self.ok("manager", "POST", "/devices", {**body, "facility_id": self.here, "name": "mine", "serial": "S-1"})["id"]
        self.no(404, None, "manager", "POST", "/devices", {**body, "facility_id": self.fac, "name": "theirs", "serial": "S-2"})
        theirs = self.device("S-3")
        self.no(404, None, "manager", "GET", f"/devices/{theirs}")
        self.no(404, None, "manager", "POST", f"/devices/{theirs}/state", {"state": "REMOVED", "reason": "not mine"})
        self.no(422, "GATEWAY_DOES_NOT_FIT", "contrib-a", "POST", "/devices", {**body, "role": "METER", "facility_id": self.fac, "gateway_id": mine, "name": "x", "serial": "S-4"})
        self.no(404, None, "manager", "POST", "/devices", {**body, "role": "METER", "facility_id": self.here, "gateway_id": theirs, "name": "x", "serial": "S-4"})
        self.assertEqual([d["name"] for d in self.ok("manager", "GET", "/overview")["devices"]], ["mine"])
        self.no(404, None, "manager", "GET", f"/overview?facility_id={self.fac}")

    def test_a_name_taken_elsewhere_is_a_plain_refusal(self):
        self.person("manager", "facility_manager", self.here)
        self.device("TAKEN")
        body = {"facility_id": self.here, "origin": "PHYSICAL", "role": "GATEWAY", "name": "n", "maker": "TEST", "model": "T", "serial": "TAKEN"}
        r = self.client.post(M + "/devices", json=body, headers=auth("manager"))
        self.assertEqual((r.status_code, r.headers["X-Error-Code"]), (409, "DEVICE_EXISTS"))
        self.assertNotIn(self.fac, r.text)
        self.assertEqual(self.ok("manager", "GET", "/overview")["devices"], [])

    def test_documents(self):
        self.person("manager", "facility_manager", self.here)
        self.refused("manager", "POST", "/evidence-documents", {"document_type": "electricity_bill"}, 422, "FACILITY_NEEDED")
        self.refused("manager", "POST", "/evidence-documents", {"document_type": "other"}, 422, "FACILITY_NEEDED")
        self.refused("manager", "POST", "/evidence-documents", {"document_type": "electricity_bill", "facility_id": self.fac}, 404, None)
        theirs = self.api("contrib-a", "POST", "/evidence-documents", {"document_type": "electricity_bill", "facility_id": self.fac}, 201)["id"]
        whole = self.api("contrib-a", "POST", "/evidence-documents", {"document_type": "other"}, 201)["id"]
        mine = self.api("manager", "POST", "/evidence-documents", {"document_type": "electricity_bill", "facility_id": self.here}, 201)["id"]
        self.assertEqual([d["id"] for d in self.api("manager", "GET", "/evidence-documents")["items"]], [mine])
        for i in (theirs, whole):
            for method, path in (("GET", ""), ("GET", "/file"), ("GET", "/file/pages/1"), ("POST", "/archive")):
                self.refused("manager", method, f"/evidence-documents/{i}{path}", {} if method == "POST" else None, 404, None)
            r = self.client.post(f"{API}/evidence-documents/{i}/file", files={"file": ("a.pdf", pdf_page("x"))}, headers=auth("manager"))
            self.assertEqual(r.status_code, 404)

    def test_an_operator_looks_after_incidents_and_changes_nothing_else(self):
        self.assertEqual(ROLE_PERMISSIONS["facility_operator"], {"read", "operate"})
        g = self.device("G")
        p = self.point("P", g)
        self.person("op", "facility_operator", self.fac)
        self.person("far", "facility_operator", self.here)
        i = self.incident(subject=p)
        self.no(404, None, "far", "GET", f"/incidents/{i}")
        self.no(404, None, "far", "POST", f"/incidents/{i}", {"action": "acknowledge"})
        self.assertEqual(self.ok("far", "GET", "/incidents")["total"], 0)
        self.no(422, "NOT_A_MEMBER", "op", "POST", f"/incidents/{i}", {"action": "investigate", "assigned_to": "far"})
        self.assertEqual(self.ok("op", "POST", f"/incidents/{i}", {"action": "investigate"})["incident"]["assigned_to"], "op")
        for action in ("resolve", "dismiss"):
            self.no(403, None, "op", "POST", f"/incidents/{i}", {"action": action, "comment": "done", "outcome": "EXPECTED"})
        self.no(403, None, "op", "POST", "/incidents/check")
        self.no(403, None, "op", "POST", f"/points/{p}/settings", {"valid_from": "2025-01-01T00:00:00Z", "device_id": g, "content": {"every_s": 60}, "reason": "faster"})
        self.no(403, None, "op", "POST", f"/devices/{g}/state", {"state": "REMOVED", "reason": "gone"})

    def test_an_executive_reader_does_not_operate(self):
        p = self.point("P", self.device("G"))
        self.person("reader", "executive_viewer", self.fac)
        self.no(403, None, "reader", "POST", f"/incidents/{self.incident(subject=p)}", {"action": "comment", "comment": "hello"})


class Escalation(FacilityAccess):
    def test_nobody_gives_themselves_more(self):
        me = self.person("manager", "facility_manager", self.here)
        self.refused("manager", "PUT", f"/members/{me}/facilities", {"facility_ids": [self.fac]})
        self.refused("manager", "PATCH", f"/members/{me}", {"facility_access": "ALL"})
        self.refused("manager", "POST", "/invitations", {"email": "x@example.org", "role": "esg_admin"})
        r = self.client.patch(f"{API}/members/{me}", json={"facility_access": "ALL"}, headers=auth("contrib-a"))
        self.assertEqual(r.status_code, 403)

    def test_headers_and_parameters_do_not_widen_it(self):
        self.person("manager", "facility_manager", self.here)
        h = {**auth("manager", self.org_a), "X-Facility-Id": self.fac, "X-Facilities": self.fac}
        self.assertEqual([f["id"] for f in self.client.get(f"{API}/facilities", headers=h).json()["items"]], [self.here])
        self.assertEqual(self.client.get(f"{M}/balance?facility_id={self.fac}&start=2025-01-01&end=2025-01-02", headers=h).status_code, 404)
        self.assertEqual(self.client.get(f"{API}/facilities", headers=auth("manager", self.org_b)).status_code, 403)

    def test_an_administrator_of_another_organization_assigns_nothing_here(self):
        i = self.person("manager", "facility_manager")
        self.api("user-b", "PUT", f"/members/{i}/facilities", {"facility_ids": []}, 404)
        with self.Session() as db:
            mine = db.query(ESGMembership.id).filter_by(organization_id=self.org_b).scalar()
        self.api("user-b", "PUT", f"/members/{mine}/facilities", {"facility_ids": [self.fac]}, 404)

    def test_the_same_person_in_two_organizations(self):
        self.person("two", "facility_manager", self.here)
        with self.Session() as db:
            db.add(ESGMembership(organization_id=self.org_b, user_sub="two", role="auditor"))
            db.commit()
        self.assertEqual(self.api("two", "GET", "/facilities", org=self.org_b)["items"], [])
        self.assertEqual([f["id"] for f in self.api("two", "GET", "/facilities", org=self.org_a)["items"]], [self.here])

    def test_a_list_from_another_organization_is_not_even_read(self):
        self.person("two", "facility_manager", self.here)
        with self.Session() as db:
            db.add(ESGMembership(organization_id=self.org_b, user_sub="two", role="facility_manager", facility_access="ASSIGNED"))
            db.commit()
        with mock.patch.object(tenancy, "limit", wraps=tenancy.limit) as limit:
            self.api("two", "GET", "/facilities", org=self.org_b)
            self.api("two", "GET", "/facilities", org=self.org_a)
        self.assertEqual([set(c.args[1]) for c in limit.call_args_list], [set(), {self.here}])

    def test_administrators_are_never_limited(self):
        i = self.person("second", "esg_admin", access="ALL")
        self.refused("user-a", "PATCH", f"/members/{i}", {"facility_access": "ASSIGNED"}, 422, "ACCESS_OF_ADMINISTRATORS")
        with self.Session() as db, self.assertRaises(IntegrityError):
            db.execute(update(ESGMembership).where(ESGMembership.id == i).values(facility_access="ASSIGNED"))
            db.flush()

    def test_a_change_of_role_never_widens_access_unasked(self):
        i = self.person("x", "facility_manager", self.here)
        self.assertEqual(self.api("user-a", "PATCH", f"/members/{i}", {"role": "auditor"})["facility_access"], "ASSIGNED")
        self.assertEqual(self.api("user-a", "PATCH", f"/members/{i}", {"facility_access": "ALL"}), {"id": i, "user_sub": "x", "role": "auditor", "facility_access": "ALL"})
        self.assertEqual(self.api("user-a", "PATCH", f"/members/{i}", {"role": "facility_operator"})["facility_access"], "ASSIGNED")
        self.assertEqual(self.api("user-a", "PATCH", f"/members/{i}", {"role": "esg_admin"})["facility_access"], "ALL")

    def test_an_invitation_carries_its_access(self):
        for role, asked, given in (("facility_manager", None, "ASSIGNED"), ("auditor", None, "ALL"), ("auditor", "ASSIGNED", "ASSIGNED")):
            made = self.api("user-a", "POST", "/invitations", {"email": "p@example.org", "role": role, **({"facility_access": asked} if asked else {})}, 201)
            self.assertEqual(self.api("user-a", "GET", "/invitations")[0]["facility_access"] if asked is None else asked, given)
            sub = f"p-{role}-{asked}"
            from esg_harness import token
            h = {"Authorization": f"Bearer {token(sub, email='p@example.org', email_verified=True)}"}
            self.assertEqual(self.client.post(f"{API}/invitations/accept", json={"token": made["token"]}, headers=h).status_code, 200)
            with self.Session() as db:
                self.assertEqual(db.query(ESGMembership.facility_access).filter_by(user_sub=sub).scalar(), given)


class Revocation(FacilityAccess):
    def test_it_counts_from_the_next_request_and_is_recorded(self):
        i = self.person("manager", "facility_manager", self.here, self.fac)
        d = self.device("G")
        self.ok("manager", "GET", f"/devices/{d}")
        self.api("user-a", "PUT", f"/members/{i}/facilities", {"facility_ids": [self.here]})
        self.no(404, None, "manager", "GET", f"/devices/{d}")
        self.api("user-a", "PUT", f"/members/{i}/facilities", {"facility_ids": []})
        self.assertEqual(self.api("manager", "GET", "/facilities")["items"], [])
        self.api("user-a", "DELETE", f"/members/{i}", status=204)
        self.api("manager", "GET", "/facilities", status=403)
        with self.Session() as db:
            self.assertEqual(db.query(FacilityAssignment).filter_by(user_sub="manager").count(), 0)
            seen = [a for a, in db.query(AuditEvent.action).filter(AuditEvent.action.like("member.%")).order_by(AuditEvent.id)]
        self.assertEqual(seen, ["member.facility_add"] * 2 + ["member.facility_remove"] * 2 + ["member.remove"])

    def test_coming_back_brings_no_old_assignment(self):
        i = self.person("manager", "facility_manager", self.fac)
        self.api("user-a", "DELETE", f"/members/{i}", status=204)
        self.person("manager", "facility_manager")
        self.assertEqual(self.api("manager", "GET", "/facilities")["items"], [])


class TwoLocks(FacilityAccess):
    """The filter in the session and the policies of the database, each without the other."""

    def session(self, facilities, factory=None):
        db = (factory or self.ServiceSession)()
        self.addCleanup(db.close)
        tenancy.bind(db, organization_id=self.org_a, user_sub="x")
        tenancy.limit(db, facilities)
        return db

    def test_the_session_filters_every_way_of_asking(self):
        p = self.point("P", self.device("G"))
        db = self.session([self.here], self.Session)  # the owner of the tables: no policy applies, only the filter
        self.assertIsNone(db.get(Facility, self.fac))
        self.assertIsNone(db.get(MeterPoint, p))
        self.assertEqual(db.query(Device).count(), 0)
        self.assertEqual(db.execute(select(MeterSetting.id)).all(), [])
        self.assertEqual(db.query(Facility.name).join(MeterPoint, MeterPoint.facility_id == Facility.id).all(), [])
        self.assertEqual(db.execute(update(Device).values(name="changed").execution_options(synchronize_session=False)).rowcount, 0)
        self.assertEqual(db.query(Reading).delete(synchronize_session=False), 0)
        db.rollback()
        self.assertEqual(self.session([], self.Session).query(Facility).count(), 0)
        both = self.session([self.here, self.fac], self.Session)
        self.assertEqual((both.query(Facility).count(), both.query(MeterSetting).count()), (2, 1))

    @unittest.skipUnless(TEST_DB, "row-level security needs PostgreSQL")
    def test_the_database_refuses_without_the_filter(self):
        d = self.device("G")
        p = self.point("P", d)
        db = self.session([self.here])
        count = lambda sql: db.execute(text(sql)).scalar()  # plain SQL: the filter of the session does not see it
        for table in ("esg_device", "esg_meter_point", "esg_meter_setting"):
            self.assertEqual(count(f"SELECT count(*) FROM {table}"), 0, table)
        self.assertEqual(count("SELECT count(*) FROM esg_facility"), 1)
        self.assertEqual(db.execute(text("UPDATE esg_device SET name = 'changed'")).rowcount, 0)
        with self.assertRaises(DBAPIError):
            db.execute(text("INSERT INTO esg_facility_assignment (id, organization_id, user_sub, facility_id, created_by, created_at) VALUES ('1', :o, 'user-a', :f, 'x', now())"), {"o": self.org_a, "f": self.fac})
        db.rollback()
        self.assertEqual(count("SELECT count(*) FROM esg_device"), 0)  # and in the next transaction too
        wide = self.session([self.here, self.fac])
        self.assertEqual(wide.execute(text("SELECT count(*) FROM esg_meter_setting WHERE point_id = :p"), {"p": p}).scalar(), 1)

    @unittest.skipUnless(TEST_DB, "row-level security needs PostgreSQL")
    def test_every_facility_table_has_its_policy(self):
        with self.Session() as db:
            have = {t for t, in db.execute(text("SELECT tablename FROM pg_policies WHERE policyname = 'facility' AND permissive = 'RESTRICTIVE'"))}
        self.assertEqual(have, set(tenancy.BY_FACILITY) | set(tenancy.BY_PARENT))

    def test_every_table_with_a_facility_is_known_here(self):
        """A new table with a facility column must be in tenancy.BY_FACILITY, or be named here with a reason."""
        from esg_rag.database import EsgBase
        whole = {"esg_contractual_instrument", "esg_gas_certificate", "esg_metric_observation", "esg_climate_forecast", "esg_climate_alert", "esg_base_year_change",
                 "esg_scope3_record", "esg_calculation_line"}  # only behind routes of the whole organization
        have = {t.name for t in EsgBase.metadata.sorted_tables if "facility_id" in t.c}
        self.assertEqual(have - set(tenancy.BY_FACILITY) - whole, set())

    def test_every_role_is_known(self):
        self.assertEqual(set(ROLE_PERMISSIONS), set(ESG_ROLES))
        self.assertIsNone(Principal(sub="s", organization_id="o", role="auditor", is_demo=False, is_platform_operator=False).facilities)


del MeterCase, FacilityAccess, note  # their own tests run in their own module

if __name__ == "__main__":
    unittest.main()
