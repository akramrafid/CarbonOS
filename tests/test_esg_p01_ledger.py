"""CarbonOS P01 ledger integrity. Each test names the P00 audit finding it closes; every one failed on methodology 1.3."""
import datetime as dt
import hashlib
import json
import sys
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from sqlalchemy import text  # noqa: E402
from sqlalchemy.exc import DBAPIError  # noqa: E402
from esg_harness import TEST_DB  # noqa: E402
from test_esg_ledger import LedgerTestCase as _Base  # noqa: E402

from esg_rag import accounting as acc, audit_chain, tenancy  # noqa: E402
from esg_rag.ledger_models import AuditEvent  # noqa: E402

FIXTURE = Path(__file__).parent / "fixtures/esg/locked_snapshot_v1_3.json"


class SqliteChainTest(unittest.TestCase):
    """The laptop demonstration uses a SQLite file: requests at the same moment must take turns at the chain."""
    def test_simultaneous_events_keep_one_chain(self):
        import tempfile
        import threading
        from sqlalchemy import create_engine
        from sqlalchemy.orm import sessionmaker
        from esg_rag.models import ESGOrganization
        engine = create_engine(f"sqlite:///{tempfile.mkdtemp()}/chain.sqlite3", connect_args={"timeout": 20, "check_same_thread": False})
        with engine.begin() as c:
            c.exec_driver_sql("PRAGMA journal_mode = WAL")
        AuditEvent.metadata.create_all(engine)
        Session, start, failed = sessionmaker(bind=engine), threading.Barrier(6), []
        with Session() as db:
            db.add(ESGOrganization(id="org", name="Org", created_by_sub="s"))
            db.commit()

        def write(n):
            start.wait()
            for _ in range(15):
                with Session() as db:
                    try:
                        audit_chain.append(db, AuditEvent, organization_id="org", actor_sub=f"p{n}", action="t",
                                           entity_type="t", entity_id=None, data=None)
                        db.commit()
                    except DBAPIError as e:
                        failed.append(str(e.orig))

        people = [threading.Thread(target=write, args=(n,)) for n in range(6)]
        [t.start() for t in people]
        [t.join() for t in people]
        with Session() as db:
            result = audit_chain.verify_chain(db, AuditEvent, "org")
        engine.dispose()
        self.assertEqual(failed, [])
        self.assertEqual((result["valid"], result["events_checked"]), (True, 90))


class P01LedgerTest(_Base):
    def calc(self):
        return self.post("contrib-a", f"/periods/{self.period}/calculate")

    def lock(self, run_, status=None):
        return self.call("POST", "user-a", f"/periods/{self.period}/lock", {"calculation_run_id": run_["id"]}, status)

    def report(self, snap):
        return self.call("GET", "viewer-a", f"/snapshots/{snap['id']}/export?format=json", status=200).json()

    def own(self, status=None, **kw):
        return self.call("POST", "user-a", f"/facilities/{self.fac}/ownership",
                         {"operational_control": True, "financial_control": True, "equity_share_pct": "100", **kw}, status)

    def scope3(self, submit=True):
        rec = self.post("contrib-a", "/scope3-records", {
            "period_id": self.period, "category": "cat_1_purchased_goods", "calculation_method": "supplier_specific",
            "activity_description": "yarn", "quantity": "1000", "unit": "t", "factor_kgco2e_per_unit": "3000",
            "factor_source": "illustrative", "facility_id": self.fac})
        if submit:
            self.post("contrib-a", f"/scope3-records/{rec['id']}/submit")
        return rec["id"]

    # --- dated ownership ---
    def test_control_date_decides_which_bills_count(self):
        self.own(201, effective_from="2025-07-01")
        jan = self.approved()
        self.approved(activity_start="2025-07-01", activity_end="2025-07-31", quantity="1000")
        r = self.calc()
        self.assertEqual(r["scope2_location_kg"], "500.000000")
        self.assertEqual([x["activity_id"] for x in r["excluded"]], [jan["id"]])

    def test_ownership_added_after_calculation_blocks_the_lock(self):
        self.approved()
        r = self.calc()
        o = self.own(201, effective_from="2025-01-01", operational_control=False).json()
        self.assertIn("ownership", self.lock(r, 409).json()["detail"])
        r2 = self.calc()
        self.assertEqual(r2["scope2_location_kg"], "0.000000")
        self.assertNotEqual(r2["input_sha256"], r["input_sha256"])
        # A wrong entry is withdrawn with a reason, stays on record and also invalidates the run.
        self.call("POST", "contrib-a", f"/facility-ownership/{o['id']}/void", {"reason": "wrong"}, 403)
        self.call("POST", "user-b", f"/facility-ownership/{o['id']}/void", {"reason": "wrong"}, 404)
        self.post("user-a", f"/facility-ownership/{o['id']}/void", {"reason": "wrong plant"})
        self.call("POST", "user-a", f"/facility-ownership/{o['id']}/void", {"reason": "again"}, 409)
        self.lock(r2, 409)
        self.assertEqual(self.calc()["scope2_location_kg"], "6172.500000")

    def test_crossing_record_blocks_until_split(self):
        self.own(201, effective_from="2025-01-01", effective_to="2025-01-15", operational_control=True)
        self.approved()
        r = self.calc()
        self.assertEqual([e["code"] for e in r["exceptions"] if e.get("blocking")], ["OWNERSHIP_CHANGES_WITHIN_RECORD"])
        self.assertIn("blocking", self.lock(r, 409).json()["detail"])

    def test_overlapping_ownership_is_rejected(self):
        self.own(201, effective_from="2025-01-01", effective_to="2025-06-30")
        self.own(409, effective_from="2025-06-30")
        self.own(409, effective_from="2024-01-01")
        self.own(201, effective_from="2025-07-01")

    # --- Scope 3 ---
    def test_pending_scope3_blocks_the_lock(self):
        self.approved()
        rec = self.scope3(submit=False)
        self.assertIn("Scope 3", self.lock(self.calc(), 409).json()["detail"])
        self.post("contrib-a", f"/scope3-records/{rec}/submit")
        self.lock(self.calc(), 409)
        self.post("user-a", f"/scope3-records/{rec}/approve")
        self.assertEqual(self.report(self.lock(self.calc(), 201).json())["totals_tco2e"]["scope3"], "3000.000")

    def test_exclusion_needs_an_independent_reviewer_and_reaches_the_report(self):
        self.approved()
        rec = self.scope3()
        run_ = self.calc()
        why = {"reason": "Supplier value has no evidence"}
        self.call("POST", "contrib-a", f"/scope3-records/{rec}/exclude", why, 403)
        self.call("POST", "user-b", f"/scope3-records/{rec}/exclude", why, 404)
        self.call("POST", "user-a", f"/scope3-records/{rec}/exclude", {"reason": ""}, 422)
        self.call("POST", "user-a", f"/scope3-records/{rec}/exclude", {"reason": "   "}, 422)
        self.post("user-a", f"/scope3-records/{rec}/exclude", why)
        self.lock(run_, 409)  # the exclusion is an input: recalculate
        snap = self.lock(self.calc(), 201).json()
        rep = self.report(snap)
        self.assertEqual(rep["totals_tco2e"]["scope3_status"], "NOT_INCLUDED")
        self.assertEqual([(x["record_id"], x["reason"], x["prepared_by"], x["excluded_by"],
                           x["unreviewed_estimate_tco2e"]) for x in rep["scope3_exclusions"]],
                         [(rec, why["reason"], "contrib-a", "user-a", "3000.000")])
        self.assertTrue(any("left out by an independent reviewer" in d for d in rep["disclaimers"]))
        self.assertIn(why["reason"], self.call("GET", "viewer-a", f"/snapshots/{snap['id']}/export?format=csv").text)

    def test_preparer_cannot_exclude_their_own_record(self):
        rec = self.post("user-a", "/scope3-records", {
            "period_id": self.period, "category": "cat_1_purchased_goods", "calculation_method": "supplier_specific",
            "activity_description": "yarn", "quantity": "1", "unit": "t", "factor_kgco2e_per_unit": "1",
            "factor_source": "illustrative", "facility_id": self.fac})["id"]
        self.call("POST", "user-a", f"/scope3-records/{rec}/exclude", {"reason": "mine"}, 403)

    # --- edits re-checked (M-05) ---
    def test_draft_edit_repeats_the_creation_checks(self):
        rec = self.activity().json()
        for bad in ({"activity_start": "2024-12-01"}, {"activity_end": "2026-01-31"},
                    {"activity_start": "2025-03-01", "activity_end": "2025-02-01"}):
            self.call("PATCH", "contrib-a", f"/activities/{rec['id']}", bad, 422)

    # --- audit trail ---
    def verify(self, sub="user-a"):
        return self.call("GET", sub, "/audit-events/verify", status=200).json()

    def triggers(self, create=True):
        name = self.engine.dialect.name
        first = ("esg_audit_event", "esg_report_snapshot", "esg_calculation_run", "esg_calculation_line")
        later = [t for t in tenancy.APPEND_ONLY if t not in first]  # since 0019; their triggers use the function of 0015
        parts = ("no_update", "no_delete") if name == "sqlite" else ("append_only", "no_truncate")
        with self.engine.begin() as c:
            drop = [f"DROP TRIGGER IF EXISTS trg_{t}_{x}" + ("" if name == "sqlite" else f" ON {t}") for t in later for x in parts] + audit_chain.drop_ledger_trigger_ddl(name) \
                + audit_chain.drop_trigger_ddl(name)
            for s in drop + (audit_chain.trigger_ddl(name) + audit_chain.ledger_trigger_ddl(name)
                             + [d for t in later for d in audit_chain.append_only_ddl(name, t)] if create else []):
                c.exec_driver_sql(s.replace("%", "%%") if name == "postgresql" else s)

    def raw(self, *sql, guarded=True):
        """Run SQL as the application's database role, or as an owner who first lifts the triggers."""
        if not guarded:
            self.addCleanup(self.triggers)
            self.triggers(create=False)
        with self.engine.connect() as c:
            for s in sql:
                c.execute(text(s))
            c.commit()

    def test_application_role_cannot_change_or_delete_history(self):
        self.approved()
        self.lock(self.calc(), 201)
        for sql in ("UPDATE esg_audit_event SET actor_sub='x'", "DELETE FROM esg_audit_event",
                    "UPDATE esg_report_snapshot SET content='{}'", "DELETE FROM esg_report_snapshot",
                    "UPDATE esg_organization SET is_demo = (1=1)"):
            with self.assertRaises(DBAPIError, msg=sql):
                self.raw(sql)
        if self.engine.dialect.name == "postgresql":
            for t in audit_chain.PROTECTED_TABLES:
                with self.assertRaisesRegex(DBAPIError, "append-only"):
                    self.raw(f"TRUNCATE {t} CASCADE")
        v = self.verify()
        self.assertTrue(v["valid"], v)
        self.assertEqual([r["chain_head_matches"] for r in v["locked_reports"]], [True])

    def test_owner_tampering_is_found(self):
        self.approved()
        self.lock(self.calc(), 201)
        org = f"organization_id='{self.org_a}'"
        n = self.verify()["chain"]["events_checked"]
        cases = {
            "content was changed": f"UPDATE esg_audit_event SET actor_sub='x' WHERE {org} AND chain_seq=3",
            "missing": f"DELETE FROM esg_audit_event WHERE {org} AND chain_seq=3",
            "reordered": f"UPDATE esg_audit_event SET chain_seq=9999 WHERE {org} AND chain_seq=3",
            "link to the previous": f"UPDATE esg_audit_event SET prev_hash='{'0' * 64}' WHERE {org} AND chain_seq=3",
        }
        rows = self.export()
        for expected, sql in cases.items():
            with self.subTest(expected):
                self.raw(sql, guarded=False)
                v = self.verify()
                self.assertFalse(v["valid"])
                self.assertIn(expected, v["chain"]["problem"])
                self.restore(rows)
                self.assertEqual(self.verify()["chain"]["events_checked"], n)

        # Rewriting the whole chain consistently passes the chain check, but not the head stored in the locked report.
        prev = audit_chain.GENESIS
        for e in rows:
            e = {**e, "prev_hash": prev, "actor_sub": "x"}
            prev = e["event_hash"] = audit_chain.event_hash(e)
            self.raw(f"UPDATE esg_audit_event SET actor_sub='x', prev_hash='{e['prev_hash']}', event_hash='{prev}' "
                     f"WHERE {org} AND chain_seq={e['chain_seq']}")
        v = self.verify()
        self.assertTrue(v["chain"]["valid"])
        self.assertEqual([r["chain_head_matches"] for r in v["locked_reports"]], [False])
        self.assertFalse(v["valid"])

    def test_owner_change_to_a_locked_report_is_found(self):
        self.approved()
        self.lock(self.calc(), 201)
        self.raw("UPDATE esg_report_snapshot SET content = replace(content, '6.173', '1.000')", guarded=False)
        v = self.verify()
        self.assertTrue(v["chain"]["valid"])
        self.assertEqual([r["content_matches_digest"] for r in v["locked_reports"]], [False])
        self.assertFalse(v["valid"])

    def export(self, sub="user-a"):
        return self.call("GET", sub, "/audit-events/export", status=200).json()["events"]

    def restore(self, rows):
        db = self.Session()
        try:
            db.query(AuditEvent).filter(AuditEvent.organization_id == self.org_a).delete()
            for e in rows:
                db.add(AuditEvent(**{**e, "created_at": dt.datetime.fromisoformat(e["created_at"].rstrip("Z"))
                                  .replace(tzinfo=dt.timezone.utc)}))
            db.commit()
        finally:
            db.close()

    def test_chains_are_separate_and_exportable(self):
        self.post("user-b", "/legal-entities", {"name": "B Ltd", "country": "BD"})
        a, b = self.export(), self.export("user-b")
        self.assertEqual([e["chain_seq"] for e in b], list(range(1, len(b) + 1)))
        self.assertEqual({e["organization_id"] for e in a}, {self.org_a})
        self.assertTrue(audit_chain.verify_events(a)["valid"])
        self.assertFalse(audit_chain.verify_events(a[:2] + a[3:])["valid"])
        self.call("GET", "contrib-a", "/audit-events/verify", status=403)
        self.call("GET", "contrib-a", "/audit-events/export", status=403)

    @unittest.skipUnless(TEST_DB, "needs concurrent transactions: PostgreSQL only")
    def test_uncommitted_edit_and_lock_cannot_both_win(self):
        self.approved()
        run_ = self.calc()
        rec = self.activity(activity_start="2025-02-01", activity_end="2025-02-28").json()
        self.post("contrib-a", f"/activities/{rec['id']}/submit")
        self.post("user-a", f"/activities/{rec['id']}/reject", {"comment": "no"})
        from concurrent.futures import ThreadPoolExecutor

        from esg_rag.ledger_models import ReportingPeriod
        db = self.Session()
        with ThreadPoolExecutor(1) as pool:
            try:
                db.query(ReportingPeriod).filter_by(id=self.period).with_for_update(read=True).one()  # a writer at work
                locking = pool.submit(self.lock, run_)
                time.sleep(1)
                self.assertFalse(locking.done())
            finally:
                db.rollback()
                db.close()
            self.assertEqual(locking.result(30).status_code, 201)
        self.assertTrue(self.verify()["valid"])

    @unittest.skipUnless(TEST_DB, "needs concurrent transactions: PostgreSQL only")
    def test_simultaneous_events_keep_one_chain(self):
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(8) as pool:
            codes = list(pool.map(lambda i: self.call("POST", "user-a", "/legal-entities",
                                                      {"name": f"L{i}", "country": "BD"}).status_code, range(24)))
        self.assertLess(max(codes), 300)
        self.assertTrue(self.verify()["valid"])

    def test_standalone_verifier_agrees(self):
        self.approved()
        rep = self.report(self.lock(self.calc(), 201).json())
        sys.path.insert(0, str(Path(__file__).parents[1] / "scripts"))
        from verify_audit_chain import check
        exp = self.call("GET", "user-a", "/audit-events/export", status=200).json()
        heads, problem = check(exp)
        self.assertIsNone(problem)
        self.assertEqual(heads[rep["audit_chain_head"]["sequence"]], rep["audit_chain_head"]["event_hash"])
        exp["events"][2]["action"] = "x"
        self.assertIn("event 3", check(exp)[1])

    # --- history ---
    def test_report_locked_under_1_3_stays_readable_and_unchanged(self):
        f = json.loads(FIXTURE.read_text())
        self.assertEqual(hashlib.sha256(f["content"].encode()).hexdigest(), f["content_sha256"])
        old = json.loads(f["content"])
        self.assertIn("scope12-1.3", json.dumps(old))
        self.assertEqual(acc.METHODOLOGY_VERSION, "carbonos-ghg-scope12-1.5")
        from types import SimpleNamespace

        from esg_rag import ledger
        self.assertTrue(ledger.export_snapshot(SimpleNamespace(**f), "csv"))


del _Base
if __name__ == "__main__":
    unittest.main()
