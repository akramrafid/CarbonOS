from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient
from rest_framework import status
from unittest.mock import patch, MagicMock
from io import BytesIO
from django.core.files.uploadedfile import SimpleUploadedFile
from .models import CarbonTelemetry, Diagnosis

class FarmersAITests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = get_user_model().objects.create_user(
            username="farmer_test",
            password="TestPassword123!",
        )
        self.client.force_authenticate(user=self.user)
        self.client.credentials(HTTP_AUTHORIZATION="Bearer test-farmer-inference-token")
        Diagnosis.objects.all().delete()

    def test_unauthenticated_diagnose_rejected(self):
        anon_client = APIClient()
        resp = anon_client.post('/api/farmers-ai/diagnose/', {})
        self.assertIn(resp.status_code, (status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN))

    def test_diagnose_missing_parameters_returns_400(self):
        resp = self.client.post('/api/farmers-ai/diagnose/', {})
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('error', resp.json())

    @patch('requests.post')
    def test_scenario_e_model_unavailable_safeguard(self, mock_post):
        """
        Master Prompt Phase 11.2 & Regression Scenario E:
        The local crop classifier has no trained weights and cloud is unreachable.
        Expected: Model unavailable status, confidence 0.0, needs_agronomist_review=True,
        and no random disease diagnosis or fake treatment displayed.
        """
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "status": "MODEL_UNAVAILABLE",
            "error": "Trained crop diagnosis model checkpoint unavailable and cloud inference unreachable.",
            "species": "rice",
            "disease": "Diagnosis Unavailable",
            "confidence": 0.0,
            "severity": "unknown",
            "needs_agronomist_review": True,
            "message_bn": "বর্তমানে স্বয়ংক্রিয় রোগ নির্ণয় মডেল অনুপলব্ধ। অনুগ্রহ করে অভিজ্ঞ কৃষি কর্মকর্তার সাথে যোগাযোগ করুন।",
            "heatmap_url": None,
            "data_origin": "model_unavailable"
        }
        mock_post.return_value = mock_response

        dummy_img = SimpleUploadedFile("leaf.jpg", b"fake_image_bytes", content_type="image/jpeg")
        resp = self.client.post('/api/farmers-ai/diagnose/', {
            'image': dummy_img,
            'species': 'rice',
            'field_id': 'field_sylhet_01'
        }, format='multipart')

        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        data = resp.json()
        self.assertEqual(data.get("status"), "MODEL_UNAVAILABLE")
        self.assertEqual(data.get("disease"), "Diagnosis Unavailable")
        self.assertEqual(data.get("confidence"), 0.0)
        self.assertTrue(data.get("needs_agronomist_review"))
        self.assertIn("অনুপলব্ধ", data["treatment_plan"]["text_bn"])

        # Verify DB record
        diag = Diagnosis.objects.first()
        self.assertIsNotNone(diag)
        self.assertEqual(diag.disease, "Diagnosis Unavailable")
        self.assertEqual(diag.confidence, 0.0)
        self.assertTrue(diag.needs_agronomist_review)

    @patch('requests.post')
    def test_diagnose_success_contract(self, mock_post):
        """Verify successful diagnosis contract payload."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "species": "rice",
            "disease": "blast",
            "confidence": 92.5,
            "severity": "severe",
            "needs_agronomist_review": False,
            "heatmap_url": "data:image/jpeg;base64,dummy_cam"
        }
        mock_post.return_value = mock_response

        dummy_img = SimpleUploadedFile("leaf.jpg", b"fake_image_bytes", content_type="image/jpeg")
        resp = self.client.post('/api/farmers-ai/diagnose/', {
            'image': dummy_img,
            'species': 'rice',
            'field_id': 'field_rangpur_02'
        }, format='multipart')

        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        data = resp.json()
        self.assertEqual(data["disease"], "blast")
        self.assertAlmostEqual(data["confidence"], 92.5)
        self.assertEqual(data["severity"], "severe")
        self.assertTrue(data["needs_agronomist_review"])
        self.assertIn("চিকিৎসার পরামর্শ দেওয়া হয় না", data["treatment_plan"]["text_bn"])
        self.assertIsNone(data["weather_risk"]["index"])
        self.assertEqual(Diagnosis.objects.get().owner, self.user)
        self.assertIn("treatment_plan", data)
        self.assertIn("weather_risk", data)

    def test_get_journal_filtering(self):
        """Verify journal endpoint returns history filtered by field_id."""
        Diagnosis.objects.create(owner=self.user, species="rice", disease="blast", confidence=90.0, field_id="f1")
        Diagnosis.objects.create(owner=self.user, species="rice", disease="healthy", confidence=98.0, field_id="f1")
        Diagnosis.objects.create(owner=self.user, species="potato", disease="late_blight", confidence=88.0, field_id="f2")

        resp = self.client.get('/api/farmers-ai/journal/?field_id=f1')
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        data = resp.json()
        entries = data.get("entries", [])
        self.assertEqual(len(entries), 2)
        for e in entries:
            self.assertEqual(e["species"], "rice")

    def test_farmers_cannot_see_each_others_records(self):
        """C-08: any signed-in user could list every farmer's diagnoses."""
        other = get_user_model().objects.create_user(username="other_farmer", password="TestPassword123!")
        staff = get_user_model().objects.create_user(username="staff", password="TestPassword123!", is_staff=True)
        mine = Diagnosis.objects.create(owner=self.user, species="mango", disease="anthracnose", confidence=0.9, field_id="f1", region="A")
        theirs = Diagnosis.objects.create(owner=other, species="mango", disease="die_back", confidence=0.9, field_id="f1", region="B")
        legacy = Diagnosis.objects.create(species="mango", disease="healthy", confidence=0.9, field_id="f1", region="C")
        CarbonTelemetry.objects.create(owner=other, temperature=30, humidity=70, air_quality=40, co2=410)

        def ids(user):
            self.client.force_authenticate(user=user)
            return {e["diagnosis_id"] for e in self.client.get("/api/farmers-ai/journal/?field_id=f1").json()["entries"]}

        self.assertEqual(ids(self.user), {str(mine.id)})
        self.assertEqual(ids(other), {str(theirs.id)})
        self.assertEqual(ids(staff), {str(mine.id), str(theirs.id), str(legacy.id)})

        self.client.force_authenticate(user=self.user)
        trends = self.client.get("/api/farmers-ai/mrv/carbon-health-trends/").json()
        self.assertEqual([t["region"] for t in trends], ["A"])
        self.assertEqual(self.client.get("/api/farmers-ai/mrv/telemetry/history/").json(), [])
        for path in ("journal/", "mrv/carbon-health-trends/", "mrv/telemetry/history/"):
            self.assertEqual(APIClient().get(f"/api/farmers-ai/{path}").status_code, 403, path)
        review = self.client.post(f"/api/farmers-ai/agronomist-review/{theirs.id}/", {"verified_disease": "x"})
        self.assertEqual(review.status_code, 403)

    def test_reviewer_identity_comes_from_the_session(self):
        staff = get_user_model().objects.create_user(username="reviewer", password="TestPassword123!", is_staff=True)
        d = Diagnosis.objects.create(owner=self.user, species="rice", disease="blast", confidence=0.9)
        self.client.force_authenticate(user=staff)
        r = self.client.post(f"/api/farmers-ai/agronomist-review/{d.id}/", {"verified_disease": "blast", "agronomist_id": "someone-else"})
        self.assertEqual(r.status_code, 200)
        d.refresh_from_db()
        self.assertEqual(d.agronomist_review.agronomist_id, "reviewer")

    @patch('requests.get', side_effect=ConnectionError("https://api.example/?appid=SECRET"))
    def test_weather_is_unavailable_rather_than_invented(self, _get):
        self.assertEqual(self.client.get("/api/farmers-ai/weather/current/?location=Dhaka").status_code, 503)
        self.assertEqual(self.client.get("/api/farmers-ai/weather/current/?location=Atlantis").status_code, 400)
