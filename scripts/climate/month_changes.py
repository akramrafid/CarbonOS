"""
How often a month differs much from the month before on ordinary public data. It is the reason why the product has no rule
for that and compares a month with what its season leads one to expect instead.

    python scripts/climate/month_changes.py > docs/carbonos-v4/p05/evidence/month-over-month.json

Only the selection half of the customers is used, the half on which the product's own rules raised 0.189 flags per customer
and year with a limit of at least 20 % (anomaly-selection.json).
"""
import json

import numpy as np
from evaluate import half, load

out = {"rule": "change from one month to the next, as a share of the earlier month", "sets": {}}
for name, series in (("uci_selection_customers", half(load("uci_customers_monthly_kwh.csv"), "selection")), ("eia_states", load("eia_industrial_sales_monthly_mwh.csv"))):
    changes = {k: np.abs(y[1:] / y[:-1] - 1) for k, (_, y) in series.items()}
    months = np.concatenate(list(changes.values()))
    out["sets"][name] = {"series": len(series), "months": len(months), **{
        f"above_{limit}_pct": {"share_of_months_pct": round(100 * float((months > limit / 100).mean()), 1),
                               "flags_per_series_and_year": round(12 * float((months > limit / 100).mean()), 2),
                               "series_with_a_flag_pct": round(100 * float(np.mean([(c > limit / 100).any() for c in changes.values()])), 1)} for limit in (20, 50)}}
print(json.dumps(out, indent=1))
