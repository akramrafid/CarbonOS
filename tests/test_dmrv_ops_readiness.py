"""
Phase P4 Operational Readiness Tests (WP4.2):
- Durable SQLite WAL worker queue (atomic lease claim, retry backoff, dead-letter, completion)
- PostgreSQL FOR UPDATE SKIP LOCKED backend fail-closed guard
- Pluggable Evidence Vault storage (LocalVaultStorageBackend + S3CompatibleStorageBackend WORM Object Lock + SHA-256 tamper alert)
- GET /api/dmrv/v2/system/readiness operational probe
"""
import io
import os
import shutil
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "inference"))

from fastapi import FastAPI
from fastapi.testclient import TestClient

from carbon_monitoring.auth import mint_carbon_token
from carbon_monitoring.evidence_vault import (
    LocalVaultStorageBackend,
    S3CompatibleStorageBackend,
    sha256_bytes,
    store_evidence_bytes,
    verify_artifact_integrity,
)
from carbon_monitoring.job_queue import (
    PostgresSkipLockedQueueBackend,
    SqliteWalQueueBackend,
    queue_health_snapshot,
)
from carbon_monitoring.spine_router import router as spine_router


class _MockS3Client:
    def __init__(self):
        self.objects = {}
        self.last_put_kwargs = None

    def put_object(self, **kwargs):
        self.last_put_kwargs = kwargs
        self.objects[(kwargs["Bucket"], kwargs["Key"])] = bytes(kwargs["Body"])
        return {"ETag": '"mock-etag"'}

    def get_object(self, Bucket, Key):
        if (Bucket, Key) not in self.objects:
            raise KeyError("NoSuchKey")
        return {"Body": io.BytesIO(self.objects[(Bucket, Key)])}


class TestDmrvOpsReadiness(unittest.TestCase):
    def setUp(self):
        self.tmp_dir = Path(tempfile.mkdtemp(prefix="dmrv-ops-"))

    def tearDown(self):
        shutil.rmtree(self.tmp_dir, ignore_errors=True)

    def test_sqlite_wal_queue_atomic_claim_retry_and_dead_letter(self):
        db_file = self.tmp_dir / "queue.db"
        q = SqliteWalQueueBackend(db_path=db_file)

        # Confirm WAL journal mode is active
        with sqlite3.connect(str(db_file)) as conn:
            mode = conn.execute("PRAGMA journal_mode;").fetchone()[0]
            self.assertEqual(mode.lower(), "wal")

        enq = q.enqueue("satellite_analysis", "job-101", {"area_ha": 42.5}, max_attempts=2)
        self.assertEqual(enq["status"], "PENDING")

        # Worker 1 claims task; Worker 2 immediately sees None (atomic exclusion)
        claimed = q.claim_next("worker-1")
        self.assertIsNotNone(claimed)
        self.assertEqual(claimed["job_id"], "job-101")
        self.assertEqual(claimed["attempts"], 1)
        self.assertIsNone(q.claim_next("worker-2"))

        # Retryable failure with 0s backoff returns task to PENDING
        s1 = q.fail(claimed["id"], "Transient STAC 503", retryable=True, backoff_seconds=0)
        self.assertEqual(s1, "PENDING")

        # Second attempt fails -> hits max_attempts=2 -> DEAD_LETTER
        claimed2 = q.claim_next("worker-2")
        self.assertIsNotNone(claimed2)
        self.assertEqual(claimed2["attempts"], 2)
        s2 = q.fail(claimed2["id"], "Persistent STAC error", retryable=True, backoff_seconds=0)
        self.assertEqual(s2, "DEAD_LETTER")

        # Separate task completes cleanly
        enq2 = q.enqueue("solar_merkle", "job-202", {"batch": 1})
        c3 = q.claim_next("worker-1")
        self.assertEqual(c3["id"], enq2["id"])
        self.assertTrue(q.complete(c3["id"], {"root": "abc"}))
        self.assertFalse(q.complete(c3["id"], {"root": "abc"}))

        st = q.stats()
        self.assertEqual(st["completed"], 1)
        self.assertEqual(st["dead_letter"], 1)
        self.assertEqual(st["pending"], 0)
        self.assertEqual(st["running"], 0)

    def test_postgres_skip_locked_backend_guard_and_sql(self):
        with self.assertRaises(RuntimeError):
            PostgresSkipLockedQueueBackend(database_url="sqlite:///local.db")
        pg = PostgresSkipLockedQueueBackend(database_url="postgresql://user:pass@localhost:5432/carbonos")
        self.assertEqual(pg.backend_name, "postgres_skip_locked")
        self.assertIn("FOR UPDATE SKIP LOCKED", pg.CLAIM_SQL)

    def test_local_and_s3_worm_evidence_vault_integrity_and_tamper_detection(self):
        # 1. Local vault write-once + tamper detection
        local_backend = LocalVaultStorageBackend(root=self.tmp_dir / "vault")
        raw_bytes = b"CHT biochar lab certificate H/C_org=0.48"
        uri, digest, size = store_evidence_bytes(
            "org-cht", "proj-biochar", "lab_cert.pdf", raw_bytes, backend=local_backend
        )
        self.assertTrue(uri.startswith("vault://org-cht/proj-biochar/"))
        self.assertEqual(digest, sha256_bytes(raw_bytes))
        self.assertEqual(size, len(raw_bytes))

        ok_check = verify_artifact_integrity(uri, digest, backend=local_backend)
        self.assertTrue(ok_check["intact"])
        self.assertEqual(ok_check["mode"], "vault_sha256_verified")

        # Tamper with on-disk bytes -> verify detects mismatch
        rel = uri[len("vault://"):]
        (self.tmp_dir / "vault" / rel).write_bytes(b"TAMPERED LAB CERT")
        bad_check = verify_artifact_integrity(uri, digest, backend=local_backend)
        self.assertFalse(bad_check["intact"])
        self.assertIn("TAMPER ALERT", bad_check["detail"])

        # 2. S3/R2 backend with WORM Object Lock + SHA-256 verification + tamper detection
        mock_s3 = _MockS3Client()
        s3_backend = S3CompatibleStorageBackend(
            bucket="carbonos-evidence-worm",
            prefix="prod",
            object_lock_mode="COMPLIANCE",
            object_lock_days=3650,
            s3_client=mock_s3,
        )
        s3_uri, s3_digest, _ = store_evidence_bytes(
            "org-cht", "proj-biochar", "mou_signed.pdf", b"Signed CHT Farmer MOU bytes", backend=s3_backend
        )
        self.assertTrue(s3_uri.startswith("s3://carbonos-evidence-worm/prod/org-cht/proj-biochar/"))
        self.assertEqual(mock_s3.last_put_kwargs["ObjectLockMode"], "COMPLIANCE")
        self.assertIn("ObjectLockRetainUntilDate", mock_s3.last_put_kwargs)
        self.assertEqual(mock_s3.last_put_kwargs["Metadata"]["sha256"], s3_digest)

        s3_ok = verify_artifact_integrity(s3_uri, s3_digest, backend=s3_backend)
        self.assertTrue(s3_ok["intact"])
        self.assertEqual(s3_ok["mode"], "s3_sha256_verified")

        # Mutate object inside S3 -> verify catches tampering
        key = s3_uri[len("s3://carbonos-evidence-worm/"):]
        mock_s3.objects[("carbonos-evidence-worm", key)] = b"CORRUPTED S3 OBJECT"
        s3_bad = verify_artifact_integrity(s3_uri, s3_digest, backend=s3_backend)
        self.assertFalse(s3_bad["intact"])
        self.assertIn("TAMPER ALERT", s3_bad["detail"])

    def test_system_readiness_endpoint(self):
        app = FastAPI()
        app.include_router(spine_router)
        client = TestClient(app)
        with mock.patch.dict(os.environ, {
            "CARBON_AUTH_JWT_SECRET": "x" * 40,
            "DMRV_EVIDENCE_DIR": str(self.tmp_dir / "vault_api"),
            "DMRV_QUEUE_DB_PATH": str(self.tmp_dir / "queue_api.db"),
            "DMRV_STORAGE_BACKEND": "local",
            "DMRV_QUEUE_BACKEND": "sqlite_wal",
        }):
            token = mint_carbon_token(sub="ops-checker", organization_id="org-ops", role="esg_admin")
            res = client.get("/api/dmrv/v2/system/readiness", headers={"Authorization": f"Bearer {token}"})
            self.assertEqual(res.status_code, 200, res.text)
            body = res.json()
            self.assertEqual(body["status"], "READY")
            self.assertEqual(body["queue"]["backend"], "sqlite_wal")
            self.assertEqual(body["evidence_vault"]["backend"], "local_vault")


if __name__ == "__main__":
    unittest.main()
