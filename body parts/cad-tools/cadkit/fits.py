"""ISO 286 fits, bearing ring tolerances, thermal fit change, tolerance stacks. Units: mm in, um out.

    fit(20, "H7", "g6")   -> clearance band in um (+ = clearance, - = interference)
"""

import math

_RANGES = [3, 6, 10, 18, 30, 50, 80, 120, 180, 250]   # upper bound of each size range
_IT = {
    5:  [4, 5, 6, 8, 9, 11, 13, 15, 18, 20],
    6:  [6, 8, 9, 11, 13, 16, 19, 22, 25, 29],
    7:  [10, 12, 15, 18, 21, 25, 30, 35, 40, 46],
    8:  [14, 18, 22, 27, 33, 39, 46, 54, 63, 72],
    9:  [25, 30, 36, 43, 52, 62, 74, 87, 100, 115],
    11: [60, 75, 90, 110, 130, 160, 190, 220, 250, 290],
}
# shaft fundamental deviation: es for f, g, h; ei for k, m, n, p, r
_SHAFT = {
    "f": [-6, -10, -13, -16, -20, -25, -30, -36, -43, -50],
    "g": [-2, -4, -5, -6, -7, -9, -10, -12, -14, -15],
    "h": [0] * 10,
    "k": [0, 1, 1, 1, 2, 2, 2, 3, 3, 4],
    "m": [2, 4, 6, 7, 8, 9, 11, 13, 15, 17],
    "n": [4, 8, 10, 12, 15, 17, 20, 23, 27, 31],
    "p": [6, 12, 15, 18, 22, 26, 32, 37, 43, 50],
    "r": [10, 15, 19, 23, 28, 34, 41, 51, 63, 77],
}
# hole fundamental deviation: EI for F, G, H; ES for K, M, N, P (grade 7 values; K6 row separate)
_HOLE = {
    "F": [6, 10, 13, 16, 20, 25, 30, 36, 43, 50],
    "G": [2, 4, 5, 6, 7, 9, 10, 12, 14, 15],
    "H": [0] * 10,
    "K7": [0, 3, 5, 6, 6, 7, 9, 10, 12, 13],
    "K6": [0, 2, 2, 2, 2, 3, 4, 4, 4, 5],
    "M7": [-2, 0, 0, 0, 0, 0, 0, 0, 0, 0],
    "N7": [-4, -4, -4, -5, -7, -8, -9, -10, -12, -14],
    "P7": [-6, -8, -9, -11, -14, -17, -21, -24, -28, -33],
}


def _i(d):
    for k, ub in enumerate(_RANGES):
        if d <= ub:
            return k
    raise ValueError("size above 250 mm")


def it(d, grade):
    return _IT[grade][_i(d)]


def _split(code):
    letters = code.rstrip("0123456789")
    return letters, int(code[len(letters):])


def shaft(d, code):
    """(ei, es) um of a shaft tolerance like 'g6'."""
    letter, g = _split(code)
    t = it(d, g)
    if letter == "js":
        return -t / 2, t / 2
    dev = _SHAFT[letter][_i(d)]
    return (dev - t, dev) if letter in "fgh" else (dev, dev + t)


def hole(d, code):
    """(EI, ES) um of a hole tolerance like 'H7'."""
    letter, g = _split(code)
    t = it(d, g)
    if letter == "JS":
        return -t / 2, t / 2
    if letter in ("F", "G", "H"):
        dev = _HOLE[letter][_i(d)]
        return dev, dev + t
    key = f"{letter}{g}" if f"{letter}{g}" in _HOLE else f"{letter}7"
    es = _HOLE[key][_i(d)]
    return es - t, es


def fit(d, hole_code, shaft_code):
    """(min, max) clearance in um; negative = interference."""
    EI, ES = hole(d, hole_code)
    ei, es = shaft(d, shaft_code)
    return EI - es, ES - ei


def bearing_bore(d):
    """Normal-class inner ring bore deviation (um): (low, 0)."""
    for ub, lo in ((10, -8), (18, -8), (30, -10), (50, -12), (80, -15), (120, -20), (180, -25), (250, -30)):
        if d <= ub:
            return lo, 0
    raise ValueError(d)


def bearing_od(D):
    """Normal-class outer ring OD deviation (um): (low, 0)."""
    for ub, lo in ((18, -8), (30, -9), (50, -11), (80, -13), (120, -15), (150, -18), (180, -25), (250, -30)):
        if D <= ub:
            return lo, 0
    raise ValueError(D)


def bearing_fit(d, seat_code, ring="inner"):
    """Clearance band (um) of a bearing ring on a shaft seat (inner) or in a housing seat (outer)."""
    if ring == "inner":
        lo, hi = bearing_bore(d)
        ei, es = shaft(d, seat_code)
        return lo - es, hi - ei
    lo, hi = bearing_od(d)
    EI, ES = hole(d, seat_code)
    return EI - hi, ES - lo


def thermal(d, alpha_hole, alpha_shaft, dT):
    """Change of clearance (um) when both parts move dT from assembly temperature."""
    return d * (alpha_hole - alpha_shaft) * dT / 1000


def press_pressure(interf_um, d, d_hub_out, d_shaft_in=0.0, E_hub=70000.0, E_shaft=210000.0, nu_hub=0.33, nu_shaft=0.3):
    """Lame contact pressure (MPa) of an interference fit."""
    dl = interf_um / 1000
    qa = d / d_hub_out
    qi = d_shaft_in / d
    a = (1 / E_hub) * ((1 + qa ** 2) / (1 - qa ** 2) + nu_hub)
    b = (1 / E_shaft) * ((1 + qi ** 2) / (1 - qi ** 2) - nu_shaft)
    return dl / (d * (a + b))


def press_torque(p, d, L, mu=0.12):
    """Torque (N*m) an interference fit holds."""
    return p * math.pi * d * L * mu * d / 2 / 1000


def stack(items):
    """Tolerance stack. items: [(nominal, +/-tol, sign)]. Returns nominal, worst-case, RSS."""
    nom = sum(n * s for n, t, s in items)
    wc = sum(abs(t) for n, t, s in items)
    rss = math.sqrt(sum(t * t for n, t, s in items))
    return dict(nominal=nom, wc=wc, rss=rss, min_wc=nom - wc, max_wc=nom + wc)
