"""P00 reproductions of ledger workflow defects, on the test suite's throwaway database.

Run from the repository root:
    python docs/carbonos-v4/p00/evidence/repro/ledger_defects.py
Each test prints what the current code does. They pass while the defect exists, so P01 should turn each into a
failing regression test before fixing it.
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[5]
sys.path[:0] = [str(ROOT / "tests"), str(ROOT / "inference")]
from sqlalchemy import text  # noqa: E402
from test_esg_ledger import LedgerTestCase as _Base  # noqa: E402


class LedgerDefects(_Base):
    def calc(self):
        return self.post("contrib-a", f"/periods/{self.period}/calculate")

    def lock(self, run):
        return self.call("POST", "user-a", f"/periods/{self.period}/lock", {"calculation_run_id": run["id"]})

    def report(self, snapshot):
        return self.call("GET", "viewer-a", f"/snapshots/{snapshot.json()['id']}/export?format=json").json()

    def ownership(self, **kw):
        body = {"operational_control": True, "financial_control": True, "equity_share_pct": "100", **kw}
        return self.call("POST", "user-a", f"/facilities/{self.fac}/ownership", body)

    def test_l1_pending_scope3_is_left_out_of_a_locked_period(self):
        self.approved()
        rec = self.post("contrib-a", "/scope3-records", {
            "period_id": self.period, "category": "cat_1_purchased_goods", "calculation_method": "supplier_specific",
            "activity_description": "yarn", "quantity": "1000", "unit": "t", "factor_kgco2e_per_unit": "3000",
            "factor_source": "illustrative", "facility_id": self.fac})
        self.post("contrib-a", f"/scope3-records/{rec['id']}/submit")
        res = self.lock(self.calc())
        print("\nL1 lock with a submitted 3,000 t Scope 3 record:", res.status_code,
              self.report(res)["totals_tco2e"]["scope3_status"])

    def test_l2_ownership_change_after_calculation_does_not_invalidate_the_run(self):
        self.approved()
        run = self.calc()
        self.ownership(effective_from="2025-01-01", effective_to="2025-12-31", operational_control=False,
                       financial_control=False, equity_share_pct="0")
        res = self.lock(run)
        print("\nL2 zero-control ownership added after calculation, then lock:", res.status_code,
              "scope 2 t:", self.report(res)["totals_tco2e"]["scope2_location_based"])

    def test_l3_control_date_is_ignored(self):
        self.ownership(effective_from="2025-07-01")
        self.approved()
        print("\nL3 control starts 1 Jul; January bill counted, kg:", self.calc()["scope2_location_kg"])

    def test_l4_one_person_can_reopen_a_locked_period(self):
        self.approved()
        self.lock(self.calc())
        print("\nL4 single-actor restatement:",
              self.call("POST", "user-a", f"/periods/{self.period}/restate", {"reason": "x"}).status_code)

    def test_l5_application_role_can_rewrite_audit_rows_and_snapshots(self):
        self.approved()
        self.lock(self.calc())
        db = self.Session()
        try:
            a = db.execute(text("update esg_audit_event set actor_sub='tampered'")).rowcount
            s = db.execute(text("update esg_report_snapshot set content='{}'")).rowcount
            print("\nL5 audit rows rewritten:", a, "locked snapshots rewritten:", s, "(rolled back)")
        finally:
            db.rollback()

    def test_l6_cbam_export_accepts_out_of_scope_goods_and_double_counts(self):
        self.approved()
        self.calc()
        goods = [{"cn_code": c, "good_name": n, "facility_id": self.fac, "produced_tonnes": "10"}
                 for c, n in (("6109", "Cotton T-shirt"), ("7208", "Hot-rolled steel"))]
        j = self.call("POST", "viewer-a", f"/periods/{self.period}/export/cbam", {"goods_declarations": goods}).json()
        print("\nL6 CBAM from an unlocked run, requested by a viewer:", j["status"],
              [(g["cn_code"], g["indirect_emissions_tco2e"]) for g in j["imported_goods"]])

    def test_l7_analytics_endpoint_reports_an_engine_that_is_not_there(self):
        body = {"activities": {"diesel": 100}}
        a, b = (self.call("POST", "viewer-a", "/duckdb-calculate", body).json() for _ in range(2))
        acc = a["activity_accounting"]
        print("\nL7", acc["engine"], acc["resource_estimate"]["olap_engine"], "latency", acc["latency_ms"],
              "| same input gives same hash:", a["audit_hash"] == b["audit_hash"])


del _Base
if __name__ == "__main__":
    unittest.main(verbosity=0)
