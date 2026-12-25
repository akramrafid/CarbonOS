"""
Which forecasting model may compete, and how good is the product's forecast on real consumption?

    python scripts/climate/evaluate.py select      models and interval methods, on the selection half only
    python scripts/climate/evaluate.py select2     the same after amendment 1: only models that need one customer's history
    python scripts/climate/evaluate.py select3     after amendment 2: how the candidate is used, and its intervals
    python scripts/climate/evaluate.py confirm     the frozen choice, once, on data nobody has looked at
    python scripts/climate/evaluate.py repeat      the confirmation again, to check that the stored result can be reproduced

The rules are in docs/carbonos-v4/p05/evidence/protocol.json, written before the first run. `confirm` refuses to run a
second time, and refuses if the engine, the data or the protocol are not the frozen ones.
"""
import csv
import hashlib
import json
import pathlib
import sys
import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "inference"))
from esg_rag import climate_forecast as cf  # noqa: E402

DATA = ROOT / "inference/esg_rag/eval_data/climate"
OUT = ROOT / "docs/carbonos-v4/p05/evidence"
PROTOCOL = json.loads((OUT / "protocol.json").read_text())
STEPS = 12
sha = lambda path: hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()


def load(name):
    """{series: (index of its first month, values)}: the unbroken run of months that ends with the last one."""
    with open(DATA / name, newline="") as f:
        rows = list(csv.reader(f))
    out = {}
    for key, *cells in rows[1:]:
        start = len(cells)
        while start and cells[start - 1] != "":
            start -= 1
        if len(cells) - start >= PROTOCOL["data"]["min_months"]:
            out[key] = (start, np.array([float(c) for c in cells[start:]]))
    return out


def half(series, which):
    """Every customer belongs to one half for good, decided by the hash of its name."""
    odd = {"selection": 0, "confirmation": 1}[which]
    return {k: v for k, v in series.items() if int(hashlib.sha256(k.encode()).hexdigest(), 16) % 2 == odd}


def errors_of(job):
    """All models on one series: absolute errors from origin 24 on, on the same months for every model."""
    y, names = job
    return {m: np.abs(cf.rolling_origin(y, m, STEPS, cf.MIN_MONTHS)) for m in names}


def boosted(series):
    """One gradient-boosted model over all customers. For a forecast made in month T it is trained only on months before
    T, of every customer, so neither the future nor another customer's future can reach it."""
    from sklearn.ensemble import HistGradientBoostingRegressor
    rows, target, when = [], [], []

    def features(y, t, k, month):
        level = y[t - 12:t].mean() or 1.0
        grown = y[t - 3:t].sum() / (y[t - 15:t - 12].sum() or 1.0) if t >= 15 else np.nan
        return [*(y[t - 12:t] / level), k, (month + k) % 12, y[t - 12 + k % 12] / level, grown], level

    for start, y in series.values():
        for t in range(12, len(y)):
            for k in range(min(STEPS, len(y) - t)):
                x, level = features(y, t, k, start + t)
                rows.append(x), target.append(y[t + k] / level), when.append(start + t + k)
    rows, target, when = np.array(rows), np.array(target), np.array(when)
    fitted, out = {}, {}
    for key, (start, y) in series.items():
        out[key] = np.full((len(y) - cf.MIN_MONTHS, STEPS), np.nan)
        for t in range(cf.MIN_MONTHS, len(y)):
            now = start + t
            if now not in fitted:
                past = when < now
                fitted[now] = HistGradientBoostingRegressor(loss="absolute_error", max_iter=150, learning_rate=0.06, max_leaf_nodes=15,
                                                            min_samples_leaf=40, random_state=0).fit(rows[past], target[past])
            ahead = range(min(STEPS, len(y) - t))
            pairs = [features(y, t, k, now) for k in ahead]
            guess = np.maximum(fitted[now].predict(np.array([p[0] for p in pairs])) * pairs[0][1], 0)
            out[key][t - cf.MIN_MONTHS, :len(pairs)] = np.abs(guess - y[t:])[:len(pairs)] if len(pairs) == len(y) - t else np.abs(guess - y[t:t + len(pairs)])
    return out


def interval_run(job):
    """The product as it is: at every month from 24 on, the whole service decision with nothing but the past.
    Returns rows (step, covered, width / actual, model used, |error|, |error of seasonal naive|)."""
    y, candidate, options = job
    out = []
    for t in range(cf.MIN_MONTHS, len(y)):
        steps = min(cf.longest_horizon(t), len(y) - t)
        f = cf.forecast(y[:t], cf.longest_horizon(t), candidate, **options)
        for k in range(steps):
            actual = y[t + k]
            out.append((k + 1, float(f["low"][k] <= actual <= f["high"][k]), (f["high"][k] - f["low"][k]) / (actual or np.nan),
                        float(f["model"] != cf.BASELINE), abs(f["values"][k] - actual), abs(f["alternatives"][cf.BASELINE][k] - actual),
                        abs(f["alternatives"].get(candidate, f["values"])[k] - actual)))
    return np.array(out).reshape(-1, 7)


def pool(fn, jobs):
    with ProcessPoolExecutor(6) as p:
        return list(p.map(fn, jobs, chunksize=4))


def boot(values, stat=np.mean, n=2000):
    """95 % interval by drawing customers, not months: the months of one customer are not independent."""
    rng = np.random.default_rng(PROTOCOL["seed"])
    values = np.asarray(values, float)
    draws = [stat(values[rng.integers(0, len(values), len(values))]) for _ in range(n)]
    return [round(float(q), 4) for q in np.quantile(draws, [0.025, 0.975])]


def scores(tables, series):
    """Per customer and model: log of (mean error / mean error of seasonal naive), steps 1..6, and MASE."""
    out = {}
    for m in next(iter(tables.values())):
        log, mase, by_step = [], [], {k: [] for k in cf.HORIZONS}
        for key, table in tables.items():
            base, mine = table[cf.BASELINE], table[m]
            if not np.nansum(base[:, :6]):
                continue
            log.append(np.log(max(np.nansum(mine[:, :6]) / np.nansum(base[:, :6]), 1e-9)))
            scale = cf.season_scale(series[key][1][:cf.MIN_MONTHS])
            if scale:
                mase.append(np.nanmean(mine[:, :6]) / scale)
            for k in cf.HORIZONS:
                if np.nansum(base[:, k - 1]):
                    by_step[k].append(np.log(max(np.nansum(mine[:, k - 1]) / np.nansum(base[:, k - 1]), 1e-9)))
        out[m] = {"log": np.array(log), "mase": np.array(mase), "by_step": by_step}
    return out


def table_of(scored):
    return {m: {"customers": len(s["log"]), "relative_mae": round(float(np.exp(s["log"].mean())), 4),
                "relative_mae_95": [round(float(np.exp(q)), 4) for q in boot(s["log"])],
                "better_than_seasonal_naive_pct": round(100 * float((s["log"] < 0).mean()), 1),
                "mase_geometric": round(float(np.exp(np.log(np.maximum(s["mase"], 1e-9)).mean())), 4),
                "mase_median": round(float(np.median(s["mase"])), 4),
                "relative_mae_by_step": {str(k): round(float(np.exp(np.mean(v))), 4) for k, v in s["by_step"].items() if v}}
            for m, s in scored.items()}


def intervals(runs):
    """Coverage and size of the product's intervals, with the error of the whole procedure."""
    def summary(rows_of):
        kept = [r for r in rows_of if len(r)]
        cover = np.array([r[:, 1].mean() for r in kept])
        everything = np.concatenate(kept)
        ratio = lambda i: np.array([np.log(max(r[:, i].sum() / r[:, 5].sum(), 1e-9)) for r in kept if r[:, 5].sum()])
        return {"customers": len(kept), "forecasts": len(everything), "coverage_pct": round(100 * float(cover.mean()), 1),
                "coverage_95": [round(100 * q, 1) for q in boot(cover)], "pooled_coverage_pct": round(100 * float(everything[:, 1].mean()), 1),
                "median_width_pct_of_actual": round(100 * float(np.nanmedian(everything[:, 2])), 1),
                "candidate_used_pct": round(100 * float(everything[:, 3].mean()), 1),
                "relative_mae_product": round(float(np.exp(ratio(4).mean())), 4),
                "relative_mae_candidate_always": round(float(np.exp(ratio(6).mean())), 4),
                "gate_minus_always": {"log_difference": round(float((ratio(4) - ratio(6)).mean()), 4),
                                      "standard_error": round(float((ratio(4) - ratio(6)).std(ddof=1) / np.sqrt(len(ratio(4)))), 4)}}
    out = {"steps_1_to_6": summary([r[r[:, 0] <= 6] for r in runs])}
    out["by_step"] = {str(k): summary([r[r[:, 0] == k] for r in runs]) for k in cf.HORIZONS if any((r[:, 0] == k).any() for r in runs if len(r))}
    return out


def select(pooled=True):
    series = half(load("uci_customers_monthly_kwh.csv"), "selection")
    names = list(cf.MODELS)
    tables = dict(zip(series, pool(errors_of, [(y, names) for _, y in series.values()])))
    if pooled:
        for key, table in boosted(series).items():
            tables[key]["gradient_boosting"] = table
    scored = scores(tables, series)
    order = list(scored)
    best = min(order, key=lambda m: scored[m]["log"].mean())
    close = {}
    for m in order:  # paired by customer
        d = scored[m]["log"] - scored[best]["log"]
        close[m] = {"behind_best": round(float(d.mean()), 4), "standard_error": round(float(d.std(ddof=1) / np.sqrt(len(d))), 4)}
    chosen = next(m for m in order if close[m]["behind_best"] <= close[m]["standard_error"])
    result = {"customers": len(series), "models": table_of(scored), "distance_to_best": close, "best": best, "chosen": chosen}
    return result


def select_use():
    ys = [y for _, y in half(load("uci_customers_monthly_kwh.csv"), "selection").values()]
    candidate = json.loads((OUT / "forecast-selection-2.json").read_text())["chosen"]
    run = lambda **options: intervals(pool(interval_run, [(y, candidate, options) for y in ys]))
    gates = {g: run(gate=g) for g in PROTOCOL["gates"]}
    gate = min(gates, key=lambda g: gates[g]["steps_1_to_6"]["relative_mae_product"])
    methods = {m: run(gate=gate, method=m) for m in PROTOCOL["interval_methods"]}
    cover = {m: methods[m]["steps_1_to_6"] for m in methods}
    near = [m for m in methods if 78 <= cover[m]["coverage_pct"] <= 82]
    method = (min(near, key=lambda m: cover[m]["median_width_pct_of_actual"]) if near
              else min(methods, key=lambda m: abs(cover[m]["coverage_pct"] - 80)))
    return {"candidate": candidate, "gates": gates, "gate": gate, "interval_methods": methods, "interval_method": method}


def confirm():
    frozen = PROTOCOL["frozen"]
    real = {"engine": sha(ROOT / "inference/esg_rag/climate_forecast.py"), "data": sha(DATA / "manifest.json")}
    if real != {k: frozen[k] for k in real}:
        raise SystemExit(f"Not the frozen state: {real}")
    candidate, out = frozen["candidate"], {}
    for name, series in (("uci_confirmation", half(load("uci_customers_monthly_kwh.csv"), "confirmation")),
                         ("eia_industrial_states", load("eia_industrial_sales_monthly_mwh.csv"))):
        ys = [y for _, y in series.values()]
        tables = dict(zip(series, pool(errors_of, [(y, [cf.BASELINE, "persistence", candidate]) for y in ys])))
        for key, table in boosted(series).items():  # for comparison only
            tables[key]["gradient_boosting"] = table
        out[name] = {"models": table_of(scores(tables, series)), "product": intervals(pool(interval_run, [(y, candidate, {}) for y in ys]))}
    u = out["uci_confirmation"]
    m, c = u["models"][candidate], u["product"]["steps_1_to_6"]
    limits = PROTOCOL["criteria"]
    out["criteria"] = {"better_than_seasonal_naive": m["relative_mae_95"][1] < limits["relative_mae_upper_95_below"],
                       "mase_below_one": m["mase_geometric"] < limits["mase_geometric_below"],
                       "coverage_in_target": limits["coverage_pct"][0] <= c["coverage_pct"] <= limits["coverage_pct"][1]}
    return out


if __name__ == "__main__":
    stage, started = sys.argv[1], time.time()
    if stage == "confirm" and (OUT / "forecast-confirmation.json").exists():
        raise SystemExit("The confirmation has been run. Use `repeat` to reproduce it.")
    result = {"stage": stage, "protocol_sha256": sha(OUT / "protocol.json"), "engine_sha256": sha(ROOT / "inference/esg_rag/climate_forecast.py"),
              "data_manifest_sha256": sha(DATA / "manifest.json"), "numpy": np.__version__,
              **(select_use() if stage == "select3" else select(stage == "select") if stage.startswith("select") else confirm()), "seconds": round(time.time() - started, 1)}
    text = json.dumps(result, indent=1) + "\n"
    if stage != "repeat":
        (OUT / {"select": "forecast-selection.json", "select2": "forecast-selection-2.json", "select3": "forecast-selection-3.json", "confirm": "forecast-confirmation.json"}[stage]).write_text(text)
    print(text)
