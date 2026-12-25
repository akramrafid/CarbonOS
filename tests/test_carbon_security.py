"""Sign-in, forged claims, roles, tenant isolation and rate limits on the dMRV routes."""
import os
import unittest
from unittest import mock

from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from carbon_auth_harness import Members
from esg_harness import token as identity_token

from carbon_monitoring import models, project_models  # noqa: F401
from carbon_monitoring.biochar_router import router as biochar_router
from carbon_monitoring.database import Base, get_db
from carbon_monitoring.forestry_router import router as forestry_router
from carbon_monitoring.rate_limiter import SlidingWindowRateLimiter
from carbon_monitoring.solar_router import router as solar_router
from carbon_monitoring.spine_router import router as spine_router

PROJECTS = "/api/dmrv/v2/projects"


class MockRequest:
    def __init__(self, headers=None, client_ip="127.0.0.1"):
        self.headers = headers or {}
        self.client = mock.Mock()
        self.client.host = client_ip
        self.state = mock.Mock()
        self.state.user = None


def bearer(tok, **extra):
    return {"Authorization": f"Bearer {tok}", **extra}


class TestCarbonSecuritySuite(unittest.TestCase):
    def setUp(self):
        engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
        Base.metadata.create_all(engine)
        Session = sessionmaker(bind=engine)

        def override():
            with Session() as db:
                yield db

        self.app = FastAPI()
        for r in (spine_router, biochar_router, forestry_router, solar_router):
            self.app.include_router(r)
        self.app.dependency_overrides[get_db] = override
        self.client = TestClient(self.app)
        self.members = Members(self.app)

    def create_project(self, tok):
        return self.client.post(PROJECTS, headers=bearer(tok), json={
            "project_code": "PLOT-1", "project_name": "Plot", "project_type": "BIOCHAR", "methodology_code": "PURO_BIOCHAR"})

    def test_missing_malformed_expired_and_tampered_tokens_are_401(self):
        good = self.members.token("u", "org-a", "org_owner")
        for header in (None, "Basic abc123", "bearer", "Bearer   ", f"Bearer {good[:-4]}AAAA",
                       f"Bearer {identity_token('u', exp_in=-60)}",
                       f"Bearer {identity_token('u', secret='z' * 40)}",
                       "Bearer demo-owner-token", "Bearer test-operator"):
            with mock.patch.dict(os.environ, {"CARBON_ALLOW_INSECURE_DEMO_TOKENS": "true"}):
                r = self.client.get(PROJECTS, headers={"Authorization": header} if header else {})
            self.assertEqual(r.status_code, 401, (header, r.text))

    def test_forged_claims_do_not_grant_a_tenant_a_role_or_operator_rights(self):
        victim = self.members.token("victim", "org-victim", "org_owner")
        project = self.create_project(victim)
        self.assertEqual(project.status_code, 201, project.text)
        pid = project.json()["id"]

        forged = dict(organization_id="org-victim", tenant_id="org-victim", role="platform_operator",
                      is_platform_operator=True)
        outsider = identity_token("outsider", **forged)  # signed correctly, but a member of nothing
        self.assertEqual(self.client.get(PROJECTS, headers=bearer(outsider)).status_code, 403)
        self.assertEqual(self.client.get(
            PROJECTS, headers=bearer(outsider, **{"X-Organization-Id": "org-victim"})).status_code, 403)

        self.members.token("reader", "org-other", "executive_viewer")
        reader = identity_token("reader", **forged)  # a real read-only member with the same forged claims
        self.assertEqual(self.client.get(PROJECTS, headers=bearer(reader)).status_code, 200)
        self.assertNotIn(pid, self.client.get(PROJECTS, headers=bearer(reader)).text)
        self.assertEqual(self.create_project(reader).status_code, 403)

    def test_every_dmrv_route_refuses_a_caller_without_a_membership(self):
        outsider = bearer(identity_token("outsider", organization_id="org-a", role="org_owner", is_platform_operator=True))
        checked = 0
        for path, methods in self.app.openapi()["paths"].items():
            if "/vvb/" in path or not path.startswith("/api/dmrv"):
                continue  # verifier links use their own revocable token
            url = path.replace("{", "").replace("}", "")
            for method in methods:
                self.assertEqual(self.client.request(method, url).status_code, 401, (method, path))
                self.assertEqual(self.client.request(method, url, headers=outsider).status_code, 403, (method, path))
                checked += 1
        self.assertGreater(checked, 30)

    # -------------------------------------------------------------------------
    # HTTP 429: Sliding Window Rate Limiting Enforcement
    # -------------------------------------------------------------------------

    def test_429_rate_limit_exceeded(self):
        limiter = SlidingWindowRateLimiter(max_requests=3, window_seconds=60, key_prefix="test_rate")
        limiter.reset()

        req = MockRequest(client_ip="192.168.1.50")
        # Requests 1, 2, 3 must succeed
        limiter.check(req)
        limiter.check(req)
        limiter.check(req)

        # Request 4 must exceed limit and raise 429
        with self.assertRaises(HTTPException) as ctx:
            limiter.check(req)
        self.assertEqual(ctx.exception.status_code, 429)
        self.assertIn("Rate limit exceeded", ctx.exception.detail)
        self.assertIn("Retry-After", ctx.exception.headers)

        # Different client IP is tracked in independent bucket
        other_req = MockRequest(client_ip="192.168.1.99")
        # Should succeed without error
        limiter.check(other_req)

        # Resetting restores capacity
        limiter.reset()
        limiter.check(req)


if __name__ == "__main__":
    unittest.main()
