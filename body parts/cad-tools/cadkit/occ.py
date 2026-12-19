"""Exact B-rep primitives and measurements on CadQuery/OCP. Units: mm, deg.

Two ways to use it:
  1. Functions returning cq.Solid: cyl, tube, box, cone, hex_prism, extrude, revolve,
     polar_pattern, cbore_hole, csk_hole, ext_gear, ring_gear, ball_bearing.
  2. `Solid` wrapper with + - ^ operators and translate/rotate (manifold3d style),
     for generators written against gen_actuator_3mf.py (shoulder rev1.6 / v6).

Measurements: volume, bbox, gap, overlap, valid, solid_count, mass, axial_travel.
"""

import math
from types import SimpleNamespace

import cadquery as cq
import numpy as np
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common
from OCP.BRepExtrema import BRepExtrema_DistShapeShape
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps

from . import gears as _g
from . import materials

V = cq.Vector


def _w(s):
    """OCP TopoDS_Shape of a cq shape, occ.Solid or raw shape."""
    if hasattr(s, "s"):
        s = s.s
    return s.wrapped if hasattr(s, "wrapped") else s


# ---------------------------------------------------------------- primitives (cq.Solid)
def cyl(r, z0, z1, x=0.0, y=0.0):
    return cq.Solid.makeCylinder(r, z1 - z0, V(x, y, z0))


def tube(ro, ri, z0, z1, x=0.0, y=0.0):
    return cyl(ro, z0, z1, x, y).cut(cyl(ri, z0 - 1, z1 + 1, x, y))


def box(x0, x1, y0, y1, z0, z1):
    return cq.Solid.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


def cone(r0, r1, z0, z1, x=0.0, y=0.0):
    return cq.Solid.makeCone(r0, r1, z1 - z0, V(x, y, z0))


def polar(r, deg):
    a = math.radians(deg)
    return r * math.cos(a), r * math.sin(a)


def every(n, start=0.0):
    return [start + 360.0 * k / n for k in range(n)]


def fuse(shapes):
    shapes = list(shapes)
    return shapes[0].fuse(*shapes[1:]).clean() if len(shapes) > 1 else shapes[0]


def polar_pattern(fn, n, start=0.0):
    """Union of fn(angle_deg) for n equal angles."""
    return fuse(fn(a) for a in every(n, start))


def holes(body, r, pcd, n, z0, z1, start=0.0):
    """Cut n holes of radius r on diameter pcd."""
    cutter = fuse(cyl(r, z0, z1, *polar(pcd / 2, a)) for a in every(n, start))
    return body.cut(cutter)


def cbore_hole(d, cb_d, cb_depth, z_top, depth, x=0.0, y=0.0):
    """Counterbored hole cutter, opening upward at z_top."""
    return fuse([cyl(d / 2, z_top - depth, z_top + 0.01, x, y), cyl(cb_d / 2, z_top - cb_depth, z_top + 1, x, y)])


def csk_hole(d, head_d, z_top, depth, x=0.0, y=0.0, angle=90.0):
    """Countersunk hole cutter, opening upward at z_top."""
    h = (head_d - d) / 2 / math.tan(math.radians(angle / 2))
    return fuse([cyl(d / 2, z_top - depth, z_top + 0.01, x, y), cone(d / 2, head_d / 2, z_top - h, z_top, x, y),
                 cyl(head_d / 2, z_top, z_top + 1, x, y)])


def extrude(pts, z0, z1, spline=False):
    """Prism from a closed 2-D outline (N, 2)."""
    vs = [V(float(x), float(y), 0) for x, y in pts]
    if spline:
        w = cq.Wire.assembleEdges([cq.Edge.makeSpline(vs + [vs[0]], periodic=False)])
    else:
        w = cq.Wire.makePolygon(vs, close=True)
    return cq.Solid.extrudeLinear(w, [], V(0, 0, z1 - z0)).translate(V(0, 0, z0))


def revolve(rz_pts, angle=360.0):
    """Solid of revolution about z from a closed (r, z) outline."""
    w = cq.Wire.makePolygon([V(float(r), 0, float(z)) for r, z in rz_pts], close=True)
    return cq.Solid.revolve(cq.Face.makeFromWires(w), angle, V(0, 0, 0), V(0, 0, 1))


def hex_prism(af, z0, z1, x=0.0, y=0.0):
    rad = af / math.sqrt(3.0)
    pts = [(x + rad * math.cos(math.radians(60 * i + 30)), y + rad * math.sin(math.radians(60 * i + 30))) for i in range(6)]
    return extrude(pts, z0, z1)


def _tooth_wire(n, m, r_root, r_tip, half, pa=_g.PA):
    """Closed involute wire: b-spline flanks, true tip and root arcs (shoulder v6 gen_actuator_occ)."""
    rb = n * m / 2 * math.cos(pa)

    def theta(r):
        a = math.acos(rb / max(r, rb))
        return max(half + _g.inv(pa) - _g.inv(a), 0.002)

    def pt(r, a):
        return V(r * math.cos(a), r * math.sin(a), 0)

    pitch = 2 * math.pi / n
    r0 = max(r_root, rb)
    t_root, t_tip = theta(r_root), theta(r_tip)
    radii = np.linspace(r0, r_tip, 9)
    edges = []
    for i in range(n):
        c = i * pitch
        if r_root < rb:
            edges.append(cq.Edge.makeLine(pt(r_root, c - t_root), pt(rb, c - t_root)))
        edges.append(cq.Edge.makeSpline([pt(r, c - theta(r)) for r in radii]))
        edges.append(cq.Edge.makeThreePointArc(pt(r_tip, c - t_tip), pt(r_tip, c), pt(r_tip, c + t_tip)))
        edges.append(cq.Edge.makeSpline([pt(r, c + theta(r)) for r in radii[::-1]]))
        if r_root < rb:
            edges.append(cq.Edge.makeLine(pt(rb, c + t_root), pt(r_root, c + t_root)))
        nxt = (i + 1) * pitch
        edges.append(cq.Edge.makeThreePointArc(pt(r_root, c + t_root), pt(r_root, c + pitch / 2), pt(r_root, nxt - t_root)))
    return cq.Wire.assembleEdges(edges)


def ext_gear(n, m, z0, z1, backlash=0.05, rot_deg=0.0, bore=0.0):
    """Exact external spur gear, x = 0, tooth thinned by backlash/2 at the pitch circle."""
    rp = n * m / 2
    half = (math.pi * m / 2 - backlash / 2) / (2 * rp)
    s = cq.Solid.extrudeLinear(_tooth_wire(n, m, rp - 1.25 * m, rp + m, half), [], V(0, 0, z1 - z0))
    s = s.rotate(V(0, 0, 0), V(0, 0, 1), rot_deg).translate(V(0, 0, z0))
    return s.cut(cyl(bore / 2, z0 - 1, z1 + 1)) if bore else s


def ring_gear(n, m, r_od, z0, z1, backlash=0.05, rot_deg=0.0):
    """Exact internal ring gear of outer radius r_od, space widened by backlash/2."""
    rp = n * m / 2
    half = (math.pi * m / 2 + backlash / 2) / (2 * rp)
    cut = cq.Solid.extrudeLinear(_tooth_wire(n, m, rp - m, rp + 1.25 * m, half), [], V(0, 0, z1 - z0 + 2))
    cut = cut.rotate(V(0, 0, 0), V(0, 0, 1), rot_deg).translate(V(0, 0, z0 - 1))
    return cyl(r_od, z0, z1).cut(cut)


def ball_bearing(d, D, B, z0, nballs=None, dball=None, seals=False):
    """Deep-groove bearing as separate solids {inner ring, outer ring, ball set}."""
    dball = dball or 0.3 * (D - d)
    d1, D1 = (d + D) / 2 - dball * 0.7, (d + D) / 2 + dball * 0.7
    nballs = nballs or int(0.6 * math.pi * (d + D) / 2 / dball)
    zc = z0 + B / 2
    rp = (d + D) / 4
    groove = cq.Solid.makeTorus(rp, dball / 2 + 0.1, V(0, 0, zc))
    balls = cq.Compound.makeCompound([cq.Solid.makeSphere(dball / 2, V(*polar(rp, a), zc), angleDegrees1=-90) for a in every(nballs)])
    parts = {"inner ring": tube(d1 / 2, d / 2, z0, z0 + B).cut(groove),
             "outer ring": tube(D / 2, D1 / 2, z0, z0 + B).cut(groove), "ball set": balls}
    if seals:
        parts["seals"] = fuse([tube(D1 / 2 - 0.15, d1 / 2 + 0.15, z0 + 0.3, z0 + 0.9),
                               tube(D1 / 2 - 0.15, d1 / 2 + 0.15, z0 + B - 0.9, z0 + B - 0.3)])
    return parts


# ---------------------------------------------------------------- measurements
def volume(s):
    p = GProp_GProps()
    BRepGProp.VolumeProperties_s(_w(s), p)
    return p.Mass()


def centroid(s):
    p = GProp_GProps()
    BRepGProp.VolumeProperties_s(_w(s), p)
    c = p.CentreOfMass()
    return c.X(), c.Y(), c.Z()


def bbox(s):
    b = (s.s if hasattr(s, "s") else s).BoundingBox()
    return (b.xmin, b.ymin, b.zmin, b.xmax, b.ymax, b.zmax)


def size(s):
    b = bbox(s)
    return b[3] - b[0], b[4] - b[1], b[5] - b[2]


def gap(a, b):
    """Exact minimum distance (0 when touching or overlapping)."""
    d = BRepExtrema_DistShapeShape(_w(a), _w(b))
    return d.Value()


def overlap(a, b):
    """Common volume (mm3). Slow on B-spline bodies (cycloid discs)."""
    op = BRepAlgoAPI_Common(_w(a), _w(b))
    if not op.IsDone():
        return float("nan")
    return volume(op.Shape())


def valid(s):
    return (s.s if hasattr(s, "s") else s).isValid()


def solid_count(s):
    return len((s.s if hasattr(s, "s") else s).Solids())


def mass(s, material):
    return materials.grams(volume(s), material)


def boxes_near(b1, b2, t=0.0):
    return not any(b1[k] > b2[k + 3] + t or b2[k] > b1[k + 3] + t for k in range(3))


def axial_travel(moving, fixed, direction=(0, 0, 1), limit=5.0, tol=0.01):
    """How far `moving` slides along direction before touching `fixed` (bisection on gap)."""
    def hit(d):
        m = (moving.s if hasattr(moving, "s") else moving).translate(V(*[c * d for c in direction]))
        return gap(m, fixed) < 1e-6 and overlap(m, fixed) > 0.01
    if not hit(limit):
        return limit
    lo, hi = 0.0, limit
    while hi - lo > tol:
        mid = (lo + hi) / 2
        lo, hi = (lo, mid) if hit(mid) else (mid, hi)
    return lo


# ---------------------------------------------------------------- manifold-style wrapper
AXES = ((1, 0, 0), (0, 1, 0), (0, 0, 1))


class Solid:
    """Wrapper with the small manifold3d api used by the shoulder generators."""

    def __init__(self, shape):
        self.s = shape

    def __add__(self, o):
        return Solid(self.s.fuse(o.s).clean())

    def __sub__(self, o):
        return Solid(self.s.cut(o.s).clean())

    def __xor__(self, o):
        return Solid(self.s.intersect(o.s))

    def translate(self, v):
        return Solid(self.s.translate(V(*v)))

    def rotate(self, r):
        s = self.s
        for axis, ang in zip(AXES, r):
            if ang:
                s = s.rotate((0, 0, 0), axis, ang)
        return Solid(s)

    def volume(self):
        return volume(self.s)

    def bounding_box(self):
        return bbox(self.s)

    def is_empty(self):
        return self.s.isNull() or volume(self.s) <= 0

    def status(self):
        return SimpleNamespace(name="NoError" if self.s.isValid() else "InvalidBRep")

    def min_gap(self, o, _search=None):
        return gap(self.s, o.s)

    def to_mesh(self, tol=0.01, ang=0.15):
        v, t = tessellate(self.s, tol, ang)
        return SimpleNamespace(vert_properties=v, tri_verts=t)


def tessellate(s, tol=0.01, ang=0.15):
    """(vertices (n,3), triangles (m,3)) with duplicate vertices merged."""
    v, t = (s.s if hasattr(s, "s") else s).tessellate(tol, ang)
    v = np.array([p.toTuple() for p in v], dtype=np.float64)
    t = np.array(t, dtype=np.int64).reshape(-1, 3)
    _, first, inv_idx = np.unique(np.round(v, 6), axis=0, return_index=True, return_inverse=True)
    t = inv_idx.reshape(-1)[t]
    t = t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])]
    return v[first], t
