"""P06 through the API: approved base year to plan, saved versions, review by a second person, tampering, exports, and what a plan
may never do. The calculation itself is tested in test_esg_p06_engine.py."""
import copy
import csv
import hashlib
import io
import json
import re
import sys
import threading
import unittest
from pathlib import Path
from unittest import mock

sys.path[:0] = [str(Path(__file__).parent), str(Path(__file__).parent / "validation")]
from test_esg_p05_climate import ClimateCase  # noqa: E402  (configures the environment first)
from test_esg_demo_fixture import TestDemoFixture  # noqa: E402
from decarb_cases import SURVEY, a, measure  # noqa: E402
from decarb_demo_check import check
from decarb_reference import Reference  # noqa: E402

from sqlalchemy import text  # noqa: E402
from sqlalchemy.exc import DBAPIError  # noqa: E402
from esg_rag import decarb_plan as dp, decarb_service  # noqa: E402
from esg_rag.auth import ROLE_PERMISSIONS  # noqa: E402
from esg_rag.decarb_tables import DecarbReview, DecarbScenario  # noqa: E402
from esg_rag.ledger_models import AuditEvent, ReportSnapshot  # noqa: E402

D = "/decarbonization"
OWN = ("esg_decarb_scenario", "esg_decarb_review", "esg_audit_event")


class StudioCase(ClimateCase):
    def setUp(self):
        super().setUp()
        decarb_service.TABLES.held.clear()
        self.add_member(self.org_a, "steward-a", "esg_admin")
        self.fill([1000] * 12 + [100_000] * 12)
        self.calculate()
        self.plan = {
            "period_id": self.period, "first_year": 2027, "years": 5, "basis": "location", "currency": "BDT", "currencies": {}, "rate_basis": "real",
            "economy": {k: a(v) for k, v in {"discount_pct": 8, "growth_pct": 0, "grid_change_pct": 0, "price_change_pct": 0}.items()},
            "sites": {self.fac: {k: a(v) for k, v in SURVEY.items()}},
            "measures": [measure("led_lighting", facility=self.fac), measure("hvac_optimization", facility=self.fac, capex=2_500_000)],
            "limits": {"budget": 3_000_000, "yearly_budgets": None, "target_pct": 5, "target_year": 2030}, "objective": "max_reduction"}

    def answer(self, res, status):
        """The body, or the code of a refusal."""
        return res.json() if status < 400 else res.headers.get("x-error-code")

    def calculated(self, plan=None, who="viewer-a", status=200):
        return self.answer(self.call("POST", who, f"{D}/calculate", plan or self.plan, status), status)

    def saved(self, who="contrib-a", status=201, **kw):
        return self.answer(self.call("POST", who, f"{D}/scenarios", {"name": "First plan", "plan": self.plan, **kw}, status), status)

    def export(self, sid, fmt="json"):
        return self.call("GET", "viewer-a", f"{D}/scenarios/{sid}/export?format={fmt}", status=200)

    def ledger(self):
        """Every row outside this phase's own tables."""
        with self.engine.connect() as c:
            names = [t for t in self.tables() if t not in OWN]
            return {t: sorted(map(repr, c.execute(text(f"SELECT * FROM {t}")).all())) for t in names}

    def tables(self):
        from esg_rag.database import EsgBase
        return sorted(t for t in EsgBase.metadata.tables if t.startswith("esg_"))


class FromRecordsToPlan(StudioCase):
    def test_base_year_equals_the_approved_calculation(self):
        run = self.call("GET", "viewer-a", f"/periods/{self.period}/calculations", status=200).json()["items"][0]
        b = self.call("GET", "viewer-a", f"{D}/context?period_id={self.period}", status=200).json()["baseline"]
        self.assertEqual((b["calculation_run_id"], b["input_sha256"], b["problems"]), (run["id"], run["input_sha256"], []))
        for k in ("scope1_kg", "scope2_location_kg"):
            self.assertAlmostEqual(b["totals"][k], float(run[k]), places=6)
        self.assertEqual(b["sites"][0]["purchased_kwh"], [100_000] * 12)

    def test_result_is_labelled_and_equal_to_the_second_program(self):
        r = self.calculated()
        self.assertEqual((r["status"], r["kind"], r["data_class"], r["forecast_used"], r["scope3"], r["carbon_price"]),
                         ("OPTIMAL", "SCENARIO", "PLANNING_ONLY", False, "NOT_ESTIMATED", "NONE_ASSUMED"))
        self.assertIn("not a carbon credit", r["notice"])
        self.assertIsNone(r["uncertainty"]["combined"])
        base = self.call("GET", "viewer-a", f"{D}/context?period_id={self.period}", status=200).json()["baseline"]
        ids, v = Reference(base, self.plan).best()
        self.assertEqual(tuple(r["portfolio"]["measures"]), ids)
        self.assertAlmostEqual(r["portfolio"]["avoided_kg"], -v["emissions"] / 1000, places=2)

    def test_real_organization_starts_empty(self):
        c = self.call("GET", "viewer-a", f"{D}/context?period_id={self.period}", status=200).json()
        self.assertEqual((c["inputs"]["measures"], c["inputs"]["sites"], c["inputs"]["economy"], c["inputs"]["limits"]["budget"]), ([], {}, {}, None))
        self.assertEqual((c["capability"]["status"], c["library"]["engineering_review"]), ("EXPERIMENTAL", "NOT_REVIEWED_BY_AN_OUTSIDE_ENGINEER"))
        self.assertNotIn("ILLUSTRATIVE", json.dumps(c["inputs"]))

    def test_missing_month_missing_calculation_and_old_calculation_are_refused(self):
        with self.Session() as db:
            db.execute(text("UPDATE esg_activity_record SET status = 'DRAFT', reviewed_by = NULL, reviewed_at = NULL WHERE activity_start = '2025-04-01'"))
            db.commit()
        r = self.calculated()
        self.assertEqual((r["status"], r["portfolio"]), ("REFUSED", None))
        self.assertIn("BASE_PERIOD_INCOMPLETE", [x["code"] for x in r["reasons"]])
        self.assertTrue({"CALCULATION_OUT_OF_DATE", "NO_CALCULATION"} & {x["code"] for x in r["reasons"]})
        self.assertEqual(self.saved(status=409), "PLAN_WITHOUT_RESULT")

    def test_impossible_requests(self):
        for change in ({"years": 0}, {"years": 31}, {"first_year": 1999}, {"basis": "both"}, {"extra": 1}, {"currency": "taka"},
                       {"limits": {"budget": -1, "target_year": 2030}}, {"limits": {"budget": 1, "target_year": 2030, "yearly_budgets": [-5]}},
                       {"measures": [{**self.plan["measures"][0], "id": "=1+1"}]}, {"measures": self.plan["measures"] * 41}):
            with self.subTest(str(change)[:60]):
                self.calculated({**self.plan, **change}, status=422)
        self.assertEqual(self.calculated({**self.plan, "limits": {**self.plan["limits"], "target_year": 2040}}, status=422), "TARGET_YEAR_OUTSIDE_PLAN")
        self.calculated({**self.plan, "period_id": "nobody"}, status=404)

    def test_kept_combinations_never_answer_for_other_assumptions(self):
        first = self.calculated()
        self.assertFalse(first["reused_combinations"])
        same = self.calculated({**self.plan, "limits": {**self.plan["limits"], "budget": 9e6}})
        self.assertTrue(same["reused_combinations"])
        self.assertEqual(len(same["portfolio"]["measures"]), 2)
        for path, value in ((("sites", self.fac, "price_electricity", "value"), 11), (("economy", "discount_pct", "value"), 9), (("measures", 0, "values", "capex", "value"), 1_000_001),
                            (("measures", 0, "use"), "off"), (("years",), 6), (("basis",), "market"), (("limits", "target_year"), 2031), (("measures", 0, "values", "capex", "source"), "other")):
            other = copy.deepcopy(self.plan)
            spot = other
            for k in path[:-1]:
                spot = spot[k]
            spot[path[-1]] = value
            with self.subTest(path):
                got = self.calculated(other)
                self.assertFalse(got["reused_combinations"])
                decarb_service.TABLES.held.clear()
                self.assertEqual(self.calculated(other)["result_sha256"], got["result_sha256"])
        self.calculated()
        with self.Session() as db:
            db.execute(text("UPDATE esg_activity_record SET quantity = 200000 WHERE activity_start = '2025-04-01'"))
            db.commit()
        self.calculate()
        self.assertFalse(self.calculated()["reused_combinations"])

    def test_many_people_at_once_get_the_same_answer(self):
        base = self.call("GET", "viewer-a", f"{D}/context?period_id={self.period}", status=200).json()["baseline"]
        budgets, got = [0, 1e6, 3e6, 9e6] * 4, {}
        expected = {b: dp.sha(dp.run(base, {**self.plan, "limits": {**self.plan["limits"], "budget": b}})) for b in set(budgets)}

        def work(i, b):
            plan = {**self.plan, "limits": {**self.plan["limits"], "budget": b}}
            tables, _ = decarb_service.TABLES.get(decarb_service.TABLES.key("o", base, plan), dp.Plan(base, plan).tables)
            got[i] = dp.sha(dp.run(base, plan, lambda _: tables)) == expected[b]

        threads = [threading.Thread(target=work, args=x) for x in enumerate(budgets)]
        [t.start() for t in threads]
        [t.join() for t in threads]
        self.assertEqual(list(got.values()), [True] * 16)


class VersionsAndPeople(StudioCase):
    def test_a_changed_assumption_makes_a_new_version_and_keeps_the_old_one(self):
        one = self.saved()
        before = self.export(one["id"]).content
        self.plan["measures"][0]["values"]["capex"]["value"] = 1_100_000
        two = self.saved(plan_key=one["plan_key"], base_version=1, note="New offer")
        self.assertEqual((one["version"], two["version"], one["plan_key"] == two["plan_key"]), (1, 2, True))
        self.assertNotEqual(one["scenario_sha256"], two["scenario_sha256"])
        self.assertEqual(json.loads(self.export(one["id"]).content)["result"], json.loads(before)["result"])
        detail = self.call("GET", "viewer-a", f"{D}/scenarios/{one['id']}", status=200).json()
        self.assertEqual((detail["newest_version"], detail["base_year_changed"]), (2, False))
        listed = self.call("GET", "viewer-a", f"{D}/scenarios", status=200).json()
        self.assertEqual((listed["total"], {x["version"] for x in listed["items"]}), (2, {1, 2}))

    def test_two_people_saving_at_once_do_not_overwrite_each_other(self):
        one = self.saved()
        self.saved(who="steward-a", plan_key=one["plan_key"], base_version=1)
        self.assertEqual(self.saved(plan_key=one["plan_key"], base_version=1, status=409), "PLAN_CHANGED_MEANWHILE")
        self.assertEqual(self.saved(plan_key=one["plan_key"], status=409), "PLAN_CHANGED_MEANWHILE")
        self.assertEqual(self.saved(plan_key="not-there", base_version=1, status=404), "PLAN_NOT_FOUND")

    def test_figures_are_worked_out_again_and_never_taken_from_the_browser(self):
        shown = self.calculated()
        self.saved(result_sha256=shown["result_sha256"])
        self.plan["measures"][0]["values"]["capex"]["value"] += 1
        self.assertEqual(self.saved(result_sha256=shown["result_sha256"], status=409), "PLAN_RESULT_CHANGED")
        self.saved(result=shown, status=422)

    def test_who_may_do_what(self):
        sid = self.saved()["id"]
        people = {"viewer-a": "executive_viewer", "contrib-a": "data_contributor", "auditor-a": "auditor", "steward-a": "esg_admin"}
        for who, role in people.items():
            allowed = ROLE_PERMISSIONS[role]
            with self.subTest(role):
                self.calculated(who=who)
                self.saved(who=who, status=201 if "write" in allowed else 403)
                if "review" not in allowed:
                    self.call("POST", who, f"{D}/scenarios/{sid}/review", {"decision": "ASSUMPTIONS_CHECKED", "comment": "fine"}, 403)
        for path in ("context", "scenarios", f"scenarios/{sid}", f"scenarios/{sid}/verify", f"scenarios/{sid}/export"):
            self.assertEqual(self.client.get(f"/api/esg{D}/{path}").status_code, 401)

    def test_review_needs_a_second_person_and_happens_once(self):
        sid = self.saved(who="steward-a")["id"]
        body = {"decision": "ASSUMPTIONS_CHECKED", "comment": "Offers compared"}
        self.call("POST", "steward-a", f"{D}/scenarios/{sid}/review", body, 403)
        self.call("POST", "user-a", f"{D}/scenarios/{sid}/review", {**body, "decision": "APPROVED_FOR_INVESTMENT"}, 422)
        made = self.call("POST", "user-a", f"{D}/scenarios/{sid}/review", body, 201).json()
        self.assertEqual((made["reviewed_by"], made["decision"]), ("user-a", "ASSUMPTIONS_CHECKED"))
        self.assertEqual(self.call("POST", "auditor-a", f"{D}/scenarios/{sid}/review", body, 409).headers["x-error-code"], "PLAN_ALREADY_REVIEWED")
        with self.Session() as db:
            actions = [e.action for e in db.query(AuditEvent).filter(AuditEvent.action.like("decarb%")).order_by(AuditEvent.id)]
        self.assertEqual(sorted(actions), ["decarb_scenario.review", "decarb_scenario.save"])

    def test_another_organization_sees_nothing(self):
        sid = self.saved()["id"]
        for method, path, body in (("GET", "", None), ("GET", "/verify", None), ("GET", "/export", None), ("POST", "/review", {"decision": "ASSUMPTIONS_CHECKED", "comment": "mine"})):
            res = self.client.request(method, f"/api/esg{D}/scenarios/{sid}{path}", json=body, headers=self.other_headers())
            self.assertEqual(res.status_code, 404, path)
        self.assertEqual(self.client.get(f"/api/esg{D}/scenarios", headers=self.other_headers()).json()["items"], [])
        self.assertEqual(self.client.post(f"/api/esg{D}/calculate", json=self.plan, headers=self.other_headers()).status_code, 404)

    def other_headers(self):
        from esg_harness import auth
        return auth("user-b", self.org_b)


class NothingButAPlan(StudioCase):
    def test_locked_report_and_ledger_stay_the_same(self):
        snap = self.lock(self.calc())
        report, before = self.report(snap).content, self.ledger()
        sid = self.saved()["id"]
        self.calculated()
        self.call("POST", "viewer-a", f"{D}/sensitivity", self.plan, 200)
        self.call("GET", "viewer-a", f"{D}/scenarios/{sid}/verify", status=200)
        self.export(sid), self.export(sid, "csv")
        self.call("POST", "user-a", f"{D}/scenarios/{sid}/review", {"decision": "ASSUMPTIONS_CHECKED", "comment": "fine"}, 201)
        self.assertEqual(self.ledger(), before)
        self.assertEqual(self.report(snap).content, report)
        with self.Session() as db:
            self.assertEqual((db.query(ReportSnapshot).count(), db.query(DecarbScenario).count(), db.query(DecarbReview).count()), (1, 1, 1))

    def test_no_inventory_export_mentions_a_plan(self):
        sid = self.saved(name="Secret plan name")["id"]
        snap = self.lock(self.calc())
        text_ = self.report(snap).text + self.call("GET", "viewer-a", f"/snapshots/{snap['id']}/export?format=csv", status=200).text
        for word in ("Secret plan name", sid, "PLANNING", "scenario", "decarb"):
            self.assertNotIn(word, text_)

    def test_the_ledger_does_not_know_the_studio(self):
        package = Path(decarb_service.__file__).parent
        users = sorted(p.name for p in package.glob("*.py") if not p.name.startswith(("decarb_", "carbon_"))
                       and re.search(r"decarb_(service|plan|model|optimizer|economics|tables|router)|esg_decarb", p.read_text(encoding="utf-8")))
        self.assertEqual(users, ["router.py", "tenancy.py"])
        # Carbon Projects (P10) can point at a saved plan, which never counts as evidence. It calculates none.
        self.assertEqual({m for p in package.glob("carbon_*.py") for m in re.findall(r"decarb_\w+", p.read_text(encoding="utf-8"))}, {"decarb_tables"})
        for name in ("decarb_plan.py", "decarb_model.py", "decarb_optimizer.py", "decarb_economics.py"):
            code = (package / name).read_text(encoding="utf-8")
            self.assertNotRegex(code, r"climate_forecast|import time|random|requests|httpx|urllib|sqlalchemy")

    def test_exports_are_planning_documents(self):
        sid = self.saved(name='=HYPERLINK("http://x")')["id"]
        self.plan["measures"][0]["values"]["capex"]["source"] = "x"
        res = self.export(sid)
        doc = res.json()
        self.assertEqual((doc["document"], doc["data_class"], res.headers["x-data-class"]), ("CARBONOS_PLANNING_SCENARIO", "PLANNING_ONLY", "PLANNING_ONLY"))
        self.assertEqual(hashlib.sha256(res.content).hexdigest(), res.headers["x-content-sha256"])
        self.assertIn("PLANNING-ONLY", res.headers["content-disposition"])
        table = self.export(sid, "csv")
        rows = list(csv.reader(io.StringIO(table.text)))
        self.assertEqual(rows[1], ["data_class", "PLANNING_ONLY"])
        self.assertIn("not a carbon credit", rows[2][1])
        self.assertFalse([x for r in rows for x in r if x.startswith(("=", "@", "\t"))])
        figures = {r[0]: r[1] for r in rows if len(r) > 1}
        self.assertAlmostEqual(float(figures["investment"]), doc["result"]["portfolio"]["capex"])
        self.assertAlmostEqual(float(figures["avoided_over_the_plan"]) * 1000, doc["result"]["portfolio"]["avoided_kg"], places=3)
        central = next(c for c in doc["sensitivity"]["cases"] if c["name"] == "central")
        self.assertAlmostEqual(central["npv"], doc["result"]["portfolio"]["npv"], places=2)
        self.assertEqual(sum(r[:2] == ["discount", side] for r in rows for side in ("low", "high") if len(r) > 1), 2)

    def test_the_what_if_cases_are_the_same_when_their_process_was_killed(self):
        ask = lambda: self.call("POST", "viewer-a", f"{D}/sensitivity", self.plan, 200).json()["cases"]
        first = ask()
        pool = decarb_service._apart["pool"]
        decarb_service._apart["answers"].clear()
        for worker in list(pool._processes.values()):
            worker.kill()
            worker.join()
        self.assertEqual(ask(), first)
        self.assertFalse(decarb_service._apart["answers"])  # the broken calculation is not kept
        self.assertEqual(ask(), first)
        self.assertIsNot(decarb_service._apart["pool"], pool)

    def test_saving_shares_the_what_if_cases_only_with_the_very_same_plan(self):
        held = decarb_service._apart["answers"]
        held.clear()
        shown = self.call("POST", "viewer-a", f"{D}/sensitivity", self.plan, 200).json()
        shown.pop("calculated_at")
        sid = self.saved()["id"]
        self.assertEqual(len(held), 1)  # one calculation for the page and for the version
        self.assertEqual(self.export(sid).json()["sensitivity"], shown)

        def ask(user="viewer-a", change=None):
            plan = copy.deepcopy(self.plan)
            if change:
                change(plan)
            before = len(held)
            self.call("POST", user, f"{D}/sensitivity", plan, 200)
            return len(held) - before

        self.assertEqual(ask(), 0)
        for name, change in {
                "budget": lambda p: p["limits"].update(budget=p["limits"]["budget"] - 1),
                "objective": lambda p: p.update(objective=next(g for g in decarb_service.dp.GOALS if g != p["objective"])),
                "assumption": lambda p: p["measures"][0]["values"]["capex"].update(value=p["measures"][0]["values"]["capex"]["value"] + 1)}.items():
            with self.subTest(name):
                self.assertEqual(ask(change=change), 1)
        with mock.patch.object(decarb_service.dp.opt, "SOLVER", "another-program"):
            self.assertEqual(ask(), 1)
        base = {"sha256": "x"}
        with mock.patch.object(decarb_service, "_process") as process:
            for organization in ("one", "two", "one"):
                decarb_service._sensitivity(organization, base, {})
            self.assertEqual(process.return_value.submit.call_count, 2)  # another organization never meets the answer
        held.clear()

    def test_a_stored_version_can_be_worked_out_again(self):
        sid = self.saved()["id"]
        v = self.call("GET", "viewer-a", f"{D}/scenarios/{sid}/verify", status=200).json()
        self.assertEqual((v["content_intact"], v["same_program"], v["reproduced"]), (True, True, True))

    def test_versions_and_reviews_cannot_be_changed_or_deleted(self):
        sid = self.saved()["id"]
        self.call("POST", "user-a", f"{D}/scenarios/{sid}/review", {"decision": "ASSUMPTIONS_CHECKED", "comment": "fine"}, 201)
        for sql in ("UPDATE esg_decarb_scenario SET name = 'x'", "DELETE FROM esg_decarb_scenario", "UPDATE esg_decarb_review SET decision = 'SENT_BACK'", "DELETE FROM esg_decarb_review"):
            with self.subTest(sql), self.engine.connect() as c, self.assertRaisesRegex(DBAPIError, "append-only|permission denied"):
                c.execute(text(sql))
        self.assertTrue(self.call("GET", "viewer-a", f"{D}/scenarios/{sid}/verify", status=200).json()["reproduced"])

    def test_a_changed_stored_version_is_noticed(self):
        sid = self.saved()["id"]
        with self.Session() as db:
            row = db.get(DecarbScenario, sid)
            content = copy.deepcopy(row.content)
            content["result"]["portfolio"]["npv"] = 1e9
            fake = mock.Mock(content=content, content_sha256=row.content_sha256, result_sha256=row.result_sha256, id=sid)
            with mock.patch.object(decarb_service, "_get", return_value=fake), mock.patch.object(decarb_service, "_need"):
                v = decarb_service.verify(db, None, sid)
        self.assertEqual((v["content_intact"], v["reproduced"]), (False, True))

    def test_a_restated_base_year_is_shown_on_old_versions(self):
        sid = self.saved()["id"]
        with self.Session() as db:
            db.execute(text("UPDATE esg_activity_record SET quantity = 200000 WHERE activity_start = '2025-04-01'"))
            db.commit()
        self.calculate()
        d = self.call("GET", "viewer-a", f"{D}/scenarios/{sid}", status=200).json()
        self.assertTrue(d["base_year_changed"])
        self.assertEqual(d["baseline"]["sites"][0]["purchased_kwh"][3], 100_000)


class DemonstrationPlan(TestDemoFixture):
    """The fictional company's plan: complete, labelled, reproducible and equal to the second program."""

    def test_the_ten_steps_have_figures(self):
        h = self.as_("contributor")
        c = self.ok(self.client.get(f"/api/esg{D}/context", headers=h))
        self.assertEqual((c["origin"], c["baseline"]["problems"], c["baseline"]["status"]), ("FICTIONAL_DEMONSTRATION", [], "LOCKED"))
        self.assertAlmostEqual(c["baseline"]["totals"]["scope1_kg"], 4_053_888.250377, places=2)
        plan = c["inputs"]
        given = [x for s in plan["sites"].values() for x in s.values()] + list(plan["economy"].values()) + [x for m in plan["measures"] for x in m["values"].values()]
        self.assertEqual({x["class"] for x in given}, {"ILLUSTRATIVE"})
        r = self.ok(self.client.post(f"/api/esg{D}/calculate", json=plan, headers=h))
        self.assertEqual((r["status"], r["evidence"]["status"], [x for x in r["candidates"] if not x["eligible"]]), ("OPTIMAL", "ILLUSTRATIVE", []))
        self.assertIn("FICTIONAL_DATA", [x["code"] for x in r["limitations"]])
        ref = Reference(c["baseline"], plan)
        v = ref.value(r["portfolio"]["measures"])
        self.assertAlmostEqual(r["portfolio"]["avoided_kg"], -v["emissions"] / 1000, places=1)
        self.assertAlmostEqual(r["portfolio"]["npv"], -v["cost"] / 100, places=1)
        self.assertLessEqual(r["portfolio"]["capex"], plan["limits"]["budget"])
        found = {(x["objective"], x["budget"]): x["best"] for x in check(c["baseline"], plan)["rows"]}  # every pair of combinations
        for goal, budget in (("max_reduction", 6e7), ("max_reduction", 9e7), ("min_cost", None), ("reach_target", 150e6), ("reach_target", 9e7)):
            with self.subTest(goal=goal, budget=budget):
                p = self.ok(self.client.post(f"/api/esg{D}/calculate", json={**plan, "objective": goal, "limits": {**plan["limits"], "budget": budget}}, headers=h))["portfolio"]
                best = found[(goal, budget)]
                self.assertEqual(p and sorted(p["measures"]), best and best["measures"])
                if best:
                    self.assertAlmostEqual(p["npv"], best["npv"], places=1)
        open_year = self.ok(self.client.get(f"/api/esg{D}/context?period_id={self.seed['periods']['fy2526']}", headers=h))
        self.assertIn("BASE_PERIOD_INCOMPLETE", [x["code"] for x in open_year["baseline"]["problems"]])


for _name in [n for n in dir(TestDemoFixture) if n.startswith("test_")]:
    setattr(DemonstrationPlan, _name, None)  # only the set-up is reused

if __name__ == "__main__":
    unittest.main()
