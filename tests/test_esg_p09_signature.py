"""P09-R00-D: a signature is checked or it is not accepted. All keys are made here and thrown away."""
import datetime as dt
import os
import sys
import unittest

sys.path[:0] = [os.path.dirname(__file__), os.path.join(os.path.dirname(__file__), "..", "inference")]
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey  # noqa: E402
from esg_rag import meter_signature as ms  # noqa: E402

NOW = dt.datetime(2026, 3, 1, 6, 0, tzinfo=dt.timezone.utc)
AT = "2026-03-01T06:00:00Z"
BODY = b'{"readings":[{"value":"12.5"}]}'


class Signatures(unittest.TestCase):
    def setUp(self):
        self.key = Ed25519PrivateKey.from_private_bytes(bytes(range(32)))
        self.keys, self.used = {"gw-1": self.key.public_key().public_bytes_raw()}, set()

    def check(self, signature=None, key_id="gw-1", batch="b-1", sent_at=AT, body=BODY, now=NOW):
        signature = ms.sign(self.key, "gw-1", "b-1", AT, BODY) if signature is None else signature
        used = ms.verify(signature, key_id, batch, sent_at, body, now, self.keys.get, self.used.__contains__)
        self.used.add(used)
        return used

    def refused(self, code, **kw):
        with self.assertRaises(ms.SignatureRefused, msg=kw) as e:
            self.check(**kw)
        self.assertEqual(e.exception.code, code, kw)

    def test_the_message_is_written_down_byte_for_byte(self):
        """The contract for a gateway written by somebody else, with a fixed key and a fixed answer."""
        self.assertEqual(ms.message("gw-1", "b-1", AT, b""), b"CARBONOS-READINGS-1\ngw-1\nb-1\n2026-03-01T06:00:00Z\n"
                         b"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855")
        self.assertEqual(ms.sign(self.key, "gw-1", "b-1", AT, BODY), VECTOR)

    def test_a_good_signature_is_accepted_once(self):
        self.check()
        self.refused("REPLAYED")
        self.assertTrue(self.check(ms.sign(self.key, "gw-1", "b-1", "2026-03-01T06:00:01Z", BODY), sent_at="2026-03-01T06:00:01Z"))  # a repeat is signed again

    def test_every_changed_part_is_refused(self):
        self.refused("BAD_SIGNATURE", body=BODY + b" ")
        self.refused("BAD_SIGNATURE", body=BODY.replace(b"12.5", b"92.5"))
        self.refused("BAD_SIGNATURE", batch="b-2")
        self.refused("BAD_SIGNATURE", sent_at="2026-03-01T06:00:01Z")
        self.keys["gw-2"] = self.keys["gw-1"]
        self.refused("BAD_SIGNATURE", key_id="gw-2")  # the same key under another name
        self.keys["gw-1"] = Ed25519PrivateKey.generate().public_key().public_bytes_raw()
        self.refused("BAD_SIGNATURE")  # signed with a key that is no longer the registered one
        self.keys["gw-1"] = b"short"
        self.refused("BAD_SIGNATURE")
        good = ms.sign(self.key, "gw-1", "b-1", AT, BODY)
        self.refused("BAD_SIGNATURE", signature=("0" if good[0] != "0" else "1") + good[1:])

    def test_what_is_no_signature_is_malformed(self):
        for bad in ("not-a-signature", "", "AB" * 64, "ab" * 63, "ab" * 65, "ab" * 64 + "\n"):
            self.refused("MALFORMED", signature=bad)
        self.refused("MALFORMED", batch="b-1\nx")
        self.refused("MALFORMED", key_id="gw 1")
        for bad in ("2026-03-01T06:00:00", "2026-03-01T12:00:00+06:00", "2026-13-01T06:00:00Z", ""):
            self.refused("MALFORMED", sent_at=bad)

    def test_unknown_keys_and_old_messages(self):
        self.refused("UNKNOWN_KEY", key_id="gw-9")
        for seconds, ok in ((600, True), (601, False), (-600, True), (-601, False)):
            self.used.clear()
            now = NOW + dt.timedelta(seconds=seconds)
            self.check(now=now) if ok else self.refused("OUTSIDE_TIME_WINDOW", now=now)

    def test_a_simulated_device_stays_simulated(self):
        self.assertEqual([ms.grade(o, s) for o in ("PHYSICAL", "SIMULATED") for s in (True, False)], ["SIGNED_BY_REGISTERED_KEY", "UNSIGNED", "SIMULATED", "SIMULATED"])
        self.assertEqual(ms.grade("anything else", True), "SIMULATED")


VECTOR = "531f5bbb35de58a407fec3478910aa153a1abb97566dc57cbdd273cd74aaf27eec4af4209bab748a830d566ffc4a4f900242b887c3e877361bfde49aebd0da0d"

if __name__ == "__main__":
    unittest.main()
