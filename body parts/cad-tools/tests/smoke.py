"""Smoke tests: known answers for the maths, and a fast STEP round trip.

  python tests/smoke.py              maths only (any python with numpy)
  D:/VAYN-CAD-env/venv/Scripts/python.exe tests/smoke.py --cad    adds kernel tests on the hip STEP
"""

import math
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.stdout.reconfigure(encoding="utf-8")
from cadkit import bearings, beams, cycloid, fasteners, fits, gearcheck, gears, motor  # noqa: E402

FAIL = []


def near(name, got, want, rel=0.03):
    ok = abs(got - want) <= rel * abs(want)
    print(f"{'ok  ' if ok else 'FAIL'} {name}: {got:.4g} (want {want:.4g})")
    if not ok:
        FAIL.append(name)


def maths():
    near("M4 12.9 preload vs VDI 2230 table", fasteners.preload("M4")["FM"], 7600)
    near("6204 C estimate vs SKF", bearings.estimate_ball(20, 47, Dw=7.938, Z=8)["C"], 13500, 0.08)
    near("6204 C0 estimate vs SKF", bearings.estimate_ball(20, 47, Dw=7.938, Z=8)["C0"], 6550, 0.08)
    near("K6 at 85 lower deviation", fits.hole(85, "K6")[0], -18, 0.001)
    near("H7/g6 at 20 max clearance", fits.fit(20, "H7", "g6")[1], 41, 0.001)
    near("gearcheck: drawn backlash kept with exact centres", gearcheck.mesh(18, 36, 0.8, ds1=0.025, ds2=0.025)["j"], 0.05, 1e-9)
    near("gearcheck: flank growth that locks 0.05 backlash", gearcheck.lock_flank(0.025, 0.025), 0.05 * math.cos(math.radians(20)) / 2, 1e-9)
    near("gearcheck: 0.01 centre approach costs 2 tan20 x 0.01", 0.05 - gearcheck.mesh(18, 36, 0.8, ds1=0.025, ds2=0.025, a_built=21.59)["j"], 0.02 * math.tan(math.radians(20)), 1e-6)
    near("gearcheck: hob next to a tall shoulder clears only up to twice the gap", gearcheck.hob_reach(6.2, 22.5, 4.8, 25)[1], 9.6, 1e-6)
    near("gearcheck: H7/h6 d8 steel max clearance", gearcheck.joint(8, 8, False, False, gearcheck.deviation(8, "H7"), gearcheck.deviation(8, "h6", hole=False))["c_max"], 0.024, 1e-6)
    near("hip stage 2 K1", cycloid.k1(1.0, 26, 50), 0.52, 0.001)
    near("hip stage 2 output pin N per N*m", cycloid.loads_per_nm(1.0, 26, 50, 8, 42)["f_out"], 11.905, 0.001)
    near("pin bending 32FL/pi d^3", beams.pin(100, 3.5, "cantilever", a=14.5)["sigma"], 32 * 100 * 14.5 / (math.pi * 3.5 ** 3), 1e-9)
    near("sun-1 W3 (rev1.6 inspection)", gears.span_wk(18, 0.8)["W"], 6.106, 0.001)
    near("steel ZE", gears.ze(), 189.8, 0.01)
    near("LA8308 Kt", motor.get("LA8308-KV90").kt, 0.0919, 0.001)
    p = cycloid.ideal_profile(50, 1.0, 2.5, 26, n=4000)
    near("ideal disc max radius = R - rp + e", float(max(map(math.hypot, p[:, 0], p[:, 1]))), 50 - 2.5 + 1.0, 0.001)


def cad():
    from cadkit import clash, features, occ, section, stepio
    step = os.path.join(HERE, "..", "..", "hip", "hip v1", "full_actuator_assembly.step")
    parts = stepio.load(step)
    near("hip solids", len(parts), 138, 0)
    near("hip pin 9 volume", occ.volume(parts[9].shape), math.pi * 2.5 ** 2 * 24, 0.001)
    pats = features.patterns(parts[1].shape)
    cb = [p for p in pats if p["n"] == 8 and abs(p["pcd"] - 120) < 0.1]
    near("front cap counterbore pattern on Ø120", len(cb), 1, 0)
    near("bearing 40 into cam 37 depth (clash)", clash.Prober([parts[40].shape, parts[37].shape]).depth(0, 1)[0], 1.0, 0.9)
    lo, hi = section.radial_extent(parts[2].shape, 40.0)
    near("housing section r max at z 40", hi, 54.0, 0.001)
    a = occ.cyl(5, 0, 10)
    b = occ.cyl(5, 9, 20)
    near("overlap of two cylinders", occ.overlap(a, b), math.pi * 25, 0.001)
    with tempfile.TemporaryDirectory() as d:
        stepio.write([("01 A", "PLA", a), ("02 B", "6082-T6", b)], os.path.join(d, "t.step"), "t")
        back = stepio.load(os.path.join(d, "t.step"))
        print(f"ok   round trip names: {[p.name for p in back]}")
        if sorted(p.name for p in back) != ["01 A", "02 B"]:
            FAIL.append("round trip names")


if __name__ == "__main__":
    maths()
    if "--cad" in sys.argv:
        cad()
    print("\nFAILED: " + ", ".join(FAIL) if FAIL else "\nall passed")
    sys.exit(1 if FAIL else 0)
