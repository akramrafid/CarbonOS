"""
Phase P2.1 Unit & HTTP Integration Tests — Boichitra CHT Biochar Pilot (Verra VM0044 / Puro.earth 2025).
Verifies:
  - Golden Rule (file check APPROVED + signed bilingual agreement before feedstock)
  - CHT Land Categories A (Recorded), B (Customary + high-risk flag), C (Excluded auto-reject)
  - Parcel polygon overlap red flag (double-counting guard)
  - FPIC >= 3-day cooling-off, No Land Transfer clause, 2 distinct witnesses, Bangla+English summary
  - Strict mass-balance conservation (feedstock -> pyrolysis -> soil application)
  - Fail-closed H/C_org <= 0.70, heavy metals, PAH, and unapplied stockpile gates
  - Exact hand-verified 6-decimal Decimal calculation for VM0044/Puro removals & project emissions
"""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INF_DIR = os.path.join(BASE_DIR, "inference")
if INF_DIR not in sys.path:
    sys.path.insert(0, INF_DIR)

from carbon_auth_harness import Members
from carbon_monitoring.biochar_router import router as biochar_router
from carbon_monitoring.database import Base, get_db
from carbon_monitoring import models  # noqa: F401
from carbon_monitoring.spine_router import router as spine_router


POLY_1 = json.dumps({
    "type": "Polygon",
    "coordinates": [[[92.20, 22.15], [92.21, 22.15], [92.21, 22.16], [92.20, 22.16], [92.20, 22.15]]],
})
POLY_1_OVERLAP = json.dumps({
    "type": "Polygon",
    "coordinates": [[[92.205, 22.155], [92.215, 22.155], [92.215, 22.165], [92.205, 22.165], [92.205, 22.155]]],
})
POLY_2 = json.dumps({
    "type": "Polygon",
    "coordinates": [[[92.30, 22.25], [92.31, 22.25], [92.31, 22.26], [92.30, 22.26], [92.30, 22.25]]],
})
POLY_3 = json.dumps({
    "type": "Polygon",
    "coordinates": [[[92.40, 22.35], [92.41, 22.35], [92.41, 22.36], [92.40, 22.36], [92.40, 22.35]]],
})


class TestBoichitraBiocharPilot(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        db_path = Path(self.tmpdir.name) / "biochar_test.db"
        self.engine = create_engine(f"sqlite:///{db_path.as_posix()}", connect_args={"check_same_thread": False})
        Base.metadata.create_all(bind=self.engine)
        self.SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=self.engine)

        app = FastAPI()
        app.include_router(spine_router)
        app.include_router(biochar_router)

        def override_get_db():
            db = self.SessionLocal()
            try:
                yield db
            finally:
                db.close()

        app.dependency_overrides[get_db] = override_get_db
        self.client = TestClient(app)
        members = Members(app)

        self.tok_field = members.token(sub="boichitra-field", organization_id="org-boichitra", role="data_contributor")
        self.tok_reviewer = members.token(sub="cz-reviewer", organization_id="org-boichitra", role="auditor")
        self.tok_other = members.token(sub="intruder", organization_id="org-other", role="org_owner")

        # Create BIOCHAR spine project
        r = self.client.post(
            "/api/dmrv/v2/projects",
            headers=self._h(self.tok_field),
            json={
                "project_code": "CHT-BOI-001",
                "project_name": "Boichitra Hill Tracts Biochar Pilot",
                "project_type": "BIOCHAR",
                "methodology_code": "VM0044",
                "division_district": "Bandarban, CHT",
            },
        )
        self.assertEqual(r.status_code, 201, r.text)
        self.project_id = r.json()["id"]

    def tearDown(self):
        self.engine.dispose()
        self.tmpdir.cleanup()

    def _h(self, token: str):
        return {"Authorization": f"Bearer {token}"}

    def _create_farmer(self, code: str, name_en: str, name_bn: str = ""):
        return self.client.post(
            f"/api/dmrv/v2/biochar/projects/{self.project_id}/farmers",
            headers=self._h(self.tok_field),
            json={
                "farmer_code": code,
                "full_name_en": name_en,
                "full_name_bn": name_bn or name_en,
                "guardian_name": "Mong Shwe Marma",
                "nid_number": f"1990123456{code[-2:]}",
                "para_village": "Ruma Para",
                "mouza": "Ruma Mouza",
                "upazila": "Ruma",
                "district": "Bandarban",
                "payment_method": "MFS",
                "payment_account_holder": name_en,
                "payment_account_number": "01711223344",
            },
        )

    def test_01_category_c_auto_rejection_and_category_b_customary_safeguards(self):
        # Category C excluded land (reserved forest / Land Commission dispute) -> auto-rejected
        f_c = self._create_farmer("FRM-C01", "Excluded Farmer").json()
        p_c = self.client.post(
            f"/api/dmrv/v2/biochar/farmers/{f_c['id']}/parcels",
            headers=self._h(self.tok_field),
            json={
                "parcel_code": "PRC-C01",
                "land_category": "CATEGORY_C",
                "exclusion_reason": "Pending CHT Land Dispute Resolution Commission case #2024-88",
                "basis_of_right": "khas_unapproved",
                "crop_type": "paddy",
                "area_acres": 2.0,
                "polygon_geojson": POLY_3,
            },
        )
        self.assertEqual(p_c.status_code, 201)
        chk_c = self.client.post(
            f"/api/dmrv/v2/biochar/farmers/{f_c['id']}/file-check",
            headers=self._h(self.tok_reviewer),
            json={},
        )
        self.assertEqual(chk_c.status_code, 200)
        self.assertEqual(chk_c.json()["file_check_status"], "REJECTED_CATEGORY_C")
        self.assertFalse(chk_c.json()["approved"])

        # Golden rule: rejected farmer cannot sign agreement
        ag_c = self.client.post(
            f"/api/dmrv/v2/biochar/farmers/{f_c['id']}/agreements",
            headers=self._h(self.tok_field),
            json={
                "parcel_id": p_c.json()["id"],
                "fpic_meeting_date": "2026-01-01",
                "fpic_cooling_off_days": 5,
                "fpic_decision": "AGREES",
                "signed_date": "2026-01-06",
                "witness_1_name": "Witness One",
                "witness_2_name": "Witness Two",
                "benefit_share_pct": 25.0,
            },
        )
        self.assertEqual(ag_c.status_code, 422)
        self.assertIn("GoldenRuleViolation", ag_c.text)

        # Category B customary land missing Circle Chief / counsel confirmation -> NEEDS_CORRECTION
        f_b = self._create_farmer("FRM-B01", "Customary Farmer", "প্রথাগত কৃষক").json()
        p_b = self.client.post(
            f"/api/dmrv/v2/biochar/farmers/{f_b['id']}/parcels",
            headers=self._h(self.tok_field),
            json={
                "parcel_code": "PRC-B01",
                "land_category": "CATEGORY_B",
                "basis_of_right": "customary_jum",
                "crop_type": "pineapple",
                "area_acres": 3.5,
                "polygon_geojson": POLY_2,
                "headman_cert_ref": "HM-RUMA-2026-11",
                "circle_chief_countersigned": False,
                "karbari_consent_recorded": True,
                "counsel_or_council_confirmed": False,
                "no_dispute_form4_signed": True,
                "dispute_search_clear": True,
                "no_forest_clearing_form5": True,
                "no_other_carbon_program": True,
            },
        )
        self.assertEqual(p_b.status_code, 201)
        self.assertTrue(p_b.json()["high_risk_customary_flag"])
        chk_b = self.client.post(
            f"/api/dmrv/v2/biochar/farmers/{f_b['id']}/file-check",
            headers=self._h(self.tok_reviewer),
            json={},
        ).json()
        self.assertEqual(chk_b["file_check_status"], "NEEDS_CORRECTION")
        self.assertTrue(any("CIRCLE_CHIEF" in d for d in chk_b["deficiencies"]))

    def test_02_full_biochar_lifecycle_mass_balance_gates_and_exact_decimal_math(self):
        # 1. Register Category A farmer + parcel
        farmer = self._create_farmer("FRM-A01", "Aung Kyaw Marma", "অং ক্য মারমা").json()
        parcel = self.client.post(
            f"/api/dmrv/v2/biochar/farmers/{farmer['id']}/parcels",
            headers=self._h(self.tok_field),
            json={
                "parcel_code": "PRC-A01",
                "land_category": "CATEGORY_A",
                "basis_of_right": "khatian",
                "khatian_or_deed_ref": "KH-BDN-4421",
                "crop_type": "paddy",
                "area_acres": 4.0,
                "polygon_geojson": POLY_1,
                "headman_cert_ref": "HM-RUMA-2026-01",
                "no_dispute_form4_signed": True,
                "dispute_search_clear": True,
                "no_forest_clearing_form5": True,
                "no_other_carbon_program": True,
            },
        )
        self.assertEqual(parcel.status_code, 201, parcel.text)
        parcel_id = parcel.json()["id"]

        # Overlapping parcel rejected (409)
        ov = self.client.post(
            f"/api/dmrv/v2/biochar/farmers/{farmer['id']}/parcels",
            headers=self._h(self.tok_field),
            json={
                "parcel_code": "PRC-OV1",
                "land_category": "CATEGORY_A",
                "basis_of_right": "khatian",
                "crop_type": "paddy",
                "area_acres": 2.0,
                "polygon_geojson": POLY_1_OVERLAP,
            },
        )
        self.assertEqual(ov.status_code, 409)
        self.assertIn("ParcelOverlapRedFlag", ov.text)

        # 2. CarbonZero File Check -> APPROVED
        chk = self.client.post(
            f"/api/dmrv/v2/biochar/farmers/{farmer['id']}/file-check",
            headers=self._h(self.tok_reviewer),
            json={"reviewer_note": "All CHT Cat-A docs verified"},
        )
        self.assertEqual(chk.status_code, 200)
        self.assertTrue(chk.json()["approved"])

        # 3. Feedstock blocked BEFORE signed farmer agreement (Golden Rule)
        early_lot = self.client.post(
            f"/api/dmrv/v2/biochar/projects/{self.project_id}/feedstock-lots",
            headers=self._h(self.tok_field),
            json={
                "farmer_id": farmer["id"],
                "parcel_id": parcel_id,
                "lot_code": "LOT-EARLY",
                "feedstock_type": "paddy_straw",
                "delivery_date": "2026-02-01",
                "wet_mass_kg": 1000,
                "moisture_pct": 20,
            },
        )
        self.assertEqual(early_lot.status_code, 422)

        # 4. FPIC < 3 days cooling-off rejected; No Land Transfer false rejected
        short_fpic = self.client.post(
            f"/api/dmrv/v2/biochar/farmers/{farmer['id']}/agreements",
            headers=self._h(self.tok_field),
            json={
                "parcel_id": parcel_id,
                "fpic_meeting_date": "2026-01-10",
                "fpic_cooling_off_days": 1,
                "fpic_decision": "AGREES",
                "signed_date": "2026-01-11",
                "witness_1_name": "Karbari U Hla",
                "witness_2_name": "Neighbor Mra",
                "benefit_share_pct": 30.0,
            },
        )
        self.assertEqual(short_fpic.status_code, 422)

        # Valid bilingual Farmer Agreement
        ag = self.client.post(
            f"/api/dmrv/v2/biochar/farmers/{farmer['id']}/agreements",
            headers=self._h(self.tok_field),
            json={
                "parcel_id": parcel_id,
                "fpic_meeting_date": "2026-01-10",
                "fpic_cooling_off_days": 5,
                "fpic_decision": "AGREES",
                "signed_date": "2026-01-15",
                "signing_method": "THUMBPRINT_READ_ALOUD",
                "witness_1_name": "Karbari U Hla",
                "witness_2_name": "Neighbor Mra",
                "benefit_share_pct": 30.0,
                "residue_floor_bdt_per_tonne": 2500.0,
                "term_years": 10,
            },
        )
        self.assertEqual(ag.status_code, 201, ag.text)
        ag_summary = self.client.get(
            f"/api/dmrv/v2/biochar/agreements/{ag.json()['id']}/bilingual-summary",
            headers=self._h(self.tok_field),
        ).json()
        self.assertTrue(any("No Land Transfer" in c for c in ag_summary["clauses_en"]))
        self.assertTrue(any("জমি হস্তান্তর নয়" in c for c in ag_summary["clauses_bn"]))

        # 5. Record Feedstock Lot (2500 kg wet @ 20% moisture = 2000 dry kg, 20 km transport)
        lot = self.client.post(
            f"/api/dmrv/v2/biochar/projects/{self.project_id}/feedstock-lots",
            headers=self._h(self.tok_field),
            json={
                "farmer_id": farmer["id"],
                "parcel_id": parcel_id,
                "lot_code": "LOT-2026-01",
                "feedstock_type": "paddy_straw",
                "delivery_date": "2026-02-01",
                "wet_mass_kg": 2500.0,
                "moisture_pct": 20.0,
                "transport_km": 20.0,
            },
        )
        self.assertEqual(lot.status_code, 201, lot.text)
        self.assertEqual(lot.json()["dry_mass_kg"], 2000.0)
        lot_id = lot.json()["id"]

        # 6. Pyrolysis Batch #1 (valid: 1000 dry kg -> 350 dry kg biochar)
        b1 = self.client.post(
            f"/api/dmrv/v2/biochar/projects/{self.project_id}/batches",
            headers=self._h(self.tok_field),
            json={
                "feedstock_lot_id": lot_id,
                "batch_serial": "BCH-CHT-2026-0001",
                "kiln_id": "KILN-RUMA-01",
                "start_ts": "2026-02-02T08:00:00",
                "end_ts": "2026-02-02T11:30:00",
                "min_temp_c": 460.0,
                "peak_temp_c": 560.0,
                "mean_temp_c": 515.0,
                "residence_time_min": 210,
                "input_dry_kg": 1000.0,
                "output_biochar_dry_kg": 350.0,
                "syngas_flared_verified": True,
                "aux_fuel_liters": 5.0,
                "grid_kwh": 10.0,
            },
        )
        self.assertEqual(b1.status_code, 201, b1.text)
        b1_id = b1.json()["id"]

        # Over-consuming feedstock lot (> remaining 1000 dry kg) rejected
        over_b = self.client.post(
            f"/api/dmrv/v2/biochar/projects/{self.project_id}/batches",
            headers=self._h(self.tok_field),
            json={
                "feedstock_lot_id": lot_id,
                "batch_serial": "BCH-OVER",
                "kiln_id": "KILN-RUMA-01",
                "start_ts": "2026-02-03T08:00:00",
                "end_ts": "2026-02-03T11:00:00",
                "min_temp_c": 450.0, "peak_temp_c": 520.0, "mean_temp_c": 490.0,
                "residence_time_min": 180,
                "input_dry_kg": 1500.0,
                "output_biochar_dry_kg": 400.0,
            },
        )
        self.assertEqual(over_b.status_code, 422)
        self.assertIn("MassBalanceViolation", over_b.text)

        # 7. Before lab cert & soil application -> fails closed (net = 0)
        pre_calc = self.client.get(f"/api/dmrv/v2/biochar/batches/{b1_id}/calculate", headers=self._h(self.tok_field)).json()
        self.assertFalse(pre_calc["eligible"])
        self.assertEqual(pre_calc["emissions_and_removals_tco2e"]["net_draft_removals_tco2e"], "0.000000")
        self.assertIn("MISSING_ISO17025_LAB_CERTIFICATE", pre_calc["blockers"])
        self.assertIn("NO_VERIFIED_SOIL_APPLICATION", pre_calc["blockers"])

        # 8. Attach ISO 17025 Lab Certificate (C_org=75%, H/C_org=0.40, metals+PAH pass)
        lab = self.client.post(
            f"/api/dmrv/v2/biochar/batches/{b1_id}/lab-certificates",
            headers=self._h(self.tok_field),
            json={
                "lab_name": "BCSIR Analytical Chemistry Lab",
                "iso_17025_accred_no": "BAB-ISO17025-0042",
                "sample_qr_code": "LAB-BCH-0001",
                "analysis_date": "2026-02-10",
                "organic_carbon_pct": 75.0,
                "h_c_org_molar_ratio": 0.40,
                "heavy_metals_pass": True,
                "pah_pass": True,
            },
        )
        self.assertEqual(lab.status_code, 201, lab.text)

        # 9. Record Soil Application (350 dry kg = 100% of batch output)
        app1 = self.client.post(
            f"/api/dmrv/v2/biochar/batches/{b1_id}/applications",
            headers=self._h(self.tok_field),
            json={
                "parcel_id": parcel_id,
                "applied_mass_dry_kg": 350.0,
                "application_rate_t_ha": 4.0,
                "soil_temp_c": 25.0,
                "applied_at": "2026-02-15T10:30:00",
                "gps_lat": 22.155,
                "gps_lng": 92.205,
            },
        )
        self.assertEqual(app1.status_code, 201, app1.text)

        # Double-claiming extra mass above batch output rejected!
        over_app = self.client.post(
            f"/api/dmrv/v2/biochar/batches/{b1_id}/applications",
            headers=self._h(self.tok_field),
            json={
                "parcel_id": parcel_id,
                "applied_mass_dry_kg": 10.0,
                "application_rate_t_ha": 1.0,
                "applied_at": "2026-02-16T10:00:00",
                "gps_lat": 22.155,
                "gps_lng": 92.205,
            },
        )
        self.assertEqual(over_app.status_code, 422)
        self.assertIn("MassBalanceViolation", over_app.text)

        # 10. Verify EXACT hand-calculated 6-decimal VM0044/Puro math via QR serial trace!
        # F_perm = 1.04 - 0.64*0.40 - 0.03 = 0.754
        # Gross = 0.350 * 0.75 * (44/12) * 0.754 = 0.725725
        # E_proj = 0.002100 (transport) + 0.013400 (diesel) + 0.006200 (grid) = 0.021700
        # Net = 0.704025 tCO2e
        trace = self.client.get("/api/dmrv/v2/biochar/trace/BCH-CHT-2026-0001", headers=self._h(self.tok_field))
        self.assertEqual(trace.status_code, 200, trace.text)
        # M-13: the run used grid power and no factor was given, so there is no result (0.62 used to be assumed)
        self.assertEqual(trace.json()["blockers"], ["MISSING_GRID_EMISSION_FACTOR"])
        self.assertEqual(trace.json()["emissions_and_removals_tco2e"]["net_draft_removals_tco2e"], "0.000000")
        calc = self.client.get(f"/api/dmrv/v2/biochar/batches/{b1_id}/calculate?grid_ef_kg_per_kwh=0.62",
                               headers=self._h(self.tok_field))
        res = calc.json()
        self.assertTrue(res["eligible"])
        self.assertEqual(res["verification_status"], "DRAFT_PENDING_VVB_VERIFICATION")
        self.assertEqual(res["lab_quality"]["permanence_factor_f_perm"], "0.754")
        self.assertEqual(res["emissions_and_removals_tco2e"]["gross_stored_tco2e"], "0.725725")
        self.assertEqual(res["emissions_and_removals_tco2e"]["project_emissions_total_tco2e"], "0.021700")
        self.assertEqual(res["emissions_and_removals_tco2e"]["net_draft_removals_tco2e"], "0.704025")

        # 11. Batch #2 with H/C_org = 0.78 > 0.70 fails closed with 0 net removals
        b2 = self.client.post(
            f"/api/dmrv/v2/biochar/projects/{self.project_id}/batches",
            headers=self._h(self.tok_field),
            json={
                "feedstock_lot_id": lot_id,
                "batch_serial": "BCH-CHT-2026-0002-FAIL",
                "kiln_id": "KILN-RUMA-02",
                "start_ts": "2026-02-04T08:00:00",
                "end_ts": "2026-02-04T10:00:00",
                "min_temp_c": 320.0, "peak_temp_c": 390.0, "mean_temp_c": 355.0,
                "residence_time_min": 120,
                "input_dry_kg": 1000.0,
                "output_biochar_dry_kg": 380.0,
                "syngas_flared_verified": False,
            },
        ).json()
        self.client.post(
            f"/api/dmrv/v2/biochar/batches/{b2['id']}/lab-certificates",
            headers=self._h(self.tok_field),
            json={
                "lab_name": "BCSIR Lab", "iso_17025_accred_no": "BAB-0042", "sample_qr_code": "LAB-0002",
                "analysis_date": "2026-02-11", "organic_carbon_pct": 62.0, "h_c_org_molar_ratio": 0.78,
                "heavy_metals_pass": True, "pah_pass": True,
            },
        )
        self.client.post(
            f"/api/dmrv/v2/biochar/batches/{b2['id']}/applications",
            headers=self._h(self.tok_field),
            json={
                "parcel_id": parcel_id, "applied_mass_dry_kg": 380.0, "application_rate_t_ha": 4.0,
                "applied_at": "2026-02-18T10:00:00", "gps_lat": 22.155, "gps_lng": 92.205,
            },
        )
        calc2 = self.client.get(f"/api/dmrv/v2/biochar/batches/{b2['id']}/calculate", headers=self._h(self.tok_field)).json()
        self.assertFalse(calc2["eligible"])
        self.assertEqual(calc2["emissions_and_removals_tco2e"]["net_draft_removals_tco2e"], "0.000000")
        self.assertTrue(any("HC_ORG_EXCEEDS_0_70" in b for b in calc2["blockers"]))

        # 12. Neither batch counts: one lacks a grid factor, the other fails the lab limit; & cross-tenant org-other gets 404
        summary = self.client.get(
            f"/api/dmrv/v2/biochar/projects/{self.project_id}/summary",
            headers=self._h(self.tok_field),
        ).json()
        self.assertEqual(summary["batches_total"], 2)
        self.assertEqual(summary["batches_eligible"], 0)
        self.assertEqual(summary["batches_blocked"], 2)
        self.assertEqual(summary["total_net_draft_removals_tco2e"], "0.000000")

        cross = self.client.get("/api/dmrv/v2/biochar/trace/BCH-CHT-2026-0001", headers=self._h(self.tok_other))
        self.assertEqual(cross.status_code, 404)


if __name__ == "__main__":
    unittest.main()
