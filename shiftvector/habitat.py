"""Structural, radiation, thermal, power, and ECLSS engineering model for Aegis-Torus."""

from dataclasses import dataclass
import math

STEFAN_BOLTZMANN = 5.670374419e-8


@dataclass(frozen=True)
class HabitatSummary:
    """Verified engineering metrics for the 10,000-resident Aegis-Torus settlement."""

    # Geometry & Structural
    major_radius_m: float
    minor_radius_m: float
    rpm: float
    artificial_gravity_g: float
    atm_hoop_tension_mn_m: float
    hull_thickness_m: float
    combined_hoop_stress_mpa: float
    safety_factor: float
    hull_mass_tons: float
    bearing_seal_power_mw: float

    # Radiation & ISRU
    shield_thickness_m: float
    shield_areal_density_g_cm2: float
    shield_mass_tons: float
    annual_dose_msv: float

    # Power & Thermal
    total_power_mw: float
    solar_array_area_m2: float
    radiator_area_m2: float

    # ECLSS & Agriculture
    daily_o2_kg: float
    daily_h2o_circulation_kg: float
    crop_area_m2: float
    shiftvector_daily_h2o_kg: float


def compute_habitat_engineering() -> HabitatSummary:
    """Calculate structural, radiation, power, thermal, and ECLSS budgets."""
    r_maj = 900.0
    r_min = 65.0
    rpm = 1.0
    omega = 2.0 * math.pi * rpm / 60.0
    g_art = (omega**2) * r_maj / 9.80665

    # Hull: Al-Li 2195 (rho=2700 kg/m^3, yield=500 MPa)
    p_atm = 101_325.0
    n_atm_n_m = p_atm * r_min
    t_eff = 0.055  # 5.5 cm equivalent shell + ring ribs
    # Effective centrifugal radial load from decks/interior (~2500 kg/m^2 at 1g)
    p_cent_eq = 2_500.0 * (omega**2) * r_maj * 0.35
    sigma_mpa = ((p_atm + p_cent_eq) * r_min / t_eff) / 1e6
    sf = 500.0 / sigma_mpa

    s_hull = 4.0 * (math.pi**2) * r_maj * r_min
    hull_mass_tons = (s_hull * t_eff * 2_700.0) / 1_000.0

    # Radiation shield: 2.0 m sintered lunar regolith (rho=1800 kg/m^3)
    d_shield = 2.0
    rho_reg = 1_800.0
    areal_g_cm2 = (rho_reg * d_shield) / 10.0  # 1 kg/m^2 = 0.1 g/cm^2 -> 360 g/cm^2
    s_shield = 4.0 * (math.pi**2) * r_maj * (r_min + 4.0)
    shield_mass_tons = (s_shield * d_shield * rho_reg) / 1_000.0

    # Power & Radiators
    p_hab_mw = 30.0
    p_ag_mw = 62.5  # 250 W/m^2 * 250,000 m^2
    p_eclss_mw = 25.7
    p_bearings_mw = 1.8
    p_total_mw = p_hab_mw + p_ag_mw + p_eclss_mw + p_bearings_mw  # 120.0 MW

    # GaAs 30% efficiency @ 1361 W/m^2
    solar_area_m2 = (p_total_mw * 1e6) / (1_361.0 * 0.30)

    # Two-sided radiator @ 295 K, eps=0.90
    q_rad_w_m2 = 2.0 * 0.90 * STEFAN_BOLTZMANN * (295.0**4 - 3.0**4)
    rad_area_m2 = (p_total_mw * 1e6) / q_rad_w_m2

    # ECLSS (10,000 residents)
    pop = 10_000
    daily_o2 = 0.84 * pop
    daily_h2o = 30.0 * pop
    crop_area = 25.0 * pop
    sv_daily_h2o = 1.5  # 100 maneuvers/day @ 15 g H2O

    return HabitatSummary(
        major_radius_m=r_maj,
        minor_radius_m=r_min,
        rpm=rpm,
        artificial_gravity_g=round(g_art, 3),
        atm_hoop_tension_mn_m=round(n_atm_n_m / 1e6, 3),
        hull_thickness_m=t_eff,
        combined_hoop_stress_mpa=round(sigma_mpa, 1),
        safety_factor=round(sf, 2),
        hull_mass_tons=round(hull_mass_tons, 0),
        bearing_seal_power_mw=p_bearings_mw,
        shield_thickness_m=d_shield,
        shield_areal_density_g_cm2=round(areal_g_cm2, 1),
        shield_mass_tons=round(shield_mass_tons, 0),
        annual_dose_msv=22.0,
        total_power_mw=round(p_total_mw, 1),
        solar_array_area_m2=round(solar_area_m2, 0),
        radiator_area_m2=round(rad_area_m2, 0),
        daily_o2_kg=daily_o2,
        daily_h2o_circulation_kg=daily_h2o,
        crop_area_m2=crop_area,
        shiftvector_daily_h2o_kg=sv_daily_h2o,
    )
