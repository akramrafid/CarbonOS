"""P09: registry, entrance, analysis, ledger and incidents through the HTTP routes. PHYSICAL devices only with the gate patched, in tests."""
import datetime as dt
import json
import os
import sys
import threading
import unittest
from contextlib import contextmanager
from decimal import Decimal
from unittest import mock

sys.path.insert(0, os.path.dirname(__file__))
from esg_harness import TEST_DB, auth  # noqa: E402
from test_esg_ledger import LedgerTestCase as _Ledger  # noqa: E402
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey  # noqa: E402
from sqlalchemy.exc import OperationalError  # noqa: E402
from esg_rag import demo, meter_entrance, meter_incidents, meter_registry, meter_signature, meter_simulator as sim, meter_views  # noqa: E402
from esg_rag.ledger_models import EvidenceDocument  # noqa: E402
from esg_rag.meter_energy import micros  # noqa: E402
from esg_rag.meter_tables import DeviceKey, Incident, MeterEvent, Reading, ReadingBatch  # noqa: E402
from esg_rag.models import ESGOrganization  # noqa: E402
from esg_rag.ratelimit import BUCKETS, SlidingWindow  # noqa: E402

UTC = dt.timezone.utc
M = "/api/esg/meters"
QUARTER = dt.timedelta(minutes=15)


def stamp(t=None):
    return (t or dt.datetime.now(UTC)).astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


class MeterCase(_Ledger):
    """Org A is an ordinary organization. Its physical devices exist only inside `opened()`."""

    def setUp(self):
        super().setUp()
        for b in ("readings", "readings_all", "map", "calculate"):
            BUCKETS[b]._hits.clear()

    @contextmanager
    def opened(self):
        with mock.patch.object(meter_registry, "PHYSICAL_DEVICES_BLOCKED", False):
            yield

    def ok(self, who, method, path, body=None, status=None):
        r = self.client.request(method, M + path, json=body, headers=auth(who))
        self.assertIn(r.status_code, (status,) if status else (200, 201), r.text)
        return r.json()

    def no(self, status, code, who, method, path, body=None):
        r = self.client.request(method, M + path, json=body, headers=auth(who))
        self.assertEqual((r.status_code, r.headers.get("X-Error-Code")), (status, code), r.text)

    def device(self, serial, role="GATEWAY", gateway=None, origin="PHYSICAL", who="contrib-a"):
        return self.ok(who, "POST", "/devices", {"facility_id": self.fac, "origin": origin, "role": role, "gateway_id": gateway, "name": serial, "maker": "TEST", "model": "T", "serial": serial})["id"]

    def point(self, code, device, parent=None, kind="electricity_energy", unit="kWh", since="2024-12-01T00:00:00Z", approve=True, **content):
        i = self.ok("contrib-a", "POST", "/points", {"facility_id": self.fac, "code": code, "name": code, "kind": kind, "unit": unit, "origin": "PHYSICAL"})["id"]
        s = self.setting(i, device, parent, since, **content)
        if approve:
            self.ok("admin-a", "POST", f"/settings/{s}/decision", {"approve": True, "comment": "checked"})
        return i

    def setting(self, point, device, parent=None, since="2024-12-01T00:00:00Z", **content):
        return self.ok("contrib-a", "POST", f"/points/{point}/settings", {"valid_from": since, "device_id": device, "parent_id": parent, "reason": "as wired",
                                                                         "content": {"every_s": 900, **content}})["id"]

    def gateway(self, serial="GW-1", public_key=None):
        """(device, key) of a gateway in service."""
        g = self.device(serial)
        self.ok("admin-a", "POST", f"/devices/{g}/state", {"state": "IN_SERVICE", "reason": "seen on site"})
        k = self.ok("user-a", "POST", f"/devices/{g}/keys", {"days": 30, "public_key": public_key})
        self.key_id = k["id"]
        return g, k["key"]

    def send(self, key, readings, batch="b1", sent=None, raw=None, **headers):
        body = raw if raw is not None else json.dumps({"readings": [dict(zip(("point", "at", "value", "unit"), r)) if isinstance(r, tuple) else r for r in readings]}).encode()
        return self.client.post(f"{M}/readings", content=body, headers={"Authorization": f"Bearer {key}", "X-Batch": batch, "X-Sent-At": sent or stamp(), "Content-Type": "application/json", **headers})

    def stored(self, model=Reading):
        with self.Session() as db:
            return db.query(model).count()


class Registry(MeterCase):
    def test_the_gate_for_real_devices_is_closed(self):
        g = self.device("GW-1")
        self.no(403, "PHYSICAL_DEVICES_BLOCKED", "admin-a", "POST", f"/devices/{g}/state", {"state": "IN_SERVICE", "reason": "please"})
        self.no(403, "PHYSICAL_DEVICES_BLOCKED", "user-a", "POST", f"/devices/{g}/keys", {})
        self.assertEqual(self.ok("user-a", "GET", "/overview")["physical_devices"], "BLOCKED")

    def test_nothing_simulated_in_an_ordinary_organization(self):
        for path, body in (("/devices", {"facility_id": self.fac, "origin": "SIMULATED", "role": "GATEWAY", "name": "x", "maker": "x", "model": "x", "serial": "x"}),
                           ("/points", {"facility_id": self.fac, "code": "X", "name": "x", "kind": "voltage", "unit": "V", "origin": "SIMULATED"}), ("/simulation", {"facility_id": self.fac})):
            self.no(403, "SIMULATION_ONLY_IN_DEMO", "user-a", "POST", path, body)

    def test_two_people_and_one_decision(self):
        with self.opened():
            g = self.device("GW-1", who="admin-a")
            r = self.client.post(f"{M}/devices/{g}/state", json={"state": "IN_SERVICE", "reason": "mine"}, headers=auth("admin-a"))
            self.assertEqual(r.status_code, 403)
            self.assertIn("Separation of duties", r.json()["detail"])
            g, _ = self.gateway("GW-2")
        p = self.ok("admin-a", "POST", "/points", {"facility_id": self.fac, "code": "P", "name": "P", "kind": "electricity_energy", "unit": "kWh", "origin": "PHYSICAL"})["id"]
        mine = self.ok("admin-a", "POST", f"/points/{p}/settings", {"valid_from": "2025-01-01T00:00:00Z", "device_id": g, "reason": "mine", "content": {"every_s": 900}})["id"]
        self.assertEqual(self.client.post(f"{M}/settings/{mine}/decision", json={"approve": True, "comment": "mine"}, headers=auth("admin-a")).status_code, 403)
        s = self.setting(p, g)
        self.assertEqual(self.client.post(f"{M}/settings/{s}/decision", json={"approve": True, "comment": "me"}, headers=auth("contrib-a")).status_code, 403)
        self.ok("admin-a", "POST", f"/settings/{s}/decision", {"approve": False, "comment": "ratio is missing"})
        self.no(409, "ALREADY_DECIDED", "admin-a", "POST", f"/settings/{s}/decision", {"approve": True, "comment": "changed my mind"})
        self.assertEqual([x["state"] for x in self.ok("user-a", "GET", f"/points/{p}")["settings"]], ["REJECTED", "WAITING"])

    def test_what_does_not_fit_is_refused(self):
        with self.opened():
            g, _ = self.gateway()
        a, b = self.point("A", g), None
        b = self.point("B", g, a)
        c = self.point("C", g, b)
        body = lambda **more: {"valid_from": "2025-06-01T00:00:00Z", "device_id": g, "reason": "try", "content": {"every_s": 900}, **more}
        self.no(422, "METERS_IN_A_CIRCLE", "contrib-a", "POST", f"/points/{a}/settings", body(parent_id=c))
        self.no(422, "METERS_IN_A_CIRCLE", "contrib-a", "POST", f"/points/{a}/settings", body(parent_id=a))
        v = self.point("V", g, kind="voltage", unit="V")
        self.no(422, "PARENT_DOES_NOT_FIT", "contrib-a", "POST", f"/points/{b}/settings", body(parent_id=v))
        self.no(422, "SETTING_DOES_NOT_FIT", "contrib-a", "POST", f"/points/{v}/settings", body(content={"every_s": 60, "digits": 6}))
        self.no(422, "NOT_A_NUMBER", "contrib-a", "POST", f"/points/{a}/settings", body(content={"every_s": 60, "ratio": "0"}))
        self.no(422, "TIME_WITHOUT_ZONE", "contrib-a", "POST", f"/points/{a}/settings", body(valid_from="2025-06-01T00:00:00"))
        old = self.setting(a, g, since="2024-01-01T00:00:00Z")
        self.no(409, "SETTING_IS_OLDER", "admin-a", "POST", f"/settings/{old}/decision", {"approve": True, "comment": "the past"})
        self.no(422, "UNIT_NOT_PERMITTED", "contrib-a", "POST", "/points", {"facility_id": self.fac, "code": "Q", "name": "q", "kind": "voltage", "unit": "kWh", "origin": "PHYSICAL"})
        self.no(409, "CODE_EXISTS", "contrib-a", "POST", "/points", {"facility_id": self.fac, "code": "A", "name": "q", "kind": "voltage", "unit": "V", "origin": "PHYSICAL"})

    def test_a_circle_that_two_waiting_settings_would_close(self):
        with self.opened():
            g, _ = self.gateway()
        a, b = self.point("A", g), self.point("B", g)
        first, second = self.setting(a, g, b, "2025-02-01T00:00:00Z"), self.setting(b, g, a, "2025-02-01T00:00:00Z")
        self.ok("admin-a", "POST", f"/settings/{first}/decision", {"approve": True, "comment": "one"})
        self.no(422, "METERS_IN_A_CIRCLE", "admin-a", "POST", f"/settings/{second}/decision", {"approve": True, "comment": "two"})

    def test_a_key_is_shown_once_and_never_again(self):
        with self.opened():
            g, key = self.gateway()
            self.ok("user-a", "POST", f"/devices/{g}/keys", {})
            self.no(409, "TOO_MANY_KEYS", "user-a", "POST", f"/devices/{g}/keys", {})
            self.assertEqual(self.client.post(f"{M}/devices/{g}/keys", json={}, headers=auth("contrib-a")).status_code, 403)
        with self.Session() as db:
            row = db.query(DeviceKey).filter_by(id=self.key_id).one()
            self.assertNotIn(key, str(vars(row)))
            digest = row.key_sha256
        seen = "".join(self.client.get(p, headers=auth("user-a")).text for p in (f"{M}/devices/{g}", f"{M}/overview", "/api/esg/audit-events?limit=200"))
        self.assertIn(key[-4:], seen)
        self.assertFalse(key in seen or digest in seen or key[8:20] in seen)


class Entrance(MeterCase):
    def setUp(self):
        super().setUp()
        with self.opened():
            self.g, self.key = self.gateway()
        self.p = self.point("MAIN", self.g)
        self.now = dt.datetime.now(UTC).replace(microsecond=0)

    def r(self, minutes=0, value="100.5", point="MAIN", unit="kWh", at=None):
        return point, at or (self.now - dt.timedelta(minutes=minutes)).isoformat(), value, unit

    def refused(self, status, code, response):
        self.assertEqual((response.status_code, response.headers.get("X-Error-Code")), (status, code), response.text)

    def test_only_a_usable_key_opens_and_every_refusal_looks_the_same(self):
        self.refused(401, "KEY_REFUSED", self.send("", [self.r()]))
        self.refused(401, "KEY_REFUSED", self.send("cbn_gw_" + "x" * 43, [self.r()]))
        self.refused(401, "KEY_REFUSED", self.client.post(f"{M}/readings", content=b"{}", headers=auth("user-a")))  # a person's token is no key
        self.assertEqual(self.client.get(f"{M}/overview", headers={"Authorization": f"Bearer {self.key}"}).status_code, 401)  # and a key is no person
        with self.Session() as db:
            db.query(DeviceKey).update({"expires_at": self.now - dt.timedelta(seconds=1)})
            db.commit()
        self.refused(401, "KEY_REFUSED", self.send(self.key, [self.r()]))
        with self.Session() as db:
            db.query(DeviceKey).update({"expires_at": self.now + dt.timedelta(days=1)})
            db.commit()
        self.assertEqual(self.send(self.key, [self.r()]).status_code, 200)
        self.ok("contrib-a", "POST", f"/devices/{self.g}/state", {"state": "PAUSED", "reason": "repair"})
        self.refused(403, "DEVICE_NOT_IN_SERVICE", self.send(self.key, [self.r(1)], "b2"))
        with self.opened():
            self.ok("admin-a", "POST", f"/devices/{self.g}/state", {"state": "IN_SERVICE", "reason": "back"})
        self.ok("user-a", "POST", f"/keys/{self.key_id}/revoke", {"reason": "lost"})
        self.refused(401, "KEY_REFUSED", self.send(self.key, [self.r(1)], "b2"))
        self.assertEqual(self.stored(), 1)

    def test_nothing_in_the_message_can_name_another_organization(self):
        """The same code exists in both; the key alone decides, whatever headers and fields say."""
        a = self.send(self.key, [self.r()], **{"X-Organization-Id": self.org_b, "X-Facility-Id": "other"}).json()
        self.assertEqual(a["stored"], 1)
        with self.Session() as db:
            self.assertEqual([(r.organization_id, r.origin) for r in db.query(Reading)], [(self.org_a, "PHYSICAL")])
        bad = self.send(self.key, [{"point": "MAIN", "at": self.now.isoformat(), "value": "1", "unit": "kWh", "organization_id": self.org_b}], "b2").json()
        self.assertEqual((bad["stored"], bad["refusals"][0]["code"]), (0, "MALFORMED"))

    def test_one_bad_reading_does_not_stop_the_others(self):
        later = self.point("LATER", self.g, since=(self.now - dt.timedelta(minutes=5)).isoformat())
        self.point("WAITS", self.g, approve=False)
        cases = [(self.r(1), None), (self.r(2, unit="MWh"), "WRONG_UNIT"), (self.r(3, value="abc"), "NOT_A_NUMBER"), (self.r(3, value="NaN"), "NOT_A_NUMBER"), (self.r(3, value="1e9"), "NOT_A_NUMBER"),
                 (self.r(point="NOBODY"), "UNKNOWN_POINT"), (self.r(point="WAITS"), "POINT_NOT_APPROVED"), (self.r(point="LATER", minutes=10), "POINT_NOT_APPROVED"), (self.r(point="LATER", minutes=1), None),
                 (self.r(at=self.now.replace(tzinfo=None).isoformat()), "TIME_WITHOUT_ZONE"), (self.r(at="yesterday"), "NOT_A_TIME"), (self.r(at="9999-12-31T23:59:59-14:00"), "NOT_A_TIME"),
                 (self.r(-6), "IN_THE_FUTURE"), (self.r(-4), None), (self.r(60 * 24 * 30 + 1), "TOO_OLD"), (self.r(1), None), (self.r(1, value="7"), "DIFFERENT_VALUE"),
                 ({"point": "MAIN", "at": self.now.isoformat(), "value": 5, "unit": "kWh"}, "MALFORMED"), ("text", "MALFORMED"),
                 (self.r(at=(self.now - dt.timedelta(minutes=9)).astimezone(dt.timezone(dt.timedelta(hours=6))).isoformat()), None)]
        a = self.send(self.key, [c for c, _ in cases]).json()
        self.assertEqual({r["n"]: r["code"] for r in a["refusals"]}, {n: code for n, (_, code) in enumerate(cases) if code})
        self.assertEqual((a["received"], a["stored"], a["repeated"], a["refused"]), (len(cases), 4, 1, len(cases) - 5))
        self.assertTrue(later)

    def test_a_message_sent_again_changes_nothing_and_a_changed_one_is_reported(self):
        first = self.send(self.key, [self.r(1), self.r(2)]).json()
        again = self.send(self.key, [self.r(1), self.r(2)], sent=stamp(self.now + dt.timedelta(minutes=3))).json()
        self.assertEqual((first["result"], again["result"], again["stored"]), ("RECEIVED", "ALREADY_RECEIVED", 2))
        self.refused(409, "BATCH_CHANGED", self.send(self.key, [self.r(1), self.r(2, value="9")]))
        other = self.send(self.key, [self.r(2), self.r(1), self.r(3)], "b2").json()  # overlapping, in another order
        self.assertEqual((other["stored"], other["repeated"]), (1, 2))
        changed = self.send(self.key, [self.r(1, value="555")], "b3").json()
        self.assertEqual((changed["stored"], changed["refusals"][0]["code"], changed["refusals"][0]["sent"]), (0, "DIFFERENT_VALUE", "555"))
        with self.Session() as db:
            self.assertEqual({r.value for r in db.query(Reading)}, {"100.5"})
            self.assertEqual([e.action for e in db.query(MeterEvent).filter_by(subject="BATCH")], ["BATCH_CHANGED"])

    def test_a_message_that_is_no_message(self):
        for raw in (b"", b"[]", b"{}", b'{"readings": []}', b'{"readings": {}}', b"\xff\xfe", b"[" * 60000):
            self.refused(422, "MESSAGE_NOT_READABLE", self.send(self.key, [], raw=raw))
        self.refused(413, "TOO_MANY_READINGS", self.send(self.key, [self.r(i / 100) for i in range(1001)]))
        self.refused(413, "MESSAGE_TOO_LARGE", self.send(self.key, [], raw=b" " * (256 * 1024 + 1)))
        self.refused(422, "HEADERS_NEEDED", self.send(self.key, [self.r()], batch="a b"))
        self.refused(422, "HEADERS_NEEDED", self.send(self.key, [self.r()], sent="2026-13-45T00:00:00Z"))
        self.assertEqual((self.stored(), self.stored(ReadingBatch)), (0, 0))

    def test_too_many_messages_and_an_unreachable_database_ask_for_a_repeat(self):
        with mock.patch.dict(BUCKETS, {"readings": SlidingWindow(2)}):
            self.send(self.key, [self.r(1)], "a")
            self.send(self.key, [self.r(2)], "b")
            r = self.send(self.key, [self.r(3)], "c")
        self.refused(429, "TOO_MANY_MESSAGES", r)
        self.assertEqual(r.headers["Retry-After"], "60")
        with mock.patch.object(meter_entrance, "_store", side_effect=OperationalError("x", {}, Exception("server closed the connection"))):
            r = self.send(self.key, [self.r(3)], "c")
        self.refused(503, "TRY_AGAIN", r)
        self.assertNotIn("server closed", r.text)
        self.assertEqual(self.send(self.key, [self.r(3)], "c").json()["stored"], 1)

    def test_a_key_with_a_public_key_accepts_signed_messages_only(self):
        private = Ed25519PrivateKey.generate()
        with self.opened():
            g, key = self.gateway("GW-2", private.public_key().public_bytes_raw().hex())
        key_id = self.key_id
        self.point("SIGNED", g)
        body = json.dumps({"readings": [dict(zip(("point", "at", "value", "unit"), self.r(point="SIGNED")))]}).encode()
        go = lambda batch="s1", sent=stamp(self.now), signer=private, content=body, sign=True, signed_batch=None: self.send(key, [], batch, sent, content, **(
            {"X-Signature": meter_signature.sign(signer, key_id, signed_batch or batch, sent, body)} if sign else {}))
        self.refused(401, "SIGNATURE_MALFORMED", go(sign=False))
        self.refused(401, "SIGNATURE_BAD_SIGNATURE", go(signer=Ed25519PrivateKey.generate()))
        self.refused(401, "SIGNATURE_BAD_SIGNATURE", go(content=body.replace(b"100.5", b"900.5")))
        self.refused(401, "SIGNATURE_BAD_SIGNATURE", go(batch="s2", signed_batch="s1"))
        self.refused(401, "SIGNATURE_OUTSIDE_TIME_WINDOW", go(sent=stamp(self.now - dt.timedelta(minutes=30))))
        done = go()
        self.assertEqual((done.status_code, done.json()["grade"]), (200, "SIGNED_BY_REGISTERED_KEY"))
        self.refused(409, "SIGNATURE_REPLAYED", go())
        self.assertEqual(go(sent=stamp(self.now + dt.timedelta(seconds=5))).json()["result"], "ALREADY_RECEIVED")  # the honest repeat signs again
        self.refused(422, "NO_PUBLIC_KEY", self.send(self.key, [self.r()], **{"X-Signature": "0" * 128}))
        self.assertEqual(self.stored(), 1)

    def test_another_gateway_cannot_send_for_this_point(self):
        with self.opened():
            _, other = self.gateway("GW-2")
        self.assertEqual(self.send(other, [self.r()]).json()["refusals"][0]["code"], "POINT_NOT_APPROVED")

    @unittest.skipUnless(TEST_DB, "threads need a real database")
    def test_the_same_readings_from_many_messages_at_once_are_stored_once(self):
        answers, start = [], threading.Barrier(8)
        readings = [self.r(i) for i in range(200)]

        def go(n):
            start.wait()
            answers.append(self.send(self.key, readings if n % 2 else readings[::-1], f"same{n // 4}" if n < 4 else f"own{n}"))
        threads = [threading.Thread(target=go, args=(n,)) for n in range(8)]
        [t.start() for t in threads], [t.join() for t in threads]
        self.assertEqual({r.status_code for r in answers} - {200, 409}, set(), [r.text for r in answers])
        self.assertEqual(self.stored(), 200)
        with self.Session() as db:
            self.assertEqual(sum(b.stored for b in db.query(ReadingBatch)), 200)


class LedgerAndMeters(MeterCase):
    """A physical meter exists in these tests only. January 2025 is the period of the ledger tests."""

    def setUp(self):
        super().setUp()
        with self.opened():
            self.g = self.device("GW-1")
        self.start, self.end = dt.datetime(2024, 12, 31, 18, tzinfo=UTC), dt.datetime(2025, 1, 31, 18, tzinfo=UTC)  # January in Dhaka

    def fill(self, point, per_quarter="1.5", skip=(), start=None, end=None):
        """Past the entrance, which refuses readings older than 30 days."""
        start, end, value = start or self.start, end or self.end, Decimal(1000)
        with self.Session() as db:
            b = ReadingBatch(organization_id=self.org_a, device_id=self.g, origin="PHYSICAL", batch=f"fill-{point[:8]}-{start:%d%H}", grade="UNSIGNED", content_sha256="0", sent_at=start, received_at=end,
                             received=1, stored=1, repeated=0, refused=0, refusals=[])
            db.add(b)
            db.flush()
            rows, t, n = [], start, 0
            while t <= end:
                if n not in skip:
                    rows.append({"point_id": point, "at": t, "organization_id": self.org_a, "value": f"{value:f}", "origin": "PHYSICAL", "batch_id": b.id, "received_at": t})
                t, value, n = t + QUARTER, value + Decimal(per_quarter(t) if callable(per_quarter) else per_quarter), n + 1
            db.execute(Reading.__table__.insert(), rows)
            db.commit()

    def certificate(self, start="2024-06-01", end="2025-06-01", approve=True):
        with self.Session() as db:
            doc = EvidenceDocument(organization_id=self.org_a, facility_id=self.fac, document_type="other", origin="upload", status="UPLOADED", uploaded_by="contrib-a", sha256=f"{start}{approve}".ljust(64, "0"))
            db.add(doc)
            db.commit()
            doc = doc.id
        c = self.ok("contrib-a", "POST", f"/devices/{self.g}/calibrations", {"calibrated_on": start, "valid_until": end, "laboratory": "TEST laboratory", "certificate_no": "T-1", "evidence_id": doc,
                                                                            "uncertainty_pct": "1.0", "points": [{"reference": "10", "shown": "10.02"}]})["id"]
        if approve:
            self.no(409, "EVIDENCE_NOT_APPROVED", "admin-a", "POST", f"/calibrations/{c}/decision", {"approve": True, "comment": "seen the original"})
            with self.Session() as db:
                db.query(EvidenceDocument).filter_by(id=doc).update({"status": "APPROVED", "reviewed_by": "admin-a"})
                db.commit()
            self.ok("admin-a", "POST", f"/calibrations/{c}/decision", {"approve": True, "comment": "seen the original"})
        return c

    def draft(self, point, start="2025-01-01", end="2025-01-31"):
        return self.client.post(f"{M}/points/{point}/draft", json={"period_id": self.period, "start": start, "end": end}, headers=auth("contrib-a"))

    def test_a_calibrated_and_complete_meter_can_become_an_ordinary_draft(self):
        p = self.point("MAIN", self.g, meter_ref="GRID-1")
        self.fill(p)
        self.assertEqual(self.draft(p).headers["X-Error-Code"], "NOT_CALIBRATED")
        self.certificate(approve=False)
        self.assertEqual(self.draft(p).headers["X-Error-Code"], "NOT_CALIBRATED")  # a certificate nobody checked is none
        self.certificate()
        r = self.draft(p)
        self.assertEqual(r.status_code, 201, r.text)
        rec = r.json()
        self.assertEqual((rec["status"], Decimal(rec["quantity"]), rec["meter_ref"], rec["meter_point_id"], rec["created_by"], rec["data_quality"]),
                         ("DRAFT", Decimal("1.5") * 96 * 31, "GRID-1", p, "contrib-a", "metered"))
        self.assertIsNone(rec["reviewed_by"])
        self.assertEqual(self.draft(p).json()["id"], rec["id"])  # asked twice, written once

    def test_what_is_not_measured_is_not_filled_in(self):
        p = self.point("MAIN", self.g)
        self.certificate()
        self.fill(p, skip=range(100, 110))
        get = lambda step: self.ok("user-a", "GET", f"/points/{p}/report?start=2025-01-01&end=2025-01-31&step={step}")
        r = get("day")
        self.assertEqual(r["finding_counts"], {"MISSING": 1})
        # The counter still tells the sum of a day and a month that contain the whole gap. It does not tell the hours inside it.
        self.assertEqual((r["summary"]["total"], {x["amount"] for x in r["parts"]}), ("4464.000000", {"144.000000"}))
        hours = get("hour")["parts"]
        self.assertEqual([(i, x["amount"], x["reason"]) for i, x in enumerate(hours) if x["share"] < 1], [(24, "4.500000", "GAP"), (25, None, "GAP"), (26, None, "GAP"), (27, "3.000000", "GAP")])
        self.fill(self.point("OTHER", self.g), end=self.start + dt.timedelta(days=20))
        other = self.client.get(f"{M}/overview", headers=auth("user-a")).json()["points"][1]["id"]
        self.assertEqual(self.draft(other).headers["X-Error-Code"], "NOT_FULLY_MEASURED")

    def test_the_experimental_rule_answers_for_itself_and_no_figure_waits_for_it(self):
        begin, odd = self.start - dt.timedelta(weeks=16), dt.datetime(2025, 1, 15, 4, tzinfo=UTC)  # a Wednesday, 10:00 in Dhaka

        def used(t):
            local = t + dt.timedelta(hours=6)
            return ("25" if local.weekday() != 4 and 8 <= local.hour < 20 else "5") if not odd <= t < odd + dt.timedelta(hours=6) else "50"
        ask = lambda p, what, who="user-a", days="start=2025-01-10&end=2025-01-20": self.client.get(f"{M}/points/{p}/{what}?{days}", headers=auth(who))
        calendar = {"days_off": [4], "opens": 8, "closes": 20, "digits": 9, "most": "1000"}
        off = self.point("OFF", self.g, since="2024-08-01T00:00:00Z", **calendar)
        on = self.point("ON", self.g, since="2024-08-01T00:00:00Z", unusual=True, **calendar)
        self.fill(off, used, start=begin), self.fill(on, used, start=begin)
        with mock.patch.object(meter_views.mf, "unusual", side_effect=AssertionError("asked")):
            self.assertEqual((ask(off, "unusual").json()["flags"], ask(off, "unusual").json()["unusual"]), ([], None))
            self.assertEqual(ask(on, "report").json()["flags"], [])  # switched on, and still not part of the report
        a = ask(on, "unusual").json()
        self.assertTrue(a["unusual"]["tested"] and a["unusual"]["judges"], a)
        self.assertEqual([(f["rule"], f["direction"], f["experimental"]) for f in a["flags"]], [("UNUSUAL", "HIGH", True)])
        self.assertTrue(dt.datetime.fromisoformat(a["flags"][0]["start"]) < odd + dt.timedelta(hours=6) and dt.datetime.fromisoformat(a["flags"][0]["end"]) > odd)
        self.assertEqual(ask(on, "unusual", days="start=2025-01-14&end=2025-01-16").json()["flags"], a["flags"])  # whatever days are shown
        self.assertEqual(ask(on, "unusual", days="start=2025-01-20&end=2025-01-22").json()["flags"], [])
        self.assertEqual(ask(on, "unusual", days="start=2099-01-01&end=2099-01-02").json()["unusual"], None)
        self.assertEqual(ask(on, "unusual", days="start=2020-01-01&end=2025-01-02").status_code, 422)
        self.assertEqual(ask(on, "unusual", "user-b").status_code, 404)

    def test_a_meter_behind_another_is_no_supply_and_the_statement_does_not_help(self):
        main = self.point("MAIN", self.g, meter_ref="GRID-1")
        sub = self.point("HALL", self.g, main, meter_ref="HALL-2")
        self.certificate()
        self.fill(sub)
        self.assertEqual(self.draft(sub).headers["X-Error-Code"], "NOT_A_SUPPLY_METER")
        self.activity(quantity="12000", meter_ref="GRID-1")
        r = self.activity(quantity="5000", meter_ref="HALL-2", separate_supply=True)
        self.assertEqual((r.status_code, r.headers["X-Error-Code"]), (409, "METER_BEHIND_OTHER"))
        self.assertEqual(self.activity(quantity="5000", meter_ref="GRID-2", separate_supply=True).status_code, 200)  # another real connection

    def test_the_bill_stays_the_source_and_the_meter_stands_beside_it(self):
        p = self.point("MAIN", self.g, meter_ref="GRID-1", ratio="1")
        self.certificate()
        self.fill(p)  # 4,464 kWh
        for quantity, pct, verdict in (("4500", 1, "AGREES"), ("6000", 1, "DIFFERS"), ("4500", None, "NO_JUDGEMENT")):
            i = self.activity(quantity=quantity, meter_ref="GRID-1", uncertainty_pct=pct).json()["id"]
            self.post("contrib-a", f"/activities/{i}/submit")
            self.call("POST", "admin-a", f"/activities/{i}/approve")
            item, = self.ok("user-a", "GET", "/bills")["items"]
            self.assertEqual((item["verdict"], Decimal(item["bill"]), Decimal(item["meter"])), (verdict, Decimal(quantity), Decimal(4464)))
            with self.Session() as db:
                from esg_rag.ledger_models import ActivityRecord
                self.assertEqual([Decimal(r.quantity) for r in db.query(ActivityRecord).filter_by(status="APPROVED")], [Decimal(quantity)])  # unchanged
                db.query(ActivityRecord).delete()
                db.commit()

    def test_the_parts_and_the_whole(self):
        main = self.point("MAIN", self.g)
        a, b = self.point("A", self.g, main), self.point("B", self.g, main)
        self.fill(main, "10"), self.fill(a, "6"), self.fill(b, "3")
        get = lambda: self.ok("user-a", "GET", f"/balance?facility_id={self.fac}&start=2025-01-01&end=2025-01-31")["items"]
        item, = get()
        self.assertEqual((item["verdict"], Decimal(item["rest"])), ("REST_NOT_MEASURED_SEPARATELY", Decimal(96 * 31)))
        c = self.point("C", self.g, main)
        self.assertEqual(get()[0]["verdict"], "NOT_COMPARABLE")  # C has no reading: nobody knows
        self.fill(c, "2")
        self.assertEqual(get()[0]["verdict"], "PARTS_EXCEED_WHOLE")

    def test_a_new_ratio_counts_from_its_day_and_the_past_keeps_its_own(self):
        p = self.point("MAIN", self.g, ratio="10")
        self.fill(p, "1")
        s = self.setting(p, self.g, since="2025-01-15T18:00:00Z", ratio="20")
        report = lambda: [x["amount"] for x in self.ok("user-a", "GET", f"/points/{p}/report?start=2025-01-15&end=2025-01-16&step=day")["parts"]]
        self.assertEqual(report(), ["960.000000", "960.000000"])  # proposed is not approved
        self.ok("admin-a", "POST", f"/settings/{s}/decision", {"approve": True, "comment": "seen the plate"})
        self.assertEqual(report(), ["960.000000", "1920.000000"])


class Simulation(MeterCase):
    """The invented factory in a demonstration workspace: what the platform says is compared with what is known exactly."""

    def setUp(self):
        super().setUp()
        for patch in (mock.patch.dict(os.environ, {"ESG_ACCESS_MODE": "isolated_demo", "ESG_DEMO_RUNTIME": "offline_local"}),
                      mock.patch.object(demo, "_demo_session_limiter", SlidingWindow(limit=100, seconds=60.0))):
            patch.start()
            self.addCleanup(patch.stop)
        self.session = self.client.post("/api/esg/demo/session").json()
        self.as_ = lambda person: {"Authorization": f"Bearer {self.session['personas'][person]['token']}"}
        self.site = self.client.get("/api/esg/facilities", headers=self.as_("contributor")).json()["items"][0]["id"]
        r = self.client.post(f"{M}/simulation", json={"facility_id": self.site}, headers=self.as_("contributor"))
        self.assertEqual(r.status_code, 201, r.text)
        self.made = r.json()

    def get(self, path, person="contributor"):
        r = self.client.get(M + path, headers=self.as_(person))
        self.assertEqual(r.status_code, 200, r.text)
        return r.json()

    def test_everything(self):
        """One long test, because the factory takes a moment to load."""
        m = self.made
        self.assertEqual(m["refused"], 0)
        with self.subTest("the same seed gives the same digits"):
            a, b, c = (sim.produce(dt.datetime(2026, 3, 1, tzinfo=UTC), 400, seed) for seed in (1, 1, 2))
            self.assertEqual((a.readings, a.truth), (b.readings, b.truth))
            self.assertNotEqual(a.readings, c.readings)
        with self.subTest("a second time is refused"):
            self.assertEqual(self.client.post(f"{M}/simulation", json={"facility_id": self.site}, headers=self.as_("contributor")).headers["X-Error-Code"], "SIMULATION_EXISTS")
        with self.subTest("every answer says that it is simulated"):
            o = self.get("/overview")
            self.assertTrue(o["simulated_only"] and all(p["simulated"] and p["origin"] == "SIMULATED" for p in o["points"]))
            self.assertEqual({p["contact"] for p in o["points"]}, {"HEARD"})
        with self.Session() as db:
            batches = db.query(ReadingBatch).filter_by(organization_id=self.session["organization_id"]).all()
            self.assertEqual({b.grade for b in batches}, {"SIMULATED"})
            self.assertEqual(sum(b.stored for b in batches), m["stored"])
            times = [t for t, in db.query(Reading.at).filter_by(point_id=m["points"]["SIM-MAIN"]).order_by(Reading.at)]
        first = times[0].replace(tzinfo=UTC) if times[0].tzinfo is None else times[0]
        run = sim.produce(first, 28 * 96, 1)

        with self.subTest("the energy is exactly what the factory used"):
            zone = dt.timezone(dt.timedelta(hours=6))
            days = [(first + dt.timedelta(days=3)).astimezone(zone).date() + dt.timedelta(days=i) for i in range(18)]
            for code, i in m["points"].items():
                if not run.truth[code]:
                    continue
                for step in ("day", "hour"):
                    r = self.get(f"/points/{i}/report?start={days[0]}&end={days[-1]}&step={step}")
                    self.assertTrue(r["simulated"])
                    for part in r["parts"]:
                        a, b = dt.datetime.fromisoformat(part["start"]), dt.datetime.fromisoformat(part["end"])
                        self.assertEqual(part["share"], 1.0)
                        known, t = Decimal(0), a
                        while t < b:
                            known, t = known + run.truth[code][t], t + QUARTER
                        self.assertEqual(Decimal(part["amount"]), known, (code, part))
        with self.subTest("the balance: lighting and offices are the rest"):
            item, = self.get(f"/balance?facility_id={self.site}&start={days[0]}&end={days[-1]}")["items"]
            lines = ("SIM-LINE-A", "SIM-LINE-B", "SIM-COMPRESSOR")
            inside = [t for t in run.truth["SIM-MAIN"] if days[0] <= t.astimezone(zone).date() <= days[-1]]
            self.assertEqual(Decimal(item["rest"]), sum(run.truth["SIM-MAIN"][t] - sum(run.truth[c][t] for c in lines) for t in inside))
        with self.subTest("the planted faults are found, and nothing else opens an incident"):
            done = self.client.post(f"{M}/incidents/check", headers=self.as_("contributor"))
            self.assertEqual(done.status_code, 200, done.text)
            names = {i: c for c, i in m["points"].items()}
            seen = {(names.get(i["subject_id"], "GATEWAY"), i["rule"]) for i in self.get("/incidents")["items"]}
            self.assertEqual(seen, {("SIM-LINE-B", "AFTER_HOURS"), ("SIM-ROOM", "STUCK"), ("SIM-LINE-A", "IMPOSSIBLE")})
            gap = next(p for p in m["planted"] if p["fault"] == "GAP")
            found = [f for f in self.get(f"/points/{m['points']['SIM-MAIN']}/report?start={(first + dt.timedelta(days=22)).date()}&end={(first + dt.timedelta(days=28)).date()}&step=hour")["findings"]
                     if f["code"] == "MISSING" and f["start"] == gap["start"]]
            self.assertEqual([f["end"] for f in found], [gap["end"]])
            again = self.client.post(f"{M}/incidents/check", headers=self.as_("contributor")).json()
            self.assertEqual((again["new"], again["continued"]), (0, 3))
        with self.subTest("no way into the ledger"):
            period = self.client.get("/api/esg/periods", headers=self.as_("contributor")).json()["items"][0]["id"]
            r = self.client.post(f"{M}/points/{m['points']['SIM-MAIN']}/draft", json={"period_id": period, "start": str(days[0]), "end": str(days[0])}, headers=self.as_("contributor"))
            self.assertEqual((r.status_code, r.headers["X-Error-Code"]), (409, "SIMULATED_NEVER_IN_LEDGER"))
        with self.subTest("no certificate for what does not exist"):
            r = self.client.post(f"{M}/devices/{m['gateway_id']}/calibrations", headers=self.as_("contributor"), json={
                "calibrated_on": "2026-01-01", "valid_until": "2027-01-01", "laboratory": "x", "certificate_no": "x", "evidence_id": "x"})
            self.assertEqual(r.headers["X-Error-Code"], "SIMULATED_CANNOT_BE_CALIBRATED")
        with self.subTest("the demonstration can be put back"):
            r = self.client.post("/api/esg/demo/reset", headers=self.as_("owner"))
            self.assertIn(r.status_code, (200, 201), r.text)
            self.assertEqual(self.get("/overview")["points"], [])


class Incidents(MeterCase):
    def setUp(self):
        super().setUp()
        with self.opened():
            self.g, self.key = self.gateway()
        self.p = self.point("MAIN", self.g, every_s=60, high="50")
        self.now = dt.datetime.now(UTC).replace(microsecond=0)

    def hours(self, amount, n=5, batch="h"):
        value, rows = Decimal(1000), []
        for k in range(n * 60 + 1):
            rows.append(("MAIN", (self.now - dt.timedelta(minutes=n * 60 - k)).isoformat(), f"{value:.4f}", "kWh"))
            value += Decimal(amount) / 60
        self.assertEqual(self.send(self.key, rows, batch).json()["stored"], len(rows))

    def check(self, now=None):
        with self.ServiceSession() as db:
            from esg_rag import tenancy
            from esg_rag.auth import Principal
            tenancy.bind(db, user_sub="contrib-a")
            tenancy.enter(db, self.org_a)
            return meter_incidents.check(db, Principal("contrib-a", self.org_a, "data_contributor", False, False), now)

    def listed(self):
        return {i["rule"]: i for i in self.ok("user-a", "GET", "/incidents")["items"]}

    def test_the_life_of_an_incident(self):
        self.hours("80")
        self.assertEqual(self.check()["new"], 1)
        i = self.listed()["LIMIT"]
        self.assertEqual((i["state"], i["severity"], i["overdue"], i["simulated"]), ("DETECTED", "high", False, False))
        path = f"/incidents/{i['id']}"
        self.assertEqual(self.ok("contrib-a", "POST", path, {"action": "acknowledge"})["incident"]["state"], "OPEN")
        self.no(422, "NOT_A_MEMBER", "contrib-a", "POST", path, {"action": "investigate", "assigned_to": "user-b"})
        self.assertEqual(self.ok("contrib-a", "POST", path, {"action": "investigate", "assigned_to": "admin-a"})["incident"]["assigned_to"], "admin-a")
        self.no(422, "REASON_NEEDED", "contrib-a", "POST", path, {"action": "comment"})
        self.assertEqual(self.client.post(M + path, json={"action": "resolve", "comment": "ok", "outcome": "EXPECTED"}, headers=auth("contrib-a")).status_code, 403)
        self.no(422, "OUTCOME_NEEDED", "admin-a", "POST", path, {"action": "resolve", "comment": "a planned test run"})
        done = self.ok("admin-a", "POST", path, {"action": "resolve", "comment": "a planned test run", "outcome": "EXPECTED"})
        self.assertEqual((done["incident"]["state"], done["incident"]["closed_by"]), ("RESOLVED", "admin-a"))
        self.assertEqual([e["action"] for e in done["history"]], ["DETECTED", "OPEN", "INVESTIGATING", "RESOLVED"])
        self.assertEqual(self.check()["new"], 0)  # a person has decided about exactly these hours
        self.no(409, "INCIDENT_MOVED_ON", "contrib-a", "POST", path, {"action": "acknowledge"})
        self.assertEqual(self.ok("admin-a", "POST", path, {"action": "reopen", "comment": "it was not planned"})["incident"]["state"], "OPEN")

    def test_who_set_the_meter_up_does_not_close_its_incident(self):
        self.hours("80")
        self.check()
        path = f"/incidents/{self.listed()['LIMIT']['id']}"
        self.ok("admin-a", "POST", f"/points/{self.p}/settings", {"valid_from": self.now.isoformat(), "device_id": self.g, "reason": "another limit", "content": {"every_s": 60, "high": "90"}})
        r = self.client.post(M + path, json={"action": "dismiss", "comment": "my own work", "outcome": "EXPECTED"}, headers=auth("admin-a"))
        self.assertEqual(r.status_code, 403)
        self.assertIn("Separation of duties", r.json()["detail"])
        self.ok("user-a", "POST", path, {"action": "dismiss", "comment": "seen by somebody else", "outcome": "EXPECTED"})

    def test_a_silent_gateway_is_one_incident_and_overdue_is_said(self):
        for n in range(5):
            self.point(f"P{n}", self.g, kind="voltage", unit="V", every_s=60)
        self.hours("10")
        self.assertEqual(self.check(self.now + dt.timedelta(minutes=5))["new"], 0)
        self.assertEqual(self.check(self.now + dt.timedelta(hours=5))["new"], 1)
        self.assertEqual(set(self.listed()), {"GATEWAY_SILENT"})
        with self.Session() as db:
            db.query(Incident).update({"detected_at": self.now - dt.timedelta(days=2)})
            db.commit()
        self.assertTrue(self.listed()["GATEWAY_SILENT"]["overdue"])

    def test_attacks_and_changed_messages_become_incidents(self):
        self.hours("10")
        self.send(self.key, [("MAIN", self.now.isoformat(), "1", "kWh")], "h")
        self.check()
        self.assertEqual(set(self.listed()), {"BATCH_CHANGED"})

    def test_the_experimental_rule_opens_nothing(self):
        self.assertNotIn("UNUSUAL", meter_incidents.RULES)


if __name__ == "__main__":
    unittest.main()
