"""Stops the same land being recorded as two projects."""
import json
from typing import Any, Dict, Optional


class AoiOverlapError(Exception):
    pass


def _extract_ring_coords(geojson_str: str):
    if not geojson_str or not str(geojson_str).strip():
        return []
    data = json.loads(geojson_str) if isinstance(geojson_str, str) else geojson_str
    if isinstance(data, dict):
        if data.get("type") == "Feature":
            data = data.get("geometry")
        elif data.get("type") == "FeatureCollection" and data.get("features"):
            data = data["features"][0].get("geometry")
        if isinstance(data, dict) and data.get("type") == "Polygon":
            coords = data.get("coordinates") or []
            return [(float(pt[0]), float(pt[1])) for pt in (coords[0] if coords else [])]
        if isinstance(data, dict) and data.get("type") == "MultiPolygon":
            coords = data.get("coordinates") or []
            return [(float(pt[0]), float(pt[1])) for pt in (coords[0][0] if coords and coords[0] else [])]
    elif isinstance(data, list) and len(data) >= 3:
        return [(float(pt[1]), float(pt[0])) for pt in data]
    return []


def _ring_area(ring) -> float:
    if len(ring) < 3:
        return 0.0
    area = 0.0
    for i in range(len(ring)):
        x1, y1 = ring[i]
        x2, y2 = ring[(i + 1) % len(ring)]
        area += x1 * y2 - x2 * y1
    return abs(area) / 2.0


def _clip_polygons_area(subject_ring, clip_ring) -> float:
    """Sutherland-Hodgman polygon intersection area fallback when shapely is absent."""
    def _inside(p, cp1, cp2):
        return (cp2[0] - cp1[0]) * (p[1] - cp1[1]) - (cp2[1] - cp1[1]) * (p[0] - cp1[0]) >= 0

    def _intersect(s, e, cp1, cp2):
        dc = (cp1[0] - cp2[0], cp1[1] - cp2[1])
        dp = (s[0] - e[0], s[1] - e[1])
        n1 = cp1[0] * cp2[1] - cp1[1] * cp2[0]
        n2 = s[0] * e[1] - s[1] * e[0]
        denom = dc[0] * dp[1] - dc[1] * dp[0]
        if abs(denom) < 1e-18:
            return e
        return ((n1 * dp[0] - n2 * dc[0]) / denom, (n1 * dp[1] - n2 * dc[1]) / denom)

    # Ensure counter-clockwise orientation for clip_ring
    def _signed_area(r):
        return sum(r[i][0] * r[(i + 1) % len(r)][1] - r[(i + 1) % len(r)][0] * r[i][1] for i in range(len(r)))

    s_pts = list(subject_ring[:-1] if len(subject_ring) > 3 and subject_ring[0] == subject_ring[-1] else subject_ring)
    c_pts = list(clip_ring[:-1] if len(clip_ring) > 3 and clip_ring[0] == clip_ring[-1] else clip_ring)
    if _signed_area(c_pts) < 0:
        c_pts.reverse()
    if _signed_area(s_pts) < 0:
        s_pts.reverse()

    output = s_pts
    cp1 = c_pts[-1]
    for cp2 in c_pts:
        input_list = output
        output = []
        if not input_list:
            break
        s = input_list[-1]
        for e in input_list:
            if _inside(e, cp1, cp2):
                if not _inside(s, cp1, cp2):
                    output.append(_intersect(s, e, cp1, cp2))
                output.append(e)
            elif _inside(s, cp1, cp2):
                output.append(_intersect(s, e, cp1, cp2))
            s = e
        cp1 = cp2
    return _ring_area(output)


def _polygon_intersection_pct(geo_new: str, geo_other: str) -> float:
    try:
        from shapely.geometry import shape, Polygon
        def _to_shp(raw):
            data = json.loads(raw) if isinstance(raw, str) else raw
            if isinstance(data, dict):
                if data.get("type") == "Feature":
                    data = data.get("geometry")
                elif data.get("type") == "FeatureCollection" and data.get("features"):
                    data = data["features"][0].get("geometry")
                g = shape(data)
            elif isinstance(data, list) and len(data) >= 3:
                ring = [(float(pt[1]), float(pt[0])) for pt in data]
                if ring[0] != ring[-1]:
                    ring.append(ring[0])
                g = Polygon(ring)
            else:
                return None
            return g if g.is_valid else g.buffer(0)

        g1, g2 = _to_shp(geo_new), _to_shp(geo_other)
        if g1 is None or g2 is None or g1.is_empty or g2.is_empty:
            return 0.0
        inter = g1.intersection(g2)
        if inter.is_empty or inter.area <= 1e-8:
            return 0.0
        return round(min(100.0, (inter.area / max(g1.area, 1e-12)) * 100.0), 2)
    except ImportError:
        r1 = _extract_ring_coords(geo_new)
        r2 = _extract_ring_coords(geo_other)
        if len(r1) < 3 or len(r2) < 3:
            return 0.0
        a1 = _ring_area(r1)
        if a1 <= 1e-12:
            return 0.0
        inter_area = _clip_polygons_area(r1, r2)
        if inter_area <= 1e-8:
            return 0.0
        return round(min(100.0, (inter_area / a1) * 100.0), 2)


def check_aoi_polygon_overlap(
    new_polygon_geojson: str,
    existing_projects,
    exclude_project_id: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Checks spatial overlap between a candidate project's boundary polygon and existing
    active/positive-list projects (excluding revoked LoAs or excluded self ID).
    Raises AoiOverlapError if intersection area > 1e-8 sq degrees (~0.01 ha).
    """
    if not _extract_ring_coords(new_polygon_geojson):
        return {"checked": False, "overlaps": []}

    overlaps = []
    for proj in existing_projects:
        if exclude_project_id and str(proj.id) == str(exclude_project_id):
            continue
        if getattr(proj, "article62_loa_status", "") == "REVOKED":
            continue
        other_geo = getattr(proj, "polygon_geojson", "")
        if not other_geo:
            continue
        overlap_pct = _polygon_intersection_pct(new_polygon_geojson, other_geo)
        if overlap_pct > 0.0:
            overlaps.append(overlap_pct)

    if overlaps:
        # The other project may belong to another tenant, so it is not named.
        raise AoiOverlapError("This boundary overlaps a project that is already recorded.")
    return {"checked": True, "overlaps": []}
