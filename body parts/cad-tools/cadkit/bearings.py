"""Rolling bearings: catalogue rows, ISO 281 / ISO 76 estimates, life, equivalent loads, pairs.

Units: mm, N, rpm, h. Catalogue C/C0 values are the ones the project has already
cited (source column). Add rows as parts are chosen; never invent a rating: use
estimate_ball / estimate_needle and label the result as an estimate.
"""

import math

import numpy as np

# name: (d, D, B, C N, C0 N, kind, source)
CATALOGUE = {
    "61807-2RS1": (35, 47, 7, 4750, 3200, "ball", "SKF"),
    "61813-2RS1": (65, 85, 10, 11900, 9650, "ball", "SKF"),
    "61816": (80, 100, 10, 12700, 11200, "ball", "RS 2076987"),
    "688-2Z": (8, 16, 5, None, 590, "ball", "Schaeffler (open 688 is 4 wide)"),
    "CRBS808": (80, 96, 8, 6130, 9590, "crossed roller", "IKO"),
    "HK0810": (8, 12, 10, 3800, 3950, "needle", "Schaeffler drawn cup"),
}

# ISO 281 fc for single-row radial ball bearings vs gamma = Dw cos(a) / Dpw
_FC_BALL = [(0.01, 29.1), (0.02, 35.8), (0.03, 40.3), (0.04, 43.8), (0.05, 46.7), (0.06, 49.1), (0.07, 51.1),
            (0.08, 52.8), (0.09, 54.3), (0.10, 55.5), (0.12, 57.5), (0.14, 58.8), (0.16, 59.6), (0.18, 59.9),
            (0.20, 59.9), (0.22, 59.6), (0.24, 59.0), (0.26, 58.2), (0.28, 57.1), (0.30, 56.0)]
# ISO 76 f0 for radial ball bearings
_F0_BALL = [(0.0, 14.7), (0.02, 15.1), (0.04, 15.5), (0.06, 15.9), (0.08, 16.3), (0.10, 16.4), (0.12, 16.0),
            (0.14, 15.6), (0.16, 15.2), (0.18, 14.7), (0.20, 14.3), (0.22, 13.9), (0.24, 13.5), (0.26, 13.1),
            (0.28, 12.6), (0.30, 12.2)]
# ISO 281 fc for radial roller bearings
_FC_ROLLER = [(0.01, 52.1), (0.02, 60.8), (0.03, 66.5), (0.04, 70.7), (0.05, 74.1), (0.06, 76.9), (0.07, 79.2),
              (0.08, 81.2), (0.09, 82.8), (0.10, 84.2), (0.12, 86.4), (0.14, 87.7), (0.16, 88.5), (0.18, 88.8),
              (0.20, 88.7), (0.22, 88.2), (0.24, 87.5), (0.26, 86.4)]
# SKF deep-groove e / Y table: x = f0 Fa / C0
SKF_E_Y = [(0.172, 0.19, 2.30), (0.345, 0.22, 1.99), (0.689, 0.26, 1.71), (1.03, 0.28, 1.55),
           (1.38, 0.30, 1.45), (2.07, 0.34, 1.31), (3.45, 0.38, 1.15), (5.17, 0.42, 1.04), (6.89, 0.44, 1.00)]
STANDARD_BALLS = [1.0, 1.5, 1.588, 2.0, 2.381, 2.5, 3.0, 3.175, 3.5, 3.969, 4.0, 4.5, 4.762, 5.0, 5.5, 5.556,
                  6.0, 6.35, 7.0, 7.144, 7.938, 8.0, 9.525, 10.0, 11.112, 12.0, 12.7]


def _interp(tbl, x):
    xs, ys = zip(*tbl)
    return float(np.interp(x, xs, ys))


def lookup(name):
    """Catalogue row as a dict."""
    d, D, B, C, C0, kind, src = CATALOGUE[name]
    return dict(name=name, d=d, D=D, B=B, C=C, C0=C0, kind=kind, source=src)


def find(d=None, D=None, B=None, tol=0.05):
    """Catalogue rows matching any given size."""
    out = []
    for n in CATALOGUE:
        r = lookup(n)
        if all(v is None or abs(r[k] - v) <= tol for k, v in (("d", d), ("D", D), ("B", B))):
            out.append(r)
    return out


def estimate_ball(d, D, B=None, Dw=None, Z=None, fill=0.6, alpha_deg=0.0, rows=1):
    """ISO 281 / ISO 76 rating estimate for a ball bearing that is not in a catalogue.

    Dw default: 0.6 x half the section, rounded to a standard ball.
    Z default: fill x pi Dpw / Dw (Conrad deep groove about 0.6, thin section up to 0.75).
    """
    dpw = (d + D) / 2
    if Dw is None:
        guess = 0.6 * (D - d) / 2
        Dw = min(STANDARD_BALLS, key=lambda b: abs(b - guess))
    if Z is None:
        Z = int(fill * math.pi * dpw / Dw)
    ca = math.cos(math.radians(alpha_deg))
    g = Dw * ca / dpw
    fc = _interp(_FC_BALL, g)
    C = 1.3 * fc * (rows * ca) ** 0.7 * Z ** (2 / 3) * (Dw ** 1.8 if Dw <= 25.4 else 3.647 * Dw ** 1.4)
    f0 = _interp(_F0_BALL, g)
    C0 = f0 * rows * Z * Dw * Dw * ca
    return dict(C=C, C0=C0, Dw=Dw, Z=Z, Dpw=dpw, gamma=g, note="ISO 281/76 estimate")


def estimate_needle(Dpw, Dw, Lw, Z, chamfer=0.4, rows=1):
    """ISO 281 / ISO 76 estimate for a needle or roller set. Lwe = Lw - 2 chamfer."""
    lwe = Lw - 2 * chamfer
    g = Dw / Dpw
    fc = _interp(_FC_ROLLER, g)
    C = fc * (rows * lwe) ** (7 / 9) * Z ** (3 / 4) * Dw ** (29 / 27)
    C0 = 44 * (1 - g) * rows * Z * lwe * Dw
    return dict(C=C, C0=C0, Lwe=lwe, gamma=g, note="ISO 281/76 estimate")


def e_y(f0_fa_c0):
    xs = [p[0] for p in SKF_E_Y]
    return float(np.interp(f0_fa_c0, xs, [p[1] for p in SKF_E_Y])), float(np.interp(f0_fa_c0, xs, [p[2] for p in SKF_E_Y]))


def equivalent(fr, fa, C0, f0=14.0):
    """(P dynamic, P0 static) for a deep-groove ball bearing (SKF method)."""
    e, y = e_y(f0 * fa / C0)
    p = fr if fa / max(fr, 1e-9) <= e else 0.56 * fr + y * fa
    p0 = max(fr, 0.6 * fr + 0.5 * fa)
    return p, p0


def life(C, P, rpm=None, kind="ball", a1=1.0):
    """L10 in million revolutions, and hours when rpm is given."""
    p = 3.0 if kind == "ball" else 10 / 3
    l10 = a1 * (C / max(P, 1e-9)) ** p
    return dict(Mrev=l10, hours=(l10 * 1e6 / (rpm * 60)) if rpm else None)


def load_for_life(C, hours, rpm, kind="ball"):
    """Equivalent load (N) that gives the requested L10 hours."""
    p = 3.0 if kind == "ball" else 10 / 3
    return C / ((hours * rpm * 60 / 1e6) ** (1 / p))


def static_safety(C0, P0):
    return C0 / max(P0, 1e-9)


def pair_radial(M_nmm, Fr, span, overhang):
    """Radial loads on two bearings (rear, front) carrying moment M plus radial Fr applied
    `overhang` ahead of the front bearing; span between bearing centres."""
    f_front = (M_nmm + Fr * (span + overhang)) / span
    return f_front - Fr, f_front


def ball_deflection(fr, Z, Dw):
    """Radial elastic approach (mm) of one deep-groove bearing (Palmgren point contact)."""
    q_max = 5.0 * fr / Z
    return 4.36e-4 * q_max ** (2 / 3) / Dw ** (1 / 3)


def tilt(M_nmm, span, Z, Dw, play_mm=0.0):
    """Tilt (rad) of a two-bearing shaft under moment M: ball approach of both + seat play."""
    f = M_nmm / span
    return (2 * ball_deflection(f, Z, Dw) + play_mm) / span


def crossed_roller_moment(C0, Dpw, s0=1.5):
    """Allowed tilting moment (N*mm) of a crossed roller bearing, simple estimate M = C0 Dpw / (2 s0)."""
    return C0 * Dpw / (2 * s0)


def table_rows(names=None):
    """Catalogue as table rows for md_table."""
    names = names or list(CATALOGUE)
    return [[n, *CATALOGUE[n][:5], CATALOGUE[n][5], CATALOGUE[n][6]] for n in names]


TABLE_HEADERS = ["part", "d", "D", "B", "C N", "C0 N", "type", "source"]
