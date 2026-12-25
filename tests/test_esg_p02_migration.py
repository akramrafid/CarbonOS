"""
Migrations 0016 and 0017 on a copy of a database that the unmodified 1.4 code filled (P02, brief section 10).

The fixture holds a locked 1.3 report, locked 1.4 reports, runs, lines, factors, ownership, an audit chain and a base-year
row, at schema 0015. It was written once by the old code and is never regenerated. The same checks run on SQLite and,
when ESG_TEST_DATABASE_URL is set, on PostgreSQL.
"""
import datetime as dt
import gzip
import hashlib
import json
import os
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, os.path.dirname(__file__))
from esg_harness import TEST_DB  # noqa: E402  (configures the environment first)

import sqlalchemy as sa  # noqa: E402
from alembic import command  # noqa: E402
from alembic.autogenerate import compare_metadata  # noqa: E402
from alembic.runtime.migration import MigrationContext  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

from esg_rag import audit_chain, models, replay, tenancy  # noqa: E402,F401
from esg_rag.database import EsgBase, alembic_config, schema_problem  # noqa: E402
from esg_rag.ledger_models import AuditEvent  # noqa: E402

DUMP = Path(__file__).parent / "fixtures/esg/ledger_schema_0015.sql.gz"


def sqlite_copy():
    path = os.path.join(tempfile.mkdtemp(prefix="esg-m16-"), "ledger.sqlite3")
    with sqlite3.connect(path) as c:
        c.executescript(gzip.open(DUMP, "rt").read())
    c.close()
    return f"sqlite:///{path}"


def rows(engine, columns=None):
    """{table: rows} as stored. With `columns`, only the columns named there, so a wider schema can be compared."""
    meta = sa.MetaData()
    meta.reflect(engine)
    out = {}
    with engine.connect() as c:
        for t in meta.sorted_tables:
            if t.name == "esg_alembic_version" or (columns is not None and t.name not in columns):
                continue
            names = columns[t.name] if columns else [x.name for x in t.columns]
            found = c.execute(sa.select(*[sa.cast(t.c[n], sa.Text) for n in names])).all()
            out[t.name] = (names, sorted(tuple(r) for r in found))  # str of the stored value, not a rounded object
    return out


class SqliteMigrationTest(unittest.TestCase):
    def setUp(self):
        self.url = sqlite_copy()
        self.engine = sa.create_engine(self.url)
        self.addCleanup(self.engine.dispose)

    def migrate(self, revision="head"):
        (command.downgrade if revision == "0015" else command.upgrade)(alembic_config(self.url), revision)

    def execute(self, *sql):
        with self.engine.begin() as c:
            for s in sql:
                c.execute(sa.text(s))

    def scalar(self, sql):
        with self.engine.connect() as c:
            return c.execute(sa.text(sql)).scalar()

    def test_upgrade_and_rollback_keep_every_stored_value(self):
        before = rows(self.engine)
        self.assertGreater(sum(len(r) for _, r in before.values()), 1000)
        self.migrate()
        kept = {t: names for t, (names, _) in before.items()}
        self.assertEqual(rows(self.engine, kept), before)
        with self.engine.connect() as c:
            self.assertIsNone(schema_problem(c))
        self.migrate("0015")
        after = rows(self.engine)
        self.assertEqual({t: set(n) for t, (n, _) in after.items()}, {t: set(n) for t, n in kept.items()})
        self.assertEqual(rows(self.engine, kept), before)
        self.migrate()  # and forward again
        self.assertEqual(rows(self.engine, kept), before)

    def test_locked_reports_and_their_chain_survive(self):
        self.migrate()
        with self.engine.connect() as c:
            snaps = c.execute(sa.text("SELECT content, content_sha256 FROM esg_report_snapshot")).all()
            orgs = c.execute(sa.text("SELECT DISTINCT organization_id FROM esg_audit_event")).scalars().all()
        versions = set()
        for content, digest in snaps:
            self.assertEqual(hashlib.sha256(content.encode()).hexdigest(), digest)
            again = replay.replay(json.loads(content))
            self.assertTrue(again["reproduced"], again)
            versions.add(again["methodology_version"][-3:])
        self.assertEqual(versions, {"1.3", "1.4"})
        with Session(self.engine) as db:
            for org in orgs:
                self.assertTrue(audit_chain.verify_chain(db, AuditEvent, org)["valid"], org)

    def test_lines_take_the_organization_of_their_run(self):
        self.migrate()
        self.assertGreater(self.scalar("SELECT count(*) FROM esg_calculation_line"), 100)
        self.assertEqual(self.scalar("SELECT count(*) FROM esg_calculation_line l JOIN esg_calculation_run r ON r.id = l.run_id "
                                     "WHERE l.organization_id <> r.organization_id"), 0)

    def test_the_old_base_year_becomes_an_unreviewed_first_version(self):
        self.migrate()
        with self.engine.connect() as c:
            row = c.execute(sa.text("SELECT version, status, source, reviewed_by FROM esg_base_year_policy")).one()
        self.assertEqual(tuple(row), (1, "APPROVED", "ENTERED", None))

    def test_calculations_and_decided_factors_are_fixed_afterwards(self):
        self.migrate()
        for sql in ("UPDATE esg_calculation_run SET scope1_kg = 0", "UPDATE esg_calculation_line SET emissions_kg = 0",
                    "UPDATE esg_emission_factor SET kgco2e_per_unit = 1 WHERE status = 'APPROVED'",
                    "UPDATE esg_emission_factor SET status = 'DRAFT' WHERE status = 'APPROVED'",
                    "DELETE FROM esg_calculation_run WHERE organization_id IN (SELECT id FROM esg_organization WHERE NOT is_demo)"):
            with self.subTest(sql), self.assertRaises(sa.exc.DBAPIError):
                self.execute(sql)

    def test_refuses_rows_that_need_a_person(self):
        period = self.scalar("SELECT id FROM esg_reporting_period")
        org = self.scalar(f"SELECT organization_id FROM esg_reporting_period WHERE id = '{period}'")
        pending = ("INSERT INTO esg_period_restatement_request (id, organization_id, period_id, from_revision, trigger_category, "
                   "reason, status, requested_by, requested_at) VALUES ('{}', '" + org + "', '" + period +
                   "', 1, 'ERROR_CORRECTION', 'x', 'PENDING', 'u', '2026-01-01 00:00:00')")
        for bad, undo, message in (
            (["UPDATE esg_activity_record SET uncertainty_pct = 2000 WHERE id = (SELECT min(id) FROM esg_activity_record)"],
             "UPDATE esg_activity_record SET uncertainty_pct = NULL WHERE uncertainty_pct = 2000", "outside 0-1000"),
            ([pending.format("r1"), pending.format("r2")], "DELETE FROM esg_period_restatement_request", "two pending"),
        ):
            with self.subTest(message):
                self.execute(*bad)
                with self.assertRaisesRegex(RuntimeError, message):
                    self.migrate()
                self.assertEqual(self.scalar("SELECT version_num FROM esg_alembic_version"), "0015")
                self.execute(undo)
        self.migrate()

    def test_rollback_refuses_what_the_older_schema_cannot_hold(self):
        self.migrate()
        self.execute("INSERT INTO esg_base_year_policy (id, organization_id, version, status, base_year_period_id, "
                     "significance_threshold_pct, cumulative_basis, base_year_scope1_tco2e, base_year_scope2_tco2e, source, "
                     "restatement_history, updated_by, updated_at) SELECT 'v2', organization_id, 2, 'PENDING', "
                     "base_year_period_id, 5, 'gross', 1, 1, 'ENTERED', '[]', 'u', updated_at FROM esg_base_year_policy")
        with self.assertRaisesRegex(RuntimeError, "cannot be held"):
            self.migrate("0015")

    def test_the_migrated_schema_is_the_one_in_the_models(self):
        self.migrate()
        with self.engine.connect() as c:
            context = MigrationContext.configure(c, opts={
                "compare_type": True, "version_table": "esg_alembic_version",
                "include_object": lambda o, name, kind, reflected, other: kind != "table" or name in EsgBase.metadata.tables})
            found = [d for d in compare_metadata(context, EsgBase.metadata) if not self.known(d)]
        self.assertEqual(found, [])

    def test_0018_gives_every_stored_bill_a_document_and_decides_nothing(self):
        command.upgrade(alembic_config(self.url), "0017")
        meta = sa.MetaData()
        meta.reflect(self.engine)
        now = dt.datetime(2026, 5, 31, 12, tzinfo=dt.timezone.utc)
        org, facility = self.execute_one("SELECT organization_id, id FROM esg_facility LIMIT 1")
        with self.engine.begin() as c:
            for n, name in enumerate((f"{'a' * 64}_may.pdf", "typed in")):
                bill = {"id": f"bill-{n}", "organization_id": org, "facility_id": facility, "filename": name, "document": {"pages": []},
                        "document_sha256": "b" * 64, "source": "manual" if n else "pdf_text", "status": "POSTED", "findings": [],
                        "created_by": "clerk", "created_at": now}
                c.execute(meta.tables["esg_bill"].insert(), {k: v for k, v in bill.items() if k in meta.tables["esg_bill"].c})
        before = rows(self.engine)
        self.migrate()
        self.assertEqual(rows(self.engine, {t: names for t, (names, _) in before.items()}), before)
        with self.engine.connect() as c:
            found = c.execute(sa.text("SELECT bill_id, filename, sha256, origin, status, reviewed_by, uploaded_by "
                                      "FROM esg_evidence_document WHERE bill_id LIKE 'bill-%' ORDER BY bill_id")).all()
            self.assertEqual(c.execute(sa.text("SELECT count(*) FROM esg_evidence_document")).scalar(),
                             c.execute(sa.text("SELECT count(*) FROM esg_bill")).scalar())
        self.assertEqual([tuple(r) for r in found], [
            ("bill-0", "may.pdf", "a" * 64, "guided_intake", "NEEDS_REVIEW", None, "clerk"),
            ("bill-1", "typed in", "b" * 64, "manual_entry", "NEEDS_REVIEW", None, "clerk")])
        self.execute("UPDATE esg_evidence_document SET bill_id = NULL WHERE bill_id = 'bill-0'")
        with self.assertRaisesRegex(RuntimeError, "without a bill"):
            command.downgrade(alembic_config(self.url), "0017")
        self.execute("UPDATE esg_evidence_document SET bill_id = 'bill-0' WHERE bill_id IS NULL")
        command.downgrade(alembic_config(self.url), "0017")
        self.assertEqual(rows(self.engine), before)

    def test_0019_adds_two_tables_and_keeps_saved_forecasts(self):
        command.upgrade(alembic_config(self.url), "0018")
        before = rows(self.engine)
        self.migrate()
        self.assertEqual(rows(self.engine, {t: names for t, (names, _) in before.items()}), before)
        org, = self.execute_one("SELECT id FROM esg_organization WHERE NOT is_demo LIMIT 1")
        self.execute("INSERT INTO esg_climate_forecast (id, organization_id, target, horizon, last_month, model_id, model_version, data_sha256, "
                     "data_origin, request_sha256, content, content_sha256, created_by, created_at) VALUES "
                     f"('f', '{org}', 'scope1', 1, '2025-12-01', 'm', 'v', 'd', 'APPROVED_RECORDS', 'r', '{{}}', 'c', 'x', '2026-01-01')")
        for sql in ("UPDATE esg_climate_forecast SET horizon = 3", "DELETE FROM esg_climate_forecast"):
            with self.assertRaisesRegex(sa.exc.DBAPIError, "append-only"):
                self.execute(sql)
        with self.assertRaisesRegex(RuntimeError, "cannot hold them"):
            command.downgrade(alembic_config(self.url), "0018")

    def test_0020_adds_two_append_only_tables_and_keeps_saved_plans(self):
        command.upgrade(alembic_config(self.url), "0019")
        before = rows(self.engine)
        self.migrate()
        self.assertEqual(rows(self.engine, {t: names for t, (names, _) in before.items()}), before)
        org, period = self.execute_one("SELECT organization_id, id FROM esg_reporting_period LIMIT 1")
        scenario = ("INSERT INTO esg_decarb_scenario (id, organization_id, plan_key, version, name, period_id, data_class, data_origin, scenario_sha256, "
                    "result_sha256, content, content_sha256, created_by, created_at) VALUES "
                    f"('{{}}', '{org}', 'k', {{}}, 'n', '{period}', '{{}}', 'APPROVED_RECORDS', 's', 'r', '{{{{}}}}', 'c', 'x', '2026-01-01')")
        self.execute(scenario.format("s1", 1, "PLANNING_ONLY"))
        for bad in (("s2", 1, "PLANNING_ONLY"), ("s2", 2, "VERIFIED"), ("s2", 0, "PLANNING_ONLY")):
            with self.assertRaises(sa.exc.IntegrityError):
                self.execute(scenario.format(*bad))
        review = ("INSERT INTO esg_decarb_review (id, organization_id, scenario_id, decision, comment, prepared_by, reviewed_by, reviewed_at) VALUES "
                  f"('r', '{org}', 's1', 'ASSUMPTIONS_CHECKED', 'c', 'x', '{{}}', '2026-01-01')")
        with self.assertRaises(sa.exc.IntegrityError):
            self.execute(review.format("x"))  # the person who saved it
        self.execute(review.format("y"))
        for table in ("esg_decarb_scenario", "esg_decarb_review"):
            for sql in (f"UPDATE {table} SET organization_id = organization_id", f"DELETE FROM {table}"):
                with self.assertRaisesRegex(sa.exc.DBAPIError, "append-only"):
                    self.execute(sql)
        with self.assertRaisesRegex(RuntimeError, "cannot hold them"):
            command.downgrade(alembic_config(self.url), "0019")

    def test_0021_adds_compliance_and_supplier_tables_and_keeps_their_rows(self):
        command.upgrade(alembic_config(self.url), "0020")
        before = rows(self.engine)
        self.migrate()
        self.assertEqual(rows(self.engine, {t: names for t, (names, _) in before.items()}), before)
        org, period = self.execute_one("SELECT organization_id, id FROM esg_reporting_period LIMIT 1")
        record = ("INSERT INTO esg_compliance_record (id, organization_id, kind, record_key, version, title, data_origin, content, content_sha256, created_by, created_at) VALUES "
                  f"('{{}}', '{org}', '{{}}', 'k', {{}}, 't', 'APPROVED_RECORDS', '{{{{}}}}', 'c', 'x', '2026-01-01')")
        link = ("INSERT INTO esg_supplier_link (id, organization_id, supplier_organization_id, buyer_name, supplier_name, supplier_email, status, verification, token_sha256, expires_at, invited_by, invited_at, accepted_by) "
                f"VALUES ('{{}}', '{org}', {{}}, 'b', 's', 'e', '{{}}', 'NOT_CHECKED', '{{}}', '2026-01-01', 'x', '2026-01-01', {{}})")
        self.execute(record.format("r1", "PROFILE", 1))
        self.execute(link.format("l1", "'other'", "ACTIVE", "t1", "'y'"))
        for bad in (record.format("r2", "PROFILE", 1), record.format("r2", "CERTIFICATE", 1), record.format("r2", "PROFILE", 0), link.format("l2", "'other'", "ACTIVE", "t2", "'y'"),
                    link.format("l2", "NULL", "ACTIVE", "t2", "'y'"), link.format("l2", f"'{org}'", "ACTIVE", "t2", "'y'"), link.format("l2", "NULL", "INVITED", "t1", "NULL")):
            with self.assertRaises(sa.exc.IntegrityError):
                self.execute(bad)
        for sql in ("UPDATE esg_compliance_record SET title = 'x'", "DELETE FROM esg_compliance_record"):
            with self.assertRaisesRegex(sa.exc.DBAPIError, "append-only"):
                self.execute(sql)
        with self.assertRaisesRegex(RuntimeError, "cannot hold them"):
            command.downgrade(alembic_config(self.url), "0020")

    def test_0022_adds_the_earth_observatory_and_keeps_its_rows(self):
        command.upgrade(alembic_config(self.url), "0021")
        before = rows(self.engine)
        self.migrate()
        self.assertEqual(rows(self.engine, {t: names for t, (names, _) in before.items()}), before)
        org = self.execute_one("SELECT organization_id FROM esg_reporting_period LIMIT 1")[0]
        record = ("INSERT INTO esg_geo_record (id, organization_id, kind, site_id, record_key, version, title, data_class, data_origin, content, content_sha256, file_sha256, client_key, created_by, created_at) VALUES "
                  f"('{{}}', '{org}', '{{}}', 's', '{{}}', {{}}, 't', 'DERIVED', 'APPROVED_RECORDS', '{{{{}}}}', 'c', NULL, {{}}, 'x', '2026-01-01')")
        review = ("INSERT INTO esg_geo_review (id, organization_id, record_id, decision, comment, prepared_by, reviewed_by, reviewed_at) VALUES "
                  f"('{{}}', '{org}', 'r1', '{{}}', 'c', 'x', '{{}}', '2026-01-01')")
        self.execute(record.format("r1", "FIELD", "k", 1, "'draft'"))
        self.execute(review.format("v1", "REVIEW_REQUESTED", "x"))  # the author may ask
        for bad in (record.format("r2", "FIELD", "k", 1, "NULL"), record.format("r2", "CREDIT", "k2", 1, "NULL"), record.format("r2", "SCENE", "k2", 1, "NULL"), record.format("r2", "FIELD", "k2", 1, "'draft'"),
                    review.format("v2", "REVIEWED", "x"), review.format("v2", "CERTIFIED", "y"), review.format("v2", "EXTERNALLY_VERIFIED", "y")):
            with self.assertRaises(sa.exc.IntegrityError):
                self.execute(bad)
        for table in ("esg_geo_record", "esg_geo_review"):
            for sql in (f"UPDATE {table} SET organization_id = organization_id", f"DELETE FROM {table}"):
                with self.assertRaisesRegex(sa.exc.DBAPIError, "append-only"):
                    self.execute(sql)
        with self.assertRaisesRegex(RuntimeError, "cannot hold them"):
            command.downgrade(alembic_config(self.url), "0021")

    def test_0023_adds_two_empty_columns_and_refuses_to_forget_a_statement(self):
        command.upgrade(alembic_config(self.url), "0022")
        before = rows(self.engine)
        self.migrate()
        self.assertEqual(rows(self.engine, {t: names for t, (names, _) in before.items()}), before)
        self.assertEqual(tuple(self.execute_one("SELECT count(*), count(separate_supply) FROM esg_activity_record"))[1], 0)  # nothing is stated for old records
        command.downgrade(alembic_config(self.url), "0022")
        self.migrate()
        self.execute("UPDATE esg_facility SET time_zone = 'Asia/Dhaka'")
        with self.assertRaisesRegex(RuntimeError, "cannot hold it"):
            command.downgrade(alembic_config(self.url), "0022")

    def execute_one(self, sql):
        with self.engine.connect() as c:
            return c.execute(sa.text(sql)).first()

    def known(self, diff):
        """SQLite keeps the old, unnamed run_id key next to the new one that also holds the organization: it adds nothing
        and forbids nothing more, and dropping an unnamed key there means rewriting the table's definition by hand."""
        return self.engine.dialect.name == "sqlite" and diff[0] == "remove_fk" and diff[1].column_keys == ["run_id"]


@unittest.skipUnless(TEST_DB, "needs ESG_TEST_DATABASE_URL")
class PostgresMigrationTest(SqliteMigrationTest):
    """The same data, loaded into a separate PostgreSQL database at schema 0015."""
    NAME = "esg_migration_check"

    def setUp(self):
        admin = sa.create_engine(TEST_DB, isolation_level="AUTOCOMMIT")
        self.addCleanup(admin.dispose)
        drop = f"DROP DATABASE IF EXISTS {self.NAME} WITH (FORCE)"
        with admin.connect() as c:
            c.execute(sa.text(drop))
            c.execute(sa.text(f"CREATE DATABASE {self.NAME}"))
        self.url = admin.url.set(database=self.NAME).render_as_string(hide_password=False)
        self.engine = sa.create_engine(self.url)

        def remove():
            self.engine.dispose()
            with admin.connect() as c:
                c.execute(sa.text(drop))
        self.addCleanup(remove)

        source = sa.create_engine(sqlite_copy())
        self.addCleanup(source.dispose)
        from carbon_monitoring.database import Base
        from esg_harness import LEGACY_TABLES
        Base.metadata.create_all(self.engine, tables=[Base.metadata.tables[t] for t in LEGACY_TABLES])
        command.upgrade(alembic_config(self.url), "0015")
        old, new = sa.MetaData(), sa.MetaData()
        old.reflect(source)
        new.reflect(self.engine)
        with source.connect() as src, self.engine.begin() as dst:
            dst.execute(sa.text("SET LOCAL session_replication_role = replica"))  # load as a restore does: no triggers
            for t in old.sorted_tables:
                # SQLite stores UTC without saying so; PostgreSQL would read it as local time.
                found = [{k: v.replace(tzinfo=dt.timezone.utc) if isinstance(v, dt.datetime) else v for k, v in r.items()}
                         for r in src.execute(t.select()).mappings()]
                if t.name != "esg_alembic_version" and found:
                    dst.execute(new.tables[t.name].insert(), found)
            for t in ("esg_audit_event", "esg_bill_value", "esg_calculation_line"):
                dst.execute(sa.text(f"SELECT setval('{t}_id_seq', (SELECT coalesce(max(id), 1) FROM {t}))"))

    def test_row_level_security_is_on_for_every_tenant_table_and_off_after_rollback(self):
        count = "SELECT count(*) FROM pg_class WHERE relkind = 'r' AND relrowsecurity"
        self.migrate()
        self.assertEqual(self.scalar(count), len(tenancy.PROTECTED))
        with_org = {t.name for t in EsgBase.metadata.tables.values() if "organization_id" in t.c or "tenant_id" in t.c}
        self.assertEqual(with_org - set(tenancy.PROTECTED), set(), "a table with tenant data has no policy")
        self.migrate("0015")
        self.assertEqual(self.scalar(count), 0)
        self.assertEqual(self.scalar("SELECT count(*) FROM pg_policies"), 0)


if __name__ == "__main__":
    unittest.main()
