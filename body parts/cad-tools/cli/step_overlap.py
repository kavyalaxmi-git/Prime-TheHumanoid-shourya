"""Exact overlap volume (boolean common) for chosen part pairs, and their gap.

  python step_overlap.py <step> 3-50,40-37,8-110
  python step_overlap.py <step> --from-clash audit/clash.json     (every CLASH / touching pair)

Overlap is exact; on cycloid discs it can take minutes per pair.
"""

import argparse
import json
import time

import _common as C
from cadkit import occ
from cadkit.report import text_table


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("step")
    ap.add_argument("pairs", nargs="?", default="")
    ap.add_argument("--from-clash")
    ap.add_argument("--touching", action="store_true", help="with --from-clash, include touching pairs")
    a = ap.parse_args()
    parts = C.load_parts(a.step)
    prs = C.pairs(a.pairs) if a.pairs else []
    if a.from_clash:
        for r in json.load(open(a.from_clash)):
            if r["verdict"].startswith("CLASH") or (a.touching and r["verdict"] == "touching"):
                prs.append((r["a"], r["b"]))
    rows = []
    for x, y in prs:
        t = time.time()
        g = occ.gap(parts[x].shape, parts[y].shape)
        v = occ.overlap(parts[x].shape, parts[y].shape) if g < 1e-6 else 0.0
        rows.append((f"{x} {parts[x].name}", f"{y} {parts[y].name}", g, v, f"{time.time() - t:.1f}s"))
        print(text_table([rows[-1]], ["a", "b", "gap mm", "overlap mm3", "time"], 3).splitlines()[-1], flush=True)
    print()
    print(text_table(rows, ["a", "b", "gap mm", "overlap mm3", "time"], 3))


if __name__ == "__main__":
    main()
