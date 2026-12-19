"""Engineering calculator: one command per question. Plain Python + numpy (no CAD kernel).

  python calc.py bearing --name 61816 --fr 800 --fa 200 --rpm 30 --hours 5000
  python calc.py bearing --size 65,75,6 [--dw 3 --z 56]          ISO 281 estimate for a non-catalogue size
  python calc.py bolt --size M4 --n 8 --pcd 120 --torque 50 --tilt 40 --material 6082-T6 --engage 8
  python calc.py fit --d 20 --hole H7 --shaft g6 [--alpha-hole 23.4 --alpha-shaft 11.5]
  python calc.py fit --bearing-inner 65 --seat k5 | --bearing-outer 85 --seat H7
  python calc.py pin --F 500 --d 4 --arm 10 [--material 100Cr6]  [--case simple --L 20]
  python calc.py hertz --F 300 --L 8 --r1 2.5 [--r2 -2.75] [--m1 100Cr6 --m2 PLA]
  python calc.py gear --z1 18 --z2 36 --m 0.8 --b 10 --torque 2 [--internal]
  python calc.py planetary --ratio 6 --m 0.8 --planets 3 [--ring-od 90] [--torque 30]
  python calc.py cycloid --ratio 25 --R 50 [--rp 2.5 --e 1.0] [--torque 50] [--dxf disc.dxf]
  python calc.py actuator --motor LA8308-KV90 --stage cycloid,25,0.8 [--stage planet,6,0.95] [--volts 24,48]
  python calc.py joint --joint "hip pitch" --body 35 [--leg 0.8]
  python calc.py motor --motor LA8308-KV90 --torque 0.9
  python calc.py press --d 20 --interf 15 --hub-od 30 --L 10
  python calc.py materials | bearings | screws               tables
"""

import argparse
import math

import _common as C  # noqa: F401  (sys.path)
from cadkit import actuator, beams, bearings, contact, cycloid, fasteners, fits, gears, materials, motor
from cadkit.report import text_table


def p(rows, head, digits=3):
    print(text_table(rows, head, digits))


def cmd_bearing(a):
    if a.name:
        r = bearings.lookup(a.name)
        C_, C0, kind = r["C"], r["C0"], "ball" if r["kind"] == "ball" else "roller"
        print(f"{a.name}: {r['d']} x {r['D']} x {r['B']}, C {C_} N, C0 {C0} N ({r['source']})")
    else:
        d, D, B = map(float, a.size.split(","))
        e = bearings.estimate_ball(d, D, B, Dw=a.dw, Z=a.z)
        C_, C0, kind = e["C"], e["C0"], "ball"
        print(f"{d:g} x {D:g} x {B:g} estimate: balls {e['Z']} x Ø{e['Dw']}, C {C_:.0f} N, C0 {C0:.0f} N (ISO 281/76)")
        m = bearings.find(d, D, B)
        print("catalogue matches: " + (", ".join(x["name"] for x in m) or "none in cadkit table"))
    if a.fr is not None:
        P, P0 = bearings.equivalent(a.fr, a.fa, C0) if kind == "ball" else (a.fr, a.fr)
        print(f"Fr {a.fr} Fa {a.fa}: P {P:.0f} N, P0 {P0:.0f} N, static safety s0 {bearings.static_safety(C0, P0):.2f}")
        if C_:
            l = bearings.life(C_, P, a.rpm, kind)
            print(f"L10 {l['Mrev']:.1f} Mrev" + (f" = {l['hours']:,.0f} h at {a.rpm} rpm" if a.rpm else ""))
            if a.hours and a.rpm:
                print(f"load for {a.hours} h at {a.rpm} rpm: {bearings.load_for_life(C_, a.hours, a.rpm, kind):.0f} N")
    if a.moment is not None and a.span:
        fr, ff = bearings.pair_radial(a.moment * 1000, a.fr or 0.0, a.span, a.overhang)
        print(f"pair under {a.moment} N*m (+ Fr {a.fr or 0}) span {a.span}: rear {fr:.0f} N, front {ff:.0f} N")


def cmd_bolt(a):
    pre = fasteners.preload(a.size, a.grade, a.mu, a.mu)
    fm = fasteners.preload_at_torque(a.size, a.tighten) if a.tighten else pre["FM"]
    print(f"{a.size} {a.grade} mu {a.mu}: FM {pre['FM']:.0f} N at MA {pre['MA']:.2f} N*m (90 % yield)"
          + (f"; at {a.tighten} N*m: {fm:.0f} N" if a.tighten else ""))
    r = fasteners.M[a.size]
    print(f"holes: tap {r['tap']}, clearance {r['close']} / {r['medium']}, cbore Ø{r['cbore']} x {r['k'] + 0.3:g}, "
          f"csk Ø{r['csk']}, insert Ø{r['insert']}, key {r['key']}")
    if a.n and a.pcd:
        j = fasteners.joint(a.n, a.size, fm, a.pcd / 2, a.r_in or a.pcd / 2 - 2 * r["d"], a.r_out or a.pcd / 2 + 2 * r["d"],
                            a.mu_joint, a.torque or 0, a.tilt or 0)
        print(f"{a.n} x {a.size} on Ø{a.pcd}: clamp {j['clamp']:.0f} N, slip torque {j['slip_torque']:.1f} N*m"
              + (f" (SF {j['sf_slip']:.2f})" if j["sf_slip"] else "") + f", separation moment {j['sep_moment']:.1f} N*m"
              + (f" (SF {j['sf_sep']:.2f})" if j["sf_sep"] else ""))
        if a.torque:
            n, per = fasteners.screws_for_torque(a.torque, a.size, a.pcd / 2, a.mu_joint)
            print(f"screws needed for {a.torque} N*m by friction (SF 1.5): {n} ({per:.1f} N*m each)")
    if a.material:
        eng = a.engage or 1.5 * r["d"]
        s = fasteners.strip_for_material(a.size, eng, a.material)
        need = fasteners.engagement_needed(a.size, fm, a.material)
        print(f"thread in {a.material}, engagement {eng:g}: strip {s:.0f} N vs FM {fm:.0f} N (SF {s / fm:.2f}); "
              f"engagement for SF 1.5: {need:.1f} mm")
    if a.grip:
        print(f"screw length for grip {a.grip}: {fasteners.length_for(a.grip, a.size)} mm (tapped), "
              f"{fasteners.length_for(a.grip, a.size, through_nut=True)} mm (nut)")


def cmd_fit(a):
    if a.bearing_inner or a.bearing_outer:
        d = a.bearing_inner or a.bearing_outer
        lo, hi = fits.bearing_fit(d, a.seat, "inner" if a.bearing_inner else "outer")
        print(f"bearing {'bore' if a.bearing_inner else 'OD'} Ø{d} on {a.seat}: {lo:+.1f} .. {hi:+.1f} um (+ clearance)")
        return
    lo, hi = fits.fit(a.d, a.hole, a.shaft)
    print(f"Ø{a.d} {a.hole}/{a.shaft}: hole {fits.hole(a.d, a.hole)} shaft {fits.shaft(a.d, a.shaft)} um -> "
          f"clearance {lo:+.1f} .. {hi:+.1f} um")
    if a.alpha_hole is not None:
        for dT in (-40, -20, 20, 60):
            g = fits.thermal(a.d, a.alpha_hole, a.alpha_shaft, dT)
            print(f"  dT {dT:+d} K: {lo + g:+.1f} .. {hi + g:+.1f} um")


def cmd_pin(a):
    m = materials.get(a.material)
    r = beams.pin(a.F, a.d, a.case, a=a.arm, L=a.L, E=m["E"])
    print(f"Ø{a.d} {a.case}: M {r['M']:.0f} N*mm, bending {r['sigma']:.0f} MPa, shear {r['tau']:.0f} MPa, "
          f"deflection {r['deflection'] * 1000:.1f} um")
    print(f"{a.material}: allow peak {m['bend_pk']} / rated {m['bend_rt']} MPa -> "
          f"F max {beams.pin_force_for(m['bend_pk'], a.d, a.case, a.arm, a.L):.0f} / {beams.pin_force_for(m['bend_rt'], a.d, a.case, a.arm, a.L):.0f} N")


def cmd_hertz(a):
    r2 = a.r2 if a.r2 is not None else float("inf")
    r = contact.line(a.F, a.L, a.r1, r2, a.m1, a.m2)
    lim = min(materials.get(a.m1)["hz_pk"], materials.get(a.m2)["hz_pk"]), min(materials.get(a.m1)["hz_rt"], materials.get(a.m2)["hz_rt"])
    print(f"line contact: p0 {r['p0']:.0f} MPa, half-width {r['b'] * 1000:.1f} um, tau max {r['tau_max']:.0f} MPa at {r['depth'] * 1000:.0f} um")
    print(f"allowed peak {lim[0]} / rated {lim[1]} MPa -> F max {contact.line_force_for(lim[0], a.L, a.r1, r2, a.m1, a.m2):.0f} / "
          f"{contact.line_force_for(lim[1], a.L, a.r1, r2, a.m1, a.m2):.0f} N")


def cmd_gear(a):
    g1 = gears.dims(a.z1, a.m)
    g2 = gears.dims(a.z2, a.m, internal=a.internal)
    eps = gears.contact_ratio(a.z1, a.z2, a.m, a.internal)
    print(f"z{a.z1}/z{a.z2} m{a.m}: d {g1['d']:.3f}/{g2['d']:.3f}, da {g1['da']:.3f}/{g2['da']:.3f}, df {g1['df']:.3f}/{g2['df']:.3f}, "
          f"contact ratio {eps:.3f}, min teeth (no undercut) {gears.min_teeth_no_undercut()}")
    w = gears.span_wk(a.z1, a.m, ds=a.backlash / 2)
    print(f"pinion W{w['k']} {w['W']:.3f} (with allowance {w['W_allow']:.3f})")
    if a.torque:
        ft = 2 * a.torque * 1000 / g1["d"]
        u = a.z2 / a.z1
        print(f"Ft {ft:.0f} N, Lewis root {gears.lewis_stress(ft, a.b, a.m, a.z1, a.k):.0f} MPa, "
              f"sigma_H {gears.sigma_h(ft, a.b, g1['d'], u, a.k, a.internal, a.mat, a.mat):.0f} MPa ({a.mat}, K {a.k})")


def cmd_planetary(a):
    rows = gears.planetary_search(a.ratio, a.m, a.planets, ring_od_max=a.ring_od, tol=a.tol)
    p([(r["zs"], r["zp"], r["zr"], r["ratio"], r["ring_root_d"], r["neighbour_gap"], r["centre_distance"]) for r in rows[:15]],
      ["zs", "zp", "zr", "ratio", "ring root Ø", "planet gap", "centre dist"])
    if a.torque and rows:
        r = rows[0]
        ft = gears.stage_forces(a.torque, r["zs"], r["zr"], a.planets, a.m)
        print(f"best set at {a.torque} N*m out: Ft per planet {ft:.0f} N, Lewis sun {gears.lewis_stress(ft, a.b, a.m, r['zs']):.0f} MPa, "
              f"sigma_H sun {gears.sigma_h(ft, a.b, r['zs'] * a.m, r['zp'] / r['zs']):.0f} MPa (steel, K 1, b {a.b})")


def cmd_cycloid(a):
    if a.e is None:
        d = cycloid.design(a.ratio, a.R, a.rp)
        p([(r["K1"], r["e"], r["r_pin"] * 2, r["rho_min"], r["margin"], r["ligament"], r["ok"]) for r in d["rows"]],
          ["K1", "e", "pin Ø", "rho min", "undercut margin", "pin ligament", "ok"])
        return
    zp = int(a.ratio) + 1
    rp = a.rp or cycloid.design(a.ratio, a.R)["rows"][0]["r_pin"]
    u = cycloid.undercut(a.R, a.e, rp, zp - 1)
    L = cycloid.loads_per_nm(a.e, zp, a.R, a.n_out, a.r_out or a.R * 0.55)
    print(f"zp {zp}, K1 {L['K1']:.3f}, undercut margin {u['margin']:.3f} ({'ok' if u['ok'] else 'UNDERCUT'}), "
          f"pin ligament {cycloid.pin_ligament(a.R, zp, rp):.2f}")
    print(f"per N*m on one disc: ring pin {L['f_ring']:.2f} N, output pin {L['f_out']:.2f} N, bearing {L['f_brg']:.2f} N")
    if a.torque:
        t = a.torque * a.share
        print(f"at {a.torque} N*m stage output ({a.share:.0%} on the worse disc): ring pin {L['f_ring'] * t:.0f} N, "
              f"output pin {L['f_out'] * t:.0f} N, bearing {L['f_brg'] * t:.0f} N")
    if a.dxf or a.csv:
        pts = cycloid.ideal_profile(a.R, a.e, rp, zp, a.dr, 4000)
        if a.dxf:
            cycloid.write_dxf(a.dxf, pts)
        if a.csv:
            cycloid.write_csv(a.csv, pts)
        print("profile written")


def cmd_actuator(a):
    st = []
    for s in a.stage:
        lab, i, n = s.split(",")
        st.append((lab, float(i), float(n)))
    act = actuator.Actuator(motor.get(a.motor), st)
    p(actuator.spec_rows(act, tuple(float(v) for v in a.volts.split(","))), ["item", "value", "unit", "note"])
    if a.torque:
        print(f"at {a.torque} N*m out: phase current {act.current_for(a.torque):.2f} A; stage torques: "
              + ", ".join(f"{l} {t:.2f}" for l, t in act.stage_torques(a.torque)))


def cmd_joint(a):
    d = actuator.joint_demand(a.joint, a.body, a.leg, a.payload)
    print(f"{a.joint}, body {a.body} kg: static {d['static']:.0f} N*m, peak {d['peak']:.0f} N*m, continuous {d['continuous']:.0f} N*m")
    print(f"assumptions: {d['assumptions']}")


def cmd_motor(a):
    m = motor.get(a.motor)
    i = m.current(a.torque)
    print(f"{m.name}: Kt {m.kt:.4f}; {a.torque} N*m -> {i:.2f} A, copper {m.copper_loss(i, 25):.1f} W at 25 C / "
          f"{m.copper_loss(i, 90):.1f} W at 90 C, needs {m.thermal_resistance_needed(a.torque):.2f} K/W")
    for v in (24, 48):
        print(f"  {v} V: no-load {m.speed_no_load(v):.0f} rpm, at torque {m.speed_at(v, a.torque):.0f} rpm")


def cmd_press(a):
    pr = fits.press_pressure(a.interf, a.d, a.hub_od, a.shaft_id, materials.get(a.hub)["E"], materials.get(a.shaft)["E"])
    print(f"Ø{a.d} interference {a.interf} um: pressure {pr:.1f} MPa, holds {fits.press_torque(pr, a.d, a.L, a.mu):.2f} N*m (mu {a.mu}), "
          f"hub hoop ~{beams.ring_hoop(pr, a.d / 2, (a.hub_od - a.d) / 2):.0f} MPa")


def cmd_tables(a):
    if a.cmd == "materials":
        p([(k, v["rho"], v["E"], v["Rp"], v["Rm"], v["bend_pk"], v["bend_rt"], v["hz_pk"], v["hz_rt"]) for k, v in materials.MAT.items()],
          ["material", "rho", "E", "Rp", "Rm", "bend pk", "bend rt", "Hz pk", "Hz rt"], 2)
    elif a.cmd == "bearings":
        p(bearings.table_rows(), bearings.TABLE_HEADERS)
    else:
        p([(k, v["P"], v["tap"], v["close"], v["medium"], v["cbore"], v["k"], v["csk"], v["insert"], v["key"], v["As"])
           for k, v in fasteners.M.items()], ["size", "pitch", "tap", "close", "medium", "cbore", "head k", "csk", "insert", "key", "As"])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    b = sp.add_parser("bearing")
    b.add_argument("--name")
    b.add_argument("--size")
    b.add_argument("--dw", type=float)
    b.add_argument("--z", type=int)
    b.add_argument("--fr", type=float)
    b.add_argument("--fa", type=float, default=0.0)
    b.add_argument("--rpm", type=float)
    b.add_argument("--hours", type=float)
    b.add_argument("--moment", type=float, help="N*m on a bearing pair")
    b.add_argument("--span", type=float)
    b.add_argument("--overhang", type=float, default=0.0)
    b = sp.add_parser("bolt")
    b.add_argument("--size", required=True)
    b.add_argument("--grade", default="12.9")
    b.add_argument("--mu", type=float, default=0.12)
    b.add_argument("--mu-joint", type=float, default=0.15)
    b.add_argument("--tighten", type=float, help="tightening torque N*m (else 90 % yield)")
    b.add_argument("--n", type=int)
    b.add_argument("--pcd", type=float)
    b.add_argument("--r-in", type=float)
    b.add_argument("--r-out", type=float)
    b.add_argument("--torque", type=float)
    b.add_argument("--tilt", type=float)
    b.add_argument("--material")
    b.add_argument("--engage", type=float)
    b.add_argument("--grip", type=float)
    b = sp.add_parser("fit")
    b.add_argument("--d", type=float)
    b.add_argument("--hole", default="H7")
    b.add_argument("--shaft", default="g6")
    b.add_argument("--alpha-hole", type=float)
    b.add_argument("--alpha-shaft", type=float, default=11.5)
    b.add_argument("--bearing-inner", type=float)
    b.add_argument("--bearing-outer", type=float)
    b.add_argument("--seat", default="k5")
    b = sp.add_parser("pin")
    b.add_argument("--F", type=float, required=True)
    b.add_argument("--d", type=float, required=True)
    b.add_argument("--arm", type=float)
    b.add_argument("--L", type=float)
    b.add_argument("--case", default="cantilever", choices=["cantilever", "simple", "fixed", "double_shear"])
    b.add_argument("--material", default="100Cr6")
    b = sp.add_parser("hertz")
    b.add_argument("--F", type=float, required=True)
    b.add_argument("--L", type=float, required=True)
    b.add_argument("--r1", type=float, required=True)
    b.add_argument("--r2", type=float)
    b.add_argument("--m1", default="100Cr6")
    b.add_argument("--m2", default="100Cr6")
    b = sp.add_parser("gear")
    b.add_argument("--z1", type=int, required=True)
    b.add_argument("--z2", type=int, required=True)
    b.add_argument("--m", type=float, required=True)
    b.add_argument("--b", type=float, default=10.0)
    b.add_argument("--torque", type=float, help="pinion torque N*m")
    b.add_argument("--internal", action="store_true")
    b.add_argument("--backlash", type=float, default=0.05)
    b.add_argument("--k", type=float, default=1.65, help="KA KV KHbeta product")
    b.add_argument("--mat", default="20MnCr5")
    b = sp.add_parser("planetary")
    b.add_argument("--ratio", type=float, required=True)
    b.add_argument("--m", type=float, required=True)
    b.add_argument("--planets", type=int, default=3)
    b.add_argument("--ring-od", type=float)
    b.add_argument("--tol", type=float, default=0.05)
    b.add_argument("--torque", type=float)
    b.add_argument("--b", type=float, default=10.0)
    b = sp.add_parser("cycloid")
    b.add_argument("--ratio", type=float, required=True)
    b.add_argument("--R", type=float, required=True)
    b.add_argument("--rp", type=float)
    b.add_argument("--e", type=float)
    b.add_argument("--dr", type=float, default=0.0)
    b.add_argument("--n-out", type=int, default=8)
    b.add_argument("--r-out", type=float)
    b.add_argument("--torque", type=float)
    b.add_argument("--share", type=float, default=0.55)
    b.add_argument("--dxf")
    b.add_argument("--csv")
    b = sp.add_parser("actuator")
    b.add_argument("--motor", default="LA8308-KV90")
    b.add_argument("--stage", action="append", required=True, help="label,ratio,efficiency")
    b.add_argument("--volts", default="24,48")
    b.add_argument("--torque", type=float)
    b = sp.add_parser("joint")
    b.add_argument("--joint", required=True, choices=list(actuator.JOINT_DEFAULTS))
    b.add_argument("--body", type=float, required=True)
    b.add_argument("--leg", type=float, default=0.8)
    b.add_argument("--payload", type=float, default=0.0)
    b = sp.add_parser("motor")
    b.add_argument("--motor", default="LA8308-KV90")
    b.add_argument("--torque", type=float, required=True)
    b = sp.add_parser("press")
    b.add_argument("--d", type=float, required=True)
    b.add_argument("--interf", type=float, required=True, help="um diametral")
    b.add_argument("--hub-od", type=float, required=True)
    b.add_argument("--shaft-id", type=float, default=0.0)
    b.add_argument("--L", type=float, required=True)
    b.add_argument("--mu", type=float, default=0.12)
    b.add_argument("--hub", default="6082-T6")
    b.add_argument("--shaft", default="C45")
    for t in ("materials", "bearings", "screws"):
        sp.add_parser(t)
    a = ap.parse_args()
    if a.cmd in ("materials", "bearings", "screws"):
        return cmd_tables(a)
    globals()["cmd_" + a.cmd](a)


if __name__ == "__main__":
    main()
