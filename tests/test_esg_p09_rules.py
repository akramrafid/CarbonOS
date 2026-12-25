"""P09: states of a reading and flags. Every number here can be followed by hand."""
import datetime as dt
import os
import sys
import unittest
from decimal import Decimal as D

sys.path[:0] = [os.path.join(os.path.dirname(__file__), "..", "inference")]
from esg_rag import meter_flags as mf, meter_quality as mq  # noqa: E402
from esg_rag.meter_energy import HOUR, KINDS, SECOND  # noqa: E402

M = 60 * SECOND
POWER, COUNTER = KINDS["active_power"], KINDS["electricity_energy"]


def rows(*pairs, late=0):
    return [(m * M, D(str(v)), (m + late) * M) for m, v in pairs]


class StateOfAReading(unittest.TestCase):
    def judge(self, kind, data, calibrated=((0, 10 ** 15),), start=None, end=None, **rules):
        state, found, not_judged = mq.judge(kind, mq.Rules(every=M, **rules), data, calibrated, start, end)
        return [s[0] for s in state], [(f.code, f.start // M, f.end // M, f.count) for f in found], not_judged

    def test_good_readings(self):
        self.assertEqual(self.judge(POWER, rows((0, 5), (1, 6)), step=D(9), stuck_after=HOUR), (["V", "V"], [], []))

    def test_without_a_certificate_nothing_is_valid(self):
        self.assertEqual(self.judge(POWER, rows((0, 5), (1, 6), (2, 7)), calibrated=((0, M), (2 * M, 3 * M)))[:2], (["V", "N", "V"], [("NOT_CALIBRATED", 0, 2, 1)]))

    def test_impossible_values(self):
        state, found, _ = self.judge(POWER, rows((0, 5), (1, 500), (2, 501), (3, -4), (4, 5)), most=D(100), least=D(0))
        self.assertEqual((state, found), (["V", "I", "I", "I", "V"], [("IMPOSSIBLE", 1, 3, 3)]))
        self.assertEqual(self.judge(POWER, rows((0, 100), (1, 101)), scale=D(1), most=D(100))[0], ["V", "I"])  # the limit itself is possible
        self.assertEqual(self.judge(KINDS["humidity"], rows((0, 100), (1, "100.1")))[0], ["V", "I"])
        self.assertEqual(self.judge(KINDS["temperature"], rows((0, 9999)))[0], ["I"])

    def test_a_counter(self):
        spike = self.judge(COUNTER, rows((0, 100), (1, 9999), (2, 102), (3, 103)), most=D(600))
        self.assertEqual(spike[:2], (["V", "I", "V", "V"], [("IMPOSSIBLE", 1, 1, 1)]))
        reset = self.judge(COUNTER, rows((0, 100), (1, 101), (2, 0), (3, 1)), most=D(600), digits=6)
        self.assertEqual(reset[:2], (["V"] * 4, [("COUNTER_FELL", 1, 2, 1)]))
        self.assertEqual(self.judge(COUNTER, rows((0, 0), (1, 11)), most=D(600))[1], [("MORE_THAN_POSSIBLE", 0, 1, 1)])
        self.assertEqual(self.judge(COUNTER, rows((0, 0), (1, 11)))[2], ["MORE_THAN_POSSIBLE", "PASSED_ITS_END"])  # says what it cannot judge

    def test_jump_and_stuck_only_with_a_limit_from_a_person(self):
        data = rows((0, 10), (1, 30), (2, 30), (3, 30), (4, 31))
        self.assertEqual(self.judge(POWER, data)[1:], ([], ["STUCK", "JUMP"]))
        self.assertEqual(self.judge(POWER, data, step=D(19))[:2], (["V", "S", "V", "V", "V"], [("JUMP", 1, 1, 1)]))
        self.assertEqual(self.judge(POWER, data, step=D(20))[1], [])
        self.assertEqual(self.judge(POWER, data, stuck_after=2 * M)[:2], (["V", "S", "S", "S", "V"], [("STUCK", 1, 3, 3)]))
        self.assertEqual(self.judge(POWER, data, stuck_after=3 * M)[1], [])
        self.assertEqual(self.judge(POWER, rows((0, 0), (1, 0), (2, 0)), stuck_after=M)[1], [])  # a machine that is off is no fault

    def test_missing_and_late(self):
        found = self.judge(POWER, rows((0, 5), (2, 5), (5, 5)), start=0, end=20 * M)[1]
        self.assertEqual(found, [("MISSING", 2, 5, 1), ("MISSING", 5, 20, 1)])
        self.assertEqual(self.judge(POWER, [], start=0, end=20 * M)[1], [("MISSING", 0, 20, 1)])
        self.assertEqual(self.judge(POWER, rows((0, 5), late=61))[:2], (["V"], [("LATE", 0, 0, 1)]))
        self.assertEqual(self.judge(POWER, rows((0, 5), late=60))[1], [])

    def test_suspect_readings_are_kept_apart(self):
        data = rows((0, 1), (1, 2), (2, 3), (3, 4))
        states = ["VALID", "SUSPECT", "INVALID", "NOT_CALIBRATED"]
        self.assertEqual([v for _, v in mq.usable(data, states)], [D(1), D(4)])
        self.assertEqual([v for _, v in mq.usable(data, states, suspect=True)], [D(1), D(2), D(4)])

    def test_clock_and_certificate(self):
        self.assertIsNone(mq.clock([(0, 5)] * 4))
        self.assertEqual(mq.clock([(0, 10 ** 9)] + [(0, 1), (0, 2), (0, 600 * SECOND), (0, 3), (0, 4)]), 3)  # one slow message is no wrong clock
        points = [{"reference": "0", "shown": "1"}, {"reference": "10", "shown": "12"}]
        self.assertEqual([mq.corrected(D(v), points) for v in ("6.5", "1", "12", "0.9", "12.1")], [D(5), D(0), D(10), None, None])
        self.assertIsNone(mq.corrected(D(5), []))
        self.assertEqual(mq.corrected(D(5), [{"reference": "4", "shown": "5"}]), D(4))


class Flags(unittest.TestCase):
    ZONE = mf.Calendar("Asia/Dhaka", opens=8, closes=18)

    def weeks(self, n=6, change=None):
        """100 kWh in working hours, 20 outside, a little noise; from Sunday 2026-01-04 in Dhaka."""
        first = dt.datetime(2026, 1, 3, 18, tzinfo=dt.timezone.utc)  # 00:00 in Dhaka
        times = [first + dt.timedelta(hours=i) for i in range(n * 168)]
        values = []
        for i, t in enumerate(times):
            local = t.astimezone(mf.ZoneInfo("Asia/Dhaka"))
            values.append((100.0 if self.ZONE.working(local) else 20.0) + i % 3 - 1)
        for i, v in (change or {}).items():
            values[i] = v
        return times, values

    def test_a_normal_month_has_no_flag(self):
        self.assertEqual(mf.check(*self.weeks(), self.ZONE, high=150, idle=30), [])

    NOON = 7 * 168 + 24 + 10  # Monday 10:00 of the eighth week

    def unusual(self, change=None, n=8, **kw):
        return mf.unusual(*self.weeks(n, change), kw.get("calendar", self.ZONE))

    def test_unusual_looks_at_four_hours_together(self):
        for amount, hours, found in ((103.0, 8, 0), (150.0, 1, 0), (150.0, 4, 1), (50.0, 4, 1), (0.0, 3, 1)):
            self.assertEqual(len(self.unusual({self.NOON + k: amount for k in range(hours)})[0]), found, (amount, hours))
        f, = self.unusual({self.NOON + k: 150.0 for k in range(4)})[0]
        raised = f.details["raised_at"]
        self.assertEqual((f.rule, f.direction), ("UNUSUAL", "HIGH"))
        self.assertTrue(dt.timedelta(0) < raised - dt.datetime(2026, 2, 23, 4, tzinfo=dt.timezone.utc) <= dt.timedelta(hours=4), raised)
        self.assertAlmostEqual(f.expected, 100, delta=2)
        self.assertEqual(self.unusual({self.NOON + k: 0.0 for k in range(3)})[0][0].direction, "LOW")

    def test_without_a_past_it_does_not_judge(self):
        flags, tested = self.unusual({24 + 10 + k: 150.0 for k in range(5)})  # in the first week
        self.assertEqual(flags, [])
        self.assertEqual([f.judges for _, _, f in tested], [False] * 4 + [True] * 4)
        self.assertEqual(mf.unusual([], [], self.ZONE), ([], []))
        self.assertEqual(mf.unusual(self.weeks()[0], [None] * 6 * 168, self.ZONE)[0], [])

    def test_a_meter_that_changes_by_itself_is_not_judged(self):
        """Four hours with half more every third day: a planted 50 % would not stand out, so the rule says so instead of flagging."""
        change = {d * 24 + 9 + k: (160.0, 45.0)[d % 2] for d in range(0, 56, 2) for k in range(5)}
        flags, tested = self.unusual(change)
        self.assertEqual(flags, [])
        self.assertFalse(any(f.judges for _, _, f in tested))
        self.assertLess(min(tested[-1][2].noticed_high, tested[-1][2].noticed_low), 0.9)

    def test_the_level_of_the_last_days_is_followed(self):
        """A lasting change is flagged when it begins and is usual after some days. A person reads this in the text beside the flags."""
        begin = 7 * 168
        times, values = self.weeks(8)
        flags, _ = mf.unusual(times, [v * 1.5 if i >= begin else v for i, v in enumerate(values)], self.ZONE)
        self.assertEqual({f.direction for f in flags}, {"HIGH"})
        self.assertLess(max(f.end for f in flags), times[begin] + dt.timedelta(days=5))

    def test_the_past_ends_after_six_weeks(self):
        times, _ = self.weeks(10)
        values = [20.0 if i < 6 * 168 else 100.0 for i in range(len(times))]
        self.assertEqual(mf.usual(times, values, self.ZONE)[-1][0], 100.0)  # with the weeks before, 20 would still be usual, at most doubled

    def test_one_missing_hour_of_four_neither_counts_nor_hides(self):
        change = {self.NOON + k: v for k, v in enumerate((150.0, None, 150.0, 150.0))}
        f, = self.unusual(change)[0]
        self.assertEqual(f.observed, 150.0)
        self.assertEqual(mf._together([1.0, None, 1.0, 1.0])[-1], 1.0)
        self.assertIsNone(mf._together([1.0, None, None, 1.0])[-1])
        self.assertEqual(self.unusual({self.NOON + k: None for k in range(8)})[0], [])

    def test_marks_close_together_are_one_flag(self):
        twice = {self.NOON + d + k: 160.0 for d in (0, 8) for k in range(4)}
        self.assertEqual(len(self.unusual(twice)[0]), 1)
        apart = {self.NOON + d + k: 160.0 for d in (0, 24) for k in range(4)}
        self.assertEqual(len(self.unusual(apart)[0]), 2)
        self.assertEqual(mf._marked([1.0] + [0.0] * 11 + [1.0], 0.5), [[0, 12, 1]])
        self.assertEqual(len(mf._marked([1.0] + [0.0] * 12 + [1.0], 0.5)), 2)
        self.assertEqual([m[2] for m in mf._marked([1.0, -1.0], 0.5)], [1, -1])

    def test_a_flag_over_the_border_of_a_week_is_one(self):
        border = 7 * 168
        self.assertEqual(len(self.unusual({border + k: 60.0 for k in range(-4, 4)})[0]), 1)

    def test_the_past_does_not_contain_the_future(self):
        times, values = self.weeks()
        whole, cut = mf.usual(times, values, self.ZONE), mf.usual(times[:900], values[:900], self.ZONE)
        self.assertEqual(whole[:900], cut)
        self.assertIsNone(whole[0])

    def test_three_hours_make_a_flag_and_a_missing_one_does_not_end_it(self):
        t = [dt.datetime(2026, 1, 5, tzinfo=dt.timezone.utc) + dt.timedelta(hours=i) for i in range(8)]
        found = lambda *v: [f.hours for f in mf.check(t, v, mf.Calendar("UTC"), high=10)]
        self.assertEqual(found(1, 20, 20, 1, 20, 1, 1, 1), [])
        self.assertEqual(found(1, 20, 20, 20, 1, 1, 1, 1), [3])
        self.assertEqual(found(1, 20, 20, None, 20, 1, 1, 1), [3])

    def test_a_fault_does_not_make_itself_usual(self):
        """The level of the last days leaves out the last four hours."""
        def last(x):
            v = [100.0] * (5 * 7 * 24) + [100.0] * 36 + [120.0] * 36 + [x] * 3 + [100.0]
            return mf.usual([dt.datetime(2026, 1, 5, tzinfo=dt.timezone.utc) + dt.timedelta(hours=i) for i in range(len(v))], v, mf.Calendar("UTC", days_off=frozenset()))[-1][0]
        self.assertEqual(last(150.0), last(50.0))

    def test_limits_and_hours_of_a_person(self):
        noon = 24 + 10
        times, values = self.weeks(2, {noon + k: 210.0 for k in range(4)})
        self.assertEqual([(f.rule, f.hours, f.high) for f in mf.check(times, values, self.ZONE, high=200)], [("LIMIT", 4, 200)])
        self.assertEqual([(f.rule, f.direction) for f in mf.check(times, values, self.ZONE, low=19.5, hours_in_a_row=1)][:1], [("LIMIT", "LOW")])
        night = 48 + 1  # Tuesday 01:00
        flags = mf.check(*self.weeks(2, {night + k: 60.0 for k in range(3)}), self.ZONE, idle=30)
        self.assertEqual([(f.rule, f.start.isoformat(), f.high) for f in flags], [("AFTER_HOURS", "2026-01-05T19:00:00+00:00", 30)])
        friday = 5 * 24 + 10
        self.assertEqual([f.rule for f in mf.check(*self.weeks(2, {friday + k: 60.0 for k in range(3)}), self.ZONE, idle=30)], ["AFTER_HOURS"])
        holiday = mf.Calendar("Asia/Dhaka", opens=8, closes=18, holidays=frozenset({dt.date(2026, 1, 5)}))
        self.assertEqual({f.rule for f in mf.check(*self.weeks(1), holiday, idle=30)}, {"AFTER_HOURS"})


if __name__ == "__main__":
    unittest.main()
