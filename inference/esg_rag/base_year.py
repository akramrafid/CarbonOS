"""
Base-year recalculation (GHG Protocol Corporate Standard, ch. 5). Pure functions, Decimal only.

A change moves the base year by  base-year emissions of the operation x (share after - share before).
The ledger tests the changes approved since the current base year, together:

    gross = sum |change|          net = |sum of changes|

The threshold is compared with the exact ratio, not a rounded one. Gross is the default: an acquisition and a divestment
of equal size are two structural changes although their net is zero. The Standard asks for the cumulative effect and
leaves the threshold to the company, so both figures are always shown.
"""
from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP
from typing import Dict, List, Optional

STANDARD = "GHG Protocol Corporate Standard, chapter 5"
SCOPES = ("scope1", "scope2", "scope3")
BASES = ("gross", "net")
STRUCTURAL = ("acquisition", "divestment", "merger", "operational_control_change", "financial_control_change",
              "equity_share_change", "outsourcing", "insourcing")
KINDS = STRUCTURAL + ("methodology_change", "data_correction")
THREE = Decimal("0.001")


@dataclass(frozen=True)
class Change:
    id: str
    kind: str
    emissions: Dict[str, Optional[Decimal]]  # base-year tCO2e per scope; None = not known
    share_before: Decimal = Decimal(0)  # 0..1; 0 and 1 for a change given as a difference
    share_after: Decimal = Decimal(1)

    def delta(self, scope: str) -> Optional[Decimal]:
        value = self.emissions.get(scope)
        return None if value is None else Decimal(value) * (self.share_after - self.share_before)


def assess(base: Dict[str, Optional[Decimal]], changes: List[Change], threshold_pct: Decimal,
           basis: str = "gross") -> Dict[str, object]:
    """Do these changes, taken together, require a recalculated base year?"""
    if basis not in BASES:
        raise ValueError(f"Unknown cumulative basis '{basis}'")
    threshold = Decimal(threshold_pct)
    if threshold <= 0:
        raise ValueError("The significance threshold must be above 0 %")
    for c in changes:
        if c.kind not in KINDS:
            raise ValueError(f"Unknown change '{c.kind}'")
    scopes = [s for s in SCOPES if base.get(s) is not None]  # a scope outside the base year cannot be restated
    total = sum((Decimal(base[s]) for s in scopes), Decimal(0))
    rows, unknown = [], []
    for c in changes:
        deltas = {s: c.delta(s) for s in scopes}
        missing = [s for s, d in deltas.items() if d is None]
        if missing:
            unknown.append({"change_id": c.id, "scopes": missing})
        rows.append({"change_id": c.id, "kind": c.kind, "by_scope": deltas,
                     "delta_tco2e": sum((d for d in deltas.values() if d is not None), Decimal(0))})
    gross = sum((abs(r["delta_tco2e"]) for r in rows), Decimal(0))
    signed = sum((r["delta_tco2e"] for r in rows), Decimal(0))
    tested = gross if basis == "gross" else abs(signed)
    if total > 0:
        required = tested * 100 >= threshold * total
        pct = lambda v: v / total * 100
    else:
        required, pct = tested > 0, lambda v: None  # no ratio to a base of zero; any change is material
    status = ("RECALCULATION_REQUIRED" if required else "UNKNOWN" if unknown else
              "BELOW_THRESHOLD" if rows else "NO_CHANGES")
    q = lambda v: None if v is None else v.quantize(THREE, rounding=ROUND_HALF_UP)
    recalculated = {s: q(Decimal(base[s]) + sum((r["by_scope"][s] or Decimal(0) for r in rows), Decimal(0))) for s in scopes}
    return {
        "standard": STANDARD, "status": status, "recalculation_required": required, "cumulative_basis": basis,
        "threshold_pct": threshold, "base_year_tco2e": q(total),
        "cumulative_tco2e": q(tested), "cumulative_pct": q(pct(tested)),
        "gross_pct": q(pct(gross)), "net_pct": q(pct(abs(signed))), "net_change_tco2e": q(signed),
        "changes": [{**r, "delta_tco2e": q(r["delta_tco2e"]), "by_scope": {s: q(d) for s, d in r["by_scope"].items()}}
                    for r in rows],
        "unknown": unknown,
        "recalculated": None if unknown else recalculated,
        "recalculated_total_tco2e": None if unknown else q(total + signed),
    }
