"""FDM print checks: bed fit and orientation, overhang area, solid count, bed packing, mass.

Bands are the project gates in env.py (bed 246, 45 deg overhang, 10 mm3 minimum solid).
"""

import math

import numpy as np

from . import materials, occ
from .env import BED, BED_Z, MIN_SOLID_MM3, OVERHANG_DEG


def orientations(shape):
    """Bed fit of the three axis-aligned 'down' directions: [(axis down, x, y, z, fits)]."""
    dx, dy, dz = occ.size(shape)
    rows = []
    for down, (a, b, h) in (("z", (dx, dy, dz)), ("y", (dx, dz, dy)), ("x", (dy, dz, dx))):
        a, b = sorted((a, b), reverse=True)
        rows.append((down, a, b, h, a <= BED and b <= BED and h <= BED_Z))
    return rows


def fits_bed(shape):
    """True if any axis-aligned orientation fits (also tries 45 deg on the bed diagonal)."""
    rows = orientations(shape)
    if any(r[4] for r in rows):
        return True
    return any(math.hypot(r[1], r[2]) / math.sqrt(2) <= BED and r[3] <= BED_Z and r[1] <= BED * math.sqrt(2) for r in rows)


def overhang(shape, down=(0, 0, -1), max_deg=OVERHANG_DEG, bed_tol=0.05):
    """Area (mm2) of faces leaning more than max_deg from vertical toward the bed, not on the bed.

    down: build direction pointing into the bed (part printed with this side down).
    Returns dict(area, worst_deg, z_low) for the unsupported downward faces.
    """
    v, t = occ.tessellate(shape, 0.05, 0.3)
    d = np.asarray(down, float) / np.linalg.norm(down)
    tri = v[t]
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    area = 0.5 * np.linalg.norm(n, axis=1)
    n = n / np.maximum(2 * area[:, None], 1e-12)
    h = tri @ (-d)                                   # height above the bed along build axis
    floor = h.min()
    on_bed = (h.max(axis=1) - floor) < bed_tol
    cos_down = n @ d                                 # 1 = faces straight down
    lim = math.cos(math.radians(90 - max_deg))       # lean > max_deg from vertical
    bad = (cos_down > lim) & ~on_bed
    worst = math.degrees(math.acos(min(1.0, float(cos_down[bad].max())))) if bad.any() else 90.0
    return dict(area=float(area[bad].sum()), worst_from_horizontal=worst, n_tri=int(bad.sum()))


def best_down(shape):
    """Axis direction (of +-x, +-y, +-z) with the least overhang area."""
    rows = []
    for d in ((0, 0, -1), (0, 0, 1), (0, -1, 0), (0, 1, 0), (-1, 0, 0), (1, 0, 0)):
        rows.append((overhang(shape, d)["area"], d))
    return sorted(rows)[0]


def solid_check(shape):
    """Count of solids and the smallest volume (each printed part must be one solid > 10 mm3)."""
    s = shape.s if hasattr(shape, "s") else shape
    vols = [occ.volume(x) for x in s.Solids()]
    return dict(n=len(vols), min_volume=min(vols) if vols else 0.0, ok=len(vols) == 1 and vols[0] > MIN_SOLID_MM3)


def grams(shape, material="PLA", infill=None, shell_mm=1.35):
    """Solid mass, and an infill estimate when infill (0..1) is given (shell kept solid)."""
    vol = occ.volume(shape)
    g = materials.grams(vol, material)
    if infill is None:
        return dict(solid=g)
    s = shape.s if hasattr(shape, "s") else shape
    try:
        inner = occ.volume(s.shell(-shell_mm)) if hasattr(s, "shell") else 0.0
    except Exception:
        inner = 0.0
    inner = min(inner, vol * 0.9) if inner > 0 else vol * 0.5
    return dict(solid=g, infill_estimate=materials.grams(vol - inner + inner * infill, material))


def pack(sizes, bed=BED, gap=5.0):
    """Shelf-pack rectangles (w, h) on the bed. Returns [(plate, x, y, rotated)] per input."""
    order = sorted(range(len(sizes)), key=lambda i: -max(sizes[i]))
    out = [None] * len(sizes)
    plate, x, y, shelf = 0, 0.0, 0.0, 0.0
    for i in order:
        w, h = sizes[i]
        rot = False
        if w < h:
            w, h, rot = h, w, True
        if w > bed or h > bed:
            out[i] = (None, None, None, rot)
            continue
        if x + w > bed:
            x, y, shelf = 0.0, y + shelf + gap, 0.0
        if y + h > bed:
            plate, x, y, shelf = plate + 1, 0.0, 0.0, 0.0
        out[i] = (plate, x, y, rot)
        x += w + gap
        shelf = max(shelf, h)
    return out
