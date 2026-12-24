"""P08 through the API: sites, stored scenes, change, field evidence, reviews, reports and the credit gate of one organization, and
what none of them may show to another organization or ever claim. Scenes are the packaged genuine ones; no network is used."""
import datetime as dt
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path[:0] = [str(Path(__file__).parent)]
from test_esg_p05_climate import ClimateCase  # noqa: E402  (configures the environment first)

from sqlalchemy import text  # noqa: E402
from sqlalchemy.exc import DBAPIError, IntegrityError  # noqa: E402
from esg_rag import document_store, geo_gate, geo_raster as gr, geo_service as service, geo_sources as src  # noqa: E402
from esg_rag.database import EsgBase  # noqa: E402
from esg_rag.geo_tables import GeoRecord  # noqa: E402
from esg_rag.ratelimit import BUCKETS  # noqa: E402

OWN = ("esg_geo_record", "esg_geo_review", "esg_audit_event")
AREA = service.package()["area"]
W, S, E, N = 89.780, 21.842, 89.820, 21.878
MIDDLE = [89.80, 21.86]


def packaged(item):
    p = service.package()
    f = next(f for f in p["files"] if f["item_id"] == item)
    return gr.unpack(p["paths"][f["sha256"]].read_bytes())


FIRST, SECOND, THIRD, CLOUDY = "S2B_45QYE_20180221_1_L2A", "S2A_45QYE_20260209_1_L2A", "S2B_45QYE_20240210_0_L2A", "S2A_45QYE_20240714_0_L2A"


class GeoCase(ClimateCase):
    def setUp(self):
        super().setUp()
        for b in BUCKETS.values():
            b._hits.clear()
        service._cache.clear()
        for patch in (mock.patch.object(document_store, "UPLOADS_DIR", Path(tempfile.mkdtemp(prefix="geo-"))),
                      mock.patch.object(src, "fetch", side_effect=lambda polygon, source, item: packaged(item))):
            patch.start()
            self.addCleanup(patch.stop)

    def do(self, method, who, path, body=None, status=200):
        res = self.call(method, who, "/geo" + path, body, status)
        if status >= 400:
            return res.headers.get("x-error-code")
        return res.json() if "json" in res.headers["content-type"] else res

    def site(self, status=201, base=None, sid=None, who="contrib-a", **kw):
        body = {"name": "North block", "ecosystem": "MANGROVE", "geometry": AREA, "consent": True, "holder": "Holder 1", "base_version": base, **kw}
        out = self.do("PUT" if sid else "POST", who, f"/sites/{sid}" if sid else "/sites", body, status)
        return out["site_id"] if status < 400 else out

    def scene(self, sid, item, **kw):
        return self.do("POST", "contrib-a", f"/sites/{sid}/scenes", {"source": "sentinel-2", "item_id": item}, 201, **kw)["id"]

    def field(self, sid, kind="VISIT", key="draft-0001", who="contrib-a", status=201, **kw):
        return self.do("POST", who, f"/sites/{sid}/field", {"client_key": key, "record": {"type": kind, "observed_on": "2026-02-10", "surveyor": "Team 1", **kw}}, status)

    def review(self, rid, decision, who="user-a", status=201, **kw):
        return self.do("POST", who, f"/records/{rid}/review", {"decision": decision, "comment": "Looked at it", **kw}, status)


class Sites(GeoCase):
    def test_a_site_is_versioned_and_its_land_is_registered_once(self):
        sid = self.site()
        self.assertEqual(self.site(409), "SITE_EXISTS_ALREADY")
        self.assertEqual(self.site(409, sid=sid, base=None), "RECORD_CHANGED_MEANWHILE")
        self.site(sid=sid, base=1, name="North block, corrected")
        got = self.do("GET", "contrib-a", "/overview")["sites"]
        self.assertEqual([(s["site_id"], s["version"], s["title"]) for s in got], [(sid, 2, "North block, corrected")])
        self.assertAlmostEqual(got[0]["content"]["area_ha"], 1649.7, delta=5)
        half = {"type": "Polygon", "coordinates": [[[89.80, S], [89.85, S], [89.85, N], [89.80, N], [89.80, S]]]}
        other = self.site(geometry=half, name="East")
        gate = self.do("GET", "contrib-a", f"/sites/{other}/gate")["steps"][0]
        self.assertEqual((gate["step"], gate["state"], gate["reasons"]), ("BOUNDARY", "MISSING", ["OVERLAPS_ANOTHER_SITE"]))

    def test_refusals(self):
        self.assertEqual(self.site(422, consent=False), "LAND_CONSENT_NEEDED")
        swapped = {"type": "Polygon", "coordinates": [[p[::-1] for p in AREA["coordinates"][0]]]}
        self.assertEqual(self.site(422, geometry=swapped), "COORDINATES_SWAPPED")
        self.call("POST", "contrib-a", "/geo/sites", {"name": "x", "ecosystem": "FOREST", "geometry": AREA, "consent": True, "visibility": "PUBLIC_AREA"}, 422)  # nobody may open a site by a field
        self.call("POST", "viewer-a", "/geo/sites", {"name": "x", "ecosystem": "FOREST", "geometry": AREA, "consent": True}, 403)

    def test_a_viewer_learns_no_exact_place(self):
        sid = self.site()
        scene = self.scene(sid, FIRST)
        self.field(sid, "LAND_COVER_POINT", position=MIDDLE, land_cover="MANGROVES")
        for path in ("/overview", f"/sites/{sid}/scenes", f"/sites/{sid}/records?kind=FIELD", f"/records/{sid}", f"/records/{scene}", f"/sites/{sid}/assessment", f"/sites/{sid}/gate"):
            body = json.dumps(self.do("GET", "viewer-a", path))
            for exact in ("89.78", "21.842", "89.82,", "x0", "corners", '"geometry"', "fingerprint\": \""):
                self.assertNotIn(exact, body, path)
        for path in (f"/layer?scene_id={scene}", "/series", f"/point?lon={MIDDLE[0]}&lat={MIDDLE[1]}", "/calibration"):
            self.assertEqual(self.do("GET", "viewer-a", f"/sites/{sid}{path}", status=403), "LOCATION_PROTECTED")
        self.assertEqual(self.do("GET", "viewer-a", "/overview")["sites"][0]["content"]["centre"], [89.8, 21.86])

    def test_another_organization_finds_nothing(self):
        sid = self.site()
        scene, note = self.scene(sid, FIRST), self.field(sid)["id"]
        kinds = [self.do("GET", "contrib-a", f"/sites/{sid}/layer?scene_id={scene}&name={n}").headers["content-type"] for n in ("true_colour", "ndvi", "quality")]
        self.assertEqual(kinds, ["image/webp", "image/png", "image/png"])  # colours that stand for values keep every pixel. Now in the cache
        self.assertEqual(self.do("GET", "user-b", "/overview")["sites"], [])
        for path in (f"/sites/{sid}/scenes", f"/sites/{sid}/layer?scene_id={scene}", f"/sites/{sid}/series", f"/sites/{sid}/gate", f"/records/{note}", f"/records/{scene}/check", f"/records/{sid}"):
            self.call("GET", "user-b", "/geo" + path, status=404)
        mine = self.do("POST", "user-b", "/sites", {"name": "Same land", "ecosystem": "FOREST", "geometry": AREA, "consent": True}, 201)["site_id"]  # and is not told about the other
        self.call("GET", "user-b", f"/geo/sites/{mine}/layer?scene_id={scene}", status=404)
        self.call("GET", "user-b", f"/geo/sites/{mine}/change?before_id={scene}&after_id={scene}", status=404)


class Scenes(GeoCase):
    def test_scene_is_stored_once_with_its_origin(self):
        sid = self.site()
        a, b = self.scene(sid, FIRST), self.scene(sid, FIRST)
        self.assertEqual(a, b)
        s = self.do("GET", "contrib-a", f"/sites/{sid}/scenes")[0]
        self.assertEqual((s["state"], s["resolution_m"], s["coarse_resolution_m"], s["processing_baseline"], s["epsg"], s["data_class"]), ("QUALITY_PASSED", 10, 20, "05.00", 32645, "PUBLIC_OBSERVATION"))
        self.assertIn("Copernicus Sentinel data 2018", s["attribution"])
        for k in ("item_id", "datetime", "platform", "level", "licence", "fetched_at", "scene_sha256", "file_sha256", "catalogue_url", "bands", "corners"):
            self.assertTrue(s[k], k)
        self.assertEqual(self.do("GET", "contrib-a", f"/records/{a}/check"), {"outcome": "SAME"})

    def test_changed_file_shows_nothing(self):
        sid = self.site()
        scene = self.scene(sid, FIRST)
        with self.Session() as db:
            row = db.get(GeoRecord, scene)
        path = document_store.get_document_path(self.org_a, row.file_sha256)
        raw = bytearray(path.read_bytes())
        raw[len(raw) // 2] ^= 1
        path.write_bytes(raw)
        service._cache.clear()
        with mock.patch.dict(service.package()["paths"], clear=True):  # the same image also comes with the software
            self.refused(sid, scene)

    def refused(self, sid, scene):
        for what in (f"/layer?scene_id={scene}", "/series"):
            self.assertEqual(self.do("GET", "contrib-a", f"/sites/{sid}{what}", status=409), "SCENE_FILE_DAMAGED")

    def test_cloud_leaves_a_gap_and_not_a_zero(self):
        sid = self.site()
        for i in (FIRST, CLOUDY):
            self.scene(sid, i)
        a, b = self.do("GET", "contrib-a", f"/sites/{sid}/series")["points"]
        self.assertGreater(a["mean"], 0.7)
        self.assertEqual((b["mean"], b["reason"]), (None, "TOO_LITTLE_TO_SEE"))
        self.assertEqual([s["state"] for s in self.do("GET", "contrib-a", f"/sites/{sid}/scenes")], ["QUALITY_PASSED", "QUALITY_FAILED"])

    def test_provider_failure_stores_nothing(self):
        sid = self.site()
        for problem, status in (("SOURCE_UNREACHABLE", 503), ("DOWNLOAD_INCOMPLETE", 502), ("LIVE_SOURCES_OFF", 409), ("SCENE_BRIGHTNESS_UNCLEAR", 422)):
            with mock.patch.object(src, "fetch", side_effect=src.SourceProblem(problem, "x")):
                self.assertEqual(self.do("POST", "contrib-a", f"/sites/{sid}/scenes", {"source": "sentinel-2", "item_id": FIRST}, status), problem)
        self.assertEqual(self.do("GET", "contrib-a", f"/sites/{sid}/scenes"), [])

    def test_change_and_its_refusals(self):
        sid = self.site()
        a, b, c, cloudy = (self.scene(sid, i) for i in (FIRST, SECOND, THIRD, CLOUDY))
        ask = lambda x, y, status=200, more="": self.do("GET", "contrib-a", f"/sites/{sid}/change?before_id={x}&after_id={y}{more}", status=status)
        once, twice = ask(a, b), ask(a, b, more=f"&confirm_id={c}")
        for r in (once, twice):
            self.assertAlmostEqual(sum(r["hectares"].values()), 1649.7, delta=5)
        self.assertLess(twice["hectares"]["LOSS"], once["hectares"]["LOSS"])
        self.assertIn("SEEN_ONLY_ONCE", once["warnings"])
        self.assertIn("TIDE_NOT_KNOWN", once["warnings"])
        weak = ask(c, cloudy)
        self.assertEqual((weak["status"], weak["hectares"]), ("NOT_ESTIMABLE", None))
        self.assertIn("SEASONS_DIFFER", weak["warnings"])
        self.assertEqual(ask(b, a, 422), "DATES_NOT_IN_ORDER")
        self.assertEqual(ask(a, a, 422), "DATES_NOT_IN_ORDER")
        # An outline that was changed later does not silently get old scenes.
        smaller = {"type": "Polygon", "coordinates": [[[W, S], [89.80, S], [89.80, N], [W, N], [W, S]]]}
        self.site(sid=sid, base=1, geometry=smaller)
        self.assertEqual(ask(a, b, 409), "SCENE_OF_OLDER_OUTLINE")

    def test_two_satellites_are_not_compared_and_a_damaged_record_is_named(self):
        sid = self.site()
        old = self.do("POST", "contrib-a", f"/sites/{sid}/scenes", {"source": "landsat", "item_id": "LC08_L2SP_137045_20160115_02_T1"}, 201)["id"]
        new = self.scene(sid, SECOND)
        self.assertEqual(self.do("GET", "contrib-a", f"/sites/{sid}/change?index=ndvi&before_id={old}&after_id={new}", status=422), "DIFFERENT_SENSORS")
        with mock.patch.object(service, "sha", return_value="0" * 64):
            self.assertEqual(self.do("GET", "contrib-a", f"/records/{new}/check")["outcome"], "RECORD_DAMAGED")

    def test_stored_result_can_be_checked_and_never_changes(self):
        sid = self.site()
        a, b = self.scene(sid, FIRST), self.scene(sid, SECOND)
        rid = self.do("POST", "contrib-a", f"/sites/{sid}/change", {"before_id": a, "after_id": b}, 201)["id"]
        self.assertEqual(self.do("GET", "contrib-a", f"/records/{rid}/check"), {"outcome": "SAME"})
        with mock.patch.object(gr, "METHOD", "geo-raster-2.0"):
            self.assertEqual(self.do("GET", "contrib-a", f"/records/{rid}/check")["outcome"], "METHOD_CHANGED")
        self.assertEqual(self.do("GET", "contrib-a", f"/records/{rid}")["content"]["method"], gr.METHOD)
        for sql in ("UPDATE esg_geo_record SET title = 'x'", "DELETE FROM esg_geo_record"):
            with self.assertRaises(DBAPIError), self.engine.begin() as c:
                c.execute(text(sql))


class Evidence(GeoCase):
    def test_a_draft_sent_twice_is_stored_once(self):
        sid = self.site()
        self.assertEqual(self.field(sid)["id"], self.field(sid)["id"])
        self.assertEqual(len(self.do("GET", "contrib-a", f"/sites/{sid}/records")["items"]), 1)

    def test_refusals(self):
        sid = self.site()
        self.assertEqual(self.field(sid, position=[90.5, 21.86], status=422), "POINT_OUTSIDE_SITE")
        self.assertEqual(self.field(sid, "LAND_COVER_POINT", land_cover="TREES", status=422), "POSITION_NEEDED")
        self.assertEqual(self.field(sid, observed_on=str(dt.date.today() + dt.timedelta(2)), status=422), "DATE_IN_FUTURE")
        self.call("POST", "contrib-a", f"/geo/sites/{sid}/field", {"client_key": "draft-0002", "record": {"type": "VISIT", "observed_on": "2026-01-01", "surveyor": "x", "documents": ["not-mine"]}}, 404)
        self.call("POST", "viewer-a", f"/geo/sites/{sid}/field", {"client_key": "draft-0002", "record": {"type": "VISIT", "observed_on": "2026-01-01", "surveyor": "x"}}, 403)

    def test_rice_and_biochar_give_lists_and_no_tonnes(self):
        sid = self.site(ecosystem="RICE")
        readings = [{"date": str(dt.date(2026, 1, 15) + dt.timedelta(5 * i)), "level_cm": -16 if i % 3 == 0 else 3} for i in range(12)]
        self.field(sid, "WATER_LEVEL", season={"start": "2026-01-12", "end": "2026-03-15", "established": "2026-01-12"}, readings=readings)
        self.field(sid, "BIOCHAR_BATCH", key="draft-0002", batch={"feedstock_wet_kg": 1000, "moisture_pct": 20, "biochar_dry_kg": 900, "h_to_corg": 0.8})
        got = self.do("GET", "contrib-a", f"/sites/{sid}/assessment")
        self.assertEqual((got["rice"]["status"], got["rice"]["readings_at_or_below_15_cm"], got["rice"]["methane"]), ("INSUFFICIENT_EVIDENCE", 4, None))
        self.assertNotIn("WATER_READINGS", got["rice"]["missing"])
        self.assertIn("SOIL_CARBON", got["rice"]["missing"])
        b = got["biochar"][0]
        self.assertEqual((b["status"], b["problems"], b["removal_tco2e"]), ("NOT_ELIGIBLE", ["H_TO_CORG_ABOVE_LIMIT", "MORE_BIOCHAR_THAN_FEEDSTOCK"], None))

    def test_plots_count_only_after_two_people(self):
        sid = self.site()
        self.scene(sid, SECOND)
        plot = self.field(sid, "TREE_PLOT", position=MIDDLE, protocol="Nested circles", equation="mahmood-2019-dhw", design=[{"min_dbh": 2.5, "area_ha": 0.04}],
                          trees=[{"species": "SUNDRI", "dbh_cm": 20, "height_m": 12, "wood_density": 0.8}])["id"]
        plots = lambda: self.do("GET", "contrib-a", f"/sites/{sid}/assessment")["plots"]["accepted"]
        self.assertEqual(plots(), 0)
        self.review(plot, "REVIEWED", who="contrib-a", status=403)
        self.assertEqual(self.review(plot, "ACCEPTED_INTERNALLY", status=409), "REVIEW_STEP_NOT_ALLOWED")
        self.review(plot, "REVIEW_REQUESTED", who="contrib-a")
        self.review(plot, "REVIEWED")
        self.review(plot, "ACCEPTED_INTERNALLY")
        self.assertEqual(plots(), 1)
        self.assertEqual(self.do("GET", "contrib-a", f"/sites/{sid}/calibration")["reasons"], ["TOO_FEW_FIELD_PLOTS"])


class Credit(GeoCase):
    def test_no_path_gives_an_amount(self):
        sid = self.site(ecosystem="FOREST", methodology="VM0047-1.1")
        for i in (FIRST, THIRD, SECOND):
            self.scene(sid, i)
        got = self.do("GET", "contrib-a", f"/sites/{sid}/gate")
        self.assertEqual((got["status"], got["creditable_tco2e"], got["ready_for_outside_review"]), ("NOT_CREDITABLE", None, False))
        self.assertEqual({s["step"] for s in got["steps"] if s["state"] == "MET"}, {"BOUNDARY", "METHODOLOGY", "OBSERVATIONS"})
        # Even with every internal condition met, the answer is that others may now look.
        done = {"ecosystem": "FOREST", "conflicts": [], "land_rights_document": "d", "observations": 5, "seasons_comparable": True, "field_plots": 40, "calibration": {"status": "TESTED", "coverage_state": "COVERAGE_WITHIN_TOLERANCE"},
                "change": {"status": "CALCULATED", "different_from_zero": True, "change": 5, "correlation_known": True}, "matching": {"status": "CALCULATED", "different": True, "benchmark": 0.2},
                "statements": {"additionality": "d", "leakage": "d", "permanence": "d"}, "methodology": "VM0047-1.1", "verified": True, "data_origin": "APPROVED_RECORDS"}
        m = service.methods()["methodologies"]
        best = geo_gate.evaluate(done, m)
        self.assertEqual((best["status"], best["creditable_tco2e"], best["ready_for_outside_review"], best["steps"][-1]["state"]), ("NOT_CREDITABLE", None, True, "OUTSIDE"))
        for key, wrong in (("methodology", "VM0047-1.2"), ("methodology", "AMS-III.AU"), ("methodology", "VM0033-2.1"), ("methodology", None), ("conflicts", [1]), ("field_plots", 0), ("calibration", {"status": "TESTED", "coverage_state": "COVERAGE_NOT_DECIDED"}),
                           ("change", {**done["change"], "correlation_known": False}), ("matching", {**done["matching"], "different": False}), ("statements", {})):
            self.assertFalse(geo_gate.evaluate({**done, key: wrong}, m)["ready_for_outside_review"], (key, wrong))

    def test_outside_verification_needs_the_outside_document(self):
        sid = self.site()
        self.scene(sid, FIRST)
        rid = self.do("POST", "contrib-a", f"/sites/{sid}/reports", status=201)["id"]
        self.review(rid, "REVIEWED")
        self.review(rid, "ACCEPTED_INTERNALLY")
        self.assertEqual(self.review(rid, "EXTERNALLY_VERIFIED", status=422), "PROOF_NEEDED")
        self.review(rid, "EXTERNALLY_VERIFIED", status=404, verifier="Some body", evidence_id="nothing")
        with self.assertRaises(IntegrityError), self.engine.begin() as c:
            c.execute(text("INSERT INTO esg_geo_review (id, organization_id, record_id, decision, comment, prepared_by, reviewed_by, reviewed_at) VALUES ('z', :o, :r, 'EXTERNALLY_VERIFIED', 'x', 'a', 'b', '2026-01-01')"), {"o": self.org_a, "r": rid})

    def test_report_is_a_snapshot(self):
        sid = self.site()
        self.scene(sid, FIRST)
        first = self.do("POST", "contrib-a", f"/sites/{sid}/reports", status=201)
        self.scene(sid, SECOND)
        second = self.do("POST", "contrib-a", f"/sites/{sid}/reports", status=201)
        old, new = (self.do("GET", "contrib-a", f"/records/{r['id']}") for r in (first, second))
        self.assertEqual([(r["version"], r["state"], len(r["content"]["observations"]), r["content_intact"]) for r in (old, new)], [(1, "SUPERSEDED", 1, True), (2, "PROCESSED", 2, True)])
        self.assertEqual([self.do("GET", "contrib-a", f"/records/{r['id']}/check")["outcome"] for r in (first, second)], ["SAME", "SAME"])
        res = self.call("GET", "viewer-a", f"/geo/records/{second['id']}/export?format=json")
        self.assertNotIn("89.78", res.text)
        self.assertIn("NOT_CREDITABLE", res.text)
        self.assertIn("NOT_CREDITABLE", self.call("GET", "contrib-a", f"/geo/records/{second['id']}/export?format=csv").text)

    def test_nothing_outside_the_observatory_changes(self):
        def others():
            with self.engine.connect() as c:
                return {t.name: c.execute(t.select().order_by(*t.primary_key.columns)).all() for t in EsgBase.metadata.sorted_tables if t.name not in OWN}
        before = others()
        sid = self.site()
        a, b = self.scene(sid, FIRST), self.scene(sid, SECOND)
        self.do("POST", "contrib-a", f"/sites/{sid}/change", {"before_id": a, "after_id": b}, 201)
        self.field(sid)
        self.do("POST", "contrib-a", f"/sites/{sid}/reports", status=201)
        self.assertEqual(others(), before)

    def test_controls_from_a_table(self):
        import numpy as np
        rng, sid = np.random.default_rng(2), self.site(ecosystem="FOREST", methodology="VM0047-1.1")
        years = [2014, 2016, 2018, 2020, 2022]
        plot = lambda x, rise, **kw: {"x": x, "y": 0, "ecoregion": "e", "tenure": "t", "jurisdiction": "j", "programme": "none", "index": [round(0.5 + rng.normal(0, .02) + rise * max(0, y - 2018), 4) for y in years], **kw}
        body = {"years": years, "start": 2018, "origin_note": "Test table", "project": [plot(i * 50.0, 0.03) for i in range(30)], "donors": [plot(5000 + i * 100.0, 0.01) for i in range(120)]}
        ask = lambda **kw: self.do("GET", "contrib-a", "/records/" + self.do("POST", "contrib-a", f"/sites/{sid}/controls", {**body, **kw}, 201)["id"])["content"]["result"]
        ok = ask()
        self.assertEqual((ok["status"], ok["different"]), ("CALCULATED", True))
        self.assertAlmostEqual(ok["benchmark"], 1 / 3, delta=0.1)
        self.assertEqual(ask(minimum_distance_m=20000)["reasons"], ["CONTROLS_TOO_NEAR"])
        self.assertEqual(ask(project=[{**p, "tenure": None} for p in body["project"]])["reasons"], ["DONOR_FACTORS_UNKNOWN"])


if __name__ == "__main__":
    unittest.main()
