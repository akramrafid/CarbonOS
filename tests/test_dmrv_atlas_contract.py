"""
Atlas analysis contract against the real API (local FastAPI app, offline EO stubs, temporary database).

The Atlas UI submits POST /api/carbon/analyze, then polls GET /api/carbon/jobs/{job_id}. Its JS contract
tests use tests/fixtures/atlas/analysis_job_completed.json; this test proves that fixture has the same shape
and types as what router._serialize_job actually returns, and that jobs stay inside their organisation.
"""

import json
import os
import sys
import unittest

from fastapi import FastAPI
from fastapi.testclient import TestClient

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(BASE_DIR)
sys.path.append(os.path.join(BASE_DIR, "inference"))

import _isolated_db  # noqa: F401,E402  (temporary database, never backend/db.sqlite3)
from dmrv_harness import setup_dmrv_test_tenants  # noqa: E402
from _offline_eo import offline_eo  # noqa: E402
from inference.carbon_monitoring.database import init_db  # noqa: E402
from inference.carbon_monitoring.router import router as carbon_router, satellite_engine  # noqa: E402

FIXTURE = os.path.join(BASE_DIR, "tests", "fixtures", "atlas", "analysis_job_completed.json")

# The polygon the Atlas sends: GeoJSON [lng, lat], closed ring.
POLYGON = {"type": "Polygon", "coordinates": [[[89.5, 22.25], [89.6, 22.25], [89.6, 22.35], [89.5, 22.35], [89.5, 22.25]]]}


def _kind(value):
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "bool"
    if isinstance(value, (int, float)):
        return "number"
    return type(value).__name__


class AtlasAnalysisContractTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        init_db()
        cls.tenants = setup_dmrv_test_tenants("atlas")
        app = FastAPI()
        app.include_router(carbon_router)
        cls.client = TestClient(app)

    def setUp(self):
        offline_eo(self, satellite_engine)

    def _submit(self, headers):
        resp = self.client.post(
            "/api/carbon/analyze",
            data={
                "polygon_geojson": json.dumps(POLYGON),
                "start_date": "2026-01-01",
                "end_date": "2026-05-01",
                "analysis_type": "ndvi",
                "project_name": "Atlas contract fixture",
            },
            headers=headers,
        )
        self.assertEqual(resp.status_code, 200, resp.text)
        return resp.json()

    def test_analyze_acknowledges_with_a_job_id_only(self):
        ack = self._submit(self.tenants["owner_a"])
        self.assertIsInstance(ack["job_id"], str)
        self.assertEqual(ack["status"], "pending")
        self.assertNotIn("result", ack, "figures arrive from /jobs/{id}, never from the acknowledgement")

    def test_fixture_matches_the_real_job_response(self):
        job_id = self._submit(self.tenants["owner_a"])["job_id"]
        resp = self.client.get(f"/api/carbon/jobs/{job_id}", headers=self.tenants["owner_a"])
        self.assertEqual(resp.status_code, 200, resp.text)
        real = resp.json()
        self.assertEqual(real["status"], "completed")
        with open(FIXTURE, encoding="utf-8") as fh:
            fixture = json.load(fh)

        for section in ("result", "baseline", "provenance"):
            self.assertIsInstance(real[section], dict, section)
            for key, value in fixture[section].items():
                self.assertIn(key, real[section], f"{section}.{key} is in the fixture but not in the API")
                if section == "result" and key == "eo_summary":
                    continue
                real_kind, fixture_kind = _kind(real[section][key]), _kind(value)
                # A nullable number may be null in one and a number in the other; nothing else may differ.
                if "null" not in (real_kind, fixture_kind):
                    self.assertEqual(real_kind, fixture_kind, f"{section}.{key}")
        for key in ("id", "status", "start_date", "end_date", "created_at", "polygon_geojson", "layers", "grid_cells"):
            self.assertIn(key, real)

        # Without credentials the server may still reach public STAC; whichever source it used, it may only
        # claim pixel extraction for a pixel source, which is the rule the Atlas relies on.
        summary = real["result"]["eo_summary"]
        self.assertIsInstance(summary["eo_pixel_verified"], bool)
        self.assertIn(real["provenance"]["data_source"], ("simulated", "stac_live", "gee_live", "copernicus_cdse_live"))
        if real["provenance"]["data_source"] == "simulated":
            self.assertFalse(summary["eo_pixel_verified"])

    def test_export_names_lidar_only_when_the_run_recorded_gedi(self):
        """The VM0047 bundle and the JCM form take the canopy-height method from the run's provenance."""
        from inference.carbon_monitoring.database import SessionLocal
        from inference.carbon_monitoring.models import CarbonResult, EstimateProvenance
        from inference.carbon_monitoring.registry_export import export_vm0047_stocking_index
        from backend.national_registry_bridge.jcm_connector import map_to_jcm_format

        job_id = self._submit(self.tenants["owner_a"])["job_id"]
        db = SessionLocal()
        try:
            result = db.query(CarbonResult).filter(CarbonResult.job_id == job_id).one()
            prov = db.query(EstimateProvenance).filter(EstimateProvenance.result_id == result.id).one()
            bundle = export_vm0047_stocking_index(project_id="atlas-contract", db=db, result_id=result.id)
            sensing = bundle["remote_sensing_telemetry"]
            self.assertEqual(sensing["canopy_height_source"], prov.gedi_tree_height_source)
            if prov.gedi_tree_height_source == "gedi_l2a_rh100_gee":
                self.assertIn("GEDI", sensing["lidar_sensor"])
            else:
                self.assertNotIn("GEDI", sensing["lidar_sensor"])
                self.assertIn("no LiDAR", sensing["lidar_sensor"])

            from types import SimpleNamespace

            project = SimpleNamespace(
                id="atlas-contract-project", external_project_id=None, project_name="Fictional contract project",
                sectoral_scope="Scope 14", sector="Forestry", mitigation_type="Conservation", carbon_standard="JCM",
                company_tax_id="TEST-0000", eligibility_status="positive_list", ndc_commitment_type="conditional",
            )
            jcm = map_to_jcm_format(project, bundle)
            text = json.dumps(jcm)
            canopy = [p for p in jcm["section_e_monitored_parameters"] if p["parameter_id"] == "MP-CANOPY-H"]
            self.assertEqual(len(canopy), 1)
            self.assertEqual(canopy[0]["measurement_method"], sensing["lidar_sensor"])
            if prov.gedi_tree_height_source != "gedi_l2a_rh100_gee":
                self.assertNotIn("GEDI", text)
        finally:
            db.close()

    def test_another_organisation_cannot_read_the_job(self):
        job_id = self._submit(self.tenants["owner_a"])["job_id"]
        resp = self.client.get(f"/api/carbon/jobs/{job_id}", headers=self.tenants["owner_b"])
        self.assertEqual(resp.status_code, 404)

    def test_a_read_only_role_cannot_submit(self):
        resp = self.client.post(
            "/api/carbon/analyze",
            data={"polygon_geojson": json.dumps(POLYGON), "start_date": "2026-01-01", "end_date": "2026-05-01"},
            headers=self.tenants["viewer_a"],
        )
        self.assertEqual(resp.status_code, 403)


if __name__ == "__main__":
    unittest.main()
