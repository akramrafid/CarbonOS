"""
Read a locked report again: recalculate its figures from its own lines, by the rules of the methodology it was locked
under. Nothing is changed or read from anywhere else, so a report stays checkable after factors are retired, ownership
changes or a new methodology is released. Pure functions.

* Up to 1.4 the uncertainty of a total treated every line as independent (IPCC 2006 Vol. 1 Ch. 3, Eq. 3.1 and 3.2).
  That rule understates totals whose lines share a factor. Old reports keep the figure they were approved with.
* From 1.5 the error sources stored with each line are propagated together (uncertainty.py).
"""
import datetime as dt
from collections import defaultdict
from dataclasses import replace
from decimal import Decimal, ROUND_HALF_UP
from typing import Dict, List, Optional, Tuple

from . import uncertainty as unc
from .accounting import Facility, FacilityOwnershipPeriod, _pct, inclusion_share, to_tonnes

INDEPENDENT_LINES = tuple(f"carbonos-ghg-scope12-1.{n}" for n in range(1, 5))
SHARED_SOURCES = ("carbonos-ghg-scope12-1.5",)
ZERO = Decimal(0)


def combine_product(*pcts: Optional[Decimal]) -> Optional[Decimal]:
    """Eq. 3.1: uncertainty of a product of uncorrelated terms (all in %). None if any is unknown."""
    if any(p is None for p in pcts):
        return None
    return sum((Decimal(p) ** 2 for p in pcts), Decimal(0)).sqrt()


def combine_sum(terms: List[Tuple[Decimal, Optional[Decimal]]]) -> Optional[Decimal]:
    """Eq. 3.2: uncertainty (%) of a sum of uncorrelated (value, %) terms. None if unknown or total 0."""
    if any(p is None for _, p in terms):
        return None
    total = sum((v for v, _ in terms), Decimal(0))
    if total == 0:
        return None
    return sum(((Decimal(p) * v) ** 2 for v, p in terms), Decimal(0)).sqrt() / abs(total)


def time_weighted_inclusion_share(
    facility: Facility,
    boundary_method: str,
    period_start: dt.date,
    period_end: dt.date,
    ownership_history: List[FacilityOwnershipPeriod] = (),
) -> Decimal:
    """
    Methodology 1.3 and earlier only, kept so that reports locked under it can be reproduced. Since 1.4 each record
    uses the ownership in force on its own dates: see activity_inclusion_share.

    Computes exact day-proportioned organizational inclusion share across [period_start, period_end]
    from dated ownership spans (M&A acquisitions/divestments), falling back to current-state Facility
    flags when no dated ownership spans cover this facility.
    """
    spans = [o for o in ownership_history if o.facility_id == facility.id]
    if not spans:
        return inclusion_share(facility, boundary_method)

    total_days = (period_end - period_start).days + 1
    if total_days <= 0:
        return Decimal(0)

    weighted_days = Decimal(0)
    for o in spans:
        span_end = o.effective_to or period_end
        overlap_start = max(period_start, o.effective_from)
        overlap_end = min(period_end, span_end)
        if overlap_end < overlap_start:
            continue
        days = Decimal((overlap_end - overlap_start).days + 1)
        temp_fac = replace(
            facility,
            operational_control=o.operational_control,
            financial_control=o.financial_control,
            equity_share_pct=o.equity_share_pct,
        )
        weighted_days += days * inclusion_share(temp_fac, boundary_method)

    return min(Decimal(1), (weighted_days / Decimal(total_days)).quantize(Decimal("0.00000001"), rounding=ROUND_HALF_UP))


def independent_lines_pct(lines: List[dict]) -> Optional[Decimal]:
    """Uncertainty of a total up to methodology 1.4: lines without an uncertainty were left out."""
    known = [(Decimal(l["emissions_kg"]), Decimal(l["uncertainty_pct"])) for l in lines if l["uncertainty_pct"] is not None]
    return _pct(combine_sum(known))


def _sources(line: dict) -> List[dict]:
    rows = line.get("uncertainty_sources") or (line.get("details") or {}).get("uncertainty_sources") or []
    return [{**s, "effect_kg": None if s["effect_kg"] is None else Decimal(s["effect_kg"])} for s in rows]


def _shared_pct(lines: List[dict], correlations) -> Optional[Decimal]:
    return unc.propagate([(Decimal(l["emissions_kg"]), _sources(l)) for l in lines], correlations)["uncertainty_pct"]


def line_kg(line: dict) -> Decimal:
    """Emissions of one Scope 1 or 2 line from its quantity, factor and share. Gas on an energy basis uses its GJ."""
    quantity = (line.get("details") or {}).get("energy_gj_ncv") or line["quantity"]
    return Decimal(quantity) * Decimal(line["factor_value"]) * Decimal(line["inclusion_share"])


def replay(report: dict) -> Dict[str, object]:
    """Recalculate a locked report. `reproduced` is None when its methodology is not known here."""
    method = report.get("methodology_version")
    if method not in INDEPENDENT_LINES + SHARED_SOURCES:
        return {"methodology_version": method, "reproduced": None, "checks": [],
                "detail": "This version of CarbonOS does not hold the rules of that methodology"}
    checks: List[dict] = []

    def check(figure, reported, recalculated, tolerance=ZERO):
        same = (reported is None and recalculated is None) or (
            reported is not None and recalculated is not None
            and abs(Decimal(reported) - Decimal(recalculated)) <= tolerance)
        checks.append({"figure": figure, "reported": None if reported is None else str(reported),
                       "recalculated": None if recalculated is None else str(recalculated), "match": same})

    lines, totals = report["lines"], report["totals_tco2e"]
    wrong = [l for l in lines if abs(line_kg(l) - Decimal(l["emissions_kg"]))
             > max(Decimal("0.000002"), abs(Decimal(l["emissions_kg"])) * Decimal("1e-9"))]
    check("lines that do not equal quantity x factor x share", 0, len(wrong))
    shared = method in SHARED_SOURCES
    spread = report.get("uncertainty") or {}
    correlations = {tuple(c["between"]): Decimal(c["r"]) for c in spread.get("correlations") or []}
    by_facility = defaultdict(lambda: ZERO)
    for name, scope, basis, key in (("scope1", "1", "direct", "scope1"),
                                    ("scope2_location_based", "2", "location", "scope2_location"),
                                    ("scope2_market_based", "2", "market", "scope2_market")):
        rows = [l for l in lines if l["scope"] == scope and l["method"] == basis]
        if name == "scope2_market_based" and totals[name] is None:
            continue  # incomplete inputs: the report gives no total
        check(name, totals[name], to_tonnes(sum((Decimal(l["emissions_kg"]) for l in rows), ZERO)))
        for l in rows:
            by_facility[l["facility_id"], key] += Decimal(l["emissions_kg"])
        stated = (spread.get(key) or {}).get("uncertainty_pct")
        check(f"{key} uncertainty %", stated, _shared_pct(rows, correlations) if shared else independent_lines_pct(rows))
    for row in report.get("by_facility") or []:
        for key in ("scope1", "scope2_location", "scope2_market"):
            if row.get(f"{key}_tco2e") is not None:
                check(f"facility {row['facility_id']} {key}", row[f"{key}_tco2e"],
                      to_tonnes(by_facility[row["facility_id"], key]))
    if shared and report.get("scope3"):
        rows = report["scope3"]["lines"]
        check("scope3", totals["scope3"], to_tonnes(sum((Decimal(l["emissions_kg"]) for l in rows), ZERO)) if rows else None)
        check("scope3 uncertainty %", report["scope3_uncertainty_pct"], _shared_pct(rows, correlations) if rows else None)
        for cat in report["scope3"]["categories"]:
            own = [Decimal(l["emissions_kg"]) for l in rows if l["category"] == cat["category"]]
            check(cat["category"], cat["emissions_kg"], sum(own, ZERO) if own else None)
        check("scope 1 + 2 + 3 uncertainty %", report["combined_uncertainty_scope123"]["combined_uncertainty_pct"],
              _shared_pct([l for l in lines if l["method"] != "market"] + rows, correlations))
    return {"methodology_version": method, "reproduced": all(c["match"] for c in checks), "checks": checks,
            "detail": ("Recalculated from the lines stored in the report" if shared else
                       "Recalculated from the lines stored in the report; this methodology treated every line's error as "
                       "independent, so its uncertainty is too narrow where lines share a factor")}
