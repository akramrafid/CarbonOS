"""
Negative control of the matched-plot benchmark (plan: docs/carbonos-v4/p08/evidence/matching/protocol.json).

    python scripts/geo/matching_control.py fetch FOLDER     reads the Landsat seasons (network)
    python scripts/geo/matching_control.py test FOLDER      runs the trials and writes result.json beside the plan
"""
import datetime as dt
import json
import pathlib
import sys
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor

import numpy as np
import shapely

ROOT = pathlib.Path(__file__).parents[2]
sys.path.insert(0, str(ROOT / "inference"))
from esg_rag import geo_matching as gm, geo_raster as gr, geo_sources as src  # noqa: E402

PLAN = ROOT / "docs/carbonos-v4/p08/evidence/matching/protocol.json"
plan = json.loads(PLAN.read_text())
AREA = shapely.box(*(plan["area"][k] for k in ("west", "south", "east", "north")))
YEARS = [2008, 2009, 2010, *range(2014, 2026)]


def season(year):
    target = FOLDER / f"{year}.npz"
    if target.exists():
        return
    found = src.search(AREA, "landsat", dt.date(year - 1, 12, 1), dt.date(year, 2, 28), 20)
    found = [f for f in found if year > 2012 or f["platform"] == "landsat-5"][:3]  # Landsat 7 has stripes without data since 2003
    layers, grid = [], None
    for f in found:
        s = src.fetch(AREA, "landsat", f["item_id"])
        if grid and s.meta["grid"] != grid:
            continue
        grid = s.meta["grid"]
        layers.append(gr.index(s, "ndvi"))
    if layers:
        v, n = gr.composite(layers)
        np.savez_compressed(target, ndvi=v, count=n, meta=json.dumps({"year": year, "grid": grid, "scenes": [f["item_id"] for f in found]}))
    print(year, len(found), "scenes", flush=True)


def plots():
    """NDVI of 90 m plots, one column for each year, and their positions in metres."""
    data = {y: np.load(FOLDER / f"{y}.npz") for y in YEARS if (FOLDER / f"{y}.npz").exists()}
    grids = {y: json.loads(str(d["meta"]))["grid"] for y, d in data.items()}
    epsg = {g["epsg"] for g in grids.values()}
    if len(epsg) != 1:
        raise SystemExit(f"Seasons on different projections: {epsg}")
    x0, y0 = max(g["x0"] for g in grids.values()), min(g["y0"] for g in grids.values())
    w = int(min((g["x0"] - x0) / 30 + g["w"] for g in grids.values())) // 3 * 3
    h = int(min((y0 - g["y0"]) / 30 + g["h"] for g in grids.values())) // 3 * 3
    stack = []
    for y, d in data.items():
        g = grids[y]
        c, r = int(round((x0 - g["x0"]) / 30)), int(round((g["y0"] - y0) / 30))
        stack.append(gr.average(d["ndvi"][r:r + h, c:c + w], 3))
    v = np.stack(stack, -1)
    yy, xx = np.mgrid[:v.shape[0], :v.shape[1]]
    v, xy = v.reshape(-1, v.shape[-1]), np.stack([xx.ravel() * 90.0, yy.ravel() * 90.0], -1)
    return list(data), v, xy


def trials(job):
    layout, k, start, first, last, history, planted, seed = job
    years, v, xy = plots()
    col = {y: i for i, y in enumerate(years)}
    after = [y for y in range(first, last + 1) if y in col]
    ok = np.isfinite(v[:, [col[y] for y in {*history, *after}]]).all(1) & (v[:, col[start]] >= 0.5)
    v, xy = v[ok], xy[ok]
    rng = np.random.default_rng(seed)
    out, dropped = [], {}
    for _ in range(plan["trials"]):
        if layout == "clustered":
            centre = xy[rng.integers(len(xy))]
            d = np.hypot(*(xy - centre).T)
            inside, donors = np.flatnonzero(d <= 2000), np.flatnonzero((d >= 3000) & (d <= 10000))
        else:
            inside = donors = np.arange(len(xy))
        if len(inside) < 30:
            dropped["TOO_FEW_PLOTS"] = dropped.get("TOO_FEW_PLOTS", 0) + 1
            continue
        p = rng.choice(inside, 30, replace=False)
        donors = np.setdiff1d(donors, p)
        c = rng.choice(donors, min(1000, len(donors)), replace=False)
        m = gm.match(v[p][:, [col[y] for y in history]], v[c][:, [col[y] for y in history]], k)
        if m["status"] != "VALID":
            dropped[m["reasons"][0]] = dropped.get(m["reasons"][0], 0) + 1
            continue
        cols = [col[y] for y in after]
        mine = v[p][:, cols] + planted * (np.array(after) - first)
        b = gm.benchmark(after, mine, v[c][m["controls"]][:, :, cols], m["weights"])
        z = b["z"]
        out.append((abs(z) >= gm.Z_LIMIT, z, b["slope_project"] - b["slope_control"]))
    a = np.array(out, float)
    n, hits = len(a), int(a[:, 0].sum())
    p = hits / n
    half = 1.96 * np.sqrt(p * (1 - p) / n)
    return {"layout": layout, "neighbours": k, "start": start, "years": after, "planted_per_year": planted, "eligible_plots": int(ok.sum()), "balanced_trials": n, "not_balanced_or_too_small": dropped,
            "share_significant": round(p, 3), "share_low": round(max(0, p - half), 3), "share_high": round(min(1, p + half), 3),
            "slope_difference_mean": round(float(a[:, 2].mean()), 5), "slope_difference_sd": round(float(a[:, 2].std(ddof=1)), 5), "abs_z_median": round(float(np.median(np.abs(a[:, 1]))), 2)}


FOLDER = pathlib.Path(sys.argv[2])
if __name__ == "__main__":
    FOLDER.mkdir(parents=True, exist_ok=True)
    if sys.argv[1] == "fetch":
        with ThreadPoolExecutor(3) as pool:
            list(pool.map(season, YEARS))
    else:
        main = (2018, 2018, 2025, (2009, 2014, 2018))
        jobs = [(l, k, *main, 0.0, plan["seed"]) for l in ("clustered", "scattered") for k in plan["neighbours"]]
        jobs += [("scattered", 1, *main, 0.01, plan["seed"]), ("clustered", 1, 2014, 2014, 2018, (2008, 2010, 2014), 0.0, plan["seed"])]
        with ProcessPoolExecutor(4) as pool:
            rows = list(pool.map(trials, jobs))
        scenes = {y: json.loads(str(np.load(FOLDER / f"{y}.npz")["meta"]))["scenes"] for y in YEARS if (FOLDER / f"{y}.npz").exists()}
        PLAN.with_name("result.json").write_text(json.dumps({"method": gm.METHOD, "scenes": scenes, "trials": rows}, indent=1) + "\n")
        print(json.dumps(rows, indent=1))
