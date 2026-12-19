"""Hertz contact. Units: N, mm, MPa.

Radii: positive = convex, negative = concave (a pin in a hole: R2 = -hole radius).
Materials may be given as names from materials.MAT or as (E, nu).
"""

import math

from . import materials


def _es(m1, m2, es):
    return es if es is not None else materials.estar(m1, m2)


def line(F, L, R1, R2=float("inf"), m1="100Cr6", m2="100Cr6", es=None):
    """Cylinder-on-cylinder (or flat) line contact. Returns dict p0 MPa, b half-width mm, tau_max MPa, depth mm."""
    E = _es(m1, m2, es)
    k = 1.0 / R1 + (0.0 if math.isinf(R2) else 1.0 / R2)
    if k <= 0:
        raise ValueError("conforming contact: hole smaller than pin or same radius")
    Req = 1.0 / k
    p0 = math.sqrt(F * E / (math.pi * L * Req))
    b = math.sqrt(4 * F * Req / (math.pi * L * E))
    return dict(p0=p0, b=b, tau_max=0.30 * p0, depth=0.78 * b, Req=Req)


def point(F, R1, R2=float("inf"), m1="100Cr6", m2="100Cr6", es=None):
    """Sphere-on-sphere (or flat) point contact. Returns p0 MPa, a radius mm, approach mm."""
    E = _es(m1, m2, es)
    k = 1.0 / R1 + (0.0 if math.isinf(R2) else 1.0 / R2)
    Req = 1.0 / k
    a = (3 * F * Req / (4 * E)) ** (1 / 3)
    p0 = 3 * F / (2 * math.pi * a * a)
    delta = a * a / Req
    return dict(p0=p0, a=a, approach=delta, tau_max=0.31 * p0, depth=0.48 * a, Req=Req)


def line_force_for(p_allow, L, R1, R2=float("inf"), m1="100Cr6", m2="100Cr6", es=None):
    """Largest force (N) that keeps a line contact at p_allow."""
    p1 = line(1.0, L, R1, R2, m1, m2, es)["p0"]
    return (p_allow / p1) ** 2


def projected(F, d, L):
    """Mean bearing (projected) pressure F/(d L), MPa: pins in printed or aluminium holes."""
    return F / (d * L)
