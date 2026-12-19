"""Actuator-level numbers: motor + reducer stages -> output torque, speed, current, heat, inertia.

    from cadkit import actuator, motor
    a = actuator.Actuator(motor.get("LA8308-KV90"), stages=[("cycloid 25:1", 25, 0.80)])
    print(actuator.spec_rows(a, volts=(24, 48)))

Joint demand (`joint_demand`) is a first estimate for a humanoid joint with no
robot data: gravity torque of the supported mass at a lever arm, times a dynamic
factor. Every factor there is an assumption and is printed as such.
"""

import math

G = 9.81


class Actuator:
    def __init__(self, mot, stages, name=""):
        """stages: [(label, ratio, efficiency)] from the motor outward."""
        self.m, self.stages, self.name = mot, stages, name

    @property
    def ratio(self):
        r = 1.0
        for _, i, _ in self.stages:
            r *= abs(i)
        return r

    @property
    def eta(self):
        e = 1.0
        for _, _, n in self.stages:
            e *= n
        return e

    def torque_out(self, i_phase):
        return self.m.torque(i_phase) * self.ratio * self.eta

    def current_for(self, t_out):
        return self.m.current(t_out / (self.ratio * self.eta))

    def speed_out(self, volts, t_out=0.0):
        """Output speed (rad/s) at a bus voltage and output torque."""
        rpm = self.m.speed_at(volts, t_out / (self.ratio * self.eta)) if t_out else self.m.speed_no_load(volts)
        return rpm / self.ratio * 2 * math.pi / 60

    def stage_torques(self, t_out):
        """Torque at each stage output (N*m), walking inward from the actuator output."""
        rows, t = [], t_out
        for label, i, n in reversed(self.stages):
            rows.append((label, t))
            t = t / (abs(i) * n)
        rows.append(("motor", t))
        return list(reversed(rows))

    def reflected_inertia(self):
        return (self.m.j_rotor or 0.0) * self.ratio ** 2

    def backdrive_estimate(self, cogging_nm=0.02, eta_back=None):
        """Output torque needed to backdrive (N*m): motor drag / reverse efficiency. Rough."""
        eb = eta_back if eta_back is not None else max(0.05, 2 - 1 / self.eta) if self.eta > 0.5 else 0.05
        return cogging_nm * self.ratio / eb


def spec_rows(a, volts=(24, 48), currents=None):
    """Rows (item, value, unit, note) for a spec table."""
    m = a.m
    rows = [("motor", m.name, "", m.source),
            ("ratio", a.ratio, ":1", " x ".join(f"{abs(i):g}" for _, i, _ in a.stages)),
            ("efficiency (assumed)", a.eta, "", " x ".join(f"{n:g}" for _, _, n in a.stages)),
            ("output N*m per phase A", a.torque_out(1.0), "N*m/A", f"Kt {m.kt:.4f}")]
    if m.t_cont:
        rows.append(("continuous torque (motor thermal)", m.t_cont * a.ratio * a.eta, "N*m", f"{m.t_cont} N*m at the motor"))
    for i in (currents or (20.0, m.i_peak)):
        rows.append((f"peak torque at {i:g} A", a.torque_out(i), "N*m", f"copper {m.copper_loss(i, 90):.0f} W at 90 C"))
    for v in volts:
        rows.append((f"no-load speed at {v} V", a.speed_out(v), "rad/s", f"{a.speed_out(v) * 60 / (2 * math.pi):.1f} rpm"))
    if m.j_rotor:
        rows.append(("reflected rotor inertia", a.reflected_inertia(), "kg m^2", "J_rotor x ratio^2"))
    return rows


# joint lever and dynamic factor assumptions for a biped (no robot data)
JOINT_DEFAULTS = {
    #           share of body mass carried, lever as fraction of leg length, dynamic factor
    "hip pitch":   (0.85, 0.35, 2.5),
    "hip roll":    (0.85, 0.20, 2.5),
    "hip yaw":     (0.85, 0.05, 1.5),
    "knee":        (0.70, 0.40, 3.0),
    "ankle pitch": (1.00, 0.12, 2.5),
    "shoulder":    (0.05, 0.60, 2.0),   # arm only: share of body mass is the arm + payload
    "elbow":       (0.03, 0.30, 2.0),
}


def joint_demand(joint, body_kg, leg_m=0.8, payload_kg=0.0, arm_m=0.6):
    """Peak and continuous torque estimate (N*m) for a joint. Returns dict with the assumptions."""
    share, lev, dyn = JOINT_DEFAULTS[joint]
    length = arm_m if joint in ("shoulder", "elbow") else leg_m
    mass = body_kg * share + payload_kg
    static = mass * G * lev * length
    return dict(joint=joint, mass_kg=mass, lever_m=lev * length, static=static, peak=static * dyn,
                continuous=static * 0.6, assumptions=f"share {share}, lever {lev} x {length} m, dynamic x{dyn}, "
                                                    f"continuous 0.6 x static")
