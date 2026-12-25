"""
A small gateway, as an example and for tests. Python's standard library only.

It keeps every message in a folder until the service has confirmed it, and it speaks HTTPS only: the certificate must be valid, issued by a
known authority and made out to the host. A certificate problem is never "try without": the message stays in the folder.

Gate G00-B is closed. Until the owner opens it this program connects to this computer only (ONLY_THIS_COMPUTER).

The interface is described in docs/carbonos-v4/p09/09_INGESTION_INTERFACE.md.
"""
import datetime as dt
import http.client
import json
import os
import ssl
import uuid
from pathlib import Path
from urllib.parse import urlsplit

ONLY_THIS_COMPUTER = True
HERE = {"localhost", "127.0.0.1", "::1"}
PATH = "/api/esg/meters/readings"
LATER = {429, 503}         # nothing is wrong with the message
STOP = {401, 403}          # nothing is wrong with the message; a person must look at the key or the device


class Gateway:
    def __init__(self, url, key, outbox, ca=None, crl=None, sign=None, timeout=10):
        """`ca`: file with the authority that issued the certificate; otherwise those of the operating system. `crl`: file with revoked
        certificates; when it is given, a certificate without a valid list is refused. `sign(batch, sent_at, body)` gives X-Signature."""
        at = urlsplit(url)
        if at.scheme != "https":
            raise ValueError("Readings are sent with https only")
        if ONLY_THIS_COMPUTER and at.hostname not in HERE:
            raise ValueError("Connections to other computers are not released (gate G00-B)")
        self.host, self.port, self.key, self.sign, self.timeout = at.hostname, at.port or 443, key, sign, timeout
        self.tls = ssl.create_default_context(cafile=ca)  # checks the chain, the dates and the host name
        self.tls.minimum_version = ssl.TLSVersion.TLSv1_2
        if crl:
            self.tls.load_verify_locations(cafile=crl)
            self.tls.verify_flags |= ssl.VERIFY_CRL_CHECK_LEAF
        self.outbox = Path(outbox)
        (self.outbox / "refused").mkdir(parents=True, exist_ok=True)

    def keep(self, readings) -> str:
        """Store one message, completely or not at all. Its number stays the same however often it is sent."""
        batch = f"{dt.datetime.now(dt.timezone.utc):%Y%m%dT%H%M%S%f}-{uuid.uuid4().hex[:8]}"
        part = self.outbox / f"{batch}.part"
        with open(part, "wb") as f:
            f.write(json.dumps({"readings": readings}).encode())
            f.flush()
            os.fsync(f.fileno())
        part.rename(self.outbox / f"{batch}.json")
        return batch

    def waiting(self) -> list:
        return sorted(self.outbox.glob("*.json"))

    def send_waiting(self) -> dict:
        """Oldest first. Ends at the first message that cannot be delivered now. {"sent": n, "refused": n, "problem": None or what stopped it}"""
        out = {"sent": 0, "refused": 0, "problem": None}
        for file in self.waiting():
            try:
                status, code = self._send(file.stem, file.read_bytes())
            except ssl.SSLCertVerificationError as e:
                out["problem"] = f"CERTIFICATE: {e.verify_message}"
                return out
            except (OSError, http.client.HTTPException) as e:  # no answer: it may or may not have arrived, so the same one is sent again
                out["problem"] = f"NO_ANSWER: {type(e).__name__}"
                return out
            if status == 200:
                file.unlink()
                out["sent"] += 1
            elif status in LATER | STOP or status >= 500:
                out["problem"] = f"{status} {code or ''}".strip()
                return out
            else:  # this message will never be accepted; a person can look at it
                file.rename(self.outbox / "refused" / file.name)
                out["refused"] += 1
        return out

    def _send(self, batch, body):
        sent_at = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        headers = {"Authorization": f"Bearer {self.key}", "X-Batch": batch, "X-Sent-At": sent_at, "Content-Type": "application/json"}
        if self.sign:
            headers["X-Signature"] = self.sign(batch, sent_at, body)
        c = http.client.HTTPSConnection(self.host, self.port, timeout=self.timeout, context=self.tls)
        try:
            c.request("POST", PATH, body, headers)
            r = c.getresponse()
            r.read()
            return r.status, r.headers.get("X-Error-Code")
        finally:
            c.close()
