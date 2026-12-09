"""Build the SVG geometry used by the Phase 02 marketing globe and Bangladesh atlas.

Source data: Natural Earth (public domain), pinned to nvkelso/natural-earth-vector commit
ca96624a56bd078437bca8184e78163e5039ad19. Download these files into one folder first:

    ne_110m_land.geojson, ne_50m_admin_0_countries.geojson, ne_10m_rivers_lake_centerlines.geojson

    python -I scripts/build_marketing_geography.py <folder-with-geojson> src/components/marketing/geo [public/marketing/geo]

Writes geometry.js / atlasPoints.js and, into the public folder, static SVG images (globe.svg, atlas-base.svg,
atlas-rivers.svg) so the heavy path data is a cacheable image instead of being duplicated in the page HTML and the
React Server Components payload. Colours are Obsidian Forest tokens (src/styles/tokens.css): these images only appear
in bands pinned to the dark theme.

Standard library only. The output is deterministic for the same inputs.
"""

import hashlib
import json
import math
import sys
from pathlib import Path

GLOBE_CENTER = (90.3, 23.7)  # lon, lat: Bangladesh
GLOBE_RADIUS = 480.0
GLOBE_OFFSET = 500.0
ATLAS_BOX = (87.9, 20.55, 92.75, 26.7)  # lon_min, lat_min, lon_max, lat_max
ATLAS_SCALE = 120.0  # SVG units per degree of latitude
RIVER_NAMES = {"Ganges", "Brahmaputra", "Tista"}

PLACES = [
    # name, lon, lat — city/area coordinates (public gazetteer values, rounded to 0.01°)
    ("dhaka", 90.41, 23.81),
    ("gazipur", 90.42, 24.00),
    ("savar", 90.27, 23.86),
    ("narayanganj", 90.50, 23.62),
    ("chattogram", 91.78, 22.36),
    ("khulna", 89.54, 22.85),
    ("rangpur", 89.25, 25.75),
    ("rajshahi", 88.60, 24.37),
    ("sylhet", 91.87, 24.90),
    ("sundarbans", 89.25, 21.95),  # approximate centre of the mangrove belt, not an extent
]


def simplify(points, tolerance):
    """Douglas-Peucker on a list of (x, y) points."""
    if len(points) < 3:
        return points
    start, end = points[0], points[-1]
    dx, dy = end[0] - start[0], end[1] - start[1]
    norm = math.hypot(dx, dy) or 1e-12
    max_dist, index = -1.0, 0
    for i in range(1, len(points) - 1):
        px, py = points[i]
        dist = abs(dy * px - dx * py + end[0] * start[1] - end[1] * start[0]) / norm
        if dist > max_dist:
            max_dist, index = dist, i
    if max_dist <= tolerance:
        return [start, end]
    left = simplify(points[: index + 1], tolerance)
    right = simplify(points[index:], tolerance)
    return left[:-1] + right


def simplify_ring(points, tolerance):
    """A closed ring starts and ends on the same point, which degenerates Douglas-Peucker: simplify two halves."""
    if len(points) < 8:
        return points
    mid = len(points) // 2
    return simplify(points[: mid + 1], tolerance)[:-1] + simplify(points[mid:], tolerance)


def path_from_rings(rings, closed=True):
    parts = []
    for ring in rings:
        if len(ring) < 2:
            continue
        head = f"M{ring[0][0]:.1f} {ring[0][1]:.1f}"
        body = "".join(f"L{x:.1f} {y:.1f}" for x, y in ring[1:])
        parts.append(head + body + ("Z" if closed else ""))
    return "".join(parts)


# --- orthographic globe -----------------------------------------------------------------------

def ortho(lon, lat):
    lon0, lat0 = map(math.radians, GLOBE_CENTER)
    lam, phi = math.radians(lon), math.radians(lat)
    cos_c = math.sin(lat0) * math.sin(phi) + math.cos(lat0) * math.cos(phi) * math.cos(lam - lon0)
    x = math.cos(phi) * math.sin(lam - lon0)
    y = math.cos(lat0) * math.sin(phi) - math.sin(lat0) * math.cos(phi) * math.cos(lam - lon0)
    return x, y, cos_c >= 0


def globe_point(x, y, visible):
    if not visible:  # clamp to the limb so land crossing the horizon closes along the edge
        r = math.hypot(x, y) or 1e-12
        x, y = x / r, y / r
    return GLOBE_OFFSET + x * GLOBE_RADIUS, GLOBE_OFFSET - y * GLOBE_RADIUS


def globe_rings(features, tolerance):
    rings = []
    for feature in features:
        geom = feature["geometry"]
        polygons = geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]
        for polygon in polygons:
            for ring in polygon:
                projected = [ortho(lon, lat) for lon, lat, *_ in ring]
                if not any(v for _, _, v in projected):
                    continue
                pts = [globe_point(x, y, v) for x, y, v in projected]
                pts = simplify_ring(pts, tolerance)
                if len(pts) >= 4:
                    rings.append(pts)
    return rings


def graticule_lines(step=20, sample=4):
    lines = []

    def runs(coords):
        current = []
        for lon, lat in coords:
            x, y, visible = ortho(lon, lat)
            if visible:
                current.append(globe_point(x, y, True))
            elif current:
                lines.append(current)
                current = []
        if current:
            lines.append(current)

    for lon in range(-180, 180, step):
        runs([(lon, lat) for lat in range(-80, 81, sample)])
    for lat in range(-60, 61, step):
        runs([(lon, lat) for lon in range(-180, 181, sample)])
    return [line for line in lines if len(line) > 1]


# --- Bangladesh atlas -------------------------------------------------------------------------

def atlas_point(lon, lat):
    lon_min, _, _, lat_max = ATLAS_BOX
    k = math.cos(math.radians(23.7))
    return (lon - lon_min) * ATLAS_SCALE * k, (lat_max - lat) * ATLAS_SCALE


def atlas_size():
    _, lat_min, lon_max, _ = ATLAS_BOX
    w, h = atlas_point(lon_max, lat_min)
    return round(w, 1), round(h, 1)


def in_box(lon, lat, pad=0.6):
    lon_min, lat_min, lon_max, lat_max = ATLAS_BOX
    return lon_min - pad <= lon <= lon_max + pad and lat_min - pad <= lat <= lat_max + pad


def atlas_country_rings(feature, tolerance):
    geom = feature["geometry"]
    polygons = geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]
    rings = []
    for polygon in polygons:
        ring = polygon[0]
        if not any(in_box(lon, lat) for lon, lat, *_ in ring):
            continue
        pts = simplify_ring([atlas_point(lon, lat) for lon, lat, *_ in ring], tolerance)
        if len(pts) >= 4:
            rings.append(pts)
    return rings


def atlas_rivers(rivers, tolerance):
    out = {}
    for feature in rivers["features"]:
        name = feature["properties"].get("name")
        if name not in RIVER_NAMES:
            continue
        geom = feature["geometry"]
        lines = geom["coordinates"] if geom["type"] == "MultiLineString" else [geom["coordinates"]]
        for line in lines:
            kept = [(lon, lat) for lon, lat, *_ in line if in_box(lon, lat, pad=0.2)]
            if len(kept) < 2:
                continue
            pts = simplify([atlas_point(lon, lat) for lon, lat in kept], tolerance)
            out.setdefault(name, []).append(pts)
    return {name: path_from_rings(lines, closed=False) for name, lines in sorted(out.items())}


TOKENS = {
    "canvas": "#091612", "muted": "#0C1B16", "surface": "#11231D", "elevated": "#172F27", "border": "#4F786A",
    "fg": "#EAF3EC", "fg_muted": "#95B0A4", "accent": "#A4E66E", "accent_hover": "#B8EE8A", "delta": "#56C6AD",
}


def globe_svg(land, bgd, graticule):
    t = TOKENS
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 1000" width="1000" height="1000">'
        '<defs>'
        f'<radialGradient id="h" cx="50%" cy="50%" r="50%"><stop offset="88%" stop-color="{t["delta"]}" stop-opacity="0.16"/>'
        f'<stop offset="100%" stop-color="{t["delta"]}" stop-opacity="0"/></radialGradient>'
        f'<radialGradient id="s" cx="34%" cy="28%" r="78%"><stop offset="0%" stop-color="{t["fg"]}" stop-opacity="0.10"/>'
        f'<stop offset="62%" stop-color="{t["canvas"]}" stop-opacity="0"/><stop offset="100%" stop-color="{t["canvas"]}" stop-opacity="0.72"/></radialGradient>'
        '<clipPath id="c"><circle cx="500" cy="500" r="480"/></clipPath></defs>'
        '<circle cx="500" cy="500" r="500" fill="url(#h)"/>'
        f'<circle cx="500" cy="500" r="480" fill="{t["muted"]}"/>'
        '<g clip-path="url(#c)">'
        f'<path d="{graticule}" fill="none" stroke="{t["border"]}" stroke-opacity="0.35" stroke-width="1"/>'
        f'<path d="{land}" fill="{t["elevated"]}" stroke="{t["border"]}" stroke-opacity="0.9" stroke-width="1.1"/>'
        f'<path d="{bgd}" fill="{t["accent"]}" stroke="{t["accent_hover"]}" stroke-width="1.5"/>'
        '<circle cx="500" cy="500" r="480" fill="url(#s)"/></g>'
        f'<circle cx="500" cy="500" r="480" fill="none" stroke="{t["delta"]}" stroke-opacity="0.55" stroke-width="1.5"/>'
        '</svg>\n'
    )


def atlas_base_svg(width, height, country, neighbours):
    t = TOKENS
    k = ATLAS_SCALE * math.cos(math.radians(23.7))
    lon_min, lat_min, lon_max, lat_max = ATLAS_BOX
    grid = []
    for lon in range(88, 93):
        if lon_min < lon < lon_max:
            x = (lon - lon_min) * k
            grid.append(f'<line x1="{x:.1f}" x2="{x:.1f}" y1="0" y2="{height}"/><text x="{x + 4:.1f}" y="{height - 8}" stroke="none">{lon}°E</text>')
    for lat in range(21, 27):
        if lat_min < lat < lat_max:
            y = (lat_max - lat) * ATLAS_SCALE
            grid.append(f'<line x1="0" x2="{width}" y1="{y:.1f}" y2="{y:.1f}"/><text x="6" y="{y - 4:.1f}" stroke="none">{lat}°N</text>')
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}">'
        f'<rect width="{width}" height="{height}" fill="{t["muted"]}"/>'
        f'<g stroke="{t["border"]}" stroke-opacity="0.28" stroke-width="0.8" stroke-dasharray="2 4" fill="{t["fg_muted"]}" '
        f'font-family="ui-monospace, Menlo, Consolas, monospace" font-size="10">{"".join(grid)}</g>'
        f'<path d="{neighbours}" fill="{t["surface"]}" stroke="{t["border"]}" stroke-opacity="0.5" stroke-width="0.8"/>'
        f'<path d="{country}" fill="{t["elevated"]}" stroke="{t["accent"]}" stroke-width="1.6" stroke-linejoin="round"/>'
        '</svg>\n'
    )


def atlas_rivers_svg(width, height, river_paths):
    t = TOKENS
    paths = "".join(f'<path d="{d}"/>' for _, d in sorted(river_paths.items()))
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}">'
        f'<g fill="none" stroke="{t["delta"]}" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">{paths}</g>'
        '</svg>\n'
    )


def main(source_dir, out_dir, public_dir="public/marketing/geo"):
    src = Path(source_dir)
    files = {
        "land110": src / "ne_110m_land.geojson",
        "countries50": src / "ne_50m_admin_0_countries.geojson",
        "rivers10": src / "ne_10m_rivers_lake_centerlines.geojson",
    }
    digests = {key: hashlib.sha256(path.read_bytes()).hexdigest() for key, path in files.items()}
    land = json.loads(files["land110"].read_text(encoding="utf-8"))
    countries = json.loads(files["countries50"].read_text(encoding="utf-8"))
    rivers = json.loads(files["rivers10"].read_text(encoding="utf-8"))

    bgd = next(f for f in countries["features"] if f["properties"].get("ADM0_A3") == "BGD")
    neighbours = [f for f in countries["features"] if f["properties"].get("ADM0_A3") in ("IND", "MMR", "BTN", "NPL")]

    globe_land = path_from_rings(globe_rings(land["features"], 1.6))
    globe_bgd = path_from_rings(globe_rings([bgd], 0.4))
    graticule = path_from_rings(graticule_lines(), closed=False)

    width, height = atlas_size()
    atlas_bgd = path_from_rings(atlas_country_rings(bgd, 0.35))
    atlas_neighbours = path_from_rings([r for f in neighbours for r in atlas_country_rings(f, 1.2)])
    river_paths = atlas_rivers(rivers, 0.5)
    places = {name: [round(c, 1) for c in atlas_point(lon, lat)] for name, lon, lat in PLACES}
    globe_dhaka = [round(c, 1) for c in globe_point(*ortho(90.41, 23.81))]

    header = [
        "// Generated by scripts/build_marketing_geography.py — do not edit by hand.",
        "// Source: Natural Earth (public domain), nvkelso/natural-earth-vector@ca96624a56bd078437bca8184e78163e5039ad19.",
        f"// Input SHA-256: {json.dumps(digests)}",
    ]
    # Path data: imported only by server components, so it ships as HTML, not JavaScript.
    paths = header + [
        f"export const GLOBE_VIEWBOX = '0 0 {int(GLOBE_OFFSET * 2)} {int(GLOBE_OFFSET * 2)}';",
        f"export const GLOBE_RADIUS = {GLOBE_RADIUS};",
        f"export const GLOBE_DHAKA_POINT = {json.dumps(globe_dhaka)};",
        f"export const GLOBE_LAND_PATH = {json.dumps(globe_land)};",
        f"export const GLOBE_BANGLADESH_PATH = {json.dumps(globe_bgd)};",
        f"export const GLOBE_GRATICULE_PATH = {json.dumps(graticule)};",
        f"export const ATLAS_BANGLADESH_PATH = {json.dumps(atlas_bgd)};",
        f"export const ATLAS_NEIGHBOUR_PATH = {json.dumps(atlas_neighbours)};",
        f"export const ATLAS_RIVER_PATHS = {json.dumps(river_paths, sort_keys=True)};",
        "",
    ]
    # Small point data: safe to import from client components (labels are translated there).
    points = header + [
        f"export const ATLAS_VIEWBOX = '0 0 {width} {height}';",
        f"export const ATLAS_SIZE = {json.dumps([width, height])};",
        f"export const ATLAS_BOX = {list(ATLAS_BOX)};",
        f"export const ATLAS_PLACES = {json.dumps(places, sort_keys=True)};",
        "",
    ]
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    for name, body in (("geometry.js", paths), ("atlasPoints.js", points)):
        target = out / name
        target.write_text("\n".join(body), encoding="utf-8")
        print(f"wrote {target} ({target.stat().st_size} bytes)")
    pub = Path(public_dir)
    pub.mkdir(parents=True, exist_ok=True)
    for name, svg in (("globe.svg", globe_svg(globe_land, globe_bgd, graticule)),
                      ("atlas-base.svg", atlas_base_svg(width, height, atlas_bgd, atlas_neighbours)),
                      ("atlas-rivers.svg", atlas_rivers_svg(width, height, river_paths))):
        target = pub / name
        target.write_text(svg, encoding="utf-8")
        print(f"wrote {target} ({target.stat().st_size} bytes)")


if __name__ == "__main__":
    if len(sys.argv) not in (3, 4):
        sys.exit(__doc__)
    main(*sys.argv[1:])
