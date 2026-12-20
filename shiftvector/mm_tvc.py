"""Moving-Mass Thrust Vector Control (MM-TVC) rotational dynamics and bang-bang controller."""

from dataclasses import dataclass
import numpy as np

from .config import CubeSatConfig


@dataclass
class MMTVCResult:
    """Time-series telemetry from a bang-bang MM-TVC slew maneuver."""

    time_s: np.ndarray
    angle_deg: np.ndarray
    angular_vel_deg_s: np.ndarray
    rail_pos_cm: np.ndarray
    com_offset_cm: np.ndarray
    torque_n_m: np.ndarray
    thrust_n: np.ndarray
    slew_duration_s: float
    final_angle_deg: float
    final_angular_vel_deg_s: float
    propellant_used_g: float


class MMTVCSimulator:
    """Simulates rigid-body CubeSat attitude slews using an internal sliding mass."""

    def __init__(self, config: CubeSatConfig | None = None) -> None:
        self.cfg = config or CubeSatConfig()

    def simulate_slew(
        self,
        target_angle_deg: float = 90.0,
        dt_s: float = 0.005,
        hold_after_s: float = 1.5,
    ) -> MMTVCResult:
        """Simulate a bang-bang MM-TVC rotation followed by COM re-centering.

        1. Slide moving mass to +x_eff -> positive torque (+tau)
        2. Flip mass to -x_eff -> counter-torque (-tau)
        3. When angular velocity returns to 0 at theta_target, re-center COM (r_com = 0)

        For sub-ramp small-angle slews where target_rad < (1/6) * alpha_max * t_ramp^2,
        the rail stroke is scaled to x_eff = x_rail * (theta_target / theta_ramp_full)^(1/3)
        so the triangular ramp executes cleanly in t_ramp_eff = 2 * x_eff / v_rail
        with zero overshoot and zero residual angular rate.
        """
        target_rad = abs(np.deg2rad(target_angle_deg))
        sign = 1.0 if target_angle_deg >= 0.0 else -1.0

        r_com_max = self.cfg.max_com_offset_m
        tau_max = r_com_max * self.cfg.nominal_thrust_n
        alpha_max = tau_max / self.cfg.moment_of_inertia_kg_m2

        t_ramp_full = (2.0 * self.cfg.max_rail_offset_m) / self.cfg.rail_speed_m_s
        theta_ramp_full = (1.0 / 6.0) * alpha_max * (t_ramp_full**2)

        if target_rad <= 0.0 or alpha_max <= 0.0:
            x_eff = 0.0
            t_ramp = 0.0
            t_switch = 0.0
            t_slew_end = 0.0
        elif target_rad >= theta_ramp_full:
            # Baseline full-stroke bang-bang switching law with finite rail traversal
            x_eff = self.cfg.max_rail_offset_m
            t_ramp = t_ramp_full
            theta_rem = target_rad - theta_ramp_full
            t_switch = 0.5 * (-t_ramp + np.sqrt(t_ramp**2 + 4.0 * theta_rem / alpha_max))
            t_slew_end = 2.0 * t_switch + t_ramp
        else:
            # Sub-ramp small-angle regime: scale stroke x_eff so triangular torque ramp
            # from +x_eff to -x_eff delivers exact target_rad with zero residual rate.
            scale = (target_rad / theta_ramp_full) ** (1.0 / 3.0)
            x_eff = self.cfg.max_rail_offset_m * scale
            t_ramp = (2.0 * x_eff) / self.cfg.rail_speed_m_s
            t_switch = 0.0
            t_slew_end = t_ramp

        total_time = t_slew_end + hold_after_s
        n_steps = max(2, int(round(total_time / dt_s)) + 1)
        time_s = np.linspace(0.0, total_time, n_steps)

        theta = np.zeros(n_steps)
        omega = np.zeros(n_steps)
        rail_pos = np.zeros(n_steps)
        com_offset = np.zeros(n_steps)
        torque = np.zeros(n_steps)
        thrust = np.zeros(n_steps)

        th = 0.0
        om = 0.0
        x_m = sign * x_eff  # Start pre-positioned at +x_eff limit

        for i, t in enumerate(time_s):
            if t < t_switch:
                x_cmd = sign * x_eff
                f_n = self.cfg.nominal_thrust_n
            elif t < t_slew_end:
                x_cmd = -sign * x_eff
                f_n = self.cfg.nominal_thrust_n
            else:
                x_cmd = 0.0
                f_n = 0.0

            # Finite lead-screw actuator speed
            max_dx = self.cfg.rail_speed_m_s * dt_s
            x_m += float(np.clip(x_cmd - x_m, -max_dx, max_dx))

            r_com = (self.cfg.moving_mass_kg / self.cfg.total_mass_kg) * x_m
            tau = r_com * f_n
            alpha = tau / self.cfg.moment_of_inertia_kg_m2

            theta[i] = th
            omega[i] = om
            rail_pos[i] = x_m * 100.0
            com_offset[i] = r_com * 100.0
            torque[i] = tau
            thrust[i] = f_n

            if i < n_steps - 1:
                # RK2 midpoint integration for rigid-body rotation
                om_mid = om + 0.5 * alpha * dt_s
                th = th + om_mid * dt_s
                om = om + alpha * dt_s
                if t >= t_slew_end:
                    om = 0.0

        impulse = self.cfg.nominal_thrust_n * t_slew_end
        prop_used_g = (impulse / self.cfg.exhaust_velocity_m_s) * 1000.0

        return MMTVCResult(
            time_s=time_s,
            angle_deg=np.rad2deg(theta),
            angular_vel_deg_s=np.rad2deg(omega),
            rail_pos_cm=rail_pos,
            com_offset_cm=com_offset,
            torque_n_m=torque,
            thrust_n=thrust,
            slew_duration_s=float(t_slew_end),
            final_angle_deg=float(np.rad2deg(theta[-1])),
            final_angular_vel_deg_s=float(np.rad2deg(omega[-1])),
            propellant_used_g=float(prop_used_g),
        )
