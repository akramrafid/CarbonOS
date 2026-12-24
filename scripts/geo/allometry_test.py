"""
Tests published tree equations on 326 mangrove trees that were cut and weighed, and applies them to 140 inventory plots.

    python scripts/geo/allometry_test.py allom.xlsx inv.xlsx

Data: Rahman et al. 2021, doi 10.5281/zenodo.5544398, CC BY 4.0. Group a was used to make the Mahmood 2019 equations, group b was kept
aside by their authors. Writes inference/esg_rag/geo_equations.json and docs/carbonos-v4/p08/evidence/biomass/allometry.json.
"""
import hashlib
import json
import math
import pathlib
import sys

import numpy as np
import pandas as pd

ROOT = pathlib.Path(__file__).parents[2]
OUT = ROOT / "inference/esg_rag/geo_equations.json"
SOURCE = "Equation as printed in the analysis code of Rahman et al. 2021 (doi 10.5281/zenodo.5544398, CC BY 4.0)"
EQUATIONS = {
    "mahmood-2019-dhw": {"name": "Mahmood et al. 2019, Sundarbans, diameter, height and wood density", "form": "log_dhw", "needs": ["dbh", "height", "density"], "coefficients": {"cf": 1.0222, "a": -6.7189, "b": 2.1634, "h": 0.3752, "w": 0.6895}},
    "mahmood-2019-dh": {"name": "Mahmood et al. 2019, Sundarbans, diameter and height", "form": "log_dhw", "needs": ["dbh", "height"], "coefficients": {"cf": 1.0362, "a": -2.4317, "b": 2.1341, "h": 0.4953}},
    "mahmood-2019-d": {"name": "Mahmood et al. 2019, Sundarbans, diameter only", "form": "log_dhw", "needs": ["dbh"], "coefficients": {"cf": 1.0445, "a": -1.9272, "b": 2.3517}},
    "chave-2014-dhw": {"name": "Chave et al. 2014, tropical trees", "form": "power_dhw", "needs": ["dbh", "height", "density"], "coefficients": {"a": 0.0673, "b": 0.976}},
}
REJECTED = {"komiyama-2005-dw": lambda d, h, w: 0.251 * w * d ** 2.46}


def kg(eq, d, h, w):
    c = eq["coefficients"]
    return c["cf"] * np.exp(c["a"] + c["b"] * np.log(d) + c.get("h", 0) * np.log(h) + c.get("w", 0) * np.log(w * 1000)) if eq["form"] == "log_dhw" else c["a"] * (w * d ** 2 * h) ** c["b"]


def score(p, y):
    rng = np.random.default_rng(20261225)
    draws = rng.integers(0, len(y), (2000, len(y)))
    bias = 100 * (p[draws].sum(1) / y[draws].sum(1) - 1)
    return {"trees": len(y), "bias_pct": round(float(100 * (p.sum() / y.sum() - 1)), 1), "bias_pct_low": round(float(np.percentile(bias, 2.5)), 1), "bias_pct_high": round(float(np.percentile(bias, 97.5)), 1),
            "rmse_kg": round(float(np.sqrt(((p - y) ** 2).mean())), 1), "spread_of_log_ratio": round(float(np.log(y / p).std(ddof=1)), 3)}


trees = pd.read_excel(sys.argv[1]).rename(columns={"agb(kg)": "agb"})
wd = next(c for c in trees.columns if c.lower().startswith("wd"))
held = trees[trees.dataset == "b"]
report = {"data": "10.5281/zenodo.5544398", "licence": "CC BY 4.0", "files_sha256": {p.split("/")[-1]: hashlib.sha256(open(p, "rb").read()).hexdigest() for p in sys.argv[1:3]},
          "trees": {"used_to_make_mahmood_2019": int((trees.dataset == "a").sum()), "kept_aside": len(held)}, "equations": {}}
register = {"source": SOURCE, "note": "The diameter range is that of the 326 weighed trees of the test. Species without a weighed tree are named in every plot result.", "equations": {}}
for name, eq in EQUATIONS.items():
    f = lambda t: kg(eq, t.dbh.values, t.hgt.values, t[wd].values / 1000)
    report["equations"][name] = {"kept_aside": score(f(held), held.agb.values), "all": score(f(trees), trees.agb.values)}
    register["equations"][name] = {**eq, "dbh_range_cm": [float(trees.dbh.min()), float(trees.dbh.max())], "region": "Tested on trees of the Bangladesh Sundarbans", "test": {"independent": True, **report["equations"][name]["kept_aside"], "species": sorted(held.localname.unique().tolist())}}
for name, f in REJECTED.items():
    report["equations"][name] = {"kept_aside": score(f(held.dbh.values, held.hgt.values, held[wd].values / 1000), held.agb.values), "offered": False}
OUT.write_text(json.dumps(register, indent=1) + "\n")

inv = pd.read_excel(sys.argv[2])
known = set(held.localname)
same = {"BAEN_K": "BAEN", "BAEN_M": "BAEN", "BAEN_S": "BAEN", "KAKRA_L": "KAKRA", "JHANA_M": "JHANA", "JHANA_A": "JHANA"}
inv["tested"] = inv.localname.map(lambda s: same.get(s, s) in known)
area = np.where(inv.dbh > 14.4, math.pi * 11.3 ** 2, math.pi * 5 ** 2) / 1e4
report["inventory"] = {"plots": int(inv["plot"].nunique()), "trees": len(inv), "trees_of_untested_species": int((~inv.tested).sum()), "most_common_untested": inv.localname[~inv.tested].value_counts().head(3).to_dict(), "design": "circle of 11.3 m for diameters above 14.4 cm, 5 m below", "dry_density": "dwd", "by_equation": {}}
for name, eq in EQUATIONS.items():
    t = kg(eq, inv.dbh.values, inv.hgt.values, inv.dwd.values) / 1000 / area
    per = pd.Series(t).groupby(inv["plot"]).sum()
    zone = inv.groupby("plot")["plot.id"].first() // 1000
    half = lambda v: 1.96 * v.std(ddof=1) / math.sqrt(len(v))  # large-sample value; the service uses t
    report["inventory"]["by_equation"][name] = {"mean_t_per_ha": round(per.mean(), 1), "sampling_half_width": round(half(per), 1), "share_from_untested_species_pct": round(100 * t[~inv.tested.values].sum() / t.sum(), 1),
        "zones": {int(z): {"plots": len(v), "mean": round(v.mean(), 1), "sd": round(v.std(ddof=1), 1)} for z, v in per.groupby(zone)}}
path = ROOT / "docs/carbonos-v4/p08/evidence/biomass/allometry.json"
path.write_text(json.dumps(report, indent=1) + "\n")
print(json.dumps(report, indent=1))
