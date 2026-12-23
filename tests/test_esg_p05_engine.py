"""P05: the forecasting engine and the anomaly rules against a second implementation, by hand and with planted faults."""
import hashlib
import json
import random
import sys
import unittest
import unittest.mock
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "inference"), str(ROOT / "tests/validation")]
import climate_reference as ref  # noqa: E402
from esg_rag import climate_anomalies as ca, climate_forecast as cf  # noqa: E402

CANDIDATE = "fading_growth_1_0.7"
EVIDENCE = ROOT / "docs/carbonos-v4/p05/evidence"


def made_up(seed, n):
    """Season, trend, noise, and now and then a month of zero. Known pattern, not a real factory."""
    r = random.Random(seed)
    season, level, trend = [r.uniform(0.7, 1.3) for _ in range(12)], r.uniform(50, 50000), r.uniform(-0.01, 0.01)
    return [0.0 if r.random() < 0.02 else round(level * (1 + trend * t) * season[t % 12] * r.uniform(0.85, 1.15), 2) for t in range(n)]


class Reference(unittest.TestCase):
    def close(self, mine, other, what):
        np.testing.assert_allclose(np.array(mine, float), np.array([float(x) for x in other]), rtol=1e-9, atol=1e-6, err_msg=what)

    def test_golden_case_followed_by_hand(self):
        out = cf.forecast(np.array(ref.GOLDEN, float), 3, CANDIDATE)
        self.assertEqual(out["model"], CANDIDATE)
        self.close(out["values"], [110 * 1.14, 110 * 1.098, 110 * 1.0686], "110 x (1 + 0.2 x 0.7^k)")
        self.assertEqual(list(cf.predict("seasonal_naive", np.array(ref.GOLDEN), 14)), [110.0] * 11 + [120.0, 110.0, 110.0])
        self.assertAlmostEqual(cf.predict("drift", np.array([10, 12, 14, 16.0]), 2)[1], 20.0)
        self.assertEqual(list(cf.predict("persistence", np.array([1, 5.0]), 2)), [5.0, 5.0])
        self.assertEqual(list(cf.predict("moving_average_3", np.array([1, 2, 3, 7.0]), 1)), [4.0])

    def test_interval_rank_by_hand(self):
        misses = np.array([[1.0], [-2], [3], [-4], [5], [6], [7], [8], [9]])  # 9 misses: rank 0.8 x 10 = 8
        self.assertEqual(cf.misses_to_interval(misses)[0], 8.0)
        self.assertTrue(np.isnan(cf.misses_to_interval(misses[:4])[0]))  # four misses are too few

    def test_forecasts_intervals_and_measures_equal_the_second_implementation(self):
        used = set()
        for seed in range(60):
            n = 24 + seed % 25
            y, steps = made_up(seed, n), 6 if n < 36 else 12
            mine, (model, values, half) = cf.forecast(np.array(y), steps, CANDIDATE), ref.forecast(y, steps)
            if half is None:
                self.assertTrue(np.isnan(mine["half_width"]).any() or mine["model"] != model, seed)
                continue
            used.add(model)
            self.assertEqual(mine["model"], model, seed)
            self.close(mine["values"], values, f"values {seed}")
            self.close(mine["half_width"], half, f"half-widths {seed}")
            self.assertTrue((mine["low"] >= 0).all() and (mine["low"] <= mine["values"]).all() and (mine["values"] <= mine["high"]).all())
            for name in ("seasonal_naive", CANDIDATE):
                other = ref.measures(y, name, steps)
                for key, value in other.items():
                    got = mine["backtest"][name][key]
                    self.assertEqual(got is None, value is None, (seed, name, key))
                    if value is not None:
                        self.assertAlmostEqual(got, value, delta=1e-6 * max(1, abs(value)), msg=f"{seed} {name} {key}")
        self.assertEqual(len(used), 2, "both outcomes of the gate were compared")

    def test_first_flag_equals_the_second_implementation(self):
        found = 0
        for seed in range(80):
            y = [v or 1.0 for v in made_up(seed, 36)]
            if seed % 2:
                y[22 + seed % 10] *= random.Random(seed).choice([0.4, 1.7, 2.2])
            if ca.scale_jumps(y):
                continue
            other = ref.first_unexpected(y)
            mine = ca.unexpected(y)
            self.assertEqual(mine[0].index if mine else None, other[0] if other else None, seed)
            if other:
                found += 1
                self.assertAlmostEqual(mine[0].expected, other[1], delta=1e-6 * other[1])
                self.assertAlmostEqual(mine[0].details["limit_share"], other[2], places=9)
        self.assertGreater(found, 20)


class NoLookingAhead(unittest.TestCase):
    def test_later_values_do_not_change_earlier_tests(self):
        y = np.array(made_up(3, 40))
        for model in cf.MODELS:
            first = max(24, cf.MODELS[model]["needs"])
            before = cf.rolling_origin(y, model, 3, first)
            changed = y.copy()
            changed[34:] *= 50
            after = cf.rolling_origin(changed, model, 3, first)
            sees = 34 - 3 - first + 1  # origins whose three months end before the change
            np.testing.assert_array_equal(before[:sees], after[:sees], err_msg=model)

    def test_a_model_receives_only_the_months_before_its_origin(self):
        lengths = []
        with unittest.mock.patch.dict(cf.MODELS, {"spy": {"fn": lambda y, h: (lengths.append(len(y)), np.zeros(h))[1], "needs": 12}}):
            cf.rolling_origin(np.arange(30.0), "spy", 6, 12)
        self.assertEqual(lengths, list(range(12, 30)))

    def test_later_months_do_not_change_an_earlier_flag(self):
        y = [v or 1.0 for v in made_up(5, 36)]
        y[24] *= 2.5
        early = [f for f in ca.unexpected(y[:27]) if f.index <= 24]
        late = [f for f in ca.unexpected(y) if f.index <= 24]
        self.assertTrue(early)
        self.assertEqual(early, late)

    def test_a_correction_counts_only_from_the_day_it_was_known(self):
        now = np.array(ref.GOLDEN, float)
        then = lambda t: np.where(np.arange(t) == 13, 500.0, now[:t]) if t < 20 else now[:t]  # month 14 was wrong until month 20
        plain, honest = (cf.rolling_origin(now, CANDIDATE, 1, 13, known=k) for k in (None, then))
        self.assertNotEqual(plain[1, 0], honest[1, 0])
        np.testing.assert_array_equal(plain[7:], honest[7:])


class Edges(unittest.TestCase):
    def test_horizon_follows_the_history(self):
        self.assertEqual([cf.longest_horizon(n) for n in (0, 23, 24, 35, 36)], [0, 0, 6, 6, 12])
        with self.assertRaises(ValueError):
            cf.forecast(np.ones(23), 1, CANDIDATE)
        with self.assertRaises(ValueError):
            cf.forecast(np.ones(24), 12, CANDIDATE)

    def test_zeros_never_become_a_percentage_or_a_division(self):
        y = np.array(made_up(8, 30))
        y[[3, 15, 20]] = 0
        out = cf.forecast(y, 3, CANDIDATE)
        self.assertTrue(np.isfinite(out["values"]).all())
        self.assertIsNone(cf.season_scale(np.ones(30)))  # no change between years: MASE cannot be formed
        self.assertIsNone(cf.measures(np.ones(30), cf.rolling_origin(np.ones(30), "seasonal_naive", 1, 12), 12)["mase"])
        with np.errstate(all="ignore"):
            self.assertTrue(np.isnan(cf.forecast(np.zeros(30), 3, CANDIDATE)["half_width"]).all())

    def test_one_outlier_does_not_become_the_forecast(self):
        y = np.array(ref.GOLDEN, float)
        y[-1] = 1200.0
        out = cf.forecast(y, 6, CANDIDATE)
        self.assertGreater(out["values"][0], 110)  # the engine follows what was approved; the anomaly check is what warns
        self.assertEqual([f.rule for f in ca.check(list(y)) if f.rule != "REPEATED_VALUE"], ["SCALE_JUMP"])

    def test_forecasts_are_repeatable(self):
        y = np.array(made_up(11, 30))
        a, b = (cf.forecast(y, 6, CANDIDATE) for _ in range(2))
        np.testing.assert_array_equal(a["values"], b["values"])
        np.testing.assert_array_equal(a["half_width"], b["half_width"])


class PlantedFaults(unittest.TestCase):
    STEADY = [1000 + 100 * ((t % 12) in (4, 5, 6)) + 7 * (t % 5) for t in range(36)]

    def rules(self, y):
        return [(f.rule, f.index) for f in ca.check(y)]

    def test_steady_series_has_no_flag(self):
        self.assertEqual(self.rules(self.STEADY), [])

    def test_each_kind_of_fault(self):
        for change, want in ((lambda y: y.__setitem__(25, y[25] * 1.5), [("UNEXPECTED_HIGH", 25)]),
                             (lambda y: y.__setitem__(25, y[25] * 0.5), [("UNEXPECTED_LOW", 25)]),
                             (lambda y: y.__setitem__(25, 0), [("UNEXPECTED_LOW", 25)]),
                             (lambda y: y.__setitem__(25, y[25] * 10), [("SCALE_JUMP", 25)]),
                             (lambda y: y.__setitem__(25, y[25] / 1000), [("SCALE_JUMP", 25)]),
                             (lambda y: y.__setitem__(25, y[24]), [("REPEATED_VALUE", 25)]),
                             (lambda y: y.__setitem__(slice(25, None), [v * 1.4 for v in y[25:]]), [("LEVEL_SHIFT", 25)])):
            y = list(self.STEADY)
            change(y)
            self.assertEqual(self.rules(y), want)

    def test_one_wrong_month_does_not_hide_the_next(self):
        y = list(self.STEADY)
        y[25] *= 1.8
        y[28] *= 1.8
        self.assertEqual([i for _, i in self.rules(y)], [25, 28])


class Registry(unittest.TestCase):
    """The registry says what was measured, for exactly this code."""
    sha = staticmethod(lambda p: hashlib.sha256((ROOT / p).read_bytes()).hexdigest())

    def setUp(self):
        self.registry = json.loads((ROOT / "inference/esg_rag/climate_models.json").read_text())
        self.result, self.flags = (json.loads((EVIDENCE / f).read_text()) for f in ("forecast-confirmation.json", "anomaly-confirmation.json"))

    def test_code_and_data_are_the_evaluated_ones(self):
        engine, rules = self.sha("inference/esg_rag/climate_forecast.py"), self.sha("inference/esg_rag/climate_anomalies.py")
        for name, key, want in (("protocol.json", "engine", engine), ("protocol-anomalies.json", "engine", engine),
                                ("protocol-anomalies.json", "rules", rules)):
            self.assertEqual(json.loads((EVIDENCE / name).read_text())["frozen"][key], want, (name, key))
        self.assertEqual(self.registry["anomalies"][0]["rules_sha256"], rules)
        for m in self.registry["forecasting"]:
            if m["class"] != "research_candidate":
                self.assertEqual((m["engine"], m["engine_sha256"]), (cf.ENGINE, engine))
                self.assertEqual(m["data_manifest_sha256"], self.sha(m["data_manifest"]))

    def test_metrics_are_the_measured_ones(self):
        for m in self.registry["forecasting"]:
            for key, block in (("uci_confirmation", "uci_confirmation"), ("eia_states", "eia_industrial_states")):
                got, want = m["metrics"][key], self.result[block]["models"][m["id"]]
                self.assertEqual((got["relative_mae"], got["mase"]), (want["relative_mae"], want["mase_geometric"]))
        cover = next(m for m in self.registry["forecasting"] if m["id"] == CANDIDATE)["product_coverage"]["uci_confirmation"]
        self.assertEqual(cover["coverage_pct"], self.result["uci_confirmation"]["product"]["steps_1_to_6"]["coverage_pct"])
        measured = self.registry["anomalies"][0]["metrics"]["uci_confirmation"]
        self.assertEqual(measured["flags_per_customer_year"], self.flags["statistical_flags_per_customer_year"])

    def test_nothing_claims_more_than_it_showed(self):
        for m in self.registry["forecasting"] + self.registry["anomalies"]:
            self.assertFalse(m["approved_for_deployment"])
            self.assertIn(m["class"], self.registry["classes"])
            self.assertNotEqual(m["class"], "approved_deployment")
        promoted = next(m for m in self.registry["forecasting"] if m["class"] == "validated_internal_candidate")
        self.assertLess(promoted["metrics"]["uci_confirmation"]["mase"], 1)
        self.assertLess(promoted["metrics"]["uci_confirmation"]["relative_mae_95"][1], 1)
        self.assertTrue(75 <= promoted["product_coverage"]["uci_confirmation"]["coverage_pct"] <= 85)


if __name__ == "__main__":
    unittest.main()
