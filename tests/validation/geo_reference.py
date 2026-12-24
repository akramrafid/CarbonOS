"""
The figures of the Earth Observatory worked out a second time, from the published definitions and in plain Python.

Nothing of the service is imported here, and none of its libraries: no numpy, shapely, pyproj or OpenCV. The stored scene files are
read byte by byte. The projection follows Krueger's series, the area an equal-area cylinder, the clipping Sutherland and Hodgman.
One person wrote both this file and the service. It finds mistakes of arithmetic and of reading, not a wrong idea in both.
"""
import array
import ast
import json
import math
import struct
import zipfile
from collections import deque

A, F = 6378137.0, 1 / 298.257223563
E2 = F * (2 - F)


# --- the ellipsoid ------------------------------------------------------------------------------------------

def utm(lon, lat):
    """Easting and northing (north of the equator), Krueger's series to the fourth order in n."""
    zone = int((lon + 180) // 6) + 1
    n = F / (2 - F)
    a = [n / 2 - 2 * n**2 / 3 + 5 * n**3 / 16 + 41 * n**4 / 180, 13 * n**2 / 48 - 3 * n**3 / 5 + 557 * n**4 / 1440, 61 * n**3 / 240 - 103 * n**4 / 140, 49561 * n**4 / 161280]
    radius = A / (1 + n) * (1 + n**2 / 4 + n**4 / 64)
    phi, lam = math.radians(lat), math.radians(lon - (zone * 6 - 183))
    e = math.sqrt(E2)
    t = math.sinh(math.atanh(math.sin(phi)) - e * math.atanh(e * math.sin(phi)))
    xi, eta = math.atan2(t, math.cos(lam)), math.atanh(math.sin(lam) / math.sqrt(1 + t * t))
    x = eta + sum(c * math.cos(2 * j * xi) * math.sinh(2 * j * eta) for j, c in enumerate(a, 1))
    y = xi + sum(c * math.sin(2 * j * xi) * math.cosh(2 * j * eta) for j, c in enumerate(a, 1))
    return 0.9996 * radius * x + 500000.0, 0.9996 * radius * y


def _q(phi):
    """Area between the equator and a latitude for one radian of longitude."""
    s, e = math.sin(phi), math.sqrt(E2)
    return A * A * (1 - E2) / 2 * (s / (1 - E2 * s * s) + math.atanh(e * s) / e)


def hectares(rings):
    """Area on WGS84. Edges are straight in longitude and latitude; for parcels the difference to geodesic edges is below 1 in 10,000."""
    total = 0.0
    for i, r in enumerate(rings):
        part = 0.0
        for (x1, y1), (x2, y2) in zip(r, r[1:]):
            q = [_q(math.radians(y1 + (y2 - y1) * k / 4)) for k in range(5)]
            part += math.radians(x2 - x1) * (7 * q[0] + 32 * q[1] + 12 * q[2] + 32 * q[3] + 7 * q[4]) / 90
        total += abs(part) if i == 0 else -abs(part)
    return total / 1e4


# --- stored scenes ----------------------------------------------------------------------------------------------

def read_scene(path):
    """meta and {band: rows of numbers} of a stored file."""
    bands, meta = {}, None
    with zipfile.ZipFile(path) as z:
        for name in z.namelist():
            raw = z.read(name)
            assert raw[:6] == b"\x93NUMPY"
            size, start = (struct.unpack("<H", raw[8:10])[0], 10) if raw[6] == 1 else (struct.unpack("<I", raw[8:12])[0], 12)
            head = ast.literal_eval(raw[start:start + size].decode())
            values = array.array({"|u1": "B", "<u2": "H", "<i2": "h"}[head["descr"]], raw[start + size:])
            if name == "meta.npy":
                meta = json.loads(bytes(values))
                continue
            assert not head["fortran_order"]
            h, w = head["shape"]
            bands[name[:-4]] = [values[r * w:(r + 1) * w] for r in range(h)]
    return meta, bands


# --- parcel on the grid -------------------------------------------------------------------------------------

def _clip(ring, axis, limit, keep_above):
    out, inside = [], (lambda p: p[axis] >= limit) if keep_above else (lambda p: p[axis] <= limit)
    for p, q in zip(ring, ring[1:] + ring[:1]):
        if inside(p):
            out.append(p)
        if inside(p) != inside(q):
            k = (limit - p[axis]) / (q[axis] - p[axis])
            out.append((p[0] + k * (q[0] - p[0]), p[1] + k * (q[1] - p[1])))
    return out


def _flat(ring):
    return abs(sum(x1 * y2 - x2 * y1 for (x1, y1), (x2, y2) in zip(ring, ring[1:] + ring[:1]))) / 2


def shares(rings, x0, y0, px, h, w):
    """Share of every pixel inside the projected rings (the first is the outline, the others are holes)."""
    out = [[0.0] * w for _ in range(h)]
    for i, ring in enumerate(rings):
        ring = [tuple(p) for p in (ring[:-1] if tuple(ring[0]) == tuple(ring[-1]) else ring)]
        for r in range(h):
            top = y0 - r * px
            row = _clip(_clip(ring, 1, top - px, True), 1, top, False)
            if len(row) < 3:
                continue
            for c in range(w):
                left = x0 + c * px
                cell = _clip(_clip(row, 0, left, True), 0, left + px, False)
                if len(cell) > 2:
                    out[r][c] += (1 if i == 0 else -1) * _flat(cell) / (px * px)
    return out


# --- masks and indices --------------------------------------------------------------------------------------

SCL = {0: "NO_DATA", 1: "NO_DATA", 2: "VALID", 3: "SHADOW", 4: "VALID", 5: "VALID", 6: "WATER", 7: "VALID", 8: "CLOUD", 9: "CLOUD", 10: "CLOUD", 11: "SNOW"}


def quality(meta, bands):
    if meta["sensor"] == "sentinel-2":
        out = [[SCL.get(v, "NO_DATA") for v in row] for row in bands["scl"]]
        blue, red = (_coarser(reflectance(meta, bands[n]), meta["grid"]["ratio"]) for n in ("blue", "red"))
        for r, row in enumerate(out):
            for c, name in enumerate(row):  # haze test of Zhu and Woodcock 2012
                if name in ("VALID", "WATER") and blue[r][c] is not None and red[r][c] is not None and blue[r][c] - red[r][c] / 2 > 0.08:
                    row[c] = "CLOUD"
    else:
        def of(v):  # Landsat Collection 2: fill 0, dilated cloud 1, cirrus 2, cloud 3, shadow 4, snow 5, water 7
            on = lambda *bits: any(v & (1 << b) for b in bits)
            return "NO_DATA" if on(0) else "CLOUD" if on(1, 2, 3) else "SHADOW" if on(4) else "SNOW" if on(5) else "WATER" if on(7) else "VALID"
        out = [[of(v) for v in row] for row in bands["qa"]]
    h, w = len(out), len(out[0])
    near = set()
    for r in range(h):
        for c in range(w):
            if out[r][c] in ("CLOUD", "SHADOW"):
                near.update((i, j) for i in range(max(0, r - 2), min(h, r + 3)) for j in range(max(0, c - 2), min(w, c + 3)))
    for r, c in near:
        if out[r][c] in ("VALID", "WATER"):
            out[r][c] = "NEAR_CLOUD"
    return out


def reflectance(meta, band):
    def of(v):
        x = v * meta["scale"] + meta["offset"]
        return None if v == meta["nodata"] or x < -0.05 or x > 1.6 else max(x, 0.0)
    return [[of(v) for v in row] for row in band]


def _coarser(rows, k):
    if k == 1:
        return rows
    def mean(r, c):
        cell = [rows[r * k + i][c * k + j] for i in range(k) for j in range(k)]
        return None if None in cell else sum(cell) / len(cell)
    return [[mean(r, c) for c in range(len(rows[0]) // k)] for r in range(len(rows) // k)]


def difference_index(meta, bands, first, second, mask, coarse):
    """(first - second) / (first + second) on the fine or on the coarse grid; None where nothing is known."""
    k = meta["grid"]["ratio"]
    a, b = (reflectance(meta, bands[n]) for n in (first, second))
    if coarse:
        a, b = (_coarser(v, k) if n in ("blue", "green", "red", "nir") else v for v, n in ((a, first), (b, second)))
    step = 1 if coarse else k
    return [[None if x is None or y is None or x + y == 0 or mask[r // step][c // step] not in ("VALID", "WATER") else (x - y) / (x + y) for c, (x, y) in enumerate(zip(ra, rb))]
            for r, (ra, rb) in enumerate(zip(a, b))]


def open_water(meta, bands, mask):
    """True, False or None on the coarse grid: (MNDWI > NDVI or MNDWI > EVI2) and EVI2 < 0.1 (Zou et al. 2018)."""
    k = meta["grid"]["ratio"]
    mndwi = difference_index(meta, bands, "green", "swir16", mask, True)
    red, nir = (_coarser(reflectance(meta, bands[n]), k) for n in ("red", "nir"))
    def of(m, r, n):
        if None in (m, r, n) or n + r == 0:
            return None
        evi2 = 2.5 * (n - r) / (n + 2.4 * r + 1)
        return m > min((n - r) / (n + r), evi2) and evi2 < 0.1
    return [[of(*cell) for cell in zip(*rows)] for rows in zip(mndwi, red, nir)]


def finer(rows, k):
    return [[v for v in row for _ in range(k)] for row in rows for _ in range(k)]


def mean_of(values, share):
    pairs = [(v, s) for rv, rs in zip(values, share) for v, s in zip(rv, rs) if v is not None and s > 0]
    weight = sum(s for _, s in pairs)
    if not weight:
        return None, None
    mean = sum(v * s for v, s in pairs) / weight
    return mean, math.sqrt(sum(s * (v - mean) ** 2 for v, s in pairs) / weight)


def by_class(classes, share, area):
    total, out = sum(map(sum, share)), {}
    for rc, rs in zip(classes, share):
        for c, s in zip(rc, rs):
            out[c] = out.get(c, 0.0) + s
    return {c: v / total * area for c, v in out.items()}


# --- change -------------------------------------------------------------------------------------------------

def median(values):
    v = sorted(values)
    m = len(v) // 2
    return v[m] if len(v) % 2 else (v[m - 1] + v[m]) / 2


def change(before, after, wet_before, wet_after, floor=0.15, sigmas=3.0, smallest=5):
    """Classes of a pair of dates. wet_*: True, False or None (unseen) on the same grid."""
    h, w = len(before), len(before[0])
    out = [["UNKNOWN"] * w for _ in range(h)]
    seen = [[None not in (before[r][c], after[r][c], wet_before[r][c], wet_after[r][c]) for c in range(w)] for r in range(h)]
    d = {(r, c): after[r][c] - before[r][c] for r in range(h) for c in range(w) if seen[r][c] and not wet_before[r][c] and not wet_after[r][c]}
    shift = median(d.values())
    spread = 1.4826 * median(abs(v - shift) for v in d.values())
    limit = max(floor, sigmas * spread)
    hits = {"LOSS": set(), "GAIN": set(), "TO_WATER": set(), "TO_LAND": set()}
    for r in range(h):
        for c in range(w):
            if not seen[r][c]:
                continue
            a, b = wet_before[r][c], wet_after[r][c]
            out[r][c] = "WATER_BOTH" if a and b else "STEADY"
            if a != b:
                hits["TO_WATER" if b else "TO_LAND"].add((r, c))
            elif not a and abs(d[r, c] - shift) >= limit:
                hits["GAIN" if d[r, c] > shift else "LOSS"].add((r, c))
    for name, cells in hits.items():
        while cells:  # groups of pixels that touch, corners included
            group, queue = set(), deque([cells.pop()])
            while queue:
                r, c = queue.popleft()
                group.add((r, c))
                for n in [(r + i, c + j) for i in (-1, 0, 1) for j in (-1, 0, 1)]:
                    if n in cells:
                        cells.remove(n)
                        queue.append(n)
            if len(group) >= smallest:
                for r, c in group:
                    out[r][c] = name
    return out, {"shift": shift, "spread": spread, "threshold": limit}


def confirmed(first, second):
    def of(a, b):
        if "UNKNOWN" in (a, b):
            return "UNKNOWN"
        return a if a == b or a in ("STEADY", "WATER_BOTH") else "NOT_CONFIRMED"
    return [[of(a, b) for a, b in zip(ra, rb)] for ra, rb in zip(first, second)]


# --- trees, carbon, change of stock ---------------------------------------------------------------------------

def tree_kg(equation, dbh, height, density):
    """Mass in kg; density in g/cm3. Mahmood et al. 2019 uses kg/m3 in its logarithm, Chave et al. 2014 g/cm3 in its product."""
    if equation == "mahmood-2019-dhw":
        return 1.0222 * math.exp(-6.7189) * dbh**2.1634 * height**0.3752 * (1000 * density) ** 0.6895
    if equation == "mahmood-2019-dh":
        return 1.0362 * math.exp(-2.4317) * dbh**2.1341 * height**0.4953
    if equation == "mahmood-2019-d":
        return 1.0445 * math.exp(-1.9272) * dbh**2.3517
    return 0.0673 * (density * dbh * dbh * height) ** 0.976


def t_two_sided(df, level):
    """t value by adding up the density (Simpson) and halving the range."""
    norm = math.exp(math.lgamma((df + 1) / 2) - math.lgamma(df / 2)) / math.sqrt(df * math.pi)
    def middle(t, n=2000):
        f = [norm * (1 + (t * k / n) ** 2 / df) ** (-(df + 1) / 2) for k in range(n + 1)]
        return 2 * t / n / 3 * (f[0] + f[-1] + 4 * sum(f[1:-1:2]) + 2 * sum(f[2:-1:2]))
    lo, hi = 0.0, 700.0 if df == 1 else 40.0
    for _ in range(50):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if middle(mid) < level else (lo, mid)
    return lo


# --- matched plots (VM0047 v1.1, Appendix 1) --------------------------------------------------------------------

def inverse(m):
    n = len(m)
    a = [list(row) + [float(i == j) for j in range(n)] for i, row in enumerate(m)]
    for i in range(n):
        p = max(range(i, n), key=lambda r: abs(a[r][i]))
        a[i], a[p] = a[p], a[i]
        a[i] = [v / a[i][i] for v in a[i]]
        for r in range(n):
            if r != i:
                a[r] = [v - a[r][i] * u for v, u in zip(a[r], a[i])]
    return [row[n:] for row in a]


def distances(project, donors):
    both = project + donors
    k, n = len(both[0]), len(both)
    mean = [sum(r[j] for r in both) / n for j in range(k)]
    inv = inverse([[sum((r[i] - mean[i]) * (r[j] - mean[j]) for r in both) / (n - 1) for j in range(k)] for i in range(k)])
    def d(p, q):
        g = [x - y for x, y in zip(p, q)]
        return math.sqrt(max(0.0, sum(g[i] * inv[i][j] * g[j] for i in range(k) for j in range(k))))
    return [[d(p, q) for q in donors] for p in project]


def cheapest(cost):
    """Lowest total distance with no donor used twice: shortest augmenting paths found with Bellman and Ford."""
    n, m = len(cost), len(cost[0])
    owner = [None] * m
    for start in range(n):
        dist, via = [cost[start][j] for j in range(m)], [start] * m
        moved = True
        while moved:
            moved = False
            for j in range(m):
                i = owner[j]
                if i is None:
                    continue
                for q in range(m):
                    step = dist[j] - cost[i][j] + cost[i][q]
                    if step < dist[q] - 1e-12:
                        dist[q], via[q], moved = step, i, True
        j = min((q for q in range(m) if owner[q] is None), key=lambda q: dist[q])
        while True:
            i = via[j]
            j_before = next((q for q in range(m) if owner[q] == i), None)
            owner[j] = i
            if i == start:
                break
            j = j_before
    return sum(cost[i][j] for j, i in enumerate(owner) if i is not None)


def line(years, rows, weights):
    """Weighted slope and its standard error, point by point."""
    pts = [(t, v, w) for row, w in zip(rows, weights) for t, v in zip(years, row)]
    sw = sum(w for *_, w in pts)
    tm, vm = sum(w * t for t, _, w in pts) / sw, sum(w * v for _, v, w in pts) / sw
    stt = sum(w * (t - tm) ** 2 for t, _, w in pts)
    b = sum(w * (t - tm) * (v - vm) for t, v, w in pts) / stt
    n = len(pts)
    left = sum(w * (v - vm - b * (t - tm)) ** 2 for t, v, w in pts) / sw * n / (n - 2)
    return b, math.sqrt(left / n / (stt / sw))
