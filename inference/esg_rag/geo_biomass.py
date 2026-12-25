"""
Trees, plots, biomass and change of biomass. Arithmetic only: no database, no clock, no satellite model that was not tested.

Four things stay apart: what was measured (diameter, height), what an equation makes of it (biomass), what is converted (carbon)
and what changed between two dates. Each step names its source, and a missing piece gives NOT_ESTIMABLE with the reason.
"""
import json
import math
import statistics
from functools import lru_cache
from pathlib import Path

import numpy as np

CO2_PER_C = 44.0 / 12.0
MIN_PLOTS = 30            # own limit for a satellite model; VM0047 v1.1 asks for 30 or more plots for its benchmark as well
MIN_BLOCKS = 5
MAX_MONTHS_APART = 12     # own limit between the field visit and the scene
COVERAGE_TOLERANCE = 0.05
POOLS = ("aboveground_tree", "belowground_tree", "deadwood", "litter", "soil")


@lru_cache(maxsize=1)
def equations() -> dict:
    return json.loads((Path(__file__).parent / "geo_equations.json").read_text())


def _refuse(*reasons):
    return {"status": "NOT_ESTIMABLE", "reasons": list(reasons)}


def t_value(df, level=0.95):
    """Two-sided t value, from the inverse of the exact distribution function by bisection (no scipy in the service)."""
    if df < 1:
        return math.inf
    def cdf(t):  # regularised incomplete beta by its continued fraction (Lentz)
        x = df / (df + t * t)
        a, b = df / 2, 0.5
        front = math.exp(math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log(1 - x)) if 0 < x < 1 else 0.0
        def fraction(a, b, x):
            c, d = 1.0, 1 - (a + b) * x / (a + 1)
            d = 1 / d
            h = d
            for m in range(1, 300):
                for num in (m * (b - m) * x / ((a + 2 * m - 1) * (a + 2 * m)), -(a + m) * (a + b + m) * x / ((a + 2 * m) * (a + 2 * m + 1))):
                    d = 1 / (1 + num * d)
                    c = 1 + num / c
                    h *= c * d
                if abs(c * d - 1) < 1e-13:
                    break
            return h
        tail = front * fraction(a, b, x) / a if x < (a + 1) / (a + b + 2) else 1 - front * fraction(b, a, 1 - x) / b
        return 1 - tail / 2
    lo, hi, goal = 0.0, 700.0, 0.5 + level / 2
    for _ in range(80):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if cdf(mid) < goal else (lo, mid)
    return (lo + hi) / 2


# --- trees and plots ------------------------------------------------------------------------------------------

def tree_kg(equation_id, dbh_cm, height_m=None, wood_density=None) -> float:
    """Aboveground dry mass of one tree. Refuses inputs the equation does not have or was not made for."""
    eq = equations()["equations"].get(equation_id)
    if eq is None:
        raise ValueError("EQUATION_NOT_KNOWN")
    given = {"dbh": dbh_cm, "height": height_m, "density": wood_density}
    if any(given[k] is None or not math.isfinite(given[k]) or given[k] <= 0 for k in eq["needs"]):
        raise ValueError("TREE_MEASUREMENT_MISSING")
    lo, hi = eq["dbh_range_cm"]
    if not lo <= dbh_cm <= hi:
        raise ValueError("TREE_OUTSIDE_EQUATION_RANGE")
    if "density" in eq["needs"] and not 0.1 <= wood_density <= 1.4:
        raise ValueError("WOOD_DENSITY_UNIT")  # g/cm3; 650 would be kg/m3
    c = eq["coefficients"]
    if eq["form"] == "log_dhw":
        return c["cf"] * math.exp(c["a"] + c["b"] * math.log(dbh_cm) + c.get("h", 0) * math.log(height_m or 1) + c.get("w", 0) * math.log((wood_density or 0.001) * 1000))
    return c["a"] * (wood_density * dbh_cm ** 2 * height_m) ** c["b"]  # form power_dhw


def plot(trees, design, equation_id) -> dict:
    """
    Aboveground biomass of one plot in t per ha.

    `design` lists the nested circles or areas: {"min_dbh", "max_dbh", "area_ha"}. Each tree counts for the area in which trees of
    its size were looked for, so a small tree from a small circle stands for more of them.
    """
    eq = equations()["equations"].get(equation_id)
    if eq is None:
        return _refuse("EQUATION_NOT_KNOWN")
    if not design or any(not d.get("area_ha") or d["area_ha"] <= 0 for d in design):
        return _refuse("PLOT_AREA_MISSING")
    total, problems, untested = 0.0, {}, 0
    for t in trees:
        part = [d for d in design if d.get("min_dbh", 0) <= t.get("dbh_cm", -1) < (d.get("max_dbh") or math.inf)]
        if len(part) != 1:
            problems["TREE_FITS_NO_SUBPLOT"] = problems.get("TREE_FITS_NO_SUBPLOT", 0) + 1
            continue
        try:
            kg = tree_kg(equation_id, t["dbh_cm"], t.get("height_m"), t.get("wood_density"))
        except ValueError as e:
            problems[str(e)] = problems.get(str(e), 0) + 1
            continue
        total += kg / 1000 / part[0]["area_ha"]
        untested += t.get("species", "").upper() not in eq["test"]["species"]
    if problems:
        return {**_refuse(*sorted(problems)), "problems": problems}
    return {"status": "CALCULATED", "agb_t_per_ha": total, "trees": len(trees), "equation": equation_id, "equation_tested": eq["test"]["independent"],
            "trees_of_untested_species": untested}


def stratum(values) -> dict:
    """Mean of the plots of one stratum with its 95 % interval from the sampling alone (simple random sample)."""
    n = len(values)
    if n < 2:
        return _refuse("NOT_ENOUGH_PLOTS")
    mean, sd = statistics.fmean(values), statistics.stdev(values)
    half = t_value(n - 1) * sd / math.sqrt(n)
    return {"status": "CALCULATED", "plots": n, "mean": mean, "sd": sd, "half_width": half, "low": mean - half, "high": mean + half, "relative_pct": 100 * half / mean if mean else None,
            "covers": "sampling error only"}


# --- satellite model with field plots -------------------------------------------------------------------------

def _fit(x, y):
    design = np.column_stack([np.ones(len(x)), x])
    coef, *_ = np.linalg.lstsq(design, y, rcond=None)
    rest = y - design @ coef
    df = max(len(y) - design.shape[1], 1)
    return coef, float((rest ** 2).sum() / df), np.linalg.pinv(design.T @ design), df


def _predict(model, x):
    coef, s2, inv, df = model
    design = np.column_stack([np.ones(len(x)), x])
    return design @ coef, np.sqrt(s2 * (1 + np.einsum("ij,jk,ik->i", design, inv, design))), df


def moran(residuals, xy, reach_m) -> float | None:
    """Moran's I of the residuals for pairs nearer than `reach_m`: near 0 if errors do not cluster."""
    d = np.hypot(*(xy[:, None] - xy[None]).transpose(2, 0, 1))
    w = ((d > 0) & (d <= reach_m)).astype(float)
    r = residuals - residuals.mean()
    return float(len(r) / w.sum() * (w * np.outer(r, r)).sum() / (r ** 2).sum()) if w.sum() and (r ** 2).sum() else None


def blocks(xy, size_m) -> np.ndarray:
    cells = np.floor(np.asarray(xy) / size_m).astype(int)
    return np.unique(cells, axis=0, return_inverse=True)[1].ravel()


def interval_share(hits, n) -> tuple:
    """Wilson interval of a share: how sure a measured coverage is."""
    z, p = 1.959964, hits / n
    mid, half = (p + z * z / (2 * n)) / (1 + z * z / n), z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return max(0.0, mid - half), min(1.0, mid + half)


def calibrate(plots, block_m=5000.0, level=0.90) -> dict:
    """
    Tests whether satellite values explain field biomass at places the model has not seen.

    `plots`: {"x", "y" in metres, "features": [..], "agb_t_per_ha", "months_apart", "origin"}. Whole blocks are left out in turn. The
    outcome says what the test allows; it never turns a map of an index into a map of biomass by itself.
    """
    usable = [p for p in plots if p.get("agb_t_per_ha") is not None and p.get("x") is not None and p.get("months_apart") is not None and abs(p["months_apart"]) <= MAX_MONTHS_APART]
    reasons = []
    if any(p.get("x") is None for p in plots):
        reasons.append("PLOTS_WITHOUT_POSITION")
    if any(p.get("months_apart") is None or abs(p["months_apart"]) > MAX_MONTHS_APART for p in plots):
        reasons.append("PLOT_AND_SCENE_TOO_FAR_APART")
    if len(usable) < MIN_PLOTS:
        return {**_refuse("TOO_FEW_FIELD_PLOTS", *reasons), "plots_usable": len(usable), "plots_needed": MIN_PLOTS}
    xy = np.array([[p["x"], p["y"]] for p in usable], float)
    group = blocks(xy, block_m)
    if len(set(group)) < MIN_BLOCKS:
        return {**_refuse("PLOTS_TOO_CLOSE_TOGETHER", *reasons), "blocks": len(set(group)), "blocks_needed": MIN_BLOCKS}
    x, y = np.array([p["features"] for p in usable], float), np.array([p["agb_t_per_ha"] for p in usable], float)
    guess, hit = np.empty(len(y)), np.empty(len(y), bool)
    for g in set(group):
        out = group == g
        model = _fit(x[~out], y[~out])
        guess[out], se, df = _predict(model, x[out])
        hit[out] = np.abs(guess[out] - y[out]) <= t_value(df, level) * se
    error = guess - y
    low, high = interval_share(int(hit.sum()), len(y))
    spread = ((y - y.mean()) ** 2).sum()
    coverage = float(hit.mean())
    skill = float(1 - (error ** 2).sum() / spread) if spread else 0.0
    invented = any(p.get("origin") != "FIELD" for p in usable)
    state = ("COVERAGE_OUTSIDE_TOLERANCE" if high < level - COVERAGE_TOLERANCE or low > level + COVERAGE_TOLERANCE else
             "COVERAGE_NOT_DECIDED" if low < level - COVERAGE_TOLERANCE or high > level + COVERAGE_TOLERANCE else "COVERAGE_WITHIN_TOLERANCE")
    ok = skill > 0 and state != "COVERAGE_OUTSIDE_TOLERANCE" and not invented
    return {"status": "TESTED" if ok else "NOT_ESTIMABLE", "reasons": reasons + (["PLOTS_ARE_NOT_FIELD_DATA"] if invented else []) + ([] if skill > 0 else ["NO_SKILL_AT_NEW_PLACES"])
            + (["COVERAGE_OUTSIDE_TOLERANCE"] if state == "COVERAGE_OUTSIDE_TOLERANCE" else []),
            "plots_usable": len(y), "blocks": len(set(group)), "block_m": block_m, "bias": float(error.mean()), "mae": float(np.abs(error).mean()), "rmse": float(np.sqrt((error ** 2).mean())),
            "r2_new_places": skill, "nominal_coverage": level, "coverage": coverage, "coverage_low": low, "coverage_high": high, "coverage_state": state,
            "residual_clustering": moran(error, xy, block_m), "domain": {"low": x.min(0).tolist(), "high": x.max(0).tolist()}}


def in_domain(calibration, features) -> bool:
    d = calibration["domain"]
    return all(lo <= f <= hi for f, lo, hi in zip(features, d["low"], d["high"]))


# --- GEDI -----------------------------------------------------------------------------------------------------

def gedi_shot(shot) -> dict:
    """
    Whether one GEDI L4A footprint may be used for comparison. Conditions as in the algorithm document (GEDI04_A, section 6 and Table 7).

    A footprint is a model's estimate for a circle of about 25 m. It is never a field measurement, whatever its quality.
    """
    needed = ("agbd", "agbd_se", "l4_quality_flag", "degrade_flag", "sensitivity", "predictor_limit_flag", "response_limit_flag", "landsat_water_persistence")
    if any(shot.get(k) is None for k in needed):
        return {"usable": False, "reasons": ["FIELD_MISSING"], "kind": "MODELLED"}
    reasons = [name for name, bad in (("QUALITY_FLAG", shot["l4_quality_flag"] != 1), ("ORBIT_DEGRADED", shot["degrade_flag"] != 0), ("SENSITIVITY_BELOW_098", shot["sensitivity"] <= 0.98),
                                      ("OUTSIDE_TRAINING_RANGE", shot["predictor_limit_flag"] != 0 or shot["response_limit_flag"] != 0),
                                      ("OPEN_WATER", shot["landsat_water_persistence"] >= 10), ("VALUE_NOT_VALID", shot["agbd"] < 0 or shot["agbd_se"] <= 0)) if bad]
    return {"usable": not reasons, "reasons": reasons, "kind": "MODELLED"}


# --- carbon and change ------------------------------------------------------------------------------------------

def carbon(pools) -> dict:
    """
    Carbon and CO2 equivalent, pool by pool. A pool without its own estimate is listed as not estimated and not added.

    Each pool: {"dry_matter_t" and "carbon_fraction", or "carbon_t"; "source"}. There is no built-in fraction.
    """
    out, missing = {}, []
    for name in POOLS:
        p = pools.get(name)
        if not p:
            missing.append(name)
            continue
        if not p.get("source"):
            return _refuse("PARAMETER_WITHOUT_SOURCE")
        if p.get("carbon_t") is not None:
            c = p["carbon_t"]
        elif p.get("dry_matter_t") is not None and p.get("carbon_fraction") is not None:
            if not 0.3 <= p["carbon_fraction"] <= 0.6:
                return _refuse("CARBON_FRACTION_NOT_PLAUSIBLE")
            c = p["dry_matter_t"] * p["carbon_fraction"]
        else:
            return _refuse("CARBON_FRACTION_MISSING")
        out[name] = {"carbon_t": c, "co2e_t": c * CO2_PER_C, "source": p["source"]}
    if not out:
        return _refuse("NO_POOL_ESTIMATED")
    if set(pools) - set(POOLS):
        return _refuse("POOL_NOT_KNOWN")
    total = sum(v["carbon_t"] for v in out.values())
    return {"status": "CALCULATED", "pools": out, "carbon_t": total, "co2e_t": total * CO2_PER_C, "not_estimated": missing, "is": "stock at one date, not a removal"}


def stock_change(first, second, shared=None) -> dict:
    """
    Difference of two estimates with its 95 % interval.

    Each estimate: {"date", "mean", "standard_error", "method", "boundary", "unit"}. `shared` is the correlation of their errors, from the
    model that made both. If nobody knows it, the interval assumes none, and the answer says so: adding intervals or treating them
    as independent without saying so would both be wrong.
    """
    reasons = []
    for e in (first, second):
        if any(e.get(k) is None for k in ("date", "mean", "standard_error", "method", "boundary", "unit")) or e["standard_error"] < 0:
            return _refuse("ESTIMATE_INCOMPLETE")
    if first["date"] >= second["date"]:
        reasons.append("DATES_NOT_IN_ORDER")
    for key, code in (("method", "DIFFERENT_METHODS"), ("boundary", "DIFFERENT_BOUNDARIES"), ("unit", "DIFFERENT_UNITS")):
        if first[key] != second[key]:
            reasons.append(code)
    if shared is not None and not -1 <= shared <= 1:
        reasons.append("CORRELATION_NOT_VALID")
    if reasons:
        return _refuse(*reasons)
    a, b = first["standard_error"], second["standard_error"]
    rho = 0.0 if shared is None else shared
    se = math.sqrt(max(0.0, a * a + b * b - 2 * rho * a * b))
    delta = second["mean"] - first["mean"]
    half = 1.959964 * se
    return {"status": "CALCULATED", "change": delta, "standard_error": se, "low": delta - half, "high": delta + half, "different_from_zero": abs(delta) > half,
            "error_correlation": shared, "correlation_known": shared is not None, "unit": first["unit"], "is": "difference of two estimates, not a removal by a project"}
