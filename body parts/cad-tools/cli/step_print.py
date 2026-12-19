"""Print check and export for STEP parts: bed fit, best face down, overhang, solid count, grams.

  python step_print.py <step> [--parts 0-8] [--material PLA] [--stl-zip out.zip] [--3mf out.3mf]
                       [--overhang] [--lay]

--overhang finds the face-down direction with the least unsupported area (slower).
--lay seats each part on z = 0 in the exports (STEP keeps the assembled position).
Exit code 1 when a part misses the bed or is not one solid.
"""

import argparse
import os
import sys

import _common as C
from cadkit import export, materials, occ, printing
from cadkit.report import Report


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("step")
    ap.add_argument("--parts")
    ap.add_argument("--material", default="PLA")
    ap.add_argument("--overhang", action="store_true")
    ap.add_argument("--lay", action="store_true")
    ap.add_argument("--stl-zip")
    ap.add_argument("--3mf", dest="tmf")
    ap.add_argument("--out")
    a = ap.parse_args()
    P = C.load_parts(a.step)
    mats = C.material_map(a.material, P)
    sel = C.indices(a.parts, len(P))
    r = Report(f"print check of {os.path.basename(a.step)}: {len(sel)} parts")
    rows, total = [], 0.0
    for i in sel:
        p = P[i]
        sz = occ.size(p.shape)
        sc = printing.solid_check(p.shape)
        fit = printing.fits_bed(p.shape)
        g = materials.grams(occ.volume(p.shape), mats[i] or "PLA")
        total += g
        row = [i, p.name, "{:.1f} x {:.1f} x {:.1f}".format(*sz), g, "yes" if fit else "NO", sc["n"]]
        if a.overhang:
            area, d = printing.best_down(p.shape)
            row += ["{}{}".format("+-"[min(d) < 0], "xyz"[[abs(c) for c in d].index(1)]), area]
        rows.append(row)
        if not fit:
            r.problem(f"{i} {p.name} bed: {max(sz):.1f} mm, wanted 0 to 246")
        if not sc["ok"]:
            r.problem(f"{i} {p.name} solids: {sc['n']} (smallest {sc['min_volume']:.1f} mm3), wanted 1 above 10 mm3")
    head = ["#", "name", "size", "g solid", "fits bed", "solids"] + (["face down", "overhang mm2"] if a.overhang else [])
    r.table(rows, head)
    r.line(f"total solid mass {total:.0f} g ({a.material})")
    items = [(P[i].name, mats[i] or "PLA", P[i].shape) for i in sel]
    if a.stl_zip:
        export.write_stl_zip(items, a.stl_zip, lay=a.lay)
        r.line(f"wrote {a.stl_zip}")
    if a.tmf:
        export.write_3mf(items, a.tmf, lay=a.lay)
        r.line(f"wrote {a.tmf}")
    r.print()
    if a.out:
        r.write(a.out)
    sys.exit(r.exit_code())


if __name__ == "__main__":
    main()
