"""P09-R01: checks by a timer. What happens when workers race, die, are slow or meet bad data, and what a notice does."""
import datetime as dt
import json
import os
import subprocess
import sys
import tempfile
import threading
import unittest
from collections import Counter
from decimal import Decimal
from pathlib import Path
from unittest import mock

sys.path.insert(0, os.path.dirname(__file__))
from esg_harness import TEST_DB  # noqa: E402
from test_esg_p09_meters import M, MeterCase, UTC  # noqa: E402,F401
from sqlalchemy import text  # noqa: E402
from sqlalchemy.exc import DBAPIError, IntegrityError  # noqa: E402
from esg_rag import meter_incidents, meter_watch as watch, notice_sink, tenancy  # noqa: E402
from esg_rag.ledger_models import AuditEvent, Facility  # noqa: E402
from esg_rag.meter_tables import Incident, MeterWatch, MeterWatchRun, Notice  # noqa: E402
from esg_rag.models import ESGOrganization  # noqa: E402

MINUTE = dt.timedelta(minutes=1)


class OnItsOwn(unittest.TestCase):
    def test_a_program_of_its_own_can_narrow_itself_to_one_facility(self):
        """In a fresh interpreter. Here every table is loaded already, and so nothing showed that the timer failed at each look
        when P10 added a table that it does not use."""
        inference = Path(__file__).resolve().parents[1] / "inference"
        for program in ("meter_watch", "document_worker", "tenancy"):
            done = subprocess.run([sys.executable, "-W", "ignore", "-c", f"import esg_rag.{program}; from esg_rag import tenancy; assert tenancy._criteria(('x',))"],
                                  cwd=inference, env={**os.environ, "DATABASE_URL": "sqlite:///:memory:"}, capture_output=True, text=True, timeout=120)
            self.assertEqual((program, done.returncode, done.stderr[-400:] if done.returncode else ""), (program, 0, ""))


class Rhythm(unittest.TestCase):
    def test_the_next_time_keeps_the_rhythm_and_makes_up_for_nothing(self):
        t, every = dt.datetime(2026, 1, 1, tzinfo=UTC), dt.timedelta(minutes=15)
        for late, expected in ((0, 15), (1, 15), (14, 15), (15, 30), (16, 30), (1000, 1005)):
            self.assertEqual(watch.next_due(t, every, t + late * MINUTE), t + expected * MINUTE, late)

    def test_the_experimental_rule_is_not_automatic(self):
        self.assertNotIn("UNUSUAL", watch.AUTOMATIC)
        self.assertEqual(watch.AUTOMATIC, frozenset(meter_incidents.RULES))

    def test_a_notice_goes_to_a_file_and_nowhere_else(self):
        self.assertEqual(set(notice_sink.SINKS), {"TEST_SINK"})


class WatchCase(MeterCase):
    """Org A as a demonstration workspace with one simulated meter that used more than its limit."""
    demo_a = True

    def setUp(self):
        super().setUp()
        self.file = Path(tempfile.mkdtemp(prefix="notices-")) / "n.jsonl"
        for p in (mock.patch.object(notice_sink, "TEST_FILE", self.file), mock.patch.object(watch, "IDLE_S", 0.01)):
            p.start()
            self.addCleanup(p.stop)
        self.now = dt.datetime.now(UTC).replace(microsecond=0)
        self.key, self.p = self.simulated(self.fac, "SIM")
        self.load("SIM", self.key)

    def simulated(self, facility, code):
        device = {"facility_id": facility, "origin": "SIMULATED", "role": "GATEWAY", "name": code, "maker": "TEST", "model": "T", "serial": code}
        g = self.ok("contrib-a", "POST", "/devices", device)["id"]
        self.ok("admin-a", "POST", f"/devices/{g}/state", {"state": "IN_SERVICE", "reason": "simulated"})
        key = self.ok("user-a", "POST", f"/devices/{g}/keys", {"days": 30})["key"]
        p = self.ok("contrib-a", "POST", "/points", {"facility_id": facility, "code": code, "name": code, "kind": "electricity_energy", "unit": "kWh", "origin": "SIMULATED"})["id"]
        s = self.setting(p, g, every_s=60, high="50", unusual=True)
        self.ok("admin-a", "POST", f"/settings/{s}/decision", {"approve": True, "comment": "checked"})
        return key, p

    def load(self, code, key, amount="80", hours=5):
        value, rows = Decimal(1000), []
        for k in range(hours * 60 + 1):
            rows.append((code, (self.now - dt.timedelta(minutes=hours * 60 - k)).isoformat(), f"{value:.4f}", "kWh"))
            value += Decimal(amount) / 60
        self.assertEqual(self.send(key, rows, code + amount).json()["stored"], len(rows))

    def on(self, facility=None, who="contrib-a", **more):
        """Switched on, and due at the time of these tests."""
        answer = self.ok(who, "PUT", f"/watch/{facility or self.fac}", {"enabled": True, **more})
        with self.Session() as db:
            db.query(MeterWatch).filter_by(facility_id=facility or self.fac).update({"due_at": self.now})
            db.commit()
        return answer

    def look(self, now=None, worker="w1"):
        return watch.look_once(self.ServiceSession, worker, now)

    def status(self, facility=None):
        return self.ok("contrib-a", "GET", f"/watch/{facility or self.fac}")

    def all(self, model, *columns):
        with self.Session() as db:
            return [tuple(getattr(r, c) for c in columns) for r in db.query(model).order_by(model.id)]

    def limits(self):
        """The incidents this is about. Later a gateway that sends nothing more is one of its own, and rightly so."""
        with self.Session() as db:
            return db.query(Incident).filter_by(rule="LIMIT").count()

    def lines(self):
        return [m for m in map(json.loads, self.file.read_text().splitlines()) if m["rule"] == "LIMIT"] if self.file.exists() else []


class Looking(WatchCase):
    def test_off_until_somebody_switches_it_on(self):
        self.assertEqual((self.status()["state"], self.status()["enabled"]), ("OFF", False))
        self.assertFalse(self.look())
        self.ok("contrib-a", "PUT", f"/watch/{self.fac}", {"enabled": False})
        self.assertFalse(self.look())
        self.assertEqual(self.all(Incident, "id"), [])

    def test_a_look_opens_incidents_once(self):
        self.assertEqual(self.on()["state"], "WAITING")
        self.assertTrue(self.look())
        self.assertFalse(self.look())  # nothing else is due
        self.assertEqual(self.all(Incident, "rule", "origin"), [("LIMIT", "SIMULATED")])
        due = self.now + dt.timedelta(minutes=16)
        self.assertTrue(self.look(due))
        self.assertEqual(self.limits(), 1)
        s = self.status()
        self.assertEqual(sorted((r["result"], r["found"], r["continued"]) for r in s["runs"]), [("DONE", 1, 0), ("DONE", 1, 1)])
        history = self.ok("user-a", "GET", f"/incidents/{self.all(Incident, 'id')[0][0]}")["history"]
        self.assertEqual([(e["action"], e["person"]) for e in history], [("DETECTED", watch.SYSTEM)])

    def test_only_simulated_meters_and_only_a_demonstration(self):
        self.no(403, "AUTOMATIC_ONLY_SIMULATED", "contrib-b", "PUT", f"/watch/{self.fac_b()}", {"enabled": True})
        with self.opened():  # a real meter that would be over its limit, in the same place
            g, key = self.gateway("REAL")
        real = self.point("REAL", g, every_s=60, high="50")
        self.load("REAL", key)
        self.on()
        self.look()
        self.assertEqual(self.all(Incident, "subject_id"), [(self.p,)])
        self.assertEqual(self.ok("contrib-a", "POST", "/incidents/check")["new"], 1)  # a person may still ask about it
        self.assertIn((real,), self.all(Incident, "subject_id"))
        with self.Session() as db:
            db.query(ESGOrganization).filter_by(id=self.org_a).update({"is_demo": False})
            db.commit()
        self.look(self.now + dt.timedelta(hours=1))
        self.assertEqual(self.status()["last_error"], "AUTOMATIC_ONLY_SIMULATED")

    def fac_b(self):
        self.add_member(self.org_b, "contrib-b", "data_contributor")
        from esg_harness import auth
        le = self.client.post("/api/esg/legal-entities", json={"name": "B", "country": "BD", "registration_no": "1"}, headers=auth("user-b"))
        self.assertEqual(le.status_code, 201, le.text)
        r = self.client.post("/api/esg/facilities", json={"legal_entity_id": le.json()["id"], "name": "B", "country": "BD", "grid_region": "BD"}, headers=auth("user-b"))
        self.assertEqual(r.status_code, 201, r.text)
        return r.json()["id"]

    def test_who_may_set_it(self):
        self.no(404, None, "user-b", "GET", f"/watch/{self.fac}")
        self.no(404, None, "user-b", "PUT", f"/watch/{self.fac}", {"enabled": True})
        self.add_member(self.org_a, "looker", "auditor")
        self.no(403, None, "looker", "PUT", f"/watch/{self.fac}", {"enabled": True})
        self.no(422, None, "contrib-a", "PUT", f"/watch/{self.fac}", {"enabled": True, "every_minutes": 1})
        self.on()
        with self.Session() as db:
            self.assertEqual(db.query(AuditEvent.actor_sub).filter_by(action="meter.watch.set").all(), [("contrib-a",)])


class Trouble(WatchCase):
    def test_a_dead_worker_is_replaced_after_its_lease_and_that_is_recorded(self):
        self.on()
        with self.ServiceSession() as db:
            self.assertIsNotNone(watch.claim(db, "dead", self.now))
        self.assertEqual(self.status()["state"], "RUNNING")
        self.assertFalse(self.look(self.now + MINUTE))
        self.assertTrue(self.look(self.now + watch.LEASE + MINUTE, "w2"))
        self.assertEqual(sorted(self.all(MeterWatchRun, "result", "worker")), [("DONE", "w2"), ("INTERRUPTED", "dead")])
        self.assertEqual(self.limits(), 1)

    def test_a_crash_in_the_middle_leaves_nothing_behind(self):
        self.on()
        with mock.patch.object(watch, "_write_notices", side_effect=RuntimeError("cable")), self.assertLogs(watch.log, "ERROR"):
            self.look(self.now)
        self.assertEqual((self.all(Incident, "id"), self.all(Notice, "id")), ([], []))
        s = self.status()
        self.assertEqual((s["state"], s["failures"], s["last_error"], s["runs"][0]["result"]), ("FAILING", 1, "RuntimeError", "FAILED"))
        self.assertFalse(self.look(self.now + 14 * MINUTE))
        self.assertTrue(self.look(self.now + 16 * MINUTE))
        s = self.status()
        self.assertEqual((s["failures"], s["last_error"], s["runs"][0]["result"]), (0, None, "DONE"))
        self.assertEqual(self.limits(), 1)

    def test_failures_wait_longer_each_time_and_never_for_ever(self):
        self.on()
        at, waits = self.now, []
        with mock.patch.object(meter_incidents, "look", side_effect=ValueError), mock.patch.object(watch.log, "exception"):
            for _ in range(8):
                self.assertTrue(self.look(at))
                due = dt.datetime.fromisoformat(self.status()["due_at"])
                waits.append((due - at) // MINUTE)
                at = due
        self.assertEqual(waits, [15, 30, 60, 120, 240, 360, 360, 360])

    def test_a_worker_that_was_too_slow_cannot_finish(self):
        """It lost its place while it was looking. What it found is thrown away; the one that took over stores it."""
        self.on()
        with mock.patch.object(watch, "_finish", return_value=False):
            self.look(self.now)
        self.assertEqual((self.all(Incident, "id"), self.all(MeterWatchRun, "id"), self.all(Notice, "id")), ([], [], []))
        self.assertTrue(self.look(self.now + watch.LEASE + MINUTE))
        self.assertEqual(self.limits(), 1)

    def test_a_place_given_to_another_is_lost(self):
        """The old worker wakes up while the new one is still looking: the due time is the same, only the name on the place has changed."""
        self.on()
        with self.ServiceSession() as old, self.ServiceSession() as new:
            i, _, _, due = watch.claim(old, "old", self.now)
            self.assertIsNotNone(watch.claim(new, "new", self.now + watch.LEASE + MINUTE))
            self.assertFalse(watch._finish(old, i, "old", due, failures=0))
            old.rollback()
            self.assertTrue(watch._finish(new, i, "new", due, failures=0))
            new.rollback()

    def test_somebody_else_was_faster(self):
        """Between looking what is due and taking it, another worker takes it."""
        self.on()
        real = tenancy.limit

        def meanwhile(db, facilities):
            real(db, facilities)
            db.query(MeterWatch).update({"lease_by": "faster", "lease_until": self.now + watch.LEASE})
        with self.ServiceSession() as db, mock.patch.object(tenancy, "limit", meanwhile):
            self.assertIsNone(watch.claim(db, "slower", self.now))

    def test_a_look_has_a_time_limit(self):
        self.on()
        with mock.patch.object(watch, "LOOK_S", 0):
            self.look(self.now)
        self.assertEqual((self.status()["last_error"], self.all(Incident, "id")), ("TOO_LONG", []))

    def test_one_bad_facility_does_not_stop_the_other(self):
        with self.Session() as db:
            f = db.get(Facility, self.fac)
            other = Facility(organization_id=self.org_a, legal_entity_id=f.legal_entity_id, name="Other", country="BD", grid_region="BD")
            db.add(other)
            db.commit()
            other = other.id
        key, _ = self.simulated(other, "SIM2")
        self.load("SIM2", key)
        self.on()
        self.on(other)
        original = meter_incidents.look

        def bad(db, principal, *args, **kwargs):
            if principal.facilities == {self.fac}:
                raise ValueError("bad data")
            return original(db, principal, *args, **kwargs)
        with mock.patch.object(meter_incidents, "look", bad), mock.patch.object(watch.log, "exception"):
            self.assertTrue(self.look() and self.look())
        self.assertEqual((self.status()["state"], self.status(other)["runs"][0]["found"]), ("FAILING", 1))
        self.assertEqual(self.all(Incident, "facility_id"), [(other,)])  # and a look stays at its facility

    def test_nobody_runs_is_said(self):
        self.on()
        with self.Session() as db:
            db.query(MeterWatch).update({"due_at": self.now - dt.timedelta(hours=1)})
            db.commit()
        self.assertEqual(self.status()["state"], "LATE")

    def test_a_due_time_is_finished_once_and_the_record_stays(self):
        self.on()
        self.look(self.now)
        with self.Session() as db:
            r = db.query(MeterWatchRun).one()
            db.add(MeterWatchRun(organization_id=r.organization_id, facility_id=r.facility_id, due_at=r.due_at, started_at=r.due_at, finished_at=r.due_at, result="DONE", worker="x", found=0, continued=0))
            with self.assertRaises(IntegrityError):
                db.flush()
            db.rollback()
            db.query(ESGOrganization).filter_by(id=self.org_a).update({"is_demo": False})
            db.commit()
            for sql in ("UPDATE esg_meter_watch_run SET found = 9", "DELETE FROM esg_meter_watch_run"):
                with self.assertRaises(DBAPIError):
                    db.execute(text(sql))
                db.rollback()

    @unittest.skipUnless(TEST_DB, "needs several connections")
    def test_many_workers_at_once(self):
        self.on()
        for k in range(4):
            at, gate, answers = self.now + dt.timedelta(minutes=16 * k), threading.Barrier(8), []

            def work(n):
                gate.wait()
                answers.append(self.look(at, f"w{n}"))
            threads = [threading.Thread(target=work, args=(n,)) for n in range(8)]
            [t.start() for t in threads]
            [t.join() for t in threads]
            self.assertEqual(Counter(answers), {True: 1, False: 7})
        self.assertEqual(Counter(r for r, in self.all(MeterWatchRun, "result")), {"DONE": 4})
        self.assertEqual((self.limits(), self.all(Notice, "rule").count(("LIMIT",)), len(self.lines())), (1, 1, 1))

    @unittest.skipUnless(TEST_DB, "row-level security needs PostgreSQL")
    def test_the_worker_sees_what_is_due_and_nothing_else(self):
        self.on()
        with self.ServiceSession() as db:
            tenancy.bind(db, meter_watcher="1")
            count = lambda t: db.execute(text(f"SELECT count(*) FROM {t}")).scalar()
            self.assertEqual(count("esg_meter_watch"), 1)
            for t in ("esg_facility", "esg_meter_point", "esg_reading", "esg_incident", "esg_notice", "esg_meter_watch_run", "esg_organization", "esg_membership"):
                self.assertEqual(count(t), 0, t)
            self.assertEqual(db.execute(text("UPDATE esg_meter_watch SET enabled = false")).rowcount, 0)
        with self.ServiceSession() as db:
            tenancy.bind(db)
            self.assertEqual(db.execute(text("SELECT count(*) FROM esg_meter_watch")).scalar(), 0)


class Notices(WatchCase):
    def test_what_is_told_and_what_is_held_back(self):
        self.on(notify_from="high", quiet_minutes=60)
        self.look(self.now)
        self.assertEqual([(m["rule"], m["kind"], m["simulated"], m["test"]) for m in self.lines()], [("LIMIT", "OPENED", True, True)])
        self.assertNotIn("contrib-a", self.file.read_text())  # no names of people
        i = self.all(Incident, "id")[0][0]
        with self.Session() as db:  # closed by somebody; the same thing happens again soon
            db.query(Incident).update({"state": "RESOLVED", "closed_by": "x", "closed_at": self.now, "outcome": "EXPECTED", "close_reason": "test", "last_at": self.now - dt.timedelta(days=1)})
            db.commit()
        self.look(self.now + 16 * MINUTE)
        self.assertEqual(sorted(s for r, s in self.all(Notice, "rule", "state") if r == "LIMIT"), ["DELIVERED", "HELD_BACK"])
        self.assertEqual(self.limits(), 2)  # the incident is there, only the message is not
        self.assertEqual(len(self.lines()), 1)
        self.assertEqual(self.lines()[0]["incident_id"], i)

    def test_severity(self):
        self.on(notify_from="none")
        self.look(self.now)
        self.assertEqual((self.all(Notice, "id"), self.limits()), ([], 1))

    def test_overdue_is_told_once(self):
        self.on(every_minutes=1440)
        self.look(self.now)
        for days in (2, 3, 4):
            self.look(self.now + dt.timedelta(days=days))
        kinds = Counter((k, r) for k, r in self.all(Notice, "kind", "rule"))
        self.assertEqual(kinds["OVERDUE", "LIMIT"], 1)

    def test_a_receiver_that_does_not_answer(self):
        self.on()
        broken = mock.Mock(side_effect=OSError("away"))
        at = self.now
        with mock.patch.dict(notice_sink.SINKS, {"TEST_SINK": broken}):
            self.look(at)
            self.assertEqual(self.all(Notice, "state", "attempts", "error"), [("WAITING", 1, "OSError")])
            with self.ServiceSession() as db:
                tenancy.bind(db, organization_id=self.org_a)
                self.assertEqual(watch.deliver(db, self.org_a, self.fac, at), 0)  # not before its time
                self.assertEqual(broken.call_count, 1)
                for n in range(4):
                    watch.deliver(db, self.org_a, self.fac, at + dt.timedelta(days=n + 1))
        self.assertEqual(self.all(Notice, "state", "attempts"), [("FAILED", 5)])
        self.assertEqual(self.status()["notice_counts"], {"FAILED": 1})

    def test_a_crash_after_sending_repeats_the_same_number(self):
        self.on()
        real = notice_sink.test_file

        def then_dies(message):
            real(message)
            raise KeyboardInterrupt
        with mock.patch.dict(notice_sink.SINKS, {"TEST_SINK": then_dies}), self.assertRaises(KeyboardInterrupt):
            self.look(self.now)
        self.assertEqual(self.all(Notice, "state"), [("WAITING",)])
        self.look(self.now + 16 * MINUTE)
        self.assertEqual(len(self.lines()), 2)
        self.assertEqual(len({m["id"] for m in self.lines()}), 1)


del MeterCase

if __name__ == "__main__":
    unittest.main()
