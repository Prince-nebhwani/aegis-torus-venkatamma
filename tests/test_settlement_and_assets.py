"""Black-box acceptance and regression tests for Aegis-Torus habitat, settlement ops, summary.json, and SVGs."""

from dataclasses import asdict
import json
import math
from pathlib import Path
import unittest
import xml.etree.ElementTree as ET

from shiftvector import (
    CubeSatConfig,
    MMTVCSimulator,
    OrbitalAvoidanceSimulator,
    SolarSublimationSimulator,
)
from shiftvector.habitat import (
    compute_deck_gravity_profile,
    compute_habitat_engineering,
    compute_radiation_curve,
    compute_radiation_dose_msv,
    compute_spoke_tension_profile,
    compute_toroidal_stresses,
)
from shiftvector.sensitivity import (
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

REPO_ROOT = Path(__file__).resolve().parent.parent
RESULTS_DIR = REPO_ROOT / "results"
SUMMARY_PATH = RESULTS_DIR / "summary.json"


class TestAegisTorusHabitat(unittest.TestCase):
    def setUp(self) -> None:
        self.hab = compute_habitat_engineering()

    def test_rotating_vs_non_rotating_mass_split_and_stability(self) -> None:
        # Exact rotating mass split: hull + decks/ECLSS + 6 spokes + inner hub = 424,959 t
        rot_sum = (
            self.hab.hull_mass_tons
            + self.hab.rotating_decks_eclss_mass_tons
            + self.hab.rotating_spokes_mass_tons
            + self.hab.rotating_hub_mass_tons
        )
        self.assertAlmostEqual(self.hab.hull_mass_tons, 342_959.0, places=0)
        self.assertAlmostEqual(rot_sum, 424_959.0, places=0)
        self.assertAlmostEqual(self.hab.total_rotating_mass_tons, 424_959.0, places=0)

        # Exact non-rotating mass split: shield sleeve + solar + radiators + stator = 8,838,795 t
        nonrot_sum = (
            self.hab.shield_mass_tons
            + self.hab.non_rotating_solar_mass_tons
            + self.hab.non_rotating_radiator_mass_tons
            + self.hab.non_rotating_hub_stator_mass_tons
        )
        self.assertAlmostEqual(self.hab.shield_mass_tons, 8_825_795.0, places=0)
        self.assertAlmostEqual(nonrot_sum, 8_838_795.0, places=0)
        self.assertAlmostEqual(self.hab.total_non_rotating_mass_tons, 8_838_795.0, places=0)

        # Verify 95,000 t subsystem split identity: 70k + 9k + 3k + (6.5k + 4.5k + 2k) = 95,000 t
        subsystem_split = (
            self.hab.rotating_decks_eclss_mass_tons
            + self.hab.rotating_spokes_mass_tons
            + self.hab.rotating_hub_mass_tons
            + self.hab.non_rotating_solar_mass_tons
            + self.hab.non_rotating_radiator_mass_tons
            + self.hab.non_rotating_hub_stator_mass_tons
        )
        self.assertAlmostEqual(subsystem_split, 95_000.0, places=0)
        self.assertAlmostEqual(
            self.hab.total_settlement_mass_tons,
            self.hab.total_rotating_mass_tons + self.hab.total_non_rotating_mass_tons,
            places=0,
        )

        # Passive major-axis spin stability proof (Kalpana One criterion I_zz / I_xx > 1.2)
        self.assertGreater(self.hab.rotational_inertia_zz_kg_m2, self.hab.rotational_inertia_xx_kg_m2)
        self.assertAlmostEqual(self.hab.rotational_inertia_ratio, 1.991, places=3)
        self.assertGreater(self.hab.rotational_inertia_ratio, 1.2)
        self.assertTrue(self.hab.kalpana_one_stable)

    def test_toroidal_membrane_stresses_and_clearance(self) -> None:
        self.assertAlmostEqual(self.hab.hull_to_shield_clearance_m, 4.0, places=2)
        self.assertAlmostEqual(
            self.hab.shield_inner_radius_m,
            self.hab.minor_radius_m + self.hab.hull_to_shield_clearance_m,
            places=2,
        )
        self.assertAlmostEqual(self.hab.combined_hoop_stress_mpa, 130.0, places=1)
        self.assertAlmostEqual(self.hab.safety_factor, 3.85, places=2)

        # Inner equator experiences stress concentration relative to meridional and outer equator
        self.assertGreater(self.hab.torus_hoop_stress_inner_mpa, self.hab.torus_hoop_stress_outer_mpa)
        self.assertGreater(self.hab.torus_hoop_stress_inner_mpa, self.hab.torus_meridional_stress_mpa)
        expected_vm = math.sqrt(
            self.hab.torus_hoop_stress_inner_mpa**2
            - self.hab.torus_hoop_stress_inner_mpa * self.hab.torus_meridional_stress_mpa
            + self.hab.torus_meridional_stress_mpa**2
        )
        self.assertAlmostEqual(self.hab.torus_von_mises_mpa, expected_vm, delta=0.1)
        self.assertAlmostEqual(self.hab.torus_safety_factor, 500.0 / self.hab.torus_von_mises_mpa, delta=0.05)
        self.assertGreater(self.hab.torus_safety_factor, 3.5)

        omega = 2.0 * math.pi * self.hab.rpm / 60.0
        st = compute_toroidal_stresses(900.0, 65.0, 0.055, omega)
        self.assertAlmostEqual(st["torus_von_mises_mpa"], self.hab.torus_von_mises_mpa, delta=0.02)

    def test_radiation_attenuation_computed_from_d_sigma(self) -> None:
        areal_l5, dose_l5 = compute_radiation_dose_msv(2.0, is_leo=False)
        areal_leo, dose_leo = compute_radiation_dose_msv(2.0, is_leo=True)
        self.assertAlmostEqual(areal_l5, 360.0, places=1)
        self.assertAlmostEqual(areal_leo, 360.0, places=1)
        self.assertAlmostEqual(self.hab.annual_dose_msv, dose_l5, delta=0.05)
        self.assertAlmostEqual(self.hab.annual_dose_msv, 21.8, delta=0.1)
        self.assertLess(self.hab.annual_dose_msv, 50.0)
        self.assertAlmostEqual(self.hab.leo_annual_dose_msv, dose_leo, delta=0.05)
        self.assertLess(self.hab.leo_annual_dose_msv, 5.0)

        # Verify dose decreases monotonically as regolith depth increases (not hardcoded)
        depths, doses, masses = compute_radiation_curve()
        self.assertEqual(len(depths), 31)
        self.assertTrue(all(doses[i] > doses[i + 1] for i in range(len(doses) - 1)))
        self.assertTrue(all(masses[i] < masses[i + 1] for i in range(len(masses) - 1)))

    def test_spoke_tension_maglev_coriolis_and_hub_seal(self) -> None:
        self.assertAlmostEqual(self.hab.maglev_speed_m_s, 50.0, places=2)
        self.assertAlmostEqual(self.hab.maglev_coriolis_accel_m_s2, 10.47, places=2)

        r_arr, sigma_arr = compute_spoke_tension_profile()
        self.assertAlmostEqual(r_arr[0], 25.0, places=2)
        self.assertAlmostEqual(r_arr[-1], 900.0, places=2)
        # Tension peaks at hub root (r=25 m) and decreases monotonically toward rim
        self.assertTrue(all(sigma_arr[i] >= sigma_arr[i + 1] for i in range(len(sigma_arr) - 1)))
        self.assertAlmostEqual(self.hab.spoke_peak_tension_mpa, float(sigma_arr[0]), delta=0.05)
        self.assertGreater(self.hab.spoke_peak_tension_mpa, 10.0)

        self.assertAlmostEqual(self.hab.bearing_seal_power_mw, 1.8, places=2)
        self.assertAlmostEqual(self.hab.hub_seal_rim_speed_m_s, 2.618, places=3)
        self.assertAlmostEqual(self.hab.daily_seal_leak_n2_o2_kg, 18.54, delta=0.1)

        decks = compute_deck_gravity_profile(self.hab.major_radius_m, self.hab.rpm)
        self.assertEqual(len(decks), 6)
        by_name = {d["deck"]: d for d in decks}
        self.assertAlmostEqual(by_name["Main Habitat Floor"]["gravity_g"], 1.006, places=3)
        self.assertAlmostEqual(by_name["Upper Agro-Tier"]["gravity_g"], 0.939, places=3)
        self.assertAlmostEqual(by_name["Central Hub Axis"]["gravity_g"], 0.0, places=3)


class TestSettlementOps(unittest.TestCase):
    def setUp(self) -> None:
        self.hab = compute_habitat_engineering()

    def test_leo_35min_eclipse_thermal_transient(self) -> None:
        th = compute_thermal_eclipse_study(self.hab)
        self.assertAlmostEqual(th.nominal_radiator_temp_k, 295.0, places=1)
        self.assertAlmostEqual(th.nominal_radiator_area_m2, 155_242.0, delta=5.0)
        self.assertAlmostEqual(th.leo_eclipse_duration_min, 35.0, places=1)
        self.assertGreater(th.mli_heat_leak_mw, 5.0)
        self.assertLess(th.mli_heat_leak_mw, 20.0)
        # Radiator area shrinks monotonically as radiator temperature increases from 275 K to 325 K
        self.assertTrue(
            all(th.radiator_areas_m2[i] > th.radiator_areas_m2[i + 1] for i in range(len(th.radiator_areas_m2) - 1))
        )
        # Habitat bulk temperature stays tightly bounded (< 5 K drop) during 35-min LEO eclipse
        self.assertGreater(th.leo_max_temp_drop_k, 0.5)
        self.assertLess(th.leo_max_temp_drop_k, 5.0)
        self.assertGreater(th.leo_radiator_max_drop_k, th.leo_max_temp_drop_k)
        # L5 stays steady at 297 K
        self.assertTrue(all(abs(t - 297.0) < 1e-6 for t in th.l5_habitat_temp_k))
        # Eclipse storage MWh covers 120 MW * 35/60 hr = 70.0 MWh nominal with margin
        self.assertAlmostEqual(th.eclipse_storage_nominal_mwh, 70.0, places=2)
        self.assertGreater(th.eclipse_storage_installed_mwh, th.eclipse_storage_nominal_mwh)

    def test_eclss_five_crop_and_waste_closure(self) -> None:
        eclss = compute_eclss_waste_closure(self.hab)
        self.assertEqual(eclss.population, 10_000)
        self.assertEqual(len(eclss.crops), 5)
        self.assertAlmostEqual(sum(c.area_m2 for c in eclss.crops), 250_000.0, places=1)
        self.assertGreater(eclss.calories_per_person_day, 2_800.0)
        self.assertGreater(eclss.crop_o2_produced_kg_day, eclss.human_o2_demand_kg_day)
        self.assertGreater(eclss.crop_co2_fixed_kg_day, eclss.human_co2_exhaled_kg_day)

        # Full solid/human/agricultural waste closure
        expected_waste = (
            eclss.human_fecal_dry_kg_day
            + eclss.human_urine_solids_kg_day
            + eclss.greywater_organics_kg_day
            + eclss.inedible_crop_biomass_kg_day
        )
        self.assertAlmostEqual(eclss.total_dry_waste_kg_day, expected_waste, places=1)
        self.assertAlmostEqual(eclss.total_dry_waste_kg_day, 11_977.3, places=1)
        self.assertAlmostEqual(
            eclss.scwo_throughput_kg_day + eclss.compost_pyrolysis_throughput_kg_day,
            eclss.total_dry_waste_kg_day,
            places=1,
        )
        self.assertGreater(eclss.nitrogen_recovered_kg_day, 300.0)
        self.assertGreater(eclss.phosphorus_recovered_kg_day, 50.0)
        self.assertGreater(eclss.potassium_recovered_kg_day, 150.0)
        self.assertGreater(eclss.nutrient_closure_pct, 95.0)
        self.assertGreater(eclss.waste_heat_recovered_mw, 1.0)
        self.assertGreater(eclss.sabatier_water_recovered_kg_day, 5_000.0)

        # ShiftVector water coupling is 1.5 kg/d = 0.0005% of 300,000 kg/d loop
        self.assertAlmostEqual(eclss.shiftvector_fleet_h2o_kg_day, 1.5, places=2)
        self.assertAlmostEqual(eclss.shiftvector_water_share_pct, 0.0005, places=6)

    def test_isru_rocket_equation_routh_stability_and_zero_dollar_scaling(self) -> None:
        isru = compute_orbital_isru_scaling(self.hab)
        # Tsiolkovsky rocket-equation mass ratios & >95% launch-mass leverage
        self.assertGreater(isru.earth_lox_lh2_mass_ratio, 15.0)
        self.assertGreater(isru.earth_methalox_mass_ratio, isru.earth_lox_lh2_mass_ratio)
        self.assertLess(isru.lunar_capture_prop_fraction, 0.25)
        self.assertGreater(isru.earth_launch_mass_saved_pct, 95.0)

        # Earth-Moon L5 linear stability (Routh criterion mu < 0.03852)
        self.assertAlmostEqual(isru.routh_critical_mu, 0.03852, places=5)
        self.assertLess(isru.em_mass_parameter_mu, isru.routh_critical_mu)
        self.assertTrue(isru.l5_linearly_stable)

        # 4-year Phase 2 mass-driver regolith cadence
        self.assertAlmostEqual(isru.isru_shield_regolith_tons, self.hab.shield_mass_tons, places=0)
        self.assertGreater(isru.regolith_rate_tons_day, 5_000.0)
        self.assertGreater(isru.buckets_10kg_per_day, 500_000.0)

        # Multi-settlement scaling (1..4 toruses) and zero speculative dollar fields
        self.assertEqual(len(isru.orbital_trade), 3)
        self.assertEqual([row["settlements"] for row in isru.multi_settlement_scaling], [1, 2, 3, 4])
        serialized = json.dumps(asdict(isru))
        self.assertNotIn("$", serialized)


class TestSummaryJsonAndSvgAssets(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.summary = json.loads(SUMMARY_PATH.read_text(encoding="utf-8"))

    def test_all_17_svgs_parse_as_valid_xml_and_match_manifest(self) -> None:
        svg_files = sorted(p.name for p in RESULTS_DIR.glob("*.svg"))
        self.assertEqual(len(svg_files), 17, f"Expected 17 SVG files, found {len(svg_files)}: {svg_files}")
        self.assertEqual(self.summary["validated_svg_assets"], svg_files)

        for name in svg_files:
            with self.subTest(svg=name):
                raw = (RESULTS_DIR / name).read_text(encoding="utf-8")
                root = ET.fromstring(raw)
                self.assertTrue(root.tag.endswith("svg"))
                self.assertGreater(len(list(root)), 0)

    def test_summary_json_matches_python_modules(self) -> None:
        cfg = CubeSatConfig()
        tvc_90 = MMTVCSimulator(cfg).simulate_slew(target_angle_deg=90.0)
        tvc_15 = MMTVCSimulator(cfg).simulate_slew(target_angle_deg=15.0)
        sub_res = SolarSublimationSimulator(cfg).simulate_cycle(charge_duration_s=900.0, burst_duration_s=16.0)
        orb_res = OrbitalAvoidanceSimulator(cfg).simulate_avoidance(num_orbits=4)
        hab = compute_habitat_engineering()
        decks = compute_deck_gravity_profile(hab.major_radius_m, hab.rpm)
        th = compute_thermal_eclipse_study(hab)
        eclss = compute_eclss_waste_closure(hab)
        isru = compute_orbital_isru_scaling(hab)

        # Spacecraft & ShiftVector telemetry
        self.assertEqual(self.summary["spacecraft"]["propellant_name"], cfg.propellant_name)
        self.assertEqual(self.summary["spacecraft"]["exhaust_velocity_m_s"], cfg.exhaust_velocity_m_s)
        self.assertAlmostEqual(
            self.summary["mm_tvc_90deg_slew"]["propellant_used_g"],
            round(tvc_90.propellant_used_g, 3),
            places=3,
        )
        self.assertAlmostEqual(
            self.summary["mm_tvc_15deg_subramp"]["final_angle_deg"],
            round(tvc_15.final_angle_deg, 4),
            places=4,
        )
        self.assertAlmostEqual(
            self.summary["solar_sublimation_plenum"]["peak_pressure_kpa"],
            round(sub_res.peak_pressure_kpa, 2),
            places=2,
        )
        self.assertAlmostEqual(
            self.summary["orbital_avoidance_500km"]["miss_distance_4_orbits_km"],
            round(orb_res.final_miss_distance_km, 2),
            places=2,
        )

        # Trade study & sensitivity
        self.assertEqual(self.summary["trade_study"], [asdict(m) for m in run_trade_study(cfg)])
        self.assertEqual(self.summary["sensitivity_study"]["mm_tvc_sweep"], run_mm_tvc_sweep(cfg))
        self.assertEqual(self.summary["sensitivity_study"]["plenum_sweep"], run_plenum_sweep(cfg))
        self.assertEqual(
            self.summary["sensitivity_study"]["propellant_comparison"],
            run_propellant_comparison(cfg),
        )

        # Habitat, thermal, ECLSS, and orbital ISRU
        self.assertEqual(self.summary["aegis_torus_habitat"], asdict(hab))
        self.assertEqual(self.summary["deck_gravity_profile"], decks)
        self.assertAlmostEqual(
            self.summary["thermal_eclipse_study"]["leo_max_temp_drop_k"],
            th.leo_max_temp_drop_k,
            places=3,
        )
        self.assertEqual(
            self.summary["eclss_waste_closure"]["total_dry_waste_kg_day"],
            eclss.total_dry_waste_kg_day,
        )
        self.assertEqual(
            self.summary["eclss_waste_closure"]["crops"],
            [asdict(c) for c in eclss.crops],
        )
        self.assertEqual(
            self.summary["orbital_isru_scaling"]["earth_launch_mass_saved_pct"],
            isru.earth_launch_mass_saved_pct,
        )
        self.assertEqual(
            self.summary["orbital_isru_scaling"]["multi_settlement_scaling"],
            isru.multi_settlement_scaling,
        )


if __name__ == "__main__":
    unittest.main()
