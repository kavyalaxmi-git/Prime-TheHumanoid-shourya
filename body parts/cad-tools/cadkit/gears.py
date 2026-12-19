"""Spur gears and planetary stages: geometry, inspection sizes, strength. Units: mm, N, MPa.

Strength uses the simplified ISO 6336 form already used in shoulder rev1.6 calc.py:
sigma_H = ZE ZH Zeps sqrt(Ft/(b d1) (u+-1)/u K), Lewis root stress, and a crowned
line-contact model for KHbeta.
"""

import math

import numpy as np

from . import materials

PA = math.radians(20.0)


def inv(a):
    return math.tan(a) - a


def inv_inverse(v):
    """Pressure angle whose involute function equals v (Newton)."""
    a = 0.5
    for _ in range(60):
        a -= (math.tan(a) - a - v) / (math.tan(a) ** 2)
    return a


def dims(z, m, x=0.0, internal=False, pa=PA):
    """Reference, base, tip and root diameters (ISO 53 rack, addendum m, dedendum 1.25 m)."""
    d = z * m
    db = d * math.cos(pa)
    if internal:
        return dict(d=d, db=db, da=d - 2 * m * (1 - x), df=d + 2 * 1.25 * m, p=math.pi * m)
    return dict(d=d, db=db, da=d + 2 * m * (1 + x), df=d - 2 * m * (1.25 - x), p=math.pi * m)


def contact_ratio(z1, z2, m, internal=False, pa=PA):
    """Transverse contact ratio of a standard x = 0 pair (z2 internal when internal=True)."""
    g1, g2 = dims(z1, m), dims(z2, m, internal=internal)
    a = m * (z2 - z1) / 2 if internal else m * (z1 + z2) / 2
    r1a, r1b = g1["da"] / 2, g1["db"] / 2
    r2a, r2b = g2["da"] / 2, g2["db"] / 2
    pb = math.pi * m * math.cos(pa)
    s1 = math.sqrt(r1a ** 2 - r1b ** 2)
    s2 = math.sqrt(max(r2a ** 2 - r2b ** 2, 0))
    if internal:
        return (s1 - s2 + a * math.sin(pa)) / pb
    return (s1 + s2 - a * math.sin(pa)) / pb


def min_teeth_no_undercut(pa=PA, x=0.0):
    return math.ceil(2 * (1 - x) / math.sin(pa) ** 2)


def lewis_y(z):
    """Lewis form factor approximation, 20 deg full depth."""
    return math.pi * (0.154 - 0.912 / z)


def lewis_stress(ft, b, m, z, k=1.0):
    return ft * k / (b * m * lewis_y(z))


def ze(m1="20MnCr5", m2="20MnCr5"):
    """Elasticity factor ZE = sqrt(E*/pi) in sqrt(MPa) (189.8 steel/steel)."""
    return math.sqrt(materials.estar(m1, m2) / math.pi)


def sigma_h(ft, b, d1, u, k=1.0, internal=False, m1="20MnCr5", m2="20MnCr5", zh=2.495, zeps=0.9):
    """ISO 6336 contact stress (MPa). u = z2/z1 >= 1."""
    uu = (u - 1) / u if internal else (u + 1) / u
    return ze(m1, m2) * zh * zeps * math.sqrt(ft / (b * d1) * uu * k)


def k_h_beta(ft, b, f_ma_um, crown_um, c_gamma=20.0, n=400):
    """Face load factor from misalignment f_ma (um over b) and lead crowning (um each end)."""
    xs = [-b / 2 + b * (i + 0.5) / n for i in range(n)]
    gap = [f_ma_um * x / b + crown_um * (2 * x / b) ** 2 for x in xs]
    g0 = min(gap)
    gap = [g - g0 for g in gap]
    lo, hi = 0.0, 1000.0
    for _ in range(60):
        d = (lo + hi) / 2
        load = sum(c_gamma * max(0.0, d - g) for g in gap) * b / n
        lo, hi = (d, hi) if load < ft else (lo, d)
    return c_gamma * lo / (ft / b)


def span_wk(z, m, k=None, ds=0.0, pa=PA):
    """Base tangent length over k teeth (k default round(z/9 + 0.5)); with thickness reduction ds."""
    k = k or max(2, math.floor(z / 9 + 1.0))  # z/9 + 0.5 rounded half up
    w = m * math.cos(pa) * (math.pi * (k - 0.5) + z * inv(pa))
    return dict(k=k, W=w, W_allow=w - ds * math.cos(pa))


def over_pins(z, m, dp, ds=0.0, internal=False, pa=PA):
    """Measurement over (external) or between (internal) two pins; even z exact, odd z corrected."""
    s = math.pi * m / 2 + (ds if internal else -ds)
    if internal:
        a_m = inv_inverse(s / (z * m) + inv(pa) - dp / (z * m * math.cos(pa)))
    else:
        a_m = inv_inverse(s / (z * m) + inv(pa) + dp / (z * m * math.cos(pa)) - math.pi / z)
    dm = z * m * math.cos(pa) / math.cos(a_m)
    if z % 2:
        dm *= math.cos(math.pi / (2 * z))
    return dict(M=dm - dp if internal else dm + dp, alpha_deg=math.degrees(a_m))


# ---------------------------------------------------------------- planetary
def planetary_ratio(zs, zr, fixed="ring"):
    """Sun input. Ring fixed: carrier out, 1 + zr/zs. Carrier fixed: ring out, -zr/zs."""
    return 1 + zr / zs if fixed == "ring" else -zr / zs


def planetary_checks(zs, zp, zr, n, m, margin=0.5):
    """Coaxial, assembly and neighbour conditions for a simple planetary set."""
    a = m * (zs + zp) / 2
    da_p = m * (zp + 2)
    nb = 2 * a * math.sin(math.pi / n) - da_p
    return dict(coaxial=(zr == zs + 2 * zp), assembly=((zs + zr) % n == 0),
                neighbour_gap=nb, neighbour_ok=nb >= margin, centre_distance=a,
                ratio=planetary_ratio(zs, zr))


def planetary_search(target, m, n=3, zs_range=(12, 40), ring_od_max=None, tol=0.05):
    """All (zs, zp, zr) with ratio within tol of target that pass every check, best first."""
    out = []
    for zs in range(zs_range[0], zs_range[1] + 1):
        for zp in range(12, 80):
            zr = zs + 2 * zp
            r = planetary_ratio(zs, zr)
            if abs(r - target) / target > tol:
                continue
            c = planetary_checks(zs, zp, zr, n, m)
            if not (c["assembly"] and c["neighbour_ok"]):
                continue
            od = m * zr + 2 * 1.25 * m
            if ring_od_max and od > ring_od_max:
                continue
            out.append(dict(zs=zs, zp=zp, zr=zr, ratio=r, ring_root_d=od, **{k: c[k] for k in ("neighbour_gap", "centre_distance")}))
    return sorted(out, key=lambda d: (abs(d["ratio"] - target), d["ring_root_d"]))


def stage_forces(t_out_nm, zs, zr, n, m, share=1.2):
    """Tangential force per planet (N) from carrier torque, with load-share factor."""
    ts = t_out_nm / planetary_ratio(zs, zr)
    return 2 * ts * 1000 / (zs * m) / n * share


# ---------------------------------------------------------------- outline (numpy)
def tooth_outline(z, m, backlash=0.0, internal=False, pa=PA, pts_flank=12, pts_arc=4):
    """Closed (N, 2) polygon of a spur gear (or the space outline for a ring)."""
    rp = z * m / 2
    rb = rp * math.cos(pa)
    if internal:
        r_tip, r_root = rp - m, rp + 1.25 * m
        half = (math.pi * m / 2 + backlash / 2) / (2 * rp)  # half space angle at pitch
    else:
        r_tip, r_root = rp + m, rp - 1.25 * m
        half = (math.pi * m / 2 - backlash / 2) / (2 * rp)
    lo, hi = (min(r_tip, r_root), max(r_tip, r_root))

    def th(r):
        a = math.acos(rb / max(r, rb))
        return max(half + inv(pa) - inv(a), 0.002)

    radii = np.linspace(max(lo, rb), hi, pts_flank)
    pitch = 2 * math.pi / z
    pts = []
    for i in range(z):
        c = i * pitch
        if internal:
            # space between ring teeth: flank radii from the tip (inner) to the root (outer)
            pts += [(r * math.cos(c - th(r)), r * math.sin(c - th(r))) for r in radii]
            pts += [(hi * math.cos(c + t), hi * math.sin(c + t)) for t in np.linspace(-th(hi), th(hi), pts_arc)[1:-1]]
            pts += [(r * math.cos(c + th(r)), r * math.sin(c + th(r))) for r in radii[::-1]]
            pts += [(lo * math.cos(t), lo * math.sin(t)) for t in np.linspace(c + th(lo), c + pitch - th(lo), pts_arc)[1:-1]]
        else:
            pts += [(r * math.cos(c - th(r)), r * math.sin(c - th(r))) for r in radii]
            pts += [(hi * math.cos(c + t), hi * math.sin(c + t)) for t in np.linspace(-th(hi), th(hi), pts_arc)[1:-1]]
            pts += [(r * math.cos(c + th(r)), r * math.sin(c + th(r))) for r in radii[::-1]]
            pts += [(lo * math.cos(t), lo * math.sin(t)) for t in np.linspace(c + th(lo), c + pitch - th(lo), pts_arc)[1:-1]]
    return np.array(pts)
