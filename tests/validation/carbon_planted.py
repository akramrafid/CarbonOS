"""Plants one error at a time into a copy of the carbon modules and checks that the tests notice it.

    .venv/bin/python tests/validation/carbon_planted.py     (about a minute, six at a time; the working copy is not touched)
"""
import sys
from concurrent.futures import ThreadPoolExecutor

from meter_planted import plant

R, I, K, S, L, O, P, E, T = (f"carbon_{x}.py" for x in ("rules", "integrity", "market", "service", "ledger", "outside", "prices", "evidence", "tables"))
ENGINE, A = "test_esg_p10_engines", "test_esg_p10_projects"
LIFE, PROOF, TWICE, UNITS, OUTSIDE, PRICES, LOCAL, EXAMPLE = (f"{A}.{c}" for c in ("Lifecycle", "Evidence", "Integrity", "Units", "Outside", "Prices", "Facilities", "Example"))
PLANTED = [  # file, right, wrong, what it would mean, where it should be noticed
    (R, 'if state != "ACTIVE":', 'if state == "PROPOSED":', "a method that has ended is used", ENGINE),
    (R, 'elif not method["text_read"]:', "elif False:", "a method nobody read is judged", ENGINE),
    (R, 'elif GAP in found:', 'elif False:', "a missing answer read as a yes", ENGINE),
    (R, 'elif "STATED_ONLY" in found:', "elif False:", "a statement read as evidence", ENGINE),
    (R, 'elif c.get("judgement") and not a.get("specialist"):', "elif False:", "a judgement without a specialist", ENGINE),
    (R, 'elif AGAINST in found:\n        verdict, reasons = "NOT_APPLICABLE", ["CONDITION_NOT_MET"]', 'elif False:\n        pass', "a broken condition passes", ENGINE),
    (R, "math.isfinite(value) and value >= 0", "True", "no number read as a number", ENGINE),
    (R, 'if not fact.get("evidence"):\n        return "STATED_ONLY"', 'if False:\n        pass', "a questionnaire passes the additionality step", ENGINE),
    (R, "value < below if below", "value <= below if below", "the border of common practice moved", ENGINE),
    (R, 'elif AGAINST in found:\n        state = "CONTRADICTED"', 'elif False:\n        pass', "a contradicted step hidden", ENGINE),
    (R, 'state = "REQUIRES_SPECIALIST_REVIEW" if rule.get("not_read") else "READY_FOR_OUTSIDE_REVIEW"', 'state = "READY_FOR_OUTSIDE_REVIEW"', "ready by rules nobody read", ENGINE),
    (R, 'max(t["minimum"], total)', "total", "a buffer below the least one", ENGINE),
    (R, 'if not rating.get("evidence"):', "if False:", "a buffer without the file of the tool", ENGINE),
    (R, "math.ceil(round(sum(parts), 9))", "round(sum(parts))", "the buffer rounded down", ENGINE),
    (I, "return a[0] <= b[1] and b[0] <= a[1]", "return a[0] < b[1] and b[0] < a[1]", "one shared unit or day not seen", ENGINE),
    (I, "if last - first + 1 != quantity:", "if last - first != quantity:", "the length of a block wrong by one", ENGINE),
    (I, "at = max(at, last + 1)", "at = last + 1", "a small range inside a large one frees units", ENGINE),
    (I, 'unicodedata.normalize("NFKC", str(text or ""))', 'str(text or "")', "two spellings of one number", ENGINE),
    (I, "(first - reached[1]).days > 1:", "(first - reached[1]).days > 2:", "a day without monitoring not seen", ENGINE),
    (I, 'measured = a["source"] in MEASURED and together', "measured = False", "one measurement for two projects", ENGINE),
    (I, "together = None in", "together = None not in", "an unknown time read as another time", ENGINE),
    (I, "if used and facility in places", "if facility in places", "a warning without any use", ENGINE),
    (I, "w[0] <= first and last <= w[1]", "w[0] <= last and first <= w[1]", "a vintage half outside the monitored time", ENGINE),
    (K, '"kgCO2e": D("0.001")', '"kgCO2e": D(1000)', "kilograms the wrong way round", ENGINE),
    (K, "return price * rate", "return price / rate", "a currency the wrong way round", ENGINE),
    (K, 'tuple(str(r.get(k)) for k in ("currency", "programme", "category", "vintage", "basis"))', 'tuple(str(r.get(k)) for k in ("currency", "programme", "category", "category", "basis"))', "prices of different vintages mixed", ENGINE),
    (K, "for t in range(1, years + 1):\n            total", "for t in range(0, years):\n            total", "the first year not discounted", ENGINE),
    (K, "total = 1 + discount_pct / 100, -first_cost", "total = 1 + discount_pct / 100, D(0)", "the first cost forgotten", ENGINE),
    # steps and decisions
    (S, "if to not in NEXT[f.stage]:", "if False:", "every step from every stage", LIFE),
    (S, 'if any(x["level"] == ci.BLOCKS for x in findings):', "if False:", "a double count does not stop the project", TWICE),
    (S, 'if f.open_actions():\n            out.append("CORRECTIONS_OPEN")\n        said', "said", "open corrections forgotten", LIFE),
    (S, 'f.outside_status()["VALIDATION"] != "STATEMENT_POSITIVE"', 'f.outside_status()["VALIDATION"] == "NONE_RECORDED"', "a negative statement read as a validation", LIFE),
    (S, 'if self.accepted(r):\n                found', "if True:\n                found", "a statement nobody confirmed", LIFE),
    (S, "if kind in CORE and stage not in FIELDS:", "if False:", "records change while they are reviewed", LIFE),
    (S, "if (before.version if before else None) != base_version:", "if False:", "a newer version overwritten", LIFE),
    (S, '_assert_independent_reviewer(db, principal, r.created_by, "record")', "pass", "the author accepts the own record", LIFE),
    (S, 'elif said[-1].content["conflict"]:', "elif False:", "a reviewer with an interest", LIFE),
    (S, 'r.content["fitness"] == ce.USABLE and self.accepted(r)', "self.accepted(r)", "forecasts and estimates counted as evidence", PROOF),
    (S, 'r.content["fitness"] == ce.USABLE and self.accepted(r)', 'r.content["fitness"] == ce.USABLE', "evidence nobody accepted", PROOF),
    (S, "for r in rows if not ce.changed(self.db, self.principal, r.content)}", "for r in rows}", "a changed source still counts", PROOF),
    (S, 'if c["last"] and (', 'if False and (', "a figure from another time in the report", PROOF),
    (S, "if len(unique) < len(picked) or any(", "if any(False and ", "the same amount twice in a report", PROOF),
    (S, 'return {**c, "site_id": None, "location": None, "hidden": "LOCATION_PROTECTED"}', "return c", "places shown to people who only read", OUTSIDE),
    (S, 'if row["kind"] != "EVIDENCE" or row["content"]["source"] not in ("GEO", "FIELD"):', "if True:", "the name of a plot in the file for others", OUTSIDE),
    (S, 'return {k: who(v) if k in ("created_by", "actor", "person") and isinstance(v, str) else clean(v)', "return {k: clean(v)", "names of people in the file for others", OUTSIDE),
    (S, 'return {**c, "figures": [], "label": None, "hidden": "FACILITY_ACCESS_ONLY"}', "return c", "totals of the organization shown to one facility", LOCAL),
    (S, 'def step(db, principal, project_id, to, reason, day=None) -> dict:\n    whole(principal)', 'def step(db, principal, project_id, to, reason, day=None) -> dict:', "a step by somebody who sees half of the projects", LOCAL),
    (S, "if p.data_origin == EXAMPLE:", "if False:", "a statement of an outside body in an example", EXAMPLE),
    (E, 'if principal.is_demo and out["fitness"] == USABLE:', "if False:", "example data counted as evidence", EXAMPLE),
    (E, '"ESTIMATED" if r.data_quality in ("estimated", "default") else USABLE', "USABLE", "an estimate counted as measured", PROOF),
    (E, 'if source in KINDS and out["versions"]["kind"] not in KINDS[source]:', "if False:", "an outline used as an observation", OUTSIDE),
    # units
    (L, "if origin != EXAMPLE and prefix.startswith(\"SIM\"):", "if False:", "the mark of a simulation in a real book", UNITS),
    (L, "if row and any(getattr(row, k) != v for k, v in values.items()):", "if False:", "one key for two entries", UNITS),
    (L, 'if how in ("ACCEPTED", "WAITING") and e.kind in ci.USED', 'if how == "ACCEPTED" and e.kind in ci.USED', "units with an open request shown as free", UNITS),
    (L, "if asked and asked.actor == principal.sub:", "if False:", "one person takes an entry back", UNITS),
    (L, 'if doc.status != "APPROVED":', "if False:", "a block on a document nobody accepted", UNITS),
    (T, "AND x.first_no <= NEW.last_no AND x.last_no >= NEW.first_no AND NOT {_gone('x')})\"\"\")],", "AND x.first_no = NEW.first_no AND NOT {_gone('x')})\"\"\")],", "overlapping blocks accepted by the database", UNITS),
    (T, "(x.kind = 'REVERSED') = (NEW.kind = 'REVERSED')", "x.kind = NEW.kind", "retired and then handed over", UNITS),
    # the reviewer from outside, and prices
    (O, 'principal.verified_email != g.reviewer_email', "False", "whoever has the link becomes the reviewer", OUTSIDE),
    (O, '+ ANSWER_WITHIN < now', "+ 100 * ANSWER_WITHIN < now", "an old invitation still opens", OUTSIDE),
    (O, 'if g.status != "ACTIVE" or _aware(g.expires_at) <= _now():', 'if g.status != "ACTIVE":', "a file open after the last day", OUTSIDE),
    (O, "    if _member_of_owner(db, principal, g):", "    if False:", "a member of the owner writes the outside opinion", OUTSIDE),
    (O, 'if data["dossier_sha256"] != file.content_sha256:', "if False:", "an opinion about another file", OUTSIDE),
    (P, 'if standing(about.get(r.id, [])) == "ACCEPTED"]', "]", "a price nobody confirmed", PRICES),
    (P, 'if data["observed_on"] > _now().date():', "if False:", "a price of tomorrow", PRICES),
]


def main():
    controls = {tests: plant(("carbon_rules.py", "SHOWN, GAP", "SHOWN, GAP", "", tests))[1] for tests in {p[4] for p in PLANTED}}
    if set(controls.values()) != {"missed"}:
        print("the tests fail without any planted error, so noticing one means nothing:", controls)
        return True
    with ThreadPoolExecutor(6) as pool:
        out = list(pool.map(plant, PLANTED))
    for meaning, result in out:
        print(f"{result:8} {meaning}")
    noticed = sum(r == "noticed" for _, r in out)
    print(f"{noticed} of {len(out)} noticed")
    return noticed != len(out)


if __name__ == "__main__":
    sys.exit(main())
