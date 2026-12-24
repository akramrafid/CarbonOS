"""
Negative control of the change map (plans: docs/carbonos-v4/p08/evidence/change/protocol.json, protocol2.json, protocol3.json and protocol4.json).

    python scripts/geo/change_control.py fetch FOLDER [2|3|4]    reads the image pairs (network)
    python scripts/geo/change_control.py test FOLDER [2|3|4]     compares them and writes the result beside the plan
"""
import datetime as dt
import json
import pathlib
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import shapely

ROOT = pathlib.Path(__file__).parents[2]
sys.path.insert(0, str(ROOT / "inference"))
from esg_rag import geo_raster as gr, geo_sources as src  # noqa: E402

NUMBER = sys.argv[3] if len(sys.argv) > 3 else ""
PLAN = ROOT / f"docs/carbonos-v4/p08/evidence/change/protocol{NUMBER}.json"
plan = json.loads(PLAN.read_text())
BARE = {"blue": 0.08, "green": 0.11, "red": 0.15, "nir": 0.22, "nir08": 0.22, "swir16": 0.32, "swir22": 0.26}


def pairs(area):
    """[[first, second, third or nothing]] of item ids, the latest winter first."""
    a = plan["areas"][area]
    out = []
    for year in range(2025, 2017, -1):
        found = sorted(src.search(shapely.box(a["west"], a["south"], a["east"], a["north"]), "sentinel-2", dt.date(year, 12, 1), dt.date(year + 1, 3, 31), 10), key=lambda f: f["datetime"])
        day = [dt.date.fromisoformat(f["datetime"][:10]) for f in found]
        hit = next(((i, j) for i in range(len(day)) for j in range(i + 1, len(day)) if 5 <= (day[j] - day[i]).days <= 15), None)
        if hit:
            out.append([found[i]["item_id"] for i in (*hit, hit[1] + 1) if i < len(found)])
        if len(out) == 6:
            break
    return out


def fetch(folder):
    folder.mkdir(parents=True, exist_ok=True)
    jobs = {}
    for area, a in plan["areas"].items():
        for p in pairs(area):
            jobs.setdefault(area, []).append(p)
    (folder / "pairs.json").write_text(json.dumps(jobs))
    def one(job):
        area, item = job
        a, target = plan["areas"][area], folder / f"{area}_{item}.npz"
        if not target.exists():
            try:
                target.write_bytes(gr.pack(src.fetch(shapely.box(a["west"], a["south"], a["east"], a["north"]), "sentinel-2", item)))
            except (src.SourceProblem, ValueError) as e:
                print(area, item, e, flush=True)
    with ThreadPoolExecutor(6) as pool:
        list(pool.map(one, sorted({(area, i) for area, ps in jobs.items() for p in ps for i in p})))


def compare(a, b, version):
    k = a.ratio
    masks = [gr.quality(s, haze=version != "geo-raster-1.0") for s in (a, b)]
    old = lambda s, m: np.where(np.isfinite(v := gr.index(s, "mndwi", m)), (v > 0).astype(np.float32), np.nan)
    wet = [gr.upscale((gr.water if version == "geo-raster-1.2" else old)(s, m), k) for s, m in zip((a, b), masks)]
    return gr.change(gr.index(a, "ndvi", masks[0]), gr.index(b, "ndvi", masks[1]), *wet)


def shares(classes):
    seen = classes != gr.UNKNOWN
    return {gr.CHANGE_NAMES[c]: round(100 * float((classes[seen] == c).mean()), 3) for c in (gr.LOSS, gr.GAIN, gr.TO_WATER, gr.TO_LAND)}


def plant(first, second, rng):
    """The later scene with squares of bare ground: (scene, [(row, column, pixels)])."""
    v = np.minimum(np.nan_to_num(gr.index(first, "ndvi")), np.nan_to_num(gr.index(second, "ndvi")))
    bands, places, taken = {n: b.copy() for n, b in second.bands.items()}, [], np.zeros(v.shape, bool)
    for size in (2, 3, 5, 10):
        left = 10
        for _ in range(4000):
            r, c = (int(rng.integers(4, n - 16)) for n in v.shape)
            around = (slice(r - 4, r + size + 4), slice(c - 4, c + size + 4))
            if left and v[r:r + size, c:c + size].min() >= 0.6 and not taken[around].any():
                taken[r:r + size, c:c + size] = True
                places.append((r, c, size))
                left -= 1
    for name, value in BARE.items():
        dn = round((value - second.meta["offset"]) / second.meta["scale"])
        if name in gr.FINE:
            bands[name][taken] = dn
        else:  # a 20 m pixel holds the part of it that was cleared
            part = gr.average(taken.astype(float), second.ratio)
            bands[name] = np.round(bands[name] * (1 - part) + dn * part).astype(bands[name].dtype)
    return gr.Scene(second.meta, bands), places


def test(folder):
    out = {v: run(folder, v) for v in (("geo-raster-1.1", "geo-raster-1.2") if NUMBER in ("3", "4") else ("geo-raster-1.0", "geo-raster-1.1"))}
    (PLAN.parent / f"result{NUMBER}.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps({m: {k: o[k] for k in ("areas", "planted_squares_simulated")} for m, o in out.items()}))


def run(folder, version):
    forests = plan.get("forest_areas", ["mangrove", "hill_forest"])
    rng = np.random.default_rng(plan["seed"])
    rows, found = [], {}
    for area, ps in json.loads((folder / "pairs.json").read_text()).items():
        for p in ps:
            files = [folder / f"{area}_{i}.npz" for i in p]
            if not all(f.exists() for f in files[:2]):
                continue
            s = [gr.unpack(f.read_bytes()) for f in files if f.exists()]
            if len({json.dumps(x.meta["grid"], sort_keys=True) for x in s[:2]}) > 1:
                rows.append({"area": area, "scenes": p, "refused": "GRIDS_DIFFER"})
                continue
            one = compare(s[0], s[1], version)
            row = {"area": area, "scenes": p, "days": (dt.date.fromisoformat(s[1].meta["datetime"][:10]) - dt.date.fromisoformat(s[0].meta["datetime"][:10])).days,
                   "comparable_pct": round(100 * float((one["classes"] != gr.UNKNOWN).mean()), 1), "threshold": round(one["threshold"], 3) if one["threshold"] else None, "warned": bool(one["threshold"] and one["threshold"] > gr.FLOOR),
                   "left_out_by_haze_test_pct": round(100 * float((gr.quality(s[0], 0) != gr.quality(s[0], 0, False)).mean()), 2), "marked_pct": shares(one["classes"])}
            row["marked_sum_pct"] = round(sum(row["marked_pct"].values()), 3)
            if len(s) > 2 and s[2].meta["grid"] == s[0].meta["grid"]:
                row["confirmed_sum_pct"] = round(sum(shares(gr.seen_twice(one["classes"], compare(s[0], s[2], version)["classes"])).values()), 3)
            if area in forests:
                changed, places = plant(s[0], s[1], rng)
                c = compare(s[0], changed, version)["classes"]
                for r, q, n in places:
                    found.setdefault(f"{n * 10} m", []).append(float((c[r:r + n, q:q + n] == gr.LOSS).mean()) >= 0.5)
            rows.append(row)
    ok = [r for r in rows if "refused" not in r and r["threshold"]]
    rows = json.loads(json.dumps(rows).replace("NaN", "null"))
    summary = {a: {"pairs": len(v), "marked_median_pct": round(float(np.median(v)), 3), "marked_highest_pct": max(v), "warned": sum(r["warned"] for r in ok if r["area"] == a), "highest_without_warning_pct": max([r["marked_sum_pct"] for r in ok if r["area"] == a and not r["warned"]], default=None),
                   "water_moved_highest_pct": max(round(r["marked_pct"]["TO_WATER"] + r["marked_pct"]["TO_LAND"], 3) for r in ok if r["area"] == a),
                   "confirmed_highest_pct": max([r["confirmed_sum_pct"] for r in ok if r["area"] == a and "confirmed_sum_pct" in r], default=None)}
               for a in plan["areas"] if (v := [r["marked_sum_pct"] for r in ok if r["area"] == a])}
    planted = {k: {"planted": len(v), "found": sum(v), "share": round(sum(v) / len(v), 3), "low": round(lo, 3), "high": round(hi, 3)} for k, v in found.items() for lo, hi in [interval(sum(v), len(v))]}
    return {"areas": summary, "planted_squares_simulated": planted, "pairs": rows}


def interval(hits, n):
    from esg_rag.geo_biomass import interval_share
    return interval_share(hits, n)


if __name__ == "__main__":
    {"fetch": fetch, "test": test}[sys.argv[1]](pathlib.Path(sys.argv[2]))
