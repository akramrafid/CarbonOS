"""
Second implementation of the P02 accounting rules, for checking CarbonOS against something other than itself.

It imports nothing from CarbonOS and works differently on purpose: every input quantity is one row of a full covariance
matrix (GUM Eq. 13), derivatives are taken numerically on the whole model, exact fractions replace Decimal, and a
seeded Monte Carlo run repeats each uncertainty without any linearisation.

    python tests/validation/reference.py        recalculates every case in cases.json and prints a table

Status: internally verified and independently implemented - not externally assured. Written in the same project as the
code it checks, so it protects against programming errors, not against a shared misreading of a standard.
"""
import json
import math
import random
from fractions import Fraction as F
from pathlib import Path

CASES = Path(__file__).with_name("cases.json")
Z95 = 1.959963984540054


def frac(x):
    return F(str(x))


def model(case, x):
    """Total of sum(coefficient x product of named inputs)."""
    total = F(0)
    for term in case["terms"]:
        value = frac(term.get("coefficient", 1))
        for name in term["inputs"]:
            value = value * x[name]
        total += value
    return total


def covariance(case):
    """Half-width in % of the total, GUM Eq. 13 over single inputs; derivatives are exact central differences."""
    inputs = case["inputs"]
    x = {n: frac(i["value"]) for n, i in inputs.items()}
    u = {n: x[n] * frac(i["u95_pct"]) / 100 for n, i in inputs.items()}
    total, slope = model(case, x), {}
    for n in inputs:
        up, down = dict(x), dict(x)
        up[n], down[n] = x[n] + 1, x[n] - 1
        slope[n] = (model(case, up) - model(case, down)) / 2
    r = {frozenset(p["between"]): frac(p["r"]) for p in case.get("correlations", [])}
    variance = F(0)
    for a in inputs:
        for b in inputs:
            rho = F(1) if a == b else r.get(frozenset((a, b)), F(0))
            variance += slope[a] * slope[b] * u[a] * u[b] * rho
    return float(total), math.sqrt(variance) / abs(float(total)) * 100


def monte_carlo(case, draws=40000, seed=20260101):
    """1.96 x standard deviation / mean in %, from normal inputs. Correlated pairs share a common normal draw."""
    rng = random.Random(seed)
    inputs = {n: (float(i["value"]), float(i["value"]) * float(i["u95_pct"]) / 100 / Z95) for n, i in case["inputs"].items()}
    pairs = [(p["between"], float(p["r"])) for p in case.get("correlations", [])]
    terms = [(float(t.get("coefficient", 1)), t["inputs"]) for t in case["terms"]]
    totals = []
    for _ in range(draws):
        z = {n: rng.gauss(0, 1) for n in inputs}
        for (a, b), r in pairs:
            z[b] = r * z[a] + math.sqrt(1 - r * r) * z[b]
        x = {n: m + s * z[n] for n, (m, s) in inputs.items()}
        totals.append(sum(c * math.prod(x[n] for n in names) for c, names in terms))
    mean = sum(totals) / draws
    sd = math.sqrt(sum((t - mean) ** 2 for t in totals) / (draws - 1))
    return mean, Z95 * sd / abs(mean) * 100


def lognormal_interval(total, u95_pct):
    """95 % interval of a log-normal with the given mean and 1.96 x standard deviation, by bisection on its spread."""
    cv = u95_pct / 100 / Z95
    lo, hi = 0.0, 10.0
    for _ in range(200):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if math.sqrt(math.expm1(mid * mid)) < cv else (lo, mid)
    mu = math.log(total) - lo * lo / 2
    return math.exp(mu - Z95 * lo), math.exp(mu + Z95 * lo)


def energy(case):
    """Electricity used (kWh) and GRI 302-1 total (GJ) by listing what crosses the site fence."""
    inside_kwh = out_kwh = gj = F(0)
    for row in case["rows"]:
        share, q = frac(row.get("share", 1)), frac(row["quantity"])
        kind = row["kind"]
        if kind in ("bought", "solar", "generator"):
            inside_kwh += q * share
        if kind == "sold":
            out_kwh += q * share
        if kind in ("bought", "solar"):
            gj += q * share * F(36, 10000)
        if kind == "sold":
            gj -= q * share * F(36, 10000)
        if kind == "fuel":
            gj += q * share * frac(row["mj_per_unit"]) / 1000
        if kind in ("steam", "heat"):
            gj += q * share
        if kind == "heat_sold":
            gj -= q * share
    return {"used_kwh": inside_kwh - out_kwh, "total_gj": gj}


def base_year(case):
    base = frac(case["base_tco2e"])
    moves = [frac(c["emissions_tco2e"]) * (frac(c["after"]) - frac(c["before"])) for c in case["changes"]]
    gross, net = sum(map(abs, moves), F(0)), sum(moves, F(0))
    return {"recalculated_tco2e": base + net, "gross_pct": gross / base * 100, "net_pct": abs(net) / base * 100,
            "required": gross / base * 100 >= frac(case["threshold_pct"])}


def boundary(case):
    """Emissions counted per consolidation approach, from each entity's row of the published table."""
    return {way: sum((frac(e["emissions_tco2e"]) * frac(e[way]) for e in case["entities"]), F(0))
            for way in ("operational_control", "financial_control", "equity_share")}


def scope3(case):
    by = {}
    for row in case["rows"]:
        kg = frac(row["quantity"]) * frac(row["share"])
        for name in row["multiply"]:
            kg *= frac(name)
        by[row["category"]] = by.get(row["category"], F(0)) + kg
    return {**by, "total": sum(by.values(), F(0))}


SOLVERS = {"energy": energy, "base_year": base_year, "boundary": boundary, "scope3": scope3}


def solve(case):
    if case["type"] == "uncertainty":
        total, pct = covariance(case)
        mc_total, mc_pct = monte_carlo(case)
        return {"total": total, "u95_pct": pct, "monte_carlo_total": mc_total, "monte_carlo_u95_pct": mc_pct}
    return SOLVERS[case["type"]](case)


def check(case):
    """[(figure, expected, found, ok)] for one case."""
    found, out = solve(case), []
    for name, want in case["expected"].items():
        got = found[name]
        ok = got == want if isinstance(want, bool) else abs(float(got) - float(want)) <= float(case["tolerance"][name])
        out.append((name, want, got if isinstance(got, bool) else round(float(got), 6), ok))
    return out


if __name__ == "__main__":
    bad = 0
    for item in json.loads(CASES.read_text(encoding="utf-8"))["cases"]:
        for figure, want, got, ok in check(item):
            bad += not ok
            print(f"{'ok  ' if ok else 'FAIL'} {item['id']:<34} {figure:<24} expected {want!s:<14} found {got}")
    raise SystemExit(1 if bad else 0)
