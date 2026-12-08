"""
Universal 5-Dimension Provenance Contract for CarbonOS backend APIs.

Models five independent dimensions:
- origin: live_observed | modeled | synthetic | demo_fixture | cached_snapshot | unavailable
- verification: externally_verified | internally_reviewed | draft_unverified | not_verifiable
- connectivity: connected | degraded | offline | unconfigured
- freshness: {observed_at, max_age_seconds, status: fresh | stale | unknown}
- lineage: {source_system, methodology, factor_version, evidence_ref}
"""
from datetime import datetime, timezone
from typing import Any, Dict, Optional

VALID_ORIGINS = frozenset({
    "live_observed",
    "modeled",
    "synthetic",
    "demo_fixture",
    "cached_snapshot",
    "unavailable",
})

VALID_VERIFICATIONS = frozenset({
    "externally_verified",
    "internally_reviewed",
    "draft_unverified",
    "not_verifiable",
})

VALID_CONNECTIVITY = frozenset({
    "connected",
    "degraded",
    "offline",
    "unconfigured",
})


def _parse_iso(ts: Optional[str]) -> Optional[datetime]:
    if not ts:
        return None
    try:
        cleaned = ts.replace("Z", "+00:00")
        dt = datetime.fromisoformat(cleaned)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)
    except ValueError:
        return None


def build_provenance(
    *,
    origin: str,
    verification: str = "draft_unverified",
    connectivity: str = "unconfigured",
    observed_at: Optional[str] = None,
    max_age_seconds: Optional[int] = 900,
    source_system: str = "carbonos-backend",
    methodology: Optional[str] = None,
    factor_version: Optional[str] = None,
    evidence_ref: Optional[str] = None,
    now: Optional[datetime] = None,
    strict: bool = False,
) -> Dict[str, Any]:
    """Build and enforce invariants on a 5-dimension provenance payload."""
    if origin not in VALID_ORIGINS:
        raise ValueError(f"Unsupported provenance origin: {origin!r}")
    if verification not in VALID_VERIFICATIONS:
        raise ValueError(f"Unsupported provenance verification state: {verification!r}")
    if connectivity not in VALID_CONNECTIVITY:
        raise ValueError(f"Unsupported provenance connectivity state: {connectivity!r}")

    if origin in {"synthetic", "demo_fixture", "unavailable"}:
        if strict and verification == "externally_verified":
            raise ValueError("Synthetic, demo, or unavailable records cannot be externally_verified")
        verification = "not_verifiable"

    if verification == "externally_verified" and not evidence_ref:
        if strict:
            raise ValueError("externally_verified requires an explicit evidence_ref")
        verification = "draft_unverified"

    if origin == "unavailable" and connectivity == "connected":
        if strict:
            raise ValueError("unavailable origin cannot report connected connectivity")
        connectivity = "offline"

    now_dt = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
    parsed_obs = _parse_iso(observed_at)
    if parsed_obs is None:
        freshness_status = "unknown"
        iso_obs = None
    else:
        iso_obs = parsed_obs.isoformat().replace("+00:00", "Z")
        age_s = max(0.0, (now_dt - parsed_obs).total_seconds())
        if max_age_seconds is not None and max_age_seconds > 0 and age_s > max_age_seconds:
            freshness_status = "stale"
        else:
            freshness_status = "fresh"

    can_display_live = (
        origin == "live_observed"
        and connectivity == "connected"
        and freshness_status == "fresh"
    )
    vvb_eligible = (
        origin not in {"synthetic", "demo_fixture", "unavailable"}
        and verification != "not_verifiable"
    )

    return {
        "origin": origin,
        "verification": verification,
        "connectivity": connectivity,
        "freshness": {
            "observed_at": iso_obs,
            "max_age_seconds": max_age_seconds,
            "status": freshness_status,
        },
        "lineage": {
            "source_system": source_system,
            "methodology": methodology,
            "factor_version": factor_version,
            "evidence_ref": evidence_ref,
        },
        "can_display_live_badge": can_display_live,
        "vvb_eligible": vvb_eligible,
    }
