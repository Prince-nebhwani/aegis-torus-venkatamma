# ShiftVector — Kevlar Origami Solar-Sublimation & Moving-Mass TVC CubeSat Simulation

[![DOI](https://img.shields.io/badge/DOI-10.5281%2Fzenodo.24969401-blue)](https://doi.org/10.5281/zenodo.24969401)
[![Live Simulator](https://img.shields.io/badge/Live%20Simulator-GitHub%20Pages-brightgreen)](https://prince-nebhwani.github.io/shiftvector-cubesat-sim/)

**ShiftVector** is a physics-based Python simulation and interactive browser visualizer for a **10 kg (6U) CubeSat** at **500 km Low Earth Orbit (LEO)** that replaces 8–12 attitude RCS thrusters and heavy mechanical gimbals with:

1. **Launch-Safe Solid Storage (0 kPa):** Solid iodine ($\text{I}_2$, $\Delta H_{\text{sub}} = 245.9\text{ kJ/kg}$) stored at zero pressure inside a folded **0.20 L Kevlar-reinforced origami plenum**.
2. **Electrochromic Solar Shuttering:** Electrically switchable panels ($\tau_{\text{ec}}: 5\% \leftrightarrow 85\%$) admit **$1{,}361\text{ W/m}^2$** sunlight to sublimate solid propellant, governed by Stefan-Boltzmann radiative balance and the Clausius-Clapeyron vapor pressure curve.
3. **Kevlar Origami Expansion ($20\times$):** Internal vapor pressure unfolds the Kevlar origami bellows from **0.20 L $\rightarrow$ 4.00 L** before building burst pressure for the micro-valve.
4. **Moving-Mass Thrust Vector Control (MM-TVC):** Sliding an internal **2 kg battery pack** ($\pm 10\text{ cm}$ at $0.20\text{ m/s}$) shifts the Center of Mass ($r_{\text{COM}} = \pm 2\text{ cm}$), generating $\vec{\tau} = \vec{r}_{\text{COM}} \times \vec{F}$ from a single fixed $1\text{ N}$ thruster—executing a bang-bang $90^\circ$ slew to $\omega = 0$, re-centering, and firing a $\Delta v = 1.0\text{ m/s}$ debris-avoidance burn.

---

## Governing Physics Equations

| Subsystem | Governing Equations |
| :--- | :--- |
| **Solar-Thermal Balance** | $P_{\text{abs}} = G_{\text{sun}} A_{\text{win}} \tau_{\text{ec}}(V)\alpha\eta_{\text{th}}$, $\quad P_{\text{rad}} = \epsilon\sigma A_{\text{win}}(T^4 - T_{\text{space}}^4)$ |
| **Clausius-Clapeyron Limit** | $P_{\text{sat}}(T) = P_{\text{ref}}\exp\!\left[-\frac{\Delta H_{\text{sub}}}{R_s}\left(\frac{1}{T}-\frac{1}{T_{\text{ref}}}\right)\right]$ |
| **Kevlar Origami Plenum** | $P(t) = \frac{m_{\text{gas}}(t) R_s T(t)}{V(P)}$, $\quad V \in [0.20\text{ L},\; 4.00\text{ L}]$ |
| **MM-TVC Torque & Slew** | $r_{\text{COM}} = \frac{m_{\text{slide}}}{M_{\text{sat}}} x_{\text{rail}}$, $\quad \vec{\tau} = \vec{r}_{\text{COM}} \times \vec{F}$, $\quad I\ddot{\theta} = \tau(t)$ |
| **Orbital Phasing (LEO)** | $\Delta a = \frac{2 a_0^2 v_0 \Delta v}{\mu}$, $\quad \Delta x_{\text{miss}} \approx N_{\text{orb}} v_0 \Delta T$ |

---

## Project Structure

```text
shiftvector-cubesat-sim/
├── shiftvector/
│   ├── config.py             # 6U CubeSat, thermal, Kevlar plenum, and LEO parameters
│   ├── sublimation.py        # Stefan-Boltzmann + Clausius-Clapeyron + Kevlar expansion
│   ├── mm_tvc.py             # Bang-bang MM-TVC with finite rail actuator speed
│   ├── orbital_avoidance.py  # 2D Keplerian RK4 orbit propagator
│   ├── trade_study.py        # Comparison vs. 8-thruster RCS and Reaction Wheels
│   └── plotting.py           # Standalone SVG chart generator
├── tests/
│   └── test_physics.py       # Unit tests for physics & conservation laws
├── docs/
│   └── PAPER_TEMPLATE.md     # IMRaD research paper template (Zenodo / JEI / NHSJS)
├── experiments/
│   └── rc_validation_template.csv
├── results/                  # Generated SVG plots and summary.json
├── index.html                # Interactive 4-stage browser simulator
└── run_simulation.py         # Main simulation entrypoint
```

## Quick Start

```bash
pip install -r requirements.txt
python3 run_simulation.py
python3 -m unittest discover -s tests -v
```

To launch the interactive 4-stage browser simulator locally:

```bash
python3 -m http.server 8765
# Open http://localhost:8765/
```
