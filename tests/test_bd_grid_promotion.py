"""
Track 2C: Tests for Empirical BD Grid -> Global Reference Factor Promotion.
"""
import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, os.path.dirname(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "inference"))

from esg_harness import ESGApiTestCase  # noqa: E402
from esg_rag.auth import Principal  # noqa: E402
from esg_rag.grid_factor_service import promote_bd_grid_to_global_factor  # noqa: E402
from esg_rag.factor_service import approve_factor  # noqa: E402
from esg_rag.ledger import DomainError, visible_factors  # noqa: E402


def _build_output(status="DRAFT_REVIEWABLE", publisher="BPDB / Petrobangla", extra_doc="BPDB AR 2023-24 p.62"):
    return {
        "inputs_sha256": "b" * 64,
        "years": [
            {
                "fiscal_year": "2023-24",
                "status": status,
                "draft_factor_rows": [
                    {
                        "family": "bd-grid-average-2023-24",
                        "activity_type": "electricity",
                        "unit": "kWh",
                        "kgco2e_per_unit": "0.608412",
                        "gwp_basis": "AR6",
                        "method": "location",
                        "factor_kind": "grid_average",
                        "uncertainty_pct": "3.15",
                        "valid_from": "2023-07-01",
                        "valid_to": "2024-06-30",
                        "source_publisher": publisher,
                        "source_document": extra_doc,
                        "source_url": "https://bpdb.portal.gov.bd/annual-report-2023-24.pdf",
                        "source_page_number": 62,
                        "source_year": 2024,
                    }
                ],
            }
        ],
    }


class BDGridPromotionTest(ESGApiTestCase):
    def setUp(self):
        super().setUp()
        self.tmp_dir = Path(tempfile.mkdtemp(prefix="bd-grid-promo-"))
        self.out_path = self.tmp_dir / "bd_grid_factors.json"
        self.op1 = Principal("op-1", self.org_a, "executive_viewer", False, True)
        self.op2 = Principal("op-2", self.org_b, "executive_viewer", False, True)
        self.tenant_admin = Principal("user-a", self.org_a, "org_owner", False, False)

    def tearDown(self):
        shutil.rmtree(self.tmp_dir, ignore_errors=True)

    def test_non_operator_cannot_promote_bd_grid_factor(self):
        self.out_path.write_text(json.dumps(_build_output()), encoding="utf-8")
        db = self.Session()
        try:
            with self.assertRaises(DomainError) as ctx:
                promote_bd_grid_to_global_factor(db, self.tenant_admin, "2023-24", output_path=self.out_path)
            self.assertEqual(ctx.exception.status, 403)
        finally:
            db.close()

    def test_blocked_method_gap_and_synthetic_outputs_rejected(self):
        db = self.Session()
        try:
            for bad_status in ("BLOCKED", "DRAFT_NO_CROSS_CHECK", "DRAFT_METHOD_GAP", "DRAFT_REFERENCE_GAP"):
                self.out_path.write_text(json.dumps(_build_output(status=bad_status)), encoding="utf-8")
                with self.assertRaises(DomainError) as ctx:
                    promote_bd_grid_to_global_factor(db, self.op1, "2023-24", output_path=self.out_path)
                self.assertEqual(ctx.exception.status, 422)

            self.out_path.write_text(
                json.dumps(_build_output(status="DRAFT_REVIEWABLE", publisher="SYNTHETIC BPDB Calibrated")),
                encoding="utf-8",
            )
            with self.assertRaises(DomainError) as ctx:
                promote_bd_grid_to_global_factor(db, self.op1, "2023-24", output_path=self.out_path)
            self.assertEqual(ctx.exception.status, 422)
        finally:
            db.close()

    def test_draft_reviewable_output_promotes_and_requires_dual_operator_approval(self):
        self.out_path.write_text(json.dumps(_build_output()), encoding="utf-8")
        db = self.Session()
        try:
            factor = promote_bd_grid_to_global_factor(db, self.op1, "2023-24", output_path=self.out_path)
            self.assertIsNone(factor.organization_id)
            self.assertEqual(factor.status, "DRAFT")
            self.assertEqual(factor.provenance_class, "DERIVED_FROM_PUBLISHED")
            self.assertEqual(len(factor.source_file_sha256), 64)
            self.assertEqual(factor.source_page_number, 62)

            # Creator op-1 cannot self-approve
            with self.assertRaises(DomainError) as ctx:
                approve_factor(db, self.op1, factor.id)
            self.assertEqual(ctx.exception.status, 403)

            # Second independent operator approves
            approved = approve_factor(db, self.op2, factor.id)
            self.assertEqual(approved.status, "APPROVED")

            # Visible to both Org A and Org B
            ids_a = [f.id for f in visible_factors(db, Principal("user-a", self.org_a, "org_owner", False, False)).all()]
            ids_b = [f.id for f in visible_factors(db, Principal("user-b", self.org_b, "org_owner", False, False)).all()]
            self.assertIn(factor.id, ids_a)
            self.assertIn(factor.id, ids_b)
        finally:
            db.close()


if __name__ == "__main__":
    unittest.main()
