"""
Chooses and tests the land-cover model by the written plan (docs/carbonos-v4/p08/evidence/landcover/protocol.json).

    python scripts/geo/landcover_train.py choose TILE_FOLDER    block cross-validation without the held-out region; writes choice.json
    python scripts/geo/landcover_train.py final TILE_FOLDER     once, after choose: held-out region, and the model file of the service

Settings of both models were fixed before the first run and never tuned: there is no search in this file.
"""
import json
import pathlib
import sys

import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier

ROOT = pathlib.Path(__file__).parents[2]
sys.path.insert(0, str(ROOT / "inference"))
from esg_rag import geo_landcover as lc  # noqa: E402

DIR = ROOT / "docs/carbonos-v4/p08/evidence/landcover"
plan = json.loads((DIR / "protocol.json").read_text())
SEED, NAMES = 20261225, lc.CLASSES[1:]
K = len(NAMES)
MODELS = {"random_forest": lambda: RandomForestClassifier(100, max_leaf_nodes=400, min_samples_leaf=5, n_jobs=4, random_state=SEED),
          "gradient_boosting": lambda: HistGradientBoostingClassifier(max_iter=150, learning_rate=0.1, random_state=SEED)}


def tiles(folder):
    out = []
    for f in sorted(pathlib.Path(folder).glob("dw_*.npz")):
        z = np.load(f)
        y = z["y"]
        if not (y > 0).any():
            continue
        lon, lat = (float(v.replace("p", ".")) for v in f.stem[3:].rsplit("-", 1)[0].split("_"))
        h = plan["held_out_region"]
        out.append({"name": f.stem, "x": z["x"][y > 0], "y": y[y > 0], "wc": z["wc"][y > 0], "block": (int(np.floor(lon / 10)), int(np.floor(lat / 10))),
                    "held": h["west"] <= lon <= h["east"] and h["south"] <= lat <= h["north"], "lon": round(lon, 2), "lat": round(lat, 2)})
    return out


def sample(tile, rng, n=600):
    present = np.unique(tile["y"])
    picks = [rng.choice(i, min(n // len(present), len(i)), replace=False) for i in (np.flatnonzero(tile["y"] == c) for c in present)]
    return np.concatenate(picks)


def full(model, x):
    """Probabilities with one column for every class, also those absent from training."""
    p = np.zeros((len(x), K), np.float32)
    p[:, model.classes_.astype(int) - 1] = model.predict_proba(lc.features(x))
    return p


def confusion(y, p):
    return np.bincount((y.astype(int) - 1) * (K + 1) + np.where(p == 0, K, p.astype(int) - 1), minlength=K * (K + 1)).reshape(K, K + 1)


def scores(m, present=None):
    """From one confusion matrix (rows truth, columns answer, last column no answer)."""
    hit, truth, said = np.diag(m[:, :K]).astype(float), m.sum(1).astype(float), m[:, :K].sum(0).astype(float)
    with np.errstate(divide="ignore", invalid="ignore"):
        per = {"precision": hit / said, "recall": hit / truth, "f1": 2 * hit / (said + truth), "iou": hit / (said + truth - hit)}
    has = truth > 0
    return {"overall": float(hit.sum() / m.sum()), "macro_f1": float(np.nan_to_num(per["f1"])[has].mean()),
            "classes": {n: {"pixels": int(truth[i]), **{k: None if not np.isfinite(v[i]) else round(float(v[i]), 3) for k, v in per.items()}} for i, n in enumerate(NAMES)}}


def with_intervals(per_tile, seed=SEED):
    rng = np.random.default_rng(seed)
    all_ = np.stack(per_tile)
    draws = [scores(all_[rng.integers(0, len(all_), len(all_))].sum(0)) for _ in range(1000)]
    out = scores(all_.sum(0))
    for k in ("overall", "macro_f1"):
        out[f"{k}_low"], out[f"{k}_high"] = (round(float(np.percentile([d[k] for d in draws], q)), 3) for q in (2.5, 97.5))
        out[k] = round(out[k], 3)
    return {**out, "tiles": len(all_), "confusion": all_.sum(0).tolist(), "columns": [*NAMES, "no_answer"]}


def calibration(y, p):
    best, sure = p.argmax(1) + 1, p.max(1)
    bins = np.minimum((sure * 10).astype(int), 9)
    rows = [{"from": b / 10, "pixels": int((bins == b).sum()), "confidence": round(float(sure[bins == b].mean()), 3), "correct": round(float((best == y)[bins == b].mean()), 3)} for b in range(10) if (bins == b).any()]
    return {"ece": round(sum(r["pixels"] * abs(r["confidence"] - r["correct"]) for r in rows) / len(y), 3), "bins": rows}


def answered(y, p, limit):
    sure = p.max(1) >= limit
    return {"limit": limit, "answered": round(float(sure.mean()), 3), "correct_when_answered": round(float((p.argmax(1) + 1 == y)[sure].mean()), 3) if sure.any() else None}


def choose(data):
    data = [t for t in data if not t["held"]]
    rng = np.random.default_rng(SEED)
    picks = [sample(t, rng) for t in data]
    blocks = sorted({t["block"] for t in data})
    order = np.random.default_rng(SEED).permutation(len(blocks))
    fold = {blocks[b]: i % 5 for i, b in enumerate(order)}
    folds = np.array([fold[t["block"]] for t in data])
    out = {"tiles": len(data), "blocks": len(blocks), "sampled_pixels": int(sum(map(len, picks))), "labelled_pixels": int(sum(len(t["y"]) for t in data)), "models": {}}
    rule = [confusion(t["y"], lc.rules(t["x"])) for t in data]
    out["models"]["fixed_rules"] = with_intervals(rule)
    kept = {}
    for name, make in MODELS.items():
        per, ys, ps, on_sample = [None] * len(data), [], [], []
        for k in range(5):
            train = [i for i in range(len(data)) if folds[i] != k]
            m = make().fit(lc.features(np.concatenate([data[i]["x"][picks[i]] for i in train])), np.concatenate([data[i]["y"][picks[i]] for i in train]))
            for i in np.flatnonzero(folds == k):
                p = full(m, data[i]["x"])
                per[i] = confusion(data[i]["y"], p.argmax(1) + 1)
                on_sample.append(confusion(data[i]["y"][picks[i]], p[picks[i]].argmax(1) + 1))
                some = np.random.default_rng(i).choice(len(p), min(4000, len(p)), replace=False)  # for the calibration table
                ys.append(data[i]["y"][some]); ps.append(p[some])
        kept[name] = (np.concatenate(ys), np.concatenate(ps))
        x, y = np.concatenate([t["x"][s] for t, s in zip(data, picks)]), np.concatenate([t["y"][s] for t, s in zip(data, picks)])
        test = np.random.default_rng(SEED).random(len(y)) < 0.2
        m = make().fit(lc.features(x[~test]), y[~test])
        leak = scores(confusion(y[test], full(m, x[test]).argmax(1) + 1))
        fair = scores(np.stack(on_sample).sum(0))
        out["models"][name] = {**with_intervals(per), "calibration": calibration(*kept[name]),
                               "same_pixels": {"blocks_apart": {k: round(fair[k], 3) for k in ("overall", "macro_f1")}, "random_split": {k: round(leak[k], 3) for k in ("overall", "macro_f1")}}}
        print(name, {k: out["models"][name][k] for k in ("overall", "macro_f1", "macro_f1_low", "macro_f1_high", "same_pixels")}, flush=True)
    f, g = (out["models"][n]["macro_f1"] for n in ("random_forest", "gradient_boosting"))
    out["chosen"] = "random_forest" if f >= g - 0.01 else "gradient_boosting"
    table = [answered(*kept[out["chosen"]], round(0.40 + 0.05 * i, 2)) for i in range(9)]
    out["abstention"] = table
    out["limit"] = next((r["limit"] for r in table if (r["correct_when_answered"] or 0) >= 0.80), 0.80)
    (DIR / "choice.json").write_text(json.dumps(out, indent=1) + "\n")
    print("chosen", out["chosen"], "limit", out["limit"], "rules", out["models"]["fixed_rules"]["overall"], out["models"]["fixed_rules"]["macro_f1"])


def export(forest, meta):
    feature, threshold, left, right, value, roots, at = [], [], [], [], [], [], 0
    for e in forest.estimators_:
        t = e.tree_
        roots.append(at)
        v = t.value[:, 0]
        full_ = np.zeros((len(v), K))
        full_[:, forest.classes_.astype(int) - 1] = v / v.sum(1, keepdims=True)
        feature.append(t.feature); threshold.append(t.threshold); value.append(np.round(full_ * 255))
        left.append(t.children_left + at); right.append(t.children_right + at)
        at += t.node_count
    cat = np.concatenate
    # A float32 limit must split float32 features exactly as the float64 one does: round it down.
    thr = cat(threshold)
    small = thr.astype(np.float32)
    small = np.where(small > thr, np.nextafter(small, np.float32(-np.inf)), small)
    np.savez_compressed(lc.FILE, feature=cat(feature).astype(np.int8), threshold=small, left=cat(left).astype(np.int32), right=cat(right).astype(np.int32), value=cat(value).astype(np.uint8),
                        roots=np.array(roots, np.int32), meta=np.frombuffer(json.dumps(meta).encode(), np.uint8))


def final(data):
    choice = json.loads((DIR / "choice.json").read_text())
    if (DIR / "result.json").exists():
        raise SystemExit("The held-out region was already used once. A new model needs a new plan and new test data.")
    if choice["chosen"] != "random_forest":
        raise SystemExit("The service reads forests only; write an evaluator for the chosen model first")
    rng = np.random.default_rng(SEED)
    train, test = [t for t in data if not t["held"]], [t for t in data if t["held"]]
    picks = [sample(t, rng) for t in train]
    m = MODELS["random_forest"]().fit(lc.features(np.concatenate([t["x"][s] for t, s in zip(train, picks)])), np.concatenate([t["y"][s] for t, s in zip(train, picks)]))
    meta = {"version": "landcover-rf-1", "limit": choice["limit"], "classes": NAMES, "bands": lc.BANDS, "trained_on": f"{len(train)} tiles of Dynamic World expert labels, none between 84 and 96 E, 20 and 28 N",
            "seed": SEED, "status": "EXPERIMENTAL"}
    export(m, meta)
    lc.model.cache_clear()
    ps = [full(m, t["x"]) for t in test]
    own = [lc.probabilities(lc.features(t["x"])) for t in test]
    y, p = np.concatenate([t["y"] for t in test]), np.concatenate(ps)
    out = {"tiles": [{k: t[k] for k in ("name", "lon", "lat")} | {"pixels": len(t["y"])} for t in test], "model": meta,
           "answers_same_as_sklearn": round(float((np.concatenate(own).argmax(1) == p.argmax(1)).mean()), 5), "largest_probability_difference": round(float(np.abs(np.concatenate(own) - p).max()), 4),
           "random_forest": {**with_intervals([confusion(t["y"], q.argmax(1) + 1) for t, q in zip(test, own)]), "calibration": calibration(y, p), "with_limit": answered(y, p, choice["limit"])},
           "fixed_rules": with_intervals([confusion(t["y"], lc.rules(t["x"])) for t in test]),
           "worldcover_2021": with_intervals([confusion(t["y"], t["wc"]) for t in test]),
           "each_tile": {t["name"]: {"random_forest": round(float((q.argmax(1) + 1 == t["y"]).mean()), 3), "fixed_rules": round(float((lc.rules(t["x"]) == t["y"]).mean()), 3), "worldcover_2021": round(float((t["wc"] == t["y"]).mean()), 3)} for t, q in zip(test, own)}}
    (DIR / "result.json").write_text(json.dumps(out, indent=1) + "\n")
    for k in ("random_forest", "fixed_rules", "worldcover_2021"):
        print(k, {q: out[k][q] for q in ("overall", "overall_low", "overall_high", "macro_f1", "macro_f1_low", "macro_f1_high")})
    print(out["random_forest"]["with_limit"], out["answers_same_as_sklearn"], lc.FILE.stat().st_size)


if __name__ == "__main__":
    {"choose": choose, "final": final}[sys.argv[1]](tiles(sys.argv[2]))
