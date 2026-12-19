"""Parts table of a STEP: size, position, volume, mass, main diameters, patterns.

  python step_inspect.py <step> [--material PLA | "100Cr6:9-34;PLA:rest" | map.json]
                         [--features] [--parts 0-10] [--md out.md] [--json out.json]

--features adds, per part, the coaxial diameters (hole/boss, z range) and every hole or pin
pattern (count, pcd, angles, guessed screw size). Default outputs go to <step dir>/audit/.
Run with the OCP python (D:/VAYN-CAD-env/venv/Scripts/python.exe).
"""

import argparse
import json
import os
import time

import _common as C
from cadkit import features, materials, occ
from cadkit.report import md_table


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("step")
    ap.add_argument("--material", default=None)
    ap.add_argument("--features", action="store_true")
    ap.add_argument("--parts", default=None)
    ap.add_argument("--axis", default="0,0", help="x,y of the main z axis (default 0,0)")
    ap.add_argument("--md")
    ap.add_argument("--json")
    a = ap.parse_args()
    t0 = time.time()
    parts = C.load_parts(a.step)
    mats = C.material_map(a.material, parts)
    sel = C.indices(a.parts, len(parts))
    O = (*map(float, a.axis.split(",")), 0.0)
    rows, data, detail = [], [], []
    tot_v, tot_g = 0.0, 0.0
    for i in sel:
        p = parts[i]
        b = occ.bbox(p.shape)
        v = occ.volume(p.shape)
        mat = mats.get(i)
        g = materials.grams(v, mat) if mat else None
        s = features.summary(p.shape, O)
        cx, cy, cz = occ.centroid(p.shape)
        tot_v += v
        tot_g += g or 0.0
        surf = s["surfaces"]
        rows.append([i, p.name, f"{b[3]-b[0]:.2f} x {b[4]-b[1]:.2f} x {b[5]-b[2]:.2f}", f"{b[2]:.2f}..{b[5]:.2f}",
                     f"{cx:.1f}, {cy:.1f}", v, mat or "", g, s["od"], s["id_min"], s["n_patterns"],
                     "spline" if surf.get("other", 0) > 0 else ""])
        rec = dict(idx=i, name=p.name, bbox=b, centroid=(cx, cy, cz), volume=v, material=mat, grams=g,
                   od=s["od"], id_min=s["id_min"], id_max=s["id_max"], surfaces=surf)
        if a.features:
            pats = features.patterns(p.shape, O)
            rec["coaxial"] = s["coaxial"]
            rec["patterns"] = pats
            lines = [f"### {i} {p.name}", ""]
            if s["coaxial"]:
                lines.append(md_table([(k, d, z0, z1, f"{sp:.0f}") for k, d, z0, z1, sp in s["coaxial"]],
                                      ["on axis", "Ø", "z from", "z to", "span deg"], 3))
                lines.append("")
            if pats:
                lines.append(md_table([(pt["kind"], " / ".join(f"Ø{d:g} z{z0:g}..{z1:g}" for d, z0, z1 in pt["steps"]),
                                        pt["n"], pt["pcd"], " ".join(f"{x:g}" for x in pt["angles"]),
                                        "; ".join(f"Ø{d:g}=" + " or ".join(f"{s} {role}" for s, role, _ in r) for d, r in pt["screw"].items() if r))
                                       for pt in pats], ["pattern", "steps", "n", "PCD", "angles deg", "screw guess"], 3))
                lines.append("")
            oth = features.other_holes(p.shape, O)
            if oth:
                lines.append("Holes off the axis direction: " + "; ".join(
                    f"Ø{h['d']:.2f} at ({h['centre'][0]:.1f}, {h['centre'][1]:.1f}, {h['centre'][2]:.1f}) dir "
                    f"({h['dir'][0]:.2f}, {h['dir'][1]:.2f}, {h['dir'][2]:.2f})" for h in oth))
                lines.append("")
            detail.append("\n".join(lines))
        data.append(rec)
    head = ["#", "name", "size x y z", "z range", "centroid x, y", "volume mm3", "material", "g", "OD", "ID", "patterns", "profile"]
    text = [f"# Parts of {os.path.basename(a.step)}", "",
            f"{len(parts)} solids, {len(sel)} listed. Total volume {tot_v:,.0f} mm3" + (f", mass {tot_g:,.0f} g" if tot_g else "") + ".",
            "OD/ID: largest boss and smallest hole on the main axis. 'spline' marks free-form faces (cycloid, gear).", "",
            md_table(rows, head, 2)]
    if detail:
        text += ["", "## Features", ""] + detail
    md = a.md or os.path.join(C.out_dir(a.step), "parts.md")
    js = a.json or os.path.join(C.out_dir(a.step), "parts.json")
    open(md, "w", encoding="utf-8").write("\n".join(text) + "\n")
    json.dump(data, open(js, "w"), indent=1, default=str)
    print(f"{len(sel)} parts in {time.time() - t0:.0f} s -> {md}, {js}")


if __name__ == "__main__":
    main()
