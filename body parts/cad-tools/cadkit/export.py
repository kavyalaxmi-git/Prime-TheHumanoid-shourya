"""Mesh exports from B-rep: binary STL, STL zip, 3MF (named, coloured, no lib3mf needed).

parts for the zip / 3mf writers: list of (name, material_or_hexcolor, shape) or stepio.Part.
"""

import io
import os
import re
import struct
import zipfile

import numpy as np

from . import occ
from .env import TESS_ANG, TESS_TOL


def _items(parts):
    for p in parts:
        if hasattr(p, "shape"):
            col = p.color
            yield p.name, ("#%02X%02X%02X" % tuple(int(c * 255) for c in col)) if col else None, p.shape
        else:
            name, mat, shape = p[:3]
            hx = mat if (isinstance(mat, str) and mat.startswith("#")) else None
            if hx is None and mat:
                from . import materials
                try:
                    hx = materials.get(mat)["color"]
                except KeyError:
                    hx = None
            yield name, hx, shape


def safe(name):
    return re.sub(r"[^A-Za-z0-9._-]+", "_", name).strip("_") or "part"


def stl_bytes(shape, tol=TESS_TOL, ang=TESS_ANG, lay=False):
    v, t = occ.tessellate(shape, tol, ang)
    if lay:
        v = v - [0.5 * (v[:, 0].min() + v[:, 0].max()), 0.5 * (v[:, 1].min() + v[:, 1].max()), v[:, 2].min()]
    tri = v[t]
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    rec = np.zeros(len(t), dtype=[("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])
    rec["n"], rec["v"] = n, tri
    return b"\0" * 80 + struct.pack("<I", len(t)) + rec.tobytes()


def write_stl(shape, path, **kw):
    with open(path, "wb") as f:
        f.write(stl_bytes(shape, **kw))
    return path


def write_stl_zip(parts, path, lay=False):
    """One binary STL per part (assembled position unless lay)."""
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for name, _, shape in _items(parts):
            z.writestr(safe(name) + ".stl", stl_bytes(shape, lay=lay))
    return os.path.getsize(path)


def write_3mf(parts, path, lay=False, spacing=5.0, bed=None):
    """3MF core file with one named object per part and display colours.

    lay=True seats every part on z = 0 and places them in a row (use printing.pack for a bed layout).
    """
    objs, mats, cols = [], [], {}
    x_cursor = 0.0
    for k, (name, hx, shape) in enumerate(_items(parts)):
        v, t = occ.tessellate(shape)
        if lay:
            v = v - [v[:, 0].min() - x_cursor, 0.5 * (v[:, 1].min() + v[:, 1].max()), v[:, 2].min()]
            x_cursor = v[:, 0].max() + spacing
        if hx and hx not in cols:
            cols[hx] = len(cols)
        objs.append((k + 2, name, v, t, cols.get(hx)))
    out = io.StringIO()
    out.write('<?xml version="1.0" encoding="UTF-8"?>\n<model unit="millimeter" xml:lang="en-US" '
              'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">\n<resources>\n')
    if cols:
        out.write('<basematerials id="1">\n')
        for hx in cols:
            out.write(f'<base name="{hx}" displaycolor="{hx}FF"/>\n')
        out.write('</basematerials>\n')
    for oid, name, v, t, ci in objs:
        nm = name.replace("&", "and").replace("<", "(").replace(">", ")").replace('"', "'")
        prop = f' pid="1" pindex="{ci}"' if ci is not None else ""
        out.write(f'<object id="{oid}" name="{nm}" type="model"{prop}><mesh><vertices>\n')
        out.write("".join(f'<vertex x="{a:.4f}" y="{b:.4f}" z="{c:.4f}"/>' for a, b, c in v))
        out.write("\n</vertices><triangles>\n")
        out.write("".join(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in t))
        out.write("\n</triangles></mesh></object>\n")
    out.write("</resources>\n<build>\n")
    for oid, *_ in objs:
        out.write(f'<item objectid="{oid}"/>\n')
    out.write("</build>\n</model>\n")
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", '<?xml version="1.0" encoding="UTF-8"?>\n<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                   '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
                   '<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>')
        z.writestr("_rels/.rels", '<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                   '<Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
        z.writestr("3D/3dmodel.model", out.getvalue())
    return os.path.getsize(path)
