"""
Money over time. A cash flow is a list: index 0 is today (start of year 1), index t is the end of year t.

Real and nominal are never mixed: `Rates.real` turns a nominal discount rate and an inflation rate into the real rate, and
nominal() inflates real flows, so both ways give the same net present value. A figure that is not defined is returned with
the reason and never as a number.
"""
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple


@dataclass(frozen=True)
class Rates:
    basis: str  # "real" or "nominal": what the stated discount rate is
    discount: float
    inflation: float = 0.0

    @property
    def real(self) -> float:
        return self.discount if self.basis == "real" else (1 + self.discount) / (1 + self.inflation) - 1


def factors(rate: float, years: int) -> List[float]:
    return [(1 + rate) ** -t for t in range(years + 1)]


def npv(flows: List[float], rate: float) -> float:
    return sum(f / (1 + rate) ** t for t, f in enumerate(flows))


def nominal(flows: List[float], inflation: float) -> List[float]:
    return [f * (1 + inflation) ** t for t, f in enumerate(flows)]


def _undefined(reason: str) -> Dict[str, object]:
    return {"value": None, "reason": reason}


def _defined(value: float) -> Dict[str, object]:
    return {"value": value, "reason": None}


def irr(flows: List[float]) -> Dict[str, object]:
    """The rate at which the net present value is zero, if there is exactly one. With one change of sign there is one rate
    (Descartes); with several there may be several, and none of them is "the" rate."""
    signs = [f > 0 for f in flows if abs(f) > 1e-9]
    changes = sum(a != b for a, b in zip(signs, signs[1:]))
    if changes == 0:
        return _undefined("NO_CHANGE_OF_SIGN")
    if changes > 1:
        return _undefined("SEVERAL_CHANGES_OF_SIGN")
    low, high = -0.99, 1.0
    first = npv(flows, low) > 0
    while (npv(flows, high) > 0) == first:
        high *= 2
        if high > 1e6:
            return _undefined("ABOVE_ANY_SENSIBLE_RATE")
    for _ in range(200):
        middle = (low + high) / 2
        if (npv(flows, middle) > 0) == first:
            low = middle
        else:
            high = middle
    if low < -0.98999:
        return _undefined("BELOW_MINUS_99_PERCENT")
    return _defined((low + high) / 2)


def payback(flows: List[float], rate: float = 0.0) -> Dict[str, object]:
    """Years until the sum of the flows is positive and stays positive. Within a year the flow counts evenly."""
    if not any(f < -1e-9 for f in flows):
        return _undefined("NO_INVESTMENT")
    total, sums = 0.0, []
    for t, f in enumerate(flows):
        total += f / (1 + rate) ** t
        sums.append(total)
    if sums[-1] < 0:
        return _undefined("NOT_WITHIN_THE_HORIZON")
    if min(sums) >= 0:
        return _undefined("NEVER_BELOW_ZERO")  # savings came before the money was spent
    last = max(t for t, s in enumerate(sums) if s < 0)
    return _defined(last + -sums[last] / (sums[last + 1] - sums[last]))


def cost_per_tonne(net_cost: float, tonnes: float) -> Dict[str, object]:
    """Present value of all costs less all savings, for one tonne avoided. Negative: the savings are larger than the costs."""
    if abs(tonnes) < 1e-9:
        return _undefined("NO_ABATEMENT")
    if tonnes < 0:
        return _undefined("EMISSIONS_RISE")
    return _defined(net_cost / tonnes)
