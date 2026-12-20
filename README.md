# Aegis-Torus Venkatamma & ShiftVector — Free-Space Orbital Settlement & Solar-Vaporization Patrol Simulation

[![DOI](https://img.shields.io/badge/DOI-10.5281%2Fzenodo.24969401-blue)](https://doi.org/10.5281/zenodo.24969401)
[![Live Simulator](https://img.shields.io/badge/Live%20Simulator-GitHub%20Pages-brightgreen)](https://prince-nebhwani.github.io/aegis-torus-venkatamma/)
[![Proposal PDF](https://img.shields.io/badge/NSS%20Proposal-PDF-orange)](docs/ShiftVector_NSS_Space_Settlement_Proposal.pdf)

**Aegis-Torus Venkatamma & ShiftVector** is a first-principles Python simulation suite, **dual-canvas interactive browser simulator** (live rotating Aegis-Torus habitat with 6 maglev spokes, regolith shield cutaway, L5/LEO eclipse toggle, and orbiting patrol craft + 4-stage ShiftVector H₂O/ammonium carbamate propulsion loop), and 47-page engineering monograph for a **10,000-resident rotating toroidal free-space settlement at Earth–Moon L5** coupled with a **100-unit fleet of 10 kg (6U) ShiftVector patrol spacecraft** operating in **500 km LEO** and L5 orbital corridors.

> *Baseline Propellant Note:* The standalone `shiftvector-cubesat-sim` repository models solid iodine ($\text{I}_2$) as its baseline propellant, whereas this *Aegis-Torus* settlement architecture swaps to ECLSS-harvested water ($\text{H}_2\text{O}$) and solid ammonium carbamate ($\text{NH}_4\text{CO}_2\text{NH}_2$) for higher thermal exhaust velocity ($900\text{ m/s}$ and $780\text{ m/s}$), non-corrosive valve operation, and closed-loop habitat water resupply.

---

## Verified Baseline Telemetry (`results/summary.json`)

| Subsystem | Key Engineering Metrics | Verified Baseline Value |
| :--- | :--- | :--- |
| **Aegis-Torus Geometry & Gravity** | Major / Minor Radius, Spin Rate | $R = 900\text{ m}$, $r = 65\text{ m}$, $1.0\text{ rpm}$ ($1.006\ g$, $v_{\text{rim}} = 94.25\text{ m/s}$) |
| **Al-Li 2195 Pressure Hull** | Hoop / Toroidal von Mises Stress & SF | $130.0\text{ MPa}$ ($\text{SF} = 3.85$) / $\sigma_{\text{vM}} = 116.95\text{ MPa}$ ($\text{SF} = 4.28$), $342{,}959\text{ t}$ |
| **Rotational Stability (Kalpana One)** | Principal Inertia Ratio $I_{zz} / I_{xx}$ | **$1.991 > 1.2$** ($424{,}959\text{ t}$ rotating vs. $8{,}838{,}795\text{ t}$ non-rotating) |
| **Lunar Regolith Shield (ISRU)** | $2.0\text{ m}$ Sleeve Areal Density & L5 Dose | $360.0\text{ g/cm}^2$, $8{,}825{,}795\text{ t}$, **$21.80\text{ mSv/yr}$** at L5 ($4.80\text{ mSv/yr}$ in LEO) |
| **Power & Stefan-Boltzmann Thermal** | Electrical Load, GaAs Solar, Radiator Area | $120.0\text{ MW}$, $293{,}902\text{ m}^2$ solar, $155{,}242\text{ m}^2$ radiator ($295\text{ K}$, $\epsilon=0.90$) |
| **Closed-Loop ECLSS & Waste** | $\text{O}_2$, $\text{H}_2\text{O}$, 5-Crop Farm, Solid Waste | $8{,}400\text{ kg/d }\text{O}_2$, $300{,}000\text{ kg/d }\text{H}_2\text{O}$ ($98.5\%$ rec.), $250{,}000\text{ m}^2$ crops, $97.6\%$ NPK closure |
| **ShiftVector $\text{H}_2\text{O}$ Plenum** | $0.20\text{ L} \rightarrow 4.00\text{ L}$ ($20\times$ Kevlar Origami) | **$151.51\text{ kPa}$**, **$385.06\text{ K}$**, **$3.07\text{ N}\cdot\text{s}$** ($16\text{ s}$ burst); $\text{NH}_4\text{CO}_2\text{NH}_2$: $167.68\text{ kPa}$, $4.49\text{ N}\cdot\text{s}$ |
| **ShiftVector MM-TVC & Phasing** | $2\text{ kg}$ Rail ($\pm 10\text{ cm}$), $90^\circ$ Slew, 4 Orbits | **$5.635\text{ s}$** ($6.261\text{ g H}_2\text{O}$, $\omega \rightarrow 0$), **$68.05\text{ km}$** miss ($15\%$ dry mass saved) |

---

## Governing Physics Equations

| Subsystem | Governing Equations |
| :--- | :--- |
| **Artificial Gravity & Torus Stress** | $a_c = \omega^2 R$, $\quad \sigma_{\theta} = \frac{P_{\text{eq}} r}{2t}$, $\quad \sigma_{\phi,\text{inner}} = \sigma_\theta \frac{2R - r}{R - r}$, $\quad \sigma_{\text{vM}} = \sqrt{\sigma_{\phi}^2 - \sigma_\phi \sigma_\theta + \sigma_\theta^2}$ |
| **Rotational Stability (Kalpana One)** | $\frac{I_{zz,\text{rot}}}{I_{xx,\text{rot}}} > 1.2$ across Al-Li hull, interior decks, 6 radial spokes, and inner hub |
| **Radiation Attenuation & Radiators** | $D(\Sigma) = D_{\text{GCR},0} e^{-\Sigma/\lambda_{\text{GCR}}} + D_{\text{SPE},0} e^{-\Sigma/\lambda_{\text{SPE}}}$, $\quad Q = 2\epsilon\sigma A_{\text{rad}}(T_{\text{rad}}^4 - T_{\text{space}}^4)$ |
| **Solar-Thermal & Origami Plenum** | $P_{\text{abs}} = G_{\text{sun}} A_{\text{win}} \tau_{\text{ec}}\alpha\eta_{\text{th}}$, $\quad P_{\text{sat}}(T) = P_{\text{ref}}\exp\!\left[-\frac{\Delta H_{\text{sub}}}{R_s}\left(\frac{1}{T}-\frac{1}{T_{\text{ref}}}\right)\right]$, $\quad P(t) = \frac{m_{\text{gas}} R_s T}{V(P)}$ |
| **MM-TVC Torque & Slew** | $r_{\text{COM}} = \frac{m_{\text{slide}}}{M_{\text{sat}}} x_{\text{rail}}$, $\quad \vec{\tau} = \vec{r}_{\text{COM}} \times \vec{F}$, $\quad I\ddot{\theta} = \tau(t)$ with $0.20\text{ m/s}$ finite rail ramp |
| **Orbital Phasing & ISRU Leverage** | $\Delta a = \frac{2 a_0^2 v_0 \Delta v}{\mu}$, $\quad \frac{m_0}{m_f} = \exp(\Delta v / v_e)$ (Lunar ISRU saves $99.21\%$ Earth propellant overhead) |

---

## Project Structure

```text
aegis-torus-venkatamma/
├── shiftvector/
│   ├── __init__.py           # Public simulator exports
│   ├── config.py             # 6U ShiftVector, H2O/NH4CO2NH2 thermal, origami, and LEO parameters
│   ├── sublimation.py        # Stefan-Boltzmann + Clausius-Clapeyron + 20x Kevlar origami expansion
│   ├── mm_tvc.py             # Bang-bang MM-TVC with finite 0.20 m/s rail speed & sub-ramp regime
│   ├── orbital_avoidance.py  # 2D Keplerian RK4 orbit propagator (500 km LEO)
│   ├── trade_study.py        # Comparison vs. 8-thruster cold-gas RCS and Reaction Wheels
│   ├── sensitivity.py        # MM-TVC sweeps, plenum sweeps, and 4-propellant comparisons
│   ├── habitat.py            # Toroidal shell stresses, I_zz/I_xx inertia, D(Sigma), power & ECLSS
│   ├── settlement_ops.py     # LEO eclipse transient, 5-crop/waste SCWO closure, ISRU Δv scaling
│   ├── plotting.py           # Pure-Python XML-validated SVG chart & dual-panel plotter
│   └── diagrams.py           # Parameterized 2D schematics & depth-sorted 3D CAD cutaway renders
├── docs/
│   ├── build_proposal.py     # Automated single-source HTML & PDF compiler (44–48 pp, <= 24 MB)
│   ├── NSS_Settlement_Proposal.html
│   └── ShiftVector_NSS_Space_Settlement_Proposal.pdf
├── tests/
│   ├── test_physics.py       # ShiftVector & baseline habitat conservation/control unit tests
│   └── test_settlement_and_assets.py
├── experiments/
│   └── rc_validation_template.csv
├── results/                  # Generated summary.json and 17 XML-validated SVG plots/CAD renders
├── index.html                # Interactive ShiftVector + Aegis-Torus browser simulator
├── requirements.txt
└── run_simulation.py         # Main simulation & SVG/JSON export entrypoint
```

## Quick Start

```bash
pip install -r requirements.txt
python3 run_simulation.py
python3 docs/build_proposal.py
python3 -m unittest discover -s tests -v
```

To launch the interactive browser simulator locally:

```bash
python3 -m http.server 8765
# Open http://localhost:8765/
```
