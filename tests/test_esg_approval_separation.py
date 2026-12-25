"""
Tests for Hardened Dual-Control Separation (Item 3, Proposal 2 - Option C + refinements):
- Direct self-approval blocked across activities, factors, and period locks.
- Bidirectional and transitive (2-hop) invitation ancestry blocks self-approval loops.
- Canonical verified email collisions (+subaddress and Gmail dot-insensitivity) blocked,
  while non-Gmail corporate dotted addresses are preserved as distinct identities.
- Founder-led organization sibling flow (org_owner invites data_contributor, external_reviewer,
  and sustainability_controller) works without deadlocking.
- Review-only roles cannot author activities or invite members.
- Enterprise ESG_REQUIRE_SSO_PROVISIONING blocks in-app invitations for non-demo orgs only.
"""
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(__file__))
from esg_harness import EVIDENCE, ESGApiTestCase, auth, token  # noqa: E402

API = "/api/esg"


def _bearer(sub: str, org: str = None, email: str = None, verified: bool = True) -> dict:
    extra = {"email": email, "email_verified": verified} if email else {}
    headers = {"Authorization": f"Bearer {token(sub, **extra)}"}
    if org:
        headers["X-Organization-Id"] = org
    return headers


class ApprovalSeparationTest(ESGApiTestCase):
    def setUp(self):
        super().setUp()
        self.add_member(self.org_a, "admin-indep", "esg_admin")
        le_id = self.client.post(f"{API}/legal-entities", json={"name": "Sep Entity", "country": "BD"},
                                 headers=auth("user-a")).json()["id"]
        self.fac = self.client.post(f"{API}/facilities", json={
            "legal_entity_id": le_id, "name": "Plant 1", "country": "BD", "grid_region": "BD-NATIONAL"
        }, headers=auth("user-a")).json()["id"]
        self.period = self.client.post(f"{API}/periods", json={
            "name": "FY2026", "start_date": "2026-01-01", "end_date": "2026-12-31",
            "boundary_method": "operational_control", "gwp_basis": "AR6"
        }, headers=auth("user-a")).json()["id"]
        # Seed approved location grid factor using independent admin-indep
        f_res = self.client.post(f"{API}/factors", json={
            "family": "grid-sep", "activity_type": "electricity", "unit": "kWh", "kgco2e_per_unit": "0.60",
            "region": "BD-NATIONAL", "gwp_basis": "AR6", "method": "location", "factor_kind": "grid_average",
            "valid_from": "2025-01-01", "source_publisher": "TEST", "source_document": "TEST", "source_year": 2025, **EVIDENCE,
        }, headers=auth("user-a"))
        self.assertEqual(f_res.status_code, 201, f_res.text)
        self.assertEqual(self.client.post(f"{API}/factors/{f_res.json()['id']}/approve",
                                          headers=auth("admin-indep")).status_code, 200)

    def _invite_and_accept(self, inviter_sub: str, invitee_sub: str, email: str, role: str):
        inv = self.client.post(
            f"{API}/invitations",
            json={"email": email, "role": role},
            headers=auth(inviter_sub),
        )
        self.assertEqual(inv.status_code, 201, inv.text)
        acc = self.client.post(
            f"{API}/invitations/accept",
            json={"token": inv.json()["token"]},
            headers=_bearer(invitee_sub, email=email, verified=True),
        )
        self.assertEqual(acc.status_code, 200, acc.text)

    def _create_and_submit_activity(self, author_sub: str, start: str, end: str, meter: str = "M1") -> str:
        res = self.client.post(
            f"{API}/activities",
            json={
                "facility_id": self.fac,
                "period_id": self.period,
                "activity_type": "electricity",
                "quantity": "100",
                "unit": "kWh",
                "activity_start": start,
                "activity_end": end,
                "meter_ref": meter,
                "source_type": "manual",
            },
            headers=auth(author_sub),
        )
        self.assertEqual(res.status_code, 200, res.text)
        act_id = res.json()["id"]
        sub_res = self.client.post(f"{API}/activities/{act_id}/submit", headers=auth(author_sub))
        self.assertEqual(sub_res.status_code, 200)
        return act_id

    def test_creator_and_bidirectional_invitation_ancestry_blocked(self):
        self._invite_and_accept("user-a", "invitee-b", "b@corp.test", "esg_admin")
        act_by_a = self._create_and_submit_activity("user-a", "2026-01-01", "2026-01-31", "M-A")
        act_by_b = self._create_and_submit_activity("invitee-b", "2026-02-01", "2026-02-28", "M-B")

        # Direct self-approval blocked
        self.assertEqual(self.client.post(f"{API}/activities/{act_by_a}/approve", headers=auth("user-a")).status_code, 403)
        # Invitee cannot approve inviter's activity
        self.assertEqual(self.client.post(f"{API}/activities/{act_by_a}/approve", headers=auth("invitee-b")).status_code, 403)
        # Inviter cannot approve invitee's activity
        self.assertEqual(self.client.post(f"{API}/activities/{act_by_b}/approve", headers=auth("user-a")).status_code, 403)

        # Invitee cannot approve inviter's factor either
        f_a = self.client.post(f"{API}/factors", json={
            "family": "diesel-a", "activity_type": "diesel", "unit": "L", "kgco2e_per_unit": "2.68",
            "region": "BD-NATIONAL", "gwp_basis": "AR6", "method": "direct",
            "valid_from": "2025-01-01", "source_publisher": "TEST", "source_document": "TEST", "source_year": 2025,
        }, headers=auth("user-a")).json()["id"]
        self.assertEqual(self.client.post(f"{API}/factors/{f_a}/approve", headers=auth("invitee-b")).status_code, 403)

        # Independent admin approves A's activity; B runs calculation; neither A nor B can lock for A's run
        self.assertEqual(self.client.post(f"{API}/activities/{act_by_a}/approve", headers=auth("admin-indep")).status_code, 200)
        self.assertEqual(self.client.post(f"{API}/activities/{act_by_b}/approve", headers=auth("admin-indep")).status_code, 200)
        run = self.client.post(f"{API}/periods/{self.period}/calculate", headers=auth("user-a")).json()
        self.assertEqual(
            self.client.post(f"{API}/periods/{self.period}/lock", json={"calculation_run_id": run["id"]},
                             headers=auth("invitee-b")).status_code,
            403,
        )

    def test_transitive_two_hop_invitation_chain_blocked(self):
        # user-a -> hop1 -> hop2
        self._invite_and_accept("user-a", "hop-1", "hop1@corp.test", "esg_admin")
        self._invite_and_accept("hop-1", "hop-2", "hop2@corp.test", "esg_admin")
        act_id = self._create_and_submit_activity("user-a", "2026-03-01", "2026-03-31", "M-HOP")
        self.assertEqual(self.client.post(f"{API}/activities/{act_id}/approve", headers=auth("hop-2")).status_code, 403)

    def test_shared_canonical_email_blocked_and_non_gmail_dots_preserved(self):
        # Plus-subaddress alias blocked even without invitation lineage
        self.add_member(self.org_a, "alias-author", "data_contributor")
        self.add_member(self.org_a, "alias-reviewer", "external_reviewer")
        act_alias = self._create_and_submit_activity("alias-author", "2026-04-01", "2026-04-30", "M-ALIAS")
        # Direct membership email match via token verified email
        res_plus = self.client.post(
            f"{API}/activities/{act_alias}/approve",
            headers=_bearer("alias-reviewer", email="alice+audit@corp.com", verified=True),
        )
        # First author didn't have verified_email stored yet; store verified_email on membership rows explicitly:
        db = self.Session()
        from esg_rag.models import ESGMembership
        from esg_rag.auth import canonicalize_email
        for sub, em in (
            ("alias-author", "alice@corp.com"),
            ("alias-reviewer", "alice+audit@corp.com"),
        ):
            m = db.query(ESGMembership).filter(ESGMembership.organization_id == self.org_a,
                                               ESGMembership.user_sub == sub).first()
            m.verified_email = em
            m.canonical_email = canonicalize_email(em)
        db.commit()
        db.close()

        self.assertEqual(self.client.post(f"{API}/activities/{act_alias}/approve", headers=auth("alias-reviewer")).status_code, 403)

        # Gmail dot-normalization collision blocked
        self.add_member(self.org_a, "gmail-author", "data_contributor")
        self.add_member(self.org_a, "gmail-reviewer", "external_reviewer")
        db = self.Session()
        for sub, em in (
            ("gmail-author", "a.l.ice@googlemail.com"),
            ("gmail-reviewer", "alice+2@gmail.com"),
        ):
            m = db.query(ESGMembership).filter(ESGMembership.organization_id == self.org_a,
                                               ESGMembership.user_sub == sub).first()
            m.verified_email = em
            m.canonical_email = canonicalize_email(em)
        db.commit()
        db.close()
        act_gmail = self._create_and_submit_activity("gmail-author", "2026-05-01", "2026-05-31", "M-GMAIL")
        self.assertEqual(self.client.post(f"{API}/activities/{act_gmail}/approve", headers=auth("gmail-reviewer")).status_code, 403)

        # Non-Gmail dots stay distinct (j.smith@corp.com != jsmith@corp.com -> allowed)
        self.add_member(self.org_a, "corp-author", "data_contributor")
        self.add_member(self.org_a, "corp-reviewer", "external_reviewer")
        db = self.Session()
        for sub, em in (
            ("corp-author", "j.smith@corp.com"),
            ("corp-reviewer", "jsmith@corp.com"),
        ):
            m = db.query(ESGMembership).filter(ESGMembership.organization_id == self.org_a,
                                               ESGMembership.user_sub == sub).first()
            m.verified_email = em
            m.canonical_email = canonicalize_email(em)
        db.commit()
        db.close()
        act_corp = self._create_and_submit_activity("corp-author", "2026-06-01", "2026-06-30", "M-CORP")
        res_corp = self.client.post(f"{API}/activities/{act_corp}/approve", headers=auth("corp-reviewer"))
        self.assertEqual(res_corp.status_code, 200, res_corp.text)

    def test_founder_org_sibling_workflow_no_deadlock_and_role_boundaries(self):
        # Owner invites sibling data_contributor, external_reviewer, sustainability_controller
        self._invite_and_accept("user-a", "contrib-sib", "contrib@corp.test", "data_contributor")
        self._invite_and_accept("user-a", "ext-rev", "reviewer@corp.test", "external_reviewer")
        self._invite_and_accept("user-a", "ctrl-sib", "controller@corp.test", "sustainability_controller")

        # Review-only roles cannot author activities or send invitations
        for rev_sub in ("ext-rev", "ctrl-sib"):
            self.assertEqual(
                self.client.post(f"{API}/activities", json={
                    "facility_id": self.fac, "period_id": self.period, "activity_type": "electricity",
                    "quantity": "10", "unit": "kWh", "activity_start": "2026-07-01", "activity_end": "2026-07-31",
                }, headers=auth(rev_sub)).status_code,
                403,
            )
            self.assertEqual(
                self.client.post(f"{API}/invitations", json={"email": "x@corp.test", "role": "auditor"},
                                 headers=auth(rev_sub)).status_code,
                403,
            )

        # Sibling workflow: contributor creates & submits; external_reviewer approves; contributor calculates;
        # sustainability_controller locks period (while external_reviewer cannot lock without 'lock' permission)
        act_id = self._create_and_submit_activity("contrib-sib", "2026-07-01", "2026-07-31", "M-SIB")
        appr = self.client.post(f"{API}/activities/{act_id}/approve", headers=auth("ext-rev"))
        self.assertEqual(appr.status_code, 200, appr.text)

        calc = self.client.post(f"{API}/periods/{self.period}/calculate", headers=auth("contrib-sib"))
        self.assertEqual(calc.status_code, 201, calc.text)
        run_id = calc.json()["id"]

        self.assertEqual(
            self.client.post(f"{API}/periods/{self.period}/lock", json={"calculation_run_id": run_id},
                             headers=auth("ext-rev")).status_code,
            403,
        )
        lock_res = self.client.post(
            f"{API}/periods/{self.period}/lock",
            json={"calculation_run_id": run_id},
            headers=auth("ctrl-sib"),
        )
        self.assertEqual(lock_res.status_code, 201, lock_res.text)

    def test_sso_provisioning_flag_blocks_in_app_invitations_for_non_demo(self):
        demo_org = self.client.post("/api/esg/organizations", json={"name": "Demo SSO", "is_demo": True},
                                    headers=auth("demo-owner")).json()["id"]
        with mock.patch.dict(os.environ, {"ESG_REQUIRE_SSO_PROVISIONING": "true"}):
            prod_inv = self.client.post(f"{API}/invitations", json={"email": "u@prod.test", "role": "auditor"},
                                        headers=auth("user-a"))
            self.assertEqual(prod_inv.status_code, 403)
            demo_inv = self.client.post(f"{API}/invitations", json={"email": "u@demo.test", "role": "auditor"},
                                        headers=auth("demo-owner", demo_org))
            self.assertEqual(demo_inv.status_code, 201, demo_inv.text)


if __name__ == "__main__":
    unittest.main()
