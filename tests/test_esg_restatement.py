"""
Phase P3 ESG Production Hardening Tests:
- Dual-control period restatement request / reject / approve lifecycle
- Independent reviewer enforcement (403 on self-approval, 403 for data_contributor requester)
- Snapshot immutability across revisions + exact Decimal revision delta comparison
- Single-actor /restate is always refused
- Dynamic Scope 3 disclaimer honesty when Scope 3 records are approved
- Official regulatory corpus status endpoint & query corpus grounding classification
"""
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(__file__))
from esg_harness import EVIDENCE, ESGApiTestCase, auth  # noqa: E402
from esg_rag.models import ESGDocument  # noqa: E402

API = "/api/esg"


class EsgDualRestatementAndCorpusTest(ESGApiTestCase):
    def setUp(self):
        super().setUp()
        self.add_member(self.org_a, "admin-a", "esg_admin")
        self.add_member(self.org_a, "auditor-a", "auditor")
        self.add_member(self.org_a, "contrib-a", "data_contributor")
        self.add_member(self.org_a, "viewer-a", "executive_viewer")

        self.le = self._post("user-a", "/legal-entities", {"name": "Delta Fabrics Ltd", "country": "BD"})["id"]
        self.fac = self._post("user-a", "/facilities", {
            "legal_entity_id": self.le,
            "name": "Gazipur Mill",
            "country": "BD",
            "grid_region": "BD-TEST",
        })["id"]
        self.period = self._post("user-a", "/periods", {
            "name": "FY2025",
            "start_date": "2025-01-01",
            "end_date": "2025-12-31",
            "boundary_method": "operational_control",
        })["id"]
        self._approve_factor("grid", "electricity", "kWh", "0.500", "location", "grid_average")
        self._approve_factor("diesel", "diesel", "L", "2.700", "direct", None)

    def _call(self, method, sub, path, body=None, status=None, org=None):
        res = self.client.request(method, API + path, json=body, headers=auth(sub, org))
        if status is not None:
            self.assertEqual(res.status_code, status, res.text)
        return res

    def _post(self, sub, path, body=None):
        res = self._call("POST", sub, path, body)
        self.assertLess(res.status_code, 300, res.text)
        return res.json()

    def _approve_factor(self, family, activity_type, unit, value, method, factor_kind):
        fid = self._post("user-a", "/factors", {
            "family": family,
            "activity_type": activity_type,
            "unit": unit,
            "kgco2e_per_unit": value,
            "region": "BD-TEST",
            "gwp_basis": "AR6",
            "method": method,
            "factor_kind": factor_kind,
            "valid_from": "2024-01-01",
            "source_publisher": "TEST FIXTURE",
            "source_document": "Test factor sheet",
            "source_year": 2024, **EVIDENCE,
        })["id"]
        self._post("admin-a", f"/factors/{fid}/approve")
        return fid

    def _seed_and_lock_rev1(self):
        act = self._post("contrib-a", "/activities", {
            "facility_id": self.fac,
            "period_id": self.period,
            "activity_type": "electricity",
            "quantity": "10000",
            "unit": "kWh",
            "activity_start": "2025-01-01",
            "activity_end": "2025-01-31",
            "source_type": "manual",
        })
        self._post("contrib-a", f"/activities/{act['id']}/submit")
        self._post("auditor-a", f"/activities/{act['id']}/approve")
        run1 = self._post("contrib-a", f"/periods/{self.period}/calculate")
        snap1 = self._post("user-a", f"/periods/{self.period}/lock", {"calculation_run_id": run1["id"]})
        return snap1

    def test_dual_control_restatement_lifecycle_and_revision_diff(self):
        # Cannot request restatement while OPEN
        self._call("POST", "user-a", f"/periods/{self.period}/restatement-requests", {
            "reason": "Too early",
            "trigger_category": "ERROR_CORRECTION",
        }, status=409)

        snap1 = self._seed_and_lock_rev1()
        first_export = self._call("GET", "viewer-a", f"/snapshots/{snap1['id']}/export?format=json", status=200).content

        # Before second snapshot, compare endpoint reports comparable=False honestly
        pre_cmp = self._call("GET", "viewer-a", f"/periods/{self.period}/revisions/compare", status=200).json()
        self.assertFalse(pre_cmp["comparable"])
        self.assertEqual(pre_cmp["available_revisions"], [1])

        # Data contributor lacks permission to request restatement
        self._call("POST", "contrib-a", f"/periods/{self.period}/restatement-requests", {
            "reason": "Unauthorized request",
            "trigger_category": "ERROR_CORRECTION",
        }, status=403)

        # Org owner submits restatement request
        req1 = self._call("POST", "user-a", f"/periods/{self.period}/restatement-requests", {
            "reason": "Corrected utility invoice and newly verified Scope 3 cat 4 freight data",
            "trigger_category": "ERROR_CORRECTION",
        }, status=201).json()
        self.assertEqual(req1["status"], "PENDING")
        self.assertEqual(req1["from_revision"], 1)
        self.assertEqual(req1["prior_snapshot_sha256"], snap1["content_sha256"])

        # Duplicate pending request blocked
        self._call("POST", "admin-a", f"/periods/{self.period}/restatement-requests", {
            "reason": "Duplicate",
            "trigger_category": "AUDITOR_FINDING",
        }, status=409)

        # Self-approval blocked (403 separation of duties)
        self._call("POST", "user-a", f"/restatement-requests/{req1['id']}/approve", {}, status=403)

        # Rejection requires comment (422)
        self._call("POST", "auditor-a", f"/restatement-requests/{req1['id']}/reject", {"comment": ""}, status=422)

        # Independent auditor rejects first request -> period stays LOCKED rev 1
        rej = self._call("POST", "auditor-a", f"/restatement-requests/{req1['id']}/reject", {
            "comment": "Attach updated utility invoice reference before reopening",
        }, status=200).json()
        self.assertEqual(rej["status"], "REJECTED")
        self.assertEqual(rej["reviewed_by"], "auditor-a")

        # Second request opened with STRUCTURAL_CHANGE and approved by independent auditor
        req2 = self._call("POST", "user-a", f"/periods/{self.period}/restatement-requests", {
            "reason": "Updated national grid factor v2 and approved Scope 3 cat 4 freight",
            "trigger_category": "METHODOLOGY_UPDATE",
        }, status=201).json()
        app = self._call("POST", "auditor-a", f"/restatement-requests/{req2['id']}/approve", {
            "comment": "Verified factor provenance and freight bills",
        }, status=200).json()
        self.assertEqual(app["status"], "APPROVED")
        self.assertEqual(app["from_revision"], 1)
        self.assertEqual(app["to_revision"], 2)

        # Earlier rev 1 snapshot remains byte-for-byte immutable
        still_first = self._call("GET", "viewer-a", f"/snapshots/{snap1['id']}/export?format=json", status=200).content
        self.assertEqual(still_first, first_export)

        # Publish updated grid factor (0.700 kgCO2e/kWh) + approved Scope 3 record, recalculate & lock rev 2
        self._approve_factor("grid", "electricity", "kWh", "0.700", "location", "grid_average")
        s3 = self._post("contrib-a", "/scope3-records", {
            "period_id": self.period,
            "facility_id": self.fac,
            "category": "cat_4_upstream_transport",
            "calculation_method": "average_data",
            "supplier_name": "Padma Logistics",
            "activity_description": "Inbound yarn haulage",
            "quantity": "2000",
            "unit": "tkm",
            "factor_kgco2e_per_unit": "0.100",
            "factor_source": "DEFRA 2024 Freight",
        })
        self._post("contrib-a", f"/scope3-records/{s3['id']}/submit")
        self._post("auditor-a", f"/scope3-records/{s3['id']}/approve")

        run2 = self._post("contrib-a", f"/periods/{self.period}/calculate")
        snap2 = self._post("admin-a", f"/periods/{self.period}/lock", {"calculation_run_id": run2["id"]})
        self.assertEqual(snap2["revision"], 2)

        # Dynamic disclaimer honesty: rev 2 includes Scope 3 so disclaimer does NOT claim Scope 3 is excluded
        rev2_json = self._call("GET", "viewer-a", f"/snapshots/{snap2['id']}/export?format=json", status=200).json()
        self.assertEqual(rev2_json["totals_tco2e"]["scope3_status"], "INCLUDED")
        self.assertEqual(rev2_json["totals_tco2e"]["scope3"], "0.200")
        self.assertIn("covers only the approved records", rev2_json["disclaimers"][1])

        # Revision comparison returns exact Decimal deltas and restatement trail
        cmp_res = self._call("GET", "viewer-a", f"/periods/{self.period}/revisions/compare?from_revision=1&to_revision=2", status=200).json()
        self.assertTrue(cmp_res["comparable"])
        self.assertEqual(cmp_res["from_snapshot"]["revision"], 1)
        self.assertEqual(cmp_res["to_snapshot"]["revision"], 2)
        self.assertEqual(cmp_res["deltas"]["scope2_location_tco2e"]["from"], "5.000")
        self.assertEqual(cmp_res["deltas"]["scope2_location_tco2e"]["to"], "7.000")
        self.assertEqual(cmp_res["deltas"]["scope2_location_tco2e"]["delta"], "2.000")
        self.assertEqual(cmp_res["deltas"]["scope2_location_tco2e"]["delta_pct"], "40.00")
        self.assertEqual(cmp_res["deltas"]["scope3_tco2e"]["from"], None)
        self.assertEqual(cmp_res["deltas"]["scope3_tco2e"]["to"], "0.200")
        self.assertEqual(len(cmp_res["restatement_trail"]), 2)
        self.assertEqual(cmp_res["restatement_trail"][-1]["status"], "APPROVED")

        # Audit trail logs dual-control events
        events = [e["action"] for e in self._call("GET", "auditor-a", "/audit-events?limit=200", status=200).json()["items"]]
        for act in ("period.restate_request", "period.restate_rejected", "period.restate_approved"):
            self.assertIn(act, events)

    def test_one_person_can_never_reopen_a_locked_period(self):
        self._seed_and_lock_rev1()
        for flag in ("", "false", "true"):  # the 1.3 opt-in flag no longer matters
            with mock.patch.dict(os.environ, {"ESG_STRICT_DUAL_RESTATEMENT": flag}):
                res = self._call("POST", "user-a", f"/periods/{self.period}/restate", {"reason": "Direct"}, status=409)
                self.assertIn("two people", res.json()["detail"])

    def test_corpus_status_and_query_grounding_warning(self):
        # Status endpoint reports grounding readiness accurately for non-demo tenant
        status_res = self._call("GET", "viewer-a", "/corpus/status", status=200).json()
        self.assertIn("grounding_readiness", status_res)
        self.assertTrue(status_res["agent_authored_excluded_for_caller"])
        self.assertFalse(status_res["is_demo_workspace"])

        # Add a verified official verbatim PDF metadata record into SQL and confirm readiness flips
        db = self.Session()
        try:
            db.add(ESGDocument(
                tenant_id="global_regulatory",
                corpus="regulatory",
                filename="Bangladesh_ECR_2023_Official_Gazette.pdf",
                checksum="a" * 64,
                file_size=12345,
                chunk_count=3,
                meta_info={
                    "verbatim": True,
                    "is_official": True,
                    "source_status": "OFFICIAL_VERBATIM",
                    "publisher": "MoEFCC",
                    "year": 2023,
                    "file_sha256": "a" * 64,
                },
            ))
            db.commit()
        finally:
            db.close()

        status_after = self._call("GET", "viewer-a", "/corpus/status", status=200).json()
        self.assertEqual(status_after["grounding_readiness"], "READY_OFFICIAL_CORPUS")
        self.assertGreaterEqual(status_after["official_sql_documents"], 1)

        # Insufficient query on regulatory corpus for non-demo tenant carries corpus_grounding_status + warning
        q_res = self._call("POST", "viewer-a", "/query", {
            "query": "Explain Martian atmospheric tax rules under ECR 2099",
            "corpus": "regulatory",
        }, status=200).json()
        self.assertEqual(q_res["corpus_grounding_status"], "INSUFFICIENT_EVIDENCE")
        self.assertIsNotNone(q_res["corpus_warning"])


if __name__ == "__main__":
    unittest.main()
