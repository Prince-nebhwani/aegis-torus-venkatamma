"""Run the full ShiftVector CubeSat physics simulation and export results/plots."""

from dataclasses import asdict
import json
from pathlib import Path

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
    generate_aegis_torus_diagram,
    generate_construction_diagram,
    generate_deck_layout_diagram,
    generate_shiftvector_schematic,
)
from shiftvector.habitat import compute_habitat_engineering
from shiftvector.plotting import save_line_plot_svg
from shiftvector.sensitivity import (
    get_slew_curve,
    run_mm_tvc_sweep,
    run_plenum_sweep,
    run_propellant_comparison,
)
from shiftvector.trade_study import run_trade_study


def main() -> None:
    cfg = CubeSatConfig()
    out_dir = Path(__file__).parent / "results"
    out_dir.mkdir(parents=True, exist_ok=True)

    # 1. Solar Sublimation + Origami Plenum + Burst Release
    sub_sim = SolarSublimationSimulator(cfg)
    sub_res = sub_sim.simulate_cycle(charge_duration_s=900.0, burst_duration_s=16.0)

    # 2. Moving-Mass Thrust Vector Control (90 deg slew)
    tvc_sim = MMTVCSimulator(cfg)
    tvc_res = tvc_sim.simulate_slew(target_angle_deg=90.0)

    # 3. 500 km LEO Orbital Phasing & Debris Avoidance
    orb_sim = OrbitalAvoidanceSimulator(cfg)
    orb_res = orb_sim.simulate_avoidance(num_orbits=4)

    # Export SVG charts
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

    mm_sweep = run_mm_tvc_sweep(cfg)
    plenum_sweep = run_plenum_sweep(cfg)
    prop_cmp = run_propellant_comparison(cfg)
    hab_summary = compute_habitat_engineering()

    generate_aegis_torus_diagram(out_dir / "aegis_torus_cross_section.svg")
    generate_shiftvector_schematic(out_dir / "shiftvector_schematic.svg")
    generate_deck_layout_diagram(out_dir / "torus_deck_layout.svg")
    generate_construction_diagram(out_dir / "construction_timeline.svg")
    generate_3d_aegis_torus_render(out_dir / "render_3d_aegis_torus.svg")
    generate_3d_interior_render(out_dir / "render_3d_interior_neighborhood.svg")
    generate_3d_shiftvector_render(out_dir / "render_3d_shiftvector_6u.svg")

    summary = {
        "spacecraft": {
            "total_mass_kg": cfg.total_mass_kg,
            "moving_mass_kg": cfg.moving_mass_kg,
            "max_rail_offset_cm": cfg.max_rail_offset_m * 100.0,
            "max_com_offset_cm": cfg.max_com_offset_m * 100.0,
            "nominal_thrust_n": cfg.nominal_thrust_n,
        },
        "mm_tvc_90deg_slew": {
            "slew_duration_s": round(tvc_res.slew_duration_s, 3),
            "final_angle_deg": round(tvc_res.final_angle_deg, 4),
            "final_angular_vel_deg_s": round(tvc_res.final_angular_vel_deg_s, 6),
            "propellant_used_g": round(tvc_res.propellant_used_g, 3),
        },
        "solar_sublimation_plenum": {
            "folded_volume_l": round(cfg.plenum_folded_volume_m3 * 1000.0, 2),
            "deployed_volume_l": round(sub_res.deployed_volume_l, 2),
            "peak_temperature_k": round(sub_res.peak_temperature_k, 2),
            "peak_pressure_kpa": round(sub_res.peak_pressure_kpa, 2),
            "total_impulse_n_s": round(sub_res.total_impulse_n_s, 2),
            "propellant_consumed_g": round(sub_res.propellant_consumed_g, 3),
        },
        "trade_study": [
            {
                "name": m.name,
                "attitude_hardware_mass_kg": m.attitude_hardware_mass_kg,
                "nozzles_or_actuators": m.nozzles_or_actuators,
                "propellant_per_90deg_slew_g": m.propellant_per_90deg_slew_g,
                "deep_space_capable": m.deep_space_capable,
                "high_thrust_tvc_capable": m.high_thrust_tvc_capable,
            }
            for m in run_trade_study()
        ],
        "sensitivity_study": {
            "mm_tvc_sweep": mm_sweep,
            "plenum_sweep": plenum_sweep,
            "propellant_comparison": prop_cmp,
        },
        "aegis_torus_habitat": asdict(hab_summary),
        "orbital_avoidance_500km": {
            "delta_v_m_s": round(orb_res.delta_v_m_s, 3),
            "delta_a_km": round(orb_res.delta_a_km, 3),
            "delta_period_s": round(orb_res.delta_period_s, 3),
            "miss_distance_4_orbits_km": round(orb_res.final_miss_distance_km, 2),
            "rcs_mass_saved_kg": orb_res.rcs_mass_saved_kg,
            "rcs_mass_saved_pct": orb_res.rcs_mass_saved_pct,
        },
    }
    (out_dir / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    print("=== ShiftVector Simulation Summary ===")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
