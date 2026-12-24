"""
Land cover of a 20 m pixel from one Sentinel-2 scene: fixed rules, and a small forest of decision trees read from geo_landcover_model.npz.

The model was chosen by a written plan and tested in a region it had never seen (docs/carbonos-v4/p08/15). It is experimental: no
designed sample of reference points from Bangladesh has checked it. Below a probability it does not answer.
"""
import json
from functools import lru_cache
from pathlib import Path

import numpy as np

from . import geo_raster as gr

CLASSES = ("unsure", "water", "trees", "low_vegetation", "wetland_vegetation", "cropland", "built", "bare")
FILE = Path(__file__).parent / "geo_landcover_model.npz"
BANDS = (*gr.FINE, *gr.COARSE)


def features(x) -> np.ndarray:
    """Seven reflectances and five ratios of them, for rows of (blue, green, red, nir, nir08, swir16, swir22)."""
    b, g, r, n, n8, s1, s2 = np.moveaxis(np.asarray(x, np.float32), -1, 0)
    ratio = lambda p, q: (p - q) / np.maximum(p + q, 1e-4)
    return np.stack([b, g, r, n, n8, s1, s2, ratio(n, r), ratio(g, n), ratio(g, s1), ratio(n8, s1), ratio(n8, s2)], -1).astype(np.float32)


def rules(x) -> np.ndarray:
    """The baseline any model has to beat: thresholds on greenness, water and brightness. It cannot tell wetland from other green."""
    f = features(x)
    ndvi, ndwi, mndwi, bright, swir = f[:, 7], f[:, 8], f[:, 9], f[:, :3].mean(1), f[:, 5]
    out = np.full(len(f), 7, np.uint8)
    out[ndvi >= 0.2] = 3
    out[(ndvi >= 0.35)] = 5
    out[(ndvi >= 0.6) & (swir < 0.2)] = 2
    out[(ndvi < 0.2) & (bright > 0.1) & (swir < 0.28)] = 6
    out[(ndwi > 0) | (mndwi > 0.2)] = 1
    return out


@lru_cache(maxsize=1)
def model():
    with np.load(FILE, allow_pickle=False) as z:
        return {k: z[k] for k in z.files if k != "meta"}, json.loads(z["meta"].tobytes())


def probabilities(f, trees=None) -> np.ndarray:
    """Mean class share over all trees. Each tree is walked for all pixels at once, one level at a time."""
    m = trees or model()[0]
    out = np.zeros((len(f), m["value"].shape[1]), np.float32)
    rows = np.arange(len(f))
    for start in m["roots"]:
        node = np.full(len(f), start)
        while True:
            split = m["feature"][node]
            inner = split >= 0
            if not inner.any():
                break
            left = f[rows, np.maximum(split, 0)] <= m["threshold"][node]
            node = np.where(inner, np.where(left, m["left"][node], m["right"][node]), node)
        out += m["value"][node]
    return out / (len(m["roots"]) * 255.0)


def classify(scene, mask=None) -> dict:
    """Classes on the 20 m grid; 0 where the model does not answer, 255 where there is no usable pixel."""
    if scene.meta["sensor"] != "sentinel-2":
        raise ValueError("The land-cover model was made for Sentinel-2 only")
    mask = gr.quality(scene) if mask is None else mask
    x = np.stack([gr.average(gr.reflectance(scene, b), 2) if b in gr.FINE else gr.reflectance(scene, b) for b in BANDS], -1)
    seen = np.isin(mask, gr.USABLE) & np.isfinite(x).all(-1)
    meta = model()[1]
    p = probabilities(features(x[seen]))
    best, sure = p.argmax(1).astype(np.uint8) + 1, p.max(1)
    out, prob = np.full(seen.shape, 255, np.uint8), np.full(seen.shape, np.nan, np.float32)
    out[seen], prob[seen] = np.where(sure >= meta["limit"], best, 0), sure
    return {"classes": out, "probability": prob, "model": meta["version"], "limit": meta["limit"]}
