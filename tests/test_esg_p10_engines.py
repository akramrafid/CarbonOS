"""P10: the three calculating modules against rules worked out by hand and against a second program (tests/validation/carbon_reference.py)."""
import datetime as dt
import random
import sys
import unittest
from decimal import Decimal as D
from fractions import Fraction as F
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).parent / "validation"))
sys.path.insert(0, str(Path(__file__).parents[1] / "inference"))
import carbon_reference as second  # noqa: E402
from esg_rag import carbon_integrity as ci, carbon_market as cm, carbon_rules as cr  # noqa: E402

DAY = dt.date(2026, 12, 25)
M = cr.rules()["methods"]
d = dt.date.fromisoformat
RICE, CENSUS, AREA, COAST = (M[k] for k in ("VM0051-1.1", "VM0047-1.1-CENSUS", "VM0047-1.1-AREA", "VM0033-2.1"))


def full(method, **change):
    """Every condition met, judged and with evidence."""
    out = {c["id"]: {"value": c["expect"]["max"] if isinstance(c["expect"], dict) else c["expect"], "evidence": True, "specialist": True} for c in method["checks"]}
    return {**out, **change}


class Catalogue(unittest.TestCase):
    def test_a_second_transcription_agrees(self):
        self.assertEqual(second.check_catalogue(), [])

    def test_every_method_says_where_it_comes_from(self):
        for key, m in M.items():
            self.assertTrue(m["url"].startswith("https://"), key)
            self.assertEqual(bool(m["checks"]), m["text_read"], key)  # conditions only from a text that was read
            self.assertTrue(all((m.get("note") or {"en": 1, "bn": 1}).get(k) for k in ("en", "bn")), key)
            for c in m["checks"]:
                self.assertTrue(c["en"] and c["bn"] and c["ref"], key)


class Assessment(unittest.TestCase):
    def verdict(self, method, answers, category=None, day=DAY):
        r = cr.assess(method, category or (method and method["categories"][0]), answers, day)
        return r["verdict"], r["reasons"]

    def test_each_verdict(self):
        first = next(c for c in RICE["checks"] if not c.get("judgement") and not isinstance(c["expect"], dict))
        judged = next(c for c in RICE["checks"] if c.get("judgement"))
        good = full(RICE)[first["id"]]
        self.assertEqual(self.verdict(None, {}, "MANGROVE"), ("NOT_EVALUATED", ["NO_METHOD_CHOSEN"]))
        self.assertEqual(self.verdict(RICE, {}), ("NOT_EVALUATED", ["NOTHING_STATED"]))
        self.assertEqual(self.verdict(RICE, {first["id"]: good}), ("INSUFFICIENT_EVIDENCE", ["CONDITIONS_NOT_STATED"]))
        self.assertEqual(self.verdict(RICE, full(RICE)), ("APPLICABLE", ["EVERY_CHECKED_CONDITION_HAS_EVIDENCE"]))
        self.assertEqual(self.verdict(RICE, full(RICE, **{first["id"]: {"value": first["expect"]}})), ("POTENTIALLY_APPLICABLE", ["STATEMENTS_WITHOUT_ACCEPTED_EVIDENCE"]))
        self.assertEqual(self.verdict(RICE, full(RICE, **{judged["id"]: {"value": judged["expect"], "evidence": True}})), ("REQUIRES_SPECIALIST_REVIEW", ["CONDITIONS_NEED_JUDGEMENT"]))
        self.assertEqual(self.verdict(RICE, full(RICE, **{first["id"]: {**good, "value": not first["expect"]}})), ("NOT_APPLICABLE", ["CONDITION_NOT_MET"]))
        self.assertEqual(self.verdict(RICE, full(RICE), "BIOCHAR"), ("NOT_APPLICABLE", ["METHOD_FOR_ANOTHER_CATEGORY"]))
        self.assertEqual(self.verdict(RICE, full(RICE), day=d("2026-07-13")), ("NOT_APPLICABLE", ["METHOD_NOT_YET"]))
        self.assertEqual(self.verdict(RICE, full(RICE), day=d("2026-07-14"))[0], "APPLICABLE")
        self.assertEqual(self.verdict(M["VM0033-3.0"], {}), ("NOT_APPLICABLE", ["METHOD_PROPOSED"]))
        self.assertEqual(self.verdict(M["ACM0002-22.0"], {}, day=d("2026-12-31")), ("REQUIRES_SPECIALIST_REVIEW", ["METHOD_TEXT_NOT_READ"]))
        self.assertEqual(self.verdict(M["ACM0002-22.0"], {}, day=d("2027-01-01")), ("NOT_APPLICABLE", ["METHOD_INACTIVE"]))

    def test_the_lines_show_what_was_said_and_what_not(self):
        c = RICE["checks"][0]
        r = cr.assess(RICE, "AGRICULTURE", {c["id"]: {"value": c["expect"], "evidence": True}}, DAY)
        self.assertEqual((r["conditions"][0], r["method_state"]), ({"id": c["id"], "result": "SHOWN_WITH_EVIDENCE", "value": c["expect"]}, "ACTIVE"))
        self.assertEqual(r["conditions"][1], {"id": RICE["checks"][1]["id"], "result": "NOT_SHOWN", "value": None})
        r = cr.assess(RICE, "AGRICULTURE", {c["id"]: {"value": c["expect"]}, RICE["checks"][1]["id"]: None}, DAY)
        self.assertEqual([x["result"] for x in r["conditions"][:2]], ["STATED_ONLY", "NOT_SHOWN"])

    def test_a_number_that_is_no_number_is_a_gap(self):
        method = {**RICE, "checks": [{"id": "x", "expect": {"max": 10}}]}
        got = lambda v: cr.assess(method, "AGRICULTURE", {"x": {"value": v, "evidence": True}}, DAY)["conditions"][0]["result"]
        for v in (None, True, "5", float("nan"), float("inf"), -0.1):
            self.assertEqual(got(v), "NOT_SHOWN", v)
        self.assertEqual([got(v) for v in (0, 10, 10.01)], ["SHOWN_WITH_EVIDENCE", "SHOWN_WITH_EVIDENCE", "CONTRADICTED"])
        method = {**RICE, "checks": [{"id": "x", "expect": True}]}
        self.assertEqual([got(v) for v in (1, "yes", False)], ["NOT_SHOWN", "NOT_SHOWN", "CONTRADICTED"])

    def test_5000_random_cases_against_the_second_program(self):
        """M1 and M2."""
        rnd, seen = random.Random(20261225), {}
        for _ in range(5000):
            key = rnd.choice(list(M))
            m, lean, weak = M[key], rnd.random(), rnd.choice((0, 0.1, 0.5))
            answers = {}
            for c in m["checks"]:
                if rnd.random() < lean ** 3:
                    continue
                right = c["expect"]["max"] if isinstance(c["expect"], dict) else c["expect"]
                wrong = (c["expect"]["max"] + rnd.choice((0.01, 5)), None, float("nan"), -1, True) if isinstance(c["expect"], dict) else (not c["expect"], None, "yes", 1)
                answers[c["id"]] = {"value": right if rnd.random() > lean / 8 else rnd.choice(wrong), "evidence": rnd.random() > weak, "specialist": rnd.random() > weak}
            category = rnd.choice(m["categories"] * 12 + ["OTHER"])
            day = rnd.choice((DAY, DAY, d("2026-07-13"), d("2026-07-14"), d("2027-01-01"), d("2025-05-13"), d("2023-09-04")))
            got = cr.assess(m, category, answers, day)["verdict"]
            self.assertEqual(got, second.verdict(key, m, category, answers, day), (key, category, day, answers))
            if got == "APPLICABLE":
                self.assertTrue(second.in_force(key, day) and m["text_read"])
                self.assertTrue(all(answers[c["id"]]["evidence"] or answers[c["id"]]["specialist"] for c in m["checks"]))
            seen[got] = seen.get(got, 0) + 1
        self.assertEqual(set(seen), set(cr.VERDICTS))  # every answer was really compared
        self.assertGreater(min(seen.values()), 50, seen)


class Additionality(unittest.TestCase):
    YES = {"supports": True, "evidence": True, "specialist": True, "value": 0}

    def state(self, method, **facts):
        return cr.additionality(method, facts)["state"]

    def test_a_filled_in_form_is_a_statement(self):
        """M4."""
        say = {"supports": True, "value": 0}
        for m in M.values():
            steps = [s for x in m["additionality"]["steps"] for s in (x if isinstance(x, list) else [x])]
            self.assertEqual(self.state(m, **{s: say for s in steps}), "EVIDENCE_GAPS")
            self.assertEqual(self.state(m, **{s: {**say, "evidence": True} for s in steps}), "REQUIRES_SPECIALIST_REVIEW")
            self.assertEqual(self.state(m, **{s: self.YES for s in steps}), "REQUIRES_SPECIALIST_REVIEW" if m["additionality"].get("not_read") else "READY_FOR_OUTSIDE_REVIEW")

    def test_the_limits_of_common_practice(self):
        rest = {"REGULATORY": self.YES, "INVESTMENT": self.YES}
        for method, value, state in ((CENSUS, 14.99, "READY_FOR_OUTSIDE_REVIEW"), (CENSUS, 15, "CONTRADICTED"), (RICE, 20, "READY_FOR_OUTSIDE_REVIEW"), (RICE, 20.01, "CONTRADICTED"), (RICE, None, "EVIDENCE_GAPS"), (CENSUS, float("nan"), "EVIDENCE_GAPS")):
            self.assertEqual(self.state(method, **rest, COMMON_PRACTICE={**self.YES, "value": value}), state, value)

    def test_one_of_two_ways_is_enough_and_the_better_one_counts(self):
        rest = {"REGULATORY": self.YES, "COMMON_PRACTICE": self.YES}
        self.assertEqual(self.state(RICE, **rest), "EVIDENCE_GAPS")
        self.assertEqual(self.state(RICE, **rest, BARRIER=self.YES), "READY_FOR_OUTSIDE_REVIEW")
        self.assertEqual(self.state(RICE, **rest, BARRIER=self.YES, INVESTMENT={"supports": False}), "READY_FOR_OUTSIDE_REVIEW")
        r = cr.additionality(RICE, {**rest, "BARRIER": {"supports": True}, "INVESTMENT": {"supports": True, "evidence": True}})
        self.assertEqual(r["steps"][1], {"step": "INVESTMENT", "choices": ["INVESTMENT", "BARRIER"], "result": "SPECIALIST_NEEDED"})
        self.assertEqual((r["steps"][0]["choices"], r["decided_by"]), (["REGULATORY"], "OUTSIDE_BODY"))

    def test_nothing_and_against(self):
        self.assertEqual(cr.additionality(None, {}), {"state": "NOT_EVALUATED", "steps": [], "decided_by": "OUTSIDE_BODY"})
        self.assertEqual(self.state(RICE), "NOT_EVALUATED")
        self.assertEqual(self.state(RICE, REGULATORY={**self.YES, "supports": False}), "CONTRADICTED")

    def test_a_difference_in_a_satellite_index_shows_nothing(self):
        self.assertEqual(self.state(AREA, PERFORMANCE={"index_different": True}), "NOT_EVALUATED")

    def test_5000_random_files_against_the_second_program(self):
        rnd, seen = random.Random(7), set()
        for _ in range(5000):
            key, lean = rnd.choice(list(M)), rnd.random()
            facts = {s: {"supports": rnd.choice((True,) * 6 + (False, None)), "evidence": rnd.random() > lean / 2, "specialist": rnd.random() > lean / 2, "value": rnd.choice((0, 14.9, 15, 20, 21, None))}
                     for s in ("REGULATORY", "INVESTMENT", "BARRIER", "COMMON_PRACTICE", "PERFORMANCE", "LOCK_IN", "ACTIVITY_METHOD") if rnd.random() > lean / 4}
            got = cr.additionality(M[key], facts)
            self.assertEqual(got["state"], second.additional(key, M[key], facts), (key, facts))
            self.assertEqual(got["decided_by"], "OUTSIDE_BODY")
            seen.add(got["state"])
        self.assertEqual(len(seen), 5)

    def test_no_answer_says_additional_or_eligible(self):
        """M3."""
        import re
        for name in ("carbon_rules", "carbon_service", "carbon_integrity", "carbon_market", "carbon_ledger", "carbon_outside", "carbon_prices"):
            text = (Path(cr.__file__).parent / f"{name}.py").read_text(encoding="utf-8")
            self.assertFalse(re.findall(r"""["'](IS_|PROJECT_)?(ADDITIONAL|ELIGIBLE|CERTIFIED|PERMANENT|VERIFIED)["']""", text), name)


class Permanence(unittest.TestCase):
    def rate(self, i, e, n, version="4.2", evidence=True, method=COAST):
        r = cr.permanence(method, {"internal": i, "external": e, "natural": n, "tool_version": version, "evidence": evidence})
        return r["state"], r["buffer_pct"], r["reasons"]

    def test_by_hand(self):
        ok = "RATED_BY_OFFICIAL_TOOL"
        self.assertEqual(self.rate(1, 1, 1), (ok, 12, []))
        self.assertEqual(self.rate(4, 4, 4.5), (ok, 13, []))
        self.assertEqual(self.rate(20, 20, 20), (ok, 60, []))
        self.assertEqual(self.rate(20, 20, 20.01), ("RISK_TOO_HIGH", None, ["OVERALL_RISK_TOO_HIGH"]))
        self.assertEqual(self.rate(35, 0, 0)[0], ok)
        self.assertEqual(self.rate(35.1, 0, 0), ("RISK_TOO_HIGH", None, ["INTERNAL_RISK_TOO_HIGH"]))
        self.assertEqual(self.rate(0, 20.1, 0)[2], ["EXTERNAL_RISK_TOO_HIGH"])
        self.assertEqual(self.rate(0, 0, 35.1)[2], ["NATURAL_RISK_TOO_HIGH"])
        self.assertEqual(self.rate(1, 1, 1, "4.1"), ("INSUFFICIENT_EVIDENCE", None, ["RATING_FROM_ANOTHER_VERSION"]))
        self.assertEqual(self.rate(1, 1, 1, evidence=False), ("INSUFFICIENT_EVIDENCE", None, ["RATING_WITHOUT_ACCEPTED_FILE"]))
        self.assertEqual(self.rate(None, 1, 1), ("INSUFFICIENT_EVIDENCE", None, ["NO_RATING"]))
        self.assertEqual(self.rate(0.1, 0.2, 14.7), (ok, 15, []))  # 15.000000000000002 in binary numbers

    def test_no_figure_without_a_rating(self):
        r = cr.permanence(COAST, None)
        self.assertEqual((r["state"], r["buffer_pct"], r["reasons"]), ("INSUFFICIENT_EVIDENCE", None, ["NO_RATING"]))
        self.assertIn("Risk Tool", r["source"])
        r = cr.permanence(RICE, None)
        self.assertEqual((r["state"], r["buffer_pct"], r["reasons"]), ("NO_STORAGE", None, ["NOTHING_IS_STORED"]))
        self.assertIn("METH-007", r["source"])
        self.assertEqual(cr.permanence(M["VM0044-1.2"], None), {"state": "REQUIRES_SPECIALIST_REVIEW", "buffer_pct": None, "reasons": ["METHOD_HAS_OWN_RULE"]})
        self.assertEqual(cr.permanence(None, None), {"state": "NOT_EVALUATED", "buffer_pct": None, "reasons": ["NO_METHOD_CHOSEN"]})

    def test_random_against_the_second_program(self):
        rnd = random.Random(3)
        for _ in range(5000):
            v = [rnd.randrange(0, 420) / 10 for _ in range(3)]
            self.assertEqual(self.rate(*v)[1], second.buffer_share(*v), v)


class Deadlines(unittest.TestCase):
    def test_years_after_the_start(self):
        self.assertEqual(cr.deadlines("MANGROVE", d("2024-02-29"), d("2027-02-28")), [{"step": "LISTING", "until": "2027-02-28", "passed": False}, {"step": "VALIDATION", "until": "2032-02-29", "passed": False}])
        self.assertEqual(cr.deadlines("AGRICULTURE", d("2020-01-01"), d("2025-01-02")), [{"step": "LISTING", "until": "2023-01-01", "passed": True}, {"step": "VALIDATION", "until": "2025-01-01", "passed": True}])
        self.assertEqual(cr.deadlines("METHANE", d("2025-01-01"), d("2026-01-01")), [{"step": "VALIDATION", "until": "2027-01-01", "passed": False}])


class Integrity(unittest.TestCase):
    def codes(self, found):
        return [(f["code"], f["level"], f["subjects"]) for f in found]

    def test_one_spelling(self):
        for text in ("vcs-12", " VCS \u2013 12", "\uff36\uff23\uff33\u22121\uff12", "Vcs\u201012", "VCS\u201512", "VCS\uFE5812", "VCS\uFE6312"):
            self.assertEqual(ci.tidy(text), "VCS-12", text)
        self.assertEqual((ci.tidy(None), ci.series("VCS", "a b", None)), ("", "VCS|AB|"))

    def test_a_block_is_its_range(self):
        self.assertEqual(ci.block(5, 9, 5), (5, 9))
        self.assertEqual(ci.block(0, 0, 1), (0, 0))
        self.assertEqual(ci.block(0, ci.MOST - 1, ci.MOST), (0, ci.MOST - 1))
        for args, code in (((5, 9, 4), "QUANTITY_DOES_NOT_FIT_RANGE"), ((9, 5, 1), "RANGE_NOT_READABLE"), ((-1, 1, 3), "RANGE_NOT_READABLE"), ((0, ci.MOST, ci.MOST + 1), "RANGE_NOT_READABLE")):
            with self.assertRaises(ValueError) as e:
                ci.block(*args)
            self.assertEqual(str(e.exception), code)

    def test_10000_random_sequences_unit_by_unit(self):
        """C4: ranges here, single units in the second program."""
        rnd = random.Random(1)
        for n in range(10000):
            first = rnd.randrange(0, 50)
            last = first + rnd.randrange(0, 40)
            taken, units = {}, second.Units(first, last)
            for step in range(rnd.randrange(1, 9)):
                if taken and rnd.random() < 0.25:
                    name = rnd.choice(list(taken))
                    del taken[name]
                    units.give_back(name)
                    continue
                a = rnd.randrange(max(0, first - 2), last + 3)
                b = a + rnd.randrange(0, 12)
                fits = first <= a and b <= last and not any(ci.overlap((a, b), t) for t in taken.values())
                self.assertEqual(units.take(step, a, b), fits)
                if fits:
                    taken[step] = (a, b)
            left = ci.free((first, last), list(taken.values()))
            self.assertEqual({x for a, b in left for x in range(a, b + 1)}, units.left)
            self.assertEqual(ci.size(left) + ci.size(taken.values()), last - first + 1)
            self.assertTrue(all(a <= b for a, b in left) and all(x[1] + 1 < y[0] for x, y in zip(left, left[1:])))

    def test_ranges_outside_the_block_take_nothing_away(self):
        self.assertEqual(ci.free((10, 20), [(1, 5), (25, 30)]), [(10, 20)])
        self.assertEqual(ci.free((10, 20), [(1, 12), (12, 14), (19, 30)]), [(15, 18)])
        self.assertEqual(ci.free((10, 20), [(10, 20)]), [])

    def test_periods(self):
        p = lambda rows, start="2025-01-01", lost=False: ci.periods([(k, d(a), d(b)) for k, a, b in rows], d(start) if start else None, lost)
        self.assertEqual(p([("a", "2025-01-01", "2025-06-30"), ("b", "2025-07-01", "2025-12-31")]), [])
        f = p([("b", "2025-06-30", "2025-12-31"), ("a", "2025-01-01", "2025-06-30")])
        self.assertEqual((self.codes(f), f[0]["detail"]), ([("PERIODS_OVERLAP", "BLOCKS", ["a", "b"])], {"first": "2025-06-30", "last": "2025-06-30"}))
        f = p([("a", "2025-01-01", "2025-06-30"), ("b", "2025-07-03", "2025-12-31")])
        self.assertEqual((self.codes(f), f[0]["detail"]), ([("PERIODS_LEAVE_A_GAP", "WARNING", ["a", "b"])], {"days": 2}))
        self.assertEqual(p([("a", "2025-01-01", "2025-06-30"), ("b", "2025-07-02", "2025-12-31")], lost=True)[0]["level"], "BLOCKS")
        f = p([("a", "2024-12-31", "2025-06-30")])
        self.assertEqual((self.codes(f), f[0]["detail"]), ([("PERIOD_BEFORE_PROJECT_START", "BLOCKS", ["a"])], {"start": "2025-01-01"}))
        self.assertEqual(p([("a", "2024-12-31", "2025-06-30")], None), [])
        self.assertEqual(self.codes(p([("a", "2025-06-30", "2025-06-29")])), [("PERIOD_ENDS_BEFORE_IT_STARTS", "BLOCKS", ["a"])])
        self.assertEqual(p([("a", "2025-06-30", "2025-06-30")]), [])
        # a long period that covers a short one: the day after the long one is no gap
        self.assertEqual([c for c, *_ in self.codes(p([("a", "2025-01-01", "2025-12-31"), ("b", "2025-02-01", "2025-03-01"), ("c", "2026-01-01", "2026-02-01")]))], ["PERIODS_OVERLAP"])
        three = p([("a", "2025-01-01", "2025-12-31"), ("b", "2025-02-01", "2025-03-01"), ("c", "2025-02-15", "2025-04-01")])
        self.assertEqual([s for _, _, s in self.codes(three)], [["a", "b"], ["a", "c"], ["b", "c"]])

    def test_registry_numbers(self):
        rows = [("p", "VCS", "12"), ("p", "vcs", "1 2"), ("q", "GS", "12"), ("q", "VCS", "13")]
        self.assertEqual(ci.references(rows), [])
        f = ci.references(rows + [("r", "V C S", "12")])
        self.assertEqual((self.codes(f), f[0]["detail"], f[0]["scope"]), ([("REGISTRY_REFERENCE_USED_TWICE", "BLOCKS", ["p", "r"])], {"reference": "12"}, "THIS_ORGANIZATION_ONLY"))

    def row(self, i, project="p", source="METER", source_id="m", sha="h", first="2025-01-01", last="2025-01-31", facility="f"):
        return {"id": i, "project": project, "source": source, "source_id": source_id, "sha256": sha, "first": first and d(first), "last": last and d(last), "facility": facility}

    def test_evidence(self):
        e = lambda *rows: self.codes(ci.evidence(list(rows)))
        a = self.row("a")
        self.assertEqual(e(a, self.row("b", "q")), [("EVIDENCE_USED_BY_TWO_PROJECTS", "BLOCKS", ["a", "b"])])
        self.assertEqual(ci.evidence([a, self.row("b", "q")])[0]["detail"], {"projects": ["p", "q"]})
        self.assertEqual(e(a, self.row("b", "q", first="2025-02-01", last="2025-02-28")), [("EVIDENCE_USED_BY_TWO_PROJECTS", "NOTE", ["a", "b"])])
        self.assertEqual(e(a, self.row("b", "q", first="2025-01-31", last="2025-02-28"))[0][1], "BLOCKS")
        self.assertEqual(e(a, self.row("b", "q", first=None))[0][1], "BLOCKS")  # an unknown time is no excuse
        self.assertEqual(e(self.row("a", source="DOCUMENT"), self.row("b", "q", source="DOCUMENT"))[0][1], "NOTE")
        self.assertEqual(e(a, self.row("b")), [("EVIDENCE_LISTED_TWICE", "WARNING", ["a", "b"])])
        self.assertEqual(e(a, self.row("b", first="2025-02-01", last="2025-02-28", sha="i")), [])
        self.assertEqual(e(a, self.row("b", "q", source_id="n")), [("EVIDENCE_USED_BY_TWO_PROJECTS", "BLOCKS", ["a", "b"])])  # another number, the same content
        self.assertEqual(e(self.row("a", sha=""), self.row("b", "q", source_id="n", sha="")), [])
        bill = self.row("b", source="BILL", source_id="n", sha="i")
        self.assertEqual(e(a, bill), [("METER_AND_BILL_FOR_THE_SAME_TIME", "WARNING", ["a", "b"])])
        self.assertEqual(e(a, {**bill, "facility": "g"}) + e({**a, "facility": None}, {**bill, "facility": None}) + e(a, {**bill, "first": d("2025-02-01"), "last": d("2025-02-02")}) + e(a, {**bill, "source": "ACTIVITY"}), [])
        self.assertEqual(e({**a, "sha256": "x", "source_id": "1"}, self.row("c", source_id="2", sha="y")), [])  # two meters of one factory
        self.assertEqual(e(a, {**bill, "sha256": "h"}), [("EVIDENCE_LISTED_TWICE", "WARNING", ["a", "b"])])  # named once, by the stronger reason
        self.assertEqual([s for _, _, s in e(a, self.row("b"), self.row("c"))], [["a", "b"], ["a", "c"], ["b", "c"]])

    def test_the_same_kind_at_one_factory(self):
        self.assertEqual(self.codes(ci.same_place([("p", "f", "SOLAR"), ("q", "f", "SOLAR"), ("r", "g", "SOLAR"), ("s", None, "SOLAR"), ("t", None, "SOLAR"), ("u", "f", "BIOCHAR")])), [("SAME_KIND_AT_SAME_FACILITY", "WARNING", ["p", "q"])])

    def test_claims(self):
        y = (d("2025-01-01"), d("2025-12-31"))
        unit, book = ("l", "f", *y, 5), ("i", {"f"}, *y)
        self.assertEqual(self.codes(ci.claims([unit], [book], [])), [("REDUCTION_ALSO_IN_OWN_INVENTORY", "WARNING", ["l", "i"])])
        later = (d("2026-01-01"), d("2026-12-31"))
        self.assertEqual(ci.claims([(*unit[:4], 0)], [book], []) + ci.claims([unit], [("i", {"g"}, *y)], []) + ci.claims([unit], [("i", {"f"}, *later)], []), [])
        self.assertEqual(self.codes(ci.claims([(*unit[:4], 0)], [], [("c", "f", *y)])), [("ENERGY_ALSO_CLAIMED_BY_CERTIFICATE", "BLOCKS", ["l", "c"])])
        self.assertEqual(ci.claims([unit], [], [("c", "g", *y), ("c", "f", *later)]) + ci.claims([("l", None, *y, 0)], [], [("c", None, *y)]), [])

    def test_vintage(self):
        w = [(d("2025-01-01"), d("2025-06-30")), (d("2026-01-01"), d("2026-12-31"))]
        self.assertEqual(ci.vintage("l", d("2025-01-01"), d("2025-06-30"), w) + ci.vintage("l", d("2026-02-01"), d("2026-03-01"), w), [])
        for a, b in (("2025-01-01", "2025-07-01"), ("2024-12-31", "2025-02-01"), ("2025-06-01", "2026-02-01")):
            self.assertEqual(self.codes(ci.vintage("l", d(a), d(b), w)), [("VINTAGE_OUTSIDE_MONITORED_PERIODS", "WARNING", ["l"])])


class Market(unittest.TestCase):
    X = {"quantity_t": D(1000), "price": D(10), "delivered_pct": D(80), "cost_each": D(1), "cost_yearly": D(500), "fee_pct": D(5)}

    def test_units_and_currency(self):
        self.assertEqual([cm.per_tonne(D(5), u) for u in ("tCO2e", "kgCO2e", "ktCO2e", "MtCO2e")], [D(5), D(5000), D("0.005"), D("0.000005")])
        self.assertAlmostEqual(cm.per_tonne(D(10), "short_tCO2e"), D("11.0231131092"), 9)  # one short ton is 2000 pounds of 0.45359237 kg
        self.assertEqual(cm.convert(D("4.5"), D(120)), D(540))
        for bad in (D(0), D(-1)):
            with self.assertRaisesRegex(ValueError, "RATE_NOT_POSITIVE"):
                cm.convert(D(1), bad)

    def row(self, price, day="2026-01-01", **kw):
        return {"currency": "USD", "programme": "VCS", "category": "BIOCHAR", "vintage": 2024, "basis": "TRADE", "price_t": D(price), "observed_on": day, **kw}

    def test_a_summary_never_mixes(self):
        s = cm.summary([self.row(3, "2026-02-01"), self.row(1), self.row(8, "2025-01-01"), self.row(4, vintage=2025), self.row(5, currency="EUR"), self.row(6, basis="OFFER"), self.row(7, programme="GS"), self.row(9, category="METHANE")])
        self.assertEqual(len(s), 6)
        g = next(x for x in s if x["count"] == 3)
        self.assertEqual({k: g[k] for k in ("low", "middle", "high", "first", "last", "vintage", "currency", "programme", "category", "basis")},
                         {"low": D(1), "middle": D(3), "high": D(8), "first": "2025-01-01", "last": "2026-02-01", "vintage": "2024", "currency": "USD", "programme": "VCS", "category": "BIOCHAR", "basis": "TRADE"})
        self.assertEqual(cm.summary([self.row(1), self.row(2), self.row(4), self.row(9)])[0]["middle"], D(3))
        self.assertEqual(cm.summary([]), [])
        self.assertEqual(cm.comparable(self.row(1), self.row(2, vintage=2025, basis="OFFER")), ["VINTAGE", "BASIS"])
        self.assertEqual(cm.comparable(self.row(1), self.row(2, "2020-01-01")), [])

    def test_a_scenario_by_hand(self):
        # 800 t at 10 = 8000, less 5 % = 7600, less 800 for each tonne = 6800, less 500 = 6300 a year
        r = cm.scenario(self.X, 2, D(0), D(600), D(10))
        self.assertEqual((r["result"], r["yearly"], r["nature"]), (D(12000), [{"year": 1, "value": D(6300)}, {"year": 2, "value": D(6300)}], "SCENARIO_NOT_EXPECTED_EARNINGS"))
        self.assertEqual(cm.scenario(self.X, 1, D(5), D(0), D(0))["result"], D(6000))
        bars = {b["input"]: b for b in r["sensitivity"]}
        self.assertEqual((bars["price"]["low"], bars["price"]["high"], bars["price"]["span"]), (D(10480), D(13520), D(3040)))  # one tenth of 7600, twice, both ways
        self.assertEqual((bars["fee_pct"]["low"], bars["fee_pct"]["high"], bars["fee_pct"]["span"]), (D(12080), D(11920), D(160)))
        self.assertEqual([b["input"] for b in r["sensitivity"]], ["price", "delivered_pct", "quantity_t", "cost_each", "cost_yearly", "fee_pct"])
        # nothing is left at a price p with 1520 p = 1600 + 1000 + 600
        self.assertAlmostEqual(r["break_even_price"], D(3200) / 1520, 20)

    def test_a_share_never_passes_the_whole(self):
        bars = {b["input"]: b for b in cm.scenario({**self.X, "delivered_pct": D(95), "fee_pct": D(100)}, 1, D(0), D(0), D(20))["sensitivity"]}
        self.assertEqual(bars["delivered_pct"]["high"], D(-1500))
        self.assertEqual(bars["fee_pct"]["high"], D(-1450))

    def test_no_break_even_when_there_is_none(self):
        self.assertIsNone(cm.scenario({**self.X, "delivered_pct": D(0)}, 1, D(0), D(0), D(10))["break_even_price"])
        self.assertEqual(cm.scenario({**self.X, "cost_each": D(0), "cost_yearly": D(0)}, 1, D(0), D(0), D(10))["break_even_price"], D(0))

    def test_what_is_out_of_range(self):
        bad = [dict(x={**self.X, k: v}) for k in cm.INPUTS for v in (None, D(-1), D("NaN"), D("Infinity"))] + [dict(x={**self.X, k: D("100.1")}) for k in ("delivered_pct", "fee_pct")]
        bad += [dict(years=0), dict(years=101), dict(spread=D(-1)), dict(spread=D("100.1")), dict(rate=D(-100))]
        for kw in bad:
            with self.assertRaisesRegex(ValueError, "ASSUMPTION_OUT_OF_RANGE"):
                cm.scenario(kw.get("x", self.X), kw.get("years", 1), kw.get("rate", D(1)), D(0), kw.get("spread", D(1)))
        for kw in (dict(years=100), dict(spread=D(0)), dict(spread=D(100)), dict(rate=D("-99.9")), dict(x={**self.X, "delivered_pct": D(100), "fee_pct": D(100)}), dict(x={**self.X, "quantity_t": D(100000)}), dict(x={k: D(0) for k in self.X})):
            cm.scenario(kw.get("x", self.X), kw.get("years", 1), kw.get("rate", D(1)), D(0), kw.get("spread", D(1)))

    def test_5000_random_scenarios_in_exact_fractions(self):
        """M5."""
        rnd = random.Random(11)
        for _ in range(5000):
            x = {"quantity_t": D(rnd.randrange(1, 10 ** 8)) / 100, "price": D(rnd.randrange(0, 10 ** 5)) / 100, "delivered_pct": D(rnd.randrange(0, 1001)) / 10, "cost_each": D(rnd.randrange(0, 2000)) / 100, "cost_yearly": D(rnd.randrange(0, 10 ** 7)) / 100,
                 "fee_pct": D(rnd.randrange(0, 1001)) / 10}
            years, rate, first = rnd.randrange(1, 41), D(rnd.randrange(-50, 300)) / 10, D(rnd.randrange(0, 10 ** 8)) / 100
            want = second.present_value(x, years, rate, first)
            self.assertLessEqual(abs(F(cm.value(x, years, rate, first)) - want), max(abs(want), 1) / 10 ** 9)
            unit, price = rnd.choice(list(cm.TONNES)), D(rnd.randrange(1, 10 ** 6)) / 1000
            tonnes = {"tCO2e": F(1), "kgCO2e": F(1, 1000), "ktCO2e": F(1000), "MtCO2e": F(10 ** 6), "short_tCO2e": F(2000) * F("0.45359237") / 1000}[unit]
            want = F(price) / tonnes * F(rate + 31)
            self.assertLessEqual(abs(F(cm.convert(cm.per_tonne(price, unit), rate + 31)) - want), want / 10 ** 9)

    def test_money(self):
        self.assertEqual([cm.money(v) for v in (None, D("0.125"), D("0.135"), D("1E+3"), D("-0.5"))], [None, "0.12", "0.14", "1000.00", "-0.50"])


if __name__ == "__main__":
    unittest.main()
