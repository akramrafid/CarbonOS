"""
Parcels: checks a boundary and measures it on the ellipsoid. No database, no clock.

A boundary that is wrong is refused with a code, never repaired in silence: a repaired outline is another piece of land.
Messages carry no coordinates, because they end up in logs and on other people's screens.
"""
import hashlib
import json
import math

import shapely
from pyproj import CRS, Geod, Transformer
from pyproj.exceptions import CRSError
from shapely.geometry import MultiPolygon, Polygon, mapping, shape
from shapely.geometry.polygon import orient
from shapely.ops import transform as reproject

MAX_VERTICES = 2_000
MIN_HA, MAX_HA = 0.02, 20_000  # two Sentinel-2 pixels; a window of about 14 by 14 km
WGS84 = Geod(ellps="WGS84")
BANGLADESH = (88.0, 20.3, 92.8, 26.8)
_LONLAT = {"EPSG:4326", "OGC:CRS84"}


class GeoProblem(ValueError):
    def __init__(self, code, detail):
        super().__init__(detail)
        self.code, self.detail = code, detail


def _numbers(node, out):
    if isinstance(node, (list, tuple)) and node and all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in node):
        if len(node) not in (2, 3) or not all(math.isfinite(v) for v in node):
            raise GeoProblem("GEOMETRY_NOT_READABLE", "Every corner needs two finite numbers")
        out.append((float(node[0]), float(node[1])))
        if len(out) > MAX_VERTICES:
            raise GeoProblem("TOO_MANY_CORNERS", f"The boundary has more than {MAX_VERTICES} corners")
    elif isinstance(node, (list, tuple)):
        for part in node:
            _numbers(part, out)
    else:
        raise GeoProblem("GEOMETRY_NOT_READABLE", "The coordinates are not lists of numbers")
    return out


def _bare(geojson):
    if not isinstance(geojson, dict):
        raise GeoProblem("GEOMETRY_NOT_READABLE", "Send one GeoJSON polygon")
    crs = geojson.get("crs")
    if geojson.get("type") == "FeatureCollection":
        parts = geojson.get("features")
        if not isinstance(parts, list) or len(parts) != 1:
            raise GeoProblem("ONE_PARCEL_AT_A_TIME", "Send exactly one parcel")
        inner, more = _bare(parts[0])
        return inner, more or crs
    if geojson.get("type") == "Feature":
        inner, more = _bare(geojson.get("geometry"))
        return inner, more or crs
    return geojson, crs


def _crs_name(member, given):
    if given:
        return given
    if member is None:
        return "EPSG:4326"  # GeoJSON without a statement is longitude and latitude (RFC 7946)
    name = str((member.get("properties") or {}).get("name", "")) if isinstance(member, dict) else ""
    if not name:
        raise GeoProblem("PROJECTION_NOT_READABLE", "The file names a projection that cannot be read")
    return "OGC:CRS84" if "CRS84" in name else "EPSG:" + name.replace("::", ":").rsplit(":", 1)[-1]


def read(geojson, crs=None):
    """A valid polygon in longitude and latitude, or a GeoProblem."""
    geojson, member = _bare(geojson)
    if geojson.get("type") not in ("Polygon", "MultiPolygon"):
        raise GeoProblem("NOT_A_POLYGON", "A parcel is a polygon or several polygons")
    points = _numbers(geojson.get("coordinates"), [])
    if len(points) < 4:
        raise GeoProblem("GEOMETRY_NOT_READABLE", "A polygon needs at least three corners and returns to the first")
    name = _crs_name(member, crs)
    if name not in _LONLAT:
        try:
            system = CRS.from_user_input(name)
        except CRSError:
            raise GeoProblem("PROJECTION_NOT_READABLE", "The projection is not known") from None
        change = Transformer.from_crs(system, "EPSG:4326", always_xy=True).transform
    else:
        change = None
        if any(abs(x) > 180 or abs(y) > 90 for x, y in points):
            if all(abs(x) <= 90 and abs(y) <= 180 for x, y in points):
                raise GeoProblem("COORDINATES_SWAPPED", "Latitude stands before longitude. GeoJSON writes longitude first")
            raise GeoProblem("PROJECTION_MISSING", "The numbers are not degrees. State the projection of the file")
    try:
        polygon = shape({"type": geojson["type"], "coordinates": geojson["coordinates"]})
    except Exception:  # shapely raises several kinds for rings that are not rings
        raise GeoProblem("GEOMETRY_NOT_READABLE", "The rings of the polygon cannot be read") from None
    polygon = shapely.force_2d(polygon)
    if polygon.is_empty:
        raise GeoProblem("GEOMETRY_NOT_READABLE", "The polygon is empty")
    if not polygon.is_valid:
        raise GeoProblem("BOUNDARY_CROSSES_ITSELF", "The boundary crosses or touches itself. Correct the outline and send it again")
    if change:
        polygon = reproject(change, polygon)
        if not all(math.isfinite(v) for v in polygon.bounds):
            raise GeoProblem("OUTSIDE_THE_PROJECTION", "The numbers do not fit the projection")
    west, south, east, north = polygon.bounds
    if east - west > 180:
        raise GeoProblem("CROSSES_THE_DATE_LINE", "Parcels across the 180th meridian are not supported")
    inside = lambda w, s, e, n: BANGLADESH[0] <= w and BANGLADESH[1] <= s and e <= BANGLADESH[2] and n <= BANGLADESH[3]
    if not inside(west, south, east, north) and inside(south, west, north, east):
        raise GeoProblem("COORDINATES_SWAPPED", "Latitude stands before longitude. GeoJSON writes longitude first")
    size = area_ha(polygon)
    if size < MIN_HA:
        raise GeoProblem("PARCEL_TOO_SMALL", f"The parcel is smaller than {MIN_HA} ha, less than two satellite pixels")
    if size > MAX_HA:
        raise GeoProblem("PARCEL_TOO_LARGE", f"The parcel is larger than {MAX_HA:,} ha. Divide it")
    return polygon


def area_ha(polygon) -> float:
    """Area on the WGS84 ellipsoid with geodesic edges, holes taken out."""
    parts = polygon.geoms if isinstance(polygon, MultiPolygon) else [polygon]
    return sum(WGS84.geometry_area_perimeter(orient(p))[0] for p in parts) / 1e4


def utm(polygon) -> int:
    x, y = polygon.centroid.coords[0]
    return (32600 if y >= 0 else 32700) + min(60, int((x + 180) // 6) + 1)


def project(polygon, epsg):
    return shapely.transform(polygon, Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True).transform, interleaved=False)


def geojson(polygon) -> dict:
    return json.loads(json.dumps(mapping(polygon)))


def fingerprint(polygon) -> str:
    """The same land gives the same hash, wherever its ring starts and in whichever direction it runs (to about 1 cm)."""
    same = shapely.normalize(shapely.set_precision(polygon, 1e-7))
    return hashlib.sha256(shapely.to_wkb(same, byte_order=1)).hexdigest()


def overlap_ha(one, other) -> float:
    if not one.intersects(other):
        return 0.0
    both = one.intersection(other)
    return sum(area_ha(p) for p in getattr(both, "geoms", [both]) if isinstance(p, (Polygon, MultiPolygon)) and not p.is_empty)


def conflicts(polygon, others) -> list:
    """What of `others` ({key: polygon}) lies on the same ground: the same parcel twice, or an overlap above 1 % of the smaller."""
    own, found = area_ha(polygon), []
    for key, other in others.items():
        shared = overlap_ha(polygon, other)
        if shared <= 0:
            continue
        size = area_ha(other)
        if shared / (own + size - shared) > 0.99:
            found.append({"key": key, "kind": "SAME_LAND", "ha": shared})
        elif shared / min(own, size) > 0.01:
            found.append({"key": key, "kind": "OVERLAP", "ha": shared})
    return found
