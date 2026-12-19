"""Pins, shafts and beams. Units: N, mm, N*mm, MPa.

Pin cases (`pin`):
  cantilever  load F at arm a from the clamped root        M = F a
  simple      load F at mid-span of length L, both ends free-supported  M = F L / 4
  fixed       both ends clamped, load at mid-span          M = F L / 8
  double_shear clevis: shear only, two planes
"""

import math


def I_round(d, di=0.0):
    return math.pi * (d ** 4 - di ** 4) / 64


def W_round(d, di=0.0):
    """Section modulus in bending (mm3)."""
    return math.pi * (d ** 4 - di ** 4) / (32 * d)


def Wp_round(d, di=0.0):
    """Polar section modulus in torsion (mm3)."""
    return math.pi * (d ** 4 - di ** 4) / (16 * d)


def bending(M, d, di=0.0):
    return M / W_round(d, di)


def torsion(T_nmm, d, di=0.0):
    return T_nmm / Wp_round(d, di)


def shear(F, d, planes=1):
    """Mean shear stress over round section(s); peak is 4/3 of this."""
    return F / (planes * math.pi * d * d / 4)


def pin(F, d, case="cantilever", a=None, L=None, di=0.0, E=210000.0):
    """Stress and deflection of a pin. Returns dict sigma, tau, deflection (mm), M."""
    if case == "cantilever":
        M = F * a
        defl = F * a ** 3 / (3 * E * I_round(d, di))
        planes = 1
    elif case == "simple":
        M = F * L / 4
        defl = F * L ** 3 / (48 * E * I_round(d, di))
        planes = 2
    elif case == "fixed":
        M = F * L / 8
        defl = F * L ** 3 / (192 * E * I_round(d, di))
        planes = 2
    elif case == "double_shear":
        M, defl, planes = 0.0, 0.0, 2
    else:
        raise ValueError(case)
    return dict(M=M, sigma=bending(M, d, di) if M else 0.0, tau=shear(F, d, planes), deflection=defl)


def pin_force_for(sigma_allow, d, case="cantilever", a=None, L=None):
    """Largest force on the pin at the bending allowable."""
    unit = pin(1.0, d, case, a, L)["sigma"]
    return sigma_allow / unit


def shaft(T_nmm, M_nmm, d, di=0.0):
    """Combined von Mises stress of a shaft under torque and bending."""
    s, t = bending(M_nmm, d, di), torsion(T_nmm, d, di)
    return dict(sigma=s, tau=t, von_mises=math.sqrt(s * s + 3 * t * t))


def tube_torsion_twist(T_nmm, do, di, L, G=26000.0):
    """Twist angle (rad) of a tube; G default aluminium (steel 81000)."""
    J = math.pi * (do ** 4 - di ** 4) / 32
    return T_nmm * L / (G * J)


def key_shear(T_nmm, d_shaft, b, l, h):
    """Parallel key: shear on b*l and side pressure on the shaft groove (h/2)."""
    F = 2 * T_nmm / d_shaft
    return dict(F=F, tau=F / (b * l), p_side=F / (l * h / 2))


def flat_drive(T_nmm, d, flat_depth, length):
    """D-flat on a round shaft: contact pressure on the flat (rough, uniform)."""
    w = 2 * math.sqrt(max(0.0, (d / 2) ** 2 - (d / 2 - flat_depth) ** 2))
    F = T_nmm / (w / 2)
    return dict(F=F, p=F / (flat_depth * length), flat_width=w)


def ring_hoop(p, r_in, t):
    """Thin ring hoop stress under internal pressure p (MPa)."""
    return p * r_in / t
