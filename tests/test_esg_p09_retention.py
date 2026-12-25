"""P09-R01: how long readings are kept. Two people decide, files are copies that can be checked, and nothing is ever deleted."""
import datetime as dt
import gzip
import json
import os
import re
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, os.path.dirname(__file__))
from test_esg_p09_meters import UTC, MeterCase  # noqa: E402
from sqlalchemy import text  # noqa: E402
from sqlalchemy.exc import DBAPIError, IntegrityError  # noqa: E402
from esg_rag import document_store, meter_entrance, meter_retention as retention  # noqa: E402
from esg_rag.auth import Principal  # noqa: E402
from esg_rag.ledger_models import AuditEvent, _now  # noqa: E402
from esg_rag.meter_tables import Archive, Incident, Reading, RetentionPolicy  # noqa: E402

DAY = dt.timedelta(days=1)
ROOT = Path(__file__).resolve().parents[1]


class NeverDeleted(unittest.TestCase):
    def test_no_code_deletes_readings(self):
        """The only deletion in the platform is that of a whole expired demonstration (demo_seed), which is older than this."""
        for f in sorted((ROOT / "inference/esg_rag").glob("meter_*.py")):
            code = f.read_text()
            self.assertIsNone(re.search(r"\.delete\(|DELETE FROM|TRUNCATE|DROP TABLE|unlink|rmtree|delete_document", code), f.name)


class RetentionCase(MeterCase):
    """Org A as a demonstration with one simulated meter and 40 days of daily readings."""
    demo_a = True

    def setUp(self):
        super().setUp()
        folder = Path(tempfile.mkdtemp(prefix="archive-"))
        p = mock.patch.object(document_store, "UPLOADS_DIR", folder)
        p.start()
        self.addCleanup(p.stop)
        self.folder = folder
        device = {"facility_id": self.fac, "origin": "SIMULATED", "role": "GATEWAY", "name": "S", "maker": "TEST", "model": "T", "serial": "S"}
        g = self.ok("contrib-a", "POST", "/devices", device)["id"]
        self.ok("admin-a", "POST", f"/devices/{g}/state", {"state": "IN_SERVICE", "reason": "simulated"})
        key = self.ok("user-a", "POST", f"/devices/{g}/keys", {"days": 30})["key"]
        self.p = self.ok("contrib-a", "POST", "/points", {"facility_id": self.fac, "code": "S", "name": "S", "kind": "electricity_energy", "unit": "kWh", "origin": "SIMULATED"})["id"]
        s = self.setting(self.p, g, every_s=86400)
        self.ok("admin-a", "POST", f"/settings/{s}/decision", {"approve": True, "comment": "checked"})
        self.today = dt.datetime.now(UTC).replace(hour=0, minute=0, second=0, microsecond=0)
        rows = [("S", (self.today - n * DAY + dt.timedelta(seconds=1)).isoformat(), f"{1000 - n}.50", "kWh") for n in range(1, 41)]
        with mock.patch.object(meter_entrance, "PAST", 60 * DAY):  # readings of the last 30 days only are taken otherwise
            self.assertEqual(self.send(key, rows, "b").json()["stored"], 40)

    def policy(self, approve=True, **data):
        i = self.ok("user-a", "POST", "/retention/policies", {"reason": "as discussed", **data})["id"]
        if approve:
            self.ok("admin-a", "POST", f"/retention/policies/{i}/decision", {"approve": True, "comment": "agreed"})
        return i

    def view(self):
        return self.ok("user-a", "GET", "/retention")


class Policies(RetentionCase):
    def test_without_a_policy_everything_is_kept(self):
        v = self.view()
        self.assertEqual((v["policy"], v["deletes"]), (None, False))
        self.assertEqual([(f["readings"], f["to_archive"], f["past_time"]) for f in v["facilities"]], [(40, 0, 0)])
        self.no(409, "NO_ARCHIVE_POLICY", "user-a", "POST", "/retention/archives", {"facility_id": self.fac})

    def test_two_people(self):
        self.no(403, None, "contrib-a", "POST", "/retention/policies", {"reason": "mine"})
        i = self.policy(approve=False, archive_after_days=30)
        self.assertIsNone(self.view()["policy"])  # a proposal changes nothing
        self.no(403, None, "user-a", "POST", f"/retention/policies/{i}/decision", {"approve": True, "comment": "my own"})
        self.no(403, None, "contrib-a", "POST", f"/retention/policies/{i}/decision", {"approve": True, "comment": "no right"})
        self.ok("admin-a", "POST", f"/retention/policies/{i}/decision", {"approve": True, "comment": "agreed"})
        self.no(409, "ALREADY_DECIDED", "admin-a", "POST", f"/retention/policies/{i}/decision", {"approve": False, "comment": "changed my mind"})
        with self.Session() as db:
            self.assertEqual([a for a, in db.query(AuditEvent.action).filter(AuditEvent.action.like("retention.%")).order_by(AuditEvent.id)], ["retention.propose", "retention.approved"])
            with self.assertRaises(IntegrityError):  # and below the service
                db.execute(text("UPDATE esg_retention_policy SET decided_by = created_by"))
                db.flush()

    def test_the_newest_approved_one_counts(self):
        first = self.policy(approve=False, archive_after_days=10)
        self.policy(archive_after_days=20)
        self.no(409, "NEWER_POLICY", "admin-a", "POST", f"/retention/policies/{first}/decision", {"approve": True, "comment": "late"})
        self.assertEqual(self.view()["policy"]["archive_after_days"], 20)
        self.policy()  # back to "keep everything"
        self.assertIsNone(self.view()["policy"]["archive_after_days"])

    def test_limits(self):
        for bad, code in (({"archive_after_days": 1}, None), ({"keep_days": 30, "archive_after_days": 10}, None), ({"keep_days": 2000}, "ARCHIVE_FIRST"), ({"keep_days": 2000, "archive_after_days": 2000}, "ARCHIVE_FIRST")):
            self.no(422, code, "user-a", "POST", "/retention/policies", {"reason": "test", **bad})

    def test_outside_a_demonstration_nothing_can_be_approved(self):
        self.add_member(self.org_b, "admin-b", "esg_admin")
        i = self.ok("user-b", "POST", "/retention/policies", {"archive_after_days": 30, "reason": "a plan"})["id"]
        self.no(403, "RETENTION_NOT_RELEASED", "admin-b", "POST", f"/retention/policies/{i}/decision", {"approve": True, "comment": "agreed"})
        self.assertEqual(self.ok("admin-b", "POST", f"/retention/policies/{i}/decision", {"approve": False, "comment": "not yet"})["state"], "REJECTED")

    def test_what_would_be_past_its_time_and_what_is_still_needed(self):
        self.policy(archive_after_days=30, keep_days=1825)
        with self.Session() as db:
            db.add(Incident(organization_id=self.org_a, facility_id=self.fac, subject="POINT", subject_id=self.p, origin="SIMULATED", rule="LIMIT", rules_version="t", severity="high", state="DETECTED",
                            first_at=self.today - 30 * DAY, last_at=self.today - 30 * DAY, findings=1, details={}, detected_at=_now()))
            db.commit()
        later = self.today + 1825 * DAY - 20 * DAY  # by then the readings up to 20 days before today are older than five years
        with self.ServiceSession() as db:
            from esg_rag import tenancy
            tenancy.bind(db, organization_id=self.org_a)
            site = retention.overview(db, Principal("user-a", self.org_a, "org_owner", True, False), later)["facilities"][0]
        self.assertEqual((site["readings"], site["past_time"], site["still_needed"]), (40, 20, 8))
        self.policy(archive_after_days=30, keep_days=1825, hold=True)
        with self.ServiceSession() as db:
            tenancy.bind(db, organization_id=self.org_a)
            site = retention.overview(db, Principal("user-a", self.org_a, "org_owner", True, False), later)["facilities"][0]
        self.assertEqual(site["past_time"], 0)
        self.assertEqual(self.stored(), 40)


class Files(RetentionCase):
    def file(self):
        return next(self.folder.rglob("*.pdf"))  # the document store names everything so

    def test_a_copy_that_can_be_checked(self):
        self.policy(archive_after_days=10)
        self.assertEqual(self.view()["facilities"][0]["to_archive"], 30)
        a = self.ok("user-a", "POST", "/retention/archives", {"facility_id": self.fac})
        self.assertEqual((a["readings"], self.stored()), (30, 40))  # the readings stay
        head, *rows = gzip.decompress(self.file().read_bytes()).decode().splitlines()
        self.assertEqual((json.loads(head)["points"][0]["code"], len(rows)), ("S", 30))
        with self.Session() as db:
            first = db.query(Reading).order_by(Reading.at).first()
        self.assertEqual(json.loads(rows[0])[0:3:2], [self.p, first.value])  # the digits as sent
        self.assertEqual(self.ok("user-a", "GET", f"/retention/archives/{a['id']}"), {"id": a["id"], "file": "WHOLE", "content": True, "same_as_database": True})
        self.assertEqual(self.view()["facilities"][0]["to_archive"], 0)
        self.no(409, "NOTHING_TO_ARCHIVE", "user-a", "POST", "/retention/archives", {"facility_id": self.fac})
        self.no(403, None, "contrib-a", "POST", "/retention/archives", {"facility_id": self.fac})

    def test_a_changed_or_missing_file_is_seen(self):
        self.policy(archive_after_days=10)
        a = self.ok("user-a", "POST", "/retention/archives", {"facility_id": self.fac})
        data = bytearray(self.file().read_bytes())
        data[len(data) // 2] ^= 1
        self.file().write_bytes(bytes(data))
        self.assertEqual(self.ok("user-a", "GET", f"/retention/archives/{a['id']}"), {"id": a["id"], "file": "CHANGED", "content": False, "same_as_database": True})
        self.file().unlink()
        self.assertEqual(self.ok("user-a", "GET", f"/retention/archives/{a['id']}")["file"], "MISSING")

    def test_files_follow_each_other_without_a_gap(self):
        self.policy(archive_after_days=10)
        with mock.patch.object(retention, "MOST", 9):
            made = []
            while self.view()["facilities"][0]["to_archive"]:
                made.append(self.ok("user-a", "POST", "/retention/archives", {"facility_id": self.fac}))
        self.assertGreater(len(made), 3)
        self.assertEqual(sum(a["readings"] for a in made), 30)
        self.assertTrue(all(x["until"] == y["since"] and x["readings"] <= 9 for x, y in zip(made, made[1:])))

    def test_days_without_a_reading_belong_to_the_next_file(self):
        """Otherwise a reading that arrives late for such a day would be in no file, and nobody would see it."""
        made = []
        for days in (30, 10):
            self.policy(archive_after_days=days)
            made.append(self.ok("user-a", "POST", "/retention/archives", {"facility_id": self.fac}))
            with self.Session() as db:  # the five days after the first file are empty; the readings of these tests are simulated
                for g in db.query(Reading).filter(Reading.at >= self.today - 30 * DAY, Reading.at < self.today - 25 * DAY):
                    db.delete(g)
                db.commit()
        self.assertEqual((made[1]["since"], made[1]["readings"]), (made[0]["until"], 15))

    def test_encrypted_at_rest_when_there_is_a_key(self):
        self.policy(archive_after_days=10)
        with mock.patch.dict(os.environ, {"ESG_STORAGE_ENCRYPTION_KEY": "test-only"}):
            a = self.ok("user-a", "POST", "/retention/archives", {"facility_id": self.fac})
            self.assertNotEqual(self.file().read_bytes()[:2], b"\x1f\x8b")
            self.assertEqual(self.ok("user-a", "GET", f"/retention/archives/{a['id']}")["file"], "WHOLE")

    def test_if_the_file_cannot_be_written_there_is_no_record(self):
        self.policy(archive_after_days=10)
        with mock.patch.object(document_store, "save_document", side_effect=OSError("disk full")), self.assertRaises(OSError):
            self.client.post("/api/esg/meters/retention/archives", json={"facility_id": self.fac}, headers=self.headers("user-a"))
        self.assertEqual(self.stored(Archive), 0)

    def headers(self, who):
        from esg_harness import auth
        return auth(who)

    def test_records_and_readings_of_a_real_organization_cannot_be_removed(self):
        with self.Session() as db:
            r = RetentionPolicy(organization_id=self.org_b, version=1, hold=False, state="PROPOSED", reason="x", created_by="b", created_at=_now(), archive_after_days=None, keep_days=None)
            db.add(r)
            db.flush()
            from esg_rag.ledger_models import Facility, LegalEntity
            le = LegalEntity(organization_id=self.org_b, name="B", country="BD")
            db.add(le)
            db.flush()
            f = Facility(organization_id=self.org_b, legal_entity_id=le.id, name="B", country="BD", grid_region="BD")
            db.add(f)
            db.flush()
            db.add(Archive(organization_id=self.org_b, facility_id=f.id, policy_id=r.id, since=self.today - DAY, until=self.today, readings=0, content_sha256="0" * 64, file_sha256="0" * 64, bytes=0, created_by="b", created_at=_now()))
            db.commit()
            for sql in ("DELETE FROM esg_archive", "UPDATE esg_archive SET readings = 5"):
                with self.assertRaises(DBAPIError):
                    db.execute(text(sql))
                db.rollback()


del MeterCase, RetentionCase

if __name__ == "__main__":
    unittest.main()
