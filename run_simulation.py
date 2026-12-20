"""Run the full ShiftVector & Aegis-Torus physics simulation and export results/plots."""

from dataclasses import asdict
import json
from pathlib import Path
import xml.etree.ElementTree as ET
import numpy as np

from shiftvector import (
    CubeSatConfig,
    MMTVCSimulator,
    OrbitalAvoidanceSimulator,
    SolarSublimationSimulator,
)
from shiftvector.diagrams import (
    generate_3d_aegis_torus_render,
    generate_3d_interior_render,
    generate_3d_shiftvector_render,
    generate_3d_torus_cutaway_hub_render,
    generate_aegis_torus_diagram,
    generate_construction_diagram,
    generate_deck_layout_diagram,
    generate_shiftvector_schematic,
)
from shiftvector.habitat import (
    compute_deck_gravity_profile,
    compute_habitat_engineering,
    compute_radiation_curve,
    compute_spoke_tension_profile,
    compute_stress_thickness_curve,
)
from shiftvector.plotting import (
    save_dual_panel_plot_svg,
    save_grouped_bar_svg,
    save_line_plot_svg,
)
from shiftvector.sensitivity import (
    get_slew_curve,
    run_mm_tvc_sweep,
    run_plenum_sweep,
    run_propellant_comparison,
)
from shiftvector.settlement_ops import (
    compute_eclss_waste_closure,
    compute_orbital_isru_scaling,
    compute_thermal_eclipse_study,
)
from shiftvector.trade_study import run_trade_study


def _validate_all_svgs(out_dir: Path) -> list[str]:
    """Parse every SVG in out_dir with xml.etree.ElementTree to guarantee valid XML."""
    svg_names = []
    for svg_path in sorted(out_dir.glob("*.svg")):
        ET.fromstring(svg_path.read_text(encoding="utf-8"))
        svg_names.append(svg_path.name)
    return svg_names


def main() -> None:
    cfg = CubeSatConfig()
    out_dir = Path(__file__).parent / "results"
    out_dir.mkdir(parents=True, exist_ok=True)

    # 1. Solar Vaporization + Origami Plenum + Burst Release
    sub_sim = SolarSublimationSimulator(cfg)
    sub_res = sub_sim.simulate_cycle(charge_duration_s=900.0, burst_duration_s=16.0)

    # 2. Moving-Mass Thrust Vector Control (90 deg baseline + 15 deg sub-ramp check)
    tvc_sim = MMTVCSimulator(cfg)
    tvc_res = tvc_sim.simulate_slew(target_angle_deg=90.0)
    tvc_15 = tvc_sim.simulate_slew(target_angle_deg=15.0)

    # 3. 500 km LEO Orbital Phasing & Debris Avoidance
    orb_sim = OrbitalAvoidanceSimulator(cfg)
    orb_res = orb_sim.simulate_avoidance(num_orbits=4)

    # 4. Aegis-Torus Habitat, Thermal Eclipse, ECLSS/Waste Closure & ISRU Scaling
    hab_summary = compute_habitat_engineering()
    deck_profile = compute_deck_gravity_profile(hab_summary.major_radius_m, hab_summary.rpm)
    thermal_study = compute_thermal_eclipse_study(hab_summary)
    eclss_closure = compute_eclss_waste_closure(hab_summary)
    orbital_isru = compute_orbital_isru_scaling(hab_summary)

    mm_sweep = run_mm_tvc_sweep(cfg)
    plenum_sweep = run_plenum_sweep(cfg)
    prop_cmp = run_propellant_comparison(cfg)
    trade_list = run_trade_study(cfg)

    # Export core ShiftVector SVG charts
    save_line_plot_svg(
        out_dir / "mm_tvc_slew.svg",
        "ShiftVector Bang-Bang MM-TVC 90° Attitude Slew",
        "Time (s)",
        "Angle (deg) / Angular Velocity (deg/s)",
        [
            ("Attitude Angle (deg)", tvc_res.time_s, tvc_res.angle_deg, "#38bdf8"),
            ("Angular Rate (deg/s)", tvc_res.time_s, tvc_res.angular_vel_deg_s, "#f472b6"),
        ],
    )
    save_line_plot_svg(
        out_dir / "solar_sublimation_plenum.svg",
        "Solar H2O Vaporization & Origami Plenum Burst Cycle",
        "Time (s)",
        "Plenum Pressure (kPa)",
        [
            ("Plenum Pressure (kPa)", sub_res.time_s, sub_res.plenum_pressure_kpa, "#facc15"),
        ],
    )
    save_line_plot_svg(
        out_dir / "orbital_debris_avoidance.svg",
        "500 km LEO Debris Miss Distance (Δv = 1.0 m/s Phasing Burn)",
        "Elapsed Orbits (~94.6 min/orbit)",
        "Along-Track Miss Distance (km)",
        [
            ("Miss Distance (km)", orb_res.orbits, orb_res.miss_distance_km, "#34d399"),
        ],
    )

    masses, slew_times = get_slew_curve(cfg)
    save_line_plot_svg(
        out_dir / "sensitivity_study.svg",
        "Parametric Sensitivity: 90° Slew Time vs. Moving Battery Mass",
        "Moving Battery Mass (kg)",
        "90° Slew Duration (s)",
        [
            ("Slew Time (s) @ ±10 cm rail", masses, slew_times, "#a78bfa"),
        ],
    )

    # New analytical SVG plots (5 required analytical additions)
    save_grouped_bar_svg(
        out_dir / "propellant_comparison.svg",
        "ShiftVector 4-Propellant Performance Comparison (900 s Charge + 16 s Burst)",
        [p["propellant"] for p in prop_cmp],
        [
            ("Peak Pressure (kPa)", [p["peak_pressure_kpa"] for p in prop_cmp], "#facc15"),
            ("Exhaust Velocity ve (m/s)", [p["exhaust_velocity_m_s"] for p in prop_cmp], "#38bdf8"),
            ("Burst Impulse (N·s)", [p["total_impulse_n_s"] for p in prop_cmp], "#34d399"),
        ],
    )

    depths, doses_l5, masses_mt = compute_radiation_curve(
        hab_summary.major_radius_m,
        hab_summary.minor_radius_m,
        hab_summary.hull_to_shield_clearance_m,
    )
    save_dual_panel_plot_svg(
        out_dir / "radiation_shield_curve.svg",
        "Aegis-Torus Radiation Attenuation D(Σ) & Lunar Regolith Shield Mass Scaling",
        left_panel={
            "subtitle": "L5 Annual Dose vs. Regolith Thickness",
            "x_label": "Regolith Shield Thickness d (m)",
            "y_label": "Annual Effective Dose (mSv/yr)",
            "series": [("L5 GCR + SPE Dose (mSv/yr)", depths, doses_l5, "#38bdf8")],
            "hlines": [("NASA Limit (50 mSv/yr)", 50.0, "#f87171")],
            "vlines": [("Baseline d = 2.0 m", 2.0, "#34d399")],
        },
        right_panel={
            "subtitle": "ISRU Shield Mass vs. Thickness (r_in = 69 m)",
            "x_label": "Regolith Shield Thickness d (m)",
            "y_label": "Shield Mass (Million Metric Tons)",
            "series": [("Regolith Mass (M t)", depths, masses_mt, "#facc15")],
            "vlines": [(f"2.0 m = {hab_summary.shield_mass_tons/1e6:.2f}M t", 2.0, "#34d399")],
        },
    )

    t_mm, hoop_mpa, vm_mpa, merid_mpa = compute_stress_thickness_curve(
        hab_summary.major_radius_m, hab_summary.minor_radius_m, hab_summary.rpm
    )
    r_spoke, sigma_spoke = compute_spoke_tension_profile(
        hab_summary.major_radius_m, hab_summary.hub_radius_m
    )
    save_dual_panel_plot_svg(
        out_dir / "torus_stress_gravity_profile.svg",
        "Al-Li 2195 Toroidal Membrane Stress vs. Thickness & Radial Spoke Tension Profile",
        left_panel={
            "subtitle": "Shell Stress vs. Effective Thickness (t_eff)",
            "x_label": "Effective Hull Thickness t_eff (mm)",
            "y_label": "Stress (MPa)",
            "series": [
                ("Combined Hoop σ_comb", t_mm, hoop_mpa, "#38bdf8"),
                ("Inner Equator von Mises σ_vM", t_mm, vm_mpa, "#f472b6"),
                ("Meridional σ_θ", t_mm, merid_mpa, "#34d399"),
            ],
            "vlines": [("Baseline 55 mm", 55.0, "#facc15")],
        },
        right_panel={
            "subtitle": "Maglev Radial Spoke Tension (25 m → 900 m)",
            "x_label": "Radial Coordinate r (m)",
            "y_label": "Tensile Stress σ_spoke (MPa)",
            "series": [("Centrifugal + Cab Tension", r_spoke, sigma_spoke, "#a78bfa")],
            "vlines": [(f"Hub Root σ={hab_summary.spoke_peak_tension_mpa:.1f} MPa", 25.0, "#34d399")],
        },
    )

    save_dual_panel_plot_svg(
        out_dir / "thermal_eclipse_transient.svg",
        "120 MW Radiator Sizing Curve & 500 km LEO 35-Minute Eclipse Thermal Transient",
        left_panel={
            "subtitle": "Two-Sided Radiator Area vs. T_rad (ε = 0.90)",
            "x_label": "Radiator Temperature T_rad (K)",
            "y_label": "Required Area (m²)",
            "series": [
                (
                    "Radiator Area (m²)",
                    thermal_study.radiator_temps_k,
                    thermal_study.radiator_areas_m2,
                    "#f87171",
                )
            ],
            "vlines": [("295 K = 155,242 m²", 295.0, "#38bdf8")],
        },
        right_panel={
            "subtitle": "500 km LEO Orbit (35-min Eclipse) vs. L5 Steady-State",
            "x_label": "Orbital Time (min)",
            "y_label": "Bulk Temperature (K)",
            "series": [
                ("L5 Habitat Steady (297 K)", thermal_study.time_min, thermal_study.l5_habitat_temp_k, "#34d399"),
                ("LEO Habitat Bulk T_hab", thermal_study.time_min, thermal_study.leo_habitat_temp_k, "#38bdf8"),
                ("LEO Radiator Loop T_rad", thermal_study.time_min, thermal_study.leo_radiator_temp_k, "#facc15"),
            ],
            "vlines": [("Eclipse Start (59.6 min)", 59.6, "#f87171")],
        },
    )

    n_torus_arr = np.array([row["settlements"] for row in orbital_isru.multi_settlement_scaling], dtype=float)
    pop_k_arr = np.array([row["population"] / 1000.0 for row in orbital_isru.multi_settlement_scaling], dtype=float)
    pwr_mw_arr = np.array([row["total_power_mw"] for row in orbital_isru.multi_settlement_scaling], dtype=float)
    import_pct_arr = np.array([row["earth_import_mass_pct"] for row in orbital_isru.multi_settlement_scaling], dtype=float)
    dv_labels = ["Earth→L5 (LOX/LH2)", "Earth→L5 (Methalox)", "Lunar ISRU Capture"]
    # Compare propellant-to-payload mass ratios visually on right/left
    save_dual_panel_plot_svg(
        out_dir / "orbital_isru_scaling.svg",
        "Orbital Location Δv Leverage & Multi-Settlement L5 Growth (Toruses 1 → 4)",
        left_panel={
            "subtitle": "L5 Scaling: Population (k) & Earth-Import (%)",
            "x_label": "Number of Aegis-Torus Habitats at L5",
            "y_label": "Population (thousands) / Import (%)",
            "series": [
                ("Population (k residents)", n_torus_arr, pop_k_arr, "#34d399"),
                ("Earth Import Share (%)", n_torus_arr, import_pct_arr, "#f472b6"),
            ],
        },
        right_panel={
            "subtitle": "L5 Cluster Solar Capacity (MW)",
            "x_label": "Number of Aegis-Torus Habitats at L5",
            "y_label": "Installed Solar Power (MW)",
            "series": [("Total L5 Power (MW)", n_torus_arr, pwr_mw_arr, "#38bdf8")],
        },
    )

    # Parameterized 2D schematics & depth-sorted 3D CAD cutaway renders
    generate_aegis_torus_diagram(out_dir / "aegis_torus_cross_section.svg", hab_summary)
    generate_shiftvector_schematic(
        out_dir / "shiftvector_schematic.svg", cfg, sub_res, tvc_res, orb_res
    )
    generate_deck_layout_diagram(out_dir / "torus_deck_layout.svg", hab_summary)
    generate_construction_diagram(out_dir / "construction_timeline.svg", hab_summary)
    generate_3d_aegis_torus_render(out_dir / "render_3d_aegis_torus.svg", hab_summary)
    generate_3d_torus_cutaway_hub_render(out_dir / "render_3d_torus_cutaway_hub.svg", hab_summary)
    generate_3d_interior_render(out_dir / "render_3d_interior_neighborhood.svg", hab_summary)
    generate_3d_shiftvector_render(out_dir / "render_3d_shiftvector_6u.svg", cfg, sub_res, tvc_res)

    validated_svgs = _validate_all_svgs(out_dir)

    summary = {
        "spacecraft": {
            "propellant_name": cfg.propellant_name,
            "total_mass_kg": cfg.total_mass_kg,
            "moving_mass_kg": cfg.moving_mass_kg,
            "max_rail_offset_cm": cfg.max_rail_offset_m * 100.0,
            "max_com_offset_cm": round(cfg.max_com_offset_m * 100.0, 4),
            "nominal_thrust_n": cfg.nominal_thrust_n,
            "exhaust_velocity_m_s": cfg.exhaust_velocity_m_s,
        },
        "mm_tvc_90deg_slew": {
            "slew_duration_s": round(tvc_res.slew_duration_s, 3),
            "final_angle_deg": round(tvc_res.final_angle_deg, 4),
            "final_angular_vel_deg_s": round(tvc_res.final_angular_vel_deg_s, 6),
            "propellant_used_g": round(tvc_res.propellant_used_g, 3),
        },
        "mm_tvc_15deg_subramp": {
            "slew_duration_s": round(tvc_15.slew_duration_s, 3),
            "final_angle_deg": round(tvc_15.final_angle_deg, 4),
            "final_angular_vel_deg_s": round(tvc_15.final_angular_vel_deg_s, 6),
            "propellant_used_g": round(tvc_15.propellant_used_g, 3),
        },
        "solar_sublimation_plenum": {
            "folded_volume_l": round(cfg.plenum_folded_volume_m3 * 1000.0, 2),
            "deployed_volume_l": round(sub_res.deployed_volume_l, 2),
            "peak_temperature_k": round(sub_res.peak_temperature_k, 2),
            "peak_pressure_kpa": round(sub_res.peak_pressure_kpa, 2),
            "total_impulse_n_s": round(sub_res.total_impulse_n_s, 2),
            "propellant_consumed_g": round(sub_res.propellant_consumed_g, 3),
        },
        "trade_study": [asdict(m) for m in trade_list],
        "sensitivity_study": {
            "mm_tvc_sweep": mm_sweep,
            "plenum_sweep": plenum_sweep,
            "propellant_comparison": prop_cmp,
        },
        "aegis_torus_habitat": asdict(hab_summary),
        "deck_gravity_profile": deck_profile,
        "thermal_eclipse_study": {
            "nominal_radiator_temp_k": thermal_study.nominal_radiator_temp_k,
            "nominal_radiator_area_m2": thermal_study.nominal_radiator_area_m2,
            "mli_heat_leak_mw": thermal_study.mli_heat_leak_mw,
            "leo_eclipse_duration_min": thermal_study.leo_eclipse_duration_min,
            "leo_max_temp_drop_k": thermal_study.leo_max_temp_drop_k,
            "leo_radiator_max_drop_k": thermal_study.leo_radiator_max_drop_k,
            "eclipse_storage_nominal_mwh": thermal_study.eclipse_storage_nominal_mwh,
            "eclipse_storage_installed_mwh": thermal_study.eclipse_storage_installed_mwh,
        },
        "eclss_waste_closure": {
            "population": eclss_closure.population,
            "total_crop_area_m2": eclss_closure.total_crop_area_m2,
            "crops": [asdict(c) for c in eclss_closure.crops],
            "total_edible_yield_kg_day": eclss_closure.total_edible_yield_kg_day,
            "total_calories_kcal_day": eclss_closure.total_calories_kcal_day,
            "calories_per_person_day": eclss_closure.calories_per_person_day,
            "crop_o2_produced_kg_day": eclss_closure.crop_o2_produced_kg_day,
            "human_o2_demand_kg_day": eclss_closure.human_o2_demand_kg_day,
            "crop_co2_fixed_kg_day": eclss_closure.crop_co2_fixed_kg_day,
            "human_co2_exhaled_kg_day": eclss_closure.human_co2_exhaled_kg_day,
            "daily_water_circulation_kg": eclss_closure.daily_water_circulation_kg,
            "water_recovery_pct": eclss_closure.water_recovery_pct,
            "recovered_water_kg_day": eclss_closure.recovered_water_kg_day,
            "isru_water_makeup_kg_day": eclss_closure.isru_water_makeup_kg_day,
            "shiftvector_fleet_h2o_kg_day": eclss_closure.shiftvector_fleet_h2o_kg_day,
            "shiftvector_water_share_pct": eclss_closure.shiftvector_water_share_pct,
            "reserve_water_30day_tons": eclss_closure.reserve_water_30day_tons,
            "reserve_o2_30day_tons": eclss_closure.reserve_o2_30day_tons,
            "human_fecal_dry_kg_day": eclss_closure.human_fecal_dry_kg_day,
            "human_urine_solids_kg_day": eclss_closure.human_urine_solids_kg_day,
            "greywater_organics_kg_day": eclss_closure.greywater_organics_kg_day,
            "inedible_crop_biomass_kg_day": eclss_closure.inedible_crop_biomass_kg_day,
            "total_dry_waste_kg_day": eclss_closure.total_dry_waste_kg_day,
            "scwo_throughput_kg_day": eclss_closure.scwo_throughput_kg_day,
            "compost_pyrolysis_throughput_kg_day": eclss_closure.compost_pyrolysis_throughput_kg_day,
            "nitrogen_recovered_kg_day": eclss_closure.nitrogen_recovered_kg_day,
            "phosphorus_recovered_kg_day": eclss_closure.phosphorus_recovered_kg_day,
            "potassium_recovered_kg_day": eclss_closure.potassium_recovered_kg_day,
            "nutrient_closure_pct": eclss_closure.nutrient_closure_pct,
            "waste_heat_recovered_mw": eclss_closure.waste_heat_recovered_mw,
            "sabatier_water_recovered_kg_day": eclss_closure.sabatier_water_recovered_kg_day,
        },
        "orbital_isru_scaling": {
            "earth_to_l5_dv_km_s": orbital_isru.earth_to_l5_dv_km_s,
            "lunar_escape_dv_km_s": orbital_isru.lunar_escape_dv_km_s,
            "lunar_to_l5_capture_dv_km_s": orbital_isru.lunar_to_l5_capture_dv_km_s,
            "earth_lox_lh2_mass_ratio": orbital_isru.earth_lox_lh2_mass_ratio,
            "earth_methalox_mass_ratio": orbital_isru.earth_methalox_mass_ratio,
            "lunar_capture_prop_fraction": orbital_isru.lunar_capture_prop_fraction,
            "lunar_mass_driver_specific_energy_mj_kg": orbital_isru.lunar_mass_driver_specific_energy_mj_kg,
            "earth_launch_mass_saved_pct": orbital_isru.earth_launch_mass_saved_pct,
            "isru_shield_regolith_tons": orbital_isru.isru_shield_regolith_tons,
            "isru_construction_years": orbital_isru.isru_construction_years,
            "regolith_rate_tons_year": orbital_isru.regolith_rate_tons_year,
            "regolith_rate_tons_day": orbital_isru.regolith_rate_tons_day,
            "buckets_10kg_per_day": orbital_isru.buckets_10kg_per_day,
            "bucket_launch_interval_s": orbital_isru.bucket_launch_interval_s,
            "em_mass_parameter_mu": orbital_isru.em_mass_parameter_mu,
            "routh_critical_mu": orbital_isru.routh_critical_mu,
            "l5_linearly_stable": orbital_isru.l5_linearly_stable,
            "orbital_trade": [asdict(t) for t in orbital_isru.orbital_trade],
            "multi_settlement_scaling": orbital_isru.multi_settlement_scaling,
        },
        "orbital_avoidance_500km": {
            "delta_v_m_s": round(orb_res.delta_v_m_s, 3),
            "delta_a_km": round(orb_res.delta_a_km, 3),
            "delta_period_s": round(orb_res.delta_period_s, 3),
            "miss_distance_4_orbits_km": round(orb_res.final_miss_distance_km, 2),
            "rcs_mass_saved_kg": orb_res.rcs_mass_saved_kg,
            "rcs_mass_saved_pct": orb_res.rcs_mass_saved_pct,
        },
        "validated_svg_assets": validated_svgs,
    }
    (out_dir / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    print("=== ShiftVector & Aegis-Torus Simulation Summary ===")
    print(f"Validated {len(validated_svgs)} XML-clean SVG assets in {out_dir}")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
