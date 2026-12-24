"""
What is wrong or unclear in a supplier's answer. Pure functions: they find, a person decides.

A finding that is `blocking` stops acceptance. Nothing here changes a figure, and a claim stays a claim: a supplier's footprint
is shown as claimed until a reviewer has accepted it, and accepted never means verified.
"""
import datetime as dt

BLOCKING = ("ITEM_MISSING", "EVIDENCE_MISSING", "UNIT_DIFFERS", "PERIOD_OUTSIDE", "PERIOD_INVALID", "PERIODS_OVERLAP", "DUPLICATE", "BOUNDARY_DIFFERS",
            "METHOD_MISSING", "FACTOR_WITHOUT_SOURCE", "SHARE_MISSING", "ALLOCATION_UNCLEAR", "CONFLICT", "DOCUMENT_REVOKED", "AMOUNT_MISSING")
MASS = {"kg": 1.0, "t": 1000.0, "g": 0.001}
SAME_PCT = 1.0


def _day(v):
    return v if isinstance(v, dt.date) or v is None else dt.date.fromisoformat(str(v))


def check(request: dict, lines: list, documents: dict, accepted=()) -> list:
    """documents: {id: {period_start, period_end, revoked}} of what the supplier shared for this buyer. accepted: lines accepted earlier."""
    out = []
    find = lambda code, line=None, **more: out.append({"code": code, "blocking": code in BLOCKING, "line": line, **more})
    items = {i["code"]: i for i in request["items"]}
    start, end = _day(request["period_start"]), _day(request["period_end"])
    for code, item in items.items():
        if item.get("required", True) and not any(l["item"] == code for l in lines):
            find("ITEM_MISSING", item=code)
    spans = []
    for n, l in enumerate(lines, 1):
        item = items.get(l["item"])
        if item is None:
            find("ITEM_UNKNOWN", n, item=l["item"])
            continue
        amount = l.get("amount")
        if amount is None:
            find("AMOUNT_MISSING", n)
        if l.get("unit") != item["unit"]:
            find("UNIT_DIFFERS", n, asked=item["unit"], given=l.get("unit"))
        first, last = _day(l.get("period_start")), _day(l.get("period_end"))
        if not first or not last or last < first:
            find("PERIOD_INVALID", n)
            first = last = None
        elif first < start or last > end:
            find("PERIOD_OUTSIDE", n, period_start=str(first), period_end=str(last))
        if l.get("boundary") and request.get("boundary") and l["boundary"] != request["boundary"]:
            find("BOUNDARY_DIFFERS", n, asked=request["boundary"], given=l["boundary"])
        kg = l.get("emissions_kg")
        if kg is not None:
            if not l.get("methodology"):
                find("METHOD_MISSING", n)
            if not l.get("factor_source"):
                find("FACTOR_WITHOUT_SOURCE", n)
            if l.get("uncertainty_pct") is None:
                find("UNCERTAINTY_NOT_STATED", n)
            if l.get("verification") != "third_party":
                find("CLAIM_NOT_VERIFIED", n)
        if l.get("shared_site") and (not l.get("allocation_basis") or l.get("allocation_share_pct") is None):
            find("ALLOCATION_UNCLEAR", n)
        if l.get("joint_ownership") and l.get("ownership_share_pct") is None:
            find("SHARE_MISSING", n)
        given = [documents.get(d) for d in l.get("documents") or []]
        if any(d is None or d.get("revoked") for d in given):
            find("DOCUMENT_REVOKED", n)
        given = [d for d in given if d and not d.get("revoked")]
        if not given:
            find("EVIDENCE_MISSING", n)
        elif last and all(d.get("period_end") and _day(d["period_end"]) < first for d in given):
            find("DOCUMENT_OUTDATED", n)
        key = (l["item"], (l.get("facility") or "").strip().lower(), (l.get("product") or "").strip().lower())
        for m, other, a, b, value in spans:
            if other == key and first and a and first <= b and a <= last:
                find("DUPLICATE" if (a, b, value) == (first, last, amount) else "PERIODS_OVERLAP", n, other=m)
        spans.append((n, key, first, last, amount))
        for old in accepted:
            same = (old["item"], (old.get("facility") or "").strip().lower(), (old.get("product") or "").strip().lower()) == key
            if same and str(old.get("period_start")) == str(first) and str(old.get("period_end")) == str(last):
                for field in ("amount", "emissions_kg"):
                    x, y = old.get(field), l.get(field)
                    if None not in (x, y) and abs(x - y) > abs(x) * SAME_PCT / 100:
                        find("CONFLICT", n, field=field, earlier=x, now=y)
    rates = {}
    for n, l in enumerate(lines, 1):  # two statements about the same product that cannot both be right
        if l.get("emissions_kg") is not None and l.get("amount"):
            rates.setdefault((l["item"], (l.get("product") or "").strip().lower()), []).append((n, l["emissions_kg"] / l["amount"]))
    for found in rates.values():
        values = [v for _, v in found]
        if len(found) > 1 and min(values) > 0 and max(values) / min(values) > 3:
            find("RATES_DIFFER", found[-1][0], lowest=min(values), highest=max(values))
    return out


def quality(findings, lines) -> dict:
    """The state of the data in plain categories. No score: there is no scale that would make one."""
    blocking = {f["line"] for f in findings if f["blocking"]}
    open_ = {f["line"] for f in findings if not f["blocking"]} - blocking
    n = len(lines)
    return {"lines": n, "blocked": sum(1 for i in range(1, n + 1) if i in blocking), "with_remarks": sum(1 for i in range(1, n + 1) if i in open_),
            "clear": sum(1 for i in range(1, n + 1) if i not in blocking and i not in open_), "request_level": sum(1 for f in findings if f["line"] is None)}
