"""TEMPLATE generator: copy to body parts/<part>/cad/gen_<part>.py and fill in.

Follows agent-guide/humanoid-cad-skill.md: named constants first, build() makes the solids,
measure() fills a Report, checks.txt is always written, STEP / STL / 3MF only when there are no
problems, and one section picture is saved for review.

Run: D:/VAYN-CAD-env/venv/Scripts/python.exe gen_<part>.py
"""

import os
import sys

sys.path.insert(0, r"F:/Projects/Prime-TheHumanoid/body parts/cad-tools")
from cadkit import env, export, fasteners, occ, printing, section, stepio  # noqa: E402
from cadkit.report import Report  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
NAME = "example_bracket"

# ---------------------------------------------------------------- constants (mm)
PLATE_D, PLATE_T = 60.0, 6.0
BORE_D = 22.0 + 2 * env.CLEAR_PETG          # fits a 22 mm boss, proven PETG clearance
BOLT = "M3"
BOLT_N, BOLT_PCD = 4, 46.0
MATERIAL = "PETG"


# ---------------------------------------------------------------- build
def build():
    """[(name, material, solid)] in assembled position."""
    plate = occ.cyl(PLATE_D / 2, 0, PLATE_T).cut(occ.cyl(BORE_D / 2, -1, PLATE_T + 1))
    plate = occ.holes(plate, fasteners.M[BOLT]["medium"] / 2, BOLT_PCD, BOLT_N, -1, PLATE_T + 1)
    return [("01 Plate", MATERIAL, plate)]


# ---------------------------------------------------------------- measure
def measure(parts, r):
    plate = parts[0][2]
    wall = (BOLT_PCD - fasteners.M[BOLT]["medium"]) / 2 - BORE_D / 2
    r.want("wall bolt hole to bore", wall, lo=env.WALL_MIN, unit="mm")
    r.want("wall bolt hole to rim", PLATE_D / 2 - BOLT_PCD / 2 - fasteners.M[BOLT]["medium"] / 2, lo=env.WALL_MIN, unit="mm")
    for name, mat, s in parts:
        sc = printing.solid_check(s)
        r.want(f"{name} solids", sc["n"], lo=1, hi=1, digits=0)
        r.want(f"{name} largest side", max(occ.size(s)), hi=env.BED, unit="mm", digits=1)
        r.line(f"{name}: {printing.grams(s, mat)['solid']:.1f} g solid {mat}")


def main():
    parts = build()
    r = Report("load: <one sentence: what carries the load from where to where>")
    measure(parts, r)
    r.write(os.path.join(HERE, "checks.txt"))
    section.plot([stepio.Part(i, n, s) for i, (n, _, s) in enumerate(parts)], "xz", 0.0, os.path.join(HERE, f"{NAME}_section.png"))
    if r.problems:
        r.print()
        sys.exit(1)
    stepio.write(parts, os.path.join(HERE, f"{NAME}.step"), NAME)
    export.write_stl_zip(parts, os.path.join(HERE, f"{NAME}_stl.zip"), lay=True)
    export.write_3mf(parts, os.path.join(HERE, f"{NAME}.3mf"), lay=True)
    r.print()


if __name__ == "__main__":
    main()
