"""Second program for P10. It imports nothing from the product.

* Verdicts are found the other way round: the product walks down a chain of questions, this one starts from the best answer and lets every
  weakness pull it down. The dates, limits and thresholds of the methods that were read are typed here a second time, from the documents.
* Units are kept one by one as whole numbers in sets, and never as ranges.
* Money is calculated in exact fractions.

    python tests/validation/carbon_reference.py      checks the catalogue against the second transcription
"""
import json
from datetime import date
from fractions import Fraction as F
from pathlib import Path

CATALOGUE = next(p for p in (Path(__file__).resolve().parents[2] / x / "esg_rag/carbon_rules.json" for x in ("inference", "src")) if p.exists())  # src: the workspace of the mutation job
# From the title pages and the publishers' pages: first day in force, last day in force, kinds of project, share of common practice, storage
READ = {
    "VM0047-1.1-AREA": (date(2025, 5, 14), None, {"AFFORESTATION"}, None, "RATING"),
    "VM0047-1.1-CENSUS": (date(2025, 5, 14), None, {"AFFORESTATION"}, ("below", 15), "RATING"),
    "VM0033-2.1": (date(2023, 9, 4), None, {"MANGROVE"}, None, "RATING"),
    "VM0051-1.1": (date(2026, 7, 14), None, {"AGRICULTURE"}, ("up to", 20), "NONE"),
    "VM0044-1.2": (date(2025, 6, 27), None, {"BIOCHAR"}, None, "METHOD"),
    "A6.4-AMM-001-01.0": (date(2025, 10, 30), None, {"METHANE"}, None, "NONE"),
}
NOT_READ = {"ACM0002-22.0": (date(2024, 5, 31), date(2026, 12, 31)), "AMS-I.D-18.0": (None, date(2026, 12, 31)), "VMR0017-1.0": (date(2026, 4, 23), None), "VM0042-2.2": (date(2025, 10, 21), None),
            "A6.4-AMM-003": (date(2026, 7, 30), None), "AMS-II.D-13.0": (date(2013, 10, 14), None), "AMS-III.H-19.0": (date(2019, 6, 14), None)}
NEVER = {"VM0047-1.2", "VM0033-3.0", "AMS-III.AU-4.0"}  # drafts, and one that Verra no longer admits
BUFFER = {"least": 12, "most": 60, "internal": 35, "external": 20, "natural": 35, "version": "4.2"}


def in_force(key, day):
    if key in NEVER:
        return False
    first, last = READ[key][:2] if key in READ else NOT_READ[key]
    return (first is None or day >= first) and (last is None or day <= last)


def number(v):
    return type(v) in (int, float) and v == v and v not in (float("inf"), float("-inf")) and v >= 0


def met(expect, value):
    """True, False, or None for no usable answer."""
    if isinstance(expect, dict):
        return None if not number(value) else not value > expect["max"]
    return None if type(value) is not bool else value == expect


LADDER = ["APPLICABLE", "REQUIRES_SPECIALIST_REVIEW", "POTENTIALLY_APPLICABLE", "INSUFFICIENT_EVIDENCE", "NOT_EVALUATED", "UNREAD", "NOT_APPLICABLE"]


def verdict(key, method, category, answers, day):
    """Each fact names the rung it pulls the answer down to; the lowest one stands."""
    pulls, spoken = [0], 0
    for c in method["checks"]:
        a = answers.get(c["id"]) or {}
        m = met(c["expect"], a.get("value"))
        spoken += m is not None
        pulls.append(3 if m is None else 6 if not m else 1 if c.get("judgement") and not a.get("specialist") else 0 if a.get("specialist") or a.get("evidence") else 2)
    if method["checks"] and not spoken:
        pulls.append(4)
    if key not in READ:
        pulls.append(5)
    if not in_force(key, day) or category not in (READ[key][2] if key in READ else method["categories"]):
        pulls.append(6)
    found = LADDER[max(pulls)]
    return "REQUIRES_SPECIALIST_REVIEW" if found == "UNREAD" else found


def additional(key, method, facts):
    """The state of the additionality file. A choice between two ways counts the better one."""
    limit = READ[key][3] if key in READ else None
    good = {4: "shown", 3: "judge", 2: "said", 1: "against", 0: "nothing"}
    marks = []
    for step in method["additionality"]["steps"]:
        best = 0
        for name in step if isinstance(step, list) else [step]:
            f = facts.get(name) or {}
            yes = f.get("supports")
            if name == "COMMON_PRACTICE" and limit:
                yes = None if not number(f.get("value")) else f["value"] < limit[1] if limit[0] == "below" else f["value"] <= limit[1]
            best = max(best, 0 if yes is None else 1 if not yes else 2 if not f.get("evidence") else 4 if f.get("specialist") else 3)
        marks.append(good[best])
    if set(marks) == {"nothing"}:
        return "NOT_EVALUATED"
    if "against" in marks:
        return "CONTRADICTED"
    if "nothing" in marks or "said" in marks:
        return "EVIDENCE_GAPS"
    return "REQUIRES_SPECIALIST_REVIEW" if "judge" in marks or method["additionality"].get("not_read") else "READY_FOR_OUTSIDE_REVIEW"


def buffer_share(internal, external, natural):
    """Whole per cent for the buffer, or None when the rating forbids it. Fractions of tenths, so that nothing is rounded on the way."""
    a, b, c = (F(str(v)) for v in (internal, external, natural))
    total = -((-(a + b + c)) // 1)
    if a > BUFFER["internal"] or b > BUFFER["external"] or c > BUFFER["natural"] or total > BUFFER["most"]:
        return None
    return max(BUFFER["least"], total)


class Units:
    """A block as single numbers. Every unit lies in exactly one heap."""

    def __init__(self, first, last):
        self.left, self.gone = set(range(first, last + 1)), {}

    def take(self, name, first, last):
        want = set(range(first, last + 1))
        if not want or not want <= self.left:
            return False
        self.left -= want
        self.gone[name] = want
        return True

    def give_back(self, name):
        self.left |= self.gone.pop(name)


def present_value(x, years, rate, first):
    """Year by year from the last to the first, instead of one sum of discounted parts."""
    sold = F(x["quantity_t"]) * F(x["delivered_pct"]) / 100
    each = sold * (F(x["price"]) * (1 - F(x["fee_pct"]) / 100) - F(x["cost_each"])) - F(x["cost_yearly"])
    worth = F(0)
    for _ in range(years):
        worth = (worth + each) / (1 + F(rate) / 100)
    return worth - F(first)


def check_catalogue():
    rules = json.loads(CATALOGUE.read_text(encoding="utf-8"))
    wrong = []
    for key, m in rules["methods"].items():
        for day in (date(2013, 10, 13), date(2013, 10, 14), date(2019, 6, 14), date(2023, 9, 3), date(2023, 9, 4), date(2025, 5, 13), date(2025, 5, 14), date(2026, 7, 13), date(2026, 7, 14), date(2026, 12, 25), date(2026, 12, 31), date(2027, 1, 1)):
            states = [s["state"] for s in m["states"] if (s["from"] or "0") <= day.isoformat() <= (s["until"] or "9")]
            if (states == ["ACTIVE"]) != in_force(key, day):
                wrong.append(f"{key}: in force on {day}?")
        if m["text_read"] != (key in READ):
            wrong.append(f"{key}: text read?")
        if key in READ:
            limit, a = READ[key][3], m["additionality"]
            if (a.get("common_practice_below"), a.get("common_practice_max")) != ((limit[1], None) if limit and limit[0] == "below" else (None, limit[1]) if limit else (None, None)):
                wrong.append(f"{key}: common practice")
            if m["permanence"] != READ[key][4] or set(m["categories"]) != READ[key][2]:
                wrong.append(f"{key}: storage or kind")
    t = rules["permanence"]["rating"]
    if (t["minimum"], t["overall_max"], t["internal_max"], t["external_max"], t["natural_max"], t["tool_version"]) != tuple(BUFFER[k] for k in ("least", "most", "internal", "external", "natural", "version")):
        wrong.append("limits of the risk tool")
    if len(rules["methods"]) != len(READ) + len(NOT_READ) + len(NEVER):
        wrong.append("a method is missing in one of the two lists")
    return wrong


if __name__ == "__main__":
    found = check_catalogue()
    print("\n".join(found) or "The catalogue and the second transcription agree.")
    raise SystemExit(bool(found))
