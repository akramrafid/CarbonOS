"""
Phase P2.3 Unit & HTTP Integration Tests — Grouped Factory Solar Digital MRV (UNFCCC AMS-I.D / Tool 07 CM).
Verifies:
  - Tool 07 Combined Margin enforcement (grid_average rejected)
  - Grouped CPA inclusion & Blueprint Sec 4.4 double-counting guards (I-REC, buyer Scope 3, prior consideration, 15 MW cap)
  - All 6 Blueprint Sec 6.1 automated QA/QC checks + duplicate/future timestamp rejection
  - Conservative exclusion of anomalous & excluded-factory generation
  - Exact 6-decimal Decimal ER_y math & SHA-256 Merkle root batch anchoring
"""
import datetime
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
from carbon_monitoring.database import Base, get_db
from carbon_monitoring import models  # noqa: F401
from carbon_monitoring.solar_engine import compute_merkle_root
from carbon_monitoring.solar_router import router as solar_router
from carbon_monitoring.spine_router import router as spine_router


class TestGroupedFactorySolar(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.prev_vault = os.environ.get("DMRV_EVIDENCE_DIR")
        os.environ["DMRV_EVIDENCE_DIR"] = os.path.join(self.tmpdir.name, "vault")

        db_path = Path(self.tmpdir.name) / "solar_test.db"
        self.engine = create_engine(f"sqlite:///{db_path.as_posix()}", connect_args={"check_same_thread": False})
        Base.metadata.create_all(bind=self.engine)
        self.SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=self.engine)

        app = FastAPI()
        app.include_router(spine_router)
        app.include_router(solar_router)

        def override_get_db():
            db = self.SessionLocal()
            try:
                yield db
            finally:
                db.close()

        app.dependency_overrides[get_db] = override_get_db
        self.client = TestClient(app)
        members = Members(app)
        self.tok = members.token(sub="solar-mgr", organization_id="org-rmg-solar", role="org_owner")

        proj = self.client.post(
            "/api/dmrv/v2/projects",
            headers=self._h(),
            json={
                "project_code": "BD-SOL-POA-01",
                "project_name": "Gazipur & Savar RMG Grouped Rooftop Solar PoA",
                "project_type": "GROUPED_SOLAR",
                "methodology_code": "AMS_ID",
            },
        )
        self.assertEqual(proj.status_code, 201, proj.text)
        self.project_id = proj.json()["id"]

        per = self.client.post(
            f"/api/dmrv/v2/projects/{self.project_id}/periods",
            headers=self._h(),
            json={"start_date": "2026-01-01", "end_date": "2026-06-30"},
        )
        self.assertEqual(per.status_code, 201)
        self.period_id = per.json()["id"]

        ev = self.client.post(
            f"/api/dmrv/v2/periods/{self.period_id}/evidence/upload",
            headers=self._h(),
            data={"artifact_type": "MOU_PDF"},
            files={"file": ("board_minutes_prior_consideration.pdf", b"%PDF-1.4 prior consideration proof", "application/pdf")},
        )
        self.assertEqual(ev.status_code, 201)
        self.prior_proof_id = ev.json()["artifact_id"]

    def tearDown(self):
        self.engine.dispose()
        if self.prev_vault is None:
            os.environ.pop("DMRV_EVIDENCE_DIR", None)
        else:
            os.environ["DMRV_EVIDENCE_DIR"] = self.prev_vault
        self.tmpdir.cleanup()

    def _h(self):
        return {"Authorization": f"Bearer {self.tok}"}

    def test_01_tool07_cm_enforcement_inclusion_qa_merkle_and_exact_decimal_math(self):
        # grid_average is strictly rejected for Tool 07 solar crediting
        bad_prog = self.client.post(
            f"/api/dmrv/v2/solar/projects/{self.project_id}/program",
            headers=self._h(),
            json={
                "ef_grid_cm_tco2e_mwh": 0.625,
                "grid_factor_source_ref": "BD-BPDB-Tool07",
                "grid_factor_kind": "grid_average",
            },
        )
        self.assertEqual(bad_prog.status_code, 422)

        # Configure Tool 07 Combined Margin program
        prog = self.client.post(
            f"/api/dmrv/v2/solar/projects/{self.project_id}/program",
            headers=self._h(),
            json={
                "ef_grid_cm_tco2e_mwh": 0.625,
                "ef_grid_om_tco2e_mwh": 0.68,
                "ef_grid_bm_tco2e_mwh": 0.57,
                "grid_factor_source_ref": "DOE-BD-Tool07-CM-2025",
                "max_instance_kwp": 15000.0,
                "earliest_commissioning_date": "2025-01-01",
                "requires_prior_consideration": True,
            },
        )
        self.assertEqual(prog.status_code, 201, prog.text)

        future_cal = (datetime.date.today() + datetime.timedelta(days=365)).isoformat()

        # CPA-01: Compliant RMG Factory (500 kWp -> INCLUDED, initially MEDIUM_RISK)
        cpa1 = self.client.post(
            f"/api/dmrv/v2/solar/projects/{self.project_id}/instances",
            headers=self._h(),
            json={
                "cpa_code": "CPA-GAZ-01",
                "factory_legal_name": "Alpha Knitwear Ltd.",
                "installed_kwp": 500.0,
                "commissioning_date": "2025-06-01",
                "inverter_model": "Huawei SUN2000-100KTL",
                "meter_serial": "MTR-REV-001",
                "calibration_expiry_date": future_cal,
                "prior_consideration_artifact_id": self.prior_proof_id,
                "carbon_rights_assigned": True,
                "no_irec_or_rec_declaration": True,
                "no_buyer_scope3_double_claim": True,
                "no_other_carbon_registry": True,
            },
        )
        self.assertEqual(cpa1.status_code, 201, cpa1.text)
        self.assertEqual(cpa1.json()["inclusion_status"], "INCLUDED")
        self.assertEqual(cpa1.json()["vvb_risk_tier"], "MEDIUM_RISK")
        cpa1_id = cpa1.json()["id"]

        # CPA-02: Missing buyer Scope 3 double-claim letter & I-REC declaration -> EXCLUDED
        cpa2 = self.client.post(
            f"/api/dmrv/v2/solar/projects/{self.project_id}/instances",
            headers=self._h(),
            json={
                "cpa_code": "CPA-SAV-02",
                "factory_legal_name": "Beta Denim Mills",
                "installed_kwp": 800.0,
                "commissioning_date": "2025-06-01",
                "inverter_model": "SMA Sunny Tripower",
                "meter_serial": "MTR-REV-002",
                "calibration_expiry_date": future_cal,
                "prior_consideration_artifact_id": self.prior_proof_id,
                "carbon_rights_assigned": True,
                "no_irec_or_rec_declaration": False,
                "no_buyer_scope3_double_claim": False,
                "no_other_carbon_registry": True,
            },
        )
        self.assertEqual(cpa2.status_code, 201)
        self.assertEqual(cpa2.json()["inclusion_status"], "EXCLUDED")
        self.assertIn("MISSING_NO_BUYER_SCOPE3_DOUBLE_CLAIM_LETTER", cpa2.json()["inclusion_deficiencies"])
        cpa2_id = cpa2.json()["id"]

        # CPA-03: Exceeds AMS-I.D 15 MW cap -> EXCLUDED
        cpa3 = self.client.post(
            f"/api/dmrv/v2/solar/projects/{self.project_id}/instances",
            headers=self._h(),
            json={
                "cpa_code": "CPA-OVER-03",
                "factory_legal_name": "Mega Utility Park",
                "installed_kwp": 16000.0,
                "commissioning_date": "2025-06-01",
                "inverter_model": "Sungrow SG3125",
                "meter_serial": "MTR-REV-003",
                "calibration_expiry_date": future_cal,
                "prior_consideration_artifact_id": self.prior_proof_id,
                "carbon_rights_assigned": True,
                "no_irec_or_rec_declaration": True,
                "no_buyer_scope3_double_claim": True,
                "no_other_carbon_registry": True,
            },
        )
        self.assertEqual(cpa3.json()["inclusion_status"], "EXCLUDED")

        # Ingest mix of clean + 4 anomalous intervals into CPA-01
        ing1 = self.client.post(
            f"/api/dmrv/v2/solar/instances/{cpa1_id}/intervals",
            headers=self._h(),
            json={
                "period_id": self.period_id,
                "records": [
                    # 12:00-13:00 BD (06:00-07:00 UTC) -> OK (0.40 MWh)
                    {"interval_start_utc": "2026-03-01T06:00:00", "interval_end_utc": "2026-03-01T07:00:00", "net_mwh": 0.40, "inverter_mwh": 0.41, "cumulative_meter_kwh": 1000.0},
                    # 13:00-14:00 BD (07:00-08:00 UTC) -> OK (0.35 MWh)
                    {"interval_start_utc": "2026-03-01T07:00:00", "interval_end_utc": "2026-03-01T08:00:00", "net_mwh": 0.35, "inverter_mwh": 0.35, "cumulative_meter_kwh": 1350.0},
                    # 14:00-15:00 BD -> EXCEEDS_NAMEPLATE (0.90 > 0.50*1.05)
                    {"interval_start_utc": "2026-03-01T08:00:00", "interval_end_utc": "2026-03-01T09:00:00", "net_mwh": 0.90, "inverter_mwh": 0.90, "cumulative_meter_kwh": 2250.0},
                    # 15:00-16:00 BD -> METER_ROLLBACK_OR_RESET (900 < 2250)
                    {"interval_start_utc": "2026-03-01T09:00:00", "interval_end_utc": "2026-03-01T10:00:00", "net_mwh": 0.20, "inverter_mwh": 0.20, "cumulative_meter_kwh": 900.0},
                    # 16:00-17:00 BD -> METER_INVERTER_MISMATCH (0.30 vs 0.20 = 33% > 5%)
                    {"interval_start_utc": "2026-03-01T10:00:00", "interval_end_utc": "2026-03-01T11:00:00", "net_mwh": 0.30, "inverter_mwh": 0.20, "cumulative_meter_kwh": 1200.0},
                    # 22:00-23:00 BD (16:00-17:00 UTC) -> NIGHTTIME_GEN
                    {"interval_start_utc": "2026-03-01T16:00:00", "interval_end_utc": "2026-03-01T17:00:00", "net_mwh": 0.15, "inverter_mwh": 0.15, "cumulative_meter_kwh": 1350.0},
                ],
            },
        )
        self.assertEqual(ing1.status_code, 201, ing1.text)
        flags = ing1.json()["qa_flag_counts"]
        self.assertEqual(flags["OK"], 2)
        self.assertEqual(flags["EXCEEDS_NAMEPLATE"], 1)
        self.assertEqual(flags["METER_ROLLBACK_OR_RESET"], 1)
        self.assertEqual(flags["METER_INVERTER_MISMATCH"], 1)
        self.assertEqual(flags["NIGHTTIME_GEN"], 1)
        # QA anomalies escalated CPA-01 to HIGH_RISK VVB sampling tier
        self.assertEqual(ing1.json()["vvb_risk_tier"], "HIGH_RISK")
        self.assertEqual(len(ing1.json()["batch_merkle_root_sha256"]), 64)

        # Duplicate timestamp rejected (409)
        dup = self.client.post(
            f"/api/dmrv/v2/solar/instances/{cpa1_id}/intervals",
            headers=self._h(),
            json={"records": [{"interval_start_utc": "2026-03-01T06:00:00", "interval_end_utc": "2026-03-01T07:00:00", "net_mwh": 0.40}]},
        )
        self.assertEqual(dup.status_code, 409)

        # Future timestamp rejected (422)
        fut = self.client.post(
            f"/api/dmrv/v2/solar/instances/{cpa1_id}/intervals",
            headers=self._h(),
            json={"records": [{"interval_start_utc": "2099-03-01T06:00:00", "interval_end_utc": "2099-03-01T07:00:00", "net_mwh": 0.20}]},
        )
        self.assertEqual(fut.status_code, 422)

        # Clean generation on EXCLUDED CPA-02 MUST NOT count toward credits!
        self.client.post(
            f"/api/dmrv/v2/solar/instances/{cpa2_id}/intervals",
            headers=self._h(),
            json={
                "period_id": self.period_id,
                "records": [{"interval_start_utc": "2026-03-01T06:00:00", "interval_end_utc": "2026-03-01T07:00:00", "net_mwh": 0.50}],
            },
        )

        # Exact Tool 07 Decimal Calculation:
        # Clean MWh = 0.40 + 0.35 = 0.7500 MWh (CPA-02 0.50 MWh + CPA-01 1.55 MWh flagged = 2.0500 excluded)
        # BE = 0.7500 * 0.625 = 0.468750 tCO2e; PE = 0.010000 -> Net ER = 0.458750 tCO2e
        calc = self.client.get(
            f"/api/dmrv/v2/solar/projects/{self.project_id}/calculate?period_id={self.period_id}&project_emissions_tco2e=0.01",
            headers=self._h(),
        )
        self.assertEqual(calc.status_code, 200, calc.text)
        res = calc.json()
        self.assertEqual(res["verification_status"], "DRAFT_PENDING_VVB_VERIFICATION")
        self.assertEqual(res["generation_summary"]["clean_creditable_mwh"], "0.7500")
        self.assertEqual(res["generation_summary"]["excluded_or_flagged_mwh"], "2.0500")
        self.assertEqual(res["emissions_reductions_tco2e"]["baseline_emissions_be_tco2e"], "0.468750")
        self.assertEqual(res["emissions_reductions_tco2e"]["net_draft_er_tco2e"], "0.458750")
        self.assertEqual(res["integrity_anchoring"]["interval_leaf_count"], 7)
        self.assertEqual(len(res["integrity_anchoring"]["merkle_root_sha256"]), 64)
        self.assertEqual(compute_merkle_root([]), None)


if __name__ == "__main__":
    unittest.main()
