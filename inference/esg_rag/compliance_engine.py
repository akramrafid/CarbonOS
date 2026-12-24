"""
Which disclosures may apply, what supports them and what is missing. Pure and deterministic: the same facts give the same answer.

It never says that an organization complies. A requirement is SUPPORTED when every piece of information this workspace knows to
look for is there and a second person has looked at it. Whether that satisfies a standard or a law is a person's judgement.
"""
import datetime as dt
import json
from functools import lru_cache
from pathlib import Path

CLASSES = ("SUPPORTED", "PARTLY_SUPPORTED", "MISSING_EVIDENCE", "HUMAN_INTERPRETATION", "NOT_APPLICABLE", "SOURCE_NOT_VERIFIED",
           "CALCULATION_BLOCKED", "OUTSIDE_CAPABILITY")
APPLICABILITY = ("APPLICABLE", "NOT_APPLICABLE", "UNDETERMINED", "NOT_EVALUATED")
HERE = Path(__file__).resolve().parent


@lru_cache(maxsize=1)
def catalogue() -> dict:
    sources, rest = (json.loads((HERE / f"compliance_{n}.json").read_text(encoding="utf-8")) for n in ("sources", "requirements"))
    return {**rest, "sources": {s["id"]: s for s in sources["sources"]}, "registry": {k: v for k, v in sources.items() if k != "sources"},
            "by_framework": {f["id"]: {**f, "requirements": [r for r in rest["requirements"] if r["framework"] == f["id"]]} for f in rest["frameworks"]}}


def _day(v):
    return v if isinstance(v, dt.date) or not v else dt.date.fromisoformat(str(v))


def timing(framework: dict, period, publication_date) -> dict:
    """Is this version in force for the report? GRI counts from the publication date, IFRS from the start of the period."""
    day = {"PUBLICATION": _day(publication_date), "PERIOD_START": _day(period and period["start_date"]), "PERIOD_END": _day(period and period["end_date"])}[framework["timing"]]
    if day is None:
        return {"state": "DATE_MISSING", "by": framework["timing"]}
    start, end = _day(framework["start"]), _day(framework["end"])
    state = "ENDED" if end and day > end else "IN_FORCE" if not start or day >= start else "EARLY_USE" if framework["early_use"] else "NOT_YET"
    return {"state": state, "by": framework["timing"], "date": str(day), "start": framework["start"], "end": framework["end"]}


def bd_categories(processes: dict) -> dict:
    """Entries of Schedule 1 of the Environment Conservation Rules 2023 that match the processes a factory states."""
    found, order = [], ("GREEN", "YELLOW", "ORANGE", "RED")
    for c in catalogue()["bd_categories"]:
        if c["process"] not in processes:
            continue
        v = processes[c["process"]]
        if c["unit"] is None or v is not None and v > c["above"] and (c["up_to"] is None or v <= c["up_to"]):
            found.append({**c, "value": v})
    unlisted = sorted(p for p in processes if p not in {f["process"] for f in found})
    return {"matches": found, "highest": max((f["category"] for f in found), key=order.index, default=None), "unlisted": unlisted}


def _document(kind, documents, period) -> dict:
    """An approved document of this kind that covers the end of the period (a certificate) or any part of it (a bill)."""
    mine = [d for d in documents if d["type"] == kind]
    approved = [d for d in mine if d["status"] == "APPROVED"]
    end, start = _day(period["end_date"]), _day(period["start_date"])
    covers = lambda d: d["period_end"] and (_day(d["period_end"]) >= end if kind == "environmental_compliance" else _day(d["period_end"]) >= start and (not d["period_start"] or _day(d["period_start"]) <= end))
    good = [d for d in approved if covers(d)]
    if good:
        return {"state": "MET", "documents": [d["id"] for d in good], "valid_to": str(max(_day(d["period_end"]) for d in good))}
    if approved:
        dated = [d for d in approved if d["period_end"]]
        return {"state": "EXPIRED" if dated else "UNDATED", "documents": [d["id"] for d in approved], "valid_to": str(max(_day(d["period_end"]) for d in dated)) if dated else None}
    return {"state": "UNREVIEWED" if mine else "MISSING", "documents": [d["id"] for d in mine]}


def _need(need, ctx) -> dict:
    kind, key = need.split(":", 1)
    if kind == "ledger":
        return ctx["ledger"].get(key) or {"state": "MISSING"}
    if kind == "record":
        return ctx["records"].get(key) or {"state": "MISSING"}
    if kind == "document":
        return _document(key, ctx["documents"], ctx["period"])
    answer = ctx["answer"] or {}
    if not ((answer.get("fields") or {}).get(key) or "").strip():
        return {"state": "MISSING"}
    ids = [d for d in answer.get("documents") or []]
    known = {d["id"]: d for d in ctx["documents"]}
    if any(i in known and known[i]["status"] in ("REJECTED", "ARCHIVED", "SUPERSEDED") for i in ids):
        return {"state": "EXPIRED", "documents": ids}
    return {"state": "MET" if ctx["answer_review"] == "REVIEWED" else "UNREVIEWED", "documents": ids}


ACTION = {"MISSING": {"ledger": "RUN_CALCULATION", "document": "ADD_EVIDENCE", "entry": "ADD_ENTRY", "record": "ADD_RECORD"}, "BLOCKED": "FIX_CALCULATION",
          "PARTIAL": "COMPLETE_RECORDS", "EXPIRED": "RENEW_EVIDENCE", "UNDATED": "DATE_EVIDENCE", "UNREVIEWED": "SECOND_PERSON"}


def evaluate(req: dict, when: dict, ctx: dict) -> dict:
    """One requirement. ctx: {facts, profile_reviewed, period, ledger, documents, records, answer, answer_review}."""
    answer, facts = ctx["answer"] or {}, ctx["facts"]
    needs = [{"need": n, **_need(n, ctx)} for n in req["needs"]] if ctx["period"] else []
    missing = [n["need"] for n in needs if n["state"] != "MET"]
    valid = [n["valid_to"] for n in needs if n.get("valid_to")]
    out = {"id": req["id"], "needs": needs, "missing": missing, "valid_to": min(valid) if valid else None, "review": ctx["answer_review"] or "NOT_STARTED",
           "responsible": answer.get("responsible"), "justification": None}

    def say(applies, cls, action, **more):
        return {**out, "applicability": applies, "class": cls, "action": action, **more}
    if when["state"] == "DATE_MISSING" or not ctx["period"]:
        return say("NOT_EVALUATED", "HUMAN_INTERPRETATION", "SET_DATES")
    until = req.get("until")
    if when["state"] in ("ENDED", "NOT_YET") or until and _day(when["date"]) > _day(until):
        return say("NOT_APPLICABLE", "NOT_APPLICABLE", "NONE", justification={"code": when["state"], "date": when["date"], "start": when["start"], "end": when["end"]})
    unknown = [f for f, _, _ in req["when"] if facts.get(f) is None]
    against = [f for f, _, v in req["when"] if facts.get(f) is not None and facts[f] != v]
    if against:
        cls = "NOT_APPLICABLE" if ctx["profile_reviewed"] else "HUMAN_INTERPRETATION"
        return say("NOT_APPLICABLE" if ctx["profile_reviewed"] else "UNDETERMINED", cls, "NONE" if ctx["profile_reviewed"] else "REVIEW_PROFILE",
                   justification={"code": "FACT", "fact": against[0], "text": (ctx.get("fact_reasons") or {}).get(against[0])})
    if not req["verified"]:  # evidence is still listed, but the text it should answer has not been read
        return say("UNDETERMINED", "SOURCE_NOT_VERIFIED", "CHECK_SOURCE")
    if unknown:
        return say("UNDETERMINED", "HUMAN_INTERPRETATION", "ANSWER_PROFILE", justification={"code": "FACT_UNKNOWN", "fact": unknown[0], "text": None})
    if answer.get("applicability") == "NOT_APPLICABLE":
        done = ctx["answer_review"] == "REVIEWED"
        return say("NOT_APPLICABLE" if done else "UNDETERMINED", "NOT_APPLICABLE" if done else "HUMAN_INTERPRETATION", "NONE" if done else "SECOND_PERSON",
                   justification={"code": answer.get("omission") or "STATED", "text": answer.get("justification")})
    if not ctx["profile_reviewed"] and req["when"]:
        return say("UNDETERMINED", "HUMAN_INTERPRETATION", "REVIEW_PROFILE")
    if req.get("outside"):
        return say("APPLICABLE", "OUTSIDE_CAPABILITY", "QUALIFIED_PERSON")
    states = [n["state"] for n in needs]
    if not missing:
        return say("APPLICABLE", "SUPPORTED", "NONE")
    first = next(n for n in needs if n["state"] != "MET")
    action = ACTION[first["state"]]
    action = action if isinstance(action, str) else action[first["need"].split(":")[0]]
    if "BLOCKED" in states:
        return say("APPLICABLE", "CALCULATION_BLOCKED", "FIX_CALCULATION")
    if all(s == "MISSING" for s in states):
        return say("APPLICABLE", "MISSING_EVIDENCE", action)
    return say("APPLICABLE", "PARTLY_SUPPORTED", action)


def summary(rows) -> dict:
    count = {c: 0 for c in CLASSES}
    for r in rows:
        count[r["class"]] += 1
    return {"classes": count, "requirements": len(rows), "applicable": sum(r["applicability"] == "APPLICABLE" for r in rows),
            "open": sum(r["class"] in ("PARTLY_SUPPORTED", "MISSING_EVIDENCE", "HUMAN_INTERPRETATION", "SOURCE_NOT_VERIFIED", "CALCULATION_BLOCKED", "OUTSIDE_CAPABILITY") for r in rows)}
