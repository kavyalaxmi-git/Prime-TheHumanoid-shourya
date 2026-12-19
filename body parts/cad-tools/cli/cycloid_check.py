"""Audit a cycloid stage drawn in a STEP: profile vs ideal, undercut, meshing sweep, loads.

  python cycloid_check.py <step> --disc 35 --pins 9-34 [--out-pins 42-49] [--e 1.0] [--torque 20]

Reads the disc outline at mid-thickness, the ring-pin circle and pin radius from the pin parts,
and the eccentricity from the disc centre (or --e when the disc is drawn centred). Reports K1,
undercut margin, drawn-minus-ideal radial deviation, the min / max gap over a 3-lobe sweep, the
output-hole play, and the pin loads per N*m (and at --torque on this disc).
"""

import argparse
import math

import numpy as np

import _common as C
from cadkit import beams, contact, cycloid, occ, section


def circle_fit(poly):
    c = poly.mean(axis=0)
    return c, float(np.mean(np.hypot(*(poly - c).T)))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("step")
    ap.add_argument("--disc", type=int, required=True)
    ap.add_argument("--pins", required=True, help="ring pin part indices")
    ap.add_argument("--out-pins", default=None, help="output pin part indices")
    ap.add_argument("--e", type=float, default=None)
    ap.add_argument("--axis", default="0,0")
    ap.add_argument("--torque", type=float, default=None, help="N*m carried by this disc")
    ap.add_argument("--pin-arm", type=float, default=None, help="output pin cantilever arm mm (for bending)")
    a = ap.parse_args()
    P = C.load_parts(a.step)
    ax = np.array(list(map(float, a.axis.split(","))))
    disc = P[a.disc].shape
    b = occ.bbox(disc)
    zm = (b[2] + b[5]) / 2
    polys = section.cut(disc, "xy", zm, step=0.02)
    outer, holes = max(polys, key=lambda t: len(t[0]))
    outer = outer - ax
    pins = [P[i].shape for i in C.indices(a.pins)]
    pc = np.array([occ.centroid(s)[:2] for s in pins]) - ax
    Rp = float(np.mean(np.hypot(*pc.T)))
    rp = float(np.mean([min(occ.size(s)[:2]) for s in pins])) / 2
    zp = len(pins)
    lo, hi = section.radial_extent(disc, zm, tuple(ax))
    # disc centre: the centre of its largest inner hole (the eccentric-bearing bore). The outline's
    # bounding box is NOT centred on the disc when the lobe count is odd.
    fits_ = [circle_fit(h - ax) for h in holes]
    if fits_:
        centre = max(fits_, key=lambda t: t[1])[0]
    else:
        x, y = outer[:, 0], outer[:, 1]
        cr = x * np.roll(y, -1) - np.roll(x, -1) * y
        centre = np.array([np.sum((x + np.roll(x, -1)) * cr), np.sum((y + np.roll(y, -1)) * cr)]) / (3 * np.sum(cr))
    e = a.e if a.e is not None else float(np.hypot(*centre))
    if a.e is not None and np.hypot(*centre) < 1e-3:
        print("disc drawn centred: sweep starts at angle 0 with --e")
    print(f"disc {a.disc} {P[a.disc].name}: z {b[2]:.2f}..{b[5]:.2f}, outline {len(outer)} pts, r {lo:.3f}..{hi:.3f}, centre ({centre[0]:.3f}, {centre[1]:.3f})")
    print(f"ring pins: {zp} x Ø{2 * rp:.3f} on Ø{2 * Rp:.3f}; lobes expected {zp - 1}; e {e:.4f}")
    k = cycloid.k1(e, zp, Rp)
    u = cycloid.undercut(Rp, e, rp, zp - 1)
    print(f"K1 {k:.3f} (usual 0.5-0.8); pitch-curve min convex radius {u['rho_min']:.3f} vs pin radius {rp:.3f}: "
          f"margin {u['margin']:.3f} -> {'no undercut' if u['ok'] else 'UNDERCUT'}")
    cmp_ = cycloid.compare_drawn(outer, Rp, e, rp, zp, centre)
    print(f"drawn - ideal radial deviation {cmp_['dev_min']:+.4f} .. {cmp_['dev_max']:+.4f} mm "
          f"(negative = relief / play), best rotation {cmp_['rot_deg']:.3f} deg")
    sw = cycloid.mesh_sweep(outer, Rp, e, rp, zp, centre, stride=max(1, len(outer) // 6000))
    print(f"meshing sweep (3 lobe pitches, sense {sw['sense']:+d}): min gap {sw['min_gap']:+.4f} mm "
          f"(negative = interference), worst-pose play {sw['max_pose_min_gap']:+.4f}, pins within 0.02 mm: {sw['contacts']}")
    # output holes in the disc
    off_axis = [(c, r) for c, r in fits_ if np.hypot(*(c - centre)) > 1.0]
    if a.out_pins and off_axis:
        ops = [P[i].shape for i in C.indices(a.out_pins)]
        oc = np.array([occ.centroid(s)[:2] for s in ops]) - ax
        Rw = float(np.mean(np.hypot(*oc.T)))
        dw = float(np.mean([min(occ.size(s)[:2]) for s in ops]))
        dh = 2 * float(np.mean([r for _, r in off_axis]))
        print(f"output: {len(ops)} pins Ø{dw:.3f} on Ø{2 * Rw:.3f}, disc holes Ø{dh:.3f} x {len(off_axis)}: "
              f"hole - pin - 2e = {dh - dw - 2 * e:+.4f} mm (0 = no play, < 0 = binds)")
        L = cycloid.loads_per_nm(e, zp, Rp, len(ops), Rw)
        print(f"per 1 N*m on this disc: ring pin max {L['f_ring']:.2f} N, output pin max {L['f_out']:.2f} N, "
              f"eccentric bearing {L['f_brg']:.2f} N")
        if a.torque:
            T = a.torque
            fr, fo, fb = L["f_ring"] * T, L["f_out"] * T, L["f_brg"] * T
            width = b[5] - b[2]
            pr = contact.line(fr, width, rp)["p0"]
            po = contact.line(fo, width, dw / 2, -dh / 2)["p0"]
            print(f"at {T} N*m: ring pin {fr:.0f} N (Hertz {pr:.0f} MPa steel), output pin {fo:.0f} N (Hertz {po:.0f} MPa), "
                  f"bearing {fb:.0f} N")
            if a.pin_arm:
                s = beams.pin(fo, dw, "cantilever", a=a.pin_arm)
                print(f"output pin cantilever {a.pin_arm} mm: bending {s['sigma']:.0f} MPa, tip deflection {s['deflection'] * 1000:.1f} um")


if __name__ == "__main__":
    main()
