"""
Research only, not part of the service: fixed rules and the evaluator of a small forest for land cover from one Sentinel-2 scene.

The forest failed its test in the region that contains Bangladesh (docs/carbonos-v4/p08/evidence/landcover/result.json): 34 % agreement
against 58 % for these rules and 79 % for ESA WorldCover. CarbonOS therefore does not use it and does not ship the model file.
"""
import json
from functools import lru_cache
from pathlib import Path

import numpy as np

from esg_rag import geo_raster as gr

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
