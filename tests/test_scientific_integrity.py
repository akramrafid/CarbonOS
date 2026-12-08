"""Scientific integrity regression tests (Phase 01B Task F)."""
import json
import os
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "inference"))

from carbon_monitoring import router as carbon_router  # noqa: E402
from carbon_monitoring.baseline import run_dynamic_baseline_assessment  # noqa: E402


class ScientificIntegrityTests(unittest.TestCase):
    def test_random_fire_alert_generator_removed_from_production_router(self):
        self.assertFalse(
            hasattr(carbon_router, "random_trigger_fire_alert"),
            "Probabilistic random_trigger_fire_alert must not exist in production carbon_monitoring.router",
        )
        self.assertFalse(carbon_router.evaluate_fire_risk_signal())
        self.assertFalse(carbon_router.evaluate_fire_risk_signal(thermal_anomaly_kelvin=300.0, firms_hotspot_count=0))
        self.assertTrue(carbon_router.evaluate_fire_risk_signal(firms_hotspot_count=2))
        self.assertTrue(carbon_router.evaluate_fire_risk_signal(thermal_anomaly_kelvin=320.5))

    def test_synthetic_baseline_carries_non_assurance_provenance_and_blocks_vvb(self):
        poly = json.dumps({
            "type": "Polygon",
            "coordinates": [[[89.50, 22.25], [89.60, 22.25], [89.60, 22.35], [89.50, 22.35], [89.50, 22.25]]],
        })
        result = run_dynamic_baseline_assessment(
            job_id="test-job-synth",
            polygon_geojson=poly,
            project_carbon_tc_ha=125.0,
            forest_area_ha=100.0,
            stratum="SUNDARBANS_MANGROVE",
            satellite_engine=None,
            allow_simulated_fallback=True,
        )
        self.assertFalse(result["vvb_baseline_eligible"])
        self.assertEqual(result["provenance"]["origin"], "synthetic")
        self.assertEqual(result["provenance"]["verification"], "not_verifiable")
        self.assertFalse(result["provenance"]["can_display_live_badge"])
        self.assertFalse(result["provenance"]["vvb_eligible"])
        self.assertIn("NOT assurance-grade", result["experimental_disclaimer"])

    def test_synthetic_biomass_model_metadata_declares_vvb_ineligible(self):
        meta_path = ROOT / "inference" / "models" / "carbon_model_meta.json"
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        self.assertTrue(str(meta.get("trained_on", "")).startswith("synthetic"))
        self.assertIs(meta.get("vvb_eligible"), False)


if __name__ == "__main__":
    unittest.main()
