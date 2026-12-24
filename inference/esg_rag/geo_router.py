"""HTTP layer of the Earth Observatory (mounted under /api/esg/geo). Rules are in geo_service."""
import datetime as dt
from typing import Annotated, Dict, List, Literal, Optional, Union

from fastapi import APIRouter, Depends, Query, Response
from pydantic import Field
from sqlalchemy.orm import Session

from . import geo_layers, geo_raster, geo_service as service
from .auth import Principal, require
from .capabilities import capability
from .compliance_router import Amount, Id, Short, Strict, Text, Versioned
from .database import get_db
from .geo_tables import DECISIONS
from .ledger_router import run
from .ratelimit import limited

router = APIRouter(prefix="/geo", tags=["Earth Observatory"])
Index = Literal[tuple(geo_raster.INDICES)]
Layer = Literal[(*geo_layers.OPTICAL, "land_cover")]
Methodology = Optional[Literal[tuple(service.methods()["methodologies"])]]
PRIVATE = {"Cache-Control": "private, no-store"}


class SiteIn(Versioned):
    name: str = Field(min_length=1, max_length=200)
    ecosystem: Literal[service.ECOSYSTEMS]
    geometry: Dict = Field(description="One GeoJSON polygon in longitude and latitude, or with its projection named in crs")
    crs: Optional[str] = Field(None, max_length=40)
    holder: Optional[Short] = Field(None, description="A label for the holder of the land. Not a name or a phone number")
    consent: bool = False
    purpose: Optional[Text] = None
    methodology: Methodology = None


class SceneIn(Strict):
    source: Literal["sentinel-2", "landsat", "worldcover"]
    item_id: Optional[str] = Field(None, max_length=100, pattern=r"^[A-Za-z0-9_.-]+$")


class ChangeIn(Strict):
    before_id: Id
    after_id: Id
    confirm_id: Optional[Id] = None
    index: Literal["ndvi", "nbr"] = "ndvi"


class ReviewIn(Strict):
    decision: Literal[DECISIONS]
    comment: str = Field(min_length=3, max_length=2000)
    verifier: Optional[Short] = None
    evidence_id: Optional[Id] = None


class FieldBase(Strict):
    observed_on: dt.date
    surveyor: str = Field(min_length=1, max_length=80, description="Who was there: a role or a code, not a phone number")
    position: Optional[Annotated[List[float], Field(min_length=2, max_length=2)]] = None
    note: Optional[Text] = None
    documents: List[Id] = Field(default_factory=list, max_length=20)


class Visit(FieldBase):
    type: Literal["VISIT"]


class Tree(Strict):
    species: str = Field("", max_length=60)
    dbh_cm: float = Field(gt=0, le=400)
    height_m: Optional[float] = Field(None, gt=0, le=100)
    wood_density: Optional[float] = Field(None, gt=0, le=2000)


class Subplot(Strict):
    min_dbh: float = Field(0, ge=0, le=400)
    max_dbh: Optional[float] = Field(None, gt=0, le=400)
    area_ha: float = Field(gt=0, le=10)


class TreePlot(FieldBase):
    type: Literal["TREE_PLOT"]
    protocol: Short
    stratum: Optional[Short] = None
    equation: str = Field(max_length=40)
    design: List[Subplot] = Field(min_length=1, max_length=6)
    trees: List[Tree] = Field(min_length=1, max_length=500)


class Season(Strict):
    start: Optional[dt.date] = None
    end: Optional[dt.date] = None
    established: Optional[dt.date] = None
    method: Optional[Literal["TRANSPLANTED", "DIRECT_SEEDED"]] = None
    irrigation_controlled: Optional[bool] = None
    nitrogen_kg_ha: Optional[Amount] = None
    organic_input_t_ha: Optional[Amount] = None
    yield_t_ha: Optional[Amount] = None
    straw: Optional[Short] = None
    baseline_practice: Optional[Text] = None
    soil_carbon_checked: Optional[bool] = None


class Reading(Strict):
    date: dt.date
    level_cm: float = Field(ge=-100, le=200)


class WaterLevel(FieldBase):
    type: Literal["WATER_LEVEL"]
    season: Season = Season()
    readings: List[Reading] = Field(default_factory=list, max_length=300)


class Coast(FieldBase):
    type: Literal["COAST"]
    species: Optional[Short] = None
    planted: Optional[int] = Field(None, ge=0, le=100_000_000)
    survivors: Optional[int] = Field(None, ge=0, le=100_000_000)
    counted_of: Optional[int] = Field(None, ge=1, le=100_000_000)
    salinity_ppt: Optional[float] = Field(None, ge=0, le=100)
    tide: Optional[Literal["LOW", "RISING", "HIGH", "FALLING"]] = None
    soil_cores: Optional[int] = Field(None, ge=0, le=10_000)
    hydrology: Optional[Text] = None
    sea_level_assessed: Optional[bool] = None


class CoverPoint(FieldBase):
    type: Literal["LAND_COVER_POINT"]
    land_cover: Literal[tuple(n for n, _ in geo_layers.COVER.values())]


class Batch(Strict):
    feedstock_type: Optional[Short] = None
    feedstock_is_waste: Optional[bool] = None
    feedstock_wet_kg: Optional[Amount] = None
    moisture_pct: Optional[float] = Field(None, ge=0, lt=100)
    pyrolysis_method: Optional[Short] = None
    temperature_c: Optional[float] = Field(None, ge=0, le=1500)
    gases_burned: Optional[bool] = None
    energy_input_kwh: Optional[Amount] = None
    biochar_dry_kg: Optional[Amount] = None
    organic_carbon_pct: Optional[float] = Field(None, gt=0, le=100)
    h_to_corg: Optional[float] = Field(None, ge=0, le=5)
    laboratory: Optional[Short] = None
    transport_km: Optional[Amount] = None
    applied_kg: Optional[Amount] = None
    applied_on: Optional[dt.date] = None
    applied_where: Optional[Short] = None
    produced_on: Optional[dt.date] = None
    lifecycle_boundary: Optional[Short] = None


class BiocharBatch(FieldBase):
    type: Literal["BIOCHAR_BATCH"]
    batch: Batch


class LandDocument(FieldBase):
    type: Literal["LAND_DOCUMENT"]
    about: Literal["LAND_RIGHTS", "ADDITIONALITY", "LEAKAGE", "PERMANENCE"]


class FieldIn(Strict):
    client_key: str = Field(min_length=8, max_length=64, pattern=r"^[A-Za-z0-9_-]+$", description="Made on the device. Sending the same draft twice stores it once")
    record: Annotated[Union[Visit, TreePlot, WaterLevel, Coast, CoverPoint, BiocharBatch, LandDocument], Field(discriminator="type")]


class PlotIn(Strict):
    x: float = Field(ge=-1e8, le=1e8)
    y: float = Field(ge=-1e8, le=1e8)
    ecoregion: Optional[Short] = None
    tenure: Optional[Short] = None
    jurisdiction: Optional[Short] = None
    programme: Optional[Short] = None
    in_project: bool = False
    index: List[Optional[float]] = Field(min_length=3, max_length=40)


class ControlsIn(Strict):
    years: List[int] = Field(min_length=3, max_length=40)
    start: int = Field(ge=1980, le=2100)
    k: int = Field(1, ge=1, le=10)
    minimum_distance_m: float = Field(1000, ge=0, le=100_000)
    origin_note: str = Field(min_length=3, max_length=500)
    project: List[PlotIn] = Field(min_length=1, max_length=200)
    donors: List[PlotIn] = Field(min_length=1, max_length=2000)


Read, Write, Map, Fetch = Depends(require("read")), Depends(require("write")), Depends(limited("map", "read")), Depends(limited("geo", "write"))
Db = Depends(get_db)
SceneId, Confirm = Annotated[str, Query(max_length=36)], Annotated[Optional[str], Query(max_length=36)]


@router.get("/overview")
def overview(p: Principal = Read, db: Session = Db):
    return {**run(service.overview, db, p), "capability": capability("satellite_statistics")}


@router.post("/sites", status_code=201)
def create_site(body: SiteIn, p: Principal = Fetch, db: Session = Db):
    return service.brief(run(service.save_site, db, p, {**body.model_dump(exclude={"base_version"}), "visibility": "PRIVATE"}))


@router.put("/sites/{site_id}", status_code=201)
def change_site(site_id: str, body: SiteIn, p: Principal = Fetch, db: Session = Db):
    return service.brief(run(service.save_site, db, p, {**body.model_dump(exclude={"base_version"}), "visibility": "PRIVATE"}, site_id, body.base_version))


@router.get("/sites/{site_id}/scenes")
def scenes(site_id: str, p: Principal = Read, db: Session = Db):
    return run(service.scenes, db, p, site_id)


@router.get("/sites/{site_id}/search")
def search(site_id: str, start: dt.date, end: dt.date, source: Literal["sentinel-2", "landsat"] = "sentinel-2", max_cloud: float = Query(30, ge=0, le=100), p: Principal = Fetch, db: Session = Db):
    """Asks the public catalogue. It receives a rounded box and no name."""
    return run(service.search, db, p, site_id, source, start, end, max_cloud)


@router.post("/sites/{site_id}/scenes", status_code=201)
def import_scene(site_id: str, body: SceneIn, p: Principal = Fetch, db: Session = Db):
    return service.brief(run(service.import_scene, db, p, site_id, body.source, body.item_id))


@router.get("/sites/{site_id}/layer")
def layer(site_id: str, scene_id: SceneId, name: Layer = "true_colour", p: Principal = Map, db: Session = Db):
    data, kind = run(service.layer, db, p, site_id, scene_id, name)
    return Response(data, media_type=kind, headers=PRIVATE)


@router.get("/sites/{site_id}/series")
def series(site_id: str, index: Index = "ndvi", p: Principal = Read, db: Session = Db):
    return run(service.series, db, p, site_id, index)


@router.get("/sites/{site_id}/change")
def change(site_id: str, before_id: SceneId, after_id: SceneId, confirm_id: Confirm = None, index: Literal["ndvi", "nbr"] = "ndvi", p: Principal = Map, db: Session = Db):
    return run(service.change, db, p, site_id, before_id, after_id, index, confirm_id)


@router.get("/sites/{site_id}/change-layer")
def change_layer(site_id: str, before_id: SceneId, after_id: SceneId, confirm_id: Confirm = None, index: Literal["ndvi", "nbr"] = "ndvi", p: Principal = Map, db: Session = Db):
    data, kind = run(service.change_layer, db, p, site_id, before_id, after_id, index, confirm_id)
    return Response(data, media_type=kind, headers=PRIVATE)


@router.post("/sites/{site_id}/change", status_code=201)
def save_change(site_id: str, body: ChangeIn, p: Principal = Write, db: Session = Db):
    return service.brief(run(service.save_change, db, p, site_id, body.before_id, body.after_id, body.index, body.confirm_id))


@router.get("/sites/{site_id}/point")
def point(site_id: str, lon: float = Query(ge=-180, le=180), lat: float = Query(ge=-90, le=90), p: Principal = Map, db: Session = Db):
    return run(service.point, db, p, site_id, lon, lat)


@router.get("/sites/{site_id}/records")
def records(site_id: str, kind: Literal["FIELD", "RESULT", "REPORT", "SITE"] = "FIELD", p: Principal = Read, db: Session = Db):
    return run(service.records, db, p, site_id, kind)


@router.post("/sites/{site_id}/field", status_code=201)
def save_field(site_id: str, body: FieldIn, p: Principal = Depends(limited("upload", "write")), db: Session = Db):
    return service.brief(run(service.save_field, db, p, site_id, body.record.model_dump(), body.client_key))


@router.get("/sites/{site_id}/assessment")
def assessment(site_id: str, p: Principal = Read, db: Session = Db):
    return run(service.assess, db, p, site_id)


@router.get("/sites/{site_id}/calibration")
def calibration(site_id: str, index: Index = "ndvi", p: Principal = Map, db: Session = Db):
    """Whether accepted field plots support a biomass estimate from the images. The usual answer is a refusal with reasons."""
    return run(service.calibration, db, p, site_id, index)


@router.post("/sites/{site_id}/controls", status_code=201)
def controls(site_id: str, body: ControlsIn, p: Principal = Fetch, db: Session = Db):
    return service.brief(run(service.save_controls, db, p, site_id, body.model_dump()))


@router.get("/sites/{site_id}/gate")
def gate(site_id: str, p: Principal = Read, db: Session = Db):
    return run(service.gate, db, p, site_id)


@router.post("/sites/{site_id}/reports", status_code=201)
def save_report(site_id: str, p: Principal = Fetch, db: Session = Db):
    return service.brief(run(service.save_report, db, p, site_id))


@router.get("/records/{record_id}")
def record(record_id: str, p: Principal = Read, db: Session = Db):
    return run(service.record, db, p, record_id)


@router.post("/records/{record_id}/review", status_code=201)
def review(record_id: str, body: ReviewIn, p: Principal = Read, db: Session = Db):
    return run(service.review, db, p, record_id, body.decision, body.comment, body.verifier, body.evidence_id)


@router.get("/records/{record_id}/check")
def check(record_id: str, p: Principal = Map, db: Session = Db):
    return run(service.check, db, p, record_id)


@router.get("/records/{record_id}/export")
def export(record_id: str, format: Literal["json", "csv"] = "json", p: Principal = Read, db: Session = Db):
    text, digest, d = run(service.export, db, p, record_id, format)
    name = f"{'DEMONSTRATION-' if d['data_origin'] == 'FICTIONAL_DEMONSTRATION' else ''}monitoring-summary-v{d['version']}-{digest[:8]}.{format}"
    return Response(text, media_type="application/json" if format == "json" else "text/csv; charset=utf-8", headers={
        "Content-Disposition": f'attachment; filename="{name}"', "X-Content-SHA256": digest, "X-Data-Class": d["data_origin"], **PRIVATE})
