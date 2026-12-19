"""Metric screws, holes, preload (VDI 2230 form), bolted joints, thread strip, dowels.

Units: mm, N, N*m, MPa. Hole sizes: ISO 273 clearance, ISO 4762 socket heads,
ISO 10642 / DIN 7991 countersunk, common heat-set insert holes (Ruthex class).
"""

import math

from . import materials

# size: pitch, d2 pitch dia, d3 minor, As stress area, tap drill, clear close, clear medium,
#       ISO 4762 head dk, head k, cbore dia, hex key, csk head dk (90 deg), insert hole
M = {
    "M2":   dict(d=2.0, P=0.40, d2=1.740, d3=1.509, As=2.07, tap=1.6, close=2.2, medium=2.4, dk=3.8, k=2.0, cbore=4.4, key=1.5, csk=4.0, insert=3.2),
    "M2.5": dict(d=2.5, P=0.45, d2=2.208, d3=1.948, As=3.39, tap=2.05, close=2.7, medium=2.9, dk=4.5, k=2.5, cbore=5.5, key=2.0, csk=5.0, insert=3.6),
    "M3":   dict(d=3.0, P=0.50, d2=2.675, d3=2.387, As=5.03, tap=2.5, close=3.2, medium=3.4, dk=5.5, k=3.0, cbore=6.5, key=2.5, csk=6.72, insert=4.0),
    "M4":   dict(d=4.0, P=0.70, d2=3.545, d3=3.141, As=8.78, tap=3.3, close=4.3, medium=4.5, dk=7.0, k=4.0, cbore=8.0, key=3.0, csk=8.96, insert=5.6),
    "M5":   dict(d=5.0, P=0.80, d2=4.480, d3=4.019, As=14.2, tap=4.2, close=5.3, medium=5.5, dk=8.5, k=5.0, cbore=10.0, key=4.0, csk=11.2, insert=6.4),
    "M6":   dict(d=6.0, P=1.00, d2=5.350, d3=4.773, As=20.1, tap=5.0, close=6.4, medium=6.6, dk=10.0, k=6.0, cbore=11.0, key=5.0, csk=13.44, insert=8.0),
    "M8":   dict(d=8.0, P=1.25, d2=7.188, d3=6.466, As=36.6, tap=6.8, close=8.4, medium=9.0, dk=13.0, k=8.0, cbore=15.0, key=6.0, csk=17.92, insert=10.0),
}
STD_LENGTHS = [3, 4, 5, 6, 8, 10, 12, 14, 16, 18, 20, 22, 25, 28, 30, 35, 40, 45, 50, 55, 60]
DOWELS = [1.5, 2, 2.5, 3, 4, 5, 6, 8, 10]                    # ISO 8734 diameters
NEEDLE_ROLLERS = [1.5, 2, 2.5, 3, 3.5, 4, 5, 6]               # DIN 5402 / ISO 3096 common


def size_for_hole(dia, tol=0.15):
    """Which screw and which hole role a measured hole diameter matches (list of (size, role, nominal))."""
    out = []
    for s, r in M.items():
        for role in ("tap", "close", "medium", "cbore", "insert", "d", "csk"):
            if abs(r[role] - dia) <= tol:
                out.append((s, role, r[role]))
    return sorted(out, key=lambda t: abs(t[2] - dia))


def preload(size, grade="12.9", mu_thread=0.12, mu_head=0.12, util=0.9, head_d=None, hole_d=None):
    """VDI 2230 assembly preload FM (N) at `util` of yield, and the tightening torque MA (N*m)."""
    r = M[size]
    rp = materials.BOLT[grade][0]
    d0 = (r["d2"] + r["d3"]) / 2
    a0 = math.pi * d0 * d0 / 4
    k = 1.5 * r["d2"] / d0 * (r["P"] / (math.pi * r["d2"]) + 1.155 * mu_thread)
    fm = a0 * util * rp / math.sqrt(1 + 3 * k * k)
    dkm = ((head_d or r["dk"]) + (hole_d or r["medium"])) / 2
    ma = fm * (0.16 * r["P"] + 0.58 * r["d2"] * mu_thread + dkm / 2 * mu_head) / 1000
    return dict(FM=fm, MA=ma, A0=a0, grade=grade)


def preload_at_torque(size, torque_nm, mu_thread=0.12, mu_head=0.12, head_d=None, hole_d=None):
    """Preload (N) produced by a given tightening torque (N*m)."""
    r = M[size]
    dkm = ((head_d or r["dk"]) + (hole_d or r["medium"])) / 2
    return torque_nm * 1000 / (0.16 * r["P"] + 0.58 * r["d2"] * mu_thread + dkm / 2 * mu_head)


def joint(n, size, fm, r_bolt, r_in, r_out, mu=0.15, torque_load_nm=0.0, tilt_load_nm=0.0, shear_n=0.0):
    """Annular bolted flange: slip torque, separation moment, safety factors."""
    fk = n * fm
    t_slip = fk * mu * r_bolt / 1000
    area = math.pi * (r_out ** 2 - r_in ** 2)
    w = math.pi * (r_out ** 4 - r_in ** 4) / (4 * r_out)
    m_sep = fk * w / area / 1000
    # friction left for torque after a direct shear load
    t_avail = max(0.0, fk * mu - shear_n) * r_bolt / 1000
    return dict(clamp=fk, slip_torque=t_slip, sep_moment=m_sep,
                sf_slip=(t_avail / torque_load_nm) if torque_load_nm else None,
                sf_sep=(m_sep / tilt_load_nm) if tilt_load_nm else None)


def strip(size, engage, tau, nut_tau=None):
    """Thread-strip force (N) of the internal thread: 0.75 pi d le tau (tau = 0.6 Rm of the weaker)."""
    return 0.75 * math.pi * M[size]["d"] * engage * tau


def strip_for_material(size, engage, material):
    return strip(size, engage, materials.get(material)["tau"])


def engagement_needed(size, fm, material, sf=1.5):
    """Thread length (mm) so the internal thread strips at sf x preload."""
    return sf * fm / (0.75 * math.pi * M[size]["d"] * materials.get(material)["tau"])


def bolt_shear_capacity(size, grade="12.9", planes=1, on_thread=True):
    """Shear capacity (N) at 0.6 Rm on the minor (thread) or shank area."""
    r = M[size]
    a = math.pi * (r["d3"] if on_thread else r["d"]) ** 2 / 4
    return planes * a * 0.6 * materials.BOLT[grade][1]


def dowels(torque_nm, r, n, d, engage, wall_material="6082-T6", pin_material="100Cr6"):
    """n dowels on radius r carrying torque: force each, shear stress, bearing on the wall."""
    f = torque_nm * 1000 / r / n
    tau = f / (math.pi * d * d / 4)
    p = f / (d * engage)
    return dict(F=f, tau=tau, bearing=p,
                sf_shear=materials.get(pin_material)["tau"] / tau,
                sf_bearing=materials.get(wall_material)["Rp"] / p)


def screws_for_torque(torque_nm, size, r_bolt, mu=0.15, sf=1.5, grade="12.9", torque_cap=None):
    """How many screws on radius r_bolt hold torque by friction with safety sf."""
    fm = preload(size, grade)["FM"] if torque_cap is None else preload_at_torque(size, torque_cap)
    per = fm * mu * r_bolt / 1000
    return math.ceil(sf * torque_nm / per), per


def length_for(grip, size, engage_factor=1.5, through_nut=False):
    """Next standard screw length for a grip plus thread engagement (factor x d) or a nut."""
    need = grip + (0.8 * M[size]["d"] + 2 * M[size]["P"] if through_nut else engage_factor * M[size]["d"])
    for L in STD_LENGTHS:
        if L >= need:
            return L
    return None
