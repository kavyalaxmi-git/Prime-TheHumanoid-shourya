"""Interference and contact checks between solids. Needs OCP.

gap        exact minimum distance (0 = touching or overlapping)
depth      deepest tessellation vertex of A inside B, measured to B's boundary shell.
           (The distance from an inside point to the SOLID is 0; that was the bug in the
           first hip contacts run. Measure to the shell.)
overlap    exact common volume (BRepAlgoAPI_Common). Exact but slow on spline bodies.

    rows = clash.scan(parts, gap_max=0.3)          # [Contact]
"""

import time
from dataclasses import asdict, dataclass

from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeVertex
from OCP.BRepClass3d import BRepClass3d_SolidClassifier
from OCP.BRepExtrema import BRepExtrema_DistShapeShape
from OCP.gp import gp_Pnt
from OCP.TopAbs import TopAbs_IN

from . import occ


@dataclass
class Contact:
    a: int
    b: int
    gap: float
    depth: float = 0.0      # mm, deepest vertex penetration either way
    n_inside: int = 0       # vertices found inside
    overlap: float = None   # mm3 when computed
    verdict: str = ""

    def as_row(self):
        return asdict(self)


class Prober:
    """Caches tessellation points and boundary shells per part for fast depth tests."""

    def __init__(self, shapes, tol=0.05, ang=0.3, max_pts=4000):
        self.shapes = [s.shape if hasattr(s, "shape") else s for s in shapes]
        self.tol, self.ang, self.max_pts = tol, ang, max_pts
        self._pts, self._shell = {}, {}
        self.boxes = [occ.bbox(s) for s in self.shapes]

    def pts(self, i):
        if i not in self._pts:
            v, _ = self.shapes[i].tessellate(self.tol, self.ang)
            pts = [(p.x, p.y, p.z) for p in v]
            step = max(1, len(pts) // self.max_pts)   # cap the work per part; the depth is a sample
            self._pts[i] = pts[::step]
        return self._pts[i]

    def shell(self, i):
        if i not in self._shell:
            sh = self.shapes[i].Shells()
            self._shell[i] = sh[0].wrapped if len(sh) == 1 else self.shapes[i].wrapped  # multi-shell: outer + voids
        return self._shell[i]

    def depth(self, a, b, min_depth=0.01):
        """(deepest vertex of a inside b in mm, count of such vertices)."""
        bb = self.boxes[b]
        cl = BRepClass3d_SolidClassifier(self.shapes[b].wrapped)
        shell = self.shell(b)
        worst, n = 0.0, 0
        for x, y, z in self.pts(a):
            if not (bb[0] <= x <= bb[3] and bb[1] <= y <= bb[4] and bb[2] <= z <= bb[5]):
                continue
            p = gp_Pnt(x, y, z)
            cl.Perform(p, 1e-4)
            if cl.State() == TopAbs_IN:
                d = BRepExtrema_DistShapeShape(BRepBuilderAPI_MakeVertex(p).Vertex(), shell).Value()
                if d > min_depth:
                    n += 1
                    worst = max(worst, d)
        return worst, n


def classify(c, touch=0.01, clash_depth=0.02):
    """Verdict text for a contact row."""
    # TODO(human): refine the verdict tiers. Today any depth above 0.02 mm is a CLASH, so a
    # drawn press fit (dowel m6 in H7: up to ~0.01-0.02 mm per side) sits on the edge, and a
    # deliberate 0.1 mm printed interference reads the same as a 3 mm modelling error.
    if c.gap > touch:
        return f"gap {c.gap:.3f}"
    if c.overlap is not None and c.overlap > 0.5:
        return f"CLASH {c.overlap:.1f} mm3"
    if c.depth > clash_depth:
        return f"CLASH depth {c.depth:.3f}"
    return "touching"


def scan(shapes, gap_max=0.3, depth=True, skip_depth=(), only=None, log=None, max_pts=4000):
    """All pairs closer than gap_max. only: iterable of i to use as the first index (for splitting jobs).
    max_pts caps the tessellation vertices tested per part (depth is then a sampled value)."""
    pr = Prober(shapes, max_pts=max_pts)
    n = len(pr.shapes)
    out = []
    t0 = time.time()
    for i in (only if only is not None else range(n)):
        for j in range(i + 1, n):
            if not occ.boxes_near(pr.boxes[i], pr.boxes[j], gap_max):
                continue
            d = BRepExtrema_DistShapeShape(pr.shapes[i].wrapped, pr.shapes[j].wrapped).Value()
            if d > gap_max:
                continue
            c = Contact(i, j, round(d, 4))
            if depth and d < 1e-6 and not ({i, j} & set(skip_depth)):
                d1, n1 = pr.depth(i, j)
                d2, n2 = pr.depth(j, i)
                c.depth, c.n_inside = round(max(d1, d2), 4), n1 + n2
            c.verdict = classify(c)
            out.append(c)
        if log:
            log(f"{i} pairs {len(out)} {time.time() - t0:.0f}s")
    return out


def overlaps(shapes, pairs, log=None):
    """Exact common volume for chosen pairs: [(a, b, mm3)]."""
    ss = [s.shape if hasattr(s, "shape") else s for s in shapes]
    out = []
    for a, b in pairs:
        t = time.time()
        v = occ.overlap(ss[a], ss[b])
        out.append((a, b, v))
        if log:
            log(f"{a}-{b}: {v:.3f} mm3 ({time.time() - t:.1f}s)")
    return out
