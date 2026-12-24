"""Plants one error at a time into a copy of the Earth Observatory's calculations and rules, and checks that the tests notice it.

    .venv/bin/python tests/validation/geo_planted.py     (about two minutes with four at a time; the working copy is not touched)
"""
import os
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REAL, SMALL = "test_esg_p08_reference.OnRealScenes", ["test_esg_p08_reference.MadeToMislead", "test_esg_p08_reference.TreesAndCarbon", "test_esg_p08_reference.MatchedPlots"]
API = "test_esg_p08_geo"
PLANTED = [  # file, right, wrong, what it would mean, where it should be noticed
    ("geo_shapes.py", "[0] for p in parts) / 1e4", "[0] for p in parts) / 1e4 * 1.0005", "every area 0.05 % too large", REAL),
    ("geo_shapes.py", "elif shared / min(own, size) > 0.01:", "elif shared / min(own, size) > 0.9:", "a quarter of the land given twice would pass", SMALL),
    ("geo_raster.py", "out[edge] = shapely.area(shapely.intersection(polygon, boxes[edge])) / px ** 2", "out[edge] = 1.0", "every pixel on the edge counted whole", REAL),
    ("geo_raster.py", "* scale + offset", "* scale", "the brightness offset of the product ignored", SMALL),
    ("geo_raster.py", "out[(dn == scene.meta[\"nodata\"]) | ", "out[", "missing light read as black", SMALL),
    ("geo_raster.py", "VALID, CLOUD, CLOUD, CLOUD, SNOW]", "VALID, CLOUD, CLOUD, VALID, SNOW]", "thin cloud used as clear ground", SMALL),
    ("geo_raster.py", "blue - 0.5 * red - 0.08 > 0", "blue - 0.5 * red - 0.08 > 9", "clouds the product missed used as ground", SMALL),
    ("geo_raster.py", "& (evi2 < 0.1)", "", "forest under haze taken for water", REAL),
    ("geo_raster.py", "out[near & np.isin(out, USABLE)] = NEAR_CLOUD", "pass", "the border of clouds used", REAL),
    ("geo_raster.py", "out = np.where(first == second, first, NOT_CONFIRMED).astype(np.int8)", "out = first.astype(np.int8)", "a second date would confirm everything", REAL),
    ("geo_raster.py", "shift = float(np.median(delta[land]))", "shift = 0.0", "haze over everything would be a loss", SMALL),
    ("geo_raster.py", "1.4826 * np.median", "np.median", "the spread too small", REAL),
    ("geo_raster.py", "keep[1:] = stats[1:, cv2.CC_STAT_AREA] >= min_pixels", "keep[1:] = True", "single pixels reported as change", SMALL),
    ("geo_raster.py", "connectivity=8", "connectivity=4", "groups that touch at a corner split", REAL),
    ("geo_raster.py", "land = seen & ~was & ~now", "land = seen", "the index of plants read over water", REAL),
    ("geo_raster.py", "(LOSS, land & (moved <= -threshold)), (GAIN, land & (moved >= threshold))", "(GAIN, land & (moved <= -threshold)), (LOSS, land & (moved >= threshold))", "loss and gain exchanged", SMALL),
    ("geo_raster.py", "mean=mean, sd=", "mean=float(v.mean()), sd=", "pixels on the edge weigh as much as whole ones", REAL),
    ("geo_raster.py", "reshape(h // ratio, ratio, w // ratio, ratio).mean((1, 3))", "reshape(h // ratio, ratio, w // ratio, ratio)[:, 0, :, 0]", "one pixel of four stands for all", REAL),
    ("geo_raster.py", '"bands": ("nir08", "swir22")', '"bands": ("nir08", "swir16")', "the burn index from the wrong band", SMALL),
    ("geo_service.py", "share = _inside(site, polygon, loaded[0], coarse)", "share = np.ones(classes.shape)", "land outside the site counted", REAL),
    ("geo_service.py", "MIN_VALID and s[\"pixels\"] >= 5", "0 and s[\"pixels\"] >= 5", "a cloudy date would get an average", API),
    ("geo_service.py", "gr.upscale(wet, 1 if coarse else scene.ratio) == 0", "gr.upscale(wet, 1 if coarse else scene.ratio) <= 1", "open water in the average of the land", REAL),
    ("geo_service.py", "if len({s.meta[\"source\"] for s in loaded}) > 1:", "if False:", "two satellites compared pixel by pixel", API),
    ("geo_service.py", "if sha(c) != row.content_sha256:", "if False:", "a damaged record would pass", API),
    ("geo_biomass.py", "CO2_PER_C = 44.0 / 12.0", "CO2_PER_C = 3.6", "a rounded ratio of carbon to CO2", SMALL),
    ("geo_biomass.py", "(wood_density or 0.001) * 1000", "(wood_density or 0.001)", "density in the wrong unit", SMALL),
    ("geo_biomass.py", "total += kg / 1000 / part[0][\"area_ha\"]", "total += kg / 1000 / design[-1][\"area_ha\"]", "small trees counted for the large circle", SMALL),
    ("geo_biomass.py", "half = t_value(n - 1) * sd / math.sqrt(n)", "half = 1.96 * sd / math.sqrt(n)", "an interval too narrow for few plots", SMALL),
    ("geo_biomass.py", "a * a + b * b - 2 * rho * a * b", "a * a + b * b", "errors that move together ignored", SMALL),
    ("geo_biomass.py", "a * a + b * b - 2 * rho * a * b", "a * a + b * b + 2 * rho * a * b", "the correlation with the wrong sign", SMALL),
    ("geo_biomass.py", "return _refuse(\"CARBON_FRACTION_MISSING\")", "c = p[\"dry_matter_t\"] * 0.47", "a carbon fraction nobody gave", SMALL),
    ("geo_biomass.py", "missing.append(name)", "pass", "pools without an estimate not named", SMALL),
    ("geo_matching.py", "MAX_SDM, Z_LIMIT, MAX_KM = 30, 0.25,", "MAX_SDM, Z_LIMIT, MAX_KM = 30, 99,", "plots that do not fit accepted", SMALL),
    ("geo_matching.py", "weight = (1 / near) / (1 / near).sum(1, keepdims=True)", "weight = np.full(near.shape, 1 / k)", "near and far controls weigh the same", SMALL),
    ("geo_matching.py", "chosen = _assign(np.repeat(cost, k, 0)).reshape(len(project), k)", "chosen = np.argsort(cost, 1)[:, :k]", "a control used twice", SMALL),
    ("geo_matching.py", "z = (b_p - b_c) / math.hypot(se_p, se_c)", "z = (b_p - b_c) / (se_p + se_c)", "the test of two slopes", SMALL),
    ("geo_matching.py", "project.var(0, ddof=1) + spread", "project.var(0) + spread", "the spread of the project plots", SMALL),
    ("geo_gate.py", "\"NOT_CREDITABLE\"", "\"CREDITABLE\"", "the service would promise a credit", API),
]


def noticed(case):
    name, right, wrong, _, where = case
    source = (ROOT / "inference/esg_rag" / name).read_text(encoding="utf-8")
    assert source.count(right) >= 1, f"{name}: {right!r} is not there any more"
    with tempfile.TemporaryDirectory() as d:
        (Path(d) / "inference").mkdir()
        linked = ("demo_fixture", "geo_demo")
        shutil.copytree(ROOT / "inference/esg_rag", Path(d) / "inference/esg_rag", ignore=shutil.ignore_patterns("__pycache__", *linked, "*.pdf", "chroma*"))
        for p in (ROOT / "inference").iterdir():
            if p.name not in ("esg_rag", "__pycache__"):
                (Path(d) / "inference" / p.name).symlink_to(p)
        for p in linked:
            (Path(d) / "inference/esg_rag" / p).symlink_to(ROOT / "inference/esg_rag" / p)
        shutil.copytree(ROOT / "tests/validation", Path(d) / "tests/validation", ignore=shutil.ignore_patterns("__pycache__"))
        for t in (ROOT / "tests").glob("*.py"):
            shutil.copy(t, Path(d) / "tests")
        (Path(d) / "docs").symlink_to(ROOT / "docs")
        (Path(d) / "inference/esg_rag" / name).write_text(source.replace(right, wrong), encoding="utf-8")
        run = subprocess.run([sys.executable, "-W", "ignore", "-m", "unittest", "-f", *(where if isinstance(where, list) else [where])], cwd=Path(d) / "tests", capture_output=True, text=True,
                             env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "OMP_NUM_THREADS": "1"})
        return run.returncode != 0 and "FAILED (failures=1" in run.stderr or "FAILED (errors=1" in run.stderr, run.stderr[-600:]


if __name__ == "__main__":
    with ThreadPoolExecutor(4) as pool:
        for where in (REAL, SMALL, API):  # the copy itself must be sound
            found, tail = noticed(("geo_raster.py", "METHOD = ", "METHOD = ", "", where))
            assert not found and tail.rstrip().endswith("OK"), tail
        results = list(pool.map(noticed, PLANTED))
    for case, (ok, tail) in zip(PLANTED, results):
        print("noticed" if ok else "MISSED ", case[0], "-", case[3], "" if ok else "\n" + tail)
    print(f"{sum(ok for ok, _ in results)} of {len(PLANTED)} planted errors noticed")
    sys.exit(not all(ok for ok, _ in results))
