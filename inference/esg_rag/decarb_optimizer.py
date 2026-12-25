"""
Which combination of measures is best under the limits. The answer is exact.

The model is not linear (solar power depends on what is left to supply), so no linear programme is used. Instead:

1. Every allowed combination of one site is worked out by the model: at most 2^14.
2. Sites do not share energy, only money. Money and tonnes of two sites add up, so a combination that is worse or equal in
   every figure that counts (and in every limit) can be dropped: whatever the other sites do, it never becomes better.
3. The remaining combinations of the sites are joined one site after another, and the best is taken.

Figures are whole numbers (grams of CO2e, hundredths of the currency) before anything is compared. Comparing is therefore
exact, and ties are real ties. They are decided by: lower investment, then the other figure, then fewer measures, then the
measure that stands first in the plan. A plan above the limits of size is refused, not approximated.
"""
from dataclasses import dataclass
from typing import Dict, List, Optional

import numpy as np

SOLVER = "carbonos-pareto-enumeration-1.0"
MAX_PER_SITE = 14
MAX_TOTAL = 60  # a choice is one 64-bit number
MAX_PAIRS = 6_000_000
GRAMS, CENTS = 1000, 100  # for one kg and one unit of the currency


class TooLarge(ValueError):
    pass


@dataclass
class Table:
    """One row for each allowed combination of a site. Lower is better in every column; reductions are negative."""
    mask: np.ndarray  # bit (total - 1 - i) stands for measure i of the plan
    count: np.ndarray
    columns: Dict[str, np.ndarray]  # emissions, target, cost: int64; capex: int64; capex_year: int64 (rows, years)

    def take(self, rows) -> "Table":
        return Table(self.mask[rows], self.count[rows], {k: v[rows] for k, v in self.columns.items()})


OBJECTIVES = {  # figure to minimise first, then what decides a tie after the investment
    "max_reduction": ("emissions", "cost"),
    "min_cost": ("cost", "emissions"),
    "min_capex": ("capex", "cost"),
    "max_target_year": ("target", "cost")}


def _matrix(table: Table, names: List[str]) -> np.ndarray:
    return np.column_stack([table.columns[k] for k in names])


def _order(table: Table, names: List[str]) -> np.ndarray:
    """Best first by the columns, then fewer measures, then the first measure in the plan."""
    values = _matrix(table, names)
    keys = [-table.mask, table.count] + [values[:, i] for i in reversed(range(values.shape[1]))]
    return np.lexsort(keys)


def prune(table: Table, names: List[str]) -> Table:
    """Without the rows that another row equals or beats in every column."""
    rows = _order(table, names)
    values = _matrix(table, names)[rows]
    kept = np.empty_like(values)
    keep, k = [], 0
    for i, v in enumerate(values):  # sorted: only an earlier row can be better or equal everywhere
        if not k or not (kept[:k] <= v).all(axis=1).any():
            kept[k], k = v, k + 1
            keep.append(i)
    return table.take(rows[keep])


def _allowed(table: Table, budget, yearly, target) -> Table:
    ok = np.ones(len(table.mask), bool)
    if budget is not None:
        ok &= table.columns["capex"] <= budget
    if yearly is not None:
        ok &= (table.columns["capex_year"] <= np.asarray(yearly)).all(axis=1)
    if target is not None:
        ok &= table.columns["target"] <= target
    return table.take(ok)


def _join(a: Table, b: Table) -> Table:
    n, m = len(a.mask), len(b.mask)
    if n * m > MAX_PAIRS:
        raise TooLarge(f"{n} x {m} combinations")
    i, j = np.repeat(np.arange(n), m), np.tile(np.arange(m), n)
    return Table(a.mask[i] | b.mask[j], a.count[i] + b.count[j], {k: a.columns[k][i] + b.columns[k][j] for k in a.columns})


def _joined(tables: List[Table], names: List[str], budget, yearly) -> Table:
    out = None
    for t in tables:
        t = prune(_allowed(t, budget, yearly, None), names)
        out = t if out is None else prune(_allowed(_join(out, t), budget, yearly, None), names)
        if not len(out.mask):
            break
    return out


def solve(tables: List[Table], objective: str, budget: Optional[int] = None, yearly: Optional[List[int]] = None,
          target: Optional[int] = None) -> Optional[dict]:
    """The best row, or None if nothing satisfies the limits. budget: largest investment; yearly: largest investment for each
    moment; target: the reduction in the target year as a negative number of grams."""
    first, second = OBJECTIVES[objective]
    names = list(dict.fromkeys([first, "capex", second] + (["target"] if target is not None else []) + (["capex_year"] if yearly is not None else [])))
    out = _allowed(_joined(tables, names, budget, yearly), None, None, target)
    if not len(out.mask):
        return None
    best = _order(out, names)[0]
    return {"mask": int(out.mask[best]), **{k: v[best].tolist() for k, v in out.columns.items()}}


def frontier(tables: List[Table], yearly: Optional[List[int]] = None) -> List[dict]:
    """For every amount of money the largest reduction: each step that a larger budget brings, cheapest first."""
    names = ["capex", "emissions", "cost"] + (["capex_year"] if yearly is not None else [])
    out = _joined(tables, names, None, yearly)
    rows, points, best = _order(out, ["capex", "emissions", "cost"]), [], None
    for r in rows:
        e = int(out.columns["emissions"][r])
        if best is None or e < best:
            best = e
            points.append({"mask": int(out.mask[r]), **{k: out.columns[k][r].tolist() for k in ("capex", "emissions", "cost", "target")}})
    return points
