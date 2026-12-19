"""One-command first pass on any STEP: parts, features, sections, contacts, mating holes.

  python audit_step.py <step> [--material "100Cr6:9-34;PLA:rest"] [--skip-depth 35,36]
                       [--jobs 10] [--no-clash] [--out dir]

Writes into <step dir>/audit/ (or --out):
  parts.md / parts.json   parts table + per-part diameters and hole patterns
  section_xz_0.png, section_yz_0.png
  clash.md / clash.json   every pair within 0.3 mm: gap, penetration depth, verdict
  mating.md               hole patterns of touching pairs, lined up or not
  summary.md              counts and the list of clashes, for the audit doc
Then read summary.md and the pictures; dig deeper with step_measure / step_overlap / cycloid_check.
"""

import argparse
import json
import os
import subprocess
import sys
import time

import _common as C

HERE = os.path.dirname(os.path.abspath(__file__))


def run(args):
    t = time.time()
    cmd = [sys.executable, os.path.join(HERE, args[0])] + args[1:]
    print(">", " ".join(f'"{x}"' if " " in x else x for x in cmd[1:]), flush=True)
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    print((r.stdout.strip().splitlines() or [""])[-1], f"({time.time() - t:.0f} s)", flush=True)
    if r.returncode not in (0, 1) or "Traceback" in r.stderr:
        print(r.stderr[-2000:])
    return r


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("step")
    ap.add_argument("--material")
    ap.add_argument("--skip-depth", default="")
    ap.add_argument("--jobs", type=int, default=max(1, (os.cpu_count() or 2) - 2))
    ap.add_argument("--no-clash", action="store_true")
    ap.add_argument("--out")
    a = ap.parse_args()
    od = C.out_dir(a.step, a.out)
    step = os.path.abspath(a.step)
    inspect = ["step_inspect.py", step, "--features", "--md", os.path.join(od, "parts.md"), "--json", os.path.join(od, "parts.json")]
    if a.material:
        inspect += ["--material", a.material]
    run(inspect)
    for plane in ("xz", "yz"):
        run(["step_section.py", step, "--plane", plane, "--out", os.path.join(od, f"section_{plane}_0.png")])
    summary = [f"# First-pass audit of {os.path.basename(step)}", ""]
    parts = json.load(open(os.path.join(od, "parts.json")))
    tv = sum(p["volume"] for p in parts)
    tg = sum(p["grams"] or 0 for p in parts)
    summary.append(f"- {len(parts)} solids, volume {tv:,.0f} mm3" + (f", mass {tg:,.0f} g" if tg else ""))
    if not a.no_clash:
        cl = ["step_clash.py", step, "--jobs", str(a.jobs), "--out", od]
        if a.skip_depth:
            cl += ["--skip-depth", a.skip_depth]
        run(cl)
        rows = json.load(open(os.path.join(od, "clash.json")))
        bad = [r for r in rows if r["verdict"].startswith("CLASH") and not r["allowed"]]
        tagged = [r for r in rows if r["verdict"].startswith("CLASH") and r["allowed"]]
        summary.append(f"- {len(rows)} pairs within 0.3 mm, {len(bad)} clashes by vertex depth, "
                       f"{len(tagged)} allowed or tagged as screw threads (listed in clash.md), "
                       f"{sum(r['verdict'] == 'touching' for r in rows)} touching")
        summary += ["", "## Clashes (depth = deepest vertex inside the other part)", ""]
        summary += [f"- {r['a']} {r['name_a']} / {r['b']} {r['name_b']}: depth {r['depth']:.3f} mm, {r['n_inside']} vertices"
                    for r in sorted(bad, key=lambda r: -r["depth"])] or ["- none"]
        run(["step_holes.py", step, "--mate", "auto", "--clash", os.path.join(od, "clash.json"), "--out", os.path.join(od, "mating.md")])
    summary += ["", "Files: parts.md, section_xz_0.png, section_yz_0.png, clash.md, mating.md.",
                "Next: step_overlap.py for exact volumes, cycloid_check.py for discs, calc.py for capacities."]
    open(os.path.join(od, "summary.md"), "w", encoding="utf-8").write("\n".join(summary) + "\n")
    print("\n".join(summary))


if __name__ == "__main__":
    main()
