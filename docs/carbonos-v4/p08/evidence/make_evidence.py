"""Writes the source manifest, the figures and exports of the demonstration site, and the plots, from the code and from the stored test results.

    .venv/bin/python docs/carbonos-v4/p08/evidence/make_evidence.py     (from the root of the repository, some seconds, no network)
"""
import json
import sys
import unittest
from html import escape
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path[:0] = [str(ROOT / "tests")]
from test_esg_demo_fixture import API, TestDemoFixture as Fixture  # noqa: E402  (configures the environment)
from esg_rag import geo_raster, geo_service, geo_sources  # noqa: E402

GEO = f"{API}/geo"
read = lambda name: json.loads((HERE / name).read_text(encoding="utf-8"))


def write(name, content):
    (HERE / name).parent.mkdir(exist_ok=True)
    (HERE / name).write_text(content if isinstance(content, str) else json.dumps(content, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


class Demonstration(Fixture):
    def runTest(self):
        who = self.as_("contributor")

        def ask(method, path, body=None, status=200):
            res = self.client.request(method, GEO + path, headers=who, json=body)
            self.assertEqual(res.status_code, status, res.text[:300])
            return res
        site = ask("GET", "/overview").json()["sites"][0]
        at = f"/sites/{site['site_id']}"
        day = {s["observed_on"]: s["id"] for s in ask("GET", at + "/scenes").json()}
        pair = lambda a, b, c=None, index="ndvi": ask("GET", f"{at}/change?before_id={day[a]}&after_id={day[b]}&index={index}" + (f"&confirm_id={day[c]}" if c else "")).json()
        write("demo/figures.json", {
            "note": "Genuine public images of a public coast; the place is an example and nobody takes part. A changed pixel is changed light, not a cause and not carbon.",
            "method": geo_raster.METHOD, "site": {k: site[k] for k in ("name", "area_ha") if k in site},
            "change": {"sentinel2_2018_2026": pair("2018-02-21", "2026-02-09"), "sentinel2_2018_2026_seen_again_2024": pair("2018-02-21", "2026-02-09", "2024-02-10"), "sentinel2_2018_2026_nbr": pair("2018-02-21", "2026-02-09", index="nbr"),
                       "landsat_2001_2016": pair("2001-01-21", "2016-01-15"), "sentinel2_to_a_cloudy_day": pair("2018-02-21", "2024-07-14")},
            "series_ndvi": ask("GET", at + "/series").json(), "assessment": ask("GET", at + "/assessment").json(), "gate": ask("GET", at + "/gate").json()})
        ask("POST", at + "/change", {"before_id": day["2018-02-21"], "after_id": day["2026-02-09"], "confirm_id": day["2024-02-10"]}, 201)
        report = ask("POST", at + "/reports", {}, 201).json()["id"]
        for form in ("json", "csv"):
            write(f"demo/monitoring-summary.{form}", ask("GET", f"/records/{report}/export?format={form}").text)
        write("demo/check-of-the-summary.json", ask("GET", f"/records/{report}/check").json())


def manifest():
    package, methods = geo_service.package(), geo_service.methods()
    describe = lambda s: {k: s[k] for k in ("name", "provider", "catalogue", "catalogue_operator", "archive", "licence", "licence_url", "attribution", "doi") if k in s}
    write("source-manifest.json", {
        "checked_on": methods["checked_on"],
        "archives": {**{k: describe(v) for k, v in geo_sources.SOURCES.items()}, "worldcover": describe(geo_sources.WORLDCOVER)},
        "stored_scenes": {"notice": package["notice"], "folder": "inference/esg_rag/geo_demo", "files": package["files"]},
        "test_data_not_in_the_repository": {
            "land_cover_labels": {**read("landcover/protocol.json")["labels"], "tiles_read": len(read("landcover/tiles.json")), "list_of_tiles_and_scenes": "landcover/tiles.json"},
            "weighed_trees_and_inventory": {"doi": read("biomass/allometry.json")["data"], "licence": read("biomass/allometry.json")["licence"], "sha256": read("biomass/allometry.json")["files_sha256"]},
            "pairs_of_the_change_test": {"source": "sentinel-2", "scene_numbers": "change/result.json, result2.json, result3.json, result4.json"}, "scenes_of_the_matching_test": {"source": "landsat", "scene_numbers": read("matching/result.json")["scenes"]}},
        "not_used": {"GEDI L4A": "Needs an Earthdata account", "Sentinel-1": "Not read in this phase", "Copernicus DEM": "Reachable, not read in this phase", "Dynamic World": "Not compared: the labels were made to test it"},
        "methodologies": methods["methodologies"], "note": "sha256 of a methodology is that of the file that was read. Its text is not in the repository."})


# --- plots: one form, a value with its interval. White ground, so they read the same in light and dark.
INK, SOFT, RULE, BLUE = "#191919", "#5c5c5c", "#d9d9d9", "#257de0"


def plot(name, title, note, rows, ticks, reference=None, unit=""):
    """rows: [(label, value, low, high, text)]; low and high may be missing. ticks: values on the axis; reference: (value, words)."""
    left, right, top, step = 268, 610, 74, 34
    low, high = ticks[0], ticks[-1]
    x = lambda v: left + (v - low) / (high - low) * (right - left)
    bottom = top + step * len(rows)
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 760 {bottom + 62}" role="img" aria-label="{escape(title)}" font-family="system-ui, sans-serif">',
           f'<rect width="760" height="{bottom + 62}" fill="#ffffff"/>', f'<text x="20" y="28" font-size="16" font-weight="600" fill="{INK}">{escape(title)}</text>', f'<text x="20" y="48" font-size="12" fill="{SOFT}">{escape(note)}</text>']
    for t in ticks:
        out += [f'<line x1="{x(t):.1f}" x2="{x(t):.1f}" y1="{top - 8}" y2="{bottom}" stroke="{RULE}"/>', f'<text x="{x(t):.1f}" y="{bottom + 18}" font-size="12" fill="{SOFT}" text-anchor="middle">{t:g}{unit}</text>']
    if reference:
        out += [f'<line x1="{x(reference[0]):.1f}" x2="{x(reference[0]):.1f}" y1="{top - 8}" y2="{bottom}" stroke="{INK}" stroke-dasharray="4 3"/>', f'<text x="{x(reference[0]):.1f}" y="{bottom + 38}" font-size="12" fill="{INK}" text-anchor="middle">{escape(reference[1])}</text>']
    for i, (label, value, lo, hi, text) in enumerate(rows):
        y = top + step * i + step / 2
        out.append(f'<text x="{left - 14}" y="{y + 4}" font-size="13" fill="{INK}" text-anchor="end">{escape(label)}</text>')
        if lo is not None:
            out.append(f'<line x1="{x(max(lo, low)):.1f}" x2="{x(min(hi, high)):.1f}" y1="{y}" y2="{y}" stroke="{BLUE}" stroke-width="2"/>')
        out += [f'<circle cx="{x(value):.1f}" cy="{y}" r="5" fill="{BLUE}" stroke="#ffffff" stroke-width="2"/>', f'<text x="{right + 14}" y="{y + 4}" font-size="12" fill="{INK}">{escape(text)}</text>']
    write(f"plots/{name}.svg", "\n".join([*out, "</svg>", ""]))


def plots():
    result, choice = read("landcover/result.json"), read("landcover/choice.json")
    share = lambda label, r: (label, 100 * r["overall"], 100 * r["overall_low"], 100 * r["overall_high"], f"{100 * r['overall']:.1f} % ({100 * r['overall_low']:.0f} to {100 * r['overall_high']:.0f})")
    plot("land-cover", "Land cover: agreement with expert labels in a region not seen before", "8 tiles, 84 to 96 E, 20 to 28 N, one of them in Bangladesh. Line: 95 % interval from whole tiles.",
         [share("ESA WorldCover 2021", result["worldcover_2021"]), share("Fixed rules", result["fixed_rules"]), share("Own model (rejected)", result["random_forest"])], [0, 20, 40, 60, 80, 100], unit=" %")
    plot("land-cover-training", "Land cover: agreement in training, whole blocks of 10 degrees kept apart", "188 tiles in 76 blocks outside the test region.",
         [share(n, choice["models"][k]) for n, k in (("Random forest", "random_forest"), ("Gradient boosting", "gradient_boosting"), ("Fixed rules", "fixed_rules"))], [0, 20, 40, 60, 80, 100], unit=" %")
    layout = {"clustered": "Together", "scattered": "Scattered"}
    trials = [t for t in read("matching/result.json")["trials"] if not t["planted_per_year"]]
    plot("matching", "Matched plots: how often a difference is found where there is no project", "Hill forest in Bangladesh, 300 trials each, Landsat 2008 to 2025. Line: 95 % interval.",
         [(f"{layout[t['layout']]}, {t['neighbours']} neighbour{'s' if t['neighbours'] > 1 else ''}, from {t['start']}", 100 * t["share_significant"], 100 * t["share_low"], 100 * t["share_high"], f"{100 * t['share_significant']:.1f} %") for t in trials], [0, 2, 4, 6, 8, 10], (5, "5 % expected by chance"), " %")
    trees = read("biomass/allometry.json")["equations"]
    names = {"mahmood-2019-dhw": "Mahmood 2019, d h w", "mahmood-2019-dh": "Mahmood 2019, d h", "mahmood-2019-d": "Mahmood 2019, d", "chave-2014-dhw": "Chave 2014", "komiyama-2005-dw": "Komiyama 2005 (not offered)"}
    kept = {k: v["kept_aside"] for k, v in trees.items()}
    plot("tree-equations", "Tree equations against 77 weighed Sundarbans trees", "Total estimated mass against total weighed mass. The trees were not used to make Mahmood 2019. Line: 95 % interval.",
         [(names[k], v["bias_pct"], v["bias_pct_low"], v["bias_pct_high"], f"{v['bias_pct']:+.1f} % ({v['bias_pct_low']:+.0f} to {v['bias_pct_high']:+.0f})") for k, v in kept.items()], [-20, 0, 20, 40, 60, 80], (0, "as weighed"), " %")
    places = {"hill_forest_south": "Hill forest", "rain_forest": "Rain forest", "mangrove_a": "Mangrove A", "mangrove_b": "Mangrove B", "island_shore": "Island shore (water moves)"}
    areas = {**read("change/result3.json")["geo-raster-1.2"]["areas"], **read("change/result4.json")["geo-raster-1.2"]["areas"]}
    plot("change-negative-control", "Change map: land marked as changed between two images 5 to 15 days apart", "Dot: median pair. Line: up to the highest pair. Method geo-raster-1.2; the software warns at the pairs that are counted as warned.",
         [(places[k], areas[k]["marked_median_pct"], areas[k]["marked_median_pct"], areas[k]["marked_highest_pct"], f"{areas[k]['marked_highest_pct']:.1f} %, {areas[k]['warned']} of {areas[k]['pairs']} warned") for k in places], [0, 2, 4, 6, 8, 10], unit=" %")


if __name__ == "__main__":
    manifest()
    plots()
    result = unittest.TextTestRunner(verbosity=0).run(Demonstration())
    sys.exit(not result.wasSuccessful())
