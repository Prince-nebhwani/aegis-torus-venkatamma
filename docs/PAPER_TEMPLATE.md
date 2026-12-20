# ShiftVector: Launch-Folded Kevlar Origami Solar-Sublimation Propulsion with Moving-Mass Thrust Vector Control for 6U CubeSats

**Author:** Prince Nebhwani  
**Repository & Simulation Code:** https://github.com/Prince-nebhwani/shiftvector-cubesat-sim

---

## Abstract
*(150–200 words summarizing the launch-safety problem, the 4-stage ShiftVector architecture—solid iodine storage at 0 kPa, electrochromic solar shuttering, Kevlar-reinforced origami plenum expansion, and Moving-Mass Thrust Vector Control—and your key simulation + experimental results: 341+ kPa plenum pressurization, 5.69 s 90° bang-bang slew to ω = 0, 68.05 km 4-orbit LEO debris miss distance, and 1.5 kg hardware mass savings vs. 8-thruster RCS.)*

## 1. Introduction
- CubeSat rideshare constraints (ban on high-pressure gas tanks at launch; tight mass/volume budgets).
- Limitations of conventional 8–12 thruster RCS (valves, plumbing, leak points) and reaction wheels (saturation under main-engine burns; magnetorquer desaturation unavailable in deep space).
- Contribution of ShiftVector: unifying solid-to-gas solar-thermal accumulation, origami deployable volume, and Moving-Mass TVC (MM-TVC).

## 2. Physics & Mathematical Formulation
1. **Electrochromic Solar-Thermal Balance & Sublimation:**
   - Absorbed solar power: $P_{\text{abs}} = G_{\text{sun}} A_{\text{win}} \tau_{\text{ec}}(V) \alpha \eta_{\text{th}}$ ($G_{\text{sun}} = 1{,}361\text{ W/m}^2$).
   - Radiative cooling: $P_{\text{rad}} = \epsilon \sigma A_{\text{win}} (T^4 - T_{\text{space}}^4)$.
   - Clausius-Clapeyron vapor pressure limit: $P_{\text{sat}}(T) = P_{\text{ref}} \exp\left[-\frac{\Delta H_{\text{sub}}}{R_s}\left(\frac{1}{T} - \frac{1}{T_{\text{ref}}}\right)\right]$.
2. **Kevlar Origami Plenum Expansion:**
   - Ideal gas law with pressure-driven bellows deployment $V(P) \in [0.20\text{ L}, 4.00\text{ L}]$ ($20\times$ expansion).
3. **Moving-Mass Thrust Vector Control (MM-TVC):**
   - Center-of-Mass shift: $r_{\text{COM}} = \frac{m_{\text{slide}}}{M_{\text{sat}}} x_{\text{rail}}$.
   - Steering torque: $\vec{\tau} = \vec{r}_{\text{COM}} \times \vec{F}$, with finite lead-screw speed $v_{\text{rail}} = 0.20\text{ m/s}$ and closed-form bang-bang counter-torque braking ($\omega \to 0$).
4. **Orbital Phasing Debris Avoidance:**
   - 2D Keplerian RK4 propagation at 500 km LEO after $\Delta v = 1.0\text{ m/s}$ burn.

## 3. Simulation Results
*(Insert the generated plots from `results/*.svg` and metrics from `results/summary.json`.)*

## 4. Parametric Sensitivity & Design Margin Analysis
- **MM-TVC Sweep:** Doubling COM offset from `1.0 cm` to `2.0 cm` reduces 90° slew time from `7.948 s` to `5.635 s` and cuts propellant use by 29.1% (`14.45 g` $\rightarrow$ `10.25 g`).
- **Kevlar Origami Expansion Sweep:** `20×` (`4.00 L`) maximizes 16 s burst impulse (`4.38 N·s`) compared to `5×` (`2.49 N·s`) and `25×` (`4.13 N·s`). See `results/sensitivity_study.svg`.

## 5. Conclusion & Future Work
- Summary of mass savings (15% of spacecraft mass), deep-space applicability, and future 3D ECI SGP4 + hardware flight test.
