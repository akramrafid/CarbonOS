"""
"Why did Scope 2 emissions change this month?" answered from the ledger, for the Climate Copilot.

It reads stored calculation lines and compares two months or two reporting periods. Nothing is calculated again: a
month's figure is the sum of the stored results of its records, and a change is split into the part that follows from
the quantity (at the earlier month's stored kg per unit) and the rest, which follows from the factor. The two parts add
up to the change exactly.

What it does not do: a month without a record is reported as missing, never as zero; a record that covers more than one
calendar month is counted and left out, not divided; and the reason a factory used more is not in the ledger, so the
answer says so instead of guessing.
"""
import datetime as dt
import re
from collections import defaultdict
from decimal import Decimal
from typing import Dict, List, Optional, Tuple

from .ledger_models import ActivityRecord, CalculationLine, CalculationRun, EvidenceDocument, Facility, ReportingPeriod

_BN_DIGITS = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")
_EN_MONTHS = ("january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november", "december")
_BN_MONTHS = ("জানুয়ারি", "ফেব্রুয়ারি", "মার্চ", "এপ্রিল", "মে", "জুন", "জুলাই", "আগস্ট", "সেপ্টেম্বর", "অক্টোবর", "নভেম্বর", "ডিসেম্বর")
_B, _E = r"(?<![A-Za-z\u0980-\u09FF])", r"(?![A-Za-z])"

_EMISSION = re.compile(r"scope\s*[-]?\s*[123]|emission|footprint|carbon|co2|স্কোপ|নির্গমন|নিঃসরণ|কার্বন", re.I)
_MOVED = re.compile(r"\b(?:chang(?:e|ed|ing)|increas\w*|decreas\w*|ris(?:e|en|ing)|rose|dropp?\w*|fell|fall(?:en)?|went\s+(?:up|down)|higher|lower)\b"
                    r"|পরিবর্তন|বেড়ে|বাড়ল|বৃদ্ধি|কমেছে|কমল|কমে\s|হ্রাস", re.I)
_COMPARE = re.compile(r"\b(?:compar\w+|differen\w+|versus|vs)\b|তুলনা|পার্থক্য", re.I)
_MONTH = re.compile(r"\bmonth(?:s|ly)?\b|মাস", re.I)
_PERIOD = re.compile(r"\b(?:year|years|yearly|annual|period|periods|fy\s*\d{2,4})\b|বছর|অর্থবছর|পিরিয়ড|সময়কাল", re.I)
_OWN = re.compile(r"\b(?:our|my|we|why\s+(?:did|have|has|are|is))\b|আমাদের|কেন", re.I)


class NoComparison(Exception):
    """The ledger cannot answer; `code` names the reason in a form the interface can word in both languages."""
    def __init__(self, code: str, **params):
        super().__init__(code)
        self.code, self.params = code, params


def norm(query: str) -> str:
    """Bangla য়/ড়/ঢ় are written in two ways; both become the two-character form."""
    return (query or "").translate(_BN_DIGITS).replace("\u09df", "য\u09bc").replace("\u09dc", "ড\u09bc").replace("\u09dd", "ঢ\u09bc")


def named_months(query: str) -> List[Tuple[Optional[int], int]]:
    """(year or None, month) for every month the question names, in order. "may" counts as a month only as "May"."""
    q, found = norm(query), []
    for m in re.finditer(r"(?<!\d)((?:19|20)\d{2})-(0[1-9]|1[0-2])(?!\d)", q):
        found.append((m.start(), int(m.group(1)), int(m.group(2))))
    for names, flags in ((_EN_MONTHS, re.I), (_BN_MONTHS, 0)):
        for i, name in enumerate(names, 1):
            word = norm(name)
            forms = "May" if word == "may" else word if flags == 0 else rf"{word}|{word[:3]}\.?"
            tail = _E if flags else r"(?=$|[\s,।?!.-]|ের|মাস|তে|এ)"
            # The year stands after the month ("March 2026", "মার্চ ২০২৬") or before it ("২০২৬ সালের মার্চ").
            for m in re.finditer(rf"(?:(?<!\d)((?:19|20)\d{{2}})\s*(?:সালের|সাল|এর)?\s+)?{_B}(?:{forms}){tail}(?:\s*,?\s*((?:19|20)\d{{2}})(?!\d|\s*(?:সালের|সাল)?\s+(?:{'|'.join(map(norm, _BN_MONTHS))})))?",
                                 q, 0 if word == "may" else flags):
                year = m.group(2) or m.group(1)
                found.append((m.start(), int(year) if year else None, i))
    return [(y, mo) for _, y, mo in sorted(found, key=lambda f: f[0])]


def asks_for_change(query: str) -> bool:
    """A question about how the organization's own figures moved, not about what a term means."""
    q = norm(query)
    when = bool(_MONTH.search(q) or _PERIOD.search(q) or named_months(q))
    if not _EMISSION.search(q) or not (_MOVED.search(q) or _COMPARE.search(q)):
        return False
    return when if not _MOVED.search(q) else when or bool(_OWN.search(q))


def _scopes(query: str) -> Tuple[str, ...]:
    found = sorted(set(re.findall(r"(?:scope|স্কোপ)\s*-?\s*([123])", norm(query), re.I)))
    if "3" in found:
        raise NoComparison("SCOPE3_NOT_BY_MONTH")
    return tuple(found) or ("1", "2")


def _latest_run(db, org: str, period: ReportingPeriod) -> Optional[CalculationRun]:
    return db.query(CalculationRun).filter_by(organization_id=org, period_id=period.id).order_by(
        CalculationRun.created_at.desc(), CalculationRun.id).first()


def _rows(db, org: str, runs: Dict[str, CalculationRun], scopes) -> List[dict]:
    """The stored lines of these runs, with the days they cover. Scope 2 is location-based: every record has it."""
    if not runs:
        return []
    out = []
    for line, act in db.query(CalculationLine, ActivityRecord).join(ActivityRecord, CalculationLine.activity_id == ActivityRecord.id).filter(
            CalculationLine.organization_id == org, ActivityRecord.organization_id == org,
            CalculationLine.run_id.in_([r.id for r in runs.values()]), CalculationLine.scope.in_(scopes)):
        if line.scope == "2" and line.method != "location":
            continue
        start, end = act.activity_start, act.activity_end
        part = (line.details or {}).get("month_segment")
        if part:
            start, end = (dt.date.fromisoformat(d) for d in part.split(".."))
        out.append({"start": start, "end": end, "facility": line.facility_id, "type": act.activity_type, "unit": line.unit,
                    "quantity": Decimal(line.quantity), "kg": Decimal(line.emissions_kg), "activity": act.id,
                    "document": act.source_document_id})
    return out


def _text(value: Decimal, places: str = "0.001") -> str:
    return format(Decimal(value).quantize(Decimal(places)).normalize() + 0, "f")


def _percent(change: Decimal, base: Decimal) -> Optional[str]:
    return None if not base else _text(change / base * 100, "0.1")


def _split(old: List[dict], new: List[dict]) -> dict:
    """What one facility and activity type contributed. No split when units differ or the earlier quantity is zero."""
    q0, q1 = (sum((r["quantity"] for r in rows), Decimal(0)) for rows in (old, new))
    k0, k1 = (sum((r["kg"] for r in rows), Decimal(0)) for rows in (old, new))
    units = {r["unit"] for r in old + new}
    out = {"from_kg": _text(k0), "to_kg": _text(k1), "delta_kg": _text(k1 - k0)}
    if len(units) == 1:
        out |= {"unit": units.pop(), "from_quantity": _text(q0), "to_quantity": _text(q1)}
        if old and new and q0:
            by_quantity = (q1 - q0) * k0 / q0
            out |= {"by_quantity_kg": _text(by_quantity), "by_factor_kg": _text(k1 - k0 - Decimal(_text(by_quantity)))}
    return out


def _documents(db, org: str, rows: List[dict]) -> List[dict]:
    """The evidence documents behind these records, so that a reader can open them. At most four."""
    bills = {r["document"] for r in rows if r["document"]}
    if not bills:
        return []
    found = db.query(EvidenceDocument).filter(EvidenceDocument.organization_id == org, EvidenceDocument.bill_id.in_(bills),
                                              EvidenceDocument.status.notin_(("REJECTED", "SUPERSEDED", "ARCHIVED"))).limit(4).all()
    return [{"kind": "evidence_document", "id": d.id, "label": d.filename or d.document_type, "status": d.status} for d in found]


def _key(day: dt.date) -> str:
    return day.strftime("%Y-%m")


def _pick_months(query: str, have: List[str], today: dt.date) -> Tuple[str, str, Optional[str]]:
    """(earlier, later, the asked month that has no record). Only months with records can be compared."""
    if not have:
        raise NoComparison("NO_MONTHLY_RECORDS")

    def resolve(year, month):
        if year:
            return f"{year}-{month:02d}"
        past = [k for k in have if k.endswith(f"-{month:02d}")]
        return past[-1] if past else f"{today.year if month <= today.month else today.year - 1}-{month:02d}"

    def before(key):
        y, m = map(int, key.split("-"))
        return f"{y - (m == 1)}-{(m - 2) % 12 + 1:02d}"

    asked = [resolve(*m) for m in named_months(query)]
    if len(set(asked)) >= 2:
        earlier, later = sorted(set(asked))[0], sorted(set(asked))[-1]
        for key in (earlier, later):
            if key not in have:
                raise NoComparison("MONTH_WITHOUT_RECORD", month=key, latest=have[-1])
        return earlier, later, None
    q = norm(query)
    later = asked[0] if asked else _key(today)
    if not asked and re.search(r"\blast\s+month\b|গত\s*মাস", q, re.I):
        later = before(later)
    if later in have:
        return before(later), later, None
    if asked:
        raise NoComparison("MONTH_WITHOUT_RECORD", month=later, latest=have[-1])
    return before(have[-1]), have[-1], later  # "this month" has no record yet: compare the latest one, and say so


def compare(db, principal, query: str, today: Optional[dt.date] = None) -> dict:
    """{'grain', 'from', 'to', 'facts': [{'code', 'params', 'records'}]}; raises NoComparison when the ledger has no answer."""
    org, today, scopes = principal.organization_id, today or dt.date.today(), _scopes(query)
    periods = db.query(ReportingPeriod).filter_by(organization_id=org).order_by(ReportingPeriod.start_date).all()
    runs = {p.id: run for p in periods if (run := _latest_run(db, org, p))}
    if not runs:
        raise NoComparison("NO_CALCULATION")
    names = dict(db.query(Facility.id, Facility.name).filter(Facility.organization_id == org))
    q = norm(query)
    by_month = bool(_MONTH.search(q) or named_months(q)) or not _PERIOD.search(q)
    rows, facts = _rows(db, org, runs, scopes), []

    if by_month:
        single = [r for r in rows if _key(r["start"]) == _key(r["end"])]
        months = sorted({_key(r["start"]) for r in single})
        earlier, later, unanswered = _pick_months(query, months, today)
        if earlier not in months:
            raise NoComparison("MONTH_WITHOUT_RECORD", month=earlier, latest=later)
        if unanswered:
            facts.append({"code": "MONTH_NOT_RECORDED", "params": {"month": unanswered, "latest": later}})
        sides = [[r for r in single if _key(r["start"]) == k] for k in (earlier, later)]
        spanning = {r["activity"] for r in rows if _key(r["start"]) != _key(r["end"])
                    and any(_key(r["start"]) <= k <= _key(r["end"]) for k in (earlier, later))}
        used = [p for p in periods if p.id in runs and any(_key(p.start_date) <= k <= _key(p.end_date) for k in (earlier, later))]
    else:
        used = [p for p in periods if p.id in runs]
        wanted = {y[-2:] for y in re.findall(r"fy\s*(\d{2,4})", q, re.I)}  # "FY2025-26" is found by its first year
        picked = [p for p in used if p.start_date.strftime("%y") in wanted]
        used = (picked if len(picked) >= 2 else used)[-2:]
        if len(used) < 2:
            raise NoComparison("ONE_PERIOD_ONLY")
        earlier, later = used[0].name, used[1].name
        ids = [runs[p.id].id for p in used]
        sides, spanning = [_rows(db, org, {i: next(r for r in runs.values() if r.id == i)}, scopes) for i in ids], set()

    old, new = sides
    totals = [sum((r["kg"] for r in side), Decimal(0)) for side in sides]
    series = defaultdict(lambda: ([], []))
    for i, side in enumerate(sides):
        for r in side:
            series[(r["facility"], r["type"])][i].append(r)
    gaps = [(f, kind, earlier if not pair[0] else later) for (f, kind), pair in sorted(series.items()) if not pair[0] or not pair[1]]
    change = totals[1] - totals[0]
    facts.append({"code": "TOTAL_CHANGE", "params": {
        "scopes": list(scopes), "from": earlier, "to": later, "from_kg": _text(totals[0]), "to_kg": _text(totals[1]),
        "delta_kg": _text(change), "delta_pct": _percent(change, totals[0]), "complete": not gaps and not spanning}})
    moved = sorted(((k, p) for k, p in series.items() if p[0] and p[1]),
                   key=lambda kp: -abs(sum(r["kg"] for r in kp[1][1]) - sum(r["kg"] for r in kp[1][0])))
    for (facility, kind), pair in moved[:3]:
        facts.append({"code": "SERIES_CHANGE", "records": _documents(db, org, pair[0] + pair[1]),
                      "params": {"facility": names.get(facility, facility), "activity_type": kind, "from": earlier, "to": later, **_split(*pair)}})
    if len(moved) > 3:
        facts.append({"code": "MORE_SERIES", "params": {"count": len(moved) - 3}})
    facts += [{"code": "RECORD_MISSING", "params": {"facility": names.get(f, f), "activity_type": kind, "when": when}} for f, kind, when in gaps[:4]]
    if spanning:
        facts.append({"code": "RECORDS_ACROSS_MONTHS", "params": {"count": len(spanning)}})
    basis = {(runs[p.id].methodology_version, runs[p.id].gwp_basis, runs[p.id].boundary_method) for p in used}
    if len(basis) > 1:
        facts.append({"code": "BASIS_DIFFERS", "params": {}})
    for p in used:
        if p.status != "LOCKED" or runs[p.id].blocking:
            facts.append({"code": "PERIOD_PROVISIONAL", "params": {"period": p.name, "status": p.status, "blocking": bool(runs[p.id].blocking)}})
    facts.append({"code": "CAUSE_NOT_RECORDED", "params": {}})
    return {"grain": "month" if by_month else "period", "from": earlier, "to": later, "facts": facts}


# English wording for people who use the service directly. The workspace words the same codes itself, in both languages.
_TEXT = {
    "MONTH_NOT_RECORDED": "No calculated record covers {month} yet, so no change can be stated for it. The latest month with records is {latest}.",
    "TOTAL_CHANGE": "{scope_label} emissions were {from_kg} kg CO2e in {from} and {to_kg} kg CO2e in {to}: a change of {delta_kg} kg CO2e{pct}.",
    "SERIES_CHANGE": "{facility}, {activity_type}: {from_kg} kg CO2e to {to_kg} kg CO2e ({delta_kg} kg CO2e){why}.",
    "MORE_SERIES": "{count} more facility and activity combinations also contributed.",
    "RECORD_MISSING": "{facility}, {activity_type}: no calculated record for {when}. It is missing, not zero, so the totals are not like for like.",
    "RECORDS_ACROSS_MONTHS": "{count} record(s) cover more than one calendar month and are not part of this comparison.",
    "BASIS_DIFFERS": "The periods use a different methodology version, GWP basis or boundary, so the difference is not only a change in activity.",
    "PERIOD_PROVISIONAL": "{period} is {status}: its figures can still change.",
    "CAUSE_NOT_RECORDED": "The ledger shows what changed. Why the factory used more or less is not recorded in it.",
    "NO_CALCULATION": "No calculation has been stored for this organization yet, so there are no emissions to compare.",
    "NO_MONTHLY_RECORDS": "No stored record covers a single calendar month, so months cannot be compared.",
    "MONTH_WITHOUT_RECORD": "No calculated record covers {month}. It is missing, not zero, so this comparison is not made. The latest month with records is {latest}.",
    "ONE_PERIOD_ONLY": "Only one reporting period has a stored calculation, so there is nothing to compare it with.",
    "SCOPE3_NOT_BY_MONTH": "Scope 3 is recorded for a whole reporting period, so a monthly change cannot be read from the ledger.",
}


def describe(code: str, params: dict) -> str:
    p = dict(params)
    if code == "TOTAL_CHANGE":
        p["scope_label"] = "Scope " + " and ".join(p["scopes"]) + (" (location-based)" if "2" in p["scopes"] else "")
        p["pct"] = f" ({p['delta_pct']} %)" if p.get("delta_pct") is not None else ""
    if code == "SERIES_CHANGE":
        p["why"] = ("; quantity {from_quantity} to {to_quantity} {unit}, of which {by_quantity_kg} kg CO2e follows from the quantity "
                    "and {by_factor_kg} kg CO2e from the factor".format(**p)) if "by_quantity_kg" in p else ""
    return _TEXT[code].format(**p)
