"""Unit tests verifying ShiftVector physics conservation and control behavior."""

from dataclasses import replace
import unittest

from shiftvector import (
    CubeSatConfig,
    MMTVCSimulator,
    OrbitalAvoidanceSimulator,
    SolarSublimationSimulator,
)
from shiftvector.habitat import compute_habitat_engineering
from shiftvector.sensitivity import run_propellant_comparison
from shiftvector.trade_study import run_trade_study


class TestShiftVectorPhysics(unittest.TestCase):
    def setUp(self) -> None:
        self.cfg = CubeSatConfig()

    def test_cubesat_config_clean_propellant_attributes(self) -> None:
        self.assertEqual(self.cfg.propellant_name, "Water (H2O)")
        self.assertAlmostEqual(self.cfg.propellant_molar_mass_kg_mol, 0.018015, places=6)
        self.assertAlmostEqual(self.cfg.propellant_sublimation_enthalpy_j_kg, 2_260_000.0, places=1)
        # Ensure zero stale iodine_* attributes or dataclass fields remain
        iodine_attrs = [name for name in dir(self.cfg) if "iodine_" in name.lower()]
        self.assertEqual(iodine_attrs, [], f"Stale iodine_* attributes found: {iodine_attrs}")
        self.assertFalse(hasattr(CubeSatConfig, "iodine_molar_mass_kg_mol"))
        self.assertFalse(hasattr(CubeSatConfig, "iodine_sublimation_enthalpy_j_kg"))

    def test_com_offset_calculation(self) -> None:
        # 2 kg shifted 10 cm on a 10 kg CubeSat -> 2 cm COM shift
        self.assertAlmostEqual(self.cfg.max_com_offset_m, 0.02, places=6)

    def test_mm_tvc_bang_bang_90deg_stop(self) -> None:
        sim = MMTVCSimulator(self.cfg)
        res = sim.simulate_slew(target_angle_deg=90.0)
        self.assertAlmostEqual(res.slew_duration_s, 5.635, places=3)
        self.assertAlmostEqual(res.final_angle_deg, 90.0, delta=0.5)
        self.assertAlmostEqual(res.final_angular_vel_deg_s, 0.0, delta=1e-4)
        self.assertAlmostEqual(res.propellant_used_g, 6.261, places=2)

    def test_mm_tvc_subramp_small_angle_slews(self) -> None:
        cases = [
            # (moving_mass_kg, max_rail_offset_m, target_angle_deg)
            (4.0, 0.15, 15.0),
            (2.0, 0.10, 15.0),
            (2.0, 0.10, 5.0),
        ]
        for moving_mass_kg, rail_m, target_deg in cases:
            with self.subTest(moving_mass_kg=moving_mass_kg, rail_m=rail_m, target_deg=target_deg):
                cfg = replace(
                    self.cfg,
                    moving_mass_kg=moving_mass_kg,
                    max_rail_offset_m=rail_m,
                )
                sim = MMTVCSimulator(cfg)
                res = sim.simulate_slew(target_angle_deg=target_deg)
                self.assertGreater(res.slew_duration_s, 0.0)
                self.assertAlmostEqual(res.final_angle_deg, target_deg, delta=0.15)
                self.assertLessEqual(max(res.angle_deg), target_deg + 0.15)
                self.assertAlmostEqual(res.final_angular_vel_deg_s, 0.0, delta=1e-4)

    def test_trade_study_matches_dynamic_mm_tvc_simulation(self) -> None:
        sv_res = MMTVCSimulator(self.cfg).simulate_slew(target_angle_deg=90.0)
        trade = run_trade_study(self.cfg)
        sv_entry = next(item for item in trade if "ShiftVector" in item.name)
        self.assertAlmostEqual(
            sv_entry.propellant_per_90deg_slew_g,
            round(sv_res.propellant_used_g, 3),
            places=3,
        )
        self.assertAlmostEqual(sv_entry.propellant_per_90deg_slew_g, 6.261, places=3)
        self.assertNotAlmostEqual(sv_entry.propellant_per_90deg_slew_g, 10.5, places=1)

        # Verify trade_study tracks CubeSatConfig changes dynamically (e.g., I2 exhaust velocity)
        cfg_i2 = replace(self.cfg, exhaust_velocity_m_s=310.0)
        sv_i2 = MMTVCSimulator(cfg_i2).simulate_slew(target_angle_deg=90.0)
        trade_i2 = run_trade_study(cfg_i2)
        sv_entry_i2 = next(item for item in trade_i2 if "ShiftVector" in item.name)
        self.assertAlmostEqual(
            sv_entry_i2.propellant_per_90deg_slew_g,
            round(sv_i2.propellant_used_g, 3),
            places=3,
        )
        self.assertGreater(sv_entry_i2.propellant_per_90deg_slew_g, 15.0)

    def test_solar_sublimation_across_four_propellants(self) -> None:
        propellant_specs = [
            # (name, molar_mass_kg_mol, dh_j_kg, ve_m_s, t_ref_k, p_ref_pa, exp_temp_k, exp_press_kpa, exp_impulse_n_s, full_deploy)
            ("Water (H2O)", 0.018015, 2_260_000.0, 900.0, 373.15, 101_325.0, 385.06, 151.51, 3.07, True),
            ("Ammonium Carbamate", 0.02602, 2_040_000.0, 780.0, 333.15, 101_325.0, 363.02, 167.68, 4.49, True),
            ("Iodine (I2)", 0.25381, 245_900.0, 310.0, 386.75, 12_100.0, 411.01, 37.97, 2.47, True),
            ("Camphor (C10H16O)", 0.15223, 341_000.0, 420.0, 482.0, 101_325.0, 428.04, 19.85, 0.29, False),
        ]
        for name, mm, dh, ve, tref, pref, exp_t, exp_p, exp_imp, full_deploy in propellant_specs:
            with self.subTest(propellant=name):
                cfg = replace(
                    self.cfg,
                    propellant_name=name,
                    propellant_molar_mass_kg_mol=mm,
                    propellant_sublimation_enthalpy_j_kg=dh,
                    exhaust_velocity_m_s=ve,
                    vapor_ref_temp_k=tref,
                    vapor_ref_pressure_pa=pref,
                )
                res = SolarSublimationSimulator(cfg).simulate_cycle(
                    charge_duration_s=900.0, burst_duration_s=16.0
                )
                self.assertAlmostEqual(res.plenum_volume_l[0], 0.20, places=2)
                if full_deploy:
                    self.assertAlmostEqual(res.deployed_volume_l, 4.00, places=2)
                else:
                    # Sub-25 kPa vapor pressure partially deploys the origami bellows
                    self.assertGreater(res.deployed_volume_l, 0.20)
                    self.assertLess(res.deployed_volume_l, 4.00)
                self.assertAlmostEqual(res.peak_temperature_k, exp_t, delta=0.05)
                self.assertAlmostEqual(res.peak_pressure_kpa, exp_p, delta=0.1)
                self.assertAlmostEqual(res.total_impulse_n_s, exp_imp, delta=0.05)
                self.assertGreater(res.propellant_consumed_g, 0.5)

        cmp_rows = run_propellant_comparison(self.cfg)
        self.assertEqual(len(cmp_rows), 4)
        self.assertEqual(
            {row["propellant"] for row in cmp_rows},
            {"Water (H2O)", "Ammonium Carbamate", "Camphor (C10H16O)", "Iodine (I2)"},
        )

    def test_orbital_avoidance_miss_distance(self) -> None:
        sim = OrbitalAvoidanceSimulator(self.cfg)
        res = sim.simulate_avoidance(num_orbits=4)
        self.assertAlmostEqual(res.delta_v_m_s, 1.0, places=4)
        self.assertGreater(res.final_miss_distance_km, 60.0)
        self.assertLess(res.final_miss_distance_km, 75.0)
        self.assertAlmostEqual(res.rcs_mass_saved_pct, 15.0, places=2)

    def test_aegis_torus_habitat_engineering(self) -> None:
        hab = compute_habitat_engineering()
        self.assertAlmostEqual(hab.artificial_gravity_g, 1.006, places=2)
        self.assertAlmostEqual(hab.shield_areal_density_g_cm2, 360.0, places=1)
        self.assertGreater(hab.safety_factor, 2.5)
        self.assertAlmostEqual(hab.total_power_mw, 120.0, places=1)


if __name__ == "__main__":
    unittest.main()
