import json

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from .models import CorrespondingAdjustment, MonitoringReportSubmission, PositiveNegativeRule, RegistryProject
from .positive_negative_list import check_eligibility

User = get_user_model()
BASE = "/api/registry-bridge"


def square(west, south):
    e, n = west + 0.1, south + 0.1
    return json.dumps({"type": "Polygon", "coordinates": [[[west, south], [e, south], [e, n], [west, n], [west, south]]]})


class RegistryBridgeTests(TestCase):
    def setUp(self):
        self.user_a = User.objects.create_user(username="a", password="pw")
        self.user_b = User.objects.create_user(username="b", password="pw")
        self.staff = User.objects.create_user(username="s", password="pw", is_staff=True)
        self.a, self.b, self.s = (self._client(u) for u in (self.user_a, self.user_b, self.staff))
        self.body = {
            "project_name": "Block A", "sector": "Forestry", "sectoral_scope": "14", "mitigation_type": "Afforestation",
            "company_tax_id": "TIN-1", "ndc_commitment_type": "conditional", "carbon_standard": "Verra",
            "polygon_geojson": square(89.5, 22.2),
        }
        r = self.a.post(f"{BASE}/projects/", self.body, format="json")
        self.assertEqual(r.status_code, 201, r.data)
        self.pid = r.data["id"]

    def _client(self, user):
        c = APIClient()
        c.force_authenticate(user=user)
        return c

    def test_no_rule_ships_with_the_product_so_nothing_is_eligible_by_default(self):
        self.assertEqual(PositiveNegativeRule.objects.count(), 0)
        self.assertEqual(check_eligibility("Forestry", "Afforestation", "conditional"), "pending_review")
        self.assertEqual(PositiveNegativeRule.objects.count(), 0)
        self.assertEqual(RegistryProject.objects.get().eligibility_status, "pending_review")

    def test_administrator_rules_apply_and_the_result_is_not_called_official(self):
        PositiveNegativeRule.objects.create(sector="Forestry", mitigation_type="*", ndc_commitment_type="any", status="negative_list")
        r = self.a.post(f"{BASE}/projects/{self.pid}/check-eligibility/")
        self.assertEqual(r.data["current_eligibility"], "negative_list")
        self.assertIn("Not a decision by any government body", r.data["basis"])
        self.assertEqual(self.a.get(f"{BASE}/rules/").status_code, 403)

    def test_every_registry_output_is_withdrawn(self):
        """C-05: these built registry, JCM, BTR and AEF files from assumed values, or marked an LoA as active."""
        p = f"{BASE}/projects/{self.pid}"
        calls = [("get", f"{BASE}/btr-summary/"), ("get", f"{BASE}/aef-export/"), ("get", f"{p}/jcm-export/"),
                 ("get", f"{p}/btr-export/"), ("post", f"{p}/submit-monitoring-report/"), ("post", f"{p}/record-loa/"),
                 ("post", f"{p}/revoke-loa/"), ("post", f"{p}/cad-trust-sync/")]
        for method, url in calls:
            r = getattr(self.a, method)(url)
            self.assertEqual(r.status_code, 410, url)
            self.assertEqual(r.data["status"], "BLOCKED")
            self.assertEqual(getattr(APIClient(), method)(url).status_code, 403, url)
            if p in url:
                self.assertEqual(getattr(self.b, method)(url).status_code, 404, url)
        self.assertEqual(MonitoringReportSubmission.objects.count(), 0)
        self.assertEqual(RegistryProject.objects.get().article62_loa_status, "PENDING")

    def test_adjustments_are_history_only(self):
        sub = MonitoringReportSubmission.objects.create(registry_project_id=self.pid, carbon_result_ids=[], payload_sent={},
                                                        provenance_chain_hash_at_submission="0" * 64)
        adj = CorrespondingAdjustment.objects.create(monitoring_report_submission=sub, vintage_year=2026)
        self.assertEqual(self.a.get(f"{BASE}/adjustments/").json()[0]["id"], str(adj.id))
        self.assertEqual(self.b.get(f"{BASE}/adjustments/").json(), [])
        self.assertEqual(self.b.get(f"{BASE}/submissions/{sub.id}/").status_code, 404)
        self.assertEqual(self.a.post(f"{BASE}/adjustments/", {}).status_code, 405)
        self.assertEqual(self.a.delete(f"{BASE}/adjustments/{adj.id}/").status_code, 405)
        self.assertEqual(self.a.post(f"{BASE}/adjustments/{adj.id}/confirm/", {"confirmation_id": "X"}).status_code, 404)

    def test_projects_are_private_to_their_owner(self):
        url = f"{BASE}/projects/{self.pid}/"
        self.assertEqual(APIClient().get(url).status_code, 403)
        for r in (self.b.get(url), self.b.patch(url, {"project_name": "x"}), self.b.delete(url)):
            self.assertEqual(r.status_code, 404)
        self.assertEqual(self.b.get(f"{BASE}/projects/").json(), [])
        self.assertEqual(self.s.get(url).status_code, 200)
        r = self.a.patch(url, {"organization_id": f"user-{self.user_b.pk}", "eligibility_status": "positive_list"})
        self.assertEqual((r.data["organization_id"], r.data["eligibility_status"]), (f"user-{self.user_a.pk}", "pending_review"))

    def test_overlap_is_refused_within_the_own_organization_and_says_nothing_about_others(self):
        # P10, A5: an answer about the land of others would tell where they work.
        copy = {**self.body, "project_name": "Copy", "polygon_geojson": square(89.55, 22.25)}
        self.assertEqual(self.a.post(f"{BASE}/projects/", copy, format="json").status_code, 400)
        r = self.b.post(f"{BASE}/projects/", copy, format="json")
        self.assertEqual(r.status_code, 201)
        self.assertNotIn("Block A", json.dumps(r.data, default=str))
        ok = self.b.post(f"{BASE}/projects/", {**self.body, "polygon_geojson": square(91.0, 24.0)}, format="json")
        self.assertEqual(ok.status_code, 201)
        moved = self.b.patch(f"{BASE}/projects/{ok.data['id']}/", {"polygon_geojson": square(89.55, 22.25)})
        self.assertEqual(moved.status_code, 400)
        self.assertEqual(self.b.post(f"{BASE}/projects/", {**self.body, "polygon_geojson": "{bad"}, format="json").status_code, 400)
