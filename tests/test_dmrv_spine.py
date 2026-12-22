"""
Phase P2.0 Unit & HTTP Integration Tests — Universal dMRV Spine.
Covers:
  - Project <-> methodology compatibility & cross-tenant isolation
  - Immutable SHA-256 evidence vault + on-disk tamper detection
  - Fail-closed QA BLOCKER gates (cannot waive blockers, blocks lock)
  - Dual-control approval (preparer != approver) + canonical locked_sha256
  - Immutable period restatement cloning (revision N -> N+1)
  - Strictly read-only, SHA-256-hashed, revocable VVB access grants
"""
import hashlib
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
from carbon_monitoring.project_models import DmrvMonitoringPeriod, DmrvVvbAccessGrant
from carbon_monitoring.spine_router import router as spine_router


class TestUniversalDmrvSpine(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.prev_vault = os.environ.get("DMRV_EVIDENCE_DIR")
        os.environ["DMRV_EVIDENCE_DIR"] = os.path.join(self.tmpdir.name, "vault")

        db_path = Path(self.tmpdir.name) / "spine_test.db"
        self.engine = create_engine(f"sqlite:///{db_path.as_posix()}", connect_args={"check_same_thread": False})
        Base.metadata.create_all(bind=self.engine)
        self.SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=self.engine)

        app = FastAPI()
        app.include_router(spine_router)

        def override_get_db():
            db = self.SessionLocal()
            try:
                yield db
            finally:
                db.close()

        app.dependency_overrides[get_db] = override_get_db
        self.client = TestClient(app)
        members = Members(app)

        self.tok_alice = members.token(sub="alice-dev", organization_id="org-alpha", role="org_owner")
        self.tok_bob = members.token(sub="bob-auditor", organization_id="org-alpha", role="auditor")
        self.tok_other_org = members.token(sub="carol-other", organization_id="org-beta", role="org_owner")

    def tearDown(self):
        self.engine.dispose()
        if self.prev_vault is None:
            os.environ.pop("DMRV_EVIDENCE_DIR", None)
        else:
            os.environ["DMRV_EVIDENCE_DIR"] = self.prev_vault
        self.tmpdir.cleanup()

    def _auth(self, token: str):
        return {"Authorization": f"Bearer {token}"}

    def test_01_methodology_profiles_compatibility_and_tenant_isolation(self):
        r_prof = self.client.get("/api/dmrv/v2/methodology-profiles", headers=self._auth(self.tok_alice))
        self.assertEqual(r_prof.status_code, 200)
        codes = {p["methodology_code"] for p in r_prof.json()["profiles"]}
        self.assertEqual(codes, {"VM0047", "VM0033", "VM0044", "PURO_BIOCHAR", "AMS_ID", "ACM0002"})

        # Incompatible pairing rejected (BIOCHAR + VM0047)
        bad = self.client.post(
            "/api/dmrv/v2/projects",
            headers=self._auth(self.tok_alice),
            json={
                "project_code": "BAD-01",
                "project_name": "Invalid Pairing",
                "project_type": "BIOCHAR",
                "methodology_code": "VM0047",
            },
        )
        self.assertEqual(bad.status_code, 422)

        # Valid biochar project created
        ok = self.client.post(
            "/api/dmrv/v2/projects",
            headers=self._auth(self.tok_alice),
            json={
                "project_code": "CHT-BCH-001",
                "project_name": "Boichitra CHT Biochar Pilot",
                "project_type": "BIOCHAR",
                "methodology_code": "VM0044",
                "division_district": "Bandarban, CHT",
            },
        )
        self.assertEqual(ok.status_code, 201, ok.text)
        proj_id = ok.json()["id"]

        # Duplicate project_code in same org blocked
        dup = self.client.post(
            "/api/dmrv/v2/projects",
            headers=self._auth(self.tok_alice),
            json={
                "project_code": "CHT-BCH-001",
                "project_name": "Duplicate",
                "project_type": "BIOCHAR",
                "methodology_code": "VM0044",
            },
        )
        self.assertEqual(dup.status_code, 409)

        # Cross-tenant org-beta cannot see org-alpha project
        cross = self.client.get(f"/api/dmrv/v2/projects/{proj_id}", headers=self._auth(self.tok_other_org))
        self.assertEqual(cross.status_code, 404)

    def test_02_dual_control_qa_blockers_evidence_tamper_and_restatement(self):
        proj = self.client.post(
            "/api/dmrv/v2/projects",
            headers=self._auth(self.tok_alice),
            json={
                "project_code": "SBD-MNG-001",
                "project_name": "Sundarbans Mangrove Pilot",
                "project_type": "MANGROVE",
                "methodology_code": "VM0033",
            },
        ).json()
        pid = proj["id"]

        # Create monitoring period
        per = self.client.post(
            f"/api/dmrv/v2/projects/{pid}/periods",
            headers=self._auth(self.tok_alice),
            json={"start_date": "2026-01-01", "end_date": "2026-12-31"},
        )
        self.assertEqual(per.status_code, 201, per.text)
        period_id = per.json()["id"]

        # Overlapping active period rejected
        overlap = self.client.post(
            f"/api/dmrv/v2/projects/{pid}/periods",
            headers=self._auth(self.tok_alice),
            json={"start_date": "2026-06-01", "end_date": "2027-05-31"},
        )
        self.assertEqual(overlap.status_code, 409)

        # Upload evidence with wrong expected_sha256 rejected
        payload = b"sample_qr,bd,depth_cm,c_pct\nSOC-01,0.72,15,2.35\n"
        bad_hash = self.client.post(
            f"/api/dmrv/v2/periods/{period_id}/evidence/upload",
            headers=self._auth(self.tok_alice),
            data={"artifact_type": "LAB_CERT", "expected_sha256": "0" * 64},
            files={"file": ("soil_lab.csv", payload, "text/csv")},
        )
        self.assertEqual(bad_hash.status_code, 400)

        # Upload evidence cleanly
        expected = hashlib.sha256(payload).hexdigest()
        up = self.client.post(
            f"/api/dmrv/v2/periods/{period_id}/evidence/upload",
            headers=self._auth(self.tok_alice),
            data={"artifact_type": "LAB_CERT", "expected_sha256": expected, "gps_lat": "22.25", "gps_lng": "89.55"},
            files={"file": ("soil_lab.csv", payload, "text/csv")},
        )
        self.assertEqual(up.status_code, 201, up.text)
        art = up.json()
        self.assertEqual(art["sha256"], expected)

        # Verify integrity intact
        ver_ok = self.client.get(f"/api/dmrv/v2/evidence/{art['artifact_id']}/verify", headers=self._auth(self.tok_alice))
        self.assertEqual(ver_ok.status_code, 200)
        self.assertTrue(ver_ok.json()["intact"])

        # Raise a BLOCKER QA finding
        qa = self.client.post(
            f"/api/dmrv/v2/periods/{period_id}/qa-findings",
            headers=self._auth(self.tok_alice),
            json={"rule_code": "MISSING_BLIND_DUP", "severity": "BLOCKER", "message": "5% blind duplicate lab check pending"},
        ).json()

        # Submit period as alice-dev
        sub = self.client.post(
            f"/api/dmrv/v2/periods/{period_id}/submit",
            headers=self._auth(self.tok_alice),
            json={"quantification_payload": {"net_draft_tco2e": 1450.5, "source_refs": [art["artifact_id"]]}},
        )
        self.assertEqual(sub.status_code, 200)
        self.assertEqual(sub.json()["state"], "SUBMITTED_QA")

        # Dual-control check: alice-dev cannot self-approve even as org_owner
        self_app = self.client.post(
            f"/api/dmrv/v2/periods/{period_id}/approve",
            headers=self._auth(self.tok_alice),
            json={"approval_note": "self-approve attempt"},
        )
        self.assertEqual(self_app.status_code, 409)
        self.assertIn("DualControlViolation", self_app.text)

        # Independent reviewer bob-auditor is blocked by OPEN BLOCKER QA finding
        blocked = self.client.post(
            f"/api/dmrv/v2/periods/{period_id}/approve",
            headers=self._auth(self.tok_bob),
            json={"approval_note": "trying with open blocker"},
        )
        self.assertEqual(blocked.status_code, 422)
        self.assertIn("OpenQaBlockers", blocked.text)

        # BLOCKER cannot be waived
        waive = self.client.post(
            f"/api/dmrv/v2/qa-findings/{qa['id']}/resolve",
            headers=self._auth(self.tok_bob),
            json={"resolution_note": "skip", "status": "WAIVED"},
        )
        self.assertEqual(waive.status_code, 422)

        # Resolve BLOCKER properly
        res_qa = self.client.post(
            f"/api/dmrv/v2/qa-findings/{qa['id']}/resolve",
            headers=self._auth(self.tok_bob),
            json={"resolution_note": "BCSIR duplicate #2 verified within 2.1%", "status": "RESOLVED"},
        )
        self.assertEqual(res_qa.status_code, 200)

        # Simulate on-disk file tampering -> approval MUST fail closed!
        rel_path = art["storage_uri"][len("vault://"):]
        disk_file = Path(os.environ["DMRV_EVIDENCE_DIR"]) / rel_path
        disk_file.write_bytes(payload + b"TAMPERED")
        tamper_chk = self.client.get(f"/api/dmrv/v2/evidence/{art['artifact_id']}/verify", headers=self._auth(self.tok_bob))
        self.assertFalse(tamper_chk.json()["intact"])
        tamper_block = self.client.post(
            f"/api/dmrv/v2/periods/{period_id}/approve",
            headers=self._auth(self.tok_bob),
            json={"approval_note": "approve tampered"},
        )
        self.assertEqual(tamper_block.status_code, 422)
        self.assertIn("EvidenceIntegrityFailure", tamper_block.text)

        # Restore genuine bytes -> independent approval succeeds & locks canonical SHA-256
        disk_file.write_bytes(payload)
        approved = self.client.post(
            f"/api/dmrv/v2/periods/{period_id}/approve",
            headers=self._auth(self.tok_bob),
            json={"approval_note": "All QA & SHA-256 evidence verified"},
        )
        self.assertEqual(approved.status_code, 200, approved.text)
        locked_hash = approved.json()["locked_sha256"]
        self.assertEqual(len(locked_hash), 64)
        self.assertEqual(approved.json()["state"], "APPROVED_INTERNAL")

        # Locked period refuses new evidence mutation
        post_lock_ev = self.client.post(
            f"/api/dmrv/v2/periods/{period_id}/evidence/upload",
            headers=self._auth(self.tok_alice),
            data={"artifact_type": "PHOTO"},
            files={"file": ("late.jpg", b"jpegbytes", "image/jpeg")},
        )
        self.assertEqual(post_lock_ev.status_code, 409)

        # Restatement clones immutable locked period into revision 2 (DRAFT)
        rest = self.client.post(
            f"/api/dmrv/v2/periods/{period_id}/restate",
            headers=self._auth(self.tok_bob),
            json={"reason": "VVB requested revised bulk density depth weighting"},
        )
        self.assertEqual(rest.status_code, 201, rest.text)
        r2 = rest.json()
        self.assertEqual(r2["revision_number"], 2)
        self.assertEqual(r2["parent_period_id"], period_id)
        self.assertEqual(r2["state"], "DRAFT")

        # Original period stays RESTATED with its original locked_sha256 preserved
        db = self.SessionLocal()
        try:
            orig_row = db.query(DmrvMonitoringPeriod).filter(DmrvMonitoringPeriod.id == period_id).first()
            self.assertEqual(orig_row.state, "RESTATED")
            self.assertEqual(orig_row.locked_sha256, locked_hash)
        finally:
            db.close()

    def test_03_vvb_read_only_grant_comments_and_revocation(self):
        proj = self.client.post(
            "/api/dmrv/v2/projects",
            headers=self._auth(self.tok_alice),
            json={
                "project_code": "SOL-GRP-001",
                "project_name": "Dhaka RMG Grouped Rooftop Solar",
                "project_type": "GROUPED_SOLAR",
                "methodology_code": "AMS_ID",
            },
        ).json()
        pid = proj["id"]
        per = self.client.post(
            f"/api/dmrv/v2/projects/{pid}/periods",
            headers=self._auth(self.tok_alice),
            json={"start_date": "2026-01-01", "end_date": "2026-06-30"},
        ).json()
        period_id = per["id"]
        self.client.post(
            f"/api/dmrv/v2/periods/{period_id}/evidence/upload",
            headers=self._auth(self.tok_alice),
            data={"artifact_type": "METER_CSV"},
            files={"file": ("inverter_q1.csv", b"ts,mwh\n2026-01-01,12.4\n", "text/csv")},
        )
        self.client.post(f"/api/dmrv/v2/periods/{period_id}/submit", headers=self._auth(self.tok_alice), json={})
        self.client.post(f"/api/dmrv/v2/periods/{period_id}/approve", headers=self._auth(self.tok_bob), json={})
        vvb_open = self.client.post(f"/api/dmrv/v2/periods/{period_id}/open-vvb", headers=self._auth(self.tok_bob))
        self.assertEqual(vvb_open.status_code, 200)
        self.assertEqual(vvb_open.json()["state"], "VVB_IN_REVIEW")

        # Issue time-boxed VVB read-only grant
        grant_resp = self.client.post(
            f"/api/dmrv/v2/projects/{pid}/vvb-grants",
            headers=self._auth(self.tok_bob),
            json={
                "vvb_organization": "TUV NORD Cert GmbH",
                "vvb_reviewer_email": "lead.auditor@tuv-example.org",
                "accreditation_ref": "UNFCCC-DOE-0012",
                "period_id": period_id,
                "expires_hours": 48,
            },
        )
        self.assertEqual(grant_resp.status_code, 201, grant_resp.text)
        raw_vvb_token = grant_resp.json()["access_token"]
        grant_id = grant_resp.json()["grant_id"]

        # Verify raw token is NOT stored in DB (only SHA-256 hash)
        db = self.SessionLocal()
        try:
            g_row = db.query(DmrvVvbAccessGrant).filter(DmrvVvbAccessGrant.id == grant_id).first()
            self.assertNotEqual(g_row.token_sha256, raw_vvb_token)
            self.assertEqual(g_row.token_sha256, hashlib.sha256(raw_vvb_token.encode()).hexdigest())
        finally:
            db.close()

        # VVB fetches read-only audit pack
        pack = self.client.get("/api/dmrv/v2/vvb/audit-pack", headers={"X-VVB-Token": raw_vvb_token})
        self.assertEqual(pack.status_code, 200, pack.text)
        body = pack.json()
        self.assertEqual(body["access_mode"], "VVB_READ_ONLY")
        self.assertIn("NOT ISSUED CREDITS", body["verification_notice"])
        self.assertEqual(len(body["monitoring_periods"]), 1)
        self.assertTrue(body["monitoring_periods"][0]["evidence"][0]["integrity_check"]["intact"])

        # VVB appends immutable CAR comment
        cmt = self.client.post(
            "/api/dmrv/v2/vvb/comments",
            headers={"X-VVB-Token": raw_vvb_token},
            json={
                "period_id": period_id,
                "comment_type": "CAR",
                "finding_ref": "METER-CAL-01",
                "body": "Please attach calibration certificate for Inverter #2.",
            },
        )
        self.assertEqual(cmt.status_code, 201, cmt.text)

        # VVB token CANNOT mutate tenant project or period endpoints
        mut = self.client.post(
            "/api/dmrv/v2/projects",
            headers={"Authorization": f"Bearer {raw_vvb_token}"},
            json={"project_code": "ROGUE", "project_name": "Rogue", "project_type": "ARR", "methodology_code": "VM0047"},
        )
        self.assertEqual(mut.status_code, 401)

        # Revoke VVB grant -> immediate 403 block
        rev = self.client.post(f"/api/dmrv/v2/vvb-grants/{grant_id}/revoke", headers=self._auth(self.tok_bob))
        self.assertEqual(rev.status_code, 200)
        denied = self.client.get("/api/dmrv/v2/vvb/audit-pack", headers={"X-VVB-Token": raw_vvb_token})
        self.assertEqual(denied.status_code, 403)


if __name__ == "__main__":
    unittest.main()
