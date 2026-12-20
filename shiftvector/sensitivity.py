"""Parametric sensitivity study for ShiftVector MM-TVC and Kevlar origami plenum."""

from dataclasses import replace
import numpy as np

from .config import CubeSatConfig
from .mm_tvc import MMTVCSimulator
from .sublimation import SolarSublimationSimulator


def run_mm_tvc_sweep(base_cfg: CubeSatConfig | None = None) -> list[dict]:
    """Sweep moving mass and rail offset to quantify 90-degree slew sensitivity."""
    cfg0 = base_cfg or CubeSatConfig()
    cases = [
        (1.0, 0.10),
        (1.5, 0.10),
        (2.0, 0.05),
        (2.0, 0.10),
        (2.5, 0.10),
        (3.0, 0.10),
        (2.0, 0.15),
    ]
    rows = []
    for mass_kg, rail_m in cases:
        cfg = replace(cfg0, moving_mass_kg=mass_kg, max_rail_offset_m=rail_m)
        res = MMTVCSimulator(cfg).simulate_slew(target_angle_deg=90.0)
        rows.append(
            {
                "moving_mass_kg": mass_kg,
                "rail_offset_cm": round(rail_m * 100.0, 1),
                "com_offset_cm": round(cfg.max_com_offset_m * 100.0, 2),
                "torque_n_m": round(cfg.max_com_offset_m * cfg.nominal_thrust_n, 4),
                "slew_time_s": round(res.slew_duration_s, 3),
                "final_angle_deg": round(res.final_angle_deg, 2),
                "propellant_g": round(res.propellant_used_g, 3),
            }
        )
    return rows


def run_plenum_sweep(base_cfg: CubeSatConfig | None = None) -> list[dict]:
    """Sweep Kevlar origami expansion ratio from 5x to 25x."""
    cfg0 = base_cfg or CubeSatConfig()
    rows = []
    for ratio in (5, 10, 20, 25):
        v_dep = cfg0.plenum_folded_volume_m3 * ratio
        cfg = replace(cfg0, plenum_deployed_volume_m3=v_dep)
        res = SolarSublimationSimulator(cfg).simulate_cycle(charge_duration_s=900.0, burst_duration_s=16.0)
        rows.append(
            {
                "expansion_ratio": ratio,
                "deployed_volume_l": round(res.deployed_volume_l, 2),
                "peak_temp_k": round(res.peak_temperature_k, 2),
                "peak_pressure_kpa": round(res.peak_pressure_kpa, 2),
                "total_impulse_n_s": round(res.total_impulse_n_s, 2),
            }
        )
    return rows


def run_propellant_comparison(base_cfg: CubeSatConfig | None = None) -> list[dict]:
    """Compare Water (H2O), Ammonium Carbamate, Camphor, and Iodine (I2)."""
    cfg0 = base_cfg or CubeSatConfig()
    specs = [
        ("Water (H2O)", 0.018015, 2_260_000.0, 900.0, 373.15, 101_325.0),
        ("Ammonium Carbamate", 0.02602, 2_040_000.0, 780.0, 333.15, 101_325.0),
        ("Camphor (C10H16O)", 0.15223, 341_000.0, 420.0, 482.0, 101_325.0),
        ("Iodine (I2)", 0.25381, 245_900.0, 310.0, 386.75, 12_100.0),
    ]
    rows = []
    for name, mm, dh, ve, tref, pref in specs:
        cfg = replace(
            cfg0,
            propellant_name=name,
            propellant_molar_mass_kg_mol=mm,
            propellant_sublimation_enthalpy_j_kg=dh,
            exhaust_velocity_m_s=ve,
            vapor_ref_temp_k=tref,
            vapor_ref_pressure_pa=pref,
        )
        res = SolarSublimationSimulator(cfg).simulate_cycle(charge_duration_s=900.0, burst_duration_s=16.0)
        rows.append(
            {
                "propellant": name,
                "molar_mass_g_mol": round(mm * 1000.0, 2),
                "exhaust_velocity_m_s": ve,
                "peak_temp_k": round(res.peak_temperature_k, 2),
                "peak_pressure_kpa": round(res.peak_pressure_kpa, 2),
                "total_impulse_n_s": round(res.total_impulse_n_s, 2),
            }
        )
    return rows


def get_slew_curve(base_cfg: CubeSatConfig | None = None) -> tuple[np.ndarray, np.ndarray]:
    """Return (moving_mass_kg, slew_time_s) arrays for plotting."""
    cfg0 = base_cfg or CubeSatConfig()
    masses = np.linspace(1.0, 3.5, 11)
    times = []
    for m in masses:
        cfg = replace(cfg0, moving_mass_kg=float(m))
        res = MMTVCSimulator(cfg).simulate_slew(target_angle_deg=90.0)
        times.append(res.slew_duration_s)
    return masses, np.array(times)
