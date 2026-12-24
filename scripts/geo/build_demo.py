"""
Builds the offline package of genuine public scenes for the demonstration (network; run by a developer, never by the service).

    python scripts/geo/build_demo.py list            clear dry-season scenes of the demonstration coast
    python scripts/geo/build_demo.py build ID ...    reads the scenes and writes inference/esg_rag/geo_demo/
"""
import datetime as dt
import hashlib
import json
import pathlib
import sys
from concurrent.futures import ThreadPoolExecutor

ROOT = pathlib.Path(__file__).parents[2]
sys.path.insert(0, str(ROOT / "inference"))
from esg_rag import geo_raster as gr, geo_shapes as gs, geo_sources as src  # noqa: E402

OUT = ROOT / "inference/esg_rag/geo_demo"
W, S, E, N = 89.780, 21.842, 89.820, 21.878
AREA = {"type": "Polygon", "coordinates": [[[W, S], [E, S], [E, N], [W, N], [W, S]]]}
POLYGON = gs.read(AREA)

if sys.argv[1] == "list":
    for source, years in (("sentinel-2", range(2017, 2027)), ("landsat", (2001, 2006, 2011, 2016))):
        for y in years:
            for f in src.search(POLYGON, source, dt.date(y - 1, 11, 15), dt.date(y, 2, 28), 5)[:4]:
                print(f["item_id"], f["datetime"][:16], f["cloud_cover_scene"], f["platform"])
    for f in src.search(POLYGON, "sentinel-2", dt.date(2024, 6, 1), dt.date(2024, 9, 30), 80)[:6]:
        print("monsoon", f["item_id"], f["datetime"][:16], f["cloud_cover_scene"])
else:
    OUT.mkdir(exist_ok=True)
    job = lambda i: src.fetch_worldcover(POLYGON) if i == "worldcover" else src.fetch(POLYGON, "landsat" if i.startswith("L") else "sentinel-2", i)
    with ThreadPoolExecutor(3) as pool:
        scenes = list(pool.map(job, sys.argv[2:]))
    files = []
    for s in scenes:
        raw = gr.pack(s)
        name = f"{s.meta['item_id']}.npz"
        (OUT / name).write_bytes(raw)
        q = gr.summary(gr.index(s, "ndvi"), gr.shares(gs.project(POLYGON, s.meta["grid"]["epsg"]), s.meta["grid"]), s.meta["grid"], gs.area_ha(POLYGON)) if s.meta["sensor"] != "worldcover" else {}
        files.append({"file": name, "sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw), "item_id": s.meta["item_id"], "datetime": s.meta["datetime"], "source": s.meta["source"]})
        print(name, len(raw), {k: q.get(k) for k in ("valid_share", "mean")})
    (OUT / "manifest.json").write_text(json.dumps({
        "notice": "Genuine public satellite observations of a public coast in the Sundarbans, stored for use without a network. The place is an example: no company, project, farmer or government body takes part.",
        "title": "Katka coast, Sundarbans", "title_bn": "কটকা উপকূল, সুন্দরবন", "area": AREA, "files": sorted(files, key=lambda f: f["datetime"])}, ensure_ascii=False, indent=1) + "\n")
    print(sum(f["bytes"] for f in files))
