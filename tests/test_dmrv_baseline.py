import os
import sys
import unittest
import json
import numpy as np
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

# Add repo root and inference directory to path
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(BASE_DIR)
sys.path.append(os.path.join(BASE_DIR, "inference"))

import _isolated_db  # noqa: F401,E402  (temporary database, never backend/db.sqlite3)
from dmrv_harness import setup_dmrv_test_tenants  # noqa: E402
from inference.carbon_monitoring.database import init_db, SessionLocal
from inference.carbon_monitoring.models import AnalysisJob, CarbonResult, BaselineAssessment
from inference.carbon_monitoring.router import router as carbon_router
from inference.carbon_monitoring.baseline import (
    SyntheticControlEngine,
    LeakageMonitoringEngine,
    run_dynamic_baseline_assessment
)


WITHDRAWN = {"net_creditable_tco2e", "gross_additionality_tco2e", "carbon_additionality_per_ha", "buffer_withheld_tco2e",
             "buffer_deduction_pct", "leakage_deduction_tco2e", "leakage_risk_rating"}


class TestDMRVDynamicBaseline(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        init_db()
        cls.tenants = setup_dmrv_test_tenants("base")
        cls.headers = cls.tenants["owner_a"]
        cls.app = FastAPI(title="dMRV Baseline Test Harness")
        cls.app.include_router(carbon_router)
        cls.client = TestClient(cls.app)

    def setUp(self):
        self.db: Session = SessionLocal()

    def tearDown(self):
        self.db.close()

    def test_01_synthetic_control_optimization_and_weights(self):
        """Verify Abadie et al. convex optimization yields valid weights summing to 1.0."""
        engine = SyntheticControlEngine(stratum="SUNDARBANS_MANGROVE")
        polygon_geojson = json.dumps([[22.25, 89.50], [22.35, 89.50], [22.35, 89.60], [22.25, 89.60]])
        
        donors_data = engine.generate_candidate_donors(polygon_geojson, n_donors=8, years_pre=5, years_post=3)
        self.assertEqual(donors_data["donor_matrix_pre"].shape, (5, 8))
        self.assertEqual(donors_data["donor_matrix_post"].shape, (3, 8))
        
        weights, pre_rmse = engine.fit_synthetic_weights(
            donors_data["project_pre"],
            donors_data["donor_matrix_pre"]
        )

        # Mathematical constraints of synthetic control: w_j >= 0, sum(w) = 1.0
        self.assertTrue(np.all(weights >= -1e-6), "All synthetic weights must be non-negative.")
        self.assertAlmostEqual(float(np.sum(weights)), 1.0, places=5, msg="Synthetic weights must sum to 1.0.")
        self.assertLess(pre_rmse, 6.0, "Pre-treatment fit RMSE should be small.")

        # Counterfactual projection
        counterfactual = engine.compute_counterfactual(donors_data["donor_matrix_post"], weights)
        self.assertEqual(len(counterfactual), 3)
        self.assertTrue(np.all(counterfactual > 50.0), "Counterfactual carbon stock should be realistic.")

    def test_02_leakage_belt_geometry(self):
        polygon = json.dumps([[22.20, 89.45], [22.30, 89.45], [22.30, 89.55], [22.20, 89.55]])
        belt_geo = LeakageMonitoringEngine.calculate_leakage_belt_geometry(polygon, buffer_km=10.0)
        self.assertEqual(belt_geo["buffer_km"], 10.0)
        self.assertGreater(belt_geo["leakage_belt_area_ha"], 1000.0)

    def test_04_baseline_never_returns_a_credit_volume(self):
        """Verify end-to-end dynamic baseline assessment and carbon credit balances."""
        poly = json.dumps([[22.25, 89.50], [22.35, 89.50], [22.35, 89.60], [22.25, 89.60]])
        
        report = run_dynamic_baseline_assessment(
            job_id="TEST_JOB_BASELINE_01",
            polygon_geojson=poly,
            forest_area_ha=1000.0,
            project_carbon_tc_ha=135.0,
            stratum="SUNDARBANS_MANGROVE",
        )

        self.assertEqual(report["baseline_method"], "synthetic_control_abadie")
        self.assertGreater(report["active_donor_count"], 0)
        self.assertEqual(report["data_origin"], "simulated")
        self.assertEqual(report["crediting"]["status"], "BLOCKED")
        self.assertEqual(WITHDRAWN & set(report), set())

    def test_05_api_baseline_persistence_and_endpoints(self):
        """Test GET /api/carbon/baseline/{job_id} and POST /api/carbon/baseline/assess."""
        sundarbans_poly = json.dumps([[22.25, 89.50], [22.35, 89.50], [22.35, 89.60], [22.25, 89.60]])
        
        # 1. Direct simulation endpoint
        direct_payload = {
            "polygon_geojson": sundarbans_poly,
            "forest_area_ha": 500.0,
            "project_carbon_tc_ha": 140.0,
            "stratum": "SUNDARBANS_MANGROVE",
        }
        direct_resp = self.client.post("/api/carbon/baseline/assess", data=direct_payload, headers=self.headers)
        self.assertEqual(direct_resp.status_code, 200)
        direct_data = direct_resp.json()
        self.assertIn("donor_weights", direct_data)
        self.assertEqual(WITHDRAWN & set(direct_data), set())

        # 2. End-to-end analysis job pipeline persistence
        analyze_payload = {
            "polygon_geojson": sundarbans_poly,
            "start_date": "2026-01-01",
            "end_date": "2026-05-01",
            "analysis_type": "carbon_heatmap",
            "project_name": "Sundarbans Baseline Pipeline Test"
        }
        analyze_resp = self.client.post("/api/carbon/analyze", data=analyze_payload, headers=self.headers)
        self.assertEqual(analyze_resp.status_code, 200)
        job_id = analyze_resp.json()["job_id"]

        # Fetch baseline via API
        base_resp = self.client.get(f"/api/carbon/baseline/{job_id}", headers=self.headers)
        self.assertEqual(base_resp.status_code, 200)
        base_data = base_resp.json()

        self.assertEqual(base_data["job_id"], job_id)
        self.assertIn("donor_weights", base_data)
        self.assertIn("trajectory", base_data)
        self.assertEqual(base_data["data_origin"], "simulated")
        self.assertEqual(base_data["crediting"]["status"], "BLOCKED")
        self.assertEqual(WITHDRAWN & set(base_data), set())

        # Nothing is written to the withdrawn columns either, and the job view carries no credit figure.
        with SessionLocal() as db:
            row = db.query(BaselineAssessment).filter_by(job_id=job_id).one()
            self.assertEqual((row.net_creditable_tco2e, row.gross_additionality_tco2e, row.buffer_withheld_tco2e),
                             (None, None, None))
        job = self.client.get(f"/api/carbon/jobs/{job_id}", headers=self.headers).json()
        self.assertNotIn("creditable_tco2e", json.dumps(job))
        self.assertNotIn("confidence", job["result"])
        self.assertEqual(job["result"]["estimate_status"]["status"], "BLOCKED")  # P08: no biomass figure without tested plots

        for path in (f"registry-export/vm0047/{job_id}", f"report/audit-dossier/{job_id}",
                     f"report/audit-dossier/{job_id}?format=pdf", f"report/{job_id}?format=vvb-pdf",
                     f"report/{job_id}?format=markdown"):
            r = self.client.get(f"/api/carbon/{path}", headers=self.headers)
            self.assertEqual((r.status_code, r.json()["detail"]["status"]), (410, "BLOCKED"), path)
        for fmt in ("csv", "geojson", "pdf"):
            body = self.client.get(f"/api/carbon/report/{job_id}?format={fmt}", headers=self.headers).text.lower()
            self.assertTrue("not a credit" in body or "not a removal" in body or "not been checked" in body or "withdrawn" in body, fmt)
            for bad in ("certified", "eligible for issuance", "confidence score"):
                self.assertNotIn(bad, body)


if __name__ == "__main__":
    unittest.main()
