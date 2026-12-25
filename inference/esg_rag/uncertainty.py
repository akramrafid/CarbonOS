"""
Uncertainty of emission totals: first-order propagation with shared error sources. Pure functions, Decimal only.

Contract (JCGM 100:2008 "GUM", Eq. 13-16; IPCC 2006 Vol. 1 Ch. 3 Approach 1 is the case without correlation):

* Every line names its error sources. A source has an effect e on the line, in kg CO2e, when that source is off by its
  95 % half-width: e = line emissions x half-width / 100.
* Lines with the same source are wrong together: effects of one source add linearly, E_s = sum of e over the lines.
* Different sources combine with their correlation r: U^2 = sum E_s^2 + 2 sum r_st E_s E_t. r is 0 unless stated.
* The central value is never touched. Nothing here is random, so a locked report can be recalculated exactly.
* An unknown half-width stays unknown. The total is then UNKNOWN and known_sources_pct is a floor, not an estimate.

What is a source: one activity record (all its month pieces and its Category 3 lines), one heating-value certificate,
one gas of one factor family (versions of a family are taken as fully correlated), one typed-in Scope 3 factor.
Monte Carlo is used to check this module, not to produce results: tests/validation/reference.py.
"""
from decimal import Decimal, ROUND_HALF_UP
from typing import Dict, List, Mapping, Optional, Tuple

MODEL = "carbonos-uncertainty-2"  # methodology 1.5. Up to 1.4 every line was treated as independent.
APPROACH = ("First-order propagation with shared error sources (GUM Eq. 13-16; IPCC 2006 Vol. 1 Ch. 3 Approach 1 for "
            "independent sources); 95 % half-width in % of the total")
ASSUMPTIONS = (
    "Lines that use the same factor family, heating-value certificate or activity record share that error in full.",
    "Different activity records, different factor families and the gases of one factor are independent, unless an "
    "approved factor states a correlation.",
    "The nameplate charge of refrigeration equipment is one source: for a unit in service all period it cancels.",
    "Global warming potentials, unit conversions and reporting shares are taken as exact.",
    "A half-width above 100 % is shown as a log-normal interval, because emissions cannot be negative.",
)
MAX_PCT = Decimal(1000)
Z95 = Decimal("1.959963984540054")  # half-width of 95 % / standard deviation, normal distribution
KG = Decimal("0.000001")
PCT = Decimal("0.01")
UNKNOWN, KNOWN, NOT_APPLICABLE = "UNKNOWN", "KNOWN", "NOT_APPLICABLE"
Correlations = Mapping[Tuple[str, str], Decimal]  # pair of sources, or of factor families as "factor:<family>"


class UncertaintyError(ValueError):
    pass


def check_pct(pct) -> Optional[Decimal]:
    """A half-width in %, or None when it is not known. Anything else is an error, never zero."""
    if pct is None:
        return None
    p = Decimal(pct)
    if not p.is_finite() or p < 0 or p > MAX_PCT:
        raise UncertaintyError(f"Uncertainty must be between 0 and {MAX_PCT} %, not {pct}")
    return p


def source(key: str, kind: str, kg: Decimal, pct: Optional[Decimal], basis: str) -> dict:
    """One error source of one line. `kg` is the part of the line's emissions that the source scales; it is negative for
    a term that is subtracted. A part of 0 kg has no effect, whether or not the half-width is known."""
    p = check_pct(pct)
    effect = Decimal(0) if kg == 0 else None if p is None else (kg * p / 100).quantize(KG, rounding=ROUND_HALF_UP)
    return {"source": key, "kind": kind, "pct": p, "basis": basis, "effect_kg": effect}


def _round(p: Decimal) -> Decimal:
    return p.quantize(PCT, rounding=ROUND_HALF_UP)


def interval(total: Decimal, pct: Decimal) -> Dict[str, object]:
    """95 % interval of a positive total. Symmetric up to 100 %; above, the log-normal with the same mean and variance."""
    if pct <= 100:
        half = total * pct / 100
        low, high, shape = total - half, total + half, "normal"
    else:
        spread = 1 + (pct / 100 / Z95) ** 2  # 1 + (standard deviation / mean)^2
        s, median = spread.ln().sqrt(), total / spread.sqrt()
        low, high, shape = median * (-Z95 * s).exp(), median * (Z95 * s).exp(), "lognormal"
    return {"low_kg": low.quantize(KG, rounding=ROUND_HALF_UP), "high_kg": high.quantize(KG, rounding=ROUND_HALF_UP),
            "distribution": shape}


def combine(effects: Mapping[str, Decimal], correlations: Correlations = {}) -> Decimal:
    """Combined half-width of independent or partly correlated effects, in the unit of the effects."""
    variance = sum((e * e for e in effects.values()), Decimal(0))
    of = lambda name: [k for k in effects if k == name or k.startswith(f"{name}|")]  # a family stands for its gases
    for (a, b), r in correlations.items():
        r = Decimal(r)
        if not -1 <= r <= 1:
            raise UncertaintyError(f"Correlation of {a} and {b} must be between -1 and 1, not {r}")
        if a != b:
            variance += 2 * r * sum((effects[x] * effects[y] for x in of(a) for y in of(b)), Decimal(0))
    if variance < 0:  # e.g. three sources that are all said to oppose each other
        raise UncertaintyError("The stated correlations contradict each other")
    return variance.sqrt()


def propagate(lines: List[Tuple[Decimal, List[dict]]], correlations: Correlations = {}) -> Dict[str, object]:
    """Uncertainty of the sum of lines, each given as (emissions in kg, its sources)."""
    total = sum((kg for kg, _ in lines), Decimal(0))
    effects: Dict[str, Decimal] = {}
    kinds: Dict[str, str] = {}
    unknown, covered, incomplete = {}, Decimal(0), 0
    for kg, sources in lines:
        missing = [s for s in sources if s["effect_kg"] is None]
        for s in sources:
            if s["effect_kg"] is not None:
                effects[s["source"]] = effects.get(s["source"], Decimal(0)) + s["effect_kg"]
                kinds[s["source"]] = s["kind"]
        if missing or (kg and not sources):
            incomplete += 1
            unknown.update({s["source"]: s["kind"] for s in missing})
        else:
            covered += kg
    out = {"status": NOT_APPLICABLE, "uncertainty_pct": None, "known_sources_pct": None, "upper_bound_pct": None,
           "interval": None, "coverage_pct": None, "lines_without_uncertainty": incomplete,
           "unknown_sources": [{"source": k, "kind": v} for k, v in sorted(unknown.items())], "largest_sources": []}
    if total == 0:
        return out
    pct = combine(effects, correlations) / total * 100
    out["coverage_pct"] = _round(covered / total * 100)
    out["largest_sources"] = [
        {"source": k, "kind": kinds[k], "effect_pct": _round(abs(e) / total * 100)}
        for k, e in sorted(effects.items(), key=lambda x: (-abs(x[1]), x[0]))[:3] if e]
    if incomplete:
        return {**out, "status": UNKNOWN, "known_sources_pct": _round(pct)}
    return {**out, "status": KNOWN, "uncertainty_pct": _round(pct), "known_sources_pct": _round(pct),
            "upper_bound_pct": _round(sum((abs(e) for e in effects.values()), Decimal(0)) / total * 100),
            "interval": interval(total, pct)}
