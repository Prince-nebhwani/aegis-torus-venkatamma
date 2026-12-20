"""ShiftVector & Aegis-Torus Free-Space Settlement Physics Simulation."""

from .config import CubeSatConfig
from .habitat import (
    HabitatSummary,
    compute_deck_gravity_profile,
    compute_habitat_engineering,
    compute_radiation_curve,
    compute_radiation_dose_msv,
    compute_spoke_tension_profile,
    compute_stress_thickness_curve,
    compute_toroidal_stresses,
)
from .mm_tvc import MMTVCResult, MMTVCSimulator
from .orbital_avoidance import OrbitalAvoidanceResult, OrbitalAvoidanceSimulator
from .settlement_ops import (
    ECLSSWasteClosureResult,
    OrbitalISRUScalingResult,
    ThermalEclipseResult,
    compute_eclss_waste_closure,
    compute_orbital_isru_scaling,
    compute_thermal_eclipse_study,
)
from .sublimation import SolarSublimationSimulator, SublimationResult

__all__ = [
    "CubeSatConfig",
    "MMTVCSimulator",
    "MMTVCResult",
    "SolarSublimationSimulator",
    "SublimationResult",
    "OrbitalAvoidanceSimulator",
    "OrbitalAvoidanceResult",
    "HabitatSummary",
    "compute_habitat_engineering",
    "compute_radiation_dose_msv",
    "compute_toroidal_stresses",
    "compute_spoke_tension_profile",
    "compute_deck_gravity_profile",
    "compute_stress_thickness_curve",
    "compute_radiation_curve",
    "ThermalEclipseResult",
    "ECLSSWasteClosureResult",
    "OrbitalISRUScalingResult",
    "compute_thermal_eclipse_study",
    "compute_eclss_waste_closure",
    "compute_orbital_isru_scaling",
]
