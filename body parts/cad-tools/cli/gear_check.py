"""Gear and fit check of a planetary design against a making process.

  python gear_check.py spec.json                     every FDM level and steel
  python gear_check.py spec.json --process typical   one level (ideal, good, typical, poor, steel)

The spec (JSON) names the stages and the joints:
  {"material": "PLA",
   "stages": [{"name": "stage 1", "zs": 18, "zp": 36, "zr": 90, "m": 0.8, "n": 3, "ds": 0.025,
               "ring_joint": "ring-1 in housing", "ring_root_d": 74.0, "housing_od": 100.0}],
   "joints": [{"name": "ring-1 in housing", "hole": 85.0, "shaft": 85.0,
               "hole_code": "K6", "shaft_code": "h5", "hole_bought": false, "shaft_bought": false,
               "reported": "hammer"}]}
A bought side (steel pin, bearing ring) keeps its ISO code in a print too. "reported" is what the
build showed, so the table puts prediction and reality side by side.
Prints one table per process: meshes (backlash, tip clearance, lock), planet checks, joints.
"""

import argparse
import json

import _common as C  # noqa: F401  (sys.path)
from cadkit import gearcheck as gc
from cadkit import gears
from cadkit.report import text_table


def joint_row(jt, process, material):
    """One joint as made under process (None = steel: every side on its code or band; "steel" keys override)."""
    steel = process is None
    if steel:
        jt = {**jt, **jt.get("steel", {})}
        material = jt.get("steel_material", "20MnCr5")  # a printed part's material never applies to the steel case
    hd = gc.deviation(jt["hole"], jt.get("hole_code"), jt.get("hole_band_um"), hole=True)
    sd = gc.deviation(jt["shaft"], jt.get("shaft_code"), jt.get("shaft_band_um"), hole=False)
    return gc.joint(jt["hole"], jt["shaft"],
                    hole_printed=not (steel or jt.get("hole_bought")), shaft_printed=not (steel or jt.get("shaft_bought")),
                    hole_dev=hd, shaft_dev=sd, process=process, material="steel" if steel else material, mu=jt.get("mu"),
                    length=jt.get("length"), hub_od=jt.get("hub_od"), shaft_id=jt.get("shaft_id", 0.0),
                    hole_mat=jt.get("hole_mat", material), shaft_mat=jt.get("shaft_mat", material),
                    hole_bed_entry=jt.get("hole_bed_entry", False), shaft_bed_leads=jt.get("shaft_bed_leads", False))


def run(spec, name, process):
    """Print the report for one process. Returns the number of locked meshes."""
    mat = spec.get("material", "PLA")
    joints = {j["name"]: j for j in spec.get("joints", [])}
    print(f"\n=== process: {name}" + (f"  (hole -{process['hole']}, od +{process['od']}, flank +{process['flank']} mm)" if process else "  (ISO codes)"))
    rows, locked = [], 0
    for st in spec["stages"]:
        zs, zp, zr, m, ds = st["zs"], st["zp"], st["zr"], st["m"], st.get("ds", 0.0)
        shrink, p = 0.0, 0.0
        rj = joints.get(st.get("ring_joint", ""))
        if rj:
            fit = joint_row(rj, process, mat)
            interf = -float(fit["c_min"])
            ring_mat = mat if process else st.get("ring_material", "20MnCr5")
            house_mat = mat if process else st.get("housing_material", "6082-T6")
            p, shrink = gc.ring_press_shrink(interf, rj["shaft"], st["ring_root_d"], st["housing_od"], ring_mat, house_mat)
        sp = gc.mesh(zs, zp, m, ds1=ds, ds2=ds, process=process)
        pr = gc.mesh(zp, zr, m, internal=True, ds1=ds, ds2=ds, ring_shrink=shrink, process=process)
        for label, r in ((f"{st['name']} sun-planet", sp), (f"{st['name']} planet-ring", pr)):
            locked += r["lock"]
            rows.append([label, f"{r['j0']:.3f}", f"{r['j']:+.3f}", f"{r['c0']:.3f}", f"{r['c']:+.3f}",
                         f"{r['approach']:.3f}", "LOCK" if r["lock"] else "runs"])
        if rj and shrink:
            rows.append([f"  ring pressed: {p:.1f} MPa, teeth move in", "", "", "", "", f"{shrink:.3f}", ""])
    print(text_table(rows, ["mesh", "backlash drawn", "backlash made", "tip clr drawn", "tip clr made", "radial approach", "result"]))

    if process is None:
        rows = []
        for st in spec["stages"]:
            t = st.get("steel_tol", {})
            for dist in t.get("distortion_cases", [0.0]):
                for label, z1, z2, internal, ring_coax in (("sun-planet", st["zs"], st["zp"], False, 0.0),
                                                           ("planet-ring", st["zp"], st["zr"], True, t.get("ring_coax", 0.0))):
                    r = gc.steel_backlash(z1, z2, st["m"], internal, st.get("ds", 0), st.get("ds", 0), t.get("grade", 8),
                                          t.get("pin_tp", 0.0) / 2, ring_coax, dist if internal else 0.0)
                    rows.append([f"{st['name']} {label}", f"{dist:.3f}" if internal else "-", f"{r['radial_wc']:.4f}",
                                 f"{r['j_min_wc']:+.4f}", f"{r['j_min_rss']:+.4f}",
                                 "LOCK possible" if r["j_min_wc"] <= 0 else "runs"])
        print("steel tolerance stack (ISO 1328 grade runout, pin true position, ring coaxiality, heat-treat distortion of the ring teeth)")
        print(text_table(rows, ["mesh", "ring distortion", "radial errors wc", "backlash min wc", "backlash min rss", "result"]))

    rows = []
    for st in spec["stages"]:
        c = gears.planetary_checks(st["zs"], st["zp"], st["zr"], st["n"], st["m"])
        rows.append([st["name"], c["coaxial"], c["assembly"], f"{c['neighbour_gap']:.2f}",
                     f"{gc.lock_flank(st.get('ds', 0), st.get('ds', 0)):.4f}"])
    print(text_table(rows, ["stage", "coaxial", "assembly (zs+zr)/n", "planet-planet gap", "flank growth that locks"]))

    rows = []
    for jt in spec.get("joints", []):
        if process is None and jt.get("steel", {}).get("skip"):
            continue
        r = joint_row(jt, process, mat)
        force = "" if r["force"] is None else f"{r['force']:.0f}"
        shown = jt if process else {**jt, **jt.get("steel", {})}
        rows.append([jt["name"], f"{shown['hole']:g}/{shown['shaft']:g}", f"{r['c_min']:+.3f}", f"{r['c_max']:+.3f}",
                     f"{r['c_entry']:+.3f}", force, r["feel"], jt.get("reported", "") if process else ""])
    print(text_table(rows, ["joint", "hole/shaft drawn", "clr min", "clr max", "clr at entry", "push N", "predicted", "reported"]))
    return locked


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("spec")
    ap.add_argument("--process", choices=list(gc.FDM) + ["steel"])
    a = ap.parse_args()
    with open(a.spec, encoding="utf-8") as f:
        spec = json.load(f)
    names = [a.process] if a.process else list(gc.FDM) + ["steel"]
    for nm in names:
        run(spec, nm, None if nm == "steel" else gc.FDM[nm])


if __name__ == "__main__":
    main()
