"""Planar sections of solids: polygons, radial extents, and labelled section pictures. Needs OCP.

    polys = section.cut(shape, "xz", 0.0)            # [(outer (n,2), [holes])]
    section.plot(parts, "xz", 0.0, "section.png")    # filled, numbered picture
"""

import math

import cadquery as cq
import numpy as np

PLANES = {  # normal, 2-D axes (u, v) of the picture
    "xz": ((0, 1, 0), (0, 2)),
    "yz": ((1, 0, 0), (1, 2)),
    "xy": ((0, 0, 1), (0, 1)),
}


def _plane_face(plane, offset, size=4000.0):
    n, _ = PLANES[plane]
    base = cq.Vector(*[offset * c for c in n])
    return cq.Face.makePlane(size, size, basePnt=base, dir=cq.Vector(*n))


def _wire_pts(w, step=0.2):
    pts = []
    for e in w.Edges():
        n = max(2, int(e.Length() / step))
        ps = [e.positionAt(k / n) for k in range(n)]
        pts.append([(p.x, p.y, p.z) for p in ps])
    # order edges into a loop: greedy chain by nearest end
    if not pts:
        return np.zeros((0, 3))
    loop = list(pts.pop(0))
    while pts:
        end = np.array(loop[-1])
        best, flip, bd = 0, False, 1e18
        for k, seg in enumerate(pts):
            d0 = np.linalg.norm(np.array(seg[0]) - end)
            d1 = np.linalg.norm(np.array(seg[-1]) - end)
            if d0 < bd:
                best, flip, bd = k, False, d0
            if d1 < bd:
                best, flip, bd = k, True, d1
        seg = pts.pop(best)
        loop += seg[::-1] if flip else seg
    return np.array(loop)


def cut(shape, plane="xz", offset=0.0, step=0.2):
    """Section of one solid: [(outer (n,2), [hole (m,2)])] in the plane's 2-D axes."""
    s = shape.shape if hasattr(shape, "shape") else shape
    _, (iu, iv) = PLANES[plane]
    try:
        sec = s.intersect(_plane_face(plane, offset))
    except Exception:
        return []
    out = []
    for f in sec.Faces():
        o = _wire_pts(f.outerWire(), step)
        if len(o) < 3:
            continue
        hs = [_wire_pts(w, step)[:, [iu, iv]] for w in f.innerWires()]
        out.append((o[:, [iu, iv]], hs))
    return out


def radial_extent(shape, z, axis_xy=(0.0, 0.0)):
    """(min, max) radius of the section at height z about a z axis through axis_xy."""
    r = []
    for o, hs in cut(shape, "xy", z):
        for poly in [o] + hs:
            r += list(np.hypot(poly[:, 0] - axis_xy[0], poly[:, 1] - axis_xy[1]))
    return (min(r), max(r)) if r else (None, None)


def plot(parts, plane="xz", offset=0.0, path="section.png", labels=True, highlight=(), title="",
         colors=None, xlim=None, ylim=None, dpi=160, skip=()):
    """Filled section of many solids, each numbered by its index. Returns the path."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import PathPatch
    from matplotlib.path import Path

    fig, ax = plt.subplots(figsize=(12, 9))
    cmap = plt.get_cmap("tab20")
    for k, p in enumerate(parts):
        idx = getattr(p, "idx", k)
        if idx in skip:
            continue
        polys = cut(p, plane, offset)
        if not polys:
            continue
        col = (colors or {}).get(idx) or (getattr(p, "color", None)) or cmap(idx % 20)
        if idx in highlight:
            col = "red"
        best = None
        for o, hs in polys:
            verts, codes = [], []
            for ring in [o] + hs:
                verts += list(ring) + [ring[0]]
                codes += [Path.MOVETO] + [Path.LINETO] * (len(ring) - 1) + [Path.CLOSEPOLY]
            ax.add_patch(PathPatch(Path(verts, codes), facecolor=col, edgecolor="k", lw=0.3, alpha=0.85))
            area = 0.5 * abs(np.dot(o[:, 0], np.roll(o[:, 1], 1)) - np.dot(o[:, 1], np.roll(o[:, 0], 1)))
            if best is None or area > best[0]:
                best = (area, o)
        if labels and best is not None:
            o = best[1]
            c = o[np.argmin(np.linalg.norm(o - o.mean(axis=0), axis=1))]  # a boundary point near the middle
            c = 0.5 * (c + o.mean(axis=0)) if area > 4 else c
            ax.text(c[0], c[1], str(idx), fontsize=6, ha="center", va="center",
                    bbox=dict(boxstyle="round,pad=0.1", fc="white", ec="none", alpha=0.7))
    ax.set_aspect("equal")
    ax.autoscale_view()
    if xlim:
        ax.set_xlim(*xlim)
    if ylim:
        ax.set_ylim(*ylim)
    u, v = "xyz"[PLANES[plane][1][0]], "xyz"[PLANES[plane][1][1]]
    ax.set_xlabel(f"{u} mm")
    ax.set_ylabel(f"{v} mm")
    ax.grid(True, lw=0.2)
    ax.set_title(title or f"section {plane} at {offset:g} mm")
    fig.tight_layout()
    fig.savefig(path, dpi=dpi)
    plt.close(fig)
    return path
