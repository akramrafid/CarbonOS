"""What CarbonOS can and cannot do. inference/capabilities.json is the only source; the web app reads the same file."""
import json
from pathlib import Path

from fastapi import HTTPException

STATUSES = ("VERIFIED", "IMPLEMENTED_UNVERIFIED", "DEMONSTRATION", "EXPERIMENTAL", "BLOCKED", "UNAVAILABLE")
MODEL = json.loads((Path(__file__).resolve().parents[1] / "capabilities.json").read_text(encoding="utf-8"))
_BY_ID = {c["id"]: c for c in MODEL["capabilities"]}


def capability(capability_id: str) -> dict:
    """Status and plain-language note to attach to a response."""
    c = _BY_ID[capability_id]
    return {"capability": c["id"], "status": c["status"], "note": c["note_en"], "note_bn": c["note_bn"]}


def withdrawn(capability_id: str) -> HTTPException:
    """410 for an output that was withdrawn. Raise only for BLOCKED capabilities."""
    c = capability(capability_id)
    if c["status"] != "BLOCKED":
        raise ValueError(f"{capability_id} is {c['status']}, not BLOCKED")
    return HTTPException(410, {"code": "WITHDRAWN", **c, "message": c["note"]})
