"""
RMSE, sMAPE, bias and the spread between customers for the frozen forecast, steps 1 to 6.

    python scripts/climate/more_measures.py > docs/carbonos-v4/p05/evidence/forecast-more-measures.json

Written after the confirmation run and used for no decision: the criteria were judged by forecast-confirmation.json alone.
"""
import json
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from evaluate import cf, half, load

MODELS, STEPS, FIRST = ("seasonal_naive", "fading_growth_1_0.7"), 6, cf.MIN_MONTHS


def one(y):
    return {m: {**cf.measures(y, cf.rolling_origin(y, m, STEPS, FIRST), FIRST), "mean": float(y[FIRST:].mean())} for m in MODELS}


if __name__ == "__main__":
    out = {"written": "After the confirmation, for no decision.", "steps": "1 to 6", "first_origin": FIRST, "sets": {}}
    sets = {"uci_confirmation": half(load("uci_customers_monthly_kwh.csv"), "confirmation"), "eia_states": load("eia_industrial_sales_monthly_mwh.csv")}
    with ProcessPoolExecutor(4) as pool:
        for name, series in sets.items():
            rows = [r for r in pool.map(one, [y for _, y in series.values()]) if all(r[m]["mae"] for m in MODELS)]
            quantiles = lambda v: [round(float(q), 3) for q in np.quantile(v, (0.1, 0.5, 0.9))]
            ratio = lambda key: float(np.exp(np.mean([np.log(r[MODELS[1]][key] / r[MODELS[0]][key]) for r in rows])))
            out["sets"][name] = {
                "series": len(rows), "relative_mae": round(ratio("mae"), 4), "relative_rmse": round(ratio("rmse"), 4),
                "relative_mae_10_50_90_pct_of_series": quantiles([r[MODELS[1]]["mae"] / r[MODELS[0]]["mae"] for r in rows]),
                **{m: {"smape_pct_10_50_90": quantiles([r[m]["smape_pct"] for r in rows]),
                       "mase_10_50_90": quantiles([r[m]["mase"] for r in rows if r[m]["mase"] is not None]),
                       "bias_pct_of_mean_10_50_90": quantiles([100 * r[m]["bias"] / r[m]["mean"] for r in rows])} for m in MODELS}}
    print(json.dumps(out, indent=1))
