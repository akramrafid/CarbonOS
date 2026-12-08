"""Regression tests for the universal 5-dimension backend provenance contract."""
from datetime import datetime, timezone
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "inference"))
from esg_rag.provenance import build_provenance  # noqa: E402


class ProvenanceContractTests(unittest.TestCase):
    def test_live_observed_connected_fresh_allows_live_badge(self):
        now = datetime(2026, 12, 8, 10, 0, 0, tzinfo=timezone.utc)
        p = build_provenance(
            origin="live_observed",
            verification="draft_unverified",
            connectivity="connected",
            observed_at="2026-12-08T09:55:00Z",
            max_age_seconds=900,
            source_system="sentinel2-stac",
            now=now,
        )
        self.assertTrue(p["can_display_live_badge"])
        self.assertTrue(p["vvb_eligible"])
        self.assertEqual(p["freshness"]["status"], "fresh")

    def test_synthetic_or_demo_never_displays_live_or_vvb_eligible(self):
        now = datetime(2026, 12, 8, 10, 0, 0, tzinfo=timezone.utc)
        for origin in ("synthetic", "demo_fixture", "unavailable"):
            p = build_provenance(
                origin=origin,
                verification="externally_verified",
                connectivity="connected",
                observed_at="2026-12-08T09:59:00Z",
                evidence_ref="ATT-123",
                now=now,
            )
            self.assertFalse(p["can_display_live_badge"])
            self.assertFalse(p["vvb_eligible"])
            self.assertEqual(p["verification"], "not_verifiable")

    def test_strict_mode_rejects_contradictory_provenance(self):
        with self.assertRaises(ValueError):
            build_provenance(
                origin="synthetic",
                verification="externally_verified",
                evidence_ref="ATT-123",
                strict=True,
            )
        with self.assertRaises(ValueError):
            build_provenance(
                origin="live_observed",
                verification="externally_verified",
                strict=True,
            )

    def test_stale_live_record_disables_live_badge(self):
        now = datetime(2026, 12, 8, 10, 0, 0, tzinfo=timezone.utc)
        p = build_provenance(
            origin="live_observed",
            connectivity="connected",
            observed_at="2026-12-08T09:00:00Z",
            max_age_seconds=900,
            now=now,
        )
        self.assertEqual(p["freshness"]["status"], "stale")
        self.assertFalse(p["can_display_live_badge"])


if __name__ == "__main__":
    unittest.main()
