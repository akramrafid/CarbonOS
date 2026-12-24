"""
Earth Observatory of one organization: sites, stored satellite scenes, results, field evidence, reviews and monitoring reports.

* A scene is stored as delivered, under its hash. Every figure is worked out from it on the native grid of the sensor.
* A result keeps its inputs, its method numbers and its hash. Nothing is worked out again in silence; `check` compares.
* Exact places are for people who write or review. Everybody else in the organization gets a rounded position and no picture,
  unless the site is a public example area. No message holds a coordinate.
* Nothing here writes to the greenhouse-gas ledger, and no function returns an amount that could be credited.
"""
import datetime as dt
import hashlib
import io
import json
import threading
from collections import OrderedDict
from functools import lru_cache
from types import SimpleNamespace
from pathlib import Path

import numpy as np

from . import climate_series as cs, document_store, geo_biomass as gb, geo_gate, geo_layers as gl, geo_matching as gm, geo_practice, geo_raster as gr, geo_shapes as gs, geo_sources as src
from .compliance_service import sha
from .evidence_service import CodedError
from .geo_tables import GeoRecord, GeoReview
from .ledger import SafeCsvWriter, _assert_independent_reviewer, _get, _jsonable, _need, _serialize, audit
from .ledger_models import EvidenceDocument

HERE = Path(__file__).resolve().parent
NOTICE = ("Observations from public satellites and records from the ground, with what was worked out from them. This is not a statement about carbon credits: "
          "no removal or reduction was verified, and none is claimed.")
ECOSYSTEMS = ("FOREST", "MANGROVE", "WETLAND", "RICE", "CROPLAND", "GRASSLAND", "OTHER")
FIELD_TYPES = ("VISIT", "TREE_PLOT", "WATER_LEVEL", "COAST", "LAND_COVER_POINT", "BIOCHAR_BATCH", "LAND_DOCUMENT")
MAX_SITES, MAX_SCENES = 200, 60  # for an organization; for a site
NEXT = {None: ("REVIEW_REQUESTED", "REVIEWED", "REJECTED"), "REVIEW_REQUESTED": ("REVIEWED", "REJECTED"), "REVIEWED": ("ACCEPTED_INTERNALLY", "REJECTED"),
        "ACCEPTED_INTERNALLY": ("EXTERNALLY_VERIFIED", "REJECTED")}


@lru_cache(maxsize=1)
def methods() -> dict:
    return json.loads((HERE / "geo_methods.json").read_text(encoding="utf-8"))


MIN_VALID = methods()["analysis"]["min_valid_share"]
MAX_GAP = methods()["analysis"]["max_season_gap_days"]


def _problem(fn, *args, **kw):
    """Runs a piece of arithmetic or a download; its refusals become coded answers."""
    try:
        return fn(*args, **kw)
    except gs.GeoProblem as e:
        raise CodedError(422, e.code, e.detail) from None
    except src.SourceProblem as e:
        raise CodedError({"LIVE_SOURCES_OFF": 409, "SOURCE_BUSY": 503, "SOURCE_UNAVAILABLE": 503, "SOURCE_UNREACHABLE": 503}.get(e.code, 422 if e.code.startswith(("SCENE", "ACROSS", "PRODUCT")) else 502), e.code, e.detail) from None


# --- records -----------------------------------------------------------------------------------------------

def _rows(db, principal, **where):
    return db.query(GeoRecord).filter(GeoRecord.organization_id == principal.organization_id).filter_by(**where)


def _newest(db, principal, **where) -> list:
    """The newest version of each record, oldest record first."""
    out = {}
    for r in _rows(db, principal, **where).order_by(GeoRecord.version):
        out[(r.kind, r.record_key)] = r
    return sorted(out.values(), key=lambda r: (r.observed_on or dt.date.min, r.created_at, r.id))


def _reviews(db, principal, ids) -> dict:
    out = {i: [] for i in ids}
    if ids:
        for r in db.query(GeoReview).filter(GeoReview.organization_id == principal.organization_id, GeoReview.record_id.in_(ids)).order_by(GeoReview.reviewed_at, GeoReview.id):
            out[r.record_id].append(r)
    return out


def _state(row, reviews, newest=True):
    if not newest:
        return "SUPERSEDED"
    if reviews:
        return reviews[-1].decision
    return row.content.get("stage") or "RECEIVED"


def _save(db, principal, kind, site_id, key, title, content, data_class, observed_on=None, file_sha256=None, client_key=None, base_version=None, versions=False) -> GeoRecord:
    _need(principal, "write")
    _serialize(db, principal)
    if client_key:
        done = _rows(db, principal, client_key=client_key).first()
        if done:  # the same draft sent twice
            return done
    before = _rows(db, principal, kind=kind, record_key=key).order_by(GeoRecord.version.desc()).first()
    if versions and (before.version if before else None) != base_version:
        raise CodedError(409, "RECORD_CHANGED_MEANWHILE", "Somebody saved a newer version. Load it before saving yours")
    content = _jsonable(content)
    row = GeoRecord(organization_id=principal.organization_id, kind=kind, site_id=site_id, record_key=key, version=before.version + 1 if before else 1, title=title.strip()[:200], data_class=data_class,
                    data_origin=cs.data_origin(db, principal), observed_on=observed_on, content=content, content_sha256=sha(content), file_sha256=file_sha256, client_key=client_key, created_by=principal.sub)
    if kind == "SITE" and before is None:
        row.id = site_id
    db.add(row)
    db.flush()
    audit(db, principal, f"geo_{kind.lower()}.save", "geo_record", row.id, {"version": row.version, "sha256": row.content_sha256})
    db.commit()
    return row


def precise(principal, site) -> bool:
    return principal.can("write") or principal.can("review") or site.content["visibility"] == "PUBLIC_AREA"


def _hidden(site, content, kind):
    """The content for a person who may not know the place."""
    if kind == "SITE":
        return {k: v for k, v in content.items() if k not in ("geometry", "fingerprint", "conflicts")}
    return {"hidden": "LOCATION_PROTECTED"}


def brief(row, reviews=(), newest=True) -> dict:
    return {**{k: getattr(row, k) for k in ("id", "kind", "site_id", "version", "title", "data_class", "data_origin", "observed_on", "content_sha256", "file_sha256", "created_by", "created_at")},
            "state": _state(row, list(reviews), newest), "reviews": [{k: getattr(r, k) for k in ("decision", "comment", "verifier", "evidence_id", "reviewed_by", "reviewed_at")} for r in reviews]}


def record(db, principal, record_id) -> dict:
    _need(principal, "read")
    row = _get(db, GeoRecord, principal, record_id)
    site = _site(db, principal, row.site_id)
    newest = _rows(db, principal, kind=row.kind, record_key=row.record_key).order_by(GeoRecord.version.desc()).first().id == row.id
    content = row.content if precise(principal, site) or row.kind == "REPORT" else _hidden(site, row.content, row.kind)
    return {**brief(row, _reviews(db, principal, [row.id])[row.id], newest), "content": content, "content_intact": sha(row.content) == row.content_sha256}


def records(db, principal, site_id, kind) -> dict:
    _need(principal, "read")
    site = _site(db, principal, site_id)
    rows = _newest(db, principal, site_id=site_id, kind=kind)[::-1]
    reviews = _reviews(db, principal, [r.id for r in rows])
    open_ = precise(principal, site)
    return {"items": [{**brief(r, reviews[r.id]), **({"type": r.content.get("type"), "summary": _field_summary(r.content) if open_ else None, "position": r.content.get("position") if open_ else None} if kind == "FIELD" else {"analysis": r.content.get("analysis")} if kind == "RESULT" else {})}
                      for r in rows]}


def review(db, principal, record_id, decision, comment, verifier=None, evidence_id=None) -> dict:
    """A person's decision about one version. "Externally verified" needs the outside body's own document, accepted by a second person."""
    row = _get(db, GeoRecord, principal, record_id)
    _need(principal, "write" if decision == "REVIEW_REQUESTED" and row.created_by == principal.sub else "review")
    if decision != "REVIEW_REQUESTED":
        _assert_independent_reviewer(db, principal, row.created_by, "record")
    _serialize(db, principal)
    done = _reviews(db, principal, [row.id])[row.id]
    if _rows(db, principal, kind=row.kind, record_key=row.record_key).order_by(GeoRecord.version.desc()).first().id != row.id:
        raise CodedError(409, "NOT_THE_NEWEST_VERSION", "A newer version exists. Review that one")
    if decision not in NEXT.get(done[-1].decision if done else None, ()):
        raise CodedError(409, "REVIEW_STEP_NOT_ALLOWED", "This step does not follow the present state of the record")
    if decision == "EXTERNALLY_VERIFIED":
        if row.data_origin == "FICTIONAL_DEMONSTRATION":
            raise CodedError(409, "DEMONSTRATION_CANNOT_BE_VERIFIED", "A demonstration record cannot be marked as verified by an outside body")
        if row.kind != "REPORT":
            raise CodedError(409, "ONLY_REPORTS_ARE_VERIFIED", "An outside body verifies a report, not a single record")
        if not verifier or not evidence_id:
            raise CodedError(422, "PROOF_NEEDED", "Name the outside body and choose its signed document")
        doc = _get(db, EvidenceDocument, principal, evidence_id)
        if doc.status != "APPROVED":
            raise CodedError(409, "PROOF_NOT_ACCEPTED", "The document of the outside body was not accepted by a second person yet")
    elif verifier or evidence_id:
        raise CodedError(422, "PROOF_ONLY_FOR_VERIFICATION", "A verifier is named only for outside verification")
    db.add(GeoReview(organization_id=principal.organization_id, record_id=row.id, decision=decision, comment=comment.strip(), verifier=verifier, evidence_id=evidence_id, prepared_by=row.created_by, reviewed_by=principal.sub))
    audit(db, principal, "geo_record.review", "geo_record", row.id, {"decision": decision, "version": row.version})
    db.commit()
    return record(db, principal, row.id)


# --- sites -------------------------------------------------------------------------------------------------

def _site(db, principal, site_id) -> GeoRecord:
    row = _rows(db, principal, kind="SITE", record_key=site_id).order_by(GeoRecord.version.desc()).first()
    if row is None:
        raise CodedError(404, "SITE_NOT_FOUND", "This site does not exist here")
    return row


def _open_site(db, principal, site_id):
    """The site and its outline, for people who may see the place."""
    _need(principal, "read")
    site = _site(db, principal, site_id)
    if not precise(principal, site):
        raise CodedError(403, "LOCATION_PROTECTED", "Pictures and exact places of this site are shown only to people who record or review evidence")
    return site, gs.read(site.content["geometry"])


def save_site(db, principal, data, site_id=None, base_version=None) -> GeoRecord:
    import uuid
    _need(principal, "write")
    if site_id:
        _site(db, principal, site_id)
    polygon = _problem(gs.read, data["geometry"], data.pop("crs", None))
    own = [r for r in _newest(db, principal, kind="SITE") if r.record_key != site_id]
    if not site_id and len(own) >= MAX_SITES:
        raise CodedError(409, "TOO_MANY_SITES", f"An organization can keep {MAX_SITES} sites")
    if data["visibility"] == "PRIVATE" and not data.get("consent"):
        raise CodedError(422, "LAND_CONSENT_NEEDED", "Record that the holder of the land agreed to keep its outline here")
    clash = gs.conflicts(polygon, {r.record_key: gs.read(r.content["geometry"]) for r in own})
    if any(c["kind"] == "SAME_LAND" for c in clash):
        raise CodedError(409, "SITE_EXISTS_ALREADY", "This land is already registered as another site")
    c = polygon.centroid
    content = {**data, "geometry": gs.geojson(polygon), "fingerprint": gs.fingerprint(polygon), "area_ha": gs.area_ha(polygon), "centre": [round(c.x, 2), round(c.y, 2)], "conflicts": clash, "stage": "RECEIVED"}
    site_id = site_id or str(uuid.uuid4())
    return _save(db, principal, "SITE", site_id, site_id, data["name"], content, "STATEMENT", base_version=base_version, versions=True)


def sites(db, principal) -> list:
    _need(principal, "read")
    rows = _newest(db, principal, kind="SITE")
    reviews, scenes = _reviews(db, principal, [r.id for r in rows]), {}
    for s in _rows(db, principal, kind="SCENE"):
        scenes.setdefault(s.site_id, []).append(s.observed_on)
    out = []
    for r in rows:
        open_ = precise(principal, r)
        dates = sorted(scenes.get(r.record_key, []))
        out.append({**brief(r, reviews[r.id]), "content": r.content if open_ else _hidden(r, r.content, "SITE"), "precise": open_, "scenes": len(dates), "first": dates[0] if dates else None, "last": dates[-1] if dates else None})
    return out


def overview(db, principal) -> dict:
    return {"notice": NOTICE, "sites": sites(db, principal), "live": src.enabled(), "data_origin": cs.data_origin(db, principal), "ecosystems": ECOSYSTEMS, "field_types": FIELD_TYPES, "legends": gl.legends(),
            "sources": {k: {f: v[f] for f in ("name", "provider", "catalogue_operator", "since", "licence", "licence_url", "px")} for k, v in src.SOURCES.items()} | {"worldcover": src.WORLDCOVER},
            "methods": {**methods(), "raster": gr.METHOD, "matching_method": gm.METHOD, "equations": gb.equations()["equations"], "indices": gr.INDICES}}


# --- scenes ------------------------------------------------------------------------------------------------

@lru_cache(maxsize=1)
def package() -> dict:
    """Scenes that come with the software: genuine public images for use without a network. {file hash: path}"""
    m = json.loads((HERE / "geo_demo" / "manifest.json").read_text(encoding="utf-8"))
    return {**m, "paths": {f["sha256"]: HERE / "geo_demo" / f["file"] for f in m["files"]}}


_cache, _lock = OrderedDict(), threading.Lock()
CACHE_BYTES = 96 * 1024 * 1024  # a scene of the demonstration takes about 4 MB, one of the largest site about 25 MB


def _load(row) -> gr.Scene:
    """The stored scene of a row this person may see. The cache is asked with the organization, after access was checked."""
    key = (row.organization_id, row.file_sha256)
    with _lock:
        if key in _cache:
            _cache.move_to_end(key)
            return _cache[key]
    path = package()["paths"].get(row.file_sha256)
    data = path.read_bytes() if path else document_store.read_document(row.organization_id, row.file_sha256)
    if data is None or hashlib.sha256(data).hexdigest() != row.file_sha256:
        raise CodedError(409, "SCENE_FILE_DAMAGED", "The stored image is missing or was changed. Nothing is shown from it")
    try:
        scene = gr.unpack(data)
    except ValueError:
        raise CodedError(409, "SCENE_FILE_DAMAGED", "The stored image is missing or was changed. Nothing is shown from it") from None
    with _lock:
        _cache[key] = scene
        while len(_cache) > 1 and sum(b.nbytes for kept in _cache.values() for b in kept.bands.values()) > CACHE_BYTES:
            _cache.popitem(last=False)
    return scene


def _scene(db, principal, site_id, scene_id) -> GeoRecord:
    row = _get(db, GeoRecord, principal, scene_id)
    if row.kind != "SCENE" or row.site_id != site_id:
        raise CodedError(404, "SCENE_NOT_FOUND", "This scene does not belong to the site")
    return row


def _inside(site, polygon, scene, coarse=False):
    return gr.shares(gs.project(polygon, scene.meta["grid"]["epsg"]), scene.meta["grid"], coarse)


def _quality(site, polygon, scene) -> dict:
    if scene.meta["sensor"] == "worldcover":
        share = _inside(site, polygon, scene)
        ha = {n: 0.0 for n, _ in gl.COVER.values()}
        for k, (n, _) in gl.COVER.items():
            ha[n] = float(share[scene.bands["classes"] == k].sum() / share.sum() * site.content["area_ha"])
        return {"valid_share": float(share[np.isin(scene.bands["classes"], list(gl.COVER))].sum() / share.sum()), "hectares": ha}
    share = _inside(site, polygon, scene, coarse=True)
    ha = gr.class_hectares(gr.quality(scene), share, site.content["area_ha"], gr.MASK_NAMES)
    return {"valid_share": (ha["VALID"] + ha["WATER"]) / site.content["area_ha"], "hectares": ha}


def store_scene(db, principal, site_id, scene, file_sha256=None, q=None) -> GeoRecord:
    """Keeps a scene that was read from an archive. The same scene is stored once for a site. `q` is its quality if already known."""
    site, polygon = _open_site(db, principal, site_id)
    key = f"{site_id}/{scene.meta['item_id']}"[:120]
    old = _rows(db, principal, kind="SCENE", record_key=key).order_by(GeoRecord.version.desc()).first()
    if old and old.content["scene_sha256"] == scene.meta["sha256"] and old.content["site_fingerprint"] == site.content["fingerprint"]:
        return old
    if _rows(db, principal, kind="SCENE", site_id=site_id).count() >= MAX_SCENES:
        raise CodedError(409, "TOO_MANY_SCENES", f"A site can keep {MAX_SCENES} scenes")
    if not file_sha256:
        data = gr.pack(scene)
        file_sha256 = hashlib.sha256(data).hexdigest()
        document_store.save_document(principal.organization_id, data, file_sha256, waiting=True)
    q = q or _quality(site, polygon, scene)
    cover = scene.meta["sensor"] == "worldcover"
    content = {"meta": {k: v for k, v in scene.meta.items() if k not in ("format",)}, "scene_sha256": scene.meta["sha256"], "site_fingerprint": site.content["fingerprint"], "quality": q, "method": gr.METHOD,
               "stage": "RECEIVED" if cover else "QUALITY_PASSED" if q["valid_share"] >= MIN_VALID else "QUALITY_FAILED"}
    return _save(db, principal, "SCENE", site_id, key, scene.meta["item_id"], content, "PUBLISHED_MAP" if cover else "PUBLIC_OBSERVATION", observed_on=dt.date.fromisoformat(scene.meta["datetime"][:10]), file_sha256=file_sha256)


def search(db, principal, site_id, source, start, end, max_cloud) -> dict:
    _need(principal, "write")
    site, polygon = _open_site(db, principal, site_id)
    if start > end or (end - start).days > 400:
        raise CodedError(422, "DATES_NOT_VALID", "Choose a time of up to 400 days")
    have = {r.content["meta"]["item_id"] for r in _rows(db, principal, kind="SCENE", site_id=site_id)}
    return {"items": [{**i, "stored": i["item_id"] in have} for i in _problem(src.search, polygon, source, start, end, max_cloud, 40)]}


def import_scene(db, principal, site_id, source, item_id) -> GeoRecord:
    _need(principal, "write")
    site, polygon = _open_site(db, principal, site_id)
    db.commit()  # no transaction stays open during a download
    scene = _problem(src.fetch_worldcover, polygon) if source == "worldcover" else _problem(src.fetch, polygon, source, item_id)
    return store_scene(db, principal, site_id, scene)


def scenes(db, principal, site_id) -> list:
    site = _site(db, principal, site_id)
    rows = _newest(db, principal, kind="SCENE", site_id=site_id)
    reviews = _reviews(db, principal, [r.id for r in rows])
    open_ = precise(principal, site)
    out = []
    for r in rows:
        m = r.content["meta"]
        facts = {**{k: m.get(k) for k in ("source", "item_id", "datetime", "platform", "level", "product", "processing_baseline", "cloud_cover_scene", "sun_elevation", "attribution", "licence", "fetched_at", "offset_note")},
                 "resolution_m": 10 if m["sensor"] == "worldcover" else m["grid"]["px"], "coarse_resolution_m": None if m["sensor"] == "worldcover" else m["grid"]["px"] * m["grid"]["ratio"], "epsg": m["grid"]["epsg"],
                 "quality": r.content["quality"], "scene_sha256": r.content["scene_sha256"], "outline_changed": r.content["site_fingerprint"] != site.content["fingerprint"]}
        if open_:
            facts.update(corners=gl.corners(m["grid"]), catalogue_url=m["catalogue_url"], bands={k: v["url"] for k, v in m["bands"].items()}, layers=["land_cover"] if m["sensor"] == "worldcover" else list(gl.OPTICAL))
        out.append({**brief(r, reviews[r.id]), **facts})
    return out


def _use(site, row):
    if row.content["site_fingerprint"] != site.content["fingerprint"]:
        raise CodedError(409, "SCENE_OF_OLDER_OUTLINE", "The outline of the site was changed after this scene was stored. Load the scene again")


def layer(db, principal, site_id, scene_id, name) -> bytes:
    site, _ = _open_site(db, principal, site_id)
    try:
        return gl.encode(gl.picture(_load(_scene(db, principal, site_id, scene_id)), name), name in gl.PHOTOS)
    except ValueError:
        raise CodedError(422, "LAYER_NOT_IN_SCENE", "This scene does not have this layer") from None


def series(db, principal, site_id, name) -> dict:
    """An index over all stored dates. A date with too little to see has no figure: it is a gap and not a zero."""
    if name not in gr.INDICES:
        raise CodedError(422, "INDEX_NOT_KNOWN", "This index is not offered")
    site, polygon = _open_site(db, principal, site_id)
    points = []
    for r in _newest(db, principal, kind="SCENE", site_id=site_id):
        if r.data_class != "PUBLIC_OBSERVATION" or r.content["site_fingerprint"] != site.content["fingerprint"]:
            continue
        scene = _load(r)
        coarse = gr.INDICES[name]["coarse"]
        land = gr.index(scene, name)
        if name in ("ndvi", "evi2", "nbr", "ndmi"):  # plants are looked for on land
            wet = gr.water(scene)
            land = np.where(gr.upscale(wet, 1 if coarse else scene.ratio) == 0, land, np.nan)
        share = _inside(site, polygon, scene, coarse)
        q = r.content["quality"]["valid_share"]
        s = gr.summary(land, share, scene.meta["grid"], site.content["area_ha"], coarse)
        enough = q >= MIN_VALID and s["pixels"] >= 5
        points.append({"scene_id": r.id, "date": r.observed_on, "source": scene.meta["source"], "platform": scene.meta["platform"], "valid_share": q, "resolution_m": s["resolution_m"], "observed_ha": s["observed_ha"],
                       **{k: s[k] if enough else None for k in ("mean", "sd", "p10", "p50", "p90")}, "reason": None if enough else "TOO_LITTLE_TO_SEE"})
    return {"index": name, **{k: gr.INDICES[name][k] for k in ("formula", "source")}, "points": points, "min_valid_share": MIN_VALID, "area_ha": site.content["area_ha"], "land_only": name not in ("ndwi", "mndwi"),
            "is": "A measure of reflected light. It is not biomass and not carbon.", "sensors_mixed": len({p["source"] for p in points}) > 1}


def _change(db, principal, site_id, before_id, after_id, name, confirm_id=None):
    """The compared scenes, the classes and the reasons why a comparison is weak or refused."""
    if name not in ("ndvi", "nbr"):
        raise CodedError(422, "INDEX_NOT_KNOWN", "Change is offered for NDVI and NBR")
    site, polygon = _open_site(db, principal, site_id)
    rows = [_scene(db, principal, site_id, i) for i in (before_id, after_id, *([confirm_id] if confirm_id else []))]
    for r in rows:
        _use(site, r)
        if r.data_class != "PUBLIC_OBSERVATION":
            raise CodedError(422, "NOT_AN_OBSERVATION", "Only dated satellite images can be compared")
    loaded = [_load(r) for r in rows]
    if any(r.observed_on <= rows[0].observed_on for r in rows[1:]) or len({r.id for r in rows}) != len(rows):
        raise CodedError(422, "DATES_NOT_IN_ORDER", "Choose an earlier and a later date")
    if len({s.meta["source"] for s in loaded}) > 1:
        raise CodedError(422, "DIFFERENT_SENSORS", "Images of different satellites are not compared pixel by pixel")
    if len({json.dumps(s.meta["grid"], sort_keys=True) for s in loaded}) > 1:
        raise CodedError(422, "GRIDS_DIFFER", "The images do not lie on the same grid")
    coarse = gr.INDICES[name]["coarse"]
    k = 1 if coarse else loaded[0].ratio
    values, wet = [gr.index(s, name) for s in loaded], [gr.upscale(gr.water(s), k) for s in loaded]
    out = gr.change(values[0], values[1], wet[0], wet[1])
    classes = out["classes"]
    if confirm_id:
        classes = gr.seen_twice(classes, gr.change(values[0], values[2], wet[0], wet[2])["classes"])
    share = _inside(site, polygon, loaded[0], coarse)
    ha = {n: float(share[classes == c].sum() / share.sum() * site.content["area_ha"]) for c, n in gr.CHANGE_NAMES.items()}
    compared = 1 - ha["UNKNOWN"] / site.content["area_ha"]
    gap = max(gr.season_gap(rows[0].observed_on, r.observed_on) for r in rows[1:])
    warnings = [w for w, on in (("SEASONS_DIFFER", gap > MAX_GAP), ("SEEN_ONLY_ONCE", not confirm_id), ("IMAGES_DIFFER_WIDELY", (out["threshold"] or 0) > gr.FLOOR), ("TIDE_NOT_KNOWN", site.content["ecosystem"] in ("MANGROVE", "WETLAND")), ("LITTLE_TO_COMPARE", compared < MIN_VALID)) if on]
    enough = compared >= MIN_VALID and out["shift"] is not None
    stats = {"index": name, "status": "CALCULATED" if enough else "NOT_ESTIMABLE", "reasons": [] if enough else ["TOO_LITTLE_TO_SEE"], "warnings": warnings, "dates": [r.observed_on for r in rows], "season_gap_days": gap,
             "compared_share": compared, "hectares": ha if enough else None, "shift": out["shift"], "spread": out["spread"], "threshold": out["threshold"], "resolution_m": loaded[0].px * (loaded[0].ratio if coarse else 1),
             "smallest_patch_ha": 5 * (loaded[0].px * (loaded[0].ratio if coarse else 1)) ** 2 / 1e4, "confirmed": bool(confirm_id), "is": "Places whose reflected light changed. The cause was not established."}
    return site, rows, classes, stats


def change(db, principal, site_id, before_id, after_id, name, confirm_id=None) -> dict:
    return _change(db, principal, site_id, before_id, after_id, name, confirm_id)[3]


def change_layer(db, principal, site_id, before_id, after_id, name, confirm_id=None) -> bytes:
    return gl.encode(gl.change_picture(_change(db, principal, site_id, before_id, after_id, name, confirm_id)[2]))


def point(db, principal, site_id, lon, lat) -> dict:
    """What every stored date shows at one pixel inside the site."""
    from shapely.geometry import Point
    site, polygon = _open_site(db, principal, site_id)
    at = Point(lon, lat)
    if not polygon.covers(at):
        raise CodedError(422, "POINT_OUTSIDE_SITE", "Choose a point inside the outline")
    out = []
    for r in _newest(db, principal, kind="SCENE", site_id=site_id):
        scene = _load(r)
        g = scene.meta["grid"]
        p = at if g["epsg"] == 4326 else gs.project(at, g["epsg"])
        col, row = int((p.x - g["x0"]) // g["px"]), int((g["y0"] - p.y) // g["px"])
        if scene.meta["sensor"] == "worldcover":
            out.append({"scene_id": r.id, "date": r.observed_on, "source": "worldcover", "land_cover": gl.COVER.get(int(scene.bands["classes"][row, col]), (None,))[0]})
            continue
        q = gr.quality(scene)
        value = lambda n: float(gr.index(scene, n, q)[(row // scene.ratio, col // scene.ratio) if gr.INDICES[n]["coarse"] else (row, col)])
        v = {n: value(n) for n in ("ndvi", "mndwi")}
        out.append({"scene_id": r.id, "date": r.observed_on, "source": scene.meta["source"], "quality": gr.MASK_NAMES[q[row // scene.ratio, col // scene.ratio]], **{n: None if np.isnan(x) else x for n, x in v.items()}})
    return {"items": out, "is": "Values of one pixel. A neighbouring pixel can differ."}


# --- field evidence ----------------------------------------------------------------------------------------

def _field_summary(c) -> dict:
    keys = {"VISIT": ("note",), "TREE_PLOT": ("result",), "WATER_LEVEL": ("season",), "COAST": ("planted", "salinity_ppt", "tide"), "LAND_COVER_POINT": ("land_cover",), "BIOCHAR_BATCH": ("assessment",), "LAND_DOCUMENT": ("about",)}[c["type"]]
    return {k: c.get(k) for k in keys} | {"surveyor": c.get("surveyor"), "documents": len(c.get("documents") or [])}


def save_field(db, principal, site_id, data, client_key) -> GeoRecord:
    """One observation from the ground. It is what a person stated, until another person accepted it."""
    _need(principal, "write")
    site, polygon = _open_site(db, principal, site_id)
    from shapely.geometry import Point
    if data.get("position"):
        if not polygon.covers(Point(*data["position"])):
            raise CodedError(422, "POINT_OUTSIDE_SITE", "The position lies outside the outline of the site")
    elif data["type"] in ("TREE_PLOT", "LAND_COVER_POINT"):
        raise CodedError(422, "POSITION_NEEDED", "This kind of record needs a position")
    if data["observed_on"] > dt.date.today():
        raise CodedError(422, "DATE_IN_FUTURE", "The date lies in the future")
    for d in data.get("documents") or []:
        _get(db, EvidenceDocument, principal, d)
    if data["type"] == "TREE_PLOT":
        data["result"] = gb.plot(data["trees"], data["design"], data["equation"])
    if data["type"] == "BIOCHAR_BATCH":
        data["assessment"] = geo_practice.biochar(data["batch"])
    return _save(db, principal, "FIELD", site_id, f"{site_id}/{client_key}", f"{data['type']} {data['observed_on']}", {**data, "stage": "RECEIVED"}, "FIELD_RECORD", observed_on=data["observed_on"], client_key=client_key)


def _fields(db, principal, site_id, state=None) -> list:
    rows = _newest(db, principal, kind="FIELD", site_id=site_id)
    reviews = _reviews(db, principal, [r.id for r in rows])
    return [r for r in rows if _state(r, reviews[r.id]) != "REJECTED" and (state is None or _state(r, reviews[r.id]) == state)]


def assess(db, principal, site_id) -> dict:
    """What was handed in for the use of this land, and what a method would still need."""
    site = _site(db, principal, site_id)
    _need(principal, "read")
    rows = _fields(db, principal, site_id)
    of = lambda t: [r.content for r in rows if r.content["type"] == t]
    docs = sum(len(r.content.get("documents") or []) for r in rows)
    accepted = [r.content for r in _fields(db, principal, site_id, "ACCEPTED_INTERNALLY")]
    plots = [c["result"]["agb_t_per_ha"] for c in accepted if c["type"] == "TREE_PLOT" and c["result"]["status"] == "CALCULATED"]
    points = [c for c in accepted if c["type"] == "LAND_COVER_POINT"]
    return {"records": {t: len(of(t)) for t in FIELD_TYPES}, "accepted": len(accepted), "rice": geo_practice.awd(of("WATER_LEVEL"), docs) if site.content["ecosystem"] == "RICE" or of("WATER_LEVEL") else None,
            "coast": geo_practice.coast(of("COAST")) if site.content["ecosystem"] in ("MANGROVE", "WETLAND") or of("COAST") else None, "biochar": [c["assessment"] for c in of("BIOCHAR_BATCH")],
            "plots": {**gb.stratum(plots), "accepted": len(plots), "unit": "t/ha", "is": "Aboveground dry biomass of trees on the plots, from an equation"}, "land_cover_points": len(points),
            "biomass_map": {"status": "NOT_ESTIMABLE", "reasons": ["NO_TESTED_MODEL"], "plots_needed": gb.MIN_PLOTS}}


def calibration(db, principal, site_id, index_name="ndvi") -> dict:
    """Can an index explain the biomass of accepted plots at places it has not seen? Usually the answer is a refusal with the reason."""
    site, polygon = _open_site(db, principal, site_id)
    stored = [r for r in _newest(db, principal, kind="SCENE", site_id=site_id) if r.content["stage"] == "QUALITY_PASSED" and r.content["site_fingerprint"] == site.content["fingerprint"]]
    plots = []
    for r in _fields(db, principal, site_id, "ACCEPTED_INTERNALLY"):
        c = r.content
        if c["type"] != "TREE_PLOT" or c["result"]["status"] != "CALCULATED":
            continue
        near = min(stored, key=lambda s: abs((s.observed_on - r.observed_on).days), default=None)
        entry = {"x": None, "y": None, "features": [None], "agb_t_per_ha": c["result"]["agb_t_per_ha"], "months_apart": None, "origin": "FIELD" if r.data_origin == "APPROVED_RECORDS" else "SYNTHETIC"}
        if near:
            from shapely.geometry import Point
            scene = _load(near)
            g = scene.meta["grid"]
            p = gs.project(Point(*c["position"]), g["epsg"])
            v = gr.index(scene, index_name)
            step = g["px"] * (g["ratio"] if gr.INDICES[index_name]["coarse"] else 1)
            x = float(v[int((g["y0"] - p.y) // step), int((p.x - g["x0"]) // step)])
            if np.isfinite(x):
                entry.update(x=p.x, y=p.y, features=[x], months_apart=abs((near.observed_on - r.observed_on).days) / 30.44)
        plots.append(entry)
    return gb.calibrate(plots)


# --- results, gate and report ------------------------------------------------------------------------------

def save_change(db, principal, site_id, before_id, after_id, name, confirm_id=None) -> GeoRecord:
    site, rows, classes, stats = _change(db, principal, site_id, before_id, after_id, name, confirm_id)
    inputs = {"before_id": before_id, "after_id": after_id, "index": name, "confirm_id": confirm_id}
    content = {"analysis": "CHANGE", "inputs": inputs, "scenes": [r.content["scene_sha256"] for r in rows], "site_fingerprint": site.content["fingerprint"], "method": gr.METHOD, "result": stats,
               "classes_sha256": hashlib.sha256(classes.tobytes()).hexdigest(), "stage": "INFERENCE_GENERATED"}
    return _save(db, principal, "RESULT", site_id, f"{site_id}/change/{sha(inputs)[:16]}", f"{name.upper()} {rows[0].observed_on} / {rows[1].observed_on}", content, "DERIVED", observed_on=rows[1].observed_on)


def save_controls(db, principal, site_id, data) -> GeoRecord:
    """Matched control plots from tables a person provides. The match is refused rather than bent when the plots do not fit."""
    _need(principal, "write")
    _open_site(db, principal, site_id)
    project, donors, years = data["project"], data["donors"], data["years"]
    if any(len(p["index"]) != len(years) for p in project + donors) or years != sorted(set(years)) or data["start"] not in years:
        raise CodedError(422, "TABLE_NOT_VALID", "Every plot needs one value for each year, and the start must be one of the years")
    history, after = [i for i, y in enumerate(years) if y <= data["start"]], [i for i, y in enumerate(years) if y >= data["start"]]
    table = lambda plots, cols: np.array([[np.nan if p["index"][c] is None else p["index"][c] for c in cols] for p in plots], float)
    out = gm.eligible(donors, project)
    if out["status"] == "OK":
        kept = [donors[i] for i in out["kept"]]
        m = gm.match(table(project, history), table(kept, history), data["k"])
        out = {**out, "match": {k: v for k, v in m.items() if k not in ("controls", "weights")}, "status": m["status"], "reasons": m["reasons"]}
        if m["status"] == "VALID":
            chosen = m["controls"]
            out["space"] = gm.spatial_checks([[p["x"], p["y"]] for p in project], [[kept[j]["x"], kept[j]["y"]] for j in chosen.ravel()], data["minimum_distance_m"])
            b = gm.benchmark([years[i] for i in after], table(project, after), table(kept, after)[chosen], m["weights"])
            out = {**out, **b, "reasons": b.get("reasons", [])}
            if out["space"]["too_near"]:
                out.update(status="BLOCKED", reasons=["CONTROLS_TOO_NEAR"])
    content = {"analysis": "CONTROLS", "inputs": {**{k: data[k] for k in ("years", "start", "k", "minimum_distance_m", "origin_note")}, "project_plots": len(project), "donor_plots": len(donors), "tables_sha256": sha([project, donors])},
               "method": gm.METHOD, "result": out, "stage": "INFERENCE_GENERATED"}
    return _save(db, principal, "RESULT", site_id, f"{site_id}/controls/{sha(content['inputs'])[:16]}", f"Control plots from {data['start']}", content, "DERIVED")


def gate(db, principal, site_id) -> dict:
    _need(principal, "read")
    site = _site(db, principal, site_id)
    accepted = _fields(db, principal, site_id, "ACCEPTED_INTERNALLY")
    about = lambda what: next((r.id for r in accepted if r.content["type"] == "LAND_DOCUMENT" and r.content["about"] == what and r.content.get("documents")), None)
    good = [r for r in _newest(db, principal, kind="SCENE", site_id=site_id) if r.content["stage"] == "QUALITY_PASSED"]
    results = _newest(db, principal, kind="RESULT", site_id=site_id)
    controls = [r.content["result"] for r in results if r.content["analysis"] == "CONTROLS"]
    reports = _newest(db, principal, kind="REPORT", site_id=site_id)
    seen = _reviews(db, principal, [r.id for r in reports])
    facts = {"ecosystem": site.content["ecosystem"], "conflicts": site.content["conflicts"], "land_rights_document": about("LAND_RIGHTS"), "observations": len({(r.content["meta"]["source"], r.observed_on) for r in good}),
             "seasons_comparable": any(a.content["meta"]["source"] == b.content["meta"]["source"] and a.observed_on != b.observed_on and gr.season_gap(a.observed_on, b.observed_on) <= MAX_GAP for i, a in enumerate(good) for b in good[i + 1:]),
             "field_plots": sum(r.content["type"] == "TREE_PLOT" and r.content["result"]["status"] == "CALCULATED" for r in accepted),
             "calibration": calibration(db, principal, site_id) if precise(principal, site) else {"reasons": ["NO_TESTED_MODEL"]}, "change": None, "matching": controls[-1] if controls else None,
             "statements": {k: about(k.upper()) for k in ("additionality", "leakage", "permanence")}, "methodology": site.content.get("methodology"), "verified": any(_state(r, seen[r.id]) == "EXTERNALLY_VERIFIED" for r in reports),
             "data_origin": site.data_origin}
    return {**geo_gate.evaluate(facts, methods()["methodologies"]), "is": "A list of steps. A credit exists only after a registry issued it, and CarbonOS issues none."}


def _report_content(db, principal, site_id, scene_ids=None) -> dict:
    site = _site(db, principal, site_id)
    all_ = scenes(db, principal, site_id)
    if scene_ids is not None:
        all_ = [s for s in all_ if s["id"] in scene_ids]
    keep = ("id", "source", "item_id", "datetime", "platform", "level", "product", "processing_baseline", "resolution_m", "attribution", "licence", "state", "scene_sha256", "file_sha256", "fetched_at", "quality")
    plants = series(db, principal, site_id, "ndvi")
    ids = {s["id"] for s in all_}
    results = _newest(db, principal, kind="RESULT", site_id=site_id)
    return _jsonable({"document": "CARBONOS_MONITORING_SUMMARY", "notice": NOTICE, "site": {"id": site_id, "version": site.version, "name": site.title, "ecosystem": site.content["ecosystem"], "area_ha": site.content["area_ha"],
                      "fingerprint": site.content["fingerprint"], "centre_rounded": site.content["centre"]}, "observations": [{k: s.get(k) for k in keep} for s in all_],
                      "vegetation": {**plants, "points": [p for p in plants["points"] if p["scene_id"] in ids]}, "results": [{"id": r.id, "title": r.title, "sha256": r.content_sha256, "method": r.content["method"], "analysis": r.content["analysis"], "result": r.content["result"]} for r in results],
                      "field": assess(db, principal, site_id), "gate": gate(db, principal, site_id), "methods": {"raster": gr.METHOD, "matching": gm.METHOD, "land_cover": methods()["land_cover"]}})


def save_report(db, principal, site_id) -> GeoRecord:
    """A snapshot: what was known at this moment. Later versions stand beside it and never replace it."""
    _need(principal, "write")
    _open_site(db, principal, site_id)
    content = {**_report_content(db, principal, site_id), "stage": "PROCESSED"}
    before = _rows(db, principal, kind="REPORT", record_key=site_id).count()
    return _save(db, principal, "REPORT", site_id, site_id, f"{content['site']['name']}, {dt.date.today()}", content, "DERIVED", base_version=before or None, versions=True)


def check(db, principal, record_id) -> dict:
    """Works a stored result out again from the stored scenes and says whether it is the same. It never changes the record."""
    _need(principal, "read")
    row = _get(db, GeoRecord, principal, record_id)
    c = row.content
    if sha(c) != row.content_sha256:
        return {"outcome": "RECORD_DAMAGED"}
    if row.kind == "RESULT" and c["analysis"] == "CHANGE":
        if c["method"] != gr.METHOD:
            return {"outcome": "METHOD_CHANGED", "stored": c["method"], "present": gr.METHOD}
        if _site(db, principal, row.site_id).content["fingerprint"] != c["site_fingerprint"]:
            return {"outcome": "OUTLINE_CHANGED"}
        i = c["inputs"]
        _, rows, classes, stats = _change(db, principal, row.site_id, i["before_id"], i["after_id"], i["index"], i["confirm_id"])
        same = _jsonable(stats) == c["result"] and hashlib.sha256(classes.tobytes()).hexdigest() == c["classes_sha256"] and [r.content["scene_sha256"] for r in rows] == c["scenes"]
        return {"outcome": "SAME" if same else "DIFFERENT"}
    if row.kind == "REPORT":
        if c["methods"]["raster"] != gr.METHOD:
            return {"outcome": "METHOD_CHANGED", "stored": c["methods"]["raster"], "present": gr.METHOD}
        if _site(db, principal, row.site_id).content["fingerprint"] != c["site"]["fingerprint"]:
            return {"outcome": "OUTLINE_CHANGED"}
        now = _report_content(db, principal, row.site_id, [o["id"] for o in c["observations"]])
        return {"outcome": "SAME" if now["vegetation"] == c["vegetation"] else "DIFFERENT"}
    if row.kind == "SCENE":
        _open_site(db, principal, row.site_id)
        return {"outcome": "SAME" if _load(row).meta["sha256"] == c["scene_sha256"] else "DIFFERENT"}
    return {"outcome": "NOTHING_TO_WORK_OUT"}


def export(db, principal, record_id, fmt) -> tuple:
    """(text, sha256, row) of a stored version. The outline is never part of it; only the rounded position is."""
    d = record(db, principal, record_id)
    if d["kind"] != "REPORT":
        raise CodedError(404, "ONLY_SUMMARIES_EXPORTED", "Only monitoring summaries can be exported")
    head = {k: d[k] for k in ("title", "version", "state", "reviews", "content_sha256", "created_at", "data_origin")}
    if d["data_origin"] == "FICTIONAL_DEMONSTRATION":
        head["demonstration"] = "The organization is fictional. The satellite images are genuine public observations of an example area. No project takes part."
    if fmt == "json":
        text = json.dumps(_jsonable({"record": head, **d["content"]}), ensure_ascii=False, indent=1)
    else:
        out = io.StringIO()
        w = SafeCsvWriter(out)
        c = d["content"]
        w.writerow(["section", "item", "date", "value", "unit", "note"])
        for k in ("notice",):
            w.writerow(["record", k, "", c[k], "", ""])
        for k, v in head.items():
            if k != "reviews":
                w.writerow(["record", k, "", v, "", ""])
        for o in c["observations"]:
            w.writerow(["observation", o["item_id"], o["datetime"], round(100 * o["quality"]["valid_share"], 1), "% usable", f"{o['attribution']}; {o['licence']}; sha256 {o['scene_sha256']}"])
        for p in c["vegetation"]["points"]:
            w.writerow(["ndvi", p["source"], p["date"], "" if p["mean"] is None else round(p["mean"], 4), "index", p["reason"] or c["vegetation"]["is"]])
        for r in c["results"]:
            for k, v in (r["result"].get("hectares") or {}).items():
                w.writerow(["change", k, r["title"], round(v, 2), "ha", r["result"]["is"]])
        for s in c["gate"]["steps"]:
            w.writerow(["steps to a credit", s["step"], "", s["state"], "", " ".join(s["reasons"])])
        w.writerow(["steps to a credit", "RESULT", "", c["gate"]["status"], "", c["gate"]["is"]])
        text = "\ufeff" + out.getvalue()
    audit(db, principal, "geo_record.export", "geo_record", d["id"], {"format": fmt, "version": d["version"]})
    db.commit()
    return text, hashlib.sha256(text.encode()).hexdigest(), d


# --- demonstration -----------------------------------------------------------------------------------------

@lru_cache(maxsize=1)
def _demo_scenes(area_ha) -> list:
    """Description, file hash and quality of each packaged scene: the same for every demonstration workspace, so worked out once."""
    polygon, out = gs.read(package()["area"]), []
    site = SimpleNamespace(content={"area_ha": area_ha})
    for sha256, path in package()["paths"].items():
        scene = gr.unpack(path.read_bytes())
        out.append((gr.Scene(scene.meta, {}), sha256, _quality(site, polygon, scene)))
    return out


def seed_demo(db, contributor, reviewer) -> str:
    """The public example coast with its packaged images. Nobody's land, no project, no field records."""
    p = package()
    site = save_site(db, contributor, {"name": p["title"], "name_bn": p["title_bn"], "ecosystem": "MANGROVE", "visibility": "PUBLIC_AREA", "purpose": p["notice"], "holder": None, "consent": False, "methodology": None, "geometry": p["area"]})
    for scene, sha256, q in _demo_scenes(site.content["area_ha"]):
        store_scene(db, contributor, site.record_key, scene, sha256, q)
    review(db, reviewer, site.id, "REVIEWED", "Outline checked against the image of the coast")
    return site.record_key
