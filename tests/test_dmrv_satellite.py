"""
Automated Test Suite for Sprint 1: Space Data Ingestion (STAC API + Sentinel-1 SAR + NASA GEDI)

Separated into:
  1. TestDMRVSatelliteOfflineAndMockContract — deterministic offline unit + mocked contract tests (CI default).
  2. TestDMRVSatelliteLiveSTAC — opt-in live external STAC integration tests (set LIVE_STAC_INTEGRATION=1).
"""

import os
import sys
import unittest
from unittest.mock import patch

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(BASE_DIR)
sys.path.append(os.path.join(BASE_DIR, "inference"))

from inference.carbon_monitoring.satellite import SatelliteEngine, STACEngine
from _offline_eo import offline_eo  # noqa: E402


SUNDARBANS_BBOX = [89.50, 22.25, 89.60, 22.35]
SUNDARBANS_POLYGON = [
    [22.25, 89.50],
    [22.35, 89.50],
    [22.35, 89.60],
    [22.25, 89.60],
    [22.25, 89.50],
]
START_DATE = "2023-01-01"
END_DATE = "2023-12-31"


class TestDMRVSatelliteOfflineAndMockContract(unittest.TestCase):
    def setUp(self):
        self.engine = SatelliteEngine()
        self.engine.ee_initialized = False
        offline_eo(self, self.engine)

    def tearDown(self):
        os.environ.pop("DMRV_FORCE_SIMULATION", None)

    def test_01_force_simulation_env_flag(self):
        """Verify DMRV_FORCE_SIMULATION=1 immediately triggers deterministic simulation mode."""
        os.environ["DMRV_FORCE_SIMULATION"] = "1"
        result = self.engine.run_analysis(
            SUNDARBANS_POLYGON,
            START_DATE,
            END_DATE,
            analysis_type="ndvi",
        )
        self.assertEqual(result["data_source"], "simulated")
        self.assertTrue(result["analysis_metadata"].get("simulation"))

    def test_02_fallback_to_simulation_on_stac_failure(self):
        """Verify STAC timeout/connection errors fall back cleanly without raising unhandled exceptions."""
        broken_engine = SatelliteEngine()
        broken_engine.ee_initialized = False
        broken_engine.stac_engine = STACEngine(stac_url="https://invalid.stac.endpoint.example.com/v1", timeout=1)
        with patch.object(broken_engine.stac_engine, "search_sentinel2", side_effect=RuntimeError("STAC unreachable")), \
             patch.object(broken_engine.stac_engine, "search_sentinel1", side_effect=RuntimeError("STAC unreachable")):
            result = broken_engine.run_analysis(
                SUNDARBANS_POLYGON,
                START_DATE,
                END_DATE,
                analysis_type="ndvi",
            )
        self.assertEqual(result["data_source"], "simulated")
        self.assertTrue(result["analysis_metadata"].get("simulation"))

    def test_03_mocked_stac_contract_execution_and_biophysical_bounds(self):
        """Verify STAC pipeline contract deterministically using mocked Sentinel-2 and Sentinel-1 features."""
        mock_s2 = [{
            "id": "S2A_45QYE_20231115_0_L2A",
            "properties": {"eo:cloud_cover": 4.2, "datetime": "2023-11-15T04:32:10Z"},
            "assets": {},
        }]
        mock_s1 = [{
            "id": "S1A_IW_GRDH_1SDV_20231114T000100",
            "properties": {"sar:polarizations": ["VV", "VH"], "datetime": "2023-11-14T00:01:00Z"},
            "assets": {},
        }]
        with patch.object(self.engine.stac_engine, "search_sentinel2", return_value=mock_s2), \
             patch.object(self.engine.stac_engine, "search_sentinel1", return_value=mock_s1):
            result = self.engine.run_analysis(
                SUNDARBANS_POLYGON,
                START_DATE,
                END_DATE,
                analysis_type="carbon_heatmap",
            )
        self.assertEqual(result["data_source"], "stac_live")
        self.assertIn("Sentinel-1 GRD", result["satellite_sources"])
        self.assertIn("Sentinel-2 L2A", result["satellite_sources"])
        meta = result.get("analysis_metadata", {})
        self.assertEqual(meta.get("s2_scene_ids"), ["S2A_45QYE_20231115_0_L2A"])
        self.assertEqual(meta.get("s1_scene_ids"), ["S1A_IW_GRDH_1SDV_20231114T000100"])
        self.assertEqual(meta.get("gedi_tree_height_source"), "formula_estimate_not_gedi_l2b")
        self.assertGreater(result["average_ndvi"], 0.1)
        self.assertLessEqual(result["average_ndvi"], 1.0)
        self.assertLess(result["average_vv"], 0.0)
        self.assertLess(result["average_vh"], result["average_vv"])
        grid = result.get("grid_pixels", [])
        self.assertEqual(len(grid), 64)
        self.assertEqual(len(grid[0]), 64)
        for key in ["ndvi", "evi", "ndwi", "savi", "ndbi", "S1_vv", "S1_vh", "S1_ratio", "tree_height"]:
            self.assertIn(key, grid[0][0])


@unittest.skipUnless(
    os.getenv("LIVE_STAC_INTEGRATION") == "1",
    "Opt-in live external STAC test; set LIVE_STAC_INTEGRATION=1 to run against live Planetary Computer / Earth Search.",
)
class TestDMRVSatelliteLiveSTAC(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine = SatelliteEngine()
        cls.engine.ee_initialized = False
        cls.stac = STACEngine()

    def test_01_stac_sentinel2_optical_query(self):
        features = self.stac.search_sentinel2(SUNDARBANS_BBOX, START_DATE, END_DATE, max_cloud=25, limit=3)
        self.assertGreater(len(features), 0, "STAC should return at least one Sentinel-2 scene.")
        top_scene = features[0]
        self.assertTrue(top_scene["id"].startswith(("S2A_", "S2B_", "S2C_")))
        props = top_scene.get("properties", {})
        self.assertIn("eo:cloud_cover", props)
        self.assertIn("datetime", props)

    def test_02_stac_sentinel1_radar_dual_pol(self):
        features = self.stac.search_sentinel1(SUNDARBANS_BBOX, START_DATE, END_DATE, limit=3)
        self.assertGreater(len(features), 0, "STAC should return at least one Sentinel-1 scene.")
        top_scene = features[0]
        self.assertTrue(top_scene["id"].startswith(("S1A_", "S1B_", "S1C_")))
        polarizations = top_scene.get("properties", {}).get("sar:polarizations", [])
        self.assertIn("VV", polarizations)
        self.assertIn("VH", polarizations)

    def test_03_satellite_engine_stac_live_run(self):
        result = self.engine.run_analysis(
            SUNDARBANS_POLYGON,
            START_DATE,
            END_DATE,
            analysis_type="carbon_heatmap",
        )
        self.assertEqual(result["data_source"], "stac_live")
        meta = result.get("analysis_metadata", {})
        self.assertGreater(len(meta.get("s2_scene_ids", [])), 0)
        self.assertGreater(len(meta.get("s1_scene_ids", [])), 0)


if __name__ == "__main__":
    unittest.main()
