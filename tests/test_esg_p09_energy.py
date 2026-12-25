"""P09: energy from readings. Hand-calculated cases of document 04, and a second program on random series with gaps, resets and odd times."""
import datetime as dt
import os
import random
import sys
import unittest
from decimal import Decimal as D
from fractions import Fraction as F

sys.path[:0] = [os.path.join(os.path.dirname(__file__), "validation"), os.path.join(os.path.dirname(__file__), "..", "inference")]
import meter_reference  # noqa: E402
from esg_rag import meter_energy as me  # noqa: E402
from esg_rag.meter_energy import COUNTER, HOUR, MOMENTARY, SECOND, Part, measure  # noqa: E402

M = 60 * SECOND


def at(*rows):
    return [(m * M, D(str(v))) for m, v in rows]


def one(nature, rows, until, gap=30, **kw):
    return measure(nature, at(*rows), [0, until * M], gap * M, **kw)[0]


class HandCalculated(unittest.TestCase):
    def test_counter(self):
        self.assertEqual(one(COUNTER, [(0, "48211.3"), (15, "48236.3")], 15).total, D(25))
        self.assertEqual(one(COUNTER, [(0, "1.1"), (15, "1.2")], 15, scale=D(200)).total, D(20))  # transformer 200:1, applied once
        self.assertEqual(one(COUNTER, [(0, 5), (15, 5)], 15).total, D(0))  # nothing used is a measured zero

    def test_a_counter_passes_its_end_or_was_reset(self):
        passed = one(COUNTER, [(0, 99990), (15, 15)], 15, digits=5, most=D(500))
        self.assertEqual((passed.total, passed.unknown), (D(25), []))
        reset = one(COUNTER, [(0, 45210), (15, 3), (30, 13)], 30, digits=5, most=D(500))  # passing the end would mean 54,793 kWh in 15 minutes
        self.assertEqual((reset.total, reset.known, reset.share, reset.unknown), (None, D(10), D("0.5"), [(0, 15 * M, "COUNTER_FELL")]))
        for kw in ({"digits": 5}, {"most": D(500)}, {}):  # without both facts nobody can know
            self.assertIsNone(one(COUNTER, [(0, 99990), (15, 15)], 15, **kw).total, kw)
        self.assertEqual(one(COUNTER, [(0, 99990), (15, 15)], 15, digits=5, most=D(100)).total, D(25))  # exactly what is possible
        self.assertIsNone(one(COUNTER, [(0, 99990), (15, 15)], 15, digits=5, most=D("99.99")).total)

    def test_more_than_possible_is_unknown(self):
        part = one(COUNTER, [(0, 0), (30, 100), (60, 10000)], 60, most=D(200))
        self.assertEqual((part.known, part.unknown), (D(100), [(30 * M, 60 * M, "MORE_THAN_POSSIBLE")]))

    def test_power_at_irregular_times(self):
        self.assertEqual(one(MOMENTARY, [(0, 60), (10, 60), (40, 120), (60, 0)], 60).total, D(75))  # 10 + 45 + 20

    def test_half_of_the_hour_is_missing(self):
        part = one(MOMENTARY, [(0, 60), (30, 60)], 60)
        self.assertEqual((part.known, part.share, part.total, part.unknown), (D(30), D("0.5"), None, [(30 * M, 60 * M, "NO_READING")]))
        part = one(MOMENTARY, [(0, 60), (10, 60), (50, 60), (60, 60)], 60)
        self.assertEqual((part.known, part.unknown, part.average), (D(20), [(10 * M, 50 * M, "GAP")], D(60)))

    def test_a_counter_knows_the_amount_across_a_gap_but_not_how_it_was_spread(self):
        series = at((0, 0), (10, 10), (50, 90), (60, 100))
        self.assertEqual(measure(COUNTER, series, [0, 60 * M], 30 * M)[0].total, D(100))
        halves = measure(COUNTER, series, [0, 30 * M, 60 * M], 30 * M)
        self.assertEqual([(p.known, p.unknown) for p in halves], [(D(10), [(10 * M, 30 * M, "GAP")]), (D(10), [(30 * M, 50 * M, "GAP")])])

    def test_peak_is_an_average_of_15_minutes(self):
        steps = at((0, 50), (10, 50)) + [(10 * M + 1, D(200)), (15 * M, D(200)), (15 * M + 1, D(300)), (20 * M, D(300))]
        parts = measure(MOMENTARY, steps, [0, 15 * M, 30 * M], 30 * M)
        self.assertEqual(parts[1].average, D(300))
        self.assertEqual(me.peak(parts), (D(100), 0, 1))  # 10 minutes at 50 kW and 5 at 200; the 300 kW stand in a quarter that is not fully measured
        counter = measure(COUNTER, at((0, 0), (15, 10), (30, 40), (45, 50)), [0, 15 * M, 30 * M, 45 * M], 30 * M)
        self.assertEqual(me.peak(counter), (D(120), 15 * M, 0))
        self.assertEqual(me.peak(measure(COUNTER, [], [0, M], M)), (None, None, 1))
        tie = measure(COUNTER, at((0, 0), (15, 10), (30, 20)), [0, 15 * M, 30 * M], 30 * M)
        self.assertEqual(me.peak(tie)[1], 0)  # the first of equals

    def test_power_factor_from_sums(self):
        self.assertAlmostEqual(me.power_factor(D(90), D("98.7")), D("0.67"), 2)  # 80 with 60, then 10 with 38.7
        self.assertEqual(me.power_factor(D(80), D(60)), D("0.8"))
        self.assertIsNone(me.power_factor(D(0), D(0)))

    def test_errors_of_a_chain(self):
        self.assertAlmostEqual(me.combined_pct(D(1), D("0.5")), D("1.118034"), 6)
        self.assertIsNone(me.combined_pct(D(1), None))

    def test_states_hold_until_the_next_reading(self):
        out = me.durations(at((0, 1), (20, 0), (30, 2), (31, 1), (120, 1)), 0, 120 * M, 30 * M)
        self.assertEqual({k: v // M for k, v in out.items()}, {"1": 20, "0": 10, "2": 1, "UNKNOWN": 89})
        self.assertEqual(me.durations(at((0, 1), (20, 0)), 10 * M, 40 * M, 30 * M), {"1": 10 * M, "UNKNOWN": 20 * M})

    def test_nothing_measured_is_not_zero(self):
        for series in ([], at((5, 7))):
            part = measure(COUNTER, series, [0, 10 * M], 30 * M)[0]
            self.assertEqual((part.total, part.average, part.share, part.unknown), (None, None, D(0), [(0, 10 * M, "NO_READING")]))
        self.assertEqual(measure(COUNTER, [], [0], M), [])

    def test_time_is_exact(self):
        t = dt.datetime(2026, 3, 1, 12, 0, 0, 1, tzinfo=dt.timezone(dt.timedelta(hours=6)))
        self.assertEqual(me.moment(me.micros(t)), t)
        self.assertEqual(me.micros(dt.datetime(1970, 1, 1, 1, tzinfo=dt.timezone.utc)), HOUR)

    def test_every_kind_has_its_own_unit_and_sensible_limits(self):
        for name, k in me.KINDS.items():
            self.assertEqual(k.units[k.base], 1, name)
            self.assertLess(k.low, k.high, name)
            self.assertIn(k.nature, (COUNTER, MOMENTARY, me.STATE))


class BillBesideMeter(unittest.TestCase):
    def part(self, known, share=1):
        return Part(0, 10000, D(known), int(10000 * D(str(share))))

    def verdict(self, known, bill, share=1, meter_pct="1", bill_pct="1", calibrated=True):
        pct = lambda p: None if p is None else D(p)  # noqa: E731
        out = me.compare(self.part(known, share), pct(meter_pct), D(bill), pct(bill_pct), calibrated)
        return out["verdict"], out["reason"], out

    def test_verdicts(self):
        self.assertEqual(self.verdict(1000, 1014)[:2], ("AGREES", None))  # allowed 14.24
        self.assertEqual(self.verdict(1000, 1015)[:2], ("DIFFERS", None))
        self.assertEqual(self.verdict(1015, 1000)[:2], ("DIFFERS", None))
        self.assertEqual(self.verdict(1014, 1000)[2]["difference_pct"], D("1.4"))
        self.assertEqual(self.verdict(1000, 1000, share="0.9899")[:2], ("NOT_COMPARABLE", "NOT_ENOUGH_MEASURED"))
        self.assertEqual(self.verdict(990, 1010, share="0.99")[0], "AGREES")   # 10 kWh can lie in the missing hundredth
        self.assertEqual(self.verdict(990, 1010, share="1")[0], "DIFFERS")
        self.assertEqual(self.verdict(1030, 1010, share="0.99")[0], "DIFFERS")  # missing time cannot explain too much
        self.assertEqual(self.verdict(1000, 1000, meter_pct=None)[:2], ("NO_JUDGEMENT", "UNCERTAINTY_NOT_KNOWN"))
        self.assertEqual(self.verdict(1000, 1000, bill_pct=None)[:2], ("NO_JUDGEMENT", "UNCERTAINTY_NOT_KNOWN"))
        self.assertEqual(self.verdict(1000, 1000, calibrated=False)[:2], ("NO_JUDGEMENT", "METER_NOT_CALIBRATED"))
        self.assertIsNone(self.verdict(5, 0)[2]["difference_pct"])
        self.assertEqual(self.verdict(1000, 1014)[2]["allowed"], D("14.241475"))  # sqrt(10^2 + 10.14^2)


class SecondProgram(unittest.TestCase):
    """Limit of document 05: 1,000 random series, largest difference 0.000001, the same stretches unknown."""

    def series(self, r, counter):
        t, v, out = r.randrange(0, 20 * M), r.randrange(0, 10 ** 8), []
        for _ in range(r.randrange(0, 60)):
            out.append((t, D(v) / 1000))
            t += r.choice((M, M, M, 7 * M, r.randrange(1, 5 * M), r.randrange(10 * M, 90 * M)))
            v = v + r.randrange(0, 60000) if counter else r.randrange(-50000, 200000)
            if counter and r.random() < 0.05:
                v = r.choice((r.randrange(0, 5000), v % 10 ** 8, v + 10 ** 7))
            if counter and v >= 10 ** 8:
                v -= 10 ** 8
        return out

    def test_a_thousand_random_series(self):
        r, worst, unknown, complete, n = random.Random(20261225), F(0), 0, 0, 0
        while n < 1000:
            counter = n % 2 == 0
            series = self.series(r, counter)
            edges = sorted({r.randrange(0, 700) * M // r.choice((1, 7)) for _ in range(r.randrange(2, 30))})
            if len(edges) < 2:
                continue
            n += 1
            gap, scale = r.choice((3, 15, 30)) * M, r.choice(("1", "0.001", "200", "33.3333"))
            digits, most = r.choice((None, 5)), r.choice((None, "900", "50000"))
            parts = measure(COUNTER if counter else MOMENTARY, series, edges, gap, D(scale), digits, D(most) if most else None)
            for p in parts:
                known, measured, missing = meter_reference.stretch(counter, series, p.start, p.end, gap, F(scale), digits, F(most) if most else None)
                merged = []
                for a, b, _ in p.unknown:
                    merged[-1:] = [(merged[-1][0], b)] if merged and merged[-1][1] == a else merged[-1:] + [(a, b)]
                self.assertEqual((p.measured, merged), (measured, missing), n)
                worst = max(worst, abs(F(p.known) - known))
                unknown, complete = unknown + bool(missing), complete + p.complete
        self.assertLessEqual(worst, F(1, 10 ** 6))
        self.assertGreater(min(unknown, complete), 500)  # both sides were really exercised


if __name__ == "__main__":
    unittest.main()
