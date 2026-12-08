"""Phase 01B Security, RBAC, Upload Validation, Audit Immutability & CSP Regression Tests."""
import datetime as dt
import hashlib
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import jwt

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, os.path.dirname(__file__))
sys.path.insert(0, str(ROOT / "inference"))

from esg_harness import ESGApiTestCase, auth  # noqa: E402
from esg_rag import document_store  # noqa: E402
from esg_rag.ledger_models import ActivityRecord, Bill, ReportingPeriod  # noqa: E402


API = "/api/esg"


class Phase01BSecurityAndRbacTests(ESGApiTestCase):
    def setUp(self):
        super().setUp()
        self.org_id = self.org_a
        self.owner_h = auth("user-a", self.org_id)
        self.other_h = auth("user-b", self.org_b)

        self.add_member(self.org_id, "sec-viewer", "executive_viewer")
        self.add_member(self.org_id, "sec-contrib", "data_contributor")
        self.viewer_h = auth("sec-viewer", self.org_id)
        self.contrib_h = auth("sec-contrib", self.org_id)

        le = self.client.post(
            f"{API}/legal-entities",
            json={"name": "Org A Ltd", "country": "BD"},
            headers=self.owner_h,
        ).json()
        fac = self.client.post(
            f"{API}/facilities",
            json={"legal_entity_id": le["id"], "name": "Factory 1", "country": "BD", "grid_region": "BD-NATIONAL"},
            headers=self.owner_h,
        ).json()
        self.fac_id = fac["id"]

    def test_unauthenticated_and_expired_jwt_rejected_with_401(self):
        res_unauth = self.client.get(f"{API}/bills")
        self.assertEqual(res_unauth.status_code, 401)

        expired_tok = jwt.encode(
            {"sub": "user-a", "exp": 1_000_000_000},
            os.environ["ESG_AUTH_JWT_SECRET"],
            algorithm="HS256",
        )
        res_exp = self.client.get(
            f"{API}/bills",
            headers={"Authorization": f"Bearer {expired_tok}", "X-Organization-Id": self.org_id},
        )
        self.assertEqual(res_exp.status_code, 401)

    def test_bill_definition_mutation_and_approval_routes_enforce_admin_or_operator_at_router(self):
        yaml_body = {"yaml": "parameters: []", "platform_wide": False}
        for headers in (self.viewer_h, self.contrib_h):
            self.assertEqual(
                self.client.post(f"{API}/bill-parameters", json=yaml_body, headers=headers).status_code,
                403,
            )
            self.assertEqual(
                self.client.post(f"{API}/bill-parameters/nonexistent/approve", headers=headers).status_code,
                403,
            )
            self.assertEqual(
                self.client.post(f"{API}/bill-profiles", json=yaml_body, headers=headers).status_code,
                403,
            )
            self.assertEqual(
                self.client.post(f"{API}/bill-profiles/load-repository", headers=headers).status_code,
                403,
            )
            self.assertEqual(
                self.client.post(f"{API}/bill-profiles/nonexistent/approve", headers=headers).status_code,
                403,
            )
        # Even org_owner (not platform operator) is blocked on load-repository
        self.assertEqual(
            self.client.post(f"{API}/bill-profiles/load-repository", headers=self.owner_h).status_code,
            403,
        )

    def test_upload_rejects_disguised_non_document_magic_bytes_with_415(self):
        fake_payload = b"<script>alert('xss')</script> not a real pdf"
        res = self.client.post(
            f"{API}/bills/upload",
            data={"facility_id": self.fac_id, "ocr": "false"},
            files={"file": ("evil.pdf", io.BytesIO(fake_payload), "application/pdf")},
            headers=self.owner_h,
        )
        self.assertEqual(res.status_code, 415, res.text)

    def test_delete_bill_document_blocked_for_locked_period_and_cross_tenant_blocked(self):
        raw_pdf = b"%PDF-1.4\n%fake-audit-pdf\n%%EOF\n"
        sha = hashlib.sha256(raw_pdf).hexdigest()
        with tempfile.TemporaryDirectory() as tmp_uploads:
            with patch.object(document_store, "UPLOADS_DIR", Path(tmp_uploads)), \
                 patch.dict(os.environ, {"ESG_RETAIN_SOURCE_DOCUMENTS": "true"}):
                document_store.save_document(self.org_id, raw_pdf, sha)

                db = self.Session()
                try:
                    period = ReportingPeriod(
                        organization_id=self.org_id,
                        name="FY2026-LOCKED",
                        start_date=dt.date(2026, 1, 1),
                        end_date=dt.date(2026, 12, 31),
                        boundary_method="operational_control",
                        status="LOCKED",
                        created_by="user-a",
                    )
                    db.add(period)
                    db.flush()

                    bill = Bill(
                        organization_id=self.org_id,
                        facility_id=self.fac_id,
                        status="POSTED",
                        source="pdf_text",
                        filename=f"{sha}_utility.pdf",
                        document_sha256=sha,
                        document={"pages": []},
                        findings=[],
                        created_by="user-a",
                    )
                    db.add(bill)
                    db.flush()
                    bill_id = bill.id

                    act = ActivityRecord(
                        organization_id=self.org_id,
                        facility_id=self.fac_id,
                        period_id=period.id,
                        activity_type="electricity",
                        quantity_raw=100,
                        unit_raw="kWh",
                        quantity=100,
                        unit="kWh",
                        activity_start=dt.date(2026, 1, 1),
                        activity_end=dt.date(2026, 1, 31),
                        source_type="document",
                        source_ref=f"bill {bill_id} value 1 page 1",
                        idempotency_key=f"bill:{bill_id}:1",
                        status="APPROVED",
                        created_by="user-a",
                        reviewed_by="sec-reviewer",
                    )
                    db.add(act)
                    db.commit()
                finally:
                    db.close()

                # Cross-tenant download and delete must fail (404, no leakage)
                self.assertEqual(
                    self.client.get(f"{API}/bills/{bill_id}/document", headers=self.other_h).status_code,
                    404,
                )
                self.assertEqual(
                    self.client.delete(f"{API}/bills/{bill_id}/document", headers=self.other_h).status_code,
                    404,
                )

                # Same-tenant delete of LOCKED period document must fail with 409 Conflict
                res_locked = self.client.delete(f"{API}/bills/{bill_id}/document", headers=self.owner_h)
                self.assertEqual(res_locked.status_code, 409, res_locked.text)
                self.assertIsNotNone(document_store.read_document(self.org_id, sha))

    def test_production_vercel_csp_contains_no_localhost_connect_src(self):
        vercel_cfg = json.loads((ROOT / "vercel.json").read_text(encoding="utf-8"))
        for rule in vercel_cfg.get("headers", []):
            for hdr in rule.get("headers", []):
                if hdr.get("key", "").lower() == "content-security-policy":
                    val = hdr.get("value", "")
                    self.assertNotIn("127.0.0.1", val)
                    self.assertNotIn("localhost", val)


if __name__ == "__main__":
    unittest.main()
