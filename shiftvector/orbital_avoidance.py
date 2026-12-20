"""Orbital phasing & debris collision avoidance simulation in 500 km LEO."""

from dataclasses import dataclass
import numpy as np

from .config import CubeSatConfig


@dataclass
class OrbitalAvoidanceResult:
    """Comparison between nominal collision trajectory and post-burn avoidance orbit."""

    orbits: np.ndarray
    time_hours: np.ndarray
    miss_distance_km: np.ndarray
    delta_v_m_s: float
    delta_a_km: float
    delta_period_s: float
    final_miss_distance_km: float
    rcs_mass_saved_kg: float
    rcs_mass_saved_pct: float


class OrbitalAvoidanceSimulator:
    """Propagates 2D Keplerian orbits with RK4 to quantify debris miss distance."""

    def __init__(self, config: CubeSatConfig | None = None) -> None:
        self.cfg = config or CubeSatConfig()

    def _kepler_accel(self, pos: np.ndarray) -> np.ndarray:
        r = np.linalg.norm(pos)
        return -self.cfg.earth_mu_m3_s2 * pos / (r**3)

    def _rk4_step(self, pos: np.ndarray, vel: np.ndarray, dt: float) -> tuple[np.ndarray, np.ndarray]:
        k1_r = vel
        k1_v = self._kepler_accel(pos)

        k2_r = vel + 0.5 * dt * k1_v
        k2_v = self._kepler_accel(pos + 0.5 * dt * k1_r)

        k3_r = vel + 0.5 * dt * k2_v
        k3_v = self._kepler_accel(pos + 0.5 * dt * k2_r)

        k4_r = vel + dt * k3_v
        k4_v = self._kepler_accel(pos + dt * k3_r)

        pos_next = pos + (dt / 6.0) * (k1_r + 2.0 * k2_r + 2.0 * k3_r + k4_r)
        vel_next = vel + (dt / 6.0) * (k1_v + 2.0 * k2_v + 2.0 * k3_v + k4_v)
        return pos_next, vel_next

    def simulate_avoidance(
        self,
        num_orbits: int | None = None,
        dt_s: float = 2.0,
    ) -> OrbitalAvoidanceResult:
        """Propagate reference debris orbit vs. CubeSat orbit after a prograde burn."""
        n_orbits = num_orbits if num_orbits is not None else self.cfg.avoidance_lead_orbits
        r0 = self.cfg.orbital_radius_m
        v0 = np.sqrt(self.cfg.earth_mu_m3_s2 / r0)
        t_orbit = 2.0 * np.pi * np.sqrt((r0**3) / self.cfg.earth_mu_m3_s2)

        delta_v = (
            self.cfg.nominal_thrust_n * self.cfg.phasing_burn_duration_s
        ) / self.cfg.total_mass_kg

        # Analytical semi-major axis & period shift for verification
        a_new = 1.0 / ((2.0 / r0) - ((v0 + delta_v) ** 2) / self.cfg.earth_mu_m3_s2)
        t_new = 2.0 * np.pi * np.sqrt((a_new**3) / self.cfg.earth_mu_m3_s2)
        delta_a_km = (a_new - r0) / 1000.0
        delta_period_s = t_new - t_orbit

        total_time = n_orbits * t_orbit
        n_steps = int(round(total_time / dt_s)) + 1
        time_s = np.linspace(0.0, total_time, n_steps)

        pos_ref = np.array([r0, 0.0], dtype=float)
        vel_ref = np.array([0.0, v0], dtype=float)

        pos_sat = np.array([r0, 0.0], dtype=float)
        vel_sat = np.array([0.0, v0 + delta_v], dtype=float)

        miss_km = np.zeros(n_steps)
        for i in range(n_steps):
            miss_km[i] = np.linalg.norm(pos_sat - pos_ref) / 1000.0
            if i < n_steps - 1:
                pos_ref, vel_ref = self._rk4_step(pos_ref, vel_ref, dt_s)
                pos_sat, vel_sat = self._rk4_step(pos_sat, vel_sat, dt_s)

        # Conservative mass savings vs. 8-12 RCS attitude thrusters + plumbing + gimbal
        rcs_mass_saved_kg = 1.5
        rcs_mass_saved_pct = (rcs_mass_saved_kg / self.cfg.total_mass_kg) * 100.0

        return OrbitalAvoidanceResult(
            orbits=time_s / t_orbit,
            time_hours=time_s / 3600.0,
            miss_distance_km=miss_km,
            delta_v_m_s=float(delta_v),
            delta_a_km=float(delta_a_km),
            delta_period_s=float(delta_period_s),
            final_miss_distance_km=float(miss_km[-1]),
            rcs_mass_saved_kg=rcs_mass_saved_kg,
            rcs_mass_saved_pct=rcs_mass_saved_pct,
        )
