from datetime import timedelta
from zoneinfo import ZoneInfo

from django.utils import timezone
from django.contrib.auth import get_user_model
from django.test import Client, TestCase
from rest_framework.test import APIClient
from rest_framework import status
from unittest.mock import patch, MagicMock
from io import BytesIO
from django.core.files.uploadedfile import SimpleUploadedFile
from .models import CarbonTelemetry, Diagnosis, RejectedTelemetry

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

    SAVE, HISTORY = "/api/farmers-ai/mrv/telemetry/save/", "/api/farmers-ai/mrv/telemetry/history/"

    def reading(self, **change):
        units = {"temperature": "°C", "humidity": "%", "air_quality": "AQI", "co2": "ppm"}
        return {"temperature": 31.5, "humidity": 70, "air_quality": 40, "co2": 420, "units": units, "measured_at": timezone.now().isoformat(), **change}

    def save(self, **change):
        return self.client.post(self.SAVE, self.reading(**change), format="json")

    def test_impossible_readings_are_refused_with_a_reason_and_kept_as_evidence(self):
        """P09-R00-A. Before: 9,999 °C, -50 % and infinity were stored, NaN ended in 500."""
        now = timezone.now()
        cases = [({"temperature": 9999}, "temperature", "OUT_OF_RANGE"), ({"humidity": -50}, "humidity", "OUT_OF_RANGE"), ({"co2": 1}, "co2", "OUT_OF_RANGE"),
                 ({"temperature": "inf"}, "temperature", "NOT_FINITE"), ({"temperature": "nan"}, "temperature", "NOT_FINITE"), ({"co2": "-inf"}, "co2", "NOT_FINITE"),
                 ({"temperature": 10 ** 400}, "temperature", "NOT_A_NUMBER"), ({"co2": 420.5}, "co2", "NOT_A_WHOLE_NUMBER"), ({"humidity": None}, "humidity", "MISSING"),
                 ({"humidity": True}, "humidity", "MISSING"), ({"humidity": [1]}, "humidity", "NOT_A_NUMBER"),
                 ({"units": None}, "temperature", "UNIT_MISSING_OR_WRONG"), ({"units": {"temperature": "°F"}}, "temperature", "UNIT_MISSING_OR_WRONG"),
                 ({"measured_at": None}, "measured_at", "MISSING_OR_NOT_A_TIME"), ({"measured_at": "2026-02-30T10:00:00Z"}, "measured_at", "MISSING_OR_NOT_A_TIME"),
                 ({"measured_at": "0001-01-01T00:00:00+06:00"}, "measured_at", "TOO_OLD"), ({"measured_at": "9999-12-31T23:59:59-06:00"}, "measured_at", "IN_THE_FUTURE"),
                 ({"measured_at": now.replace(tzinfo=None).isoformat()}, "measured_at", "TIME_WITHOUT_ZONE"),
                 ({"measured_at": (now + timedelta(hours=1)).isoformat()}, "measured_at", "IN_THE_FUTURE"),
                 ({"measured_at": (now - timedelta(days=31)).isoformat()}, "measured_at", "TOO_OLD")]
        for change, field, reason in cases:
            r = self.save(**change)
            self.assertEqual((r.status_code, r.json()["reasons"].get(field)), (400, reason), change)
        self.assertEqual((CarbonTelemetry.objects.count(), RejectedTelemetry.objects.count()), (0, len(cases)))
        self.assertIn("9999", RejectedTelemetry.objects.order_by("received_at").first().received)
        self.assertEqual(self.client.post(self.SAVE, [1, 2], format="json").status_code, 400)
        self.assertEqual(self.client.post(self.SAVE, self.reading(note="a\x00b", co2=1), format="json").status_code, 400)
        self.assertEqual(self.client.get(self.HISTORY).json(), [])

    def test_a_reading_keeps_its_own_time_in_utc(self):
        moment = (timezone.now() - timedelta(hours=2)).replace(microsecond=0)
        r = self.save(measured_at=moment.astimezone(ZoneInfo("Asia/Dhaka")).isoformat())
        self.assertEqual((r.status_code, r.json()["measured_at"]), (201, moment.isoformat()))
        row = self.client.get(self.HISTORY).json()[0]
        self.assertEqual((row["measured_at"], row["temperature"]), (moment.isoformat(), 31.5))

    def test_an_old_impossible_row_no_longer_breaks_a_history(self):
        staff = get_user_model().objects.create_user(username="staff_t", password="TestPassword123!", is_staff=True)
        other = get_user_model().objects.create_user(username="other_t", password="TestPassword123!")
        CarbonTelemetry.objects.create(owner=self.user, temperature=30, humidity=70, air_quality=40, co2=410)
        CarbonTelemetry.objects.create(owner=self.user, temperature=float("inf"), humidity=70, air_quality=40, co2=410)
        CarbonTelemetry.objects.create(owner=other, temperature=31, humidity=-50, air_quality=40, co2=410)
        CarbonTelemetry.objects.create(owner=None, temperature=9999, humidity=70, air_quality=40, co2=410)
        for user, shown, left_out in ((self.user, 1, "1"), (other, 0, "1"), (staff, 1, "3")):
            self.client.force_authenticate(user=user)
            r = self.client.get(self.HISTORY)
            self.assertEqual((r.status_code, len(r.json()), r["X-Readings-Left-Out"]), (200, shown, left_out), user.username)
        self.assertEqual(CarbonTelemetry.objects.count(), 4)  # nothing old is changed or deleted

    def test_refused_readings_are_seen_by_staff_alone_and_have_a_limit(self):
        with patch("farmers_ai.views.REJECTED_PER_PERSON", 3):
            for co2 in range(5):
                self.save(co2=co2)
        self.assertEqual(sorted(r.received[r.received.index("'co2'"):][7:8] for r in RejectedTelemetry.objects.all()), ["2", "3", "4"])
        page = "/admin/farmers_ai/rejectedtelemetry/"
        web = Client()
        web.force_login(self.user)
        self.assertEqual(web.get(page).status_code, 302)
        boss = get_user_model().objects.create_superuser(username="boss", password="TestPassword123!")
        web.force_login(boss)
        self.assertContains(web.get(page), "OUT_OF_RANGE")
        row = RejectedTelemetry.objects.first()
        self.assertEqual(web.post(f"{page}{row.id}/change/", {"received": "x"}).status_code, 403)
        self.assertEqual(web.post(f"{page}{row.id}/delete/", {"post": "yes"}).status_code, 403)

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
