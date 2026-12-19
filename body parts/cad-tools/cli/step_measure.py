"""Point measurements between parts of a STEP.

  python step_measure.py <step> gap 3 50                 exact min distance (+ overlap if touching)
  python step_measure.py <step> travel 40 37 --dir 0,0,1 how far 40 slides along dir before it hits 37
  python step_measure.py <step> radius 2 --z 30          min/max radius of the section of part 2 at z
  python step_measure.py <step> levels 2                 planar faces normal to z (z, area, facing)
  python step_measure.py <step> coax 38 37               axis offset between the main cylinders of two parts
  python step_measure.py <step> wall 2 --z 30            radial wall thickness bands of the section at z
  python step_measure.py <step> cyl 4                    every cylindrical face of a part
"""

import argparse
import math

import _common as C
from cadkit import features, occ, section
from cadkit.report import text_table


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("step")
    ap.add_argument("what", choices=["gap", "travel", "radius", "levels", "coax", "wall", "cyl"])
    ap.add_argument("a", type=int)
    ap.add_argument("b", type=int, nargs="?")
    ap.add_argument("--z", type=float, default=0.0)
    ap.add_argument("--dir", default="0,0,1")
    ap.add_argument("--limit", type=float, default=5.0)
    a = ap.parse_args()
    P = C.load_parts(a.step)
    A, B = P[a.a].shape, (P[a.b].shape if a.b is not None else None)
    tag = f"{a.a} {P[a.a].name}" + (f" / {a.b} {P[a.b].name}" if a.b is not None else "")
    if a.what == "gap":
        g = occ.gap(A, B)
        ov = occ.overlap(A, B) if g < 1e-6 else 0.0
        print(f"{tag}: gap {g:.4f} mm, overlap {ov:.3f} mm3")
    elif a.what == "travel":
        d = tuple(map(float, a.dir.split(",")))
        print(f"{tag}: free travel along {d}: {occ.axial_travel(A, B, d, a.limit):.3f} mm (limit {a.limit})")
    elif a.what == "radius":
        lo, hi = section.radial_extent(A, a.z)
        print(f"{tag}: section at z {a.z}: r min {lo}, r max {hi}")
    elif a.what == "levels":
        print(text_table(features.levels(A), ["z", "area mm2", "facing"], 3))
    elif a.what == "cyl":
        rows = [(c["kind"], c["d"], f"{c['span']:.0f}", c["pcd"], c["ang"], c["z0"], c["z1"],
                 "z" if c["parallel"] else "({:.2f},{:.2f},{:.2f})".format(*c["dir"])) for c in features.cylinders(A)]
        print(text_table(sorted(rows, key=lambda r: (r[0], r[1])), ["kind", "Ø", "span", "PCD", "ang", "z0", "z1", "dir"], 3))
    elif a.what == "coax":
        ca = max((c for c in features.cylinders(A) if c["parallel"]), key=lambda c: c["area"])
        cb = max((c for c in features.cylinders(B) if c["parallel"]), key=lambda c: c["area"])
        off = math.dist(ca["xy"], cb["xy"])
        print(f"{tag}: main cylinders Ø{ca['d']:.3f} {ca['kind']} at {ca['xy']}, Ø{cb['d']:.3f} {cb['kind']} at {cb['xy']}: "
              f"axis offset {off:.4f} mm, radial gap {abs(ca['d'] - cb['d']) / 2 - off:.4f} mm min / {abs(ca['d'] - cb['d']) / 2 + off:.4f} max")
    elif a.what == "wall":
        rows = []
        for o, hs in section.cut(A, "xy", a.z):
            import numpy as np
            ro = np.hypot(o[:, 0], o[:, 1])
            ri = [np.hypot(h[:, 0], h[:, 1]) for h in hs]
            rin = min((r.max() for r in ri), default=0.0)
            rows.append((ro.min(), ro.max(), rin, ro.min() - rin))
        print(text_table(rows, ["outer r min", "outer r max", "hole r max", "thinnest radial wall"], 3))


if __name__ == "__main__":
    main()
