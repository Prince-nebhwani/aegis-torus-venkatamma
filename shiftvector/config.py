"""Configuration parameters for the 6U ShiftVector CubeSat."""

from dataclasses import dataclass


@dataclass(frozen=True)
class CubeSatConfig:
    """Physical, propulsion, and orbital parameters for the ShiftVector CubeSat."""

    # Spacecraft mass and geometry (6U CubeSat: 10 x 20 x 30 cm)
    total_mass_kg: float = 10.0
    moving_mass_kg: float = 2.0
    max_rail_offset_m: float = 0.10  # +/- 10 cm internal linear rail
    rail_speed_m_s: float = 0.20  # Finite lead-screw actuator speed (20 cm/s)
    moment_of_inertia_kg_m2: float = 0.10  # Nominal yaw/pitch inertia

    # Fixed main thruster (Water H2O vapor solar-thermal baseline; 900 m/s exhaust)
    nominal_thrust_n: float = 1.0
    exhaust_velocity_m_s: float = 900.0

    # Solar-thermal sublimation/vaporization + electrochromic shutter + origami plenum
    solar_irradiance_w_m2: float = 1361.0
    window_area_m2: float = 0.04  # 20 cm x 20 cm electrochromic panel
    window_transmittance_clear: float = 0.85
    window_transmittance_opaque: float = 0.05
    absorptivity: float = 0.90
    thermal_efficiency: float = 0.72
    propellant_name: str = "Water (H2O)"
    propellant_molar_mass_kg_mol: float = 0.018015  # H2O molar mass
    propellant_sublimation_enthalpy_j_kg: float = 2_260_000.0  # H2O latent heat
    vapor_ref_temp_k: float = 373.15  # 100 C boiling point
    vapor_ref_pressure_pa: float = 101_325.0  # 1 atm at 373.15 K
    gamma_flow_factor: float = 0.667
    plenum_folded_volume_m3: float = 2.0e-4  # 0.2 L at launch (solid H2O ice / NH4CO2NH2)
    plenum_deployed_volume_m3: float = 4.0e-3  # 4.0 L deployed origami bellows
    plenum_temperature_k: float = 380.0  # Nominal reference temperature
    initial_temp_k: float = 290.0  # Initial orbital soak temperature
    deep_space_temp_k: float = 3.0
    chamber_emissivity: float = 0.25  # Aluminized Mylar/Kevlar MLI
    chamber_heat_capacity_j_k: float = 120.0
    nozzle_discharge_coeff: float = 0.90
    nozzle_throat_area_m2: float = 3.5e-6

    # Orbital parameters (500 km circular LEO)
    earth_mu_m3_s2: float = 3.986004418e14
    earth_radius_m: float = 6_371_000.0
    orbit_altitude_m: float = 500_000.0
    phasing_burn_duration_s: float = 10.0  # 1 N * 10 s / 10 kg = 1.0 m/s
    avoidance_lead_orbits: int = 4

    @property
    def max_com_offset_m(self) -> float:
        """Maximum center-of-mass shift when moving mass is at rail limit."""
        return (self.moving_mass_kg / self.total_mass_kg) * self.max_rail_offset_m

    @property
    def orbital_radius_m(self) -> float:
        """Initial circular orbital radius from Earth's center."""
        return self.earth_radius_m + self.orbit_altitude_m
