"""What changed between two STEP revisions: parts added, removed, moved, resized.

  python step_diff.py old.step new.step [--tol 0.01] [--out diff.md]

Parts are matched by name first, then the rest by shape (volume, size, centroid). Each matched pair reports centroid shift and volume change.
"""

import argparse
import math

import _common as C
from cadkit import occ
from cadkit.report import md_table


def facts(p):
    return dict(v=occ.volume(p.shape), c=occ.centroid(p.shape), s=sorted(occ.size(p.shape)), name=p.name)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("old")
    ap.add_argument("new")
    ap.add_argument("--tol", type=float, default=0.01, help="mm shift that counts as moved")
    ap.add_argument("--vol-tol", type=float, default=0.5, help="% volume that counts as resized")
    ap.add_argument("--out")
    a = ap.parse_args()
    A = [facts(p) for p in C.load_parts(a.old)]
    B = [facts(p) for p in C.load_parts(a.new)]
    named = not all(x["name"].startswith("solid_") for x in A + B)
    used, pairs, how = set(), [], {}

    def shape_cost(x, y):
        dv = abs(x["v"] - y["v"]) / max(x["v"], 1e-9) * 100
        ds = max(abs(p - q) for p, q in zip(x["s"], y["s"]))
        return dv * 10 + ds * 10 + math.dist(x["c"], y["c"])

    if named:  # pass 1: same name
        for i, x in enumerate(A):
            for j, y in enumerate(B):
                if j not in used and x["name"] == y["name"]:
                    used.add(j)
                    pairs.append((i, j))
                    how[i] = "name"
                    break
    # pass 2: same shape (renamed or unnamed parts), cheapest first
    cand = sorted((shape_cost(x, y), i, j) for i, x in enumerate(A) if i not in how
                  for j, y in enumerate(B) if j not in used)
    for cost, i, j in cand:
        if cost > 200 or i in how or j in used:
            continue
        used.add(j)
        pairs.append((i, j))
        how[i] = "shape"
    gone = [i for i in range(len(A)) if i not in {p[0] for p in pairs}]
    new = [j for j in range(len(B)) if j not in used]
    rows = []
    for i, j in pairs:
        x, y = A[i], B[j]
        sh = math.dist(x["c"], y["c"])
        dv = (y["v"] - x["v"]) / max(x["v"], 1e-9) * 100
        if sh > a.tol or abs(dv) > a.vol_tol:
            rows.append((i, j, x["name"], y["name"], how[i], sh, x["v"], y["v"], dv))
    text = [f"# {a.old} -> {a.new}", "", f"{len(A)} -> {len(B)} solids; {len(pairs)} matched, {len(rows)} changed, "
            f"{len(gone)} removed, {len(new)} added.", "",
            md_table(rows, ["old #", "new #", "old name", "new name", "matched by", "centroid shift", "old mm3", "new mm3", "vol %"], 3), "",
            "Removed: " + (", ".join(f"{i} {A[i]['name']} ({A[i]['v']:.0f} mm3)" for i in gone) or "none"),
            "", "Added: " + (", ".join(f"{j} {B[j]['name']} ({B[j]['v']:.0f} mm3)" for j in new) or "none")]
    out = "\n".join(text)
    print(out)
    if a.out:
        open(a.out, "w", encoding="utf-8").write(out + "\n")


if __name__ == "__main__":
    main()
