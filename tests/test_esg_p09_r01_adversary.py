"""P09-R01, the opponent: nonsense on every new way in, broken messages, access taken away during requests, a database connection that
dies in the middle of a check, and the ledger compared row by row. Written and run by the project itself: an internal check."""
import hashlib
import json
import os
import random
import re
import sys
import threading
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(__file__))
from esg_harness import TEST_DB, auth  # noqa: E402
import test_esg_p09_watch as w  # noqa: E402
from sqlalchemy import text  # noqa: E402
from esg_rag import meter_watch as watch, ratelimit  # noqa: E402
from esg_rag.database import EsgBase  # noqa: E402
from esg_rag.meter_tables import Incident, MeterWatchRun, Notice, Reading  # noqa: E402
from esg_rag.models import ESGMembership  # noqa: E402

API = "/api/esg"
NASTY = (None, "", " ", "\x00", "x" * 5000, "' OR 1=1 --", "../../etc/passwd", "ALL|", "|", "%", "\ud83d\ude00", "\ud800", "a\x00b", "১২", True, False, 0, -1, 1.5, 10 ** 30, 1e308, [], [None], [[]], ["x"] * 2000, {}, {"a": 1}, "NaN", float("nan"), float("inf"), "2026-13-45", "null")
LEDGER = ("esg_activity_record", "esg_emission_factor", "esg_calculation_run", "esg_calculation_line", "esg_report_snapshot", "esg_evidence_document", "esg_reporting_period")


class Opponent(w.WatchCase):
    def setUp(self):
        super().setUp()
        with self.Session() as db:
            m = ESGMembership(organization_id=self.org_a, user_sub="here", role="facility_manager", facility_access="ASSIGNED")
            db.add(m)
            db.commit()
            self.member = m.id

    def test_nonsense_never_breaks_the_service(self):
        policy = self.ok("user-a", "POST", "/retention/policies", {"archive_after_days": 30, "keep_days": None, "hold": False, "reason": "as discussed"})["id"]
        ways = [("PATCH", f"/members/{self.member}", {"role": "auditor", "facility_access": "ALL"}), ("PUT", f"/members/{self.member}/facilities", {"facility_ids": [self.fac]}),
                ("POST", "/invitations", {"email": "x@example.org", "role": "auditor", "facility_access": "ALL"}),
                ("PUT", f"/meters/watch/{self.fac}", {"enabled": True, "every_minutes": 15, "quiet_minutes": 60, "notify_from": "high"}),
                ("POST", "/meters/retention/policies", {"archive_after_days": 30, "keep_days": 4000, "hold": False, "reason": "as discussed"}),
                ("POST", f"/meters/retention/policies/{policy}/decision", {"approve": False, "comment": "no"}), ("POST", "/meters/retention/archives", {"facility_id": self.fac})]
        tried = 0
        for method, path, good in ways:
            bodies = [{**good, k: bad} for k in good for bad in NASTY] + [bad for bad in NASTY if not isinstance(bad, dict)]
            for body in bodies:
                r = self.client.request(method, API + path, content=json.dumps(body), headers={**auth("user-a"), "Content-Type": "application/json"})
                self.assertLess(r.status_code, 500, f"{method} {path} {str(body)[:200]}: {r.text[:300]}")
                tried += 1
        for path in ("/members/{}/facilities", "/meters/watch/{}", "/meters/retention/archives/{}"):
            for bad in ("x", "%00", "%27", "a" * 3000, "%E0%A6%95", "..%2f.."):
                self.assertIn(self.client.get(API + path.format(bad), headers=auth("user-a")).status_code, (404, 405, 422))
        self.assertGreater(tried, 400)
        with self.Session() as db:
            m = db.get(ESGMembership, self.member)
            self.assertIn(m.role, ("facility_manager", "auditor"))  # nothing but what was valid has been written

    def test_an_impossible_character_in_any_address(self):
        tried = 0
        for path, methods in sorted((path, tuple(ways)) for path, ways in self.app.openapi()["paths"].items() if "{" in path):
            for method in methods:
                for bad in ("%00", "a%00b", "%ED%A0%80"):
                    r = self.client.request(method, re.sub(r"\{[^}]+\}", bad, path), headers={**auth("user-a"), "Content-Type": "application/json"}, content=b"{}" if method != "get" else None)
                    self.assertLess(r.status_code, 500, f"{method} {path} {bad}: {r.text[:200]}")
                    tried += 1
        self.assertGreater(tried, 200)

    def test_broken_messages(self):
        """A valid message with bytes changed, cut or doubled. The service answers each one, and stores nothing that was not a reading."""
        good = json.dumps({"readings": [{"point": "SIM", "at": (self.now - w.MINUTE * 3).isoformat(), "value": "1500.5", "unit": "kWh"}]}).encode()
        for limit in ("readings", "readings_all"):  # this is about the messages; the limits have tests of their own
            p = mock.patch.object(ratelimit.BUCKETS[limit], "limit", 10 ** 6)
            p.start()
            self.addCleanup(p.stop)
        dice, answers = random.Random(20261225), {}
        for n in range(700):
            raw = bytearray(good)
            for _ in range(dice.randint(1, 4)):
                a = dice.randrange(len(raw))
                what = dice.randrange(4)
                if what == 0:
                    raw[a] = dice.randrange(256)
                elif what == 1:
                    del raw[a:a + dice.randint(1, 12)]
                elif what == 2:
                    raw[a:a] = raw[a:a + dice.randint(1, 12)]
                else:
                    raw[a:a] = bytes(dice.randrange(256) for _ in range(dice.randint(1, 6)))
                raw = raw or bytearray(b"{")
            r = self.send(self.key, None, f"broken-{n}", raw=bytes(raw))
            self.assertLess(r.status_code, 500, (bytes(raw), r.text[:300]))
            answers[r.status_code] = answers.get(r.status_code, 0) + 1
        self.assertGreater(answers.get(422, 0) + answers.get(400, 0), 300, answers)
        with self.Session() as db:
            for (value, at, received) in db.query(Reading.value, Reading.at, Reading.received_at):
                self.assertTrue(w.Decimal(value).is_finite(), value)
                self.assertLessEqual(at, received + w.dt.timedelta(minutes=10))

    def test_the_ledger_is_the_same_row_by_row(self):
        def print_of():
            out = {}
            with self.Session() as db:
                for name in LEDGER:
                    t = EsgBase.metadata.tables[name]
                    out[name] = hashlib.sha256("\n".join(sorted(repr(tuple(r)) for r in db.execute(t.select()))).encode()).hexdigest()
            return out
        before = print_of()
        self.on()
        self.look()
        self.ok("user-a", "POST", f"/incidents/check", {"facility_id": self.fac})
        i = self.ok("user-a", "POST", "/retention/policies", {"archive_after_days": 7, "keep_days": None, "hold": False, "reason": "as discussed"})["id"]
        self.ok("admin-a", "POST", f"/retention/policies/{i}/decision", {"approve": True, "comment": "agreed"})
        self.assertEqual(self.client.put(f"{API}/members/{self.member}/facilities", json={"facility_ids": [self.fac]}, headers=auth("user-a")).status_code, 200)
        self.assertGreater(len(self.all(Incident, "id")), 0)
        self.assertEqual(print_of(), before)

    @unittest.skipUnless(TEST_DB, "requests at the same time need PostgreSQL")
    def test_access_taken_away_while_requests_are_running(self):
        place = f"{API}/members/{self.member}/facilities"
        for _ in range(5):
            self.assertEqual(self.client.put(place, json={"facility_ids": [self.fac]}, headers=auth("user-a")).status_code, 200)
            taken, stop, wrong, seen = threading.Event(), threading.Event(), [], []

            def read():
                while not stop.is_set():
                    late = taken.is_set()  # known before the request begins
                    r = self.client.get(f"{API}/meters/watch/{self.fac}", headers=auth("here"))
                    (wrong if late and r.status_code == 200 else seen).append(r.status_code)
            threads = [threading.Thread(target=read) for _ in range(6)]
            [t.start() for t in threads]
            while seen.count(200) < 10:
                stop.wait(0.005)
            self.assertEqual(self.client.put(place, json={"facility_ids": []}, headers=auth("user-a")).status_code, 200)
            taken.set()
            while seen.count(404) < 10 and not wrong:
                stop.wait(0.005)
            stop.set()
            [t.join() for t in threads]
            self.assertEqual((wrong, set(seen)), ([], {200, 404}))

    @unittest.skipUnless(TEST_DB, "a connection that can be cut needs PostgreSQL")
    def test_the_connection_dies_in_the_middle_of_a_look(self):
        self.on()
        real = watch._write_notices

        def cut(db, *a):
            real(db, *a)
            db.flush()
            pid = db.execute(text("SELECT pg_backend_pid()")).scalar()
            with self.Session() as owner:
                owner.execute(text("SELECT pg_terminate_backend(:p)"), {"p": pid})
        with mock.patch.object(watch, "_write_notices", cut):
            self.look(self.now)
        self.assertEqual((self.all(Incident, "id"), self.all(Notice, "id"), self.lines()), ([], [], []))
        s = self.status()
        self.assertEqual((s["state"], s["last_error"]), ("FAILING", "DATABASE"))
        self.assertTrue(self.look(self.now + 16 * w.MINUTE))
        self.assertEqual((self.limits(), self.status()["failures"], sorted(r for r, in self.all(MeterWatchRun, "result"))), (1, 0, ["DONE", "FAILED"]))


if __name__ == "__main__":
    unittest.main()
