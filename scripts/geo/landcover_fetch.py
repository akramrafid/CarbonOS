"""
Reads the Sentinel-2 pixels under the Dynamic World expert labels (protocol: docs/carbonos-v4/p08/evidence/landcover/protocol.json).

    python scripts/geo/landcover_fetch.py dw_expert_consensus_tiles.zip OUTPUT_FOLDER

Writes one .npz per tile (features at 20 m, class, WorldCover class) and a manifest. Research tool, not part of the service.
"""
import csv
import io
import json
import pathlib
import sys
import zipfile
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import rasterio
import rasterio.warp
from rasterio.enums import Resampling
from rasterio.io import MemoryFile
from rasterio.vrt import WarpedVRT
from rasterio.windows import Window

sys.path.insert(0, str(pathlib.Path(__file__).parents[2] / "inference"))
from esg_rag import geo_raster as gr, geo_sources as src  # noqa: E402

CLASS = np.array([0, 1, 2, 3, 4, 5, 3, 6, 7, 0, 0], np.uint8)  # label number -> class of the protocol, 0 is left out
WORLDCOVER = {10: 2, 20: 3, 30: 3, 40: 5, 50: 6, 60: 7, 70: 0, 80: 1, 90: 4, 95: 2, 100: 7}
OPTIONS = dict(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", AWS_NO_SIGN_REQUEST="YES", GDAL_HTTP_MAX_RETRY="3", GDAL_HTTP_RETRY_DELAY="1", GDAL_HTTP_TIMEOUT="30")


def worldcover(epsg, transform, h, w):
    """The 2021 map on the 20 m grid of the tile: the most frequent class."""
    lon, lat = rasterio.warp.transform(f"EPSG:{epsg}", "EPSG:4326", [transform.c + transform.a * w / 2], [transform.f + transform.e * h / 2])
    la, lo = int(np.floor(lat[0] / 3) * 3), int(np.floor(lon[0] / 3) * 3)
    name = f"{'N' if la >= 0 else 'S'}{abs(la):02d}{'E' if lo >= 0 else 'W'}{abs(lo):03d}"
    url = f"https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_{name}_Map.tif"
    with rasterio.open(url) as d, WarpedVRT(d, crs=f"EPSG:{epsg}", transform=transform, width=w, height=h, resampling=Resampling.mode) as v:
        raw = v.read(1)
    out = np.zeros(raw.shape, np.uint8)
    for k, c in WORLDCOVER.items():
        out[raw == k] = c
    return out


def tile(job):
    name, index, label = job
    target = OUT / f"{name}.npz"
    if target.exists():
        return {"tile": name, "state": "ok"}
    day, _, square = index.split("_")
    grid = f"MGRS-{int(square[1:3])}{square[3:]}"
    try:
        with MemoryFile(label) as m, m.open() as d:
            y, t, epsg = d.read(1), d.transform, d.crs.to_epsg()
        iso = f"{day[:4]}-{day[4:6]}-{day[6:8]}"
        found = src.ask(src.SOURCES["sentinel-2"]["catalogue"] + "/search", {"collections": ["sentinel-2-l2a"], "datetime": f"{iso}T00:00:00Z/{iso}T23:59:59Z", "limit": 10,
                        "query": {"grid:code": {"eq": grid}}}).get("features", [])
        if not found:
            return {"tile": name, "state": "no scene in the archive"}
        item = max(found, key=lambda f: (f["properties"].get("s2:processing_baseline", ""), f["properties"].get("updated", "")))
        scale, offset = src.offset_of(item)
        with rasterio.Env(**OPTIONS):
            def band(k, r):
                with rasterio.open(item["assets"][k]["href"]) as d:
                    if d.crs.to_epsg() != epsg:
                        raise ValueError("another projection")
                    col, row = (t.c - d.transform.c) / 10, (d.transform.f - t.f) / 10
                    if abs(col - round(col)) > 0.01 or abs(row - round(row)) > 0.01:
                        raise ValueError("label grid is not on the image grid")
                    col, row = round(col), round(row)
                    c0, r0 = -(-col // 2), -(-row // 2)          # first whole 20 m pixel inside the label
                    n = (min(y.shape) - 2) // 2
                    a = d.read(1, window=Window(c0 * 2 // r, r0 * 2 // r, n * 2 // r, n * 2 // r))
                    if a.shape != (n * 2 // r,) * 2:
                        raise ValueError("tile reaches over the edge of the image")
                    return a, (c0 * 2 - col, r0 * 2 - row, n, d.transform)
            bands = {}
            for k in (*gr.FINE, *gr.COARSE, "scl"):
                bands[k], (dx, dy, n, _) = band(k, 1 if k in gr.FINE else 2)
            corner = rasterio.Affine(20, 0, t.c + dx * 10, 0, -20, t.f - dy * 10)
            wc = worldcover(epsg, corner, n, n)
        scene = gr.Scene({"sensor": "sentinel-2", "grid": {"px": 10, "ratio": 2, "x0": corner.c, "y0": corner.f, "w": 2 * n, "h": 2 * n, "epsg": epsg}, "scale": scale, "offset": offset, "nodata": 0}, bands)
        x = np.stack([gr.average(gr.reflectance(scene, k), 2) if k in gr.FINE else gr.reflectance(scene, k) for k in (*gr.FINE, *gr.COARSE)], -1)
        lab = CLASS[np.minimum(y, 10)][dy:dy + 2 * n, dx:dx + 2 * n].reshape(n, 2, n, 2).transpose(0, 2, 1, 3).reshape(n, n, 4)
        votes = np.stack([(lab == c).sum(-1) for c in range(8)], -1)
        best = votes[..., 1:].argmax(-1) + 1
        cls = np.where(votes[..., 1:].max(-1) >= 3, best, 0).astype(np.uint8)
        cls[~np.isin(gr.quality(scene), gr.USABLE) | ~np.isfinite(x).all(-1)] = 0
        np.savez_compressed(target, x=x.astype(np.float32), y=cls, wc=wc)
        return {"tile": name, "state": "ok", "item": item["id"], "baseline": item["properties"].get("s2:processing_baseline"), "labelled": int((cls > 0).sum())}
    except Exception as e:
        return {"tile": name, "state": f"left out: {type(e).__name__}: {str(e)[:120]}"}


if __name__ == "__main__":
    OUT = pathlib.Path(sys.argv[2])
    OUT.mkdir(parents=True, exist_ok=True)
    z = zipfile.ZipFile(sys.argv[1])
    meta = csv.DictReader(io.StringIO(z.read("dw_test/meta.csv").decode()))
    jobs = []
    for r in meta:
        lat = float(r["filename"][3:].rsplit("-", 1)[0].split("_")[1].replace("p", "."))
        if -36 <= lat <= 36:
            jobs.append((r["filename"], r["s2_l2a_system_index"], z.read(f"dw_test/{r['filename']}.tif")))
    with ThreadPoolExecutor(12) as pool:
        rows = list(pool.map(tile, jobs))
    old = {r["tile"]: r for r in json.loads((OUT / "manifest.json").read_text())} if (OUT / "manifest.json").exists() else {}
    rows = [r if "item" in r or r["state"] != "ok" else old.get(r["tile"], r) for r in rows]
    (OUT / "manifest.json").write_text(json.dumps(rows, indent=1))
    print(len(rows), "tiles,", sum(r["state"] == "ok" for r in rows), "read;", sorted({r["state"] for r in rows if r["state"] != "ok"})[:8])
