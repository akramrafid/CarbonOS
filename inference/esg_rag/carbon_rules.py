"""
A project against the published conditions of a methodology: what was stated, what has evidence, what is missing.

Three limits hold in every function here:
* No answer says that a project is eligible, additional or permanent. An outside body decides that.
* What nobody stated is a gap. It is never a yes, and a number that is missing is never zero.
* A methodology that is a proposal, has ended, or was not read here never leads to APPLICABLE.

Pure functions: no database, no clock. The caller says which evidence was accepted by a second person.
"""
import datetime as dt
import json
import math
from functools import lru_cache
from pathlib import Path

VERDICTS = ("APPLICABLE", "POTENTIALLY_APPLICABLE", "NOT_APPLICABLE", "INSUFFICIENT_EVIDENCE", "NOT_EVALUATED", "REQUIRES_SPECIALIST_REVIEW")
SHOWN, GAP, AGAINST, SPECIALIST = "SHOWN_WITH_EVIDENCE", "NOT_SHOWN", "CONTRADICTED", "SPECIALIST_NEEDED"


@lru_cache(maxsize=1)
def rules() -> dict:
    return json.loads((Path(__file__).resolve().parent / "carbon_rules.json").read_text(encoding="utf-8"))


def state_on(method, day: dt.date) -> str:
    """ACTIVE, PROPOSED, INACTIVE or NOT_YET on this day."""
    text = day.isoformat()
    for s in method["states"]:
        if (s["from"] is None or s["from"] <= text) and (s["until"] is None or text <= s["until"]):
            return s["state"]
    return "NOT_YET"


def _fits(expect, value) -> bool:
    if isinstance(expect, dict):
        return value <= expect["max"]
    return value is expect


def _answered(expect, value) -> bool:
    if isinstance(expect, dict):
        return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and value >= 0
    return isinstance(value, bool)


def assess(method, category, answers, day: dt.date) -> dict:
    """
    `answers`: {condition: {"value": bool or number, "evidence": accepted evidence exists, "specialist": a specialist's opinion was accepted}}.
    """
    if method is None:
        return {"verdict": "NOT_EVALUATED", "reasons": ["NO_METHOD_CHOSEN"], "conditions": []}
    state, lines = state_on(method, day), []
    for c in method["checks"]:
        a = answers.get(c["id"]) or {}
        value = a.get("value")
        if not _answered(c["expect"], value):
            result = GAP
        elif not _fits(c["expect"], value):
            result = AGAINST
        elif c.get("judgement") and not a.get("specialist"):
            result = SPECIALIST
        else:
            result = SHOWN if a.get("evidence") or a.get("specialist") else "STATED_ONLY"
        lines.append({"id": c["id"], "result": result, "value": value if result != GAP else None})
    found = {line["result"] for line in lines}
    if state != "ACTIVE":
        verdict, reasons = "NOT_APPLICABLE", [f"METHOD_{state}"]
    elif category not in method["categories"]:
        verdict, reasons = "NOT_APPLICABLE", ["METHOD_FOR_ANOTHER_CATEGORY"]
    elif AGAINST in found:
        verdict, reasons = "NOT_APPLICABLE", ["CONDITION_NOT_MET"]
    elif not method["text_read"]:
        verdict, reasons = "REQUIRES_SPECIALIST_REVIEW", ["METHOD_TEXT_NOT_READ"]
    elif found == {GAP}:
        verdict, reasons = "NOT_EVALUATED", ["NOTHING_STATED"]
    elif GAP in found:
        verdict, reasons = "INSUFFICIENT_EVIDENCE", ["CONDITIONS_NOT_STATED"]
    elif "STATED_ONLY" in found:
        verdict, reasons = "POTENTIALLY_APPLICABLE", ["STATEMENTS_WITHOUT_ACCEPTED_EVIDENCE"]
    elif SPECIALIST in found:
        verdict, reasons = "REQUIRES_SPECIALIST_REVIEW", ["CONDITIONS_NEED_JUDGEMENT"]
    else:
        verdict, reasons = "APPLICABLE", ["EVERY_CHECKED_CONDITION_HAS_EVIDENCE"]
    return {"verdict": verdict, "reasons": reasons, "conditions": lines, "method_state": state}


def additionality(method, facts) -> dict:
    """
    The steps that the methodology asks for (A6.4-STAN-METH-003, or its own section). `facts`: {step: {"supports": bool, "evidence": bool,
    "specialist": bool, "value": adoption rate in %, "index_different": a satellite index differs from its controls}}.

    The best answer is READY_FOR_OUTSIDE_REVIEW. A filled-in form is a statement, and a difference in a satellite index is an indication.
    """
    if method is None:
        return {"state": "NOT_EVALUATED", "steps": [], "decided_by": "OUTSIDE_BODY"}
    rule, lines = method["additionality"], []
    for step in rule["steps"]:
        choices = step if isinstance(step, list) else [step]
        results = [(name, _step(name, facts.get(name) or {}, rule)) for name in choices]
        order = (SHOWN, SPECIALIST, "STATED_ONLY", AGAINST, GAP)  # of two ways that are allowed, the one that got further
        name, result = min(results, key=lambda r: order.index(r[1]))
        lines.append({"step": name, "choices": choices, "result": result})
    found = {line["result"] for line in lines}
    if found == {GAP}:
        state = "NOT_EVALUATED"
    elif AGAINST in found:
        state = "CONTRADICTED"
    elif found == {SHOWN}:
        state = "REQUIRES_SPECIALIST_REVIEW" if rule.get("not_read") else "READY_FOR_OUTSIDE_REVIEW"
    elif found <= {SHOWN, SPECIALIST}:
        state = "REQUIRES_SPECIALIST_REVIEW"
    else:
        state = "EVIDENCE_GAPS"
    return {"state": state, "steps": lines, "decided_by": "OUTSIDE_BODY"}


def _step(name, fact, rule) -> str:
    supports = fact.get("supports")
    below, most = rule.get("common_practice_below"), rule.get("common_practice_max")
    if name == "COMMON_PRACTICE" and (below is not None or most is not None):  # the method sets a rate, so a "yes" without the rate is no answer
        value = fact.get("value")
        supports = None if not _answered({"max": 0}, value) else value < below if below is not None else value <= most
    if supports is None:
        return GAP
    if supports is False:
        return AGAINST
    if not fact.get("evidence"):
        return "STATED_ONLY"
    return SHOWN if fact.get("specialist") else SPECIALIST


def permanence(method, rating) -> dict:
    """
    Whether stored carbon can be lost again, and the share for the buffer when the official calculator was used and its file accepted.
    `rating`: {"internal", "external", "natural", "tool_version", "evidence"}. No figure is ever assumed.
    """
    r = rules()["permanence"]
    if method is None:
        return {"state": "NOT_EVALUATED", "buffer_pct": None, "reasons": ["NO_METHOD_CHOSEN"]}
    if method["permanence"] == "NONE":
        return {"state": "NO_STORAGE", "buffer_pct": None, "reasons": ["NOTHING_IS_STORED"], "source": r["not_subject"]["source"]}
    if method["permanence"] == "METHOD":
        return {"state": "REQUIRES_SPECIALIST_REVIEW", "buffer_pct": None, "reasons": ["METHOD_HAS_OWN_RULE"]}
    t = r["rating"]
    parts = [(rating or {}).get(k) for k in ("internal", "external", "natural")]
    if any(not _answered({"max": 0}, p) for p in parts):
        return {"state": "INSUFFICIENT_EVIDENCE", "buffer_pct": None, "reasons": ["NO_RATING"], "source": t["source"]}
    total = math.ceil(round(sum(parts), 9))
    reasons = [code for code, value, limit in (("INTERNAL_RISK_TOO_HIGH", parts[0], t["internal_max"]), ("EXTERNAL_RISK_TOO_HIGH", parts[1], t["external_max"]),
                                               ("NATURAL_RISK_TOO_HIGH", parts[2], t["natural_max"]), ("OVERALL_RISK_TOO_HIGH", total, t["overall_max"])) if value > limit]
    if reasons:
        return {"state": "RISK_TOO_HIGH", "buffer_pct": None, "reasons": reasons, "source": t["source"]}
    if rating.get("tool_version") != t["tool_version"]:
        return {"state": "INSUFFICIENT_EVIDENCE", "buffer_pct": None, "reasons": ["RATING_FROM_ANOTHER_VERSION"], "source": t["source"]}
    if not rating.get("evidence"):
        return {"state": "INSUFFICIENT_EVIDENCE", "buffer_pct": None, "reasons": ["RATING_WITHOUT_ACCEPTED_FILE"], "source": t["source"]}
    return {"state": "RATED_BY_OFFICIAL_TOOL", "buffer_pct": max(t["minimum"], total), "reasons": [], "source": t["source"]}


def _years_later(day: dt.date, years: int) -> dt.date:
    try:
        return day.replace(year=day.year + years)
    except ValueError:  # 29 February
        return day.replace(year=day.year + years, day=28)


def deadlines(category, start: dt.date, today: dt.date) -> list:
    """The time limits of the VCS programme after the start of a project. For information: another programme has other limits."""
    r = rules()["deadlines"]
    if category in r["afolu_validation_years"]:
        steps = [("LISTING", r["afolu_listing_years"]), ("VALIDATION", r["afolu_validation_years"][category])]
    else:
        steps = [("VALIDATION", r["non_afolu_validation_years"])]
    return [{"step": s, "until": (until := _years_later(start, years)).isoformat(), "passed": today > until} for s, years in steps]
