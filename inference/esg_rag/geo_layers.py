"""
Pictures of layers for the map: PNG on the grid of the sensor, with the four corners in degrees. For looking only.

Nothing is resampled here and no figure is read from a picture. A pixel without a value is hatched, never coloured as zero.
"""
import cv2
import numpy as np
from pyproj import Transformer

from . import geo_raster as gr

INDEX_STOPS = {  # value, colour; steps between are mixed
    "plants": [(-0.1, "#7a5230"), (0.1, "#c9a66b"), (0.3, "#e6dfa0"), (0.5, "#8fbf6a"), (0.7, "#3f8f4f"), (0.9, "#0f5132")],
    "water": [(-0.6, "#8c6d46"), (-0.3, "#cdb68b"), (0.0, "#eef0ea"), (0.3, "#6fb1c9"), (0.6, "#1f6f9e"), (0.9, "#0b3d66")]}
SCALE_OF = {"ndvi": "plants", "evi2": "plants", "ndmi": "plants", "nbr": "plants", "ndwi": "water", "mndwi": "water"}
QUALITY_COLOURS = {"VALID": None, "WATER": "#3f86b8", "CLOUD": "#f2f2f2", "SHADOW": "#3d3a52", "SNOW": "#bfe6f2", "NO_DATA": None, "NEAR_CLOUD": "#b9b4a8"}
# every pair differs by at least 8 (OKLab x 100) also for red-green blindness
CHANGE_COLOURS = {gr.LOSS: "#d95926", gr.GAIN: "#1baf7a", gr.TO_WATER: "#2a78d6", gr.TO_LAND: "#eda100", gr.NOT_CONFIRMED: "#5a5a66"}
COVER = {  # ESA WorldCover number: name, colour of the published legend
    10: ("TREES", "#006400"), 20: ("SHRUBLAND", "#ffbb22"), 30: ("GRASSLAND", "#ffff4c"), 40: ("CROPLAND", "#f096ff"), 50: ("BUILT", "#fa0000"), 60: ("BARE", "#b4b4b4"),
    70: ("SNOW", "#f0f0f0"), 80: ("WATER", "#0064c8"), 90: ("WETLAND", "#0096a0"), 95: ("MANGROVES", "#00cf75"), 100: ("MOSS", "#fae6a0")}
OPTICAL = ("true_colour", "false_colour", *gr.INDICES, "quality")


def rgb(colour):
    return tuple(int(colour[i:i + 2], 16) for i in (1, 3, 5))


def corners(grid) -> list:
    """Upper left, upper right, lower right, lower left, in longitude and latitude."""
    w, h = grid["w"] * grid["px"], grid["h"] * grid["px"]
    x, y = [grid["x0"], grid["x0"] + w, grid["x0"] + w, grid["x0"]], [grid["y0"], grid["y0"], grid["y0"] - h, grid["y0"] - h]
    lon, lat = (x, y) if grid["epsg"] == 4326 else Transformer.from_crs(grid["epsg"], 4326, always_xy=True).transform(x, y)
    return [[round(float(a), 7), round(float(b), 7)] for a, b in zip(lon, lat)]


def _hatch(out, missing):
    yy, xx = np.indices(missing.shape)
    line = missing & ((xx + yy) % 6 < 2)
    out[missing] = (128, 128, 128, 40)
    out[line] = (128, 128, 128, 200)


def _paint(classes, colours):
    out = np.zeros((*classes.shape, 4), np.uint8)
    for value, colour in colours.items():
        if colour:
            out[classes == value] = (*rgb(colour), 255)
    return out


def picture(scene, layer) -> np.ndarray:
    """RGBA of one layer. ValueError for a layer this scene does not have."""
    if scene.meta["sensor"] == "worldcover":
        if layer != "land_cover":
            raise ValueError("LAYER_NOT_IN_SCENE")
        out = _paint(scene.bands["classes"], {k: c for k, (_, c) in COVER.items()})
        _hatch(out, ~np.isin(scene.bands["classes"], list(COVER)))
        return out
    if layer in ("true_colour", "false_colour"):
        names, top = (("red", "green", "blue"), 0.20) if layer == "true_colour" else (("nir", "red", "green"), 0.40)
        v = np.stack([gr.reflectance(scene, n) for n in names], -1)
        missing = ~np.isfinite(v).all(-1)
        tone = np.clip(np.nan_to_num(v) / np.array([top, top if layer == "true_colour" else 0.2, 0.2], np.float32), 0, 1) ** 0.75
        out = np.dstack([(tone * 255).astype(np.uint8), np.full(missing.shape, 255, np.uint8)])
        _hatch(out, missing)
        return out
    if layer == "quality":
        q = gr.quality(scene)
        out = _paint(q, {i: QUALITY_COLOURS[n] for i, n in enumerate(gr.MASK_NAMES)})
        _hatch(out, q == gr.NO_DATA)
        return out
    if layer in gr.INDICES:
        v = gr.index(scene, layer)
        stops = INDEX_STOPS[SCALE_OF[layer]]
        at = [s for s, _ in stops]
        seen = np.isfinite(v)
        out = np.zeros((*v.shape, 4), np.uint8)
        for c in range(3):
            out[..., c] = np.interp(np.where(seen, v, 0), at, [rgb(k)[c] for _, k in stops]).astype(np.uint8)
        out[..., 3] = 255
        _hatch(out, ~seen)
        return out
    raise ValueError("LAYER_NOT_IN_SCENE")


def change_picture(classes) -> np.ndarray:
    out = _paint(classes, CHANGE_COLOURS)
    _hatch(out, classes == gr.UNKNOWN)
    return out


PHOTOS = ("true_colour", "false_colour")


def encode(rgba, photo=False) -> tuple:
    """(bytes, media type). A layer whose colours stand for values keeps every pixel. A photo is only looked at: a twelfth of the size, and
    on average less than 1 percent away from the exact colour. No figure is ever read from either."""
    kind, options = ("webp", [cv2.IMWRITE_WEBP_QUALITY, 90]) if photo else ("png", [cv2.IMWRITE_PNG_COMPRESSION, 4])
    ok, data = cv2.imencode("." + kind, cv2.cvtColor(rgba, cv2.COLOR_RGBA2BGRA), options)
    if not ok:
        raise ValueError("PICTURE_FAILED")
    return data.tobytes(), f"image/{kind}"


def legends() -> dict:
    stops = lambda n: {"kind": "scale", "stops": [{"value": v, "colour": c} for v, c in INDEX_STOPS[SCALE_OF[n]]], **{k: gr.INDICES[n][k] for k in ("formula", "source")}, "resolution": "coarse" if gr.INDICES[n]["coarse"] else "fine"}
    return {**{n: stops(n) for n in gr.INDICES}, "quality": {"kind": "classes", "items": [{"code": n, "colour": c} for n, c in QUALITY_COLOURS.items()]},
            "change": {"kind": "classes", "items": [{"code": gr.CHANGE_NAMES[k], "colour": c} for k, c in CHANGE_COLOURS.items()] + [{"code": "UNKNOWN", "colour": None}]},
            "land_cover": {"kind": "classes", "items": [{"code": n, "colour": c} for n, c in COVER.values()]}}
