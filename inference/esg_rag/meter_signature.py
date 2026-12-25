"""
Signed batches of meter readings: how a gateway shows that a message comes from the holder of its key and was not changed.

The gateway signs, with Ed25519 (RFC 8032), these five lines in UTF-8, joined by a line feed and without one at the end:

    CARBONOS-READINGS-1
    <key id>
    <batch number>
    <time of sending, RFC 3339 in UTC, for example 2026-03-01T06:00:00Z>
    <SHA-256 of the request body, 64 small hex digits>

The answer is one of the codes below. A repeat after a lost answer is signed again with a new time; the very same signature a
second time is a replay. A valid signature says who sent the bytes. It does not say that the meter measured correctly, that it is
the meter it claims to be, or that a real device exists: a simulated device can sign too, and stays simulated.

Only synthetic keys exist so far. Pure functions; the caller keeps the public keys and the signatures already used.
"""
import datetime as dt
import hashlib
import re
from typing import Callable

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey

VERSION = "CARBONOS-READINGS-1"
WINDOW = dt.timedelta(minutes=10)  # clock difference plus transport; an older backlog is sent, and signed, now
NAME = re.compile(r"[A-Za-z0-9._:-]{1,64}")  # no spaces or line feeds: nobody can shift the lines
TIME = re.compile(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ")

UNSIGNED, SIGNED, SIMULATED = "UNSIGNED", "SIGNED_BY_REGISTERED_KEY", "SIMULATED"


class SignatureRefused(ValueError):
    """MALFORMED, UNKNOWN_KEY, BAD_SIGNATURE, OUTSIDE_TIME_WINDOW or REPLAYED."""

    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def message(key_id: str, batch: str, sent_at: str, body: bytes) -> bytes:
    return "\n".join((VERSION, key_id, batch, sent_at, hashlib.sha256(body).hexdigest())).encode()


def sign(private_key: Ed25519PrivateKey, key_id: str, batch: str, sent_at: str, body: bytes) -> str:
    return private_key.sign(message(key_id, batch, sent_at, body)).hex()


def verify(signature: str, key_id: str, batch: str, sent_at: str, body: bytes, now: dt.datetime,
           public_key_of: Callable[[str], bytes | None], already_used: Callable[[str], bool]) -> str:
    """The fingerprint of the signature, to be kept by the caller as used, or SignatureRefused."""
    if not (re.fullmatch(r"[0-9a-f]{128}", signature or "") and NAME.fullmatch(key_id or "") and NAME.fullmatch(batch or "")
            and TIME.fullmatch(sent_at or "")):
        raise SignatureRefused("MALFORMED")
    try:
        sent = dt.datetime.fromisoformat(sent_at)
    except ValueError:
        raise SignatureRefused("MALFORMED") from None
    key = public_key_of(key_id)
    if key is None:
        raise SignatureRefused("UNKNOWN_KEY")
    try:
        Ed25519PublicKey.from_public_bytes(key).verify(bytes.fromhex(signature), message(key_id, batch, sent_at, body))
    except (InvalidSignature, ValueError):
        raise SignatureRefused("BAD_SIGNATURE") from None
    if abs(now - sent) > WINDOW:  # after the signature: a stranger learns nothing about clocks
        raise SignatureRefused("OUTSIDE_TIME_WINDOW")
    fingerprint = hashlib.sha256(bytes.fromhex(signature)).hexdigest()
    if already_used(fingerprint):
        raise SignatureRefused("REPLAYED")
    return fingerprint


def grade(origin: str, signed: bool) -> str:
    """What stands behind a reading. A simulated device is SIMULATED, however well it signs."""
    return SIMULATED if origin != "PHYSICAL" else SIGNED if signed else UNSIGNED
