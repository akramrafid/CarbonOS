"""P08: every kind of figure of the Earth Observatory against a second calculation that shares no code and no library with it
(tests/validation/geo_reference.py), on the genuine packaged scenes, and with inputs made to mislead."""
import json
import math
import random
import re
import sys
import unittest
from pathlib import Path

sys.path[:0] = [str(Path(__file__).parent), str(Path(__file__).parent / "validation")]
import geo_reference as ref  # noqa: E402
from test_esg_p08_geo import AREA, CLOUDY, FIRST, SECOND, THIRD, GeoCase  # noqa: E402

import numpy as np  # noqa: E402
import shapely  # noqa: E402
from esg_rag import geo_biomass as gb, geo_matching as gm, geo_raster as gr, geo_service as service, geo_shapes as gs  # noqa: E402

EVIDENCE = Path(__file__).parents[1] / "docs/carbonos-v4/p08/evidence"
SLANTED = [[[89.7812, 21.8431], [89.8011, 21.8455], [89.7944, 21.8532], [89.8172, 21.8611], [89.8041, 21.8763], [89.7853, 21.8702], [89.7812, 21.8431]],
           [[89.7951, 21.8611], [89.8001, 21.8622], [89.7982, 21.8653], [89.7951, 21.8611]]]


def file_of(item):
    p = service.package()
    return p["paths"][next(f["sha256"] for f in p["files"] if f["item_id"] == item)]


class Scene:
    """A packaged scene read by the reference."""
    def __init__(self, item, rings):
        self.meta, self.bands = ref.read_scene(file_of(item))
        g, self.k = self.meta["grid"], self.meta["grid"]["ratio"]
        projected = [[ref.utm(*p) for p in r] for r in rings]
        self.fine = ref.shares(projected, g["x0"], g["y0"], g["px"], g["h"], g["w"])
        self.coarse = ref.shares(projected, g["x0"], g["y0"], g["px"] * self.k, g["h"] // self.k, g["w"] // self.k)
        self.mask = ref.quality(self.meta, self.bands)
        self.ndvi = ref.difference_index(self.meta, self.bands, "nir", "red", self.mask, False)
        self.wet = ref.finer(ref.open_water(self.meta, self.bands, self.mask), self.k)


class OnRealScenes(GeoCase):
    def test_area_quality_index_and_change(self):
        for rings in (AREA["coordinates"], SLANTED):
            sid = self.site(geometry={"type": "Polygon", "coordinates": rings}, name=f"Block {len(rings)}")
            area = next(s for s in self.do("GET", "contrib-a", "/overview")["sites"] if s["site_id"] == sid)["content"]["area_ha"]
            self.assertAlmostEqual(area / ref.hectares(rings), 1, delta=1e-4)
            ids = {i: self.scene(sid, i) for i in (FIRST, SECOND, THIRD, CLOUDY)}
            own = {i: Scene(i, rings) for i in (FIRST, SECOND, THIRD, CLOUDY)}

            for s in self.do("GET", "contrib-a", f"/sites/{sid}/scenes"):
                item = next(i for i, x in ids.items() if x == s["id"])
                want = ref.by_class(own[item].mask, own[item].coarse, area)
                for name, ha in s["quality"]["hectares"].items():
                    self.assertAlmostEqual(ha, want.get(name, 0.0), delta=0.01, msg=(item, name))
                self.assertAlmostEqual(sum(s["quality"]["hectares"].values()), area, places=6)

            points = {p["scene_id"]: p for p in self.do("GET", "contrib-a", f"/sites/{sid}/series?index=ndvi")["points"]}
            for item, o in own.items():
                land = [[v if w is False else None for v, w in zip(a, b)] for a, b in zip(o.ndvi, o.wet)]
                mean, sd = ref.mean_of(land, o.fine)
                got = points[ids[item]]
                if item == CLOUDY and got["mean"] is None:
                    self.assertLess(got["valid_share"], 0.6)
                    continue
                self.assertAlmostEqual(got["mean"], mean, delta=2e-5)
                self.assertAlmostEqual(got["sd"], sd, delta=2e-5)

            pair = f"/sites/{sid}/change?index=ndvi&before_id={ids[FIRST]}&after_id={ids[SECOND]}"
            one, facts = ref.change(own[FIRST].ndvi, own[SECOND].ndvi, own[FIRST].wet, own[SECOND].wet)
            two, _ = ref.change(own[FIRST].ndvi, own[THIRD].ndvi, own[FIRST].wet, own[THIRD].wet)
            for path, classes in ((pair, one), (f"{pair}&confirm_id={ids[THIRD]}", ref.confirmed(one, two))):
                got, want = self.do("GET", "contrib-a", path), ref.by_class(classes, own[FIRST].fine, area)
                for name, ha in got["hectares"].items():
                    self.assertAlmostEqual(ha, want.get(name, 0.0), delta=0.06, msg=(path[-20:], name))  # at most six pixels on the limit
                self.assertAlmostEqual(sum(got["hectares"].values()), area, places=6)
                for k, v in facts.items():
                    self.assertAlmostEqual(got[k], v, delta=2e-5)

    def test_published_map_and_single_pixels(self):
        item = "ESA_WorldCover_10m_2021_v200_N21E087"
        meta, bands = ref.read_scene(file_of(item))
        g = meta["grid"]
        share = ref.shares(AREA["coordinates"], g["x0"], g["y0"], g["px"], g["h"], g["w"])
        names = {10: "TREES", 20: "SHRUBLAND", 30: "GRASSLAND", 40: "CROPLAND", 50: "BUILT", 60: "BARE", 80: "WATER", 90: "WETLAND", 95: "MANGROVES"}
        area = ref.hectares(AREA["coordinates"])
        want = ref.by_class([[names.get(v, v) for v in row] for row in bands["classes"]], share, area)
        scene = gr.unpack(file_of(item).read_bytes())
        got = service._quality(type("S", (), {"content": {"area_ha": area}}), shapely.geometry.shape(AREA), scene)["hectares"]
        for name, ha in got.items():
            self.assertAlmostEqual(ha, want.get(name, 0.0), delta=0.01, msg=name)
        self.assertGreater(got["MANGROVES"], 1000)
        sid, o = self.site(), Scene(SECOND, AREA["coordinates"])
        self.scene(sid, SECOND)
        grid = o.meta["grid"]
        for lon, lat in ((89.80, 21.86), (89.7851, 21.8702), (89.8133, 21.8455)):
            x, y = ref.utm(lon, lat)
            r, c = int((grid["y0"] - y) // grid["px"]), int((x - grid["x0"]) // grid["px"])
            got = self.do("GET", "contrib-a", f"/sites/{sid}/point?lon={lon}&lat={lat}")["items"][0]
            self.assertAlmostEqual(got["ndvi"], o.ndvi[r][c], places=5)
            self.assertEqual(got["quality"], o.mask[r // o.k][c // o.k])


class MadeToMislead(unittest.TestCase):
    """Small pictures whose answer is known without any calculation."""
    GRID = {"x0": 500000.0, "y0": 2400000.0, "px": 10, "ratio": 2, "h": 40, "w": 40, "epsg": 32645}

    def scene(self, scl=4, offset=0.0, **bands):
        full = lambda v, n: np.full((n, n), v, np.uint16)
        b = {**{k: full(bands.get(k, 1000), 40) for k in gr.FINE}, **{k: full(bands.get(k, 1000), 20) for k in gr.COARSE}, "scl": np.full((20, 20), scl, np.uint8)}
        return gr.Scene({"sensor": "sentinel-2", "scale": 1e-4, "offset": offset, "nodata": 0, "grid": self.GRID}, b)

    def test_index_formulas_by_hand(self):
        s = self.scene(nir=3000, red=1000, green=2000, nir08=3000, swir16=1000, swir22=500)
        for name, want in {"ndvi": 0.5, "evi2": 2.5 * 0.2 / (0.3 + 0.24 + 1), "ndwi": -0.2, "mndwi": 1 / 3, "ndmi": 0.5, "nbr": 2.5 / 3.5}.items():
            self.assertAlmostEqual(float(gr.index(s, name)[5, 5]), want, places=6, msg=name)
        shifted = gr.index(self.scene(nir=4000, red=2000, offset=-0.1), "ndvi")[5, 5]
        self.assertAlmostEqual(float(shifted), 0.5, places=6)  # an offset left in would give 0.33

    def test_missing_is_never_zero_and_a_gap_makes_the_area_smaller_not_greener(self):
        s = self.scene(nir=3000, red=1000)
        s.bands["red"][:, :20] = 0
        v = gr.index(s, "ndvi")
        self.assertTrue(np.isnan(v[:, :20]).all())
        got = gr.summary(v, np.ones((40, 40)), self.GRID, 16.0)
        self.assertEqual((round(got["mean"], 6), got["valid_share"], got["observed_ha"]), (0.5, 0.5, 8.0))
        self.assertIsNone(gr.summary(gr.index(self.scene(scl=9), "ndvi"), np.ones((40, 40)), self.GRID, 16.0)["mean"])
        s = self.scene(nir=3000, red=1000, green=2000, swir16=1000)
        s.bands["green"][0, 0] = 0
        self.assertTrue(np.isnan(gr.index(s, "mndwi")[0, 0]))  # three of four pixels are not enough for a coarse one

    def test_haze_over_everything_is_no_change_and_a_clearing_is(self):
        rng = np.random.default_rng(8)
        before = np.float32(0.8 + rng.normal(0, 0.01, (40, 40)))
        after = before - 0.3
        self.assertEqual(int((gr.change(before, after)["classes"] != gr.STEADY).sum()), 0)
        after[10:20, 10:20] -= 0.4
        after[30, 30] -= 0.4  # one pixel alone is left out
        c = gr.change(before, after)["classes"]
        self.assertEqual((int((c == gr.LOSS).sum()), int(c[30, 30])), (100, gr.STEADY))
        mine, _ = ref.change(before.tolist(), after.tolist(), [[False] * 40] * 40, [[False] * 40] * 40)
        self.assertEqual(sum(row.count("LOSS") for row in mine), 100)

    def test_forest_under_thin_haze_is_neither_water_nor_clear(self):
        haze = dict(blue=780, green=930, red=690, nir=2560, nir08=2680, swir16=880, swir22=400)  # as read on 2025-12-01 in the western Sundarbans
        self.assertGreater(float(gr.index(self.scene(**haze), "mndwi")[0, 0]), 0)
        self.assertEqual(float(gr.water(self.scene(**haze))[0, 0]), 0)
        self.assertEqual(float(gr.water(self.scene(blue=900, green=1100, red=1000, nir=700, nir08=700, swir16=300, swir22=200))[0, 0]), 1)
        self.assertEqual(float(gr.water(self.scene(blue=1500, green=2000, red=2400, nir=3000, nir08=3000, swir16=3500, swir22=3000))[0, 0]), 0)  # sand
        cloud = dict(blue=2480, green=2430, red=2240, nir=3670, nir08=3660, swir16=2210, swir22=1320)  # marked as bare ground by the product
        self.assertTrue((gr.quality(self.scene(scl=5, **cloud)) == gr.CLOUD).all())

    def test_every_class_of_the_product(self):
        want = {0: "NO_DATA", 1: "NO_DATA", 2: "VALID", 3: "SHADOW", 4: "VALID", 5: "VALID", 6: "WATER", 7: "VALID", 8: "CLOUD", 9: "CLOUD", 10: "CLOUD", 11: "SNOW", 12: "NO_DATA"}
        for number, name in want.items():
            self.assertEqual(gr.MASK_NAMES[gr.quality(self.scene(scl=number))[0, 0]], name, number)

    def test_overlap_of_two_parcels(self):
        square = lambda w, e: [[[w, 22.0], [e, 22.0], [e, 22.01], [w, 22.01], [w, 22.0]]]
        a, b = (shapely.geometry.Polygon(square(*x)[0]) for x in ((90.0, 90.01), (90.0075, 90.0175)))
        self.assertAlmostEqual(gs.overlap_ha(a, b) / ref.hectares(square(90.0075, 90.01)), 1, delta=1e-4)
        self.assertEqual(gs.conflicts(a, {"b": b})[0]["kind"], "OVERLAP")
        self.assertEqual(gs.conflicts(a, {"b": shapely.geometry.Polygon(square(90.01, 90.02)[0])}), [])  # a shared edge is no overlap

    def test_projection(self):
        rng = random.Random(8)
        for _ in range(200):
            lon, lat = rng.uniform(88.0, 92.7), rng.uniform(20.6, 26.6)
            p = gs.project(shapely.geometry.Point(lon, lat), 32600 + int((lon + 180) // 6) + 1)
            x, y = ref.utm(lon, lat)
            self.assertLess(math.hypot(p.x - x, p.y - y), 0.001)


class TreesAndCarbon(unittest.TestCase):
    def test_plot_with_a_small_circle_inside_a_large_one(self):
        trees = [{"species": "SUNDRI", "dbh_cm": d, "height_m": h, "wood_density": w} for d, h, w in ((4.0, 5.0, 0.9), (12.5, 10.0, 0.85), (31.0, 15.5, 0.9))]
        design = [{"min_dbh": 2.1, "max_dbh": 10, "area_ha": 0.0025}, {"min_dbh": 10, "max_dbh": None, "area_ha": 0.05}]
        for q in ("mahmood-2019-dhw", "mahmood-2019-dh", "mahmood-2019-d", "chave-2014-dhw"):
            want = sum(ref.tree_kg(q, t["dbh_cm"], t["height_m"], t["wood_density"]) / 1000 / (0.0025 if t["dbh_cm"] < 10 else 0.05) for t in trees)
            self.assertAlmostEqual(gb.plot(trees, design, q)["agb_t_per_ha"], want, places=6, msg=q)
        self.assertEqual(gb.plot([{**trees[0], "wood_density": 900}], design, "mahmood-2019-dhw")["status"], "NOT_ESTIMABLE")  # kg/m3 instead of g/cm3

    def test_mean_interval_carbon_and_co2(self):
        values = [101.2, 88.4, 140.9, 122.0, 97.3, 110.8, 131.5]
        got = gb.stratum(values)
        mean = sum(values) / 7
        sd = math.sqrt(sum((v - mean) ** 2 for v in values) / 6)
        self.assertAlmostEqual(got["mean"], mean, places=9)
        self.assertAlmostEqual(got["half_width"], ref.t_two_sided(6, 0.95) * sd / math.sqrt(7), places=5)
        c = gb.carbon({"aboveground_tree": {"dry_matter_t": 200.0, "carbon_fraction": 0.45, "source": "Test"}, "soil": {"carbon_t": 30.0, "source": "Test"}})
        self.assertAlmostEqual(c["carbon_t"], 120.0)
        self.assertAlmostEqual(c["co2e_t"], 440.0)
        self.assertEqual(c["not_estimated"], ["belowground_tree", "deadwood", "litter"])
        self.assertEqual(gb.carbon({"aboveground_tree": {"dry_matter_t": 200.0, "source": "Test"}})["reasons"], ["CARBON_FRACTION_MISSING"])

    def test_change_with_errors_that_move_together(self):
        at = lambda day, mean: {"date": day, "mean": mean, "standard_error": 10.0, "method": "m", "boundary": "b", "unit": "t/ha"}
        rng = random.Random(8)
        for rho in (0.0, 0.8, -0.5):
            got = gb.stock_change(at("2020-01-01", 100.0), at("2025-01-01", 115.0), rho)
            drawn = []
            for _ in range(60_000):  # two errors with this correlation, drawn many times
                a, b = rng.gauss(0, 10), rng.gauss(0, 10)
                drawn.append(rho * a + math.sqrt(1 - rho * rho) * b - a)
            self.assertAlmostEqual(got["standard_error"] / math.sqrt(sum(d * d for d in drawn) / len(drawn)), 1, delta=0.02)
        self.assertFalse(gb.stock_change(at("2020-01-01", 100.0), at("2025-01-01", 115.0))["correlation_known"])
        self.assertTrue(gb.stock_change(at("2020-01-01", 100.0), at("2025-01-01", 115.0), 0.8)["different_from_zero"])
        self.assertFalse(gb.stock_change(at("2020-01-01", 100.0), at("2025-01-01", 115.0), 0.0)["different_from_zero"])


class MatchedPlots(unittest.TestCase):
    def test_match_weights_balance_and_slopes(self):
        rng = random.Random(47)
        row = lambda base: [base + rng.gauss(0, 0.02) for _ in range(3)]
        project, donors = [row(rng.uniform(0.5, 0.7)) for _ in range(30)], [row(rng.uniform(0.45, 0.75)) for _ in range(75)]
        got = gm.match(project, donors, 2)
        self.assertEqual(got["status"], "VALID")
        cost = ref.distances(project, donors)
        picked = got["controls"].tolist()
        self.assertEqual(len({j for r in picked for j in r}), 60)
        self.assertAlmostEqual(sum(cost[i][j] for i, r in enumerate(picked) for j in r), ref.cheapest([r for r in cost for _ in range(2)]), places=7)
        weights = [[(1 / cost[i][j]) / sum(1 / cost[i][q] for q in r) for j in r] for i, r in enumerate(picked)]
        for mine, theirs in zip(weights, got["weights"].tolist()):
            for a, b in zip(mine, theirs):
                self.assertAlmostEqual(a, b, places=7)
        for d in range(3):  # equation A2
            p, c = [r[d] for r in project], [(donors[j][d], w / 30) for r, ws in zip(picked, weights) for j, w in zip(r, ws)]
            mp, mc = sum(p) / 30, sum(v * w for v, w in c)
            vp, vc = sum((v - mp) ** 2 for v in p) / 29, sum(w * (v - mc) ** 2 for v, w in c) / (1 - sum(w * w for _, w in c))
            self.assertAlmostEqual(got["sdm"][d], abs(mp - mc) / math.sqrt((vp + vc) / 2), places=6)
        years = [2016, 2018, 2021, 2025]
        after_p = [[0.6 + 0.012 * (y - 2016) + rng.gauss(0, 0.01) for y in years] for _ in range(30)]
        after_c = [[[0.6 + 0.004 * (y - 2016) + rng.gauss(0, 0.01) for y in years] for _ in range(2)] for _ in range(30)]
        b = gm.benchmark(years, after_p, after_c, got["weights"])
        bp, sp = ref.line(years, after_p, [1 / 30] * 30)
        bc, sc = ref.line(years, [r for k in after_c for r in k], [w / 30 for r in weights for w in r])
        for key, want in (("slope_project", bp), ("slope_control", bc), ("se_project", sp), ("se_control", sc), ("z", (bp - bc) / math.hypot(sp, sc)), ("benchmark", bc / bp)):
            self.assertAlmostEqual(b[key] / want, 1, places=6, msg=key)

    def test_plots_that_do_not_fit_are_refused(self):
        rng = random.Random(1)
        project, donors = [[0.8 + rng.gauss(0, 0.01) for _ in range(3)] for _ in range(30)], [[0.4 + rng.gauss(0, 0.01) for _ in range(3)] for _ in range(60)]
        self.assertEqual(gm.match(project, donors, 1)["reasons"], ["MATCH_NOT_BALANCED"])


class LandCoverEvidence(unittest.TestCase):
    def test_no_training_tile_lies_in_the_held_out_region(self):
        read = lambda name: json.loads((EVIDENCE / "landcover" / name).read_text())
        place = lambda tile: tuple(float(v.replace("p", ".").replace("m", "-")) for v in re.match(r"dw_(-?[\dmp]+)_(-?[\dmp]+)-", tile).groups())
        inside = lambda lon, lat: 84 <= lon <= 96 and 20 <= lat <= 28
        used = [t for t in read("tiles.json") if t["state"] == "ok"]
        held = [t["tile"] for t in used if inside(*place(t["tile"]))]
        result = read("result.json")
        self.assertEqual(sorted(held), sorted(t["name"] for t in result["tiles"]))
        choice = read("choice.json")
        self.assertLessEqual(choice["tiles"], len(used) - len(held))
        blocks = {(math.floor(lon / 10), math.floor(lat / 10)) for lon, lat in (place(t["tile"]) for t in used if t["tile"] not in held)}
        self.assertGreaterEqual(len(blocks), choice["blocks"])

    def test_accuracy_follows_from_the_table_of_counts(self):
        m = json.loads((EVIDENCE / "landcover" / "choice.json").read_text())["models"]["fixed_rules"]
        table = m["confusion"]
        k = len(table)
        self.assertAlmostEqual(sum(table[i][i] for i in range(k)) / sum(map(sum, table)), m["overall"], places=3)
        f1 = []
        for i in range(k):
            hit, column = table[i][i], sum(r[i] for r in table)
            f1.append(2 * hit / (sum(table[i]) + column))
        self.assertAlmostEqual(sum(f1) / k, m["macro_f1"], places=2)


if __name__ == "__main__":
    unittest.main()
