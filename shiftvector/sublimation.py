"""Solar-thermal H2O / ammonium carbamate vaporization and origami plenum pressurization model."""

from dataclasses import dataclass
import numpy as np

from .config import CubeSatConfig

GAS_CONSTANT_J_MOL_K = 8.314462618
STEFAN_BOLTZMANN_W_M2_K4 = 5.670374419e-8


@dataclass
class SublimationResult:
    """Time-series output of the electrochromic solar accumulator and Kevlar origami plenum."""

    time_s: np.ndarray
    window_open: np.ndarray
    valve_open: np.ndarray
    temperature_k: np.ndarray
    plenum_volume_l: np.ndarray
    plenum_pressure_kpa: np.ndarray
    propellant_mass_g: np.ndarray
    thrust_n: np.ndarray
    peak_temperature_k: float
    peak_pressure_kpa: float
    deployed_volume_l: float
    total_impulse_n_s: float
    propellant_consumed_g: float


class SolarSublimationSimulator:
    """Models electrochromic solar heating, solid/ice vaporization, and burst release."""

    def __init__(self, config: CubeSatConfig | None = None) -> None:
        self.cfg = config or CubeSatConfig()

    def simulate_cycle(
        self,
        charge_duration_s: float = 900.0,
        burst_duration_s: float = 16.0,
        dt_s: float = 0.5,
    ) -> SublimationResult:
        """Simulate solar charging into the origami plenum followed by a burst burn.

        During charging, the electrochromic window is switched clear (high transmittance)
        and the micro-valve is closed, accumulating H2O / ammonium carbamate vapor in the
        deployed origami plenum. During the burst phase, the window switches opaque
        and the valve opens to deliver thrust.
        """
        total_time = charge_duration_s + burst_duration_s
        n_steps = int(round(total_time / dt_s)) + 1
        time_s = np.linspace(0.0, total_time, n_steps)

        window_open = np.zeros(n_steps, dtype=bool)
        valve_open = np.zeros(n_steps, dtype=bool)
        temp_k = np.zeros(n_steps)
        volume_m3 = np.zeros(n_steps)
        pressure_kpa = np.zeros(n_steps)
        mass_kg = np.zeros(n_steps)
        thrust_n = np.zeros(n_steps)

        m_gas = 0.0
        t_curr = self.cfg.initial_temp_k
        total_impulse = 0.0
        r_specific = GAS_CONSTANT_J_MOL_K / self.cfg.propellant_molar_mass_kg_mol
        v_folded = self.cfg.plenum_folded_volume_m3
        v_max = self.cfg.plenum_deployed_volume_m3
        p_deploy_full_pa = 25_000.0
        t_ref_k = self.cfg.vapor_ref_temp_k
        p_ref_pa = self.cfg.vapor_ref_pressure_pa

        for i, t in enumerate(time_s):
            is_charging = t < charge_duration_s
            window_open[i] = is_charging
            valve_open[i] = not is_charging

            trans = (
                self.cfg.window_transmittance_clear
                if is_charging
                else self.cfg.window_transmittance_opaque
            )
            p_abs = (
                self.cfg.solar_irradiance_w_m2
                * self.cfg.window_area_m2
                * trans
                * self.cfg.absorptivity
                * self.cfg.thermal_efficiency
            )
            p_rad = (
                self.cfg.chamber_emissivity
                * STEFAN_BOLTZMANN_W_M2_K4
                * self.cfg.window_area_m2
                * (t_curr**4 - self.cfg.deep_space_temp_k**4)
            )

            # Clausius-Clapeyron saturation vapor pressure limit
            p_sat_pa = p_ref_pa * np.exp(
                -(self.cfg.propellant_sublimation_enthalpy_j_kg / r_specific)
                * (1.0 / t_curr - 1.0 / t_ref_k)
            )

            n_rt = m_gas * r_specific * t_curr
            p_est = n_rt / v_max
            deploy_frac = min(1.0, p_est / p_deploy_full_pa) if n_rt > 0.0 else 0.0
            v_curr = v_folded + deploy_frac * (v_max - v_folded)
            p_pa = n_rt / v_curr

            # Net heat drives temperature first; excess above 310 K vaporizes up to P_sat(T)
            if p_abs > p_rad and p_pa < p_sat_pa and t_curr > 310.0:
                dm_sub_dt = 0.65 * (p_abs - p_rad) / self.cfg.propellant_sublimation_enthalpy_j_kg
                q_sensible = 0.35 * (p_abs - p_rad)
            else:
                dm_sub_dt = 0.0
                q_sensible = p_abs - p_rad

            if not is_charging and p_pa > 0.0:
                gamma_factor = self.cfg.gamma_flow_factor
                dm_out_dt = (
                    self.cfg.nozzle_discharge_coeff
                    * self.cfg.nozzle_throat_area_m2
                    * p_pa
                    * gamma_factor
                    / np.sqrt(r_specific * t_curr)
                )
                dm_out_dt = min(dm_out_dt, m_gas / dt_s)
                f_n = dm_out_dt * self.cfg.exhaust_velocity_m_s
            else:
                dm_out_dt = 0.0
                f_n = 0.0

            temp_k[i] = t_curr
            volume_m3[i] = v_curr
            pressure_kpa[i] = p_pa / 1000.0
            mass_kg[i] = m_gas
            thrust_n[i] = f_n

            if i < n_steps - 1:
                m_gas = max(0.0, m_gas + (dm_sub_dt - dm_out_dt) * dt_s)
                t_curr = max(
                    self.cfg.deep_space_temp_k,
                    t_curr + (q_sensible / self.cfg.chamber_heat_capacity_j_k) * dt_s,
                )
                total_impulse += f_n * dt_s

        propellant_consumed_g = (mass_kg[np.argmax(mass_kg)] - mass_kg[-1]) * 1000.0
        return SublimationResult(
            time_s=time_s,
            window_open=window_open,
            valve_open=valve_open,
            temperature_k=temp_k,
            plenum_volume_l=volume_m3 * 1000.0,
            plenum_pressure_kpa=pressure_kpa,
            propellant_mass_g=mass_kg * 1000.0,
            thrust_n=thrust_n,
            peak_temperature_k=float(np.max(temp_k)),
            peak_pressure_kpa=float(np.max(pressure_kpa)),
            deployed_volume_l=float(np.max(volume_m3) * 1000.0),
            total_impulse_n_s=float(total_impulse),
            propellant_consumed_g=float(propellant_consumed_g),
        )
