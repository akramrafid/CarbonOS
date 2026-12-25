"""
From an image to a credit: which steps a site has taken, worked out from stored records. The answer for a credit is never yes.

A credit is issued by a registry after independent validation and verification. CarbonOS does neither, so no path through this
module returns an amount, and the best answer is that outside review could begin.
"""

STEPS = ("BOUNDARY", "LAND_RIGHTS", "METHODOLOGY", "OBSERVATIONS", "FIELD_PLOTS", "BIOMASS_MODEL", "STOCK_CHANGE", "COUNTERFACTUAL", "ADDITIONALITY", "LEAKAGE", "PERMANENCE", "INDEPENDENT_VERIFICATION", "REGISTRY_ISSUANCE")
OUTSIDE = ("INDEPENDENT_VERIFICATION", "REGISTRY_ISSUANCE")
WETLAND = ("MANGROVE", "WETLAND")


def evaluate(facts, methodologies) -> dict:
    """
    facts: ecosystem, conflicts, land_rights_document, observations (count of usable dates), seasons_comparable, field_plots (accepted),
    calibration, change, matching (results of the engines), statements {additionality, leakage, permanence: accepted document or None},
    methodology (id), verified (an EXTERNALLY_VERIFIED review exists), data_origin.
    """
    steps = {}

    def put(step, ok, *reasons):
        steps[step] = {"step": step, "state": "MET" if ok else "OUTSIDE" if step in OUTSIDE and not reasons else "MISSING", "reasons": [] if ok else list(reasons)}

    put("BOUNDARY", not facts.get("conflicts"), "OVERLAPS_ANOTHER_SITE")
    put("LAND_RIGHTS", bool(facts.get("land_rights_document")), "NO_ACCEPTED_DOCUMENT")
    m = methodologies.get(facts.get("methodology") or "")
    wrong = ("NO_METHODOLOGY_CHOSEN" if m is None else f"METHODOLOGY_{m['status']}" if m["status"] != "ACTIVE" else "METHODOLOGY_NOT_FOR_THIS_LAND" if facts.get("ecosystem") not in m["land"] else None)
    put("METHODOLOGY", wrong is None, wrong)
    put("OBSERVATIONS", facts.get("observations", 0) >= 2 and facts.get("seasons_comparable", False), "TWO_COMPARABLE_DATES_NEEDED")
    put("FIELD_PLOTS", facts.get("field_plots", 0) > 0, "NO_ACCEPTED_FIELD_PLOTS")
    c = facts.get("calibration") or {}
    put("BIOMASS_MODEL", c.get("status") == "TESTED" and c.get("coverage_state") == "COVERAGE_WITHIN_TOLERANCE", *(c.get("reasons") or ([c["coverage_state"]] if c.get("coverage_state") else ["NO_TESTED_MODEL"])))
    d = facts.get("change") or {}
    put("STOCK_CHANGE", d.get("status") == "CALCULATED" and d.get("different_from_zero") is True and d.get("change", 0) > 0 and d.get("correlation_known") is True, *(d.get("reasons") or ["NO_PROVEN_INCREASE"]))
    k = facts.get("matching") or {}
    put("COUNTERFACTUAL", k.get("status") == "CALCULATED" and k.get("different") is True and k.get("benchmark", 1) < 1, *(k.get("reasons") or ["NO_VALID_COMPARISON"]))
    for step in ("ADDITIONALITY", "LEAKAGE", "PERMANENCE"):
        put(step, bool((facts.get("statements") or {}).get(step.lower())), "NO_ACCEPTED_DOCUMENT")
    put("INDEPENDENT_VERIFICATION", bool(facts.get("verified")) and facts.get("data_origin") != "FICTIONAL_DEMONSTRATION")
    put("REGISTRY_ISSUANCE", False)
    own = [s for s in STEPS if s not in OUTSIDE]
    ready = all(steps[s]["state"] == "MET" for s in own)
    return {"status": "NOT_CREDITABLE", "creditable_tco2e": None, "ready_for_outside_review": ready, "met": sum(steps[s]["state"] == "MET" for s in STEPS), "steps": [steps[s] for s in STEPS]}
