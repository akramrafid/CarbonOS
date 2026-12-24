"""
From sensor numbers to reflectance, masks, indices and change. Arrays only: no database, no network, no clock.

Rules that keep the figures honest:
* The offset of newer Sentinel-2 products is taken off once. The catalogue states an offset and also says whether it is already gone.
* Bands of 20 m are never made finer. An index that needs one is worked out at 20 m, with the 10 m bands averaged.
* A pixel without a valid value is missing. It is never zero and never filled in.
* Hectares come from the share of each pixel inside the parcel, scaled to the area on the ellipsoid.
"""
import hashlib
import io
import json
from dataclasses import dataclass

import cv2
import numpy as np
import shapely

FORMAT = "carbonos-scene-1"
METHOD = "geo-raster-1.2"  # goes into every stored result; a change of any rule below needs a new number
FINE, COARSE = ("blue", "green", "red", "nir"), ("nir08", "swir16", "swir22")
VALID, WATER, CLOUD, SHADOW, SNOW, NO_DATA, NEAR_CLOUD = range(7)
MASK_NAMES = ("VALID", "WATER", "CLOUD", "SHADOW", "SNOW", "NO_DATA", "NEAR_CLOUD")
USABLE = (VALID, WATER)
# Sentinel-2 scene classification: 0 no data, 1 defective, 2 dark, 3 cloud shadow, 4 vegetation, 5 bare, 6 water,
# 7 unclassified, 8 and 9 cloud, 10 thin cirrus, 11 snow. Dark ground is kept: wet mangrove and mud often fall in it.
SCL = np.array([NO_DATA, NO_DATA, VALID, SHADOW, VALID, VALID, WATER, VALID, CLOUD, CLOUD, CLOUD, SNOW], dtype=np.uint8)
# Landsat Collection 2 pixel quality, bit numbers.
QA_FILL, QA_DILATED, QA_CIRRUS, QA_CLOUD, QA_SHADOW, QA_SNOW, QA_WATER = 0, 1, 2, 3, 4, 5, 7
INDICES = {
    "ndvi": {"bands": ("nir", "red"), "coarse": False, "formula": "(NIR - red) / (NIR + red)", "source": "Rouse et al. 1974"},
    "evi2": {"bands": ("nir", "red"), "coarse": False, "formula": "2.5 (NIR - red) / (NIR + 2.4 red + 1)", "source": "Jiang et al. 2008"},
    "ndwi": {"bands": ("green", "nir"), "coarse": False, "formula": "(green - NIR) / (green + NIR)", "source": "McFeeters 1996"},
    "mndwi": {"bands": ("green", "swir16"), "coarse": True, "formula": "(green - SWIR1) / (green + SWIR1)", "source": "Xu 2006"},
    "ndmi": {"bands": ("nir08", "swir16"), "coarse": True, "formula": "(NIR - SWIR1) / (NIR + SWIR1)", "source": "Gao 1996, as applied to these bands"},
    "nbr": {"bands": ("nir08", "swir22"), "coarse": True, "formula": "(NIR - SWIR2) / (NIR + SWIR2)", "source": "Key and Benson 2006"},
}


@dataclass
class Scene:
    """One dated observation of one window. `bands` hold the numbers as delivered; `meta` says how to read them."""
    meta: dict
    bands: dict

    @property
    def px(self):
        return self.meta["grid"]["px"]

    @property
    def ratio(self):
        return self.meta["grid"]["ratio"]  # how many fine pixels lie along one coarse pixel: 2 for Sentinel-2, 1 for Landsat

    @property
    def shape(self):
        return self.bands["red"].shape


# --- storage ------------------------------------------------------------------------------------------------

def digest(scene) -> str:
    """Hash of the delivered numbers, their order and the grid. Independent of how the file was compressed."""
    h = hashlib.sha256(json.dumps(scene.meta["grid"], sort_keys=True).encode())
    for name in sorted(scene.bands):
        band = scene.bands[name]
        h.update(f"{name}:{band.dtype.str}:{band.shape}".encode())
        h.update(np.ascontiguousarray(band).tobytes())
    return h.hexdigest()


def pack(scene) -> bytes:
    buffer = io.BytesIO()
    meta = np.frombuffer(json.dumps({**scene.meta, "format": FORMAT}, sort_keys=True).encode(), dtype=np.uint8)
    np.savez_compressed(buffer, meta=meta, **scene.bands)
    return buffer.getvalue()


def unpack(data: bytes) -> Scene:
    """The scene in a stored file, or ValueError: a damaged or foreign file is never half read."""
    try:
        with np.load(io.BytesIO(data), allow_pickle=False) as z:
            meta = json.loads(z["meta"].tobytes())
            bands = {k: z[k] for k in z.files if k != "meta"}
    except Exception as e:
        raise ValueError("The stored scene cannot be read") from e
    if meta.get("format") != FORMAT or meta.get("sha256") != digest(Scene(meta, bands)):
        raise ValueError("The stored scene was changed or is damaged")
    return Scene(meta, bands)


# --- reading the numbers ------------------------------------------------------------------------------------

def upscale(a, ratio):
    """Repeats a coarse pixel over the fine grid. For masks and classes only: it adds no detail."""
    return a if ratio == 1 else np.repeat(np.repeat(a, ratio, 0), ratio, 1)


def average(a, ratio):
    """Mean of the fine pixels in each coarse pixel; missing if any of them is missing."""
    if ratio == 1:
        return a
    h, w = a.shape
    return a.reshape(h // ratio, ratio, w // ratio, ratio).mean((1, 3))


def quality(scene, buffer_px=2, haze=True) -> np.ndarray:
    """
    Class of each coarse pixel. Around cloud and shadow a border of `buffer_px` pixels is left out as well.

    The Sentinel-2 classification misses whole clouds at times (seen on S2B_45QYE_20231212, where they are marked as bare ground).
    Usable pixels that are too blue for clear ground are therefore cloud as well: blue - 0.5 red - 0.08 > 0, the haze test of Zhu and
    Woodcock 2012. It was made for light at the top of the atmosphere and is used here on surface light. Bright sand passes it.
    """
    if scene.meta["sensor"] == "sentinel-2":
        scl = scene.bands["scl"]
        out = SCL[np.minimum(scl, 11)]
        out[scl > 11] = NO_DATA
        if haze:
            blue, red = (average(reflectance(scene, n), scene.ratio) for n in ("blue", "red"))
            with np.errstate(invalid="ignore"):
                out[(blue - 0.5 * red - 0.08 > 0) & np.isin(out, USABLE)] = CLOUD
    else:
        qa = scene.bands["qa"].astype(np.uint32)
        bit = lambda n: (qa >> n) & 1 == 1
        out = np.full(qa.shape, VALID, np.uint8)
        for bits, value in (((QA_WATER,), WATER), ((QA_SNOW,), SNOW), ((QA_SHADOW,), SHADOW), ((QA_CLOUD, QA_CIRRUS, QA_DILATED), CLOUD), ((QA_FILL,), NO_DATA)):
            for b in bits:
                out[bit(b)] = value
    if buffer_px:
        near = cv2.dilate(np.isin(out, (CLOUD, SHADOW)).astype(np.uint8), np.ones((2 * buffer_px + 1,) * 2, np.uint8)) > 0
        out[near & np.isin(out, USABLE)] = NEAR_CLOUD
    return out


def reflectance(scene, band) -> np.ndarray:
    """Surface reflectance as a share, missing where the sensor delivered nothing. No quality mask yet."""
    dn = scene.bands[band]
    scale, offset = scene.meta["scale"], scene.meta["offset"]
    out = dn.astype(np.float32) * scale + offset
    out[(dn == scene.meta["nodata"]) | (out < -0.05) | (out > 1.6)] = np.nan
    return np.maximum(out, 0.0, out=out)


def index(scene, name, mask=None) -> np.ndarray:
    """An index on its own grid (10 m or 20 m for Sentinel-2), missing outside usable pixels."""
    spec = INDICES[name]
    mask = quality(scene) if mask is None else mask
    usable = np.isin(mask, USABLE)
    ratio = scene.ratio
    a, b = (reflectance(scene, band) for band in spec["bands"])
    if spec["coarse"]:
        a, b = (average(v, ratio) if band in FINE else v for v, band in zip((a, b), spec["bands"]))
    else:
        usable = upscale(usable, ratio)
    with np.errstate(divide="ignore", invalid="ignore"):
        out = 2.5 * (a - b) / (a + 2.4 * b + 1) if name == "evi2" else (a - b) / (a + b)
    out[~usable | ~np.isfinite(out)] = np.nan
    return out


# --- the parcel on the grid -------------------------------------------------------------------------------

def shares(polygon, grid, coarse=False) -> np.ndarray:
    """Share of each pixel that lies inside the projected polygon, exact at the edge."""
    ratio = grid["ratio"] if coarse else 1
    px, h, w = grid["px"] * ratio, grid["h"] // ratio, grid["w"] // ratio
    xs = grid["x0"] + px * np.arange(w)
    ys = grid["y0"] - px * np.arange(h)
    left, top = np.meshgrid(xs, ys)
    boxes = shapely.box(left, top - px, left + px, top)
    shapely.prepare(polygon)
    out = shapely.contains(polygon, boxes).astype(np.float64)
    edge = (out == 0) & shapely.intersects(polygon, boxes)
    out[edge] = shapely.area(shapely.intersection(polygon, boxes[edge])) / px ** 2
    return out


def summary(values, share, grid, true_ha, coarse=False) -> dict:
    """Weighted figures of one layer inside the parcel. Without a valid pixel every figure is None."""
    px = grid["px"] * (grid["ratio"] if coarse else 1)
    seen = np.isfinite(values) & (share > 0)
    total, valid = share.sum(), share[seen].sum()
    out = {"resolution_m": px, "pixels": round(float(valid), 1), "valid_share": float(valid / total) if total else 0.0,
           "observed_ha": float(valid / total * true_ha) if total else 0.0, "mean": None, "sd": None, "p10": None, "p50": None, "p90": None}
    if valid > 0:
        v, s = values[seen].astype(np.float64), share[seen]
        order = np.argsort(v)
        v, s = v[order], s[order]
        mean = float((v * s).sum() / valid)
        at = (np.cumsum(s) - s / 2) / valid
        out.update(mean=mean, sd=float(np.sqrt((s * (v - mean) ** 2).sum() / valid)), **{f"p{q}": float(np.interp(q / 100, at, v)) for q in (10, 50, 90)})
    return out


def class_hectares(classes, share, true_ha, names) -> dict:
    """Hectares of each class in the parcel. They add up to the area of the parcel."""
    total = share.sum()
    return {n: float(share[classes == i].sum() / total * true_ha) if total else 0.0 for i, n in enumerate(names)}


# --- change ---------------------------------------------------------------------------------------------------

LOSS, STEADY, GAIN, WATER_BOTH, TO_WATER, TO_LAND, NOT_CONFIRMED, UNKNOWN = -1, 0, 1, 2, 3, 4, 5, 9
CHANGE_NAMES = {LOSS: "LOSS", STEADY: "STEADY", GAIN: "GAIN", WATER_BOTH: "WATER_BOTH", TO_WATER: "TO_WATER", TO_LAND: "TO_LAND", NOT_CONFIRMED: "NOT_CONFIRMED", UNKNOWN: "UNKNOWN"}


def season_gap(first, second) -> int:
    """Days between two dates within the year, the short way round."""
    gap = abs(first.timetuple().tm_yday - second.timetuple().tm_yday)
    return min(gap, 365 - gap)


def water(scene, mask=None) -> np.ndarray:
    """
    Open water on the coarse grid: 1 water, 0 land, missing where unseen. The tide at the moment counts.

    Rule of Zou et al. 2018: (MNDWI > NDVI or MNDWI > EVI) and EVI < 0.1, with EVI2 in the place of EVI. MNDWI > 0 alone, used before,
    takes dark forest under thin haze for water (S2 scene of 2025-12-01, western Sundarbans: 58 % of the forest).
    """
    mask = quality(scene) if mask is None else mask
    red, nir = (average(reflectance(scene, n), scene.ratio) for n in ("red", "nir"))
    wet = index(scene, "mndwi", mask)
    with np.errstate(divide="ignore", invalid="ignore"):
        ndvi, evi2 = (nir - red) / (nir + red), 2.5 * (nir - red) / (nir + 2.4 * red + 1)
        out = ((wet > ndvi) | (wet > evi2)) & (evi2 < 0.1)
    return np.where(np.isfinite(wet) & np.isfinite(ndvi), out.astype(np.float32), np.nan)


def _patches(hit, min_pixels):
    n, labels, stats, _ = cv2.connectedComponentsWithStats(hit.astype(np.uint8), connectivity=8)
    keep = np.zeros(n, bool)
    keep[1:] = stats[1:, cv2.CC_STAT_AREA] >= min_pixels
    return keep[labels]


FLOOR = 0.15  # smallest difference of an index that counts, own choice


def change(before, after, water_before=None, water_after=None, floor=FLOOR, sigmas=3.0, min_pixels=5) -> dict:
    """
    Where an index changed by more than the two scenes differ anyway, and where land and open water changed places.

    The shift common to all land (light, haze, season) is measured with the median and the spread with the median absolute
    deviation. A pixel is a candidate if its difference lies outside `sigmas` spreads and is larger than `floor`. Groups smaller
    than `min_pixels` are left out. Over open water an index of plants means nothing, so water is kept apart. A candidate is
    something to look at, not a cause.
    """
    seen = np.isfinite(before) & np.isfinite(after)
    wet = lambda w: np.zeros(before.shape, bool) if w is None else np.nan_to_num(w, nan=0) > 0
    for w in (water_before, water_after):
        if w is not None:
            seen &= np.isfinite(w)
    was, now = wet(water_before), wet(water_after)
    land = seen & ~was & ~now
    delta = np.where(land, after - before, np.nan).astype(np.float32)
    out = np.full(delta.shape, UNKNOWN, np.int8)
    result = {"delta": delta, "classes": out, "shift": None, "spread": None, "threshold": None, "compared": int(seen.sum())}
    if land.sum() < 100:
        return result
    shift = float(np.median(delta[land]))
    spread = float(1.4826 * np.median(np.abs(delta[land] - shift)))
    threshold = max(floor, sigmas * spread)
    moved = np.nan_to_num(delta - shift, nan=0.0)
    out[seen] = STEADY
    out[seen & was & now] = WATER_BOTH
    for value, hit in ((LOSS, land & (moved <= -threshold)), (GAIN, land & (moved >= threshold)), (TO_WATER, seen & ~was & now), (TO_LAND, seen & was & ~now)):
        out[_patches(hit, min_pixels)] = value
    return {**result, "shift": shift, "spread": spread, "threshold": threshold}


def seen_twice(first, second) -> np.ndarray:
    """Candidates that a second later scene shows as well. Others are not confirmed; what one of the two cannot judge is unknown."""
    out = np.where(first == second, first, NOT_CONFIRMED).astype(np.int8)
    out[(first == UNKNOWN) | (second == UNKNOWN)] = UNKNOWN
    calm = np.isin(first, (STEADY, WATER_BOTH)) & (first != second) & (second != UNKNOWN)
    out[calm] = first[calm]  # no candidate in the scene that is asked about
    return out


def composite(layers) -> tuple:
    """Median over several scenes on one grid, and how many scenes each pixel has."""
    stack = np.stack(layers)
    count = np.isfinite(stack).sum(0)
    out = np.full(stack.shape[1:], np.nan, np.float32)
    seen = count > 0
    if seen.any():
        out[seen] = np.nanmedian(stack[:, seen], axis=0)
    return out, count
