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

    def test_0026_keeps_everybodys_access_and_gives_nobody_new_any(self):
        command.upgrade(alembic_config(self.url), "0025")
        before = rows(self.engine)
        self.migrate()
        self.assertEqual(rows(self.engine, {t: names for t, (names, _) in before.items()}), before)
        self.assertEqual(self.scalar("SELECT count(*) FROM esg_membership WHERE facility_access <> 'ALL'"), 0)
        command.downgrade(alembic_config(self.url), "0025")
        self.assertEqual(rows(self.engine), before)
        self.migrate()
        org, place = self.execute_one("SELECT organization_id, id FROM esg_facility WHERE organization_id IN (SELECT id FROM esg_organization WHERE NOT is_demo) LIMIT 1")
        t = "'2026-01-01 00:00:00'"
        member = "INSERT INTO esg_membership (id, organization_id, user_sub, role, created_at{0}) VALUES ('m', '" + org + "', 'new', '{1}', " + t + "{2})"
        invitation = ("INSERT INTO esg_invitation (id, organization_id, email, role, token_sha256, expires_at, invited_by, created_at) VALUES "
                      f"('i', '{org}', 'n@example.org', 'auditor', 'h', {t}, 'a', {t})")
        for bad in (member.format(", facility_access", "auditor", ", 'SOME'"), member.format(", facility_access", "org_owner", ", 'ASSIGNED'"), member.format("", "king", "")):
            with self.assertRaises(sa.exc.IntegrityError):
                self.execute(bad)
        back = lambda: command.downgrade(alembic_config(self.url), "0025")
        for sql, table in ((member.format("", "auditor", ""), "esg_membership"), (invitation, "esg_invitation")):
            self.execute(sql)  # a row that says nothing about facilities gives none
            self.assertEqual(self.scalar(f"SELECT facility_access FROM {table} WHERE id IN ('m', 'i')"), "ASSIGNED")
            with self.assertRaisesRegex(RuntimeError, "would show"):
                back()
            self.execute(f"DELETE FROM {table} WHERE id IN ('m', 'i')")
        policy = "INSERT INTO esg_retention_policy (id, organization_id, version, archive_after_days, keep_days, hold, state, reason, created_by, created_at, decided_by) VALUES ('{0}', '" + org + "', {1}, {2}, {3}, {4}, '{5}', 'r', 'a', " + t + ", {6})"
        no = "false" if self.engine.dialect.name == "postgresql" else "0"
        for bad in ((90, 1000, no, "PROPOSED", "NULL"), ("NULL", 3650, no, "PROPOSED", "NULL"), (3, "NULL", no, "PROPOSED", "NULL"), (90, "NULL", no, "APPROVED", "NULL"), (90, "NULL", no, "APPROVED", "'a'")):
            with self.assertRaises(sa.exc.IntegrityError):  # under five years, nothing archived first, too soon, decided by nobody, decided by the same person
                self.execute(policy.format("p", 1, *bad))
        self.execute(policy.format("p", 1, 90, 3650, no, "APPROVED", "'b'"),
                     f"INSERT INTO esg_archive (id, organization_id, facility_id, policy_id, since, until, readings, content_sha256, file_sha256, bytes, created_by, created_at) VALUES ('x', '{org}', '{place}', 'p', {t}, '2026-01-02 00:00:00', 1, 'c', 'f', 1, 'a', {t})",
                     f"INSERT INTO esg_meter_watch_run (id, organization_id, facility_id, due_at, started_at, finished_at, result, worker, found, continued) VALUES ('r', '{org}', '{place}', {t}, {t}, {t}, 'DONE', 'w', 0, 0)")
        for table in ("esg_archive", "esg_meter_watch_run"):
            for sql in (f"UPDATE {table} SET organization_id = organization_id", f"DELETE FROM {table}"):
                with self.assertRaisesRegex(sa.exc.DBAPIError, "append-only"):
                    self.execute(sql)
        with self.assertRaises(sa.exc.IntegrityError):  # one due time is finished once
            self.execute(f"INSERT INTO esg_meter_watch_run (id, organization_id, facility_id, due_at, started_at, finished_at, result, worker, found, continued) VALUES ('r2', '{org}', '{place}', {t}, {t}, {t}, 'DONE', 'w2', 0, 0)")
        with self.assertRaisesRegex(RuntimeError, "cannot hold them"):
            back()

    def test_0027_adds_carbon_projects_and_holds_what_no_program_may_do(self):
        command.upgrade(alembic_config(self.url), "0026")
        before = rows(self.engine)
        self.migrate()
        self.assertEqual({t: v for t, v in rows(self.engine).items() if not t.startswith("esg_carbon_")}, before)
        self.assertEqual(sum(len(v) for t, (_, v) in rows(self.engine).items() if t.startswith("esg_carbon_")), 0)
        command.downgrade(alembic_config(self.url), "0026")
        self.assertEqual(rows(self.engine), before)
        self.migrate()
        org = self.scalar("SELECT id FROM esg_organization WHERE NOT is_demo ORDER BY id LIMIT 1")
        user = self.scalar(f"SELECT user_sub FROM esg_membership WHERE organization_id = '{org}' LIMIT 1") or "nobody"
        t, no = "'2026-01-01 00:00:00'", "false" if self.engine.dialect.name == "postgresql" else "0"
        demo, other = "11111111-1111-1111-1111-111111111111", "22222222-2222-2222-2222-222222222222"
        yes = "true" if no == "false" else "1"
        doc = lambda i: f"INSERT INTO esg_evidence_document (id, organization_id, version, document_type, sensitivity, origin, language, sha256, status, scan_status, file_status, findings, attempts, uploaded_by, reviewed_by, created_at, updated_at) VALUES ('{i}', '{org}', 1, 'other', 'confidential', 'upload', 'en', 'h', 'APPROVED', 'NOT_SCANNED', 'NOT_RETAINED', '[]', 0, 'a', 'b', {t}, {t})"
        project = lambda i, o, origin: f"INSERT INTO esg_carbon_project (id, organization_id, category, data_origin, created_by, created_at) VALUES ('{i}', '{o}', 'MANGROVE', '{origin}', 'a', {t})"
        lot = lambda i, first, last, prefix="VCS-1", proof="'paper'", origin="APPROVED_RECORDS", o=org, p="p", series="s", quantity=None: (
            "INSERT INTO esg_carbon_lot (id, organization_id, project_id, data_origin, programme, registry_reference, issuance_reference, prefix, suffix, series, first_no, last_no, quantity, unit, vintage_start, vintage_end, holder, evidence_id, client_key, created_by, created_at) "
            f"VALUES ('{i}', '{o}', '{p}', '{origin}', 'x', 'x', 'x', '{prefix}', '', '{series}', {first}, {last}, {quantity or last - first + 1}, 'tCO2e', '2025-01-01', '2025-12-31', 'x', {proof}, '{i}', 'a', {t})")
        entry = lambda i, first, last, kind="RETIRED", proof="'paper'", of="l1": (
            "INSERT INTO esg_carbon_entry (id, organization_id, project_id, lot_id, kind, first_no, last_no, effective_on, counterpart, reason, registry_reference, evidence_id, client_key, created_by, created_at) "
            f"VALUES ('{i}', '{org}', 'p', '{of}', '{kind}', {first}, {last}, '2026-01-01', 'x', 'x', 'x', {proof}, '{i}', 'a', {t})")
        event = lambda i, subject, of, code, actor="b": f"INSERT INTO esg_carbon_event (id, organization_id, project_id, subject, subject_id, code, content, actor, created_at) VALUES ('{i}', '{org}', 'p', '{subject}', '{of}', '{code}', '{{}}', '{actor}', {t})"
        record = lambda i, kind, origin="APPROVED_RECORDS": f"INSERT INTO esg_carbon_record (id, organization_id, project_id, kind, record_key, version, title, data_origin, content, content_sha256, created_by, created_at) VALUES ('{i}', '{org}', 'p', '{kind}', '{i}', 1, 'x', '{origin}', '{{}}', 'h', 'a', {t})"
        opinion = lambda i, o=other, sha="h", by="z": f"INSERT INTO esg_carbon_opinion (id, organization_id, owner_organization_id, project_id, grant_id, dossier_id, dossier_sha256, version, conclusion, content, content_sha256, reviewer_name, created_by, created_at) VALUES ('{i}', '{o}', '{org}', 'p', 'g', 'file', '{sha}', 1, 'FINDINGS_OPEN', '{{}}', 'c', 'x', '{by}', {t})"
        for o, flag in ((demo, yes), (other, no)):
            self.execute(f"INSERT INTO esg_organization (id, name, is_demo, created_by_sub, created_at) VALUES ('{o}', '{o[:4]}', {flag}, 'x', {t})")
        self.execute(doc("paper"), project("p", org, "APPROVED_RECORDS"), project("d", demo, "FICTIONAL_DEMONSTRATION"), lot("l1", 1, 1000))
        refused = {
            "a real project in an example": project("q", demo, "APPROVED_RECORDS"),
            "an example project in a real organization": project("q", org, "FICTIONAL_DEMONSTRATION"),
            "a simulated record in a real organization": record("q", "REPORT", "FICTIONAL_DEMONSTRATION"),
            "simulated units in a real organization": lot("q", 5000, 5001, "SIM-1", "NULL", "FICTIONAL_DEMONSTRATION"),
            "the mark of a simulation on real units": lot("q", 5000, 5001, "SIM-1"),
            "units of an example without the mark": lot("q", 1, 2, "VCS-1", "NULL", "FICTIONAL_DEMONSTRATION", demo, "d"),
            "real units without a document": lot("q", 5000, 5001, proof="NULL"),
            "a quantity that is not the range": lot("q", 5000, 5001, quantity=3),
            "numbers inside another block": lot("q", 500, 600),
            "numbers across the end of another block": lot("q", 1000, 1200),
            "units of an unconfirmed block": entry("q", 1, 10),
            "the author confirms": event("q", "LOT", "l1", "ACCEPTED", "a"),
            "a decision about nothing": event("q", "LOT", "zz", "ACCEPTED"),
            "an unknown step": event("q", "PROJECT", "p", "TO_ISSUED"),
            "the author closes the internal review": event("q", "PROJECT", "p", "TO_INTERNALLY_REVIEWED", "a"),
        }
        for what, sql in refused.items():
            with self.subTest(what), self.assertRaises(sa.exc.DBAPIError):
                self.execute(sql)
        self.execute(lot("l2", 1001, 1200), lot("l3", 1, 10, series="other"), event("e1", "LOT", "l1", "ACCEPTED"), entry("r1", 1, 100), entry("r2", 101, 200, "TRANSFERRED"), entry("v1", 50, 60, "REVERSED"))
        for what, sql in {
            "retired twice": entry("q", 100, 120), "transferred after retirement": entry("q", 1, 1, "TRANSFERRED"), "cancelled after transfer": entry("q", 200, 201, "CANCELLED"), "a loss written twice": entry("q", 60, 61, "REVERSED"),
            "beyond the block": entry("q", 990, 1001), "without a document": entry("q", 300, 301, proof="NULL"), "a second decision": event("q", "LOT", "l1", "RETURNED", "c"), "taken back without a second person": event("q", "LOT", "l1", "VOIDED"),
        }.items():
            with self.subTest(what), self.assertRaises(sa.exc.DBAPIError):
                self.execute(sql)
        self.execute(event("e2", "LOT", "l1", "VOID_PROPOSED"))
        with self.assertRaisesRegex(sa.exc.DBAPIError, "used units"):
            self.execute(event("q", "LOT", "l1", "VOIDED", "c"))
        self.execute(event("e3", "ENTRY", "r1", "ACCEPTED"), event("e4", "ENTRY", "r1", "VOID_PROPOSED"))
        with self.assertRaisesRegex(sa.exc.DBAPIError, "two people"):
            self.execute(event("q", "ENTRY", "r1", "VOIDED"))
        self.execute(event("e5", "ENTRY", "r1", "VOIDED", "c"), entry("r3", 1, 100, "CANCELLED"))  # a mistake that two people took back frees the units
        grant = lambda state, who: ("INSERT INTO esg_carbon_grant (id, organization_id, project_id, dossier_id, dossier_sha256, owner_name, title, reviewer_name, reviewer_email, reviewer_organization_id, data_origin, status, token_sha256, expires_at, invited_by, invited_at, accepted_by) "
                                    f"VALUES ('g', '{org}', 'p', 'file', 'h', 'x', 'x', 'x', 'x', {who}, 'APPROVED_RECORDS', '{state}', 'k', {t}, 'a', {t}, 'z')")
        self.execute(record("file", "DOSSIER"))
        with self.assertRaises(sa.exc.DBAPIError):
            self.execute(opinion("q"))  # no invitation
        with self.assertRaises(sa.exc.DBAPIError):
            self.execute(grant("ACTIVE", f"'{org}'"))  # the owner reviews itself
        self.execute(grant("ACTIVE", f"'{other}'"))
        for what, sql in {"the owner's own organization": opinion("q", org), "a third organization": opinion("q", demo), "another file": opinion("q", sha="other"), "a member of the owner": opinion("q", by=user)}.items():
            if user == "nobody" and what == "a member of the owner":
                self.fail("the fixture has no member to test with")
            with self.subTest(what), self.assertRaises(sa.exc.DBAPIError):
                self.execute(sql)
        self.execute(opinion("o1"))
        for table in ("project", "record", "event", "lot", "entry", "opinion"):
            for sql in (f"UPDATE esg_carbon_{table} SET organization_id = organization_id", f"DELETE FROM esg_carbon_{table}"):
                with self.subTest(sql), self.assertRaisesRegex(sa.exc.DBAPIError, "append-only"):
                    self.execute(sql)
        with self.assertRaisesRegex(RuntimeError, "cannot hold them"):
            command.downgrade(alembic_config(self.url), "0026")

    def test_0025_tables_that_grow_can_be_asked_who_points_to_a_row(self):
        """Without an index the removal of one ledger record read the whole table: 13 seconds for each new visitor of the demonstration."""
        self.migrate()
        have = {t: [i["column_names"][0] for i in sa.inspect(self.engine).get_indexes(t)] + sa.inspect(self.engine).get_pk_constraint(t)["constrained_columns"][:1]
                for t in ("esg_activity_record", "esg_calculation_line", "esg_bill_value", "esg_reading")}
        for table, first in have.items():
            for key in sa.inspect(self.engine).get_foreign_keys(table):
                if key["referred_table"] in ("esg_activity_record", "esg_calculation_line", "esg_emission_factor", "esg_reading_batch", "esg_organization"):
                    self.assertTrue(set(first) & set(key["constrained_columns"]), (table, key["constrained_columns"]))

    def test_0024_adds_meters_and_holds_what_no_program_may_do(self):
        """The rules that must hold even when the service is wrong: one origin for ever, nothing simulated in the ledger, two people, append-only."""
        command.upgrade(alembic_config(self.url), "0023")
        before = rows(self.engine)
        self.migrate()
        self.assertEqual(rows(self.engine, {t: names for t, (names, _) in before.items()}), before)
        self.assertEqual(tuple(self.execute_one("SELECT count(meter_point_id) FROM esg_activity_record"))[0], 0)
        command.downgrade(alembic_config(self.url), "0023")
        self.migrate()
        org, place, activity = self.execute_one("SELECT organization_id, facility_id, id FROM esg_activity_record WHERE facility_id IS NOT NULL "
                                                "AND organization_id IN (SELECT id FROM esg_organization WHERE NOT is_demo) LIMIT 1")  # a demonstration may be deleted
        t = "'2026-01-01 00:00:00'"

        def insert(table, **values):
            values = {"id": "x", "organization_id": org, **values}
            if table == "esg_reading":
                values.pop("id")
            text = ", ".join("NULL" if v is None else str(v) if isinstance(v, int) else v if str(v).startswith("'") else f"'{v}'" for v in values.values())
            return f"INSERT INTO {table} ({', '.join(values)}) VALUES ({text})".replace(":", "\\:")

        def device(id, origin, role="GATEWAY", **more):
            return insert("esg_device", **{"id": id, "facility_id": place, "origin": origin, "role": role, "name": "n", "maker": "m", "model": "m", "serial": id, "state": "REGISTERED",
                                           "created_by": "a", "created_at": t, **more})

        def point(id, origin):
            return insert("esg_meter_point", id=id, facility_id=place, code=id, name="n", kind="electricity_energy", unit="kWh", origin=origin, created_by="a", created_at=t)

        def setting(id, point_id, device_id, origin, parent=None):
            return insert("esg_meter_setting", id=id, point_id=point_id, origin=origin, version=1, valid_from=t, parent_id=parent, device_id=device_id, content="{}", reason="r",
                          created_by="a", created_at=t)

        def batch(id, device_id, origin, grade, **more):
            return insert("esg_reading_batch", **{"id": id, "device_id": device_id, "origin": origin, "batch": id, "grade": grade, "content_sha256": "c", "sent_at": t, "received_at": t,
                                                  "received": 1, "stored": 1, "repeated": 0, "refused": 0, "refusals": "[]", **more})

        def reading(point_id, batch_id, origin):
            return insert("esg_reading", point_id=point_id, at=t, value="1", origin=origin, batch_id=batch_id, received_at=t)

        def calibration(id, device_id, origin):
            return insert("esg_calibration", id=id, device_id=device_id, origin=origin, calibrated_on="2026-01-01", valid_until="2027-01-01", laboratory="l", certificate_no="c",
                          evidence_id="none", points="[]", created_by="a", created_at=t)

        def happened(id, action, person, prepared_by):
            return insert("esg_meter_event", id=id, subject="SETTING", subject_id="s1", action=action, prepared_by=prepared_by, person=person, at=t)

        for good in (device("sim", "SIMULATED"), device("real", "PHYSICAL"), point("ps", "SIMULATED"), point("pr", "PHYSICAL"), setting("s1", "ps", "sim", "SIMULATED"),
                     batch("b1", "sim", "SIMULATED", "SIMULATED"), reading("ps", "b1", "SIMULATED"), happened("e1", "APPROVED", "b", "a")):
            self.execute(good)
        refused = {
            "a real meter behind a simulated gateway": device("m", "PHYSICAL", "METER", gateway_id="sim"),
            "a third origin": device("m", "REAL"),
            "in service by one person": device("m", "PHYSICAL", state="IN_SERVICE", state_by="a"),
            "a simulated point on a real device": setting("s2", "ps", "real", "SIMULATED"),
            "a real point on a simulated device": setting("s2", "pr", "sim", "PHYSICAL"),
            "a point behind itself": setting("s2", "pr", "real", "PHYSICAL", "pr"),
            "a simulated batch that calls itself signed": batch("b2", "sim", "SIMULATED", "SIGNED_BY_REGISTERED_KEY"),
            "a batch of a simulated device as physical": batch("b2", "sim", "PHYSICAL", "UNSIGNED"),
            "a batch that does not add up": batch("b2", "sim", "SIMULATED", "SIMULATED", stored=0),
            "a simulated reading of a real point": reading("pr", "b1", "SIMULATED"),
            "a simulated reading that calls itself physical": reading("ps", "b1", "PHYSICAL"),
            "a second value for the same instant": reading("ps", "b1", "SIMULATED"),
            "a calibration of a simulated device": calibration("c1", "sim", "SIMULATED"),
            "a calibration that calls it physical": calibration("c1", "sim", "PHYSICAL"),
            "approved by the author": happened("e2", "APPROVED", "a", "a"),
            "a second decision": happened("e2", "REJECTED", "c", "a"),
            "a ledger record from a simulated point": f"UPDATE esg_activity_record SET meter_point_id = 'ps' WHERE id = '{activity}'",
            "a ledger record from an unknown point": f"UPDATE esg_activity_record SET meter_point_id = 'zz' WHERE id = '{activity}'",
            "a device that changes its origin": "UPDATE esg_device SET origin = 'PHYSICAL' WHERE id = 'sim'",
            "a device with another serial number": "UPDATE esg_device SET serial = 'other' WHERE id = 'real'",
        }
        # The service leaves the keys of SQLite off (development and the offline demonstration only), so the keys among these rules are a
        # guarantee of PostgreSQL. The ledger rule is a trigger and holds on both.
        keys = ["PRAGMA foreign_keys=ON"] if self.engine.dialect.name == "sqlite" else []
        for what, sql in refused.items():
            with self.subTest(what), self.assertRaises(sa.exc.DBAPIError):
                self.execute(*keys, sql)
        self.execute(f"UPDATE esg_activity_record SET meter_point_id = 'pr' WHERE id = '{activity}'")  # a physical point of the same facility may
        self.execute(f"UPDATE esg_activity_record SET meter_point_id = NULL WHERE id = '{activity}'")
        for table in ("esg_meter_point", "esg_meter_setting", "esg_meter_event", "esg_reading_batch", "esg_reading"):
            for sql in (f"UPDATE {table} SET organization_id = organization_id", f"DELETE FROM {table}"):
                with self.subTest(sql), self.assertRaisesRegex(sa.exc.DBAPIError, "append-only"):
                    self.execute(sql)
        self.execute("UPDATE esg_device SET state = 'REMOVED', state_by = 'a' WHERE id = 'real'")
        with self.assertRaises(sa.exc.DBAPIError):
            self.execute("UPDATE esg_device SET state = 'REGISTERED' WHERE id = 'real'")
        with self.assertRaisesRegex(RuntimeError, "cannot hold them"):
            command.downgrade(alembic_config(self.url), "0023")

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
