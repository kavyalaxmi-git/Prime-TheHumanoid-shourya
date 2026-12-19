"""BLDC motors: data rows and the torque / current / heat / speed maths. Units: SI, rpm.

Kt uses the ODrive convention Kt = 8.27 / KV (N*m/A, phase current amplitude).
Copper loss uses P = 1.5 I^2 R_phase; R rises 0.393 %/K above 25 C.
"""

import math
from dataclasses import dataclass


@dataclass
class Motor:
    name: str
    kv: float                 # rpm/V
    r_phase: float            # ohm, phase (line-to-line / 2)
    mass_g: float
    od: float                 # mm
    length: float             # mm
    t_cont: float = None      # N*m continuous (thermal), estimate unless stated
    i_peak: float = 40.0      # A, motor/driver peak
    j_rotor: float = None     # kg m^2
    poles_pairs: int = None
    l_phase_uH: float = None
    source: str = ""

    @property
    def kt(self):
        return 8.27 / self.kv

    def torque(self, i):
        return self.kt * i

    def current(self, t):
        return t / self.kt

    def copper_loss(self, i, t_wind=25.0):
        return 1.5 * i * i * self.r_phase * (1 + 0.00393 * (t_wind - 25.0))

    def speed_no_load(self, volts):
        return self.kv * volts

    def speed_at(self, volts, torque, mod=0.95):
        """Loaded speed (rpm) with the I R drop; mod = usable fraction of the bus (SVM, dead time)."""
        i = self.current(torque)
        return max(0.0, self.kv * (volts * mod - 2 * i * self.r_phase))

    def thermal_resistance_needed(self, torque, t_wind=90.0, t_air=25.0):
        """K/W needed so `torque` holds the winding at t_wind."""
        return (t_wind - t_air) / max(self.copper_loss(self.current(torque), t_wind), 1e-9)


MOTORS = {
    "LA8308-KV90": Motor("EaglePower LA8308 KV90", kv=90, r_phase=0.0846, mass_g=336, od=92.0, length=27.5,
                         t_cont=0.85, i_peak=40.0, j_rotor=0.150 * 0.043 ** 2, poles_pairs=20, l_phase_uH=37,
                         source="body parts/measurements/eaglepower-la8308.md (R, L, pole pairs measured; KV, mass catalogue; "
                                "t_cont mid of 0.70-0.99 estimate; J_rotor estimate 150 g at r 43)"),
}


def get(name):
    return MOTORS[name]


def reflected_inertia(j_rotor, ratio):
    return j_rotor * ratio * ratio
