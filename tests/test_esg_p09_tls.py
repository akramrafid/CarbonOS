"""P09-R01: readings over an encrypted connection on this computer, with invented certificates. This shows that the client and the entrance
behave correctly. It is no test of a production server, of a real authority or of a real network."""
import datetime as dt
import json
import os
import socket
import ssl
import sys
import tempfile
import threading
import time
import traceback
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [os.path.dirname(__file__), str(ROOT / "integrations/gateway")]
from test_esg_p09_meters import UTC, MeterCase, stamp  # noqa: E402
import carbonos_gateway as cg  # noqa: E402
import uvicorn  # noqa: E402
from cryptography import x509  # noqa: E402
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey  # noqa: E402
from esg_rag import meter_signature  # noqa: E402
from esg_rag.meter_tables import MeterEvent, ReadingBatch  # noqa: E402
from tls_lab import DAY, Authority, Line  # noqa: E402


class TlsCase(MeterCase):
    demo_a = True

    def setUp(self):
        super().setUp()
        self.dir = Path(tempfile.mkdtemp(prefix="tls-"))
        self.ca, self.asked = Authority(self.dir), []

        async def counted(scope, receive, send):
            if scope["type"] == "http":
                self.asked.append(scope["scheme"])
            await self.app(scope, receive, send)
        self.counted = counted
        device = {"facility_id": self.fac, "origin": "SIMULATED", "role": "GATEWAY", "name": "G", "maker": "TEST", "model": "T", "serial": "G"}
        self.g = self.ok("contrib-a", "POST", "/devices", device)["id"]
        self.ok("admin-a", "POST", f"/devices/{self.g}/state", {"state": "IN_SERVICE", "reason": "simulated"})
        self.key_id, self.key = self.new_key()
        p = self.ok("contrib-a", "POST", "/points", {"facility_id": self.fac, "code": "MAIN", "name": "M", "kind": "electricity_energy", "unit": "kWh", "origin": "SIMULATED"})["id"]
        s = self.setting(p, self.g, every_s=60)
        self.ok("admin-a", "POST", f"/settings/{s}/decision", {"approve": True, "comment": "checked"})
        self.asked.clear()

    def new_key(self, public_key=None):
        k = self.ok("user-a", "POST", f"/devices/{self.g}/keys", {"days": 30, "public_key": public_key})
        return k["id"], k["key"]

    def serve(self, cert=None, port=0):
        """The same program as in service, with a certificate, on a port of this computer. Without its start-up step: the framework
        reads all routes again there, once for each of these new programs. That took more than 10 s in CI (25 December 2026, in UTC)."""
        certfile, keyfile = (cert or self.ca.server())[:2]
        return self._run(uvicorn.Config(self.counted, host="127.0.0.1", port=port, log_level="critical", lifespan="off", ssl_certfile=certfile, ssl_keyfile=keyfile))

    def _run(self, config):
        server, ended = uvicorn.Server(config), []

        def work():
            try:
                server.run()
            except BaseException:  # SystemExit too: a thread ends with it without a word
                ended.append(traceback.format_exc())
        thread = threading.Thread(target=work, daemon=True)
        thread.start()
        until = time.monotonic() + 10
        while not server.started and thread.is_alive() and time.monotonic() < until:
            time.sleep(0.01)
        if not server.started:  # say where it stands, or why it ended
            at = sys._current_frames().get(thread.ident)
            self.fail("the server did not start within 10 s:\n" + "".join(ended or (traceback.format_stack(at) if at else ["its thread has ended"])))

        def end():
            server.should_exit = server.force_exit = True
            thread.join(10)
        self.addCleanup(end)
        self.end = end
        return server.servers[0].sockets[0].getsockname()[1]

    def gateway(self, port, name="out", host="localhost", **options):
        return cg.Gateway(f"https://{host}:{port}", options.pop("key", self.key), self.dir / name, **{"ca": self.ca.file, "timeout": 5, **options})

    def readings(self, *minutes):
        now = dt.datetime.now(UTC).replace(microsecond=0)
        return [{"point": "MAIN", "at": (now - dt.timedelta(minutes=m)).isoformat(), "value": str(1000 - m), "unit": "kWh"} for m in minutes]

    def nothing_happened(self, gateway):
        self.assertEqual((self.asked, self.stored(), len(gateway.waiting())), ([], 0, 1))


class Certificates(TlsCase):
    def test_a_valid_certificate(self):
        port = self.serve()
        g = self.gateway(port)
        g.keep(self.readings(1, 2, 3))
        self.assertEqual(g.send_waiting(), {"sent": 1, "refused": 0, "problem": None})
        self.assertEqual((self.stored(), g.waiting(), self.asked), (3, [], ["https"]))
        with socket.create_connection(("127.0.0.1", port)) as s, g.tls.wrap_socket(s, server_hostname="localhost") as t:
            self.assertIn(t.version(), ("TLSv1.2", "TLSv1.3"))

    def refused(self, cert, words, **options):
        g = self.gateway(self.serve(cert), **options)
        g.keep(self.readings(1))
        self.assertRegex(g.send_waiting()["problem"], f"CERTIFICATE: .*{words}")
        self.nothing_happened(g)

    def test_expired(self):
        self.refused(self.ca.server(-3 * DAY, -DAY), "expired")

    def test_not_yet_valid(self):
        self.refused(self.ca.server(DAY, 2 * DAY), "not yet valid")

    def test_made_out_to_another_host(self):
        self.refused(self.ca.server(names=[x509.DNSName("readings.example.org")]), "[Hh]ostname mismatch")

    def test_an_authority_nobody_knows(self):
        self.refused(Authority(self.dir, "somebody else").server(), "unable to get local issuer|unable to verify")

    def test_the_same_name_does_not_make_it_the_same_authority(self):
        self.refused(Authority(self.dir).server(), "unable to|signature")

    def test_signed_by_itself(self):
        own = Authority(self.dir, "myself")
        key = self.dir / "own.key"
        from cryptography.hazmat.primitives import serialization as s
        key.write_bytes(own.key.private_bytes(s.Encoding.PEM, s.PrivateFormat.PKCS8, s.NoEncryption()))
        self.refused((own.file, str(key)), "self.signed")

    def test_the_authorities_of_the_operating_system_do_not_know_it(self):
        self.refused(None, "unable to|self.signed", ca=None)

    def test_a_revoked_certificate(self):
        cert = self.ca.server()
        self.refused(cert, "revoked", crl=self.ca.revoked(cert[2]))

    def test_a_list_without_this_certificate_lets_it_pass(self):
        g = self.gateway(self.serve(), crl=self.ca.revoked())
        g.keep(self.readings(1))
        self.assertEqual(g.send_waiting()["sent"], 1)


class OnTheWay(TlsCase):
    def test_who_listens_learns_nothing(self):
        line = Line(self.serve())
        self.addCleanup(line.close)
        g = self.gateway(line.port)
        g.keep(self.readings(1))
        self.assertEqual(g.send_waiting()["sent"], 1)
        heard = bytes(line.heard[0])
        self.assertGreater(len(heard), 500)
        for secret in (self.key.encode(), b"MAIN", b"kWh", b"Bearer", self.org_a.encode()):
            self.assertNotIn(secret, heard)
        # The same ear on a line without encryption, so that this test is known to be able to fail.
        plain = Line(self._run(uvicorn.Config(self.counted, host="127.0.0.1", port=0, log_level="critical", lifespan="off")))
        self.addCleanup(plain.close)
        with socket.create_connection(("127.0.0.1", plain.port)) as s:
            s.sendall(f"POST /api/esg/meters/readings HTTP/1.1\r\nHost: x\r\nAuthorization: Bearer {self.key}\r\nContent-Length: 0\r\nConnection: close\r\n\r\n".encode())
            s.recv(1000)
        self.assertIn(self.key.encode(), bytes(plain.heard[0]))

    def test_one_changed_byte(self):
        port = self.serve()

        def change(data, before):
            return data if before < 600 else data[:-20] + bytes([data[-20] ^ 1]) + data[-19:]
        line = Line(port, up=change)
        self.addCleanup(line.close)
        g = self.gateway(line.port)
        g.keep(self.readings(1))
        self.assertRegex(g.send_waiting()["problem"], "NO_ANSWER")
        self.nothing_happened(g)
        g.port = port  # without the one who changes things
        self.assertEqual((g.send_waiting()["sent"], self.stored()), (1, 1))

    def test_recorded_bytes_played_again(self):
        port = self.serve()
        line = Line(port)
        self.addCleanup(line.close)
        g = self.gateway(line.port)
        g.keep(self.readings(1))
        self.assertEqual(g.send_waiting()["sent"], 1)
        asked = len(self.asked)
        with socket.create_connection(("127.0.0.1", port), timeout=5) as s:
            s.sendall(bytes(line.heard[0]))
            try:
                while s.recv(65536):
                    pass
            except OSError:
                pass
        self.assertEqual((len(self.asked), self.stored(), self.stored(ReadingBatch)), (asked, 1, 1))

    def test_a_message_played_again_by_somebody_inside(self):
        """Somebody who can read the messages, for example on the gateway itself, sends one a second time."""
        private = Ed25519PrivateKey.generate()
        key_id, key = self.new_key(private.public_key().public_bytes_raw().hex())
        port, body, sent = self.serve(), json.dumps({"readings": self.readings(1)}).encode(), stamp()
        fixed = meter_signature.sign(private, key_id, "b-1", sent, body)
        clock = mock.Mock(timezone=dt.timezone)
        clock.datetime.now.return_value = dt.datetime.fromisoformat(sent)
        with mock.patch.object(cg, "dt", clock):  # the same second, so the very same message
            g = self.gateway(port, key=key, sign=lambda *_: fixed)
            self.assertEqual(g._send("b-1", body), (200, None))
            self.assertEqual(g._send("b-1", body), (409, "SIGNATURE_REPLAYED"))
            self.assertEqual(g._send("b-2", body), (401, "SIGNATURE_BAD_SIGNATURE"))
        self.assertEqual(self.stored(), 1)
        with self.Session() as db:
            self.assertEqual({a for a, in db.query(MeterEvent.action).filter(MeterEvent.subject == "BATCH")}, {"SIGNATURE_REPLAYED", "SIGNATURE_BAD_SIGNATURE"})

    def test_the_answer_is_lost(self):
        port = self.serve()
        line = Line(port, drop_answer=True)
        self.addCleanup(line.close)
        g = self.gateway(line.port)
        g.keep(self.readings(1, 2))
        self.assertRegex(g.send_waiting()["problem"], "NO_ANSWER")
        until = time.monotonic() + 5
        while not self.stored() and time.monotonic() < until:
            time.sleep(0.02)
        self.assertEqual((self.stored(), len(g.waiting())), (2, 1))  # it arrived, and the gateway does not know
        g.port = port
        self.assertEqual((g.send_waiting()["sent"], self.stored(), self.stored(ReadingBatch)), (1, 2, 1))

    def test_the_line_is_cut_in_the_middle_of_a_message(self):
        port = self.serve()
        line = Line(port, up=lambda data, before: data[:max(0, 20_000 - before)] or None)
        self.addCleanup(line.close)
        g = self.gateway(line.port)
        g.keep(self.readings(*range(1, 900)))
        self.assertRegex(g.send_waiting()["problem"], "NO_ANSWER")
        self.assertEqual((self.stored(), len(g.waiting())), (0, 1))
        g.port = port
        self.assertEqual((g.send_waiting()["sent"], self.stored()), (1, 899))

    def test_the_service_is_away_for_a_while(self):
        cert = self.ca.server()
        port = self.serve(cert)
        g = self.gateway(port)
        g.keep(self.readings(3))
        self.assertEqual(g.send_waiting()["sent"], 1)
        self.end()
        for m in (2, 1):
            g.keep(self.readings(m))
        self.assertRegex(g.send_waiting()["problem"], "NO_ANSWER: ConnectionRefusedError")
        self.serve(cert, port)
        self.assertEqual((g.send_waiting()["sent"], self.stored(), g.waiting()), (2, 3, []))


class Credentials(TlsCase):
    def test_a_revoked_key(self):
        g = self.gateway(self.serve())
        g.keep(self.readings(2))
        self.assertEqual(g.send_waiting()["sent"], 1)
        self.ok("user-a", "POST", f"/keys/{self.key_id}/revoke", {"reason": "lost"})
        g.keep(self.readings(1))
        self.assertEqual(g.send_waiting(), {"sent": 0, "refused": 0, "problem": "401 KEY_REFUSED"})
        self.assertEqual((self.stored(), len(g.waiting())), (1, 1))  # and the data are not lost
        g.key = self.new_key()[1]
        self.assertEqual((g.send_waiting()["sent"], self.stored()), (1, 2))

    def test_a_message_that_can_never_be_accepted_does_not_block_the_others(self):
        g = self.gateway(self.serve())
        (g.outbox / "0.json").write_bytes(b"not a message")
        g.keep(self.readings(1))
        self.assertEqual(g.send_waiting(), {"sent": 1, "refused": 1, "problem": None})
        self.assertEqual([f.name for f in (g.outbox / "refused").iterdir()], ["0.json"])


class NoWayAround(TlsCase):
    def test_the_gateway_speaks_https_only_and_to_this_computer_only(self):
        for url in ("http://localhost:8000", "https://readings.example.org", "ftp://localhost"):
            with self.assertRaises(ValueError):
                cg.Gateway(url, "k", self.dir / "x")
        self.assertTrue(cg.ONLY_THIS_COMPUTER)

    def test_old_versions_and_plain_text_get_no_answer(self):
        port = self.serve()
        old = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        old.check_hostname, old.verify_mode = False, ssl.CERT_NONE
        import warnings
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            old.minimum_version, old.maximum_version = ssl.TLSVersion.TLSv1, ssl.TLSVersion.TLSv1_1
        old.set_ciphers("DEFAULT:@SECLEVEL=0")
        with socket.create_connection(("127.0.0.1", port), timeout=5) as s, self.assertRaises(OSError):
            old.wrap_socket(s, server_hostname="localhost")
        with socket.create_connection(("127.0.0.1", port), timeout=5) as s:
            s.sendall(b"POST /api/esg/meters/readings HTTP/1.1\r\nHost: x\r\nContent-Length: 0\r\n\r\n")
            try:
                self.assertNotIn(b"HTTP/1.1", s.recv(1000))
            except OSError:
                pass
        self.assertEqual(self.asked, [])

    def test_in_production_the_entrance_refuses_an_open_line(self):
        body = [("MAIN", stamp(), "1", "kWh")]
        with mock.patch.dict(os.environ, {"ESG_ENV": "production"}):
            r = self.send(self.key, body)
            self.assertEqual((r.status_code, r.headers["X-Error-Code"]), (403, "HTTPS_NEEDED"))
            r = self.send(self.key, body, **{"X-Forwarded-Proto": "https"})  # a stranger says so; only a known proxy may
            self.assertEqual(r.status_code, 403)
            self.assertEqual(self.stored(), 0)
            self.assertNotEqual(self.gateway(self.serve())._send("b", json.dumps({"readings": self.readings(1)}).encode())[1], "HTTPS_NEEDED")
        self.assertEqual(self.send(self.key, body).status_code, 200)


del MeterCase, TlsCase

if __name__ == "__main__":
    unittest.main()
