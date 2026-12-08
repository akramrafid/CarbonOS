"""Tests for standalone ESG service liveness, readiness, request correlation, and degraded 503."""
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "inference"))
import esg_app  # noqa: E402


class EsgHealthReadinessTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine(
            "sqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        self.IsolatedSession = sessionmaker(bind=self.engine)
        self.client = TestClient(esg_app.app)

    def tearDown(self):
        self.engine.dispose()

    def test_healthz_returns_ok_with_request_id_and_security_headers(self):
        res = self.client.get("/healthz", headers={"X-Request-Id": "req-phase01b-test"})
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["status"], "ok")
        self.assertEqual(res.headers.get("X-Request-Id"), "req-phase01b-test")
        self.assertEqual(res.headers.get("X-Content-Type-Options"), "nosniff")
        self.assertEqual(res.headers.get("X-Frame-Options"), "DENY")

    def test_readyz_checks_real_database_and_storage(self):
        with tempfile.TemporaryDirectory() as tmp_dir, \
             patch.object(esg_app, "SessionLocal", self.IsolatedSession), \
             patch.object(esg_app, "UPLOADS_DIR", Path(tmp_dir)):
            res = self.client.get("/readyz")
        self.assertEqual(res.status_code, 200)
        body = res.json()
        self.assertEqual(body["status"], "ready")
        self.assertEqual(body["checks"]["database"], "ok")
        self.assertEqual(body["checks"]["storage"], "ok")

    def test_readyz_returns_503_when_database_fails_without_leaking_internals(self):
        class BrokenSession:
            def __enter__(self):
                raise RuntimeError("SECRET_DB_PASSWORD_SHOULD_NOT_LEAK")

            def __exit__(self, *args):
                return False

        with tempfile.TemporaryDirectory() as tmp_dir, \
             patch.object(esg_app, "SessionLocal", return_value=BrokenSession()), \
             patch.object(esg_app, "UPLOADS_DIR", Path(tmp_dir)):
            res = self.client.get("/readyz")
        self.assertEqual(res.status_code, 503)
        body = res.json()
        self.assertEqual(body["status"], "unavailable")
        self.assertEqual(body["checks"]["database"], "unavailable")
        self.assertNotIn("SECRET_DB_PASSWORD", res.text)


if __name__ == "__main__":
    unittest.main()
