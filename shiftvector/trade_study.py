"""Quantitative trade study comparing ShiftVector MM-TVC vs. RCS and Reaction Wheels."""

from dataclasses import dataclass

from .config import CubeSatConfig
from .mm_tvc import MMTVCSimulator


@dataclass(frozen=True)
class ArchitectureMetrics:
    name: str
    attitude_hardware_mass_kg: float
    nozzles_or_actuators: int
    propellant_per_90deg_slew_g: float
    deep_space_capable: bool
    high_thrust_tvc_capable: bool


def run_trade_study(base_cfg: CubeSatConfig | None = None) -> list[ArchitectureMetrics]:
    """Return comparative engineering metrics for a 10 kg (6U) CubeSat."""
    cfg = base_cfg or CubeSatConfig()
    sv_res = MMTVCSimulator(cfg).simulate_slew(target_angle_deg=90.0)
    return [
        ArchitectureMetrics(
            name="8-Thruster Cold-Gas RCS",
            attitude_hardware_mass_kg=1.80,
            nozzles_or_actuators=8,
            propellant_per_90deg_slew_g=14.5,
            deep_space_capable=True,
            high_thrust_tvc_capable=False,
        ),
        ArchitectureMetrics(
            name="3-Axis Reaction Wheels + Magnetorquers",
            attitude_hardware_mass_kg=1.15,
            nozzles_or_actuators=6,
            propellant_per_90deg_slew_g=0.0,
            deep_space_capable=False,  # Magnetorquers require Earth's B-field for desaturation
            high_thrust_tvc_capable=False,  # Saturates under 1 N off-axis main burn
        ),
        ArchitectureMetrics(
            name="ShiftVector (MM-TVC + Kevlar Origami)",
            attitude_hardware_mass_kg=0.30,  # Lead-screw rail reusing existing 2 kg battery
            nozzles_or_actuators=2,  # 1 fixed nozzle + 1 linear rail
            propellant_per_90deg_slew_g=round(sv_res.propellant_used_g, 3),
            deep_space_capable=True,
            high_thrust_tvc_capable=True,
        ),
    ]
