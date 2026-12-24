"""Production code against the second program on random plans with at most 12 measures: every combination is tried there.
    python tests/validation/decarb_compare.py --cases 2000 [--first 100000] [--jobs 6] [--out FILE]
    python tests/validation/decarb_compare.py --planted [--out FILE]
--planted puts one error at a time into a copy of the production code and tells whether the comparison notices it."""
import argparse
import json
import shutil
import subprocess
import sys
import tempfile
import time
import warnings
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PLANTED = [  # file, text, replacement, what is wrong with it
    ("decarb_economics.py", "return sum(f / (1 + rate) ** t for", "return sum(f / (1 + rate) ** (t + 1) for", "discounted one year too much"),
    ("decarb_model.py", "again[:, t - 1] +=", "again[:, t] +=", "replacement paid a year late"),
    ("decarb_model.py", "np.ceil(m.lead_months / 12 - 1e-9)", "np.floor(m.lead_months / 12)", "savings start before the work is finished"),
    ("decarb_model.py", "purchased = use - own_used - self_used", "purchased = use - own_used - self_used - exported", "exported power counted as a reduction"),
    ("decarb_model.py", "counted = purchased + np.where(kept, 0.0, self_used)", "counted = purchased", "reduction claimed although the certificates are sold"),
    ("decarb_model.py", "use = total * grow * left + pump_kwh", "use = total * grow * left", "electricity of the heat pump forgotten"),
    ("decarb_model.py", 'left = left * cut("energy_management", lambda m: _pct(m, "electricity_saving_pct", case))',
     'left = left - (1 - cut("energy_management", lambda m: _pct(m, "electricity_saving_pct", case)))', "savings of two measures added instead of multiplied"),
    ("decarb_model.py", "hot_left - solar - pump)", "hot_left)", "the same hot water covered twice"),
    ("decarb_model.py", "boiler = (delivered - solar - pump + losses) / (1 - stack_now - other_now)", "boiler = (delivered - solar - pump + losses) / (1 - stack - other)", "a better boiler changes nothing"),
    ("decarb_model.py", "self_used = np.minimum(load - own_used, new)", "self_used = np.minimum(load, new)", "solar power used that the existing panels already supply"),
    ("decarb_optimizer.py", "(kept[:k] <= v).all(axis=1)", "(kept[:k, :-1] <= v[:-1]).all(axis=1)", "combinations dropped that may still be needed"),
    ("decarb_optimizer.py", 'table.columns["capex"] <= budget', 'table.columns["capex"] <= budget * 1.05', "budget exceeded"),
    ("decarb_optimizer.py", "keys = [-table.mask, table.count]", "keys = [table.mask, table.count]", "a tie decided the other way round"),
    ("decarb_optimizer.py", '"min_cost": ("cost", "emissions")', '"min_cost": ("capex", "emissions")', "smallest investment instead of smallest cost"),
]


def compare(first, last, code):
    warnings.simplefilter("ignore")
    sys.path[:0] = [str(code), str(ROOT / "tests"), str(ROOT / "tests/validation"), str(ROOT / "inference")]
    import decarb_cases
    from decarb_reference import Reference
    from esg_rag import decarb_plan
    out = {"cases": 0, "optimal": 0, "infeasible": 0, "with_12_measures": 0, "with_a_tie": 0, "with_energy_management": 0, "combinations_tried": 0, "different": [], "errors": {}}
    for seed in range(first, last):
        base, plan = decarb_cases.random_case(seed, 12)
        if seed % 4 == 0 and len(plan["measures"]) < 12:  # a real tie: the same measure twice, of which only one can be chosen
            plan["measures"].append({**plan["measures"][0], "id": "twin", "use": "optional"})
            out["with_a_tie"] += 1
        if seed % 4 == 1 and len(plan["measures"]) < 10:  # meters and energy management, which rarely meet by chance and act on what others leave
            where = plan["measures"][0]["facility_id"]
            free = dict(capex=0, opex_change=0, life_years=10, lead_months=0, downtime_days=0)
            plan["measures"] += [decarb_cases.measure("led_lighting", "light", where, **free), decarb_cases.measure("metering", "meters", where, **free), decarb_cases.measure("energy_management", "care", where, **free)]
        out["cases"] += 1
        try:
            r = decarb_plan.run(base, plan)
        except Exception as error:  # the engine stopped: also a difference
            out["different"].append(seed)
            out["errors"][f"{type(error).__name__}: {str(error)[:60]}"] = out["errors"].get(f"{type(error).__name__}: {str(error)[:60]}", 0) + 1
            continue
        ref = Reference(base, plan)
        ids, v = ref.best()
        out["with_12_measures"] += len(ref.measures) == 12
        out["combinations_tried"] += 2 ** len(ref.measures)
        if r["status"] == "INFEASIBLE" and ids is None:
            out["infeasible"] += 1
            continue
        p = r["portfolio"]
        same = p is not None and ids is not None and sorted(p["measures"]) == sorted(ids) and all(abs(x - y) < 0.05 for x, y in (
            (p["avoided_kg"], -v["emissions"] / 1000), (p["npv"], -v["cost"] / 100), (p["capex"], v["capex"] / 100), (p["target_year"]["avoided_kg"], -v["target"] / 1000)))
        out["optimal"] += same
        out["with_energy_management"] += bool(p and any(m["kind"] == "energy_management" and m["id"] in p["measures"] for m in plan["measures"]))
        if not same:
            out["different"].append(seed)
    return out


def part(first, last, code):
    done = subprocess.run([sys.executable, "-W", "ignore", __file__, "--part", str(first), str(last), str(code)], capture_output=True, text=True, cwd=ROOT)
    return json.loads(done.stdout.splitlines()[-1]) if done.returncode == 0 else {"stopped": done.stderr.strip().splitlines()[-1][:200]}


def planted(entry):
    file, text, wrong, meaning = entry
    with tempfile.TemporaryDirectory() as d:
        shutil.copytree(ROOT / "inference/esg_rag", Path(d) / "esg_rag", ignore=shutil.ignore_patterns("demo_fixture", "__pycache__"))
        at = Path(d) / "esg_rag" / file
        source = at.read_text(encoding="utf-8")
        assert source.count(text) == 1, (file, text, source.count(text))
        at.write_text(source.replace(text, wrong), encoding="utf-8")
        r = part(0, 120, d)
    return {"file": file, "error": meaning, "noticed": bool(r.get("different") or r.get("stopped")), "cases_that_differ": len(r.get("different", [])), "of": 120, "of_these_stopped": sum(r.get("errors", {}).values()), **({"stopped": r["stopped"]} if "stopped" in r else {})}


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--part", nargs=3)
    ap.add_argument("--cases", type=int, default=600)
    ap.add_argument("--first", type=int, default=100_000)
    ap.add_argument("--jobs", type=int, default=6)
    ap.add_argument("--planted", action="store_true")
    ap.add_argument("--out")
    a = ap.parse_args()
    if a.part:
        print(json.dumps(compare(int(a.part[0]), int(a.part[1]), a.part[2])))
        sys.exit(0)
    start = time.time()
    with ThreadPoolExecutor(a.jobs) as pool:
        if a.planted:
            rows = list(pool.map(planted, PLANTED))
            out, good = {"planted": rows, "noticed": sum(r["noticed"] for r in rows), "of": len(rows)}, all(r["noticed"] for r in rows)
        else:
            size = -(-a.cases // a.jobs)
            rows = list(pool.map(lambda i: part(a.first + i * size, a.first + (i + 1) * size, ROOT / "inference"), range(a.jobs)))
            stopped = [r["stopped"] for r in rows if "stopped" in r]
            out = {"seeds": [a.first, a.first + size * a.jobs - 1], **{k: sum(r[k] for r in rows if k in r) for k in ("cases", "optimal", "infeasible", "with_12_measures", "with_a_tie", "with_energy_management", "combinations_tried")},
                   "different": sum((r.get("different", []) for r in rows), []), "stopped": stopped}
            good = not out["different"] and not stopped
    out["seconds"] = round(time.time() - start, 1)
    print(json.dumps(out, indent=1))
    if a.out:
        Path(a.out).write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    sys.exit(0 if good else 1)
