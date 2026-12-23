"""
Monthly forecasts with a measured error. Pure functions on numbers: no database, no clock, no random numbers.

A series is an array of consecutive calendar months, oldest first, without gaps: climate_series.py sees to that.

* A model is a function (history, steps) -> forecast. It gets nothing but the history, so it cannot look ahead.
* rolling_origin() repeats the past: it stands at the end of every month in turn, uses only what was known then, and
  compares the forecast with what came. Every error figure and every interval in the product comes from it.
* The interval comes from the size of past misses at the same distance, as in split-conformal prediction: with n past
  misses it reaches to the 0.8 (n + 1)-th smallest one. It assumes that the future is like the past.
* The candidate model is dropped for a series on which its own past error was not lower than that of the seasonal
  naive forecast (decide()). Then the seasonal naive forecast is the answer.

Which model may compete was decided once on public data: docs/carbonos-v4/p05/04 and climate_models.json.
"""
import math
from typing import Callable, Dict, List, Optional

import numpy as np

ENGINE = "carbonos-forecast-1"
SEASON = 12
MIN_MONTHS = 24       # fewer usable months: no forecast
MIN_MONTHS_YEAR = 36  # twelve months ahead needs three years: one to learn from, one to compare, one to test
HORIZONS = (1, 3, 6, 12)
COVERAGE = 0.80
MIN_MISSES = 5        # past misses at a distance, below which no interval and no forecast is given for it
MIN_COMPARED = 6      # origins on which two models were compared, below which the simple one stays
SIGN_LEVEL = 0.10     # chance of a comparison this good between two equal models; only for the stricter gate
Model = Callable[[np.ndarray, int], np.ndarray]


# --- models, simplest first ----------------------------------------------------------------------

def persistence(y, h):
    return np.repeat(y[-1], h)


def seasonal_naive(y, h):
    return y[-SEASON:][np.arange(h) % SEASON]


def moving_average(k: int) -> Model:
    return lambda y, h: np.repeat(y[-k:].mean(), h)


def drift(y, h):
    return y[-1] + (y[-1] - y[0]) / (len(y) - 1) * np.arange(1, h + 1)


def seasonal_growth(k: int) -> Model:
    """The same month last year, times the growth of the last k months over the same k months a year before."""
    def model(y, h):
        before = y[-SEASON - k:-SEASON].sum()
        return seasonal_naive(y, h) * (y[-k:].sum() / before if before > 0 else 1.0)
    return model


def fading_growth(k: int, fade: float) -> Model:
    """The same month last year, times the growth of the last k months over a year before. The growth counts less with
    every month further ahead: what was unusual lately says a lot about next month and little about next year."""
    def model(y, h):
        before = y[-SEASON - k:-SEASON].sum()
        growth = y[-k:].sum() / before if before > 0 else 1.0
        return seasonal_naive(y, h) * (1 + (growth - 1) * fade ** np.arange(1, h + 1))
    return model


def _smooth(y, alpha):
    """Level after exponential smoothing for each alpha, and the squared one-step errors after the first year."""
    level, sse = np.full(len(alpha), y[0]), np.zeros(len(alpha))
    for t, v in enumerate(y[1:], 1):
        e = v - level
        sse += e * e if t >= min(SEASON, len(y) // 2) else 0
        level = level + alpha * e
    return level, sse


_ALPHA = np.linspace(0.05, 1.0, 20)


def exponential_smoothing(y, h):
    level, sse = _smooth(y, _ALPHA)
    return np.repeat(level[sse.argmin()], h)


def _season_shape(y):
    """Average relative height of each calendar position, from whole years counted back from the end."""
    years = y[len(y) % SEASON:].reshape(-1, SEASON)
    means = years.mean(axis=1, keepdims=True)
    shape = (years / np.where(means > 0, means, 1)).mean(axis=0)
    return np.where(shape > 0, shape, 1.0)


def seasonal_smoothing(y, h):
    """Exponential smoothing after the average season has been divided out (needs two years)."""
    shape = _season_shape(y)
    at = np.arange(-len(y), h) % SEASON
    return exponential_smoothing(y / shape[at[:len(y)]], h) * shape[at[len(y):]]


def holt_winters(y, h):
    """ETS(A,Ad,A): level, damped trend and additive season; parameters by least squares on a grid."""
    a, b, g, phi = (x.ravel() for x in np.meshgrid([.1, .2, .4, .6, .8], [.0, .05, .2], [.0, .1, .3], [.8, .95]))
    first = y[:SEASON]
    level = np.full(a.shape, first.mean())
    trend = np.full(a.shape, (y[SEASON:2 * SEASON].mean() - first.mean()) / SEASON)
    season = np.repeat((first - first.mean())[:, None], len(a), axis=1)
    sse = np.zeros(a.shape)
    for t in range(SEASON, len(y)):
        s = season[t % SEASON]
        e = y[t] - (level + phi * trend + s)
        sse += e * e
        level, trend = level + phi * trend + a * e, phi * trend + a * b * e
        season[t % SEASON] = s + g * e
    i = sse.argmin()
    return np.array([level[i] + trend[i] * sum(phi[i] ** j for j in range(1, k + 1)) + season[(len(y) + k - 1) % SEASON][i]
                     for k in range(1, h + 1)])


def _harmonics(t):
    w = 2 * np.pi * t / SEASON
    return np.column_stack([np.sin(w), np.cos(w), np.sin(2 * w), np.cos(2 * w)])


def ridge_harmonic(y, h, penalty=1.0):
    """Straight line plus two yearly waves, fitted by ridge regression."""
    n = len(y)
    x = lambda t: np.column_stack([(t - (n - 1) / 2) / n * 3.46, _harmonics(t)])
    t, mean, scale = np.arange(n), y.mean(), y.std() or 1.0
    xs = x(t)
    centre = xs.mean(axis=0)
    beta = np.linalg.solve((xs - centre).T @ (xs - centre) + penalty * np.eye(xs.shape[1]), (xs - centre).T @ ((y - mean) / scale))
    return mean + scale * ((x(np.arange(n, n + h)) - centre) @ beta)


def robust_trend(y, h):
    """Median growth between the same months of different years, on the median season (Theil-Sen idea, needs two years)."""
    n = len(y)
    slope, t = np.median(np.concatenate([(y[lag:] - y[:-lag]) / lag for lag in range(SEASON, n, SEASON)])), np.arange(n)
    rest = y - slope * t
    season = np.array([np.median(rest[(n + k) % SEASON::SEASON]) for k in range(SEASON)])
    return np.array([slope * (n + k) + season[k % SEASON] for k in range(h)])


def average(*models: Model) -> Model:
    return lambda y, h: sum(m(y, h) for m in models) / len(models)


MODELS: Dict[str, dict] = {  # id -> function, months it needs. The order is the order of complexity.
    "persistence": {"fn": persistence, "needs": 1},
    "seasonal_naive": {"fn": seasonal_naive, "needs": 12},
    "moving_average_3": {"fn": moving_average(3), "needs": 3},
    "moving_average_12": {"fn": moving_average(12), "needs": 12},
    "drift": {"fn": drift, "needs": 2},
    "seasonal_growth_3": {"fn": seasonal_growth(3), "needs": 15},
    "seasonal_growth_6": {"fn": seasonal_growth(6), "needs": 18},
    "seasonal_growth_12": {"fn": seasonal_growth(12), "needs": 24},
    **{f"fading_growth_{k}_{fade}": {"fn": fading_growth(k, fade), "needs": 12 + k} for k in (1, 2, 3) for fade in (0.5, 0.7, 0.85)},
    "exponential_smoothing": {"fn": exponential_smoothing, "needs": 12},
    "seasonal_smoothing": {"fn": seasonal_smoothing, "needs": 24},
    "growth_and_smoothing": {"fn": average(seasonal_growth(3), exponential_smoothing), "needs": 15},
    "ridge_harmonic": {"fn": ridge_harmonic, "needs": 18},
    "robust_trend": {"fn": robust_trend, "needs": 24},
    "holt_winters": {"fn": holt_winters, "needs": 24},
}
BASELINE = "seasonal_naive"


def predict(model: str, y: np.ndarray, steps: int) -> np.ndarray:
    """Consumption and emissions are never negative, so neither is a forecast."""
    return np.maximum(MODELS[model]["fn"](np.asarray(y, float), steps), 0.0)


# --- repeating the past --------------------------------------------------------------------------

def rolling_origin(y: np.ndarray, model: str, steps: int, first: int, known: Optional[Callable[[int], np.ndarray]] = None) -> np.ndarray:
    """Errors (forecast - actual), one row for each origin first..n-1 and one column for each step; NaN beyond the end.
    known(t) is the history as it was known after t months; by default the values as they are now."""
    y = np.asarray(y, float)
    out = np.full((max(0, len(y) - first), steps), np.nan)
    for row, t in enumerate(range(first, len(y))):
        ahead = min(steps, len(y) - t)
        history = y[:t] if known is None else np.asarray(known(t), float)
        out[row, :ahead] = predict(model, history, ahead) - y[t:t + ahead]
    return out


def misses_to_interval(misses: np.ndarray, coverage: float = COVERAGE, smooth: bool = True, last: Optional[int] = SEASON) -> np.ndarray:
    """Half-width, in the unit of the misses, for each step; NaN where there are too few past misses. Never narrower
    further ahead. `last`: only the latest misses count, so that the interval follows a customer that became steadier.
    `smooth`: between two misses the width is interpolated instead of rounded up to the larger one."""
    out = np.full(misses.shape[1], np.nan)
    for k in range(misses.shape[1]):
        e = np.abs(misses[:, k][~np.isnan(misses[:, k])])
        e = np.sort(e[-last:] if last else e)
        rank = (len(e) + 1) * coverage
        if len(e) >= MIN_MISSES and rank <= len(e):
            low = e[math.floor(rank) - 1]
            out[k] = low + (rank % 1) * (e[math.ceil(rank) - 1] - low) if smooth else e[math.ceil(rank) - 1]
    return np.where(np.isnan(out), np.nan, np.fmax.accumulate(out))


def season_scale(y: np.ndarray) -> Optional[float]:
    """Mean size of the change from one year to the next in the same month: the unit of MASE (Hyndman, Koehler 2006)."""
    y = np.asarray(y, float)
    if len(y) < SEASON + 6:
        return None
    s = float(np.abs(y[SEASON:] - y[:-SEASON]).mean())
    return s if s > 0 else None


def measures(y: np.ndarray, misses: np.ndarray, first: int) -> dict:
    """Error measures of one model. A measure that cannot be formed is None, never 0."""
    e = misses[~np.isnan(misses)]
    if not len(e):
        return {"n": 0, "mae": None, "rmse": None, "bias": None, "mase": None, "smape_pct": None}
    y = np.asarray(y, float)
    scaled, relative = [], []
    for row, t in enumerate(range(first, len(y))):
        scale = season_scale(y[:t])  # from the months before the origin only
        for k in range(misses.shape[1]):
            if np.isnan(misses[row, k]):
                continue
            actual, forecast = y[t + k], y[t + k] + misses[row, k]
            if scale:
                scaled.append(abs(misses[row, k]) / scale)
            if actual + forecast > 0:  # both zero: no error and no percentage
                relative.append(200 * abs(misses[row, k]) / (actual + forecast))
    return {"n": len(e), "mae": float(np.abs(e).mean()), "rmse": float(np.sqrt((e * e).mean())), "bias": float(e.mean()),
            "mase": float(np.mean(scaled)) if len(scaled) >= MIN_COMPARED else None,
            "smape_pct": float(np.mean(relative)) if relative else None}


def sign_test(wins: int, n: int) -> float:
    """Chance of at least this many wins in n if both models were equally good."""
    return sum(math.comb(n, k) for k in range(wins, n + 1)) / 2 ** n


def decide(candidate: np.ndarray, baseline: np.ndarray, gate: str = "unless_lost") -> dict:
    """May the candidate replace the seasonal naive forecast on this series? Both error tables have the same origins.
    `unless_lost`: yes, unless its past error here was not lower. `won`: only if the sign test is clear as well."""
    both = ~np.isnan(candidate) & ~np.isnan(baseline)
    a, b = (np.where(both, np.abs(x), np.nan) for x in (candidate, baseline))
    rows = both.any(axis=1)
    n = int(rows.sum())
    if n < MIN_COMPARED:
        return {"use_candidate": False, "reason": "TOO_FEW_COMPARISONS", "origins": n, "wins": None, "relative_mae": None, "p": None}
    mean_a, mean_b = np.nanmean(a[rows], axis=1), np.nanmean(b[rows], axis=1)
    wins, total = int((mean_a < mean_b).sum()), float(np.nansum(b))
    relative = float(np.nansum(a)) / total if total > 0 else None
    p = sign_test(wins, n)
    better = relative is not None and relative < 1 and (gate == "unless_lost" or p <= SIGN_LEVEL)
    return {"use_candidate": better, "reason": "LOWER_PAST_ERROR" if better else "NO_LOWER_PAST_ERROR", "origins": n, "wins": wins,
            "relative_mae": relative, "p": p}


# --- the forecast the product gives --------------------------------------------------------------

def longest_horizon(months: int) -> int:
    """How far ahead a history of this length allows a tested forecast. 0: none."""
    if months < MIN_MONTHS:
        return 0
    return 12 if months >= MIN_MONTHS_YEAR else 6


def _half_width(y, first, table, values, method):
    """Interval half-widths for the forecast values, from absolute misses or from misses as a share of what was forecast."""
    kind, rank, span = method.split("-")
    width = lambda t: misses_to_interval(t, smooth=rank == "smooth", last=SEASON if span == "last12" else None)
    if kind == "absolute":
        return width(table)
    actual = np.full(table.shape, np.nan)
    for row, t in enumerate(range(first, len(y))):
        ahead = min(table.shape[1], len(y) - t)
        actual[row, :ahead] = y[t:t + ahead]
    said = actual + table
    return width(np.divide(table, said, out=np.full(table.shape, np.nan), where=said > 0)) * values


def forecast(y: np.ndarray, steps: int, candidate: Optional[str], known: Optional[Callable[[int], np.ndarray]] = None,
             method: str = "relative-smooth-last12", gate: str = "unless_lost") -> dict:
    """Seasonal naive, or the candidate where it clearly won on this series, with 80 % intervals from past misses."""
    y = np.asarray(y, float)
    if steps > longest_horizon(len(y)):
        raise ValueError("History too short for this horizon")
    tables = {BASELINE: (SEASON, rolling_origin(y, BASELINE, steps, SEASON, known))}
    choice = {"use_candidate": False, "reason": "NO_CANDIDATE", "origins": 0, "wins": None, "relative_mae": None, "p": None}
    if candidate:
        first = MODELS[candidate]["needs"]
        tables[candidate] = (first, rolling_origin(y, candidate, steps, first, known))
        choice = decide(tables[candidate][1], tables[BASELINE][1][first - SEASON:], gate)
        if choice["use_candidate"] and np.isnan(misses_to_interval(tables[candidate][1])).any():  # too few misses this far ahead
            choice = {**choice, "use_candidate": False, "reason": "NO_INTERVAL"}
    used = candidate if choice["use_candidate"] else BASELINE
    values = predict(used, y, steps)
    half = _half_width(y, *tables[used], values, method)
    return {
        "model": used, "candidate": candidate, "decision": choice, "values": values, "half_width": half,
        "low": np.maximum(values - half, 0.0), "high": values + half,
        "alternatives": {m: predict(m, y, steps) for m in tables},
        "backtest": {m: {"first_origin": first, "origins": len(t), **measures(y, t, first),
                         "by_step": [{"step": k + 1, "n": int((~np.isnan(t[:, k])).sum()),
                                      "mae": float(np.nanmean(np.abs(t[:, k]))) if (~np.isnan(t[:, k])).any() else None}
                                     for k in range(steps)]} for m, (first, t) in tables.items()},
    }
