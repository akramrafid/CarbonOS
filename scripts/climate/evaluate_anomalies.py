"""
How many flags do real, unchanged consumption data produce, and how many planted faults do the rules find?

    python scripts/climate/evaluate_anomalies.py select | confirm | repeat

Rules: docs/carbonos-v4/p05/evidence/protocol-anomalies.json. Planted faults test the rules. They say nothing about how
often such faults occur in a real factory, or how well real ones would be found.
"""
import json
import sys

import numpy as np

import evaluate as ev  # scripts/climate/evaluate.py; also puts the service on the path
from esg_rag import climate_anomalies as ca

PROTOCOL = json.loads((ev.OUT / "protocol-anomalies.json").read_text())
STATISTICAL = ("UNEXPECTED_HIGH", "UNEXPECTED_LOW", "LEVEL_SHIFT")
FITTING = {"spike": ("UNEXPECTED_HIGH", "LEVEL_SHIFT", "SCALE_JUMP"), "drop": ("UNEXPECTED_LOW", "LEVEL_SHIFT", "SCALE_JUMP"),
           "zero": ("UNEXPECTED_LOW", "LEVEL_SHIFT"), "decimal": ("SCALE_JUMP",), "unit": ("SCALE_JUMP",),
           "shift": ("UNEXPECTED_HIGH", "LEVEL_SHIFT"), "copied": ("REPEATED_VALUE",)}


def plant(y, fault, at):
    y, (kind, _, size) = y.copy(), fault.partition("_")
    if kind == "shift":
        y[at:] *= float(size)
    elif kind == "copied":
        y[at] = y[at - 1]
    else:
        y[at] *= {"zero": 0, "unit": 0.001}.get(kind, float(size or 0))
    return y


def flags(y, scales, share):
    return ca.scale_jumps(y) + ca.repeated_values(y) + ca.unexpected(y, scales, share)


def run(series, scales, share):
    rng = np.random.default_rng(PROTOCOL["seed"])
    years = sum(max(0, len(y) - ca.FIRST_JUDGED) for _, y in series.values()) / 12
    plain = {k: flags(y, scales, share) for k, (_, y) in series.items()}
    counts = {r: sum(f.rule == r for fs in plain.values() for f in fs) for r in (*STATISTICAL, "SCALE_JUMP", "REPEATED_VALUE")}
    out = {"customers": len(series), "judged_customer_years": round(years, 1), "flags_on_unchanged_data": counts,
           "statistical_flags_per_customer_year": round(sum(counts[r] for r in STATISTICAL) / years, 3),
           "customers_without_statistical_flag_pct": round(100 * np.mean([not any(f.rule in STATISTICAL for f in fs) for fs in plain.values()]), 1),
           "planted": {}}
    for fault in PROTOCOL["faults"]:
        found, delay, tried = 0, [], 0
        for key, (_, y) in series.items():
            at = int(rng.integers(ca.FIRST_JUDGED, len(y) - 2))
            fits, window = FITTING[fault.split("_")[0]], 3 if fault.startswith("shift") else 1
            before = {(f.rule, f.index) for f in plain[key]}
            if not y[at] or any(r in fits and at <= i < at + window for r, i in before):
                continue  # already flagged there without the fault: it cannot show anything
            tried += 1
            hits = [f for f in flags(plant(y, fault, at), scales, share) if f.rule in fits and at <= f.index < at + window]
            if hits:
                found += 1
                delay.append(min(f.index for f in hits) - at)
        out["planted"][fault] = {"tried": tried, "found": found, "found_pct": round(100 * found / tried, 1),
                                 "median_delay_months": float(np.median(delay)) if delay else None}
    return out


def pct(r, *faults):
    return 100 * sum(r["planted"][f]["found"] for f in faults) / sum(r["planted"][f]["tried"] for f in faults)


def main(stage):
    everything = ev.load("uci_customers_monthly_kwh.csv")
    if stage == "select":
        series, grid = ev.half(everything, "selection"), PROTOCOL["grid"]
        runs = [{"scales": k, "share": s, **run(series, k, s)} for k in grid["scales"] for s in grid["share"]]
        allowed = [r for r in runs if r["statistical_flags_per_customer_year"] <= 0.5] or runs
        best = max(allowed, key=lambda r: (pct(r, "spike_1.5", "drop_0.5"), -r["statistical_flags_per_customer_year"]))
        return {"runs": runs, "chosen": {"scales": best["scales"], "share": best["share"]}}
    frozen = PROTOCOL["frozen"]
    now = {"rules": ev.sha(ev.ROOT / "inference/esg_rag/climate_anomalies.py"), "engine": ev.sha(ev.ROOT / "inference/esg_rag/climate_forecast.py")}
    if now != {k: frozen[k] for k in now}:
        raise SystemExit(f"Not the frozen state: {now}")
    r, c = run(ev.half(everything, "confirmation"), ca.LIMIT_SCALES, ca.LIMIT_SHARE), PROTOCOL["criteria"]
    return {**r, "criteria": {
        "flags": r["statistical_flags_per_customer_year"] <= c["flags_per_customer_year_at_most"],
        "decimal_and_unit": pct(r, "decimal_10", "unit_1000") >= c["decimal_and_unit_found_pct_at_least"],
        "spike_and_drop": pct(r, "spike_1.5", "drop_0.5") >= c["spike_and_drop_found_pct_at_least"]}}


if __name__ == "__main__":
    stage = sys.argv[1]
    target = ev.OUT / {"select": "anomaly-selection.json"}.get(stage, "anomaly-confirmation.json")
    if stage == "confirm" and target.exists():
        raise SystemExit("The confirmation has been run. Use `repeat` to reproduce it.")
    result = {"stage": stage, "protocol_sha256": ev.sha(ev.OUT / "protocol-anomalies.json"), **main(stage)}
    text = json.dumps(result, indent=1) + "\n"
    if stage != "repeat":
        target.write_text(text)
    print(text)
