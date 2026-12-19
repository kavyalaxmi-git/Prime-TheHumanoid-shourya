"""STEP in and out with part names and colours (XCAF). Needs CadQuery/OCP.

    parts = stepio.load("x.step")          # [Part(idx, name, shape, color)], one per solid
    stepio.write(parts_or_tuples, "y.step", "Assembly name", materials_by_name)

Solid order matches cq.importers.importStep(path).solids() for a plain compound,
so indices agree with older audit scripts. A STEP with no names gives "solid_###".
"""

import os
from dataclasses import dataclass

import cadquery as cq
from OCP.Quantity import Quantity_Color
from OCP.STEPCAFControl import STEPCAFControl_Reader
from OCP.TCollection import TCollection_ExtendedString
from OCP.TDataStd import TDataStd_Name
from OCP.TDF import TDF_Label, TDF_LabelSequence
from OCP.TDocStd import TDocStd_Document
from OCP.TopAbs import TopAbs_SOLID
from OCP.TopExp import TopExp_Explorer
from OCP.TopLoc import TopLoc_Location
from OCP.XCAFDoc import XCAFDoc_ColorType, XCAFDoc_DocumentTool


@dataclass
class Part:
    idx: int
    name: str
    shape: cq.Solid
    color: tuple = None     # (r, g, b) 0..1
    path: str = ""          # assembly path

    @property
    def wrapped(self):
        return self.shape.wrapped


def _name(label):
    a = TDataStd_Name()
    if label.FindAttribute(TDataStd_Name.GetID_s(), a):
        return a.Get().ToExtString()
    return ""


def _color(ctool, label, shape):
    c = Quantity_Color()
    for t in (XCAFDoc_ColorType.XCAFDoc_ColorSurf, XCAFDoc_ColorType.XCAFDoc_ColorGen):
        try:
            if ctool.GetColor(label, t, c) or ctool.GetColor(shape, t, c):
                return (c.Red(), c.Green(), c.Blue())
        except Exception:
            pass
    return None


def load(path, names=True):
    """Every solid in the STEP as a Part, in file order."""
    if not names:
        return [Part(i, f"solid_{i:03d}", s) for i, s in enumerate(cq.importers.importStep(path).solids().vals())]
    doc = TDocStd_Document(TCollection_ExtendedString("XmlOcaf"))
    r = STEPCAFControl_Reader()
    r.SetNameMode(True)
    r.SetColorMode(True)
    if int(r.ReadFile(path)) != 1:   # IFSelect_RetDone
        raise IOError(f"cannot read {path}")
    r.Transfer(doc)
    st = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())
    ct = XCAFDoc_DocumentTool.ColorTool_s(doc.Main())
    tops = TDF_LabelSequence()
    st.GetFreeShapes(tops)
    out = []

    def walk(label, loc, path_, color):
        nm = _name(label)
        target = label
        if st.IsReference_s(label):
            ref = TDF_Label()
            st.GetReferredShape_s(label, ref)
            loc = loc.Multiplied(st.GetLocation_s(label))
            target = ref
            nm = nm or _name(ref)
        col = _color(ct, label, st.GetShape_s(label)) or _color(ct, target, st.GetShape_s(target)) or color
        if st.IsAssembly_s(target):
            ch = TDF_LabelSequence()
            st.GetComponents_s(target, ch)
            for k in range(1, ch.Length() + 1):
                walk(ch.Value(k), loc, path_ + [nm], col)
            return
        shape = st.GetShape_s(target).Moved(loc)
        ex = TopExp_Explorer(shape, TopAbs_SOLID)
        solids = []
        while ex.More():
            solids.append(ex.Current())
            ex.Next()
        for k, s in enumerate(solids):
            base = nm if nm and nm.upper() not in ("COMPOUND", "SOLID", "") else ""
            name = base if (base and len(solids) == 1) else (f"{base}#{k}" if base else "")
            out.append(Part(len(out), name, cq.Solid(s), col, "/".join(p for p in path_ if p)))

    for i in range(1, tops.Length() + 1):
        walk(tops.Value(i), TopLoc_Location(), [], None)
    for p in out:
        if not p.name:
            p.name = f"solid_{p.idx:03d}"
    return out


def hexcolor(c):
    return "#%02X%02X%02X" % tuple(int(round(v * 255)) for v in c)


def write(parts, path, assy_name="assembly", colors=None):
    """Named, coloured STEP assembly. parts: Part list or (name, material, shape) tuples.

    colors: optional {material or name: '#RRGGBB'}; defaults to materials.MAT colours.
    """
    from . import materials
    assy = cq.Assembly(name=assy_name)
    seen = {}
    for p in parts:
        if isinstance(p, Part):
            name, mat, shape, col = p.name, None, p.shape, p.color
        else:
            name, mat, shape = p[:3]
            col = None
        hx = (colors or {}).get(name) or (colors or {}).get(mat)
        if hx is None and mat:
            try:
                hx = materials.get(mat)["color"]
            except KeyError:
                hx = None
        if hx:
            col = tuple(int(hx[i:i + 2], 16) / 255 for i in (1, 3, 5))
        key = name.replace("/", "-")
        seen[key] = seen.get(key, 0) + 1
        if seen[key] > 1:
            key = f"{key}_{seen[key]}"
        sh = shape.s if hasattr(shape, "s") else shape   # occ.Solid wrapper
        assy.add(sh, name=key, color=cq.Color(*col) if col else None)
    if hasattr(assy, "export"):
        assy.export(path, "STEP")
    else:
        assy.save(path, exportType="STEP")
    return os.path.getsize(path)
