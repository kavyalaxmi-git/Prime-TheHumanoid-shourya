"""All-pairs gaps, touching and clashes in a STEP, in parallel.

  python step_clash.py <step> [--gap 0.3] [--jobs 6] [--skip-depth 35,36,51,52]
                       [--allow allow.txt] [--overlap] [--out dir]

For every pair closer than --gap: exact minimum distance; when touching, the deepest
tessellation vertex of each part inside the other (measured to the boundary shell).
--overlap adds the exact common volume for every pair found clashing (slow on splines).
--allow lists pairs that may overlap ("12-14  screw in tapped hole"), one per line.
Writes clash.json and clash.md (clashes first, then touching, then near pairs).
"""

import argparse
import json
import os
import time
from multiprocessing import Pool

import _common as C

STEP = None


def _work(args):
    step, chunk, gap, skip, max_pts, k = args
    from cadkit import clash
    parts = C.load_parts(step, names=False)
    log = lambda s: print(f"[job {k}] part {s}", flush=True)
    rows = clash.scan([p.shape for p in parts], gap_max=gap, skip_depth=skip, only=chunk, log=log, max_pts=max_pts)
    return [r.as_row() for r in rows]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("step")
    ap.add_argument("--gap", type=float, default=0.3)
    ap.add_argument("--jobs", type=int, default=max(1, (os.cpu_count() or 2) - 2))
    ap.add_argument("--skip-depth", default="", help="parts whose depth test is skipped (spline discs)")
    ap.add_argument("--allow", default=None)
    ap.add_argument("--thread-depth", type=float, default=0.45, help="screw-named pairs up to this depth are tagged, not counted")
    ap.add_argument("--max-pts", type=int, default=4000, help="vertices tested per part (lower = faster, coarser depth)")
    ap.add_argument("--overlap", action="store_true")
    ap.add_argument("--out")
    a = ap.parse_args()
    t0 = time.time()
    parts = C.load_parts(a.step)
    n = len(parts)
    skip = C.indices(a.skip_depth) if a.skip_depth else []
    # interleave indices so each job gets a similar share of the triangle of pairs
    chunks = [list(range(k, n, a.jobs)) for k in range(a.jobs)]
    with Pool(a.jobs) as pool:
        res = pool.map(_work, [(a.step, ch, a.gap, skip, a.max_pts, k) for k, ch in enumerate(chunks)])
    rows = sorted([r for rr in res for r in rr], key=lambda r: (r["a"], r["b"]))
    allow = {}
    if a.allow:
        for line in open(a.allow, encoding="utf-8"):
            line = line.strip()
            if line and not line.startswith("#"):
                k, _, why = line.partition(" ")
                x, y = map(int, k.split("-"))
                allow[(min(x, y), max(x, y))] = why.strip()
    if a.overlap:
        from cadkit import clash
        bad = [(r["a"], r["b"]) for r in rows if r["verdict"].startswith("CLASH")]
        for x, y, v in clash.overlaps([p.shape for p in parts], bad, log=print):
            for r in rows:
                if (r["a"], r["b"]) == (x, y):
                    r["overlap"] = round(v, 3)
                    r["verdict"] = f"CLASH {v:.1f} mm3" if v > 0.5 else r["verdict"] + f" (overlap {v:.2f} mm3)"
    import re
    screwish = re.compile(r"screw|bolt|insert|thread|stud", re.I)
    for r in rows:
        r["allowed"] = allow.get((r["a"], r["b"]), "")
        r["name_a"], r["name_b"] = parts[r["a"]].name, parts[r["b"]].name
        # a screw modelled at nominal size in a tap-drill hole overlaps by about half the thread depth
        if (r["verdict"].startswith("CLASH") and not r["allowed"] and r["depth"] <= a.thread_depth
                and (screwish.search(r["name_a"]) or screwish.search(r["name_b"]))):
            r["allowed"] = "screw thread in its hole? (by name and depth; check)"
    od = a.out or C.out_dir(a.step)
    json.dump(rows, open(os.path.join(od, "clash.json"), "w"), indent=0)
    from cadkit.report import md_table
    order = lambda r: (0 if r["verdict"].startswith("CLASH") and not r["allowed"] else 1 if r["verdict"] == "touching" else 2, -r["depth"], r["gap"])
    rows_md = [[r["a"], r["name_a"], r["b"], r["name_b"], r["gap"], r["depth"], r["n_inside"],
                r["overlap"] if r["overlap"] is not None else "", r["verdict"], r["allowed"]] for r in sorted(rows, key=order)]
    nclash = sum(1 for r in rows if r["verdict"].startswith("CLASH") and not r["allowed"])
    ntouch = sum(1 for r in rows if r["verdict"] == "touching")
    text = [f"# Contacts in {os.path.basename(a.step)}", "",
            f"{n} solids, {len(rows)} pairs within {a.gap} mm: {nclash} clashes (not allowed), {ntouch} touching, "
            f"{len(rows) - nclash - ntouch} near. Depth = deepest vertex inside the other part, mm. "
            f"Skipped depth on: {skip or 'none'}. {time.time() - t0:.0f} s, {a.jobs} jobs.", "",
            md_table(rows_md, ["a", "name a", "b", "name b", "gap", "depth", "n in", "overlap mm3", "verdict", "allowed"], 3)]
    open(os.path.join(od, "clash.md"), "w", encoding="utf-8").write("\n".join(text) + "\n")
    print(f"{len(rows)} pairs, {nclash} clashes, {ntouch} touching in {time.time() - t0:.0f} s -> {od}")


if __name__ == "__main__":
    main()
