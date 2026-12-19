"""Hole and pin patterns per part, and whether two parts' patterns line up.

  python step_holes.py <step> --parts 1,2,6            patterns of those parts
  python step_holes.py <step> --mate 1-2,6-2,7-6       pattern match for bolted pairs
  python step_holes.py <step> --mate auto              every touching pair (needs audit/clash.json)

A match needs the same count and PCD; the offset column is the rotation that lines them up
(0 = lined up as drawn). Diameters are shown with the guessed role (tap / clearance / insert).
"""

import argparse
import json
import os

import _common as C
from cadkit import features, fasteners
from cadkit.report import md_table


def role(d):
    g = fasteners.size_for_hole(d)
    return f"Ø{d:g} ({g[0][0]} {g[0][1]})" if g else f"Ø{d:g}"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("step")
    ap.add_argument("--parts")
    ap.add_argument("--mate")
    ap.add_argument("--axis", default="0,0")
    ap.add_argument("--clash", help="clash.json for --mate auto (default <step dir>/audit/clash.json)")
    ap.add_argument("--out")
    a = ap.parse_args()
    parts = C.load_parts(a.step)
    O = (*map(float, a.axis.split(",")), 0.0)
    cache = {}

    def pats(i):
        if i not in cache:
            cache[i] = features.patterns(parts[i].shape, O)
        return cache[i]

    text = []
    if a.parts:
        for i in C.indices(a.parts, len(parts)):
            rows = [(p["kind"], " / ".join(f"Ø{d:g} z{z0:g}..{z1:g}" for d, z0, z1 in p["steps"]), p["n"], p["pcd"],
                     " ".join(f"{x:g}" for x in p["angles"]), "yes" if p["uniform"] else ("" if p["uniform"] is None else "NO"))
                    for p in pats(i)]
            text += [f"## {i} {parts[i].name}", "", md_table(rows, ["kind", "steps", "n", "PCD", "angles", "even"], 3), ""]
    if a.mate:
        if a.mate == "auto":
            cj = a.clash or os.path.join(os.path.dirname(os.path.abspath(a.step)), "audit", "clash.json")
            prs = [(r["a"], r["b"]) for r in json.load(open(cj)) if r["gap"] < 0.05]
        else:
            prs = C.pairs(a.mate)
        rows = []
        for x, y in prs:
            for pcd, n, da, db, off, err, verdict in features.mate(pats(x), pats(y)):
                rows.append((f"{x}-{y}", pcd, n, ", ".join(role(d) for d in da), ", ".join(role(d) for d in db), off, err, verdict))
        text += ["## Mating patterns", "", md_table(rows, ["pair", "PCD", "n", "holes a", "holes b", "offset deg", "worst err deg", "verdict"], 3), ""]
    out = "\n".join(text)
    print(out)
    if a.out:
        open(a.out, "w", encoding="utf-8").write(out + "\n")


if __name__ == "__main__":
    main()
