"""P09: states of a reading and flags. Every number here can be followed by hand."""
import datetime as dt
import os
import random
import sys
import unittest
from decimal import Decimal as D
from statistics import median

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

    # --- a second calculation, written from the description and not from the program ---

    def plant(self, seed=5, weeks=14, holidays=(dt.date(2026, 2, 18), dt.date(2026, 3, 3))):
        """A difficult meter: noise, gaps, hours that are always zero, a jump to the triple and one to a fifth, two days off, holidays."""
        r = random.Random(seed)
        cal = mf.Calendar("Asia/Dhaka", days_off=frozenset({4, 5}), opens=8, closes=18, holidays=frozenset(holidays))
        first = dt.datetime(2026, 1, 3, 18, tzinfo=dt.timezone.utc)
        times, values = [first + dt.timedelta(hours=i) for i in range(weeks * 168)], []
        for i, t in enumerate(times):
            local = t.astimezone(mf.ZoneInfo("Asia/Dhaka"))
            v = (100.0 if cal.working(local) else 20.0) * r.uniform(0.85, 1.15) * (3.0 if 1500 <= i < 1700 else 0.2 if 1900 <= i < 2000 else 1.0)
            values.append(None if r.random() < 0.08 or 1000 <= i < 1060 else 0.0 if local.hour == 3 else v)
        return cal, times, values

    @staticmethod
    def usual_again(cal, times, values):
        """Same hour, same kind of day, at most six weeks old, at least four of them; times the level of the 72 measured hours before the last four."""
        kinds = []
        for t in times:
            local = t.astimezone(mf.ZoneInfo(cal.zone))
            kind = local.weekday() if local.weekday() in cal.days_off else "holiday" if local.date() in cal.holidays else "work"
            kinds.append((local.hour, min(cal.days_off, default="holiday") if kind == "holiday" else kind))
        out, ratios = [], []
        for i, t in enumerate(times):
            same = [values[j] for j in range(i) if kinds[j] == kinds[i] and values[j] is not None and t - times[j] <= dt.timedelta(days=42)]
            if len(same) < 4:
                out.append(None)
                continue
            centre = median(same)
            before = ratios[:-4][-72:]
            level = max(0.5, min(2.0, median(before))) if len(before) >= 36 else 1.0
            out.append((centre * level, 1.4826 * level * median([abs(v - centre) for v in same])))
            if values[i] is not None and centre > 0:
                ratios.append(values[i] / centre)
        return out

    @staticmethod
    def distance_again(v, n):
        return None if v is None or n is None or 0.5 * n[0] + n[1] <= 0 else (v - n[0]) / (0.5 * n[0] + n[1])

    @staticmethod
    def together_again(d, i):
        known = [x for x in d[max(0, i - 3):i + 1] if x is not None]
        return sum(known) / len(known) if len(known) >= 3 else None

    @staticmethod
    def stretches_again(scores, limit):
        """[first, last, sign]: beyond the limit on one side, with less than 13 hours between two marks."""
        out = []
        for sign in (1, -1):
            for i in [i for i, s in enumerate(scores) if s is not None and sign * s > limit]:
                if out and out[-1][2] == sign and i - out[-1][1] <= 12:
                    out[-1][1] = i
                else:
                    out.append([i, i, sign])
        return sorted(out)

    def fitness_again(self, values, norm, scores, end):
        begin = max(0, end - 1344)
        past = scores[begin:end]
        known = len([s for s in past if s is not None])
        if known < 336 or end - begin < 672:
            return (None, 0.0, 0.0, 0.0)
        for limit in [round(0.30 + 0.05 * k, 2) for k in range(25)]:
            if len(self.stretches_again(past, limit)) <= known / 168:
                break
        else:
            return (None, 0.0, 0.0, 0.0)
        hits = []
        for a in range(begin, end - 3, 7):
            pair = []
            for factor in (1.5, 0.5):
                d = [self.distance_again(None if values[i] is None else values[i] * factor, norm[i]) for i in range(a, a + 4)]
                pair.append(self.together_again(d, 3))
            if pair[0] is not None:
                hits.append((pair[0] > limit, pair[1] < -limit))
        return (limit, len(self.stretches_again(past, limit)) / (known / 168), sum(h for h, _ in hits) / len(hits), sum(l for _, l in hits) / len(hits))

    def test_a_second_calculation_gives_the_same(self):
        judged = 0
        for seed, holidays in ((5, (dt.date(2026, 2, 18), dt.date(2026, 3, 3))), (6, ()), (7, (dt.date(2026, 2, 6),))):
            cal, times, values = self.plant(seed, holidays=holidays)
            norm, again = mf.usual(times, values, cal), self.usual_again(cal, times, values)
            self.assertEqual([n is None for n in norm], [n is None for n in again])
            for i, (a, b) in enumerate(zip(norm, again)):
                if a is not None:
                    self.assertAlmostEqual(a[0], b[0], 9, i), self.assertAlmostEqual(a[1], b[1], 9, i)
            alone = [self.distance_again(v, n) for v, n in zip(values, again)]
            scores = [self.together_again(alone, i) for i in range(len(alone))]
            for ours, theirs in ((mf._together([mf._distance(v, n) for v, n in zip(values, norm)]), scores),):
                self.assertEqual([x is None for x in ours], [x is None for x in theirs])
                self.assertLess(max(abs(x - y) for x, y in zip(ours, theirs) if x is not None), 1e-9)
            for end in (*range(0, len(values) + 1, 168), 671, 673, 1345, 2001, 2300):
                f, g = mf.fitness(values, norm, scores, end), self.fitness_again(values, again, scores, end)
                for name, x, y in zip(("limit", "flags", "high", "low"), (f.limit, f.flags_a_week, f.noticed_high, f.noticed_low), g):
                    self.assertEqual(x is None, y is None, (end, name))
                    if x is not None:
                        self.assertAlmostEqual(x, y, 9, (end, name))
                self.assertEqual(f.judges, g[0] is not None and min(g[2], g[3]) >= 0.9)
            flags, tested = mf.unusual(times, values, cal)
            self.assertEqual([(a, b) for a, b, _ in tested], [(a, a + 168) for a in range(0, len(values), 168)])
            marks = []
            for a in range(0, len(values), 168):
                g = self.fitness_again(values, again, scores, a)
                if g[0] is not None and min(g[2], g[3]) >= 0.9:
                    judged += 1
                    marks += [[x + a, y + a, sign] for x, y, sign in self.stretches_again(scores[a:a + 168], g[0])]
            joined = []
            for sign in (1, -1):
                for m in [m for m in marks if m[2] == sign]:
                    if joined and joined[-1][2] == sign and m[0] - joined[-1][1] <= 12:
                        joined[-1][1] = m[1]
                    else:
                        joined.append(m)
            expected = []
            for x, y, sign in sorted(joined):
                run = [i for i in range(max(0, x - 3), y + 1) if alone[i] is not None and sign * alone[i] > 0.15]
                centre, width = sum(again[i][0] for i in run) / len(run), sum(0.5 * again[i][0] + again[i][1] for i in run) / len(run)
                expected.append((times[run[0]], times[run[-1]] + dt.timedelta(hours=1), len(run), times[x] + dt.timedelta(hours=1), "HIGH" if sign > 0 else "LOW",
                                 [sum(values[i] for i in run) / len(run), centre, max(0.0, centre - width), centre + width]))
            got = sorted((f.start, f.end, f.hours, f.details["raised_at"], f.direction, [f.observed, f.expected, f.low, f.high]) for f in flags)
            self.assertEqual([g[:5] for g in got], [e[:5] for e in sorted(expected)])
            for g, e in zip(got, sorted(expected)):
                [self.assertAlmostEqual(x, y, 9) for x, y in zip(g[5], e[5])]
        self.assertGreater(judged, 3)

    def test_a_small_meter_is_judged_like_a_large_one(self):
        change = {self.NOON + k: 150.0 for k in range(4)}
        times, values = self.weeks(8, change)
        (large,), (small,) = (mf.unusual(times, [v * x for v in values], self.ZONE)[0] for x in (1, 0.001))
        self.assertEqual((small.start, small.end, small.hours), (large.start, large.end, large.hours))
        for name in ("observed", "expected", "low", "high"):
            self.assertAlmostEqual(getattr(small, name) * 1000, getattr(large, name), 9)

    def test_a_factory_without_a_weekly_day_off(self):
        """Seven days a week, with holidays: a holiday is compared with holidays only, and there are too few to say what is usual."""
        cal = mf.Calendar("Asia/Dhaka", days_off=frozenset(), holidays=frozenset({dt.date(2026, 2, 21)}))
        times, _ = self.weeks(8)
        norm = mf.usual(times, [50.0] * len(times), cal)
        holiday = [t.astimezone(mf.ZoneInfo("Asia/Dhaka")).date() == dt.date(2026, 2, 21) for t in times]
        self.assertEqual({n for n, h in zip(norm, holiday) if h}, {None})
        self.assertEqual({n for n, h in zip(norm[200:], holiday[200:]) if not h}, {(50.0, 0.0)})

    def test_borders_of_the_self_test(self):
        times, values = self.weeks(4)
        norm = [(100.0, 0.0)] * 672
        quiet = lambda n: [0.0] * n + [None] * (672 - n)
        self.assertEqual(mf.fitness([100.0] * 672, norm, quiet(336), 672), mf.Fitness(0.3, 0.0, 1.0, 1.0))  # just enough known hours
        self.assertEqual(mf.fitness([100.0] * 672, norm, quiet(335), 672), mf.Fitness(None))
        self.assertEqual(mf.fitness([100.0] * 672, norm, [0.0] * 672, 671), mf.Fitness(None))  # one hour short of four weeks
        self.assertEqual(mf.fitness([None] * 672, norm, [0.0] * 672, 672), mf.Fitness(None))  # nothing to try a change on
        self.assertEqual(mf.fitness([100.0] * 672, norm, [9.0 if i % 24 == 0 else 0.0 for i in range(672)], 672), mf.Fitness(None))  # no limit is quiet enough
        four, five = ([1.0 if i in range(0, 100 * n, 100) else 0.0 for i in range(672)] for n in (4, 5))  # in four weeks: four flags are allowed, five are not
        self.assertEqual([mf.fitness([100.0] * 672, norm, s, 672).limit for s in (four, five)], [0.3, 1.0])
        self.assertEqual(mf.fitness([100.0] * 672, norm, four, 672).flags_a_week, 1.0)
        self.assertEqual([mf.Fitness(0.3, 0, a, b).judges for a, b in ((0.9, 0.9), (0.89, 1.0), (1.0, 0.89))], [True, False, False])
        self.assertFalse(mf.Fitness(None, 0, 1.0, 1.0).judges)
        self.assertEqual((mf.Fitness(0.3).flags_a_week, mf.Fitness(0.3).noticed_high, mf.Fitness(0.3).noticed_low), (0.0, 0.0, 0.0))

    def test_working_hours_and_limits_to_the_hour_and_the_unit(self):
        cal = mf.Calendar("Asia/Dhaka", opens=8, closes=18)
        at = lambda h, day=5: dt.datetime(2026, 1, day, h)
        self.assertEqual([cal.working(at(h)) for h in (7, 8, 17, 18)], [False, True, True, False])
        self.assertFalse(cal.working(at(12, 9)))  # Friday
        self.assertEqual([mf.Calendar("UTC").working(at(h)) for h in (0, 23)], [True, True])
        t = [dt.datetime(2026, 1, 5, tzinfo=dt.timezone.utc) + dt.timedelta(hours=i) for i in range(6)]  # 06:00 to 11:00 in Dhaka
        one = lambda v, **kw: [(f.rule, f.start, f.end, f.hours, f.observed, f.expected, f.low, f.high, f.direction) for f in mf.check(t, v, kw.pop("calendar", cal), **kw)]
        self.assertEqual(one([10.0] * 6, high=10, low=10), [])  # at the limit is not beyond it
        self.assertEqual(one([10.0, 11.0, 12.0, 16.0, 10.0, 10.0], high=10), [("LIMIT", t[1], t[4], 3, 13.0, None, None, 10, "HIGH")])
        self.assertEqual(one([10.0, 9.0, 8.0, 4.0, 10.0, 10.0], low=10), [("LIMIT", t[1], t[4], 3, 7.0, None, 10, None, "LOW")])
        self.assertEqual(one([5.0] * 6, idle=4, hours_in_a_row=2), [("AFTER_HOURS", t[0], t[2], 2, 5.0, None, None, 4, "HIGH")])  # 06:00 and 07:00
        self.assertEqual(one([4.0] * 6, idle=4, hours_in_a_row=2), [])
        self.assertEqual([x[0] for x in one([5.0] * 6, high=4, idle=4, hours_in_a_row=2)], ["AFTER_HOURS", "LIMIT"])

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
