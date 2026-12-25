"""
Official archives of Earth observation: search and windowed reading. Nothing is made up here: no answer means an error.

Only the hosts below are ever contacted, no credentials are sent, and no person's or project's name leaves the service.
The boundary itself is not sent either: a catalogue gets a rounded box, the archive only byte ranges of a public file.
"""
import datetime as dt
import json
import os
import random
import time
import urllib.error
import urllib.parse
import urllib.request

import numpy as np

from . import geo_raster as gr, geo_shapes as gs

SOURCES = {
    "sentinel-2": {
        "name": "Copernicus Sentinel-2 Level-2A", "provider": "ESA / European Commission", "catalogue": "https://earth-search.aws.element84.com/v1",
        "catalogue_operator": "Element 84, Earth Search", "archive": "AWS Open Data, sentinel-cogs", "collection": "sentinel-2-l2a", "px": 10, "ratio": 2, "since": "2016-11-01",
        "attribution": "Contains modified Copernicus Sentinel data {year}", "licence": "Free, full and open access under EU law",
        "licence_url": "https://sentinels.copernicus.eu/documents/247904/690755/Sentinel_Data_Legal_Notice",
        "assets": {"blue": "blue", "green": "green", "red": "red", "nir": "nir", "nir08": "nir08", "swir16": "swir16", "swir22": "swir22", "scl": "scl"}},
    "landsat": {
        "name": "Landsat Collection 2 Level-2", "provider": "USGS / NASA", "catalogue": "https://planetarycomputer.microsoft.com/api/stac/v1",
        "catalogue_operator": "Microsoft Planetary Computer", "archive": "Planetary Computer, landsat-c2", "collection": "landsat-c2-l2", "px": 30, "ratio": 1, "since": "1984-03-01",
        "attribution": "Landsat image courtesy of the U.S. Geological Survey", "licence": "No restrictions on use stated by the catalogue; attribution requested",
        "licence_url": "https://www.usgs.gov/emergency-operations-portal/data-policy",
        "assets": {"blue": "blue", "green": "green", "red": "red", "nir": "nir08", "nir08": "nir08", "swir16": "swir16", "swir22": "swir22", "qa": "qa_pixel"}},
}
WORLDCOVER = {"name": "ESA WorldCover 10 m 2021 v200", "provider": "ESA WorldCover consortium", "archive": "AWS Open Data, esa-worldcover", "licence": "CC BY 4.0", "doi": "10.5281/zenodo.7254221",
              "attribution": "© ESA WorldCover project 2021 / Contains modified Copernicus Sentinel data (2021) processed by ESA WorldCover consortium"}
HOSTS = {"esa-worldcover.s3.eu-central-1.amazonaws.com", "earth-search.aws.element84.com", "sentinel-cogs.s3.us-west-2.amazonaws.com", "planetarycomputer.microsoft.com", "landsateuwest.blob.core.windows.net"}
TRIES, TIMEOUT = 3, 20
AGENT = {"User-Agent": "generic-earth-observation-client/1.0", "Accept": "application/json"}


class SourceProblem(RuntimeError):
    def __init__(self, code, detail):
        super().__init__(detail)
        self.code, self.detail = code, detail


def enabled() -> bool:
    return os.getenv("ESG_GEO_LIVE", "true").lower() not in ("false", "0", "off")


def _allowed(url):
    parts = urllib.parse.urlsplit(url)
    if parts.scheme != "https" or parts.hostname not in HOSTS:
        raise SourceProblem("SOURCE_NOT_ALLOWED", "The catalogue pointed to a server that is not on the list")
    return url


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


_open = urllib.request.build_opener(_NoRedirect).open


def ask(url, body=None, wait=time.sleep) -> dict:
    """JSON from a catalogue. Tries again only where that can help, and says what went wrong otherwise."""
    if not enabled():
        raise SourceProblem("LIVE_SOURCES_OFF", "Live downloads are switched off here. Stored observations can still be opened")
    _allowed(url)
    data = json.dumps(body).encode() if body is not None else None
    for attempt in range(TRIES):
        pause = 2 ** attempt + random.random()
        try:
            with _open(urllib.request.Request(url, data=data, headers={**AGENT, **({"Content-Type": "application/json"} if data else {})}), timeout=TIMEOUT) as r:
                raw = r.read(20_000_001)
            if len(raw) > 20_000_000:
                raise SourceProblem("SOURCE_ANSWER_TOO_LARGE", "The catalogue sent more than expected")
            return json.loads(raw)
        except urllib.error.HTTPError as e:
            if e.code != 429 and e.code < 500:
                raise SourceProblem("SOURCE_REFUSED", f"The catalogue refused the request ({e.code})") from None
            code, detail = ("SOURCE_BUSY", "The catalogue asks to slow down") if e.code == 429 else ("SOURCE_UNAVAILABLE", f"The catalogue has a fault ({e.code})")
            after = (e.headers or {}).get("Retry-After", "")
            pause = min(float(after), 20.0) if str(after).isdigit() else pause
        except (urllib.error.URLError, TimeoutError, ConnectionError):
            code, detail = "SOURCE_UNREACHABLE", "The catalogue cannot be reached"
        except json.JSONDecodeError:
            code, detail = "SOURCE_ANSWER_UNREADABLE", "The catalogue sent something that is not readable"
        if attempt + 1 < TRIES:
            wait(pause)
    raise SourceProblem(code, detail)


def _outer_box(bounds, step=0.05):
    """The box a catalogue gets: outwards to the next 0.05 degrees, so that it does not tell where the parcel is."""
    w, s, e, n = bounds
    down, up = (lambda v: round(np.floor(v / step) * step, 2)), (lambda v: round(np.ceil(v / step) * step, 2))
    return [float(v) for v in (down(w), down(s), up(e), up(n))]


def search(polygon, source, start: dt.date, end: dt.date, max_cloud=30, limit=60) -> list:
    """Scenes that cover the whole parcel, clearest first. One entry for each day: a scene delivered twice counts once, in its newest version."""
    src = SOURCES[source]
    body = {"collections": [src["collection"]], "bbox": _outer_box(polygon.bounds), "datetime": f"{start}T00:00:00Z/{end}T23:59:59Z", "limit": 100,
            "query": {"eo:cloud_cover": {"lte": max_cloud}}}
    from shapely.geometry import shape
    days = {}
    for f in ask(src["catalogue"] + "/search", body).get("features", []):
        p = f.get("properties", {})
        if not f.get("geometry") or not shape(f["geometry"]).buffer(0).contains(polygon) or not set(src["assets"].values()) <= set(f.get("assets", {})):
            continue
        if source == "landsat" and p.get("landsat:collection_category") != "T1":
            continue  # tier 2 is not positioned well enough to compare dates
        version = (str(p.get("s2:processing_baseline", "")), str(p.get("updated", p.get("created", ""))))
        key = p["datetime"][:10]
        if key not in days or version > days[key][0]:
            days[key] = (version, f)
    found = [f for _, f in days.values()]
    found.sort(key=lambda f: (f["properties"].get("eo:cloud_cover", 100), f["properties"]["datetime"]))
    return [brief(f, source) for f in found[:limit]]


def brief(item, source) -> dict:
    p = item["properties"]
    return {"source": source, "item_id": item["id"], "datetime": p["datetime"], "cloud_cover_scene": p.get("eo:cloud_cover"), "platform": p.get("platform"),
            "processing_baseline": p.get("s2:processing_baseline"), "product": p.get("s2:product_uri") or p.get("landsat:scene_id") or item["id"]}


def offset_of(item) -> tuple:
    """
    Scale and offset still to be applied to the stored Sentinel-2 numbers.

    Products from baseline 04.00 (January 2022) carry an offset of -1000. This archive has already taken it off and says so in
    `earthsearch:boa_offset_applied`, yet repeats -0.1 in the band description. Taking it off again would lower every newer scene.
    """
    p = item["properties"]
    try:
        newer = float(p.get("s2:processing_baseline", "")) >= 4.0
    except ValueError:
        raise SourceProblem("PRODUCT_VERSION_MISSING", "The scene does not state its processing baseline") from None
    done = p.get("earthsearch:boa_offset_applied")
    if newer and done is None:
        raise SourceProblem("PRODUCT_VERSION_MISSING", "The scene does not say whether its offset was already applied")
    return 0.0001, 0.0 if not newer or done else -0.1


def check_offset(scene) -> None:
    """
    Compares the numbers with what the catalogue says about the offset, because the catalogue can be wrong.

    Seen on S2B_45QYE_20250214_0_L2A: marked as "offset not applied" although it was, so that taking it off makes forest black. Clear
    ground with negative visible light, or a newer scene in which nothing in any band is darker than the offset, is refused.
    """
    if scene.meta["sensor"] != "sentinel-2" or float(scene.meta["processing_baseline"] or 0) < 4.0:
        return
    clear = gr.upscale(np.isin(gr.quality(scene, 0), gr.USABLE), scene.ratio)
    if clear.sum() < 100:
        return
    k, b = scene.meta["scale"], scene.meta["offset"]
    negative = np.any([(scene.bands[n][clear] * k + b) < -0.005 for n in ("blue", "green", "red")], axis=0).mean()
    darkest = min(np.percentile(scene.bands[n][clear], 0.1) for n in gr.FINE)
    if (b and negative > 0.05) or (not b and darkest >= 1000):
        raise SourceProblem("SCENE_BRIGHTNESS_UNCLEAR", "The catalogue's note about the brightness offset does not fit the pixels of this scene. Choose another date")


def _sign(url, wait=time.sleep):
    token = ask("https://planetarycomputer.microsoft.com/api/sas/v1/token/landsateuwest/landsat-c2", wait=wait)["token"]
    return lambda u: f"{u}?{token}"


def window(polygon, epsg, px, ratio, origin, size, margin_px=20) -> dict:
    """The part of an image that covers the parcel and a border, cut on whole coarse pixels."""
    x0, y0 = origin
    west, south, east, north = gs.project(polygon, epsg).bounds
    step = px * ratio
    left, top = (int((west - x0) // step) * ratio - margin_px, int((y0 - north) // step) * ratio - margin_px)
    right, bottom = (int(-((x0 - east) // step)) * ratio + margin_px, int(-((south - y0) // step)) * ratio + margin_px)
    left, top, right, bottom = max(left, 0), max(top, 0), min(right, size[1]), min(bottom, size[0])
    return {"epsg": epsg, "px": px, "ratio": ratio, "x0": x0 + left * px, "y0": y0 - top * px, "w": right - left, "h": bottom - top, "col": left, "row": top}


OPTIONS = dict(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", GDAL_HTTP_TIMEOUT=str(TIMEOUT), GDAL_HTTP_MAX_RETRY="2", GDAL_HTTP_RETRY_DELAY="1",
               AWS_NO_SIGN_REQUEST="YES", CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif,.TIF", GDAL_HTTP_USERAGENT=AGENT["User-Agent"])


def fetch_worldcover(polygon) -> gr.Scene:
    """The published land-cover map of 2021 over the parcel, on its own grid of 1/12000 degree. A parcel on a sheet edge is refused."""
    import rasterio
    from rasterio.windows import Window
    if not enabled():
        raise SourceProblem("LIVE_SOURCES_OFF", "Live downloads are switched off here. Stored observations can still be opened")
    w, s, e, n = polygon.bounds
    la, lo = int(np.floor(s / 3) * 3), int(np.floor(w / 3) * 3)
    if n >= la + 3 or e >= lo + 3:
        raise SourceProblem("ACROSS_MAP_SHEETS", "The parcel lies on the edge of two map sheets, which is not supported")
    sheet = f"{'N' if la >= 0 else 'S'}{abs(la):02d}{'E' if lo >= 0 else 'W'}{abs(lo):03d}"
    url = _allowed(f"https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_{sheet}_Map.tif")
    try:
        with rasterio.Env(**OPTIONS), rasterio.open(url) as d:
            t = d.transform
            g = window(polygon, d.crs.to_epsg(), t.a, 1, (t.c, t.f), (d.height, d.width))
            a = d.read(1, window=Window(g["col"], g["row"], g["w"], g["h"]))
    except rasterio.errors.RasterioError:
        raise SourceProblem("DOWNLOAD_FAILED", "The map could not be read from the archive") from None
    if a.shape != (g["h"], g["w"]):
        raise SourceProblem("DOWNLOAD_INCOMPLETE", "A part of the map is missing")
    src = WORLDCOVER
    scene = gr.Scene({"source": "worldcover", "sensor": "worldcover", "item_id": f"ESA_WorldCover_10m_2021_v200_{sheet}", "datetime": "2021-12-31T00:00:00Z", "platform": None, "product": "ESA WorldCover 2021 v200",
                      "level": "Published classification", "grid": {k: v for k, v in g.items() if k not in ("col", "row")}, "nodata": 0, "catalogue_url": url, "bands": {"classes": {"asset": "Map", "url": url}},
                      "attribution": src["attribution"], "licence": src["licence"], "doi": src["doi"], "fetched_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")}, {"classes": a})
    scene.meta["sha256"] = gr.digest(scene)
    return scene


def fetch(polygon, source, item_id, wait=time.sleep) -> gr.Scene:
    """Reads the bands of one scene over the parcel, at the resolution of the sensor, and records where every number came from."""
    import rasterio
    from rasterio.windows import Window
    src = SOURCES[source]
    if not item_id or not all(c.isalnum() or c in "_-." for c in item_id):
        raise SourceProblem("SOURCE_REFUSED", "The scene number is not readable")
    item = ask(f"{src['catalogue']}/collections/{src['collection']}/items/{item_id}", wait=wait)
    p = item["properties"]
    scale, offset = offset_of(item) if source == "sentinel-2" else (0.0000275, -0.2)
    sign = _sign(src["catalogue"], wait) if source == "landsat" else (lambda u: u)

    def read(name):
        href = _allowed(item["assets"][src["assets"][name]]["href"])
        # Each thread opens its own handle; rasterio handles are not shared.
        with rasterio.Env(**OPTIONS), rasterio.open(sign(href)) as d:
            t = d.transform
            if d.crs is None or t.b or t.d or not d.crs.is_projected:
                raise SourceProblem("IMAGE_NOT_GEOREFERENCED", "The image has no usable position")
            coarse = source == "sentinel-2" and name in (*gr.COARSE, "scl")
            r = src["ratio"] if coarse else 1
            if abs(t.a - src["px"] * r) > 1e-6:
                raise SourceProblem("RESOLUTION_UNEXPECTED", "The image has another resolution than its description")
            g = window(polygon, d.crs.to_epsg(), src["px"], src["ratio"], (t.c, t.f), (d.height * r, d.width * r))
            a = d.read(1, window=Window(g["col"] // r, g["row"] // r, g["w"] // r, g["h"] // r))
            if a.shape != (g["h"] // r, g["w"] // r):
                raise SourceProblem("DOWNLOAD_INCOMPLETE", "A part of the image is missing")
            return name, a, g, href.split("?")[0]

    from concurrent.futures import ThreadPoolExecutor
    names = list(src["assets"])
    try:
        with ThreadPoolExecutor(4) as pool:
            parts = list(pool.map(read, names))
    except rasterio.errors.RasterioError:
        raise SourceProblem("DOWNLOAD_FAILED", "The image could not be read from the archive") from None
    grids = {json.dumps(g, sort_keys=True) for _, _, g, _ in parts}
    if len(grids) != 1:
        raise SourceProblem("BANDS_DO_NOT_ALIGN", "The bands of the scene lie on different grids")
    year = p["datetime"][:4]
    meta = {**brief(item, source), "sensor": source, "level": "Level-2A surface reflectance" if source == "sentinel-2" else "Level-2 surface reflectance", "collection": src["collection"],
            "grid": {k: v for k, v in parts[0][2].items() if k not in ("col", "row")}, "scale": scale, "offset": offset, "nodata": 0,
            "offset_note": "taken off by the archive" if p.get("earthsearch:boa_offset_applied") else "none in this product" if source == "sentinel-2" else "of Collection 2",
            "sun_elevation": p.get("view:sun_elevation"), "catalogue_url": f"{src['catalogue']}/collections/{src['collection']}/items/{item_id}",
            "bands": {n: {"asset": src["assets"][n], "url": href} for n, _, _, href in parts}, "attribution": src["attribution"].format(year=year), "licence": src["licence"],
            "fetched_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")}
    scene = gr.Scene(meta, {n: a for n, a, _, _ in parts})
    check_offset(scene)
    meta["sha256"] = gr.digest(scene)
    return scene
