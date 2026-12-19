"""Material data used by every calculation. Units: g/cm3, MPa, um/(m K).

rho      density
E, nu    elastic modulus, Poisson ratio
alpha    thermal expansion
Rp, Rm   0.2 % proof (yield) and tensile strength, minimum values for bar stock
tau      shear allowable used for thread stripping (0.6 Rm)
bend_pk  bending stress allowed at a peak (proof) load
bend_rt  bending stress allowed at the rated (repeated) load
hz_pk    Hertz contact pressure allowed at a peak load
hz_rt    Hertz contact pressure allowed at the rated (repeated) load
color    display colour for STEP/3MF

Allowables are design values, not standards. Printed-plastic values are for
FDM parts at 100 % infill, loaded across layers, and are estimates.
"""

MAT = {
    # printed
    "PLA":      dict(rho=1.24, E=3500, nu=0.36, alpha=68, Rp=50, Rm=55, tau=25, bend_pk=40, bend_rt=15, hz_pk=60, hz_rt=25, color="#E8E8E8"),
    "PETG":     dict(rho=1.27, E=2100, nu=0.38, alpha=60, Rp=45, Rm=50, tau=22, bend_pk=35, bend_rt=12, hz_pk=50, hz_rt=20, color="#4A90D9"),
    "PA12":     dict(rho=1.01, E=1700, nu=0.40, alpha=90, Rp=45, Rm=48, tau=25, bend_pk=35, bend_rt=12, hz_pk=45, hz_rt=18, color="#555555"),
    "PA-CF":    dict(rho=1.15, E=6000, nu=0.38, alpha=40, Rp=80, Rm=90, tau=40, bend_pk=60, bend_rt=25, hz_pk=80, hz_rt=30, color="#333333"),
    "POM":      dict(rho=1.41, E=2800, nu=0.35, alpha=110, Rp=65, Rm=70, tau=40, bend_pk=50, bend_rt=20, hz_pk=80, hz_rt=35, color="#F5F5F0"),
    # aluminium
    "6061-T6":  dict(rho=2.70, E=68900, nu=0.33, alpha=23.6, Rp=240, Rm=260, tau=156, bend_pk=200, bend_rt=80, hz_pk=400, hz_rt=200, color="#B8BEC6"),
    "6082-T6":  dict(rho=2.70, E=70000, nu=0.33, alpha=23.4, Rp=260, Rm=310, tau=186, bend_pk=220, bend_rt=90, hz_pk=450, hz_rt=220, color="#B8BEC6"),
    "7075-T6":  dict(rho=2.81, E=71700, nu=0.33, alpha=23.6, Rp=500, Rm=560, tau=336, bend_pk=420, bend_rt=160, hz_pk=700, hz_rt=350, color="#A9B0B8"),
    # steel
    "S235":     dict(rho=7.85, E=210000, nu=0.30, alpha=11.5, Rp=235, Rm=360, tau=216, bend_pk=200, bend_rt=100, hz_pk=700, hz_rt=400, color="#7A7F85"),
    "C45":      dict(rho=7.85, E=210000, nu=0.30, alpha=11.5, Rp=430, Rm=650, tau=390, bend_pk=360, bend_rt=180, hz_pk=1000, hz_rt=550, color="#7A7F85"),
    "42CrMo4":  dict(rho=7.85, E=210000, nu=0.30, alpha=11.5, Rp=750, Rm=1000, tau=600, bend_pk=630, bend_rt=300, hz_pk=1400, hz_rt=800, color="#6E747A"),
    "20MnCr5":  dict(rho=7.85, E=210000, nu=0.30, alpha=11.5, Rp=685, Rm=980, tau=590, bend_pk=600, bend_rt=500, hz_pk=2500, hz_rt=1500, color="#6E747A"),   # case hardened: ISO 6336 sigHlim 1500, sigFlim 500
    "100Cr6":   dict(rho=7.81, E=210000, nu=0.30, alpha=11.5, Rp=1700, Rm=2000, tau=1200, bend_pk=1200, bend_rt=500, hz_pk=2500, hz_rt=1500, color="#5E646A"),  # 52100, 58-62 HRC: pins, rollers, discs
    "304":      dict(rho=8.00, E=193000, nu=0.29, alpha=17.3, Rp=215, Rm=505, tau=300, bend_pk=180, bend_rt=90, hz_pk=600, hz_rt=350, color="#9EA4AA"),
    "17-4PH":   dict(rho=7.80, E=197000, nu=0.27, alpha=10.8, Rp=1000, Rm=1100, tau=660, bend_pk=850, bend_rt=400, hz_pk=1500, hz_rt=900, color="#8E949A"),
    # other metals
    "Ti6Al4V":  dict(rho=4.43, E=114000, nu=0.34, alpha=8.6, Rp=880, Rm=950, tau=570, bend_pk=740, bend_rt=350, hz_pk=1300, hz_rt=700, color="#9A9890"),
    "CuSn12":   dict(rho=8.70, E=100000, nu=0.34, alpha=18.0, Rp=150, Rm=280, tau=170, bend_pk=130, bend_rt=60, hz_pk=500, hz_rt=250, color="#C08A3E"),
    "brass":    dict(rho=8.50, E=100000, nu=0.34, alpha=19.0, Rp=250, Rm=430, tau=260, bend_pk=210, bend_rt=100, hz_pk=500, hz_rt=250, color="#D4AF37"),
}
ALIASES = {"52100": "100Cr6", "GCr15": "100Cr6", "steel": "C45", "aluminium": "6082-T6", "Al": "6082-T6",
           "AL": "6082-T6", "SS": "304", "Ti": "Ti6Al4V", "bronze": "CuSn12", "nylon": "PA12"}

# bolt property classes: Rp0.2 min, Rm min (ISO 898-1)
BOLT = {"8.8": (640, 800), "10.9": (940, 1040), "12.9": (1100, 1220), "A2-70": (450, 700), "A4-80": (600, 800)}


def get(name):
    """Material dict by name or alias (KeyError lists the names)."""
    key = ALIASES.get(name, name)
    if key not in MAT:
        raise KeyError(f"unknown material {name!r}; known: {', '.join(MAT)}")
    return MAT[key]


def grams(volume_mm3, name):
    """Solid mass in grams of volume (mm3) of a material."""
    return volume_mm3 / 1000.0 * get(name)["rho"]


def estar(m1, m2):
    """Combined contact modulus E* (MPa) of two materials, by name or (E, nu)."""
    e1, n1 = (get(m1)["E"], get(m1)["nu"]) if isinstance(m1, str) else m1
    e2, n2 = (get(m2)["E"], get(m2)["nu"]) if isinstance(m2, str) else m2
    return 1.0 / ((1 - n1 ** 2) / e1 + (1 - n2 ** 2) / e2)
