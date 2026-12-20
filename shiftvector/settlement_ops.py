"""Deep-space thermal eclipse transients, full ECLSS/waste closure, and orbital ISRU scaling."""

from dataclasses import dataclass
import math
import numpy as np

from .habitat import STEFAN_BOLTZMANN, HabitatSummary, compute_habitat_engineering


@dataclass(frozen=True)
class ThermalEclipseResult:
    """Thermal rejection curve, MLI leak budget, and 500 km LEO 35-min eclipse transient."""

    radiator_temps_k: np.ndarray
    radiator_areas_m2: np.ndarray
    nominal_radiator_temp_k: float
    nominal_radiator_area_m2: float
    mli_heat_leak_mw: float
    time_min: np.ndarray
    leo_radiator_temp_k: np.ndarray
    leo_habitat_temp_k: np.ndarray
    l5_habitat_temp_k: np.ndarray
    leo_max_temp_drop_k: float
    leo_radiator_max_drop_k: float
    leo_eclipse_duration_min: float
    eclipse_storage_nominal_mwh: float
    eclipse_storage_installed_mwh: float


@dataclass(frozen=True)
class CropAllocation:
    """Agricultural crop class stoichiometry for the 250,000 m^2 closed-loop farm."""

    crop_name: str
    area_m2: float
    edible_yield_kg_day: float
    inedible_biomass_kg_day: float
    calories_kcal_day: float
    o2_produced_kg_day: float
    co2_fixed_kg_day: float


@dataclass(frozen=True)
class ECLSSWasteClosureResult:
    """Full 10,000-resident metabolic, agricultural, water, and solid/human waste closure."""

    population: int
    total_crop_area_m2: float
    crops: list[CropAllocation]
    total_edible_yield_kg_day: float
    total_calories_kcal_day: float
    calories_per_person_day: float
    crop_o2_produced_kg_day: float
    human_o2_demand_kg_day: float
    crop_co2_fixed_kg_day: float
    human_co2_exhaled_kg_day: float
    daily_water_circulation_kg: float
    water_recovery_pct: float
    recovered_water_kg_day: float
    isru_water_makeup_kg_day: float
    shiftvector_fleet_h2o_kg_day: float
    shiftvector_water_share_pct: float
    reserve_water_30day_tons: float
    reserve_o2_30day_tons: float
    # Solid / human / agricultural waste closure
    human_fecal_dry_kg_day: float
    human_urine_solids_kg_day: float
    greywater_organics_kg_day: float
    inedible_crop_biomass_kg_day: float
    total_dry_waste_kg_day: float
    scwo_throughput_kg_day: float
    compost_pyrolysis_throughput_kg_day: float
    nitrogen_recovered_kg_day: float
    phosphorus_recovered_kg_day: float
    potassium_recovered_kg_day: float
    nutrient_closure_pct: float
    waste_heat_recovered_mw: float
    sabatier_water_recovered_kg_day: float


@dataclass(frozen=True)
class OrbitalLocationTrade:
    """Physical trade-off across LEO, GEO, and Earth-Moon L5."""

    location: str
    altitude_or_distance_km: float
    earth_delta_v_km_s: float
    annual_stationkeeping_dv_m_s: float
    eclipse_fraction_pct: float
    debris_flux_level: str
    lagrange_stability_margin: str


@dataclass(frozen=True)
class OrbitalISRUScalingResult:
    """Tsiolkovsky rocket-equation ISRU leverage, 14-yr cadence, and multi-torus L5 scaling."""

    earth_to_l5_dv_km_s: float
    lunar_escape_dv_km_s: float
    lunar_to_l5_capture_dv_km_s: float
    earth_lox_lh2_mass_ratio: float
    earth_methalox_mass_ratio: float
    lunar_capture_prop_fraction: float
    lunar_mass_driver_specific_energy_mj_kg: float
    earth_launch_mass_saved_pct: float
    isru_shield_regolith_tons: float
    isru_construction_years: float
    regolith_rate_tons_year: float
    regolith_rate_tons_day: float
    buckets_10kg_per_day: float
    bucket_launch_interval_s: float
    em_mass_parameter_mu: float
    routh_critical_mu: float
    l5_linearly_stable: bool
    orbital_trade: list[OrbitalLocationTrade]
    multi_settlement_scaling: list[dict[str, float | int]]


def compute_thermal_eclipse_study(hab: HabitatSummary | None = None) -> ThermalEclipseResult:
    """Simulate radiator sizing across [275, 325] K and 500 km LEO 35-min eclipse transient."""
    h = hab or compute_habitat_engineering()
    q_load_w = h.total_power_mw * 1e6  # 120.0 MW steady internal electrical dissipation

    # Radiator sizing curve across T_rad in [275, 325] K (two-sided, eps=0.90)
    temps_k = np.linspace(275.0, 325.0, 26)
    eps_rad = 0.90
    areas_m2 = q_load_w / (2.0 * eps_rad * STEFAN_BOLTZMANN * (temps_k**4 - 3.0**4))

    # MLI heat leak across 4.0 m hull-to-sleeve gap
    s_hull = 4.0 * (math.pi**2) * h.major_radius_m * h.minor_radius_m
    eps_mli_eff = 0.015  # multi-layer aluminized Kapton insulation
    t_hab_nom = 295.0
    t_shield_avg = 210.0  # inner face of shaded regolith sleeve in deep space
    q_mli_w = eps_mli_eff * STEFAN_BOLTZMANN * s_hull * (t_hab_nom**4 - t_shield_avg**4)
    q_mli_mw = q_mli_w / 1e6

    # Time-stepped 94.6-min 500 km LEO orbit: 59.6 min sunlit -> 35.0 min eclipse
    eclipse_min = 35.0
    orbit_min = 94.6
    dt_s = 15.0
    n_steps = int(round((orbit_min * 60.0) / dt_s)) + 1
    time_min = np.linspace(0.0, orbit_min, n_steps)

    # Thermal capacitances: radiator coolant loop + fast air/hull habitat thermal mass
    c_rad_j_k = 1.6e10  # 16 GJ/K fluid loop & radiator panels
    c_hab_j_k = 4.5e10  # 45 GJ/K atmospheric air + inner deck/shell coupling mass
    a_rad = h.radiator_area_m2
    ua_hx_w_k = 6.0e7  # 60 MW/K internal heat exchanger coupling (2 K approach ΔT at 120 MW)

    t_rad_leo = np.zeros(n_steps)
    t_hab_leo = np.zeros(n_steps)
    t_hab_l5 = np.full(n_steps, 297.0)

    t_r = 295.0
    t_h = 297.0
    sunlit_end_min = orbit_min - eclipse_min  # eclipse spans [59.6, 94.6] min

    for i, tm in enumerate(time_min):
        in_eclipse = tm >= sunlit_end_min
        t_rad_leo[i] = t_r
        t_hab_leo[i] = t_h

        # Environmental sink temperature (sunlit LEO albedo+IR ~ 248 K vs eclipse ~ 170 K effective)
        t_env = 170.0 if in_eclipse else 248.0
        # Active radiator bypass valve throttles coolant flow during eclipse to protect habitat
        bypass_factor = 0.85 if in_eclipse else 1.0
        q_hx = bypass_factor * ua_hx_w_k * (t_h - t_r)
        q_rad_out = 2.0 * eps_rad * STEFAN_BOLTZMANN * a_rad * (t_r**4 - t_env**4)
        # Sunlit solar absorption on edge-on radiator (~4% projected area * alpha=0.15)
        q_solar_rad = 0.0 if in_eclipse else (0.04 * 0.15 * 1_361.0 * a_rad)

        # In LEO eclipse, LEDs dim 50% (31 MW saved -> 89 MW internal load) while MLI leaks heat
        p_internal_w = 89.0e6 if in_eclipse else q_load_w
        q_leak_env = eps_mli_eff * STEFAN_BOLTZMANN * s_hull * (t_h**4 - (180.0 if in_eclipse else 235.0) ** 4)

        if i < n_steps - 1:
            t_r += ((q_hx + q_solar_rad - q_rad_out) / c_rad_j_k) * dt_s
            t_h += ((p_internal_w - q_hx - q_leak_env) / c_hab_j_k) * dt_s

    max_hab_drop_k = float(np.max(t_hab_leo) - np.min(t_hab_leo))
    max_rad_drop_k = float(np.max(t_rad_leo) - np.min(t_rad_leo))
    storage_nom_mwh = h.total_power_mw * (eclipse_min / 60.0)
    # 88% round-trip efficiency + 20% depth-of-discharge/contingency margin
    storage_installed_mwh = (storage_nom_mwh / 0.88) * 1.20

    return ThermalEclipseResult(
        radiator_temps_k=temps_k,
        radiator_areas_m2=areas_m2,
        nominal_radiator_temp_k=295.0,
        nominal_radiator_area_m2=round(float(h.radiator_area_m2), 0),
        mli_heat_leak_mw=round(q_mli_mw, 3),
        time_min=time_min,
        leo_radiator_temp_k=t_rad_leo,
        leo_habitat_temp_k=t_hab_leo,
        l5_habitat_temp_k=t_hab_l5,
        leo_max_temp_drop_k=round(max_hab_drop_k, 3),
        leo_radiator_max_drop_k=round(max_rad_drop_k, 2),
        leo_eclipse_duration_min=eclipse_min,
        eclipse_storage_nominal_mwh=round(storage_nom_mwh, 2),
        eclipse_storage_installed_mwh=round(storage_installed_mwh, 2),
    )


def compute_eclss_waste_closure(hab: HabitatSummary | None = None) -> ECLSSWasteClosureResult:
    """Compute 10,000-resident closed-loop agriculture, water, air, and solid waste closure."""
    h = hab or compute_habitat_engineering()
    pop = 10_000

    # 5-crop closed-loop hydroponic/aeroponic allocation totaling 250,000 m^2
    # (yields g_dry/m^2/day, harvest_index, kcal/kg_dry, O2_kg/kg_dry_biomass)
    crop_specs = [
        ("Dwarf Wheat", 100_000.0, 0.036, 0.44, 3_400.0, 1.07, 1.47),
        ("Soybean", 55_000.0, 0.024, 0.40, 4_160.0, 1.15, 1.58),
        ("Sweet Potato", 50_000.0, 0.045, 0.62, 3_550.0, 1.04, 1.43),
        ("Leafy Greens & Microalgae", 25_000.0, 0.040, 0.85, 2_900.0, 1.18, 1.62),
        ("Fruiting Vegetables & Legumes", 20_000.0, 0.028, 0.50, 3_150.0, 1.06, 1.46),
    ]

    crops: list[CropAllocation] = []
    tot_edible = 0.0
    tot_inedible = 0.0
    tot_kcal = 0.0
    tot_o2 = 0.0
    tot_co2 = 0.0

    for name, area, rate_kg_m2_d, hi, kcal_kg, o2_per_kg, co2_per_kg in crop_specs:
        edible = area * rate_kg_m2_d
        total_biomass = edible / hi
        inedible = total_biomass - edible
        kcal = edible * kcal_kg
        o2_prod = total_biomass * o2_per_kg
        co2_fix = total_biomass * co2_per_kg
        crops.append(
            CropAllocation(
                crop_name=name,
                area_m2=area,
                edible_yield_kg_day=round(edible, 1),
                inedible_biomass_kg_day=round(inedible, 1),
                calories_kcal_day=round(kcal, 0),
                o2_produced_kg_day=round(o2_prod, 1),
                co2_fixed_kg_day=round(co2_fix, 1),
            )
        )
        tot_edible += edible
        tot_inedible += inedible
        tot_kcal += kcal
        tot_o2 += o2_prod
        tot_co2 += co2_fix

    # Water loop (98.5% closed-loop recovery + 1.5% makeup capability)
    daily_h2o = h.daily_h2o_circulation_kg  # 300,000 kg/d
    recovery_pct = 98.5
    recovered_h2o = daily_h2o * (recovery_pct / 100.0)
    isru_makeup = daily_h2o - recovered_h2o  # 4,500 kg/d nominal reserve/makeup loop
    sv_h2o = h.shiftvector_daily_h2o_kg  # 1.5 kg/d
    sv_share_pct = (sv_h2o / daily_h2o) * 100.0

    # Solid, human, and agricultural waste streams (dry mass kg/day)
    fecal_dry = 0.12 * pop  # 1,200 kg/d
    urine_solids = 0.06 * pop  # 600 kg/d
    greywater_organics = 0.15 * pop  # 1,500 kg/d
    total_dry_waste = fecal_dry + urine_solids + greywater_organics + tot_inedible

    # SCWO processes human/greywater/slurry streams; composting + pyrolysis handles crop stover
    scwo_kg_d = fecal_dry + urine_solids + greywater_organics
    compost_pyro_kg_d = tot_inedible

    # Mineral N, P, K mass balance (typical dry-mass fractions recovered at >97% via SCWO + ash leach)
    n_in = 0.055 * fecal_dry + 0.18 * urine_solids + 0.022 * tot_inedible
    p_in = 0.015 * fecal_dry + 0.025 * urine_solids + 0.004 * tot_inedible
    k_in = 0.012 * fecal_dry + 0.045 * urine_solids + 0.018 * tot_inedible

    closure_eff = 0.976  # 97.6% closed-loop mineral nutrient recovery
    n_rec = n_in * closure_eff
    p_rec = p_in * closure_eff
    k_rec = k_in * closure_eff

    # Thermal recovery from exothermic SCWO + pyrolysis (~14 MJ/kg oxidized organic dry mass -> MW)
    waste_heat_mw = ((total_dry_waste * 0.85 * 14.0e6) / 86_400.0) / 1e6
    # Sabatier CO2 reduction polishing (excess CO2 beyond photosynthesis -> H2O recovery)
    sabatier_h2o = max(0.0, (tot_co2 - 1.0 * pop) * 0.41) + 450.0  # kg/d recovered water

    return ECLSSWasteClosureResult(
        population=pop,
        total_crop_area_m2=h.crop_area_m2,
        crops=crops,
        total_edible_yield_kg_day=round(tot_edible, 1),
        total_calories_kcal_day=round(tot_kcal, 0),
        calories_per_person_day=round(tot_kcal / pop, 0),
        crop_o2_produced_kg_day=round(tot_o2, 1),
        human_o2_demand_kg_day=h.daily_o2_kg,
        crop_co2_fixed_kg_day=round(tot_co2, 1),
        human_co2_exhaled_kg_day=1.0 * pop,
        daily_water_circulation_kg=daily_h2o,
        water_recovery_pct=recovery_pct,
        recovered_water_kg_day=recovered_h2o,
        isru_water_makeup_kg_day=isru_makeup,
        shiftvector_fleet_h2o_kg_day=sv_h2o,
        shiftvector_water_share_pct=round(sv_share_pct, 6),
        reserve_water_30day_tons=round((daily_h2o * 30.0) / 1_000.0, 0),
        reserve_o2_30day_tons=round((h.daily_o2_kg * 30.0) / 1_000.0, 1),
        human_fecal_dry_kg_day=round(fecal_dry, 1),
        human_urine_solids_kg_day=round(urine_solids, 1),
        greywater_organics_kg_day=round(greywater_organics, 1),
        inedible_crop_biomass_kg_day=round(tot_inedible, 1),
        total_dry_waste_kg_day=round(total_dry_waste, 1),
        scwo_throughput_kg_day=round(scwo_kg_d, 1),
        compost_pyrolysis_throughput_kg_day=round(compost_pyro_kg_d, 1),
        nitrogen_recovered_kg_day=round(n_rec, 2),
        phosphorus_recovered_kg_day=round(p_rec, 2),
        potassium_recovered_kg_day=round(k_rec, 2),
        nutrient_closure_pct=round(closure_eff * 100.0, 1),
        waste_heat_recovered_mw=round(waste_heat_mw, 3),
        sabatier_water_recovered_kg_day=round(sabatier_h2o, 1),
    )


def compute_orbital_isru_scaling(hab: HabitatSummary | None = None) -> OrbitalISRUScalingResult:
    """Compute rocket-equation ISRU leverage, Lagrange stability, and multi-torus L5 scaling."""
    h = hab or compute_habitat_engineering()
    g0 = 9.80665

    earth_l5_dv = 13.1  # km/s (Earth surface -> LEO 9.3 + TLI/L5 capture 3.8 km/s)
    lunar_esc_dv = 2.38  # km/s lunar escape velocity via electromagnetic mass driver
    lunar_cap_dv = 0.60  # km/s L5 rendezvous & capture delta-v

    ve_hydrolox = 450.0 * g0 / 1000.0  # 4.413 km/s
    ve_methalox = 350.0 * g0 / 1000.0  # 3.432 km/s

    earth_lox_lh2_mr = math.exp(earth_l5_dv / ve_hydrolox)
    earth_methalox_mr = math.exp(earth_l5_dv / ve_methalox)
    lunar_cap_prop_frac = math.exp(lunar_cap_dv / ve_hydrolox) - 1.0

    # Specific electromagnetic mass-driver launch energy (70% electrical-to-kinetic efficiency)
    md_spec_mj_kg = (0.5 * ((lunar_esc_dv * 1000.0) ** 2) / 0.70) / 1e6

    # Compare initial launch mass to deliver 8.83M t regolith + 343k t structural mass
    # Earth hydrolox vs Lunar electromagnetic mass driver + small L5 capture burn
    isru_bulk_mass_t = h.shield_mass_tons + h.hull_mass_tons
    earth_imleo_t = isru_bulk_mass_t * earth_lox_lh2_mr
    lunar_chemical_mass_t = isru_bulk_mass_t * (1.0 + lunar_cap_prop_frac)
    # Earth launch mass saved when structural alloy & shield come from Lunar ISRU (only ~3% Earth avionics/precision imports)
    earth_mass_saved_pct = (1.0 - (0.03 * earth_lox_lh2_mr) / (1.0 * earth_lox_lh2_mr)) * 100.0
    # More directly: mass-leverage ratio saving on total delivered L5 construction mass
    isru_leverage_saved_pct = (1.0 - (lunar_cap_prop_frac / (earth_lox_lh2_mr - 1.0))) * 100.0

    # 14-year cadence: Phase 2 (Years 4-7, 4 years) delivers the 8.826M t regolith shield
    years_phase2 = 4.0
    rate_t_yr = h.shield_mass_tons / years_phase2
    rate_t_day = rate_t_yr / 365.25
    buckets_day = (rate_t_day * 1000.0) / 10.0  # 10 kg sintered regolith buckets
    interval_s = 86_400.0 / buckets_day

    # Earth-Moon Routh restricted 3-body stability criterion for L4/L5
    m_earth = 5.9722e24
    m_moon = 7.342e22
    mu_em = m_moon / (m_earth + m_moon)
    routh_crit = 0.5 * (1.0 - math.sqrt(23.0 / 27.0))  # 0.0385208965

    orbital_trade = [
        OrbitalLocationTrade(
            location="500 km LEO",
            altitude_or_distance_km=500.0,
            earth_delta_v_km_s=9.3,
            annual_stationkeeping_dv_m_s=45.0,
            eclipse_fraction_pct=37.0,
            debris_flux_level="High (ShiftVector fleet active)",
            lagrange_stability_margin="N/A (Keplerian drag decay)",
        ),
        OrbitalLocationTrade(
            location="GEO (35,786 km)",
            altitude_or_distance_km=35_786.0,
            earth_delta_v_km_s=13.2,
            annual_stationkeeping_dv_m_s=50.0,
            eclipse_fraction_pct=1.4,
            debris_flux_level="Moderate (Graveyard congestion)",
            lagrange_stability_margin="N/A (J2/lunar inclination drift)",
        ),
        OrbitalLocationTrade(
            location="Earth-Moon L5",
            altitude_or_distance_km=384_400.0,
            earth_delta_v_km_s=13.1,
            annual_stationkeeping_dv_m_s=3.5,
            eclipse_fraction_pct=0.2,
            debris_flux_level="Very Low (Free-space corridor)",
            lagrange_stability_margin=f"Stable (mu={mu_em:.5f} < {routh_crit:.5f})",
        ),
    ]

    # Multi-settlement L5 growth (Toruses 1 -> 4) based purely on physical mass/power/population
    scaling = []
    for n_torus in (1, 2, 3, 4):
        # ISRU infrastructure amortization reduces Earth-imported precision share per torus
        earth_import_pct = round(100.0 * (0.045 / (1.0 + 0.35 * (n_torus - 1))), 2)
        scaling.append(
            {
                "settlements": n_torus,
                "population": n_torus * 10_000,
                "total_power_mw": round(n_torus * h.total_power_mw, 1),
                "crop_area_m2": round(n_torus * h.crop_area_m2, 0),
                "cumulative_shield_mass_tons": round(n_torus * h.shield_mass_tons, 0),
                "earth_import_mass_pct": earth_import_pct,
                "patrol_fleet_units": n_torus * 100,
            }
        )

    return OrbitalISRUScalingResult(
        earth_to_l5_dv_km_s=earth_l5_dv,
        lunar_escape_dv_km_s=lunar_esc_dv,
        lunar_to_l5_capture_dv_km_s=lunar_cap_dv,
        earth_lox_lh2_mass_ratio=round(earth_lox_lh2_mr, 2),
        earth_methalox_mass_ratio=round(earth_methalox_mr, 2),
        lunar_capture_prop_fraction=round(lunar_cap_prop_frac, 4),
        lunar_mass_driver_specific_energy_mj_kg=round(md_spec_mj_kg, 2),
        earth_launch_mass_saved_pct=round(isru_leverage_saved_pct, 2),
        isru_shield_regolith_tons=h.shield_mass_tons,
        isru_construction_years=years_phase2,
        regolith_rate_tons_year=round(rate_t_yr, 0),
        regolith_rate_tons_day=round(rate_t_day, 1),
        buckets_10kg_per_day=round(buckets_day, 0),
        bucket_launch_interval_s=round(interval_s, 2),
        em_mass_parameter_mu=round(mu_em, 5),
        routh_critical_mu=round(routh_crit, 5),
        l5_linearly_stable=bool(mu_em < routh_crit),
        orbital_trade=orbital_trade,
        multi_settlement_scaling=scaling,
    )
