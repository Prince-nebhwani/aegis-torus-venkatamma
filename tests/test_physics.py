"""Unit tests verifying ShiftVector physics conservation and control behavior."""

import unittest
import numpy as np

from shiftvector import (
    CubeSatConfig,
    MMTVCSimulator,
    OrbitalAvoidanceSimulator,
    SolarSublimationSimulator,
)
from shiftvector.habitat import compute_habitat_engineering


class TestShiftVectorPhysics(unittest.TestCase):
    def setUp(self) -> None:
        self.cfg = CubeSatConfig()

    def test_com_offset_calculation(self) -> None:
        # 2 kg shifted 10 cm on a 10 kg CubeSat -> 2 cm COM shift
        self.assertAlmostEqual(self.cfg.max_com_offset_m, 0.02, places=6)

    def test_mm_tvc_bang_bang_90deg_stop(self) -> None:
        sim = MMTVCSimulator(self.cfg)
        res = sim.simulate_slew(target_angle_deg=90.0)
        self.assertGreater(res.slew_duration_s, 5.0)
        self.assertLess(res.slew_duration_s, 6.5)
        self.assertAlmostEqual(res.final_angle_deg, 90.0, delta=0.5)
        self.assertAlmostEqual(res.final_angular_vel_deg_s, 0.0, delta=1e-4)

    def test_solar_sublimation_builds_pressure_and_delivers_impulse(self) -> None:
        sim = SolarSublimationSimulator(self.cfg)
        res = sim.simulate_cycle(charge_duration_s=900.0, burst_duration_s=16.0)
        self.assertAlmostEqual(res.plenum_volume_l[0], 0.20, places=2)
        self.assertAlmostEqual(res.deployed_volume_l, 4.00, places=2)
        self.assertGreater(res.peak_temperature_k, 380.0)
        self.assertGreater(res.peak_pressure_kpa, 30.0)
        self.assertGreater(res.total_impulse_n_s, 3.0)
        self.assertGreater(res.propellant_consumed_g, 3.0)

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
