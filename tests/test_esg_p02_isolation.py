"""
Tenant isolation inside PostgreSQL (P02, brief section 7). Everything here runs as the service's own database role, which
owns nothing, on a pool of ONE connection: whatever a request leaves behind, the next request would find.
"""
import os
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).parent))
from esg_harness import SERVICE_ROLE, TEST_DB, auth, service_engine  # noqa: E402

from sqlalchemy import select, text  # noqa: E402
from sqlalchemy.exc import DBAPIError  # noqa: E402
from sqlalchemy.orm import Session, sessionmaker  # noqa: E402

from esg_rag import database, tenancy  # noqa: E402
from esg_rag.database import EsgBase  # noqa: E402
from esg_rag.ledger_models import ActivityRecord, Facility  # noqa: E402
from test_esg_ledger import LedgerTestCase as _Base  # noqa: E402


class RoleRulesTest(unittest.TestCase):
    def test_role_names_are_not_pasted_into_sql(self):
        with self.assertRaises(ValueError):
            tenancy.grant_ddl("x; DROP TABLE esg_bill")

    def test_unknown_setting_is_refused(self):
        with self.assertRaises(ValueError):
            tenancy.bind(Session(), organisation="typo")

    def test_sqlite_is_never_a_production_database(self):
        from sqlalchemy import create_engine
        with create_engine("sqlite://").connect() as c, mock.patch.dict(os.environ, {"ESG_ENV": "production"}):
            with self.assertRaisesRegex(RuntimeError, "no row-level security"):
                tenancy.check_runtime_role(c)


@unittest.skipUnless(TEST_DB, "row-level security exists on PostgreSQL only")
class RowLevelSecurityTest(_Base):
    def setUp(self):
        super().setUp()
        self.single = service_engine(self.engine, pool_size=1, max_overflow=0, pool_timeout=5)
        self.addCleanup(self.single.dispose)
        self.ServiceSession = sessionmaker(bind=self.single, autoflush=False)
        self.approved()
        self.post("contrib-a", f"/periods/{self.period}/calculate")
        le = self.post("user-b", "/legal-entities", {"name": "Beta", "country": "BD"})["id"]
        self.fac_b = self.post("user-b", "/facilities", {"legal_entity_id": le, "name": "B Plant", "country": "BD",
                                                         "grid_region": "TEST-GRID"})["id"]

    def as_org(self, org):
        db = self.ServiceSession()
        self.addCleanup(db.close)
        if org:
            tenancy.bind(db, organization_id=org, user_sub="somebody")
        return db

    def refused(self, sql, org=None, **params):
        db = self.as_org(org)
        with self.assertRaises(DBAPIError, msg=sql) as e:
            db.execute(text(sql), params)
            db.commit()
        db.rollback()
        db.close()
        return str(e.exception.orig)

    def test_without_an_organization_nothing_is_visible(self):
        db = self.as_org(None)
        for t in tenancy.PROTECTED:
            with self.subTest(t):
                hidden = "WHERE organization_id IS NOT NULL" if t in tenancy.SHARED else ""
                self.assertEqual(db.execute(text(f"SELECT count(*) FROM {t} {hidden}")).scalar(), 0)

    def test_a_query_that_forgets_its_filter_stays_inside_the_organization(self):
        for org, other in ((self.org_a, self.org_b), (self.org_b, self.org_a)):
            db = self.as_org(org)
            self.assertEqual({f.organization_id for f in db.query(Facility)}, {org})
            for t in EsgBase.metadata.sorted_tables:
                if t.name in tenancy.PROTECTED and "organization_id" in t.c:
                    found = set(db.execute(select(t.c.organization_id)).scalars())
                    self.assertNotIn(other, found, t.name)
            db.close()

    def test_writing_for_another_organization_is_refused(self):
        db = self.as_org(self.org_a)
        self.assertEqual(db.execute(text("UPDATE esg_facility SET name = 'x' WHERE id = :f"), {"f": self.fac_b}).rowcount, 0)
        self.assertEqual(db.execute(text("DELETE FROM esg_facility WHERE id = :f"), {"f": self.fac_b}).rowcount, 0)
        db.rollback()
        db.close()
        self.assertIn("row-level security", self.refused(
            "INSERT INTO esg_legal_entity (id, organization_id, name, country, created_at) VALUES ('x', :b, 'x', 'BD', now())",
            self.org_a, b=self.org_b))
        self.assertIn("row-level security", self.refused("UPDATE esg_facility SET organization_id = :b", self.org_a, b=self.org_b))
        self.assertIn("row-level security", self.refused(  # a factor for everybody needs an operator
            "INSERT INTO esg_emission_factor (id, family, version, activity_type, unit, kgco2e_per_unit, region, gwp_basis, method, "
            "provenance_class, valid_from, source_publisher, source_document, source_year, is_custom, status, created_by, created_at) "
            "VALUES ('g', 'g', 1, 'diesel', 'L', 1, 'BD', 'AR6', 'direct', 'PUBLISHED', '2024-01-01', 'x', 'x', 2024, false, "
            "'DRAFT', 'x', now())", self.org_a))

    def test_one_connection_carries_nothing_to_the_next_request(self):
        names = lambda sub: [f["name"] for f in self.call("GET", sub, "/facilities", status=200).json()["items"]]
        for _ in range(5):
            self.assertEqual((names("viewer-a"), names("user-b")), (["Savar Plant"], ["B Plant"]))
            self.assertEqual(self.client.get("/api/esg/facilities", headers=auth("stranger")).status_code, 403)
            db = self.as_org(None)  # the same physical connection
            self.assertEqual(db.query(Facility).count(), 0)
            db.close()
        # Also after a request that failed in the middle, and after commits inside one session.
        db = self.as_org(self.org_a)
        with self.assertRaises(DBAPIError):
            db.execute(text("SELECT 1/0"))
        db.rollback()
        self.assertEqual(db.query(Facility).count(), 1)
        db.commit()
        self.assertEqual(db.query(ActivityRecord).count(), 1)
        db.close()
        with self.single.connect() as c:
            self.assertEqual(c.execute(text("SELECT coalesce(current_setting('app.organization_id', true), '')")).scalar(), "")

    def test_the_header_chooses_only_among_own_memberships(self):
        for method, path in (("GET", "/facilities"), ("POST", "/legal-entities")):
            res = self.call(method, "user-a", path, {"name": "x", "country": "BD"} if method == "POST" else None, org=self.org_b)
            self.assertEqual(res.status_code, 403)
        self.add_member(self.org_b, "user-a", "executive_viewer")
        self.assertEqual(self.call("GET", "user-a", "/facilities").status_code, 400)
        got = self.call("GET", "user-a", "/facilities", org=self.org_b, status=200).json()["items"]
        self.assertEqual([f["name"] for f in got], ["B Plant"])
        self.assertEqual(self.call("POST", "user-a", "/legal-entities", {"name": "x", "country": "BD"}, org=self.org_b).status_code, 403)

    def test_the_service_role_cannot_change_schema_rules_or_evidence(self):
        for sql in ("ALTER TABLE esg_facility DISABLE ROW LEVEL SECURITY", "DROP POLICY tenant ON esg_facility",
                    "ALTER TABLE esg_audit_event DISABLE TRIGGER USER", "TRUNCATE esg_audit_event", "DROP TABLE esg_bill",
                    "UPDATE esg_audit_event SET action = 'x'", "UPDATE esg_report_snapshot SET content = 'x'",
                    "UPDATE esg_calculation_run SET scope1_kg = 0", "UPDATE esg_calculation_line SET emissions_kg = 0",
                    "CREATE ROLE helper", "UPDATE esg_alembic_version SET version_num = '0001'",
                    "UPDATE esg_emission_factors SET factor_value = 1",
                    f"SET ROLE {self.engine.url.username}"):
            with self.subTest(sql):
                self.assertRegex(self.refused(sql, self.org_a), "permission denied|must be owner|append-only")
        self.assertRegex(self.refused("DELETE FROM esg_calculation_run", self.org_a), "append-only")
        # Turning the policies off makes the query fail; it does not make it return everything.
        self.assertRegex(self.refused("SET LOCAL row_security = off; SELECT * FROM esg_facility", self.org_a), "row-level security")

    def test_every_sequence_the_service_needs_is_granted(self):
        with self.engine.connect() as c:
            found = dict(c.execute(text(
                "SELECT s.relname, CASE WHEN s.relkind = 'S' THEN has_sequence_privilege(:r, s.oid, 'USAGE') END "
                "FROM pg_class s JOIN pg_depend d ON d.objid = s.oid JOIN pg_class t ON t.oid = d.refobjid "
                "WHERE s.relkind = 'S' AND t.relname = ANY(:t)"), {"t": list(tenancy.PROTECTED), "r": SERVICE_ROLE}).all())
        self.assertGreaterEqual(len(found), 3)
        self.assertEqual([name for name, allowed in found.items() if not allowed], [])

    def test_production_refuses_the_owner_and_accepts_the_service_role(self):
        with mock.patch.dict(os.environ, {"ESG_ENV": "production"}):
            with self.engine.connect() as c, self.assertRaisesRegex(RuntimeError, "superuser|owns"):
                tenancy.check_runtime_role(c)
            with self.single.connect() as c:
                tenancy.check_runtime_role(c)
            with mock.patch.object(database, "engine", self.single), mock.patch.object(database, "migrate") as migrate:
                database.init_db()
                migrate.assert_not_called()
            with mock.patch.object(database, "engine", self.engine), self.assertRaises(RuntimeError):
                database.init_db()

    def test_start_up_stops_when_the_schema_is_behind(self):
        with mock.patch.object(database, "engine", self.single), mock.patch.object(database, "_head", return_value="9999"), \
                self.assertRaisesRegex(RuntimeError, "needs 9999"):
            database.init_db()

    def test_policies_off_on_one_table_is_noticed(self):
        self.addCleanup(self.owner_sql, "ALTER TABLE esg_bill ENABLE ROW LEVEL SECURITY")
        self.owner_sql("ALTER TABLE esg_bill DISABLE ROW LEVEL SECURITY")
        with self.single.connect() as c:
            self.assertIn("esg_bill", " ".join(tenancy.runtime_role_problems(c)))

    def owner_sql(self, sql):
        with self.engine.begin() as c:
            c.execute(text(sql))


del _Base
if __name__ == "__main__":
    unittest.main()
