"""P08 arithmetic: parcels, pixels, masks, change, trees, biomass and matching. Known answers and planted faults, no network."""
import datetime as dt
import io
import json
import math
import sys
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

import numpy as np
import shapely

sys.path.insert(0, str(Path(__file__).parents[1] / "inference"))
from esg_rag import geo_biomass as gb, geo_matching as gm, geo_raster as gr, geo_shapes as gs, geo_sources as src  # noqa: E402


def square(lon=89.80, lat=21.85, d=0.01):
    return {"type": "Polygon", "coordinates": [[[lon, lat], [lon + d, lat], [lon + d, lat + d], [lon, lat + d], [lon, lat]]]}


def scene(value=2000, h=40, w=40, sensor="sentinel-2", offset=0.0, **bands):
    ratio = 2 if sensor == "sentinel-2" else 1
    fine, coarse = np.full((h, w), value, np.uint16), np.full((h // ratio, w // ratio), value, np.uint16)
    b = {k: fine.copy() for k in gr.FINE} | {k: coarse.copy() for k in gr.COARSE}
    b |= {"scl": np.full(coarse.shape, 4, np.uint8)} if ratio == 2 else {"qa": np.zeros(coarse.shape, np.uint16)}
    b |= bands
    s = gr.Scene({"sensor": sensor, "grid": {"epsg": 32645, "px": 10 if ratio == 2 else 30, "ratio": ratio, "x0": 700000.0, "y0": 2400000.0, "w": w, "h": h}, "scale": 0.0001, "offset": offset, "nodata": 0}, b)
    s.meta["sha256"] = gr.digest(s)
    return s


class Parcels(unittest.TestCase):
    def code(self, geometry, crs=None):
        with self.assertRaises(gs.GeoProblem) as e:
            gs.read(geometry, crs)
        self.assertNotRegex(str(e.exception), r"\d{2}\.\d{2,}")  # no coordinate in a message
        return e.exception.code

    def test_area_of_a_known_cell(self):
        # One degree cell from the equator: 110.574 km by 111.320 km at the equator; the ellipsoid gives 12,308.8 km2
        cell = shapely.box(0, 0, 1, 1)
        self.assertAlmostEqual(gs.area_ha(cell) / 100, 12308.78, delta=0.05)

    def test_wrong_boundaries_are_refused(self):
        bow = {"type": "Polygon", "coordinates": [[[89.8, 21.8], [89.9, 21.9], [89.9, 21.8], [89.8, 21.9], [89.8, 21.8]]]}
        swapped = {"type": "Polygon", "coordinates": [[[y, x] for x, y in square()["coordinates"][0]]]}
        self.assertEqual(self.code(bow), "BOUNDARY_CROSSES_ITSELF")
        self.assertEqual(self.code(swapped), "COORDINATES_SWAPPED")
        self.assertEqual(self.code(square(d=0.00001)), "PARCEL_TOO_SMALL")
        self.assertEqual(self.code(square(d=0.9)), "PARCEL_TOO_LARGE")
        self.assertEqual(self.code({"type": "Point", "coordinates": [89, 21]}), "NOT_A_POLYGON")
        self.assertEqual(self.code("x"), "GEOMETRY_NOT_READABLE")

    def test_overlap_is_found(self):
        a, b, c = gs.read(square()), gs.read(square(lon=89.805)), gs.read(square(lon=89.9))
        half = gs.area_ha(a) / 2
        self.assertAlmostEqual(gs.overlap_ha(a, b), half, delta=half * 0.001)
        self.assertEqual(gs.overlap_ha(a, c), 0)
        self.assertEqual(gs.fingerprint(a), gs.fingerprint(gs.read(square())))


class Pixels(unittest.TestCase):
    def test_offset_is_taken_off_once(self):
        def item(baseline, applied):
            return {"properties": {"s2:processing_baseline": baseline, **({} if applied is None else {"earthsearch:boa_offset_applied": applied})}}
        self.assertEqual(src.offset_of(item("02.11", False)), (0.0001, 0.0))
        self.assertEqual(src.offset_of(item("05.11", True)), (0.0001, 0.0))
        self.assertEqual(src.offset_of(item("05.11", False)), (0.0001, -0.1))
        for bad in (item("05.11", None), item("", True)):
            with self.assertRaises(src.SourceProblem):
                src.offset_of(bad)

    def test_index_and_missing_pixels(self):
        s = scene()
        s.bands["blue"][:] = 500  # as bright in blue as in red would be haze
        s.bands["nir"][:] = 6000
        s.bands["nir"][0, 0] = 0
        s.bands["scl"][5, 5] = 9
        v = gr.index(s, "ndvi")
        self.assertAlmostEqual(float(v[30, 30]), 0.5, places=6)
        self.assertTrue(np.isnan(v[0, 0]))
        self.assertTrue(np.isnan(v[6:16, 6:16]).all())           # cloud pixel and two 20 m pixels around it
        self.assertEqual(int(np.isnan(v).sum()), 1 + 100)
        self.assertEqual(gr.index(s, "nbr").shape, (20, 20))      # a 20 m band stays at 20 m

    def test_landsat_quality_bits(self):
        s = scene(sensor="landsat")
        q = s.bands["qa"]
        q[0, 0], q[0, 20], q[20, 0], q[39, 39], q[30, 30] = 1 << 3, 1 << 4, 1 << 5, 1, 1 << 7
        m = gr.quality(s, 0)
        self.assertEqual([m[0, 0], m[0, 20], m[20, 0], m[39, 39], m[30, 30], m[10, 10]], [gr.CLOUD, gr.SHADOW, gr.SNOW, gr.NO_DATA, gr.WATER, gr.VALID])

    def test_shares_are_exact_and_hectares_add_up(self):
        s = scene()
        g = s.meta["grid"]
        # 100 x 100 m square moved by 3 m and 7 m against the pixels
        p = shapely.box(700053, 2399807, 700153, 2399907)
        f, c = gr.shares(p, g), gr.shares(p, g, coarse=True)
        self.assertAlmostEqual(f.sum() * 100, 10000, places=6)
        self.assertAlmostEqual(c.sum() * 400, 10000, places=6)
        ha = gr.class_hectares(gr.quality(s), c, 1.0, gr.MASK_NAMES)
        self.assertAlmostEqual(sum(ha.values()), 1.0)
        v = np.full(f.shape, np.nan)
        self.assertIsNone(gr.summary(v, f, g, 1.0)["mean"])       # nothing seen is not zero
        self.assertEqual(gr.summary(v, f, g, 1.0)["observed_ha"], 0)

    def test_stored_scene_cannot_be_changed(self):
        s = scene()
        raw = gr.pack(s)
        self.assertEqual(gr.digest(gr.unpack(raw)), s.meta["sha256"])
        s.bands["red"][3, 3] += 1
        with self.assertRaises(ValueError):
            gr.unpack(gr.pack(s))
        with self.assertRaises(ValueError):
            gr.unpack(raw[:-200])

    def test_change_needs_more_than_a_common_shift(self):
        rng = np.random.default_rng(1)
        a = 0.7 + rng.normal(0, 0.02, (80, 80))
        b = a - 0.10 + rng.normal(0, 0.02, a.shape)               # the whole scene is darker
        self.assertFalse((gr.change(a, b)["classes"] == gr.LOSS).any())
        b[20:30, 20:30] -= 0.4
        b[60, 60] -= 0.4                                           # one pixel is no patch
        b[0, :] = np.nan
        out = gr.change(a, b)["classes"]
        self.assertEqual(int((out == gr.LOSS).sum()), 100)
        self.assertTrue((out[0] == gr.UNKNOWN).all())
        again = gr.seen_twice(out, np.where(np.arange(80) < 25, out, gr.STEADY))
        self.assertEqual(int((again == gr.LOSS).sum()), 50)


class Archives(unittest.TestCase):
    def fail(self, error, tries):
        waits = []
        with mock.patch.object(src, "_open", side_effect=error) as opened, mock.patch.dict("os.environ", {"ESG_GEO_LIVE": "true"}):
            with self.assertRaises(src.SourceProblem) as e:
                src.ask("https://earth-search.aws.element84.com/v1/search", {}, wait=waits.append)
        self.assertEqual(opened.call_count, tries)
        return e.exception.code, waits

    def test_failures_have_a_name_and_a_limit(self):
        http = lambda code, headers=None: urllib.error.HTTPError("https://x", code, "", headers or {}, io.BytesIO())
        self.assertEqual(self.fail(http(429, {"Retry-After": "7"}), 3), ("SOURCE_BUSY", [7.0, 7.0]))
        self.assertEqual(self.fail(http(503), 3)[0], "SOURCE_UNAVAILABLE")
        self.assertEqual(self.fail(http(403), 1)[0], "SOURCE_REFUSED")
        self.assertEqual(self.fail(TimeoutError(), 3)[0], "SOURCE_UNREACHABLE")

    def test_only_listed_servers(self):
        for url in ("http://earth-search.aws.element84.com/v1", "https://169.254.169.254/latest", "https://earth-search.aws.element84.com.evil.test/", "file:///etc/passwd"):
            with self.assertRaises(src.SourceProblem) as e:
                src._allowed(url)
            self.assertEqual(e.exception.code, "SOURCE_NOT_ALLOWED")

    def test_switched_off_means_off(self):
        with mock.patch.dict("os.environ", {"ESG_GEO_LIVE": "false"}), mock.patch.object(src, "_open") as opened:
            with self.assertRaises(src.SourceProblem) as e:
                src.ask("https://earth-search.aws.element84.com/v1")
        self.assertEqual((e.exception.code, opened.called), ("LIVE_SOURCES_OFF", False))

    def test_the_catalogue_does_not_learn_the_parcel(self):
        box = src._outer_box((89.8123, 21.8511, 89.8199, 21.8602))
        self.assertEqual(box, [89.8, 21.85, 89.85, 21.9])


class Biomass(unittest.TestCase):
    DESIGN = [{"min_dbh": 2.5, "max_dbh": 14.5, "area_ha": math.pi * 25 / 1e4}, {"min_dbh": 14.5, "area_ha": math.pi * 11.3 ** 2 / 1e4}]

    def test_equation_and_its_limits(self):
        kg = gb.tree_kg("mahmood-2019-dhw", 20, 12, 0.8)
        self.assertAlmostEqual(kg, 1.0222 * math.exp(-6.7189 + 2.1634 * math.log(20) + 0.3752 * math.log(12) + 0.6895 * math.log(800)), places=9)
        for args, code in ((("mahmood-2019-dhw", 20, None, 0.8), "TREE_MEASUREMENT_MISSING"), (("mahmood-2019-dhw", 20, 12, 800), "WOOD_DENSITY_UNIT"),
                           (("mahmood-2019-d", 200), "TREE_OUTSIDE_EQUATION_RANGE"), (("my-own", 20), "EQUATION_NOT_KNOWN")):
            with self.assertRaises(ValueError) as e:
                gb.tree_kg(*args)
            self.assertEqual(str(e.exception), code)

    def test_plot_counts_small_trees_for_the_small_circle(self):
        out = gb.plot([{"dbh_cm": 5, "species": "SUNDRI"}, {"dbh_cm": 20, "species": "GORAN"}], self.DESIGN, "mahmood-2019-d")
        want = gb.tree_kg("mahmood-2019-d", 5) / 1000 / (math.pi * 25 / 1e4) + gb.tree_kg("mahmood-2019-d", 20) / 1000 / (math.pi * 11.3 ** 2 / 1e4)
        self.assertAlmostEqual(out["agb_t_per_ha"], want, places=9)
        self.assertEqual(out["trees_of_untested_species"], 1)
        self.assertEqual(gb.plot([{"dbh_cm": 5}, {"dbh_cm": 1}], self.DESIGN, "mahmood-2019-d")["status"], "NOT_ESTIMABLE")

    def test_t_value(self):
        for df, want in ((1, 12.7062), (4, 2.7764), (29, 2.0452), (1000, 1.9623)):
            self.assertAlmostEqual(gb.t_value(df), want, places=4)
        self.assertAlmostEqual(gb.t_value(10, 0.90), 1.8125, places=4)

    def plots(self, n=60, origin="FIELD", noise=8.0, signal=200.0, spread=1.0):
        rng = np.random.default_rng(3)
        out = []
        for i in range(n):
            x = rng.uniform(0.3, 0.9)
            out.append({"x": float(rng.uniform(0, 60000) * spread), "y": float(rng.uniform(0, 60000) * spread), "features": [x], "agb_t_per_ha": signal * x + rng.normal(0, noise), "months_apart": 3, "origin": origin})
        return out

    def test_gate_of_the_satellite_model(self):
        self.assertEqual(gb.calibrate(self.plots())["status"], "TESTED")
        self.assertEqual(gb.calibrate(self.plots(20))["reasons"], ["TOO_FEW_FIELD_PLOTS"])
        self.assertEqual(gb.calibrate(self.plots(spread=0.01))["reasons"], ["PLOTS_TOO_CLOSE_TOGETHER"])
        self.assertIn("NO_SKILL_AT_NEW_PLACES", gb.calibrate(self.plots(signal=0.0))["reasons"])
        self.assertEqual(gb.calibrate(self.plots(origin="SYNTHETIC"))["status"], "NOT_ESTIMABLE")
        nowhere = [{**p, "x": None} for p in self.plots()]
        self.assertIn("PLOTS_WITHOUT_POSITION", gb.calibrate(nowhere)["reasons"])

    def test_carbon_needs_a_source_and_names_missing_pools(self):
        out = gb.carbon({"aboveground_tree": {"dry_matter_t": 100, "carbon_fraction": 0.45, "source": "Lab"}})
        self.assertAlmostEqual(out["co2e_t"], 45 * 44 / 12)
        self.assertEqual(out["not_estimated"], ["belowground_tree", "deadwood", "litter", "soil"])
        self.assertEqual(gb.carbon({"aboveground_tree": {"dry_matter_t": 100, "source": "Lab"}})["reasons"], ["CARBON_FRACTION_MISSING"])
        self.assertEqual(gb.carbon({"aboveground_tree": {"dry_matter_t": 100, "carbon_fraction": 0.45}})["reasons"], ["PARAMETER_WITHOUT_SOURCE"])
        self.assertEqual(gb.carbon({})["status"], "NOT_ESTIMABLE")

    def test_change_with_shared_errors(self):
        e = lambda **k: {"date": "2020-01-01", "mean": 100.0, "standard_error": 10.0, "method": "m1", "boundary": "b", "unit": "t/ha", **k}
        later = e(date="2025-01-01", mean=115.0)
        free, tied = gb.stock_change(e(), later), gb.stock_change(e(), later, shared=0.9)
        self.assertAlmostEqual(free["standard_error"], math.sqrt(200))
        self.assertAlmostEqual(tied["standard_error"], math.sqrt(20))
        self.assertEqual((free["different_from_zero"], free["correlation_known"], tied["different_from_zero"]), (False, False, True))
        self.assertEqual(gb.stock_change(e(), {**later, "method": "m2"})["reasons"], ["DIFFERENT_METHODS"])
        self.assertEqual(gb.stock_change(later, e())["reasons"], ["DATES_NOT_IN_ORDER"])

    def test_gedi_shot(self):
        good = {"agbd": 120.0, "agbd_se": 11.0, "l4_quality_flag": 1, "degrade_flag": 0, "sensitivity": 0.985, "predictor_limit_flag": 0, "response_limit_flag": 0, "landsat_water_persistence": 0}
        self.assertEqual(gb.gedi_shot(good), {"usable": True, "reasons": [], "kind": "MODELLED"})
        self.assertEqual(gb.gedi_shot({**good, "sensitivity": 0.96})["reasons"], ["SENSITIVITY_BELOW_098"])
        self.assertEqual(gb.gedi_shot({"agbd": 1})["reasons"], ["FIELD_MISSING"])


class Matching(unittest.TestCase):
    def test_assignment_is_optimal(self):
        from itertools import permutations
        rng = np.random.default_rng(5)
        for _ in range(20):
            c = rng.random((4, 6))
            best = min(sum(c[i, j] for i, j in enumerate(p)) for p in permutations(range(6), 4))
            got = gm._assign(c)
            self.assertEqual(len(set(got)), 4)
            self.assertAlmostEqual(c[np.arange(4), got].sum(), best, places=12)

    def groups(self, shift=0.0):
        rng = np.random.default_rng(7)
        return rng.normal(0.6, 0.05, (30, 3)) + shift, rng.normal(0.6, 0.08, (400, 3))

    def test_match_and_its_refusals(self):
        p, d = self.groups()
        m = gm.match(p, d, 5)
        self.assertEqual((m["status"], len(np.unique(m["controls"]))), ("VALID", 150))
        np.testing.assert_allclose(m["weights"].sum(1), 1)
        far, d = self.groups(0.6)
        self.assertEqual(gm.match(far, d)["reasons"], ["MATCH_NOT_BALANCED"])
        self.assertEqual(gm.match(p[:29], d)["reasons"], ["FEWER_THAN_30_PROJECT_PLOTS"])
        self.assertEqual(gm.match(p[:, :2], d)["reasons"], ["THREE_HISTORIC_DATES_NEEDED"])
        self.assertEqual(gm.match(p, d[:29])["reasons"], ["TOO_FEW_DONORS"])
        d[0, 0] = np.nan
        self.assertEqual(gm.match(p, d)["reasons"], ["HISTORY_INCOMPLETE"])

    def test_benchmark(self):
        years = np.arange(2018, 2024)
        rng = np.random.default_rng(9)
        base = lambda rise, *n: 0.4 + rise * (years - 2018) + rng.normal(0, 0.005, (*n, 6))
        w = np.ones((30, 2)) / 2
        same = gm.benchmark(years, base(0.02, 30), base(0.02, 30, 2), w)
        more = gm.benchmark(years, base(0.04, 30), base(0.01, 30, 2), w)
        flat = gm.benchmark(years, base(0.04, 30), base(-0.02, 30, 2), w)
        self.assertEqual((same["benchmark"], flat["benchmark"]), (1.0, 0.0))
        self.assertAlmostEqual(more["benchmark"], 0.25, delta=0.02)
        self.assertEqual(gm.benchmark(years, base(-0.04, 30), base(0.01, 30, 2), w)["status"], "BLOCKED")
        gap = base(0.02, 30)
        gap[0, 2] = np.nan
        self.assertEqual(gm.benchmark(years, gap, base(0.02, 30, 2), w)["reasons"], ["FEWER_THAN_30_PLOTS_WITH_ALL_YEARS"])

    def test_unknown_donor_facts_block(self):
        plot = {"x": 0, "y": 0, "ecoregion": "e", "tenure": "t", "jurisdiction": "j", "programme": "none"}
        far = {**plot, "x": 150_000}
        self.assertEqual(gm.eligible([{**plot, "tenure": None}], [plot])["reasons"], ["DONOR_FACTORS_UNKNOWN"])
        out = gm.eligible([{**plot, "x": 5000}, far, {**plot, "tenure": "x"}, {**plot, "in_project": True}], [plot])
        self.assertEqual((out["kept"], out["left_out"]), ([0], {"DISTANCE": 1, "TENURE": 1, "IN_PROJECT": 1}))
        self.assertEqual(gm.spatial_checks([[0, 0]], [[100, 0], [100, 0], [5000, 0]], 1000), {"nearest_m": 100.0, "too_near": 2, "minimum_m": 1000, "used_twice": 1})


if __name__ == "__main__":
    unittest.main()
