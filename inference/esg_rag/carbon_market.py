"""
Prices that a person entered with their source, and what-if calculations. Pure functions with exact decimals.

This module holds no price. A result is a scenario built on stated assumptions. It is no forecast, no expected income and no advice.
"""
from decimal import ROUND_HALF_EVEN, Decimal as D, localcontext

NATURE = "SCENARIO_NOT_EXPECTED_EARNINGS"
TONNES = {"tCO2e": D(1), "kgCO2e": D("0.001"), "ktCO2e": D(1000), "MtCO2e": D(1000000), "short_tCO2e": D("0.90718474")}  # one unit in tonnes
INPUTS = ("quantity_t", "price", "delivered_pct", "cost_each", "cost_yearly", "fee_pct")
CENT = D("0.01")


def per_tonne(price: D, unit: str) -> D:
    """The price of one tonne, when the source gives it for another unit."""
    with localcontext(prec=40):
        return price / TONNES[unit]


def convert(price: D, rate: D) -> D:
    """`rate`: how much of the wanted currency one unit of the source's currency is worth, on the day of the observation."""
    if rate <= 0:
        raise ValueError("RATE_NOT_POSITIVE")
    with localcontext(prec=40):
        return price * rate


def comparable(a, b) -> list:
    """Why two observations must not stand in one line. Empty when they may."""
    return [k.upper() for k in ("currency", "programme", "category", "vintage", "basis") if a.get(k) != b.get(k)]


def summary(rows) -> list:
    """Lowest, middle and highest observation of each comparable group. Different vintages, kinds or currencies are never mixed."""
    groups = {}
    for r in rows:
        groups.setdefault(tuple(str(r.get(k)) for k in ("currency", "programme", "category", "vintage", "basis")), []).append(r)
    out = []
    for key, members in sorted(groups.items()):
        prices = sorted(m["price_t"] for m in members)
        n = len(prices)
        with localcontext(prec=40):
            middle = prices[n // 2] if n % 2 else (prices[n // 2 - 1] + prices[n // 2]) / 2
        out.append({**dict(zip(("currency", "programme", "category", "vintage", "basis"), key)), "count": n, "low": prices[0], "middle": middle, "high": prices[-1],
                    "first": min(m["observed_on"] for m in members), "last": max(m["observed_on"] for m in members)})
    return out


def _year(x) -> D:
    delivered = x["quantity_t"] * x["delivered_pct"] / 100
    income = delivered * x["price"]
    return income - income * x["fee_pct"] / 100 - delivered * x["cost_each"] - x["cost_yearly"]


def value(x, years: int, discount_pct: D, first_cost: D) -> D:
    """Today's value of the same year `years` times, paid at the end of each year, less the cost at the start."""
    with localcontext(prec=40):
        q, total = 1 + discount_pct / 100, -first_cost
        for t in range(1, years + 1):
            total += _year(x) / q ** t
        return total


def scenario(x, years: int, discount_pct: D, first_cost: D, spread_pct: D) -> dict:
    """The result, and how far it moves when one assumption at a time is lower or higher by `spread_pct` of itself."""
    bad = [k for k in INPUTS if x.get(k) is None or not x[k].is_finite() or x[k] < 0] + [k for k in ("delivered_pct", "fee_pct") if x.get(k) is not None and x[k] > 100]
    if bad or not 1 <= years <= 100 or not 0 <= spread_pct <= 100 or discount_pct <= -100:
        raise ValueError("ASSUMPTION_OUT_OF_RANGE")
    with localcontext(prec=40):
        bars = []
        for k in INPUTS:
            ends = []
            for sign in (-1, 1):
                moved = x[k] * (1 + sign * spread_pct / 100)
                ends.append(value({**x, k: min(moved, D(100)) if k.endswith("_pct") else moved}, years, discount_pct, first_cost))
            bars.append({"input": k, "low": ends[0], "high": ends[1], "span": abs(ends[1] - ends[0])})
        # The price at which nothing is left over. Income grows evenly with the price, so two points give it.
        at0, at1 = (value({**x, "price": D(p)}, years, discount_pct, first_cost) for p in (0, 1))
        even = -at0 / (at1 - at0) if at1 != at0 else None
        rows = [{"year": t, "value": _year(x)} for t in range(1, years + 1)]
        return {"nature": NATURE, "result": value(x, years, discount_pct, first_cost), "yearly": rows, "sensitivity": sorted(bars, key=lambda b: (-b["span"], b["input"])),
                "break_even_price": even if even is not None and even >= 0 else None}


def money(v) -> str:
    return None if v is None else format(v.quantize(CENT, ROUND_HALF_EVEN), "f")
