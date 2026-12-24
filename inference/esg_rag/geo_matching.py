"""
Comparison areas: matched control plots and the performance benchmark of VM0047 v1.1, Appendix 1 (equations A1 to A8).

Implemented from the published text (Verra, 14 May 2025). Version 1.2 is a proposal under consultation until 29 January 2027 and is
not used. The result describes a stocking index seen from space. It is no carbon figure and no proof of additionality.
"""
import math

import numpy as np

METHOD = "VM0047 v1.1, Appendix 1"
MIN_PROJECT_PLOTS, MAX_SDM, Z_LIMIT, MAX_KM = 30, 0.25, 1.96, 100.0


def eligible(donors, project, radius_km=MAX_KM) -> dict:
    """
    Donor plots by the factors of Table A1. A factor nobody stated is not taken as met.
    Each plot: {"x", "y" in metres, "ecoregion", "tenure", "jurisdiction", "programme", "in_project"}.
    """
    facts = ("ecoregion", "tenure", "jurisdiction", "programme")
    unknown = sorted({f for p in project + donors for f in facts if p.get(f) is None})
    if unknown:
        return {"status": "BLOCKED", "reasons": ["DONOR_FACTORS_UNKNOWN"], "unknown": unknown, "kept": []}
    allowed = {f: {p[f] for p in project} for f in facts}
    centre = np.array([[p["x"], p["y"]] for p in project]).mean(0)
    lost, kept = {}, []
    for i, d in enumerate(donors):
        why = "IN_PROJECT" if d.get("in_project") else next((f.upper() for f in facts if d[f] not in allowed[f]), None)
        if not why and math.dist((d["x"], d["y"]), centre) > radius_km * 1000:
            why = "DISTANCE"
        if why:
            lost[why] = lost.get(why, 0) + 1
        else:
            kept.append(i)
    return {"status": "OK" if kept else "BLOCKED", "reasons": [] if kept else ["NO_ELIGIBLE_DONORS"], "kept": kept, "left_out": lost}


def _assign(cost):
    """Optimal assignment of rows to columns (shortest augmenting path, Jonker and Volgenant). Rows may not outnumber columns."""
    n, m = cost.shape
    u, v, owner = np.zeros(n + 1), np.zeros(m + 1), np.zeros(m + 1, int)
    for i in range(1, n + 1):
        owner[0], j0 = i, 0
        least, used, back = np.full(m + 1, np.inf), np.zeros(m + 1, bool), np.zeros(m + 1, int)
        while owner[j0]:
            used[j0] = True
            free = ~used
            free[0] = False
            now = cost[owner[j0] - 1] - u[owner[j0]] - v[1:]
            better = free[1:] & (now < least[1:])
            least[1:][better], back[1:][better] = now[better], j0
            j1 = int(np.where(free, least, np.inf).argmin())
            step = least[j1]
            u[owner[used]] += step
            v[used] -= step
            least[free] -= step
            j0 = j1
        while j0:
            owner[j0], j0 = owner[back[j0]], back[j0]
    out = np.empty(n, int)
    out[owner[1:][owner[1:] > 0] - 1] = np.nonzero(owner[1:])[0]
    return out


def match(project, donors, k=1) -> dict:
    """
    k controls for each project plot, without using one twice, nearest overall (Mahalanobis distance).
    Rows are plots, columns the stocking index at three or more dates of the ten years before the start.
    """
    project, donors = np.asarray(project, float), np.asarray(donors, float)
    if project.ndim != 2 or project.shape[1] < 3:
        return {"status": "BLOCKED", "reasons": ["THREE_HISTORIC_DATES_NEEDED"]}
    if len(project) < MIN_PROJECT_PLOTS:
        return {"status": "BLOCKED", "reasons": ["FEWER_THAN_30_PROJECT_PLOTS"]}
    if not (np.isfinite(project).all() and np.isfinite(donors).all()):
        return {"status": "BLOCKED", "reasons": ["HISTORY_INCOMPLETE"]}
    if len(donors) < k * len(project):
        return {"status": "BLOCKED", "reasons": ["TOO_FEW_DONORS"]}
    inverse = np.linalg.pinv(np.cov(np.vstack([project, donors]).T))
    gap = project[:, None] - donors[None]
    cost = np.sqrt(np.maximum(np.einsum("ijk,kl,ijl->ij", gap, inverse, gap), 0))
    chosen = _assign(np.repeat(cost, k, 0)).reshape(len(project), k)
    near = np.maximum(np.take_along_axis(cost, chosen, 1), 1e-9)
    weight = (1 / near) / (1 / near).sum(1, keepdims=True)                                             # A1
    sets = (donors[chosen] * weight[..., None]).sum(1)
    flat, w = donors[chosen].reshape(-1, donors.shape[1]), weight.ravel() / len(project)
    spread = (w[:, None] * (flat - (w[:, None] * flat).sum(0)) ** 2).sum(0) / (1 - (w ** 2).sum())
    pooled = np.sqrt((project.var(0, ddof=1) + spread) / 2)
    sdm = np.abs(project.mean(0) - sets.mean(0)) / np.where(pooled > 0, pooled, np.inf)                 # A2
    before = np.abs(project.mean(0) - donors.mean(0)) / np.sqrt((project.var(0, ddof=1) + donors.var(0, ddof=1)) / 2)
    ok = bool((sdm <= MAX_SDM).all())
    return {"status": "VALID" if ok else "BLOCKED", "reasons": [] if ok else ["MATCH_NOT_BALANCED"], "controls": chosen, "weights": weight, "sdm": sdm.tolist(), "sdm_before": before.tolist(), "k": k}


def slope(years, values, weights) -> tuple:
    """Weighted slope and its standard error (A5, A6). Every row of `values` is a plot, every column a year."""
    t = np.broadcast_to(np.asarray(years, float), values.shape).ravel()
    s, w = values.ravel(), np.broadcast_to(weights[:, None], values.shape).ravel()
    tm, sm = (w * t).sum() / w.sum(), (w * s).sum() / w.sum()
    stt = (w * (t - tm) ** 2).sum()
    b = (w * (t - tm) * (s - sm)).sum() / stt
    rest = s - sm - b * (t - tm)
    n = len(s)
    variance = (w * rest ** 2).sum() / w.sum() * n / max(n - 2, 1)
    return float(b), float(math.sqrt(variance / n / (stt / w.sum())))


def benchmark(years, project, controls, weights) -> dict:
    """
    Slopes of project and control plots, the Z test (A7) and the benchmark PB (A8).
    `project` is plots x years from the start; `controls` plots x k x years. A set with a gap in a year is left out as a whole.
    """
    project, controls = np.asarray(project, float), np.asarray(controls, float)
    if len(years) < 2:
        return {"status": "BLOCKED", "reasons": ["TWO_YEARS_NEEDED"]}
    whole = np.isfinite(project).all(1) & np.isfinite(controls).all((1, 2))
    if whole.sum() < MIN_PROJECT_PLOTS:
        return {"status": "BLOCKED", "reasons": ["FEWER_THAN_30_PLOTS_WITH_ALL_YEARS"], "plots": int(whole.sum())}
    p, c, w = project[whole], controls[whole], np.asarray(weights)[whole]
    n = len(p)
    b_p, se_p = slope(years, p, np.full(n, 1 / n))
    b_c, se_c = slope(years, c.reshape(-1, len(years)), w.ravel() / n)
    z = (b_p - b_c) / math.hypot(se_p, se_c) if se_p or se_c else 0.0
    if abs(z) < Z_LIMIT:
        pb = 1.0
    elif b_p <= 0:
        return {"status": "BLOCKED", "reasons": ["PROJECT_INDEX_NOT_RISING"], "slope_project": b_p, "slope_control": b_c, "z": z, "plots": n}
    else:
        pb = (b_c if b_c > 0 and abs(b_c) >= Z_LIMIT * se_c else 0.0) / b_p
    return {"status": "CALCULATED", "slope_project": b_p, "slope_control": b_c, "se_project": se_p, "se_control": se_c, "z": z, "different": abs(z) >= Z_LIMIT, "benchmark": pb, "plots": n,
            "is": "comparison of a satellite index, not carbon and not additionality"}


def hidden_factor(difference, spread_of_factor=1.0) -> float:
    """How strongly an unmeasured factor would have to move the index, per standard deviation of the factor, to explain the whole difference."""
    return abs(difference) / spread_of_factor


def spatial_checks(project_xy, control_xy, minimum_m) -> dict:
    """Controls so near that a project could influence them, and controls picked twice."""
    p, c = np.asarray(project_xy, float), np.asarray(control_xy, float).reshape(-1, 2)
    near = np.sqrt(((c[:, None] - p[None]) ** 2).sum(-1)).min(1)
    return {"nearest_m": float(near.min()), "too_near": int((near < minimum_m).sum()), "minimum_m": minimum_m, "used_twice": int(len(c) - len(np.unique(c, axis=0)))}
