"""Labelled section picture of a STEP (every part filled and numbered by index).

  python step_section.py <step> [--plane xz|yz|xy] [--at 0] [--parts 0-40] [--skip 137]
                         [--highlight 3,50] [--xlim -70,70] [--ylim -10,100] [--out section.png]
"""

import argparse
import os

import _common as C
from cadkit import section


def rng(t):
    return tuple(map(float, t.split(","))) if t else None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("step")
    ap.add_argument("--plane", default="xz", choices=list(section.PLANES))
    ap.add_argument("--at", type=float, default=0.0)
    ap.add_argument("--parts")
    ap.add_argument("--skip", default="")
    ap.add_argument("--highlight", default="")
    ap.add_argument("--xlim")
    ap.add_argument("--ylim")
    ap.add_argument("--no-labels", action="store_true")
    ap.add_argument("--out")
    a = ap.parse_args()
    parts = C.load_parts(a.step)
    sel = [parts[i] for i in C.indices(a.parts, len(parts))]
    out = a.out or os.path.join(C.out_dir(a.step), f"section_{a.plane}_{a.at:g}.png")
    section.plot(sel, a.plane, a.at, out, labels=not a.no_labels, highlight=set(C.indices(a.highlight)),
                 skip=set(C.indices(a.skip)), xlim=rng(a.xlim), ylim=rng(a.ylim),
                 title=f"{os.path.basename(a.step)}: {a.plane} at {a.at:g} mm")
    print(out)


if __name__ == "__main__":
    main()
