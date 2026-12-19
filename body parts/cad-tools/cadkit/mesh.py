"""Fast mesh-kernel (manifold3d) primitives and measurements, as used by the shoulder
generators (gen_actuator_3mf.py). Use for quick iteration and sweeps; write the final
STEP from the OCC kernel (occ.py) so Fusion gets exact cylinders.
"""

import math

import numpy as np
from manifold3d import CrossSection, Manifold, OpType


def segs(r, chord=0.8):
    return max(24, int(math.ceil(2 * math.pi * r / chord / 4)) * 4)


def cyl(r, z0, z1, x=0.0, y=0.0):
    if z1 < z0:
        z0, z1 = z1, z0
    return Manifold.cylinder(z1 - z0, r, r, segs(r)).translate((x, y, z0))


def tube(ro, ri, z0, z1, x=0.0, y=0.0):
    return cyl(ro, z0, z1, x, y) - cyl(ri, z0 - 1, z1 + 1, x, y)


def box(x0, x1, y0, y1, z0, z1):
    return Manifold.cube((x1 - x0, y1 - y0, z1 - z0)).translate((x0, y0, z0))


def cone(r0, r1, z0, z1, x=0.0, y=0.0):
    if z1 < z0:
        z0, z1, r0, r1 = z1, z0, r1, r0
    return Manifold.cylinder(z1 - z0, r0, r1, segs(max(r0, r1))).translate((x, y, z0))


def polar(r, deg):
    a = math.radians(deg)
    return r * math.cos(a), r * math.sin(a)


def every(n, start=0.0):
    return [start + 360.0 * i / n for i in range(n)]


def union(solids):
    return Manifold.batch_boolean(list(solids), OpType.Add)


def pattern(fn, angles):
    return union(fn(a) for a in angles)


def holes(r_pcd, d, z0, z1, angles):
    return pattern(lambda a: cyl(d / 2, z0, z1, *polar(r_pcd, a)), angles)


def extrude(pts, z0, z1):
    arr = np.asarray(pts, dtype=float)
    if float(np.sum(arr[:, 0] * np.roll(arr[:, 1], -1) - arr[:, 1] * np.roll(arr[:, 0], -1))) < 0:
        arr = arr[::-1]
    return Manifold.extrude(CrossSection([arr]), z1 - z0).translate((0, 0, z0))


def hex_prism(af, z0, z1):
    rad = af / math.sqrt(3.0)
    return extrude([(rad * math.cos(math.radians(60 * i + 30)), rad * math.sin(math.radians(60 * i + 30))) for i in range(6)], z0, z1)


# ---------------------------------------------------------------- measurements
def bbox(s):
    b = s.bounding_box()
    return b if isinstance(b, tuple) else (b.min[0], b.min[1], b.min[2], b.max[0], b.max[1], b.max[2])


def ix(a, b):
    """Intersection volume (mm3)."""
    return Manifold.batch_boolean([a, b], OpType.Intersect).volume()


def radii_at(s, z, origin=(0.0, 0.0)):
    rs = [math.hypot(x - origin[0], y - origin[1]) for poly in s.slice(z).to_polygons() for x, y in poly]
    return (min(rs), max(rs)) if rs else None


def shells(s):
    """Number of separate bodies."""
    return len(s.decompose())


def gap(a, b, search=2.0):
    """Minimum distance up to `search` mm (manifold min_gap)."""
    return a.min_gap(b, search)


def travel(moving, fixed, direction=(0, 0, 1), limit=5.0, tol=0.01, vol_tol=0.01):
    """How far `moving` can slide along direction before it overlaps `fixed` (bisection)."""
    d = np.asarray(direction, float)
    hit = lambda t: ix(moving.translate(tuple(d * t)), fixed) > vol_tol
    if not hit(limit):
        return limit
    lo, hi = 0.0, limit
    while hi - lo > tol:
        mid = (lo + hi) / 2
        lo, hi = (lo, mid) if hit(mid) else (mid, hi)
    return lo


def sweep(moving, installed, direction=(0, 0, -1), start=None, step=0.5, limit=0.05):
    """Slide `moving` in from `start` mm away to its seat; first offset where it overlaps installed."""
    d = np.asarray(direction, float)
    b = bbox(moving)
    start = start or (b[5] - b[2] + 3.0)
    off = start
    while off >= step - 1e-9:
        v = ix(moving.translate(tuple(-d * off)), installed)
        if v > limit:
            return off, v
        off -= step
    return None


def arrays(s):
    m = s.to_mesh()
    return np.asarray(m.vert_properties, dtype=np.float64)[:, :3], np.asarray(m.tri_verts, dtype=np.int64)
