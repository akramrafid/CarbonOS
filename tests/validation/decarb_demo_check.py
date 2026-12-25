"""Is the plan of the demonstration really the best one? Answered without the optimizer: every allowed combination of each
facility is worked out by the second program, then every pair of them is compared.
Usage: python tests/validation/decarb_demo_check.py CONTEXT.json [RESULT.json]   (CONTEXT: the answer of /decarbonization/context)"""
import itertools
import json
import math
import sys
import time

import numpy as np

from decarb_reference import Reference, ways

BUDGETS = (0, 5e6, 20e6, 42e6, 60e6, 90e6, 127.4e6, 127.6e6, 150e6, None)


def options(ref, site):
    own = [m for m in ref.measures if m.site == site]
    out = []
    for bits in itertools.product((1, 0), repeat=len(own)):
        chosen = [m for m, b in zip(own, bits) if b]
        if ways(chosen, ref.survey[site]):
            flow, avoided, invest, _ = ref.site(site, chosen)
            worth = math.fsum(f / (1 + ref.discount) ** t for t, f in enumerate(flow))
            out.append((tuple(m.id for m in chosen), -round(1000 * math.fsum(avoided)), -round(100 * worth), sum(round(100 * c) for c in invest), -round(1000 * avoided[ref.t - 1])))
    return out


def check(baseline, inputs):
    ref = Reference(baseline, inputs)
    a, b = (options(ref, s) for s in ref.base)
    grid = [np.add.outer([x[k] for x in a], [x[k] for x in b]) for k in (1, 2, 3, 4)]
    emissions, cost, capex, target = (g.ravel() for g in grid)
    need = -math.ceil((ref.year((), ref.t)["kg"] - ref.base_kg() * (1 - inputs["limits"]["target_pct"] / 100)) * 1000 - 1e-6)
    rows = []
    for goal, budget in itertools.product(("max_reduction", "min_cost", "reach_target"), BUDGETS):
        fits = np.ones(len(capex), bool) if budget is None else capex <= round(100 * budget)
        if goal == "reach_target":
            fits &= target <= need
        at = np.flatnonzero(fits)
        best = None
        if len(at):
            keys = (capex[at], emissions[at]) if goal == "max_reduction" else (capex[at], cost[at])
            i = at[np.lexsort((keys[0], keys[1]))[0]]
            best = {"measures": sorted(a[i // len(b)][0] + b[i % len(b)][0]), "avoided_kg": -int(emissions[i]) / 1000, "npv": -int(cost[i]) / 100, "capex": int(capex[i]) / 100}
        rows.append({"objective": goal, "budget": budget, "best": best})
    return {"combinations_of_each_facility": [len(a), len(b)], "pairs_compared": len(capex), "rows": rows}


if __name__ == "__main__":
    sys.path[:0] = ["inference"]
    from esg_rag import decarb_plan  # only to compare with: nothing above uses it
    context, start = json.load(open(sys.argv[1])), time.time()
    found = check(context["baseline"], context["inputs"])
    for row in found["rows"]:
        inputs = {**context["inputs"], "objective": row["objective"], "limits": {**context["inputs"]["limits"], "budget": row["budget"]}}
        p = decarb_plan.run(context["baseline"], inputs)["portfolio"]
        best = row["best"]
        row["service_agrees"] = (p is None) if best is None else sorted(p["measures"]) == best["measures"] and all(abs(p[k] - best[k]) < 0.05 for k in ("avoided_kg", "npv", "capex"))
    found["seconds"] = round(time.time() - start, 1)
    print(json.dumps({k: v for k, v in found.items() if k != "rows"}), "agree:", sum(r["service_agrees"] for r in found["rows"]), "of", len(found["rows"]))
    for r in found["rows"]:
        print(r["objective"], r["budget"], r["service_agrees"], r["best"] and (len(r["best"]["measures"]), r["best"]["capex"], r["best"]["avoided_kg"], r["best"]["npv"]))
    if len(sys.argv) > 2:
        json.dump(found, open(sys.argv[2], "w"), indent=1)
    sys.exit(0 if all(r["service_agrees"] for r in found["rows"]) else 1)
