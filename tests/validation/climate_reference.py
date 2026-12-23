"""
Second implementation of the forecasts, intervals, error measures and the month-by-month check of P05, to compare CarbonOS
with something other than itself.

It imports nothing from CarbonOS and no numpy, and it works on the definitions, one month at a time, with exact fractions:
every quantity is looked up by its place in the calendar instead of being cut out of an array.

    python tests/validation/climate_reference.py        prints the golden cases, which can be followed by hand

Status: independently implemented in the same project. It protects against programming errors, not against a wrong choice
of method.
"""
from fractions import Fraction as F


def numbers(y):
    return [F(str(v)) for v in y]


def seasonal_naive(y, step):
    """The newest value of the same calendar month. step 1 is the month after the last one."""
    place = len(y) + step - 1
    while place >= len(y):
        place -= 12
    return y[place]


def fading_growth(y, step, fade=F(7, 10)):
    """Seasonal naive, times 1 + (growth of the last month over the year before) x fade^step."""
    before = y[len(y) - 13]
    growth = y[len(y) - 1] / before - 1 if before > 0 else F(0)
    return max(F(0), seasonal_naive(y, step) * (1 + growth * fade ** step))


MODELS = {"seasonal_naive": (seasonal_naive, 12), "fading_growth_1_0.7": (fading_growth, 13)}


def past_tests(y, model, steps, known=None):
    """[(origin, step, forecast, actual)]: at every origin only the months before it are used."""
    fn, first = MODELS[model]
    out = []
    for origin in range(first, len(y)):
        history = numbers(known(origin)) if known else y[:origin]
        for step in range(1, steps + 1):
            if origin + step - 1 < len(y):
                out.append((origin, step, fn(history, step), y[origin + step - 1]))
    return out


def quantile_between(sizes, coverage=F(8, 10)):
    """The coverage x (n + 1)-th smallest, with a straight line between two neighbours."""
    s = sorted(sizes)
    rank = coverage * (len(s) + 1)
    if len(s) < 5 or rank > len(s):
        return None
    below = int(rank)
    return s[below - 1] + (rank - below) * ((s[below] - s[below - 1]) if below < len(s) else 0)


def half_widths(y, model, steps, forecasts, known=None):
    """Interval half-width at each step: quantile of the last 12 misses as a share of what was forecast, times the forecast.
    The share never shrinks with the distance."""
    tests, widest, out = past_tests(y, model, steps, known), F(0), []
    for step in range(1, steps + 1):
        shares = [abs(f - a) / f for _, s, f, a in tests if s == step and f > 0][-12:]
        q = quantile_between(shares)
        if q is None:
            return None
        widest = max(widest, q)
        out.append(widest * forecasts[step - 1])
    return out


def forecast(y, steps, known=None):
    """(model used, forecasts, half-widths) by the rule of the product: the candidate unless it lost on this series."""
    y = numbers(y)
    mine, base = past_tests(y, "fading_growth_1_0.7", steps, known), past_tests(y, "seasonal_naive", steps, known)
    base = {(o, s): abs(f - a) for o, s, f, a in base}
    lost = sum(abs(f - a) for _, _, f, a in mine) >= sum(base[o, s] for o, s, _, _ in mine)
    model = "seasonal_naive" if lost else "fading_growth_1_0.7"
    values = [MODELS[model][0](y, s) for s in range(1, steps + 1)]
    return model, values, half_widths(y, model, steps, values, known)


def measures(y, model, steps):
    y = numbers(y)
    tests = past_tests(y, model, steps)
    misses = [f - a for _, _, f, a in tests]
    scaled = []
    for origin, _, f, a in tests:
        changes = [abs(y[t] - y[t - 12]) for t in range(12, origin)]
        if origin >= 18 and sum(changes) > 0:
            scaled.append(abs(f - a) / (sum(changes) / len(changes)))
    n = len(misses)
    return {"n": n, "mae": float(sum(map(abs, misses)) / n), "rmse": float(sum(m * m for m in misses) / n) ** 0.5,
            "bias": float(sum(misses) / n), "mase": float(sum(scaled) / len(scaled)) if len(scaled) >= 6 else None,
            "smape_pct": float(sum(200 * abs(f - a) / (f + a) for _, _, f, a in tests if f + a > 0)
                               / sum(1 for _, _, f, a in tests if f + a > 0))}


def middle(values):
    s = sorted(values)
    return (s[(len(s) - 1) // 2] + s[len(s) // 2]) / 2


def first_unexpected(y, scales=3, share=F(1, 5)):
    """(month, expected, limit as a share) of the first month outside the limits, or None. Later months depend on what is
    done about the first one, so the comparison stops here."""
    y = numbers(y)
    misses = []
    for month in range(12, len(y)):
        expected = seasonal_naive(y[:month], 1) if month == 12 else fading_growth(y[:month], 1)
        miss = y[month] / expected - 1
        if len(misses) >= 5:
            centre = middle(misses)
            limit = max(scales * F("1.4826") * middle([abs(m - centre) for m in misses]), share)
            if abs(miss - centre) > limit:
                return month, float(expected * (1 + centre)), float(limit)
        misses.append(miss)
    return None


# 24 months that can be followed by hand: 100 in every month of the first year, 110 in the second, but 120 in the last.
GOLDEN = [100] * 12 + [110] * 11 + [120]

if __name__ == "__main__":
    model, values, half = forecast(GOLDEN, 3)
    print("model", model)
    print("values", [float(v) for v in values], "= 110 x (1 + 0.2 x 0.7^k)")
    print("half-widths", [float(h) for h in half])
    print("measures", measures(GOLDEN, "seasonal_naive", 1))
