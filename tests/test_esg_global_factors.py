"""
Tests for Global Reference Factor Registry (Item 3, Proposal 1 - Option C + refinements):
- Only platform_operator may create or approve global reference factors.
- Published global factors require 64-char source_file_sha256, 1-based source_page_number, and source_url.
- Dual-operator approval is enforced even among platform operators.
- Approved global factors are readable by all tenants while custom tenant factors stay isolated.
- Partial unique index enforces uniqueness even when organization_id IS NULL.
- Strict mode blocks tenant location/grid_average & residual_mix factors while permitting supplier_specific & Scope 1.
"""
import datetime as dt
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(__file__))
from esg_harness import ESGApiTestCase, auth, token  # noqa: E402
from sqlalchemy.exc import IntegrityError  # noqa: E402
from esg_rag.ledger_models import EmissionFactor  # noqa: E402

API = "/api/esg"
SHA_A = "a" * 64


def _global_payload(**overrides):
    base = {
        "family": "bd-grid-official",
        "activity_type": "electricity",
        "unit": "kWh",
        "kgco2e_per_unit": "0.612000",
        "region": "BD-NATIONAL",
        "gwp_basis": "AR6",
        "method": "location",
        "factor_kind": "grid_average",
        "valid_from": "2024-07-01",
        "valid_to": "2025-06-30",
        "source_publisher": "Bangladesh Power Development Board",
        "source_document": "BPDB Annual Report FY2023-24",
        "source_url": "https://bpdb.gov.bd/annual-report-2023-24.pdf",
        "source_table_ref": "Table 12, p. 62",
        "source_file_sha256": SHA_A,
        "source_page_number": 62,
        "source_year": 2024,
        "provenance_class": "PUBLISHED",
    }
    base.update(overrides)
    return base


class GlobalReferenceFactorTest(ESGApiTestCase):
    def setUp(self):
        super().setUp()
        self.add_member(self.org_a, "op-1", "executive_viewer")
        self.add_member(self.org_b, "op-2", "executive_viewer")

    def test_tenant_admin_cannot_create_or_approve_global_factor(self):
        # Non-operator cannot create via /factors/global or /factors?platform_wide=true
        res1 = self.client.post(f"{API}/factors/global", json=_global_payload(), headers=auth("user-a"))
        self.assertEqual(res1.status_code, 403)
        res2 = self.client.post(f"{API}/factors?platform_wide=true", json=_global_payload(), headers=auth("user-a"))
        self.assertEqual(res2.status_code, 403)

        # Operator creates DRAFT global factor; tenant org_owner cannot approve it
        with mock.patch.dict(os.environ, {"ESG_PLATFORM_OPERATOR_SUBS": "op-1,op-2"}):
            created = self.client.post(f"{API}/factors/global", json=_global_payload(), headers=auth("op-1"))
            self.assertEqual(created.status_code, 201, created.text)
            fid = created.json()["id"]
            self.assertTrue(created.json()["is_global"])

            appr_tenant = self.client.post(f"{API}/factors/{fid}/approve", headers=auth("user-a"))
            self.assertEqual(appr_tenant.status_code, 403)

    def test_global_published_factor_requires_sha256_page_and_url(self):
        with mock.patch.dict(os.environ, {"ESG_PLATFORM_OPERATOR_SUBS": "op-1,op-2"}):
            for missing in (
                {"source_file_sha256": None},
                {"source_page_number": None},
                {"source_url": None},
                {"source_url": "   "},
            ):
                res = self.client.post(
                    f"{API}/factors/global",
                    json=_global_payload(**missing),
                    headers=auth("op-1"),
                )
                self.assertEqual(res.status_code, 422, f"Expected 422 for {missing}, got {res.status_code}: {res.text}")

    def test_global_factor_dual_operator_approval_and_cross_tenant_read(self):
        self.add_member(self.org_a, "admin-a", "esg_admin")
        with mock.patch.dict(os.environ, {"ESG_PLATFORM_OPERATOR_SUBS": "op-1,op-2"}):
            # op-1 creates global factor
            res_create = self.client.post(f"{API}/factors/global", json=_global_payload(), headers=auth("op-1"))
            self.assertEqual(res_create.status_code, 201, res_create.text)
            gf_id = res_create.json()["id"]

            # op-1 cannot self-approve even as platform_operator
            self.assertEqual(self.client.post(f"{API}/factors/{gf_id}/approve", headers=auth("op-1")).status_code, 403)

            # op-2 approves global factor
            res_appr = self.client.post(f"{API}/factors/{gf_id}/approve", headers=auth("op-2"))
            self.assertEqual(res_appr.status_code, 200, res_appr.text)
            self.assertEqual(res_appr.json()["status"], "APPROVED")
            self.assertTrue(res_appr.json()["is_global"])
            self.assertEqual(res_appr.json()["source_file_sha256"], SHA_A)
            self.assertEqual(res_appr.json()["source_page_number"], 62)

        # Shared canonical email across op-1 and op-2 also blocks global approval
        with mock.patch.dict(os.environ, {"ESG_PLATFORM_OPERATOR_SUBS": "op-1,op-2"}):
            res2 = self.client.post(
                f"{API}/factors/global",
                json=_global_payload(family="bd-grid-official-v2"),
                headers={"Authorization": f"Bearer {token('op-1', email='ops+1@carbonos.test', email_verified=True)}"},
            )
            self.assertEqual(res2.status_code, 201)
            gf2_id = res2.json()["id"]
            res2_appr = self.client.post(
                f"{API}/factors/{gf2_id}/approve",
                headers={"Authorization": f"Bearer {token('op-2', email='ops+2@carbonos.test', email_verified=True)}"},
            )
            self.assertEqual(res2_appr.status_code, 403)

        # Create a tenant-custom supplier factor in Org A only
        tenant_res = self.client.post(
            f"{API}/factors",
            json={
                "family": "supplier-ppa-a",
                "activity_type": "electricity",
                "unit": "kWh",
                "kgco2e_per_unit": "0.120000",
                "region": "BD-NATIONAL",
                "gwp_basis": "AR6",
                "method": "market",
                "factor_kind": "supplier_specific",
                "valid_from": "2024-01-01",
                "source_publisher": "Supplier Solar Co",
                "source_document": "PPA Annex A",
                "source_year": 2024,
            },
            headers=auth("user-a"),
        )
        self.assertEqual(tenant_res.status_code, 201, tenant_res.text)
        tf_id = tenant_res.json()["id"]
        self.assertFalse(tenant_res.json()["is_global"])
        self.assertEqual(self.client.post(f"{API}/factors/{tf_id}/approve", headers=auth("admin-a")).status_code, 200)

        # Both Org A and Org B can see the approved global factor via /factors/global and /factors?scope=global
        for caller in ("user-a", "user-b"):
            g_list = self.client.get(f"{API}/factors/global?status=APPROVED", headers=auth(caller)).json()["items"]
            self.assertIn(gf_id, [f["id"] for f in g_list])
            scoped_g = self.client.get(f"{API}/factors?scope=global&status=APPROVED", headers=auth(caller)).json()["items"]
            self.assertIn(gf_id, [f["id"] for f in scoped_g])

        # Org B still cannot see Org A's tenant-scoped custom factor
        org_b_all = self.client.get(f"{API}/factors", headers=auth("user-b")).json()["items"]
        self.assertNotIn(tf_id, [f["id"] for f in org_b_all])

    def test_global_factor_partial_unique_index_prevents_null_org_duplicates(self):
        db = self.Session()
        try:
            row1 = EmissionFactor(
                organization_id=None,
                family="platform:idx-test",
                version=1,
                activity_type="electricity",
                unit="kWh",
                kgco2e_per_unit="0.600000",
                region="BD-NATIONAL",
                gwp_basis="AR6",
                method="location",
                factor_kind="grid_average",
                provenance_class="PUBLISHED",
                valid_from=dt.date(2024, 1, 1),
                source_publisher="Pub",
                source_document="Doc",
                source_file_sha256=SHA_A,
                source_page_number=1,
                source_year=2024,
                is_custom=False,
                status="DRAFT",
                created_by="op-1",
            )
            db.add(row1)
            db.commit()

            row2 = EmissionFactor(
                organization_id=None,
                family="platform:idx-test",
                version=1,
                activity_type="electricity",
                unit="kWh",
                kgco2e_per_unit="0.600000",
                region="BD-NATIONAL",
                gwp_basis="AR6",
                method="location",
                factor_kind="grid_average",
                provenance_class="PUBLISHED",
                valid_from=dt.date(2024, 1, 1),
                source_publisher="Pub",
                source_document="Doc",
                source_file_sha256=SHA_A,
                source_page_number=1,
                source_year=2024,
                is_custom=False,
                status="DRAFT",
                created_by="op-2",
            )
            db.add(row2)
            with self.assertRaises(IntegrityError):
                db.commit()
            db.rollback()
        finally:
            db.close()

    def test_strict_global_reference_mode_blocks_tenant_grid_allows_supplier_specific(self):
        with mock.patch.dict(os.environ, {"ESG_STRICT_GLOBAL_REFERENCE_FACTORS": "true"}):
            # Tenant location grid_average blocked
            blocked_loc = self.client.post(
                f"{API}/factors",
                json={
                    "family": "tenant-grid-override",
                    "activity_type": "electricity",
                    "unit": "kWh",
                    "kgco2e_per_unit": "0.50",
                    "region": "BD-NATIONAL",
                    "gwp_basis": "AR6",
                    "method": "location",
                    "factor_kind": "grid_average",
                    "valid_from": "2024-01-01",
                    "source_publisher": "Local",
                    "source_document": "Doc",
                    "source_year": 2024,
                },
                headers=auth("user-a"),
            )
            self.assertEqual(blocked_loc.status_code, 403)

            # Tenant residual_mix blocked
            blocked_res = self.client.post(
                f"{API}/factors",
                json={
                    "family": "tenant-residual-mix",
                    "activity_type": "electricity",
                    "unit": "kWh",
                    "kgco2e_per_unit": "0.65",
                    "region": "BD-NATIONAL",
                    "gwp_basis": "AR6",
                    "method": "market",
                    "factor_kind": "residual_mix",
                    "valid_from": "2024-01-01",
                    "source_publisher": "Local",
                    "source_document": "Doc",
                    "source_year": 2024,
                },
                headers=auth("user-a"),
            )
            self.assertEqual(blocked_res.status_code, 403)

            # Tenant supplier_specific Scope 2 allowed
            ok_sup = self.client.post(
                f"{API}/factors",
                json={
                    "family": "supplier-specific-a",
                    "activity_type": "electricity",
                    "unit": "kWh",
                    "kgco2e_per_unit": "0.10",
                    "region": "BD-NATIONAL",
                    "gwp_basis": "AR6",
                    "method": "market",
                    "factor_kind": "supplier_specific",
                    "valid_from": "2024-01-01",
                    "source_publisher": "IPP Utility",
                    "source_document": "Contract",
                    "source_year": 2024,
                },
                headers=auth("user-a"),
            )
            self.assertEqual(ok_sup.status_code, 201, ok_sup.text)

            # Tenant Scope 1 direct factor allowed
            ok_s1 = self.client.post(
                f"{API}/factors",
                json={
                    "family": "facility-diesel",
                    "activity_type": "diesel",
                    "unit": "L",
                    "kgco2e_per_unit": "2.68",
                    "region": "BD-NATIONAL",
                    "gwp_basis": "AR6",
                    "method": "direct",
                    "valid_from": "2024-01-01",
                    "source_publisher": "Facility Lab",
                    "source_document": "Lab Spec",
                    "source_year": 2024,
                },
                headers=auth("user-a"),
            )
            self.assertEqual(ok_s1.status_code, 201, ok_s1.text)


if __name__ == "__main__":
    unittest.main()
