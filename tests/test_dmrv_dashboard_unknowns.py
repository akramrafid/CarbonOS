"""An organisation with no carbon analyses gets unknown (null) dashboard figures, never zeros or today's date."""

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
from inference.carbon_monitoring.database import init_db  # noqa: E402
from inference.carbon_monitoring.router import router as carbon_router, satellite_engine  # noqa: E402
from _offline_eo import offline_eo  # noqa: E402

UNKNOWN_WITHOUT_ANALYSES = (
    "current_carbon_estimate_tC_ha", "estimated_co2_storage_tCO2e", "forest_health_score", "vegetation_index_ndvi",
    "estimated_biomass_Mg_ha", "confidence_score", "latest_satellite_date", "total_area_size_ha",
    "carbon_agb_tc_ha", "carbon_total_tc_ha", "carbon_lower_90", "relative_margin_of_error",
    "gross_additionality_tco2e", "buffer_withheld_tco2e", "net_creditable_tco2e", "leakage_risk_rating",
)


class DashboardUnknownsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        init_db()
        cls.headers = setup_dmrv_test_tenants("dashnull")["owner_a"]
        app = FastAPI()
        app.include_router(carbon_router)
        cls.client = TestClient(app)

    def setUp(self):
        offline_eo(self, satellite_engine)

    def test_no_analyses_means_unknown_not_zero(self):
        response = self.client.get("/api/carbon/dashboard", headers=self.headers)
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["jobs_count"], 0)
        for key in UNKNOWN_WITHOUT_ANALYSES:
            self.assertIsNone(data[key], f"{key} must be unknown without analyses, got {data[key]!r}")


if __name__ == "__main__":
    unittest.main()
