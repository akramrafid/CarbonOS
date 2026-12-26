"""
Phase P2.2 Unit & HTTP Integration Tests — Forest Department ARR (VM0047) & Mangrove (VM0033).
Verifies:
  - Exact Chave et al. (2014) & Komiyama et al. (2005) allometric equations
  - Depth-wise SOC = BD * depth * C% (excluding blind duplicates) & LOI_UNCALIBRATED QA blocker
  - Standing stock alone returns 0.000000 creditable tCO2e
  - Multi-epoch delta (t0 -> t1) with VM0033 brackish salinity (< 18 ppt) CH4 deduction vs saline (>= 18 ppt)
  - Spatial block cross-validation anti-leakage verification
"""
import math
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INF_DIR = os.path.join(BASE_DIR, "inference")
if INF_DIR not in sys.path:
    sys.path.insert(0, INF_DIR)

from carbon_auth_harness import Members
from carbon_monitoring.database import Base, get_db
from carbon_monitoring.forestry_engine import tree_biomass_kg
from carbon_monitoring.forestry_router import router as forestry_router
from carbon_monitoring import models  # noqa: F401
from carbon_monitoring.spine_router import router as spine_router


class TestForestryArrAndMangrove(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        db_path = Path(self.tmpdir.name) / "forestry_test.db"
        self.engine = create_engine(f"sqlite:///{db_path.as_posix()}", connect_args={"check_same_thread": False})
        Base.metadata.create_all(bind=self.engine)
        self.SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=self.engine)

        app = FastAPI()
        app.include_router(spine_router)
        app.include_router(forestry_router)

        def override_get_db():
            db = self.SessionLocal()
            try:
                yield db
            finally:
                db.close()

        app.dependency_overrides[get_db] = override_get_db
        self.client = TestClient(app)
        members = Members(app)
        self.tok = members.token(sub="fd-forester", organization_id="org-bd-fd", role="org_owner")

    def tearDown(self):
        self.engine.dispose()
        self.tmpdir.cleanup()

    def _h(self):
        return {"Authorization": f"Bearer {self.tok}"}

    def test_01_chave_2014_and_komiyama_allometry_formulas(self):
        # Chave 2014: AGB = 0.0673 * (rho * D^2 * H)^0.976
        agb_arr, bgb_arr = tree_biomass_kg("CHAVE_2014", dbh_cm=25.0, height_m=16.0, wood_density=0.60, root_to_shoot_ratio=0.24)
        expected_arr = 0.0673 * ((0.60 * (25.0 ** 2) * 16.0) ** 0.976)
        self.assertAlmostEqual(agb_arr, expected_arr, places=4)
        self.assertAlmostEqual(bgb_arr, expected_arr * 0.24, places=4)

        # Komiyama 2005 Mangrove: AGB = 0.251 * rho * D^2.46; BGB = 0.199 * rho^0.899 * D^2.22
        agb_mng, bgb_mng = tree_biomass_kg("KOMIYAMA_MANGROVE", dbh_cm=20.0, height_m=12.0, wood_density=0.72)
        self.assertAlmostEqual(agb_mng, 0.251 * 0.72 * (20.0 ** 2.46), places=4)
        self.assertAlmostEqual(bgb_mng, 0.199 * (0.72 ** 0.899) * (20.0 ** 2.22), places=4)

    def test_02_mangrove_multi_epoch_delta_salinity_ch4_gate_and_qa_blockers(self):
        proj = self.client.post(
            "/api/dmrv/v2/projects",
            headers=self._h(),
            json={
                "project_code": "FD-SBD-VM0033",
                "project_name": "Sundarbans Coastal Blue Carbon Pilot",
                "project_type": "MANGROVE",
                "methodology_code": "VM0033",
            },
        ).json()
        pid = proj["id"]

        # Create 2 strata: Brackish (<18 ppt -> CH4 deducted) and High Salinity (>=18 ppt -> CH4 negligible)
        st_brack = self.client.post(
            f"/api/dmrv/v2/forestry/projects/{pid}/strata",
            headers=self._h(),
            json={
                "stratum_code": "STR-BRACKISH",
                "stratum_name": "Sundarbans East Oligohaline Sundri",
                "eco_zone": "SUNDARBANS_MANGROVE",
                "allometric_model": "KOMIYAMA_MANGROVE",
                "area_ha": 100.0,
                "buffer_pool_pct": 18.0,
            },
        ).json()
        st_saline = self.client.post(
            f"/api/dmrv/v2/forestry/projects/{pid}/strata",
            headers=self._h(),
            json={
                "stratum_code": "STR-SALINE",
                "stratum_name": "Sundarbans West Polyhaline Gewa",
                "eco_zone": "SUNDARBANS_MANGROVE",
                "allometric_model": "KOMIYAMA_MANGROVE",
                "area_ha": 100.0,
                "buffer_pool_pct": 18.0,
            },
        ).json()

        p0 = self.client.post(
            f"/api/dmrv/v2/projects/{pid}/periods",
            headers=self._h(),
            json={"start_date": "2024-01-01", "end_date": "2024-12-31"},
        ).json()
        p1 = self.client.post(
            f"/api/dmrv/v2/projects/{pid}/periods",
            headers=self._h(),
            json={"start_date": "2026-01-01", "end_date": "2026-12-31"},
        ).json()

        def add_plots(period_id, stratum_id, dbh_list, salinity, soc_c_pct, mdate):
            for idx, dbh in enumerate(dbh_list, start=1):
                r = self.client.post(
                    f"/api/dmrv/v2/forestry/projects/{pid}/plots",
                    headers=self._h(),
                    json={
                        "period_id": period_id,
                        "stratum_id": stratum_id,
                        "plot_code": f"{stratum_id[:4]}-P{idx}",
                        "measurement_date": mdate,
                        "center_lat": 22.25 + idx * 0.06,
                        "center_lng": 89.50 + idx * 0.06,
                        "gps_accuracy_m": 1.8,
                        "plot_radius_m": 15.0,
                        "deadwood_tc_ha": 4.0,
                        "litter_tc_ha": 1.5,
                        "porewater_salinity_ppt": salinity,
                        "trees": [
                            {"species": "Heritiera fomes", "dbh_cm": dbh, "height_m": 13.0, "wood_density_g_cm3": 0.72}
                            for _ in range(18)
                        ],
                        "soil_cores": [
                            {"sample_qr_code": f"QR-{idx}-A", "depth_interval_cm": "0-15", "depth_thickness_cm": 15, "bulk_density_g_cm3": 0.80, "organic_carbon_pct": soc_c_pct},
                            {"sample_qr_code": f"QR-{idx}-B", "depth_interval_cm": "15-100", "depth_thickness_cm": 85, "bulk_density_g_cm3": 0.85, "organic_carbon_pct": soc_c_pct * 0.8},
                            # Blind duplicate MUST NOT double-count SOC
                            {"sample_qr_code": f"QR-{idx}-DUP", "depth_interval_cm": "0-15", "depth_thickness_cm": 15, "bulk_density_g_cm3": 0.80, "organic_carbon_pct": soc_c_pct, "is_blind_duplicate": True},
                        ],
                    },
                )
                self.assertEqual(r.status_code, 201, r.text)

        # Epoch t0 (2024)
        add_plots(p0["id"], st_brack["id"], [18.0, 18.5, 19.0], salinity=12.5, soc_c_pct=2.0, mdate="2024-11-15")
        add_plots(p0["id"], st_saline["id"], [18.0, 18.5, 19.0], salinity=22.0, soc_c_pct=2.0, mdate="2024-11-16")

        # Standing stock alone -> 0 creditable
        ss0 = self.client.get(
            f"/api/dmrv/v2/forestry/projects/{pid}/periods/{p0['id']}/standing-stock",
            headers=self._h(),
        ).json()
        self.assertEqual(ss0["crediting_basis"], "STANDING_STOCK_ONLY_NOT_CREDITABLE")
        self.assertEqual(ss0["creditable_tco2e"], "0.000000")
        # Check exact SOC math (blind duplicate excluded): 0.80*15*2.0 + 0.85*85*1.6 = 24.0 + 115.6 = 139.6 tC/ha
        self.assertAlmostEqual(ss0["strata"][0]["plots"][0]["soc_tc_ha"], 139.6, places=2)

        # Epoch t1 (2026) — trees grew & SOC accreted
        add_plots(p1["id"], st_brack["id"], [21.5, 22.0, 22.5], salinity=12.5, soc_c_pct=2.2, mdate="2026-11-15")
        add_plots(p1["id"], st_saline["id"], [21.5, 22.0, 22.5], salinity=22.0, soc_c_pct=2.2, mdate="2026-11-16")

        with mock.patch.dict(os.environ, {"CARBON_RESEARCH_MODEL": "0"}):  # closed in the product (P08)
            closed = self.client.post(f"/api/dmrv/v2/forestry/projects/{pid}/epoch-deltas", headers=self._h(), json={"baseline_period_id": p0["id"], "current_period_id": p1["id"]})
            self.assertEqual((closed.status_code, closed.headers["x-error-code"]), (409, "NO_TESTED_MODEL"))
            self.assertEqual(self.client.post(f"/api/dmrv/v2/forestry/projects/{pid}/epoch-deltas", json={}).status_code, 401)
        self.enterContext(mock.patch.dict(os.environ, {"CARBON_RESEARCH_MODEL": "1"}))
        delta = self.client.post(
            f"/api/dmrv/v2/forestry/projects/{pid}/epoch-deltas",
            headers=self._h(),
            json={
                "baseline_period_id": p0["id"],
                "current_period_id": p1["id"],
                "delta_baseline_tco2e": 500.0,
                "leakage_tco2e": 100.0,
            },
        )
        self.assertEqual(delta.status_code, 201, delta.text)
        body = delta.json()
        self.assertGreater(body["delta_project_tco2e"], 0.0)
        # Brackish stratum (100 ha * ~2 yr * 5.4236) must trigger > 1000 tCO2e non-CO2 CH4 deduction; saline stratum = 0
        self.assertGreater(body["non_co2_emissions_tco2e"], 1000.0)
        strata_bd = {s["stratum_code"]: s for s in body["breakdown"]["strata"]}
        self.assertGreater(float(strata_bd["STR-BRACKISH"]["non_co2_ch4_tco2e"]), 1000.0)
        self.assertEqual(float(strata_bd["STR-SALINE"]["non_co2_ch4_tco2e"]), 0.0)
        self.assertGreater(body["net_draft_removals_tco2e"], 0.0)
        self.assertEqual(body["breakdown"]["verification_status"], "RESEARCH_ONLY_NOT_CREDITABLE")

        # P10, A1 and A2: what nobody stated is asked for. It is never 0 and never 18 %.
        silent = self.client.post(f"/api/dmrv/v2/forestry/projects/{pid}/epoch-deltas", headers=self._h(), json={"baseline_period_id": p0["id"], "current_period_id": p1["id"]})
        self.assertEqual({e["loc"][-1] for e in silent.json()["detail"]}, {"delta_baseline_tco2e", "leakage_tco2e"})
        plain = self.client.post(f"/api/dmrv/v2/forestry/projects/{pid}/strata", headers=self._h(), json={
            "stratum_code": "NOT-STATED", "stratum_name": "Nobody rated the risk", "eco_zone": "SUNDARBANS_MANGROVE", "allometric_model": "KOMIYAMA_MANGROVE", "area_ha": 1.0}).json()
        self.assertIsNone(plain["buffer_pool_pct"])
        refused = self.client.post(f"/api/dmrv/v2/forestry/projects/{pid}/epoch-deltas", headers=self._h(), json={
            "baseline_period_id": p0["id"], "current_period_id": p1["id"], "delta_baseline_tco2e": 1.0, "leakage_tco2e": 1.0})
        self.assertEqual(refused.status_code, 422)
        self.assertIn("no stated buffer", refused.json()["detail"])

        # Uncalibrated LOI soil core MUST block epoch delta with 422 ForestryQaBlockers
        bad_plot = self.client.post(
            f"/api/dmrv/v2/forestry/projects/{pid}/plots",
            headers=self._h(),
            json={
                "period_id": p1["id"],
                "stratum_id": st_brack["id"],
                "plot_code": "BAD-LOI-PLOT",
                "measurement_date": "2026-11-20",
                "center_lat": 22.3, "center_lng": 89.6,
                "soil_cores": [
                    {"sample_qr_code": "QR-BAD-LOI", "depth_interval_cm": "0-15", "depth_thickness_cm": 15,
                     "bulk_density_g_cm3": 0.8, "organic_carbon_pct": 2.0, "analysis_method": "LOI_UNCALIBRATED"}
                ],
            },
        )
        self.assertEqual(bad_plot.status_code, 201)
        blocked_delta = self.client.post(
            f"/api/dmrv/v2/forestry/projects/{pid}/epoch-deltas",
            headers=self._h(),
            json={"baseline_period_id": p0["id"], "current_period_id": p1["id"], "delta_baseline_tco2e": 500.0, "leakage_tco2e": 100.0},
        )
        self.assertEqual(blocked_delta.status_code, 422)
        self.assertIn("UNVALIDATED_LOI_SOIL_CORE", blocked_delta.text)

    def test_03_spatial_block_cv_prevents_spatial_leakage(self):
        # All plots in one 0.05-deg tile -> flagged SINGLE_SPATIAL_BLOCK_ONLY
        one_tile = self.client.post(
            "/api/dmrv/v2/forestry/spatial-cv",
            headers=self._h(),
            json={
                "block_deg": 0.05,
                "plots": [
                    {"lat": 22.251, "lng": 89.501, "observed_tc_ha": 120.0, "predicted_tc_ha": 115.0},
                    {"lat": 22.252, "lng": 89.502, "observed_tc_ha": 124.0, "predicted_tc_ha": 118.0},
                ],
            },
        ).json()
        self.assertEqual(one_tile["status"], "SINGLE_SPATIAL_BLOCK_ONLY")

        # Multi-block plots -> Leave-One-Spatial-Block-Out CV completes leakage-free
        multi = self.client.post(
            "/api/dmrv/v2/forestry/spatial-cv",
            headers=self._h(),
            json={
                "block_deg": 0.05,
                "plots": [
                    {"lat": 22.21, "lng": 89.51, "observed_tc_ha": 120.0, "predicted_tc_ha": 115.0},
                    {"lat": 22.31, "lng": 89.61, "observed_tc_ha": 135.0, "predicted_tc_ha": 130.0},
                    {"lat": 22.41, "lng": 89.71, "observed_tc_ha": 110.0, "predicted_tc_ha": 106.0},
                ],
            },
        ).json()
        self.assertEqual(multi["status"], "COMPLETED")
        self.assertTrue(multi["leakage_free"])
        self.assertEqual(multi["block_count"], 3)
        self.assertLess(multi["spatial_rmse_tc_ha"], 5.0)


if __name__ == "__main__":
    unittest.main()
