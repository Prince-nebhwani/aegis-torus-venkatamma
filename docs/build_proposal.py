"""Automated single-source builder for the Aegis-Torus Venkatamma & ShiftVector NSS Proposal PDF."""

from __future__ import annotations

import hashlib
from html import escape as html_escape
import json
import re
import shutil
import subprocess
from pathlib import Path
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parent.parent
DOCS_DIR = ROOT / "docs"
RESULTS_DIR = ROOT / "results"
SUMMARY_PATH = RESULTS_DIR / "summary.json"
HTML_PATH = DOCS_DIR / "NSS_Settlement_Proposal.html"
PDF_PATH = DOCS_DIR / "ShiftVector_NSS_Space_Settlement_Proposal.pdf"
DESKTOP_PDF_PATH = Path("/home/prnce/Desktop/NSS_Submission/ShiftVector_NSS_Space_Settlement_Proposal.pdf")
CHROME_BIN = Path("/usr/bin/google-chrome")

FORBIDDEN_STRINGS = [
    "+$4.2B",
    "+$5.4B",
    "+$1.8B",
    "+$1.5B",
    "-$2.1B",
    "&minus;$2.1B",
    "$1,500/kg",
    "$13.2 trillion",
    "~$5/kg",
    "341.5 kPa",
    "10.5 g",
    "SF = 3.2",
]


def validate_svgs() -> list[str]:
    """Validate XML well-formedness of every SVG in results/."""
    validated: list[str] = []
    for svg_path in sorted(RESULTS_DIR.glob("*.svg")):
        ET.fromstring(svg_path.read_text(encoding="utf-8"))
        validated.append(svg_path.name)
    if len(validated) < 17:
        raise RuntimeError(f"Expected >= 17 SVGs in {RESULTS_DIR}, found {len(validated)}")
    return validated


def fmt_int(val: float | int) -> str:
    return f"{int(round(float(val))):,}"


def fmt_num(val: float | int, decimals: int = 2) -> str:
    return f"{float(val):,.{decimals}f}"


def build_html(summary: dict, svgs: list[str]) -> str:
    sc = summary["spacecraft"]
    tvc90 = summary["mm_tvc_90deg_slew"]
    tvc15 = summary["mm_tvc_15deg_subramp"]
    sub = summary["solar_sublimation_plenum"]
    trade = summary["trade_study"]
    sens = summary["sensitivity_study"]
    hab = summary["aegis_torus_habitat"]
    decks = summary["deck_gravity_profile"]
    therm = summary["thermal_eclipse_study"]
    eclss = summary["eclss_waste_closure"]
    isru = summary["orbital_isru_scaling"]
    orb = summary["orbital_avoidance_500km"]

    prop_h2o = next(r for r in sens["propellant_comparison"] if "Water" in r["propellant"])
    prop_carb = next(r for r in sens["propellant_comparison"] if "Carbamate" in r["propellant"])

    deck_rows = "\n".join(
        f"<tr><td>{d['deck']}</td><td>{d['radius_m']:.1f} m</td><td>{d['gravity_g']:.3f} <em>g</em></td><td>{d['tangential_speed_m_s']:.2f} m/s</td></tr>"
        for d in decks
    )

    crop_rows = "\n".join(
        f"<tr><td>{c['crop_name']}</td><td>{fmt_int(c['area_m2'])} m<sup>2</sup></td>"
        f"<td>{fmt_num(c['edible_yield_kg_day'], 1)} kg/d</td>"
        f"<td>{fmt_num(c['inedible_biomass_kg_day'], 1)} kg/d</td>"
        f"<td>{fmt_int(c['calories_kcal_day'])} kcal/d</td>"
        f"<td>{fmt_num(c['o2_produced_kg_day'], 1)} kg/d</td>"
        f"<td>{fmt_num(c['co2_fixed_kg_day'], 1)} kg/d</td></tr>"
        for c in eclss["crops"]
    )

    orb_trade_rows = "\n".join(
        f"<tr><td><strong>{o['location']}</strong></td>"
        f"<td>{fmt_int(o['altitude_or_distance_km'])} km</td>"
        f"<td>{o['earth_delta_v_km_s']:.1f} km/s</td>"
        f"<td>{o['annual_stationkeeping_dv_m_s']:.1f} m/s/yr</td>"
        f"<td>{o['eclipse_fraction_pct']:.1f}%</td>"
        f"<td>{o['debris_flux_level']}</td>"
        f"<td>{o['lagrange_stability_margin']}</td></tr>"
        for o in isru["orbital_trade"]
    )

    scaling_rows = "\n".join(
        f"<tr><td>{s['settlements']} Torus{'es' if s['settlements'] > 1 else ''}</td>"
        f"<td>{fmt_int(s['population'])}</td>"
        f"<td>{s['total_power_mw']:.1f} MW</td>"
        f"<td>{fmt_int(s['crop_area_m2'])} m<sup>2</sup></td>"
        f"<td>{fmt_int(s['cumulative_shield_mass_tons'])} t</td>"
        f"<td>{s['earth_import_mass_pct']:.2f}%</td>"
        f"<td>{s['patrol_fleet_units']} craft</td></tr>"
        for s in isru["multi_settlement_scaling"]
    )

    prop_rows = "\n".join(
        f"<tr><td><strong>{p['propellant']}</strong></td>"
        f"<td>{p['molar_mass_g_mol']:.2f}</td>"
        f"<td>{p['exhaust_velocity_m_s']:.0f} m/s</td>"
        f"<td>{p['peak_temp_k']:.2f} K</td>"
        f"<td>{p['peak_pressure_kpa']:.2f} kPa</td>"
        f"<td>{p['total_impulse_n_s']:.2f} N&middot;s</td></tr>"
        for p in sens["propellant_comparison"]
    )

    trade_rows = "\n".join(
        f"<tr><td><strong>{t['name']}</strong></td>"
        f"<td>{t['attitude_hardware_mass_kg']:.2f} kg</td>"
        f"<td>{t['nozzles_or_actuators']}</td>"
        f"<td>{t['propellant_per_90deg_slew_g']:.3f} g</td>"
        f"<td>{'Yes' if t['deep_space_capable'] else 'No'}</td>"
        f"<td>{'Yes' if t['high_thrust_tvc_capable'] else 'No'}</td></tr>"
        for t in trade
    )

    mm_sweep_rows = "\n".join(
        f"<tr><td>{r['moving_mass_kg']:.1f} kg</td>"
        f"<td>&plusmn;{r['rail_offset_cm']:.1f} cm</td>"
        f"<td>&plusmn;{r['com_offset_cm']:.2f} cm</td>"
        f"<td>{r['torque_n_m']:.3f} N&middot;m</td>"
        f"<td>{r['slew_time_s']:.3f} s</td>"
        f"<td>{r['final_angle_deg']:.2f}&deg;</td>"
        f"<td>{r['propellant_g']:.3f} g</td></tr>"
        for r in sens["mm_tvc_sweep"]
    )

    import math
    import sys
    sys.path.insert(0, str(ROOT))
    from shiftvector.habitat import compute_radiation_dose_msv, STEFAN_BOLTZMANN, REGOLITH_DENSITY_KG_M3

    # Exact inertia breakdown for Table 5B
    r_maj = float(hab["major_radius_m"])
    r_min = float(hab["minor_radius_m"])
    r_hub = float(hab["hub_radius_m"])
    h_hub = float(hab["hub_height_m"])
    m_hull_kg = float(hab["hull_mass_tons"]) * 1000.0
    m_decks_kg = float(hab["rotating_decks_eclss_mass_tons"]) * 1000.0
    m_spokes_kg = float(hab["rotating_spokes_mass_tons"]) * 1000.0
    m_hub_kg = float(hab["rotating_hub_mass_tons"]) * 1000.0
    izz_hull = m_hull_kg * (r_maj**2 + 1.5 * r_min**2)
    ixx_hull = m_hull_kg * (0.5 * r_maj**2 + 1.25 * r_min**2)
    r_deck_eff = 0.70 * r_min
    izz_decks = m_decks_kg * (r_maj**2 + 1.5 * r_deck_eff**2)
    ixx_decks = m_decks_kg * (0.5 * r_maj**2 + 1.25 * r_deck_eff**2)
    izz_spokes = m_spokes_kg * (1.0 / 3.0) * (r_maj**2 + r_maj * r_hub + r_hub**2)
    ixx_spokes = 0.5 * izz_spokes
    izz_hub = m_hub_kg * (r_hub**2)
    ixx_hub = m_hub_kg * (0.5 * r_hub**2 + (1.0 / 12.0) * h_hub**2)

    # Exact radiation depth trade rows
    s_shield = 4.0 * (math.pi**2) * r_maj * float(hab["shield_inner_radius_m"])
    rad_depth_rows = ""
    for d_m in (0.5, 1.0, 1.5, 2.0, 2.5, 3.0):
        areal, dose_l5 = compute_radiation_dose_msv(d_m, is_leo=False)
        _, dose_leo = compute_radiation_dose_msv(d_m, is_leo=True)
        mass_mt = (s_shield * d_m * REGOLITH_DENSITY_KG_M3) / 1e9
        bold = " style='font-weight:700;background:#f0f9ff;'" if abs(d_m - 2.0) < 1e-6 else ""
        rad_depth_rows += (
            f"<tr{bold}><td>{d_m:.1f} m</td><td>{areal:.1f} g/cm<sup>2</sup></td>"
            f"<td>{mass_mt:.2f}M t</td><td>{dose_l5:.2f} mSv/yr</td>"
            f"<td>{dose_leo:.2f} mSv/yr</td>"
            f"<td>{'PASS (&lt;50)' if dose_l5 < 50.0 else 'EXCEEDS'}</td></tr>\n"
        )

    # Exact radiator temperature trade rows
    rad_temp_rows = ""
    for t_k in (275, 285, 295, 305, 315, 325):
        q_w_m2 = 2.0 * 0.90 * STEFAN_BOLTZMANN * (t_k**4 - 3.0**4)
        a_m2 = (float(hab["total_power_mw"]) * 1e6) / q_w_m2
        bold = " style='font-weight:700;background:#f0f9ff;'" if t_k == 295 else ""
        rad_temp_rows += (
            f"<tr{bold}><td>{t_k} K ({t_k - 273.15:.1f} &deg;C)</td>"
            f"<td>{q_w_m2:.2f} W/m<sup>2</sup></td>"
            f"<td>{fmt_int(a_m2)} m<sup>2</sup></td></tr>\n"
        )

    # Lunar mass-driver kinematics (30 g = 294.2 m/s^2 electromagnetic track)
    md_accel_m_s2 = 30.0 * 9.80665
    md_track_km = ((float(isru["lunar_escape_dv_km_s"]) * 1000.0) ** 2) / (2.0 * md_accel_m_s2) / 1000.0
    md_avg_power_mw = (
        (float(isru["regolith_rate_tons_day"]) * 1000.0 / 86400.0)
        * float(isru["lunar_mass_driver_specific_energy_mj_kg"])
    )

    plenum_sweep_rows = "\n".join(
        f"<tr><td>{r['expansion_ratio']}&times;</td>"
        f"<td>{r['deployed_volume_l']:.2f} L</td>"
        f"<td>{r['peak_temp_k']:.2f} K</td>"
        f"<td>{r['peak_pressure_kpa']:.2f} kPa</td>"
        f"<td>{r['total_impulse_n_s']:.2f} N&middot;s</td></tr>"
        for r in sens["plenum_sweep"]
    )

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <title>Aegis-Torus Venkatamma &amp; ShiftVector — NSS Space Settlement Contest Proposal</title>
  <style>
    @page {{
      size: letter;
      margin: 0.64in 0.70in 0.66in 0.70in;
      @bottom-left {{
        content: "Aegis-Torus Venkatamma & ShiftVector | NSS Space Settlement Contest (Grade 11 Individual)";
        font-family: system-ui, -apple-system, sans-serif;
        font-size: 7.4pt;
        color: #64748b;
      }}
      @bottom-right {{
        content: "Page " counter(page) " of " counter(pages);
        font-family: system-ui, -apple-system, sans-serif;
        font-size: 7.4pt;
        color: #475569;
        font-weight: 600;
      }}
    }}
    @page :first {{
      @bottom-left {{ content: none; }}
      @bottom-right {{ content: none; }}
    }}
    * {{ box-sizing: border-box; }}
    body {{
      font-family: "Georgia", "Times New Roman", serif;
      color: #0f172a;
      font-size: 10.1pt;
      line-height: 1.46;
      margin: 0;
      padding: 0;
    }}
    .cover {{
      border: 2.5px solid #0f172a;
      padding: 34px 30px 26px;
      text-align: center;
      page-break-after: always;
      min-height: 9.55in;
      display: flex;
      flex-direction: column;
      justify-content: space-between;
    }}
    .cover .tag {{
      font-family: system-ui, -apple-system, sans-serif;
      font-size: 9.5pt;
      font-weight: 700;
      letter-spacing: 0.09em;
      text-transform: uppercase;
      color: #0369a1;
      margin-bottom: 10px;
    }}
    .cover h1 {{
      font-size: 20pt;
      line-height: 1.24;
      color: #0f172a;
      margin: 0 0 11px 0;
    }}
    .cover .subtitle {{
      font-size: 11.2pt;
      color: #334155;
      margin-bottom: 16px;
      line-height: 1.40;
    }}
    .cover .hero-fig {{
      margin: 6px auto 12px;
      width: 92%;
      border: 1px solid #cbd5e1;
      border-radius: 6px;
      overflow: hidden;
      background: #070b14;
    }}
    .cover .hero-fig img {{
      width: 100%;
      display: block;
    }}
    .cover .meta-box {{
      background: #f8fafc;
      border: 1px solid #cbd5e1;
      border-radius: 6px;
      padding: 12px 18px;
      text-align: left;
      font-family: system-ui, -apple-system, sans-serif;
      font-size: 9.0pt;
      margin: 0 auto 10px;
      width: 92%;
    }}
    .cover .meta-box div {{ margin-bottom: 4px; }}
    .page-break {{ page-break-before: always; }}
    h2 {{
      font-family: system-ui, -apple-system, sans-serif;
      font-size: 13.2pt;
      color: #0f172a;
      border-bottom: 2px solid #0284c7;
      padding-bottom: 4px;
      margin: 0 0 9px 0;
      page-break-after: avoid;
    }}
    h3 {{
      font-family: system-ui, -apple-system, sans-serif;
      font-size: 10.5pt;
      color: #1e293b;
      margin: 11px 0 4.5px 0;
      page-break-after: avoid;
    }}
    p {{ margin: 0 0 8px 0; text-align: justify; }}
    .eq {{
      background: #f8fafc;
      border-left: 3.5px solid #0284c7;
      border-top: 1px solid #e2e8f0;
      border-right: 1px solid #e2e8f0;
      border-bottom: 1px solid #e2e8f0;
      border-radius: 4px;
      padding: 6.5px 12px;
      margin: 7px 0 9px 0;
      font-family: "Cambria Math", "Times New Roman", serif;
      font-size: 9.7pt;
      text-align: center;
      page-break-inside: avoid;
    }}
    .callout {{
      background: #f0f9ff;
      border: 1px solid #bae6fd;
      border-left: 4px solid #0284c7;
      border-radius: 5px;
      padding: 8.5px 12px;
      margin: 8px 0 10px 0;
      font-size: 9.2pt;
      page-break-inside: avoid;
    }}
    table {{
      width: 100%;
      border-collapse: collapse;
      margin: 7px 0 11px 0;
      font-family: system-ui, -apple-system, sans-serif;
      font-size: 8.2pt;
      page-break-inside: avoid;
    }}
    th, td {{
      border: 1px solid #cbd5e1;
      padding: 4.5px 6.5px;
      text-align: left;
      vertical-align: top;
    }}
    th {{
      background: #f1f5f9;
      font-weight: 700;
      color: #0f172a;
    }}
    .fig {{
      margin: 9px 0 11px 0;
      text-align: center;
      page-break-inside: avoid;
    }}
    .fig img {{
      width: 96%;
      max-height: 270px;
      object-fit: contain;
      border-radius: 6px;
      border: 1px solid #cbd5e1;
      background: #070b14;
      display: block;
      margin: 0 auto;
    }}
    .fig.tall img {{
      max-height: 315px;
    }}
    .caption {{
      font-family: system-ui, -apple-system, sans-serif;
      font-size: 8.0pt;
      color: #475569;
      margin-top: 4px;
      text-align: left;
      line-height: 1.34;
    }}
    ul, ol {{ margin: 4px 0 8.5px 18px; }}
    li {{ margin-bottom: 3.5px; }}
    .toc-grid {{
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 12px;
      margin-bottom: 8px;
    }}
    .toc-list {{
      font-family: system-ui, -apple-system, sans-serif;
      font-size: 7.75pt;
      line-height: 1.26;
      margin: 0;
      padding-left: 15px;
    }}
    .toc-list li {{ margin-bottom: 2px; }}
    .fig-list {{
      font-family: system-ui, -apple-system, sans-serif;
      font-size: 7.4pt;
      line-height: 1.24;
      margin: 0;
      padding-left: 15px;
      columns: 2;
      column-gap: 14px;
    }}
    .fig-list li {{ margin-bottom: 2px; }}
    .kpi-cards {{
      display: grid;
      grid-template-columns: repeat(3, 1fr);
      gap: 7px;
      margin: 6px 0 8px 0;
      page-break-inside: avoid;
    }}
    .kpi-card {{
      background: #f8fafc;
      border: 1px solid #cbd5e1;
      border-radius: 5px;
      padding: 5.5px 8px;
      font-family: system-ui, -apple-system, sans-serif;
    }}
    .kpi-card .k {{ font-size: 7.0pt; color: #475569; text-transform: uppercase; font-weight: 700; }}
    .kpi-card .v {{ font-size: 10.6pt; color: #0369a1; font-weight: 700; margin: 1px 0; }}
    .kpi-card .s {{ font-size: 7.3pt; color: #334155; }}
    .exec-table {{ font-size: 7.75pt; margin: 6px 0 4px 0; }}
    .exec-table th, .exec-table td {{ padding: 3.5px 5.5px; }}
    .disclosure {{
      background: #fffbeb;
      border: 1px solid #fcd34d;
      border-left: 4px solid #d97706;
      border-radius: 5px;
      padding: 9px 13px;
      font-size: 8.9pt;
      margin: 8px 0 10px;
      page-break-inside: avoid;
    }}
    .refs {{ font-size: 8.3pt; line-height: 1.38; }}
    .refs p {{ margin-bottom: 4px; text-align: left; }}
    pre {{
      background: #f8fafc;
      border: 1px solid #cbd5e1;
      border-radius: 4px;
      padding: 8px 11px;
      font-size: 7.45pt;
      line-height: 1.29;
      white-space: pre-wrap;
      page-break-inside: auto;
    }}
  </style>
</head>
<body>

  <!-- ==================== PAGE 1: COVER PAGE ==================== -->
  <div class="cover">
    <div>
      <div class="tag">National Space Society &bull; Gerard K. O'Neill Space Settlement Contest</div>
      <h1>Aegis-Torus Venkatamma &amp; ShiftVector: A 10,000-Resident Free-Space L5 Settlement Protected by Launch-Folded Kevlar Origami &amp; Moving-Mass TVC Patrol Craft</h1>
      <div class="subtitle">
        Integrated First-Principles Monograph on Rotating Toroidal Structural Mechanics, Rotational Spin Stability, Deep-Space Thermal Control, Closed-Loop ECLSS &amp; Solid-Waste Recovery, Lunar Mass-Driver ISRU, and Autonomous Orbital Debris Defense
      </div>
    </div>
    <div class="hero-fig">
      <img src="../results/render_3d_aegis_torus.svg" alt="3D Isometric CAD Render of Aegis-Torus" />
    </div>
    <div>
      <div class="meta-box">
        <div><strong>Participant:</strong> Prince Nebhwani (Individual Entry)</div>
        <div><strong>Division &amp; Submission Window:</strong> Grade 11 (High School) &bull; Submitted Prior to February 15, 2027</div>
        <div><strong>Settlement Focus:</strong> Free-Space Non-Planetary / Non-Lunar Orbital Habitat at Earth&ndash;Moon L5</div>
        <div><strong>GitHub Repository:</strong> https://github.com/Prince-nebhwani/aegis-torus-venkatamma</div>
        <div><strong>Live Interactive Simulation:</strong> https://prince-nebhwani.github.io/aegis-torus-venkatamma/</div>
        <div><strong>Archived Software DOI:</strong> https://doi.org/10.5281/zenodo.24969401</div>
      </div>
      <p style="text-align:center; font-size:8.5pt; color:#475569; margin:0;">
        Single-PDF Engineering Monograph (&le; 50 Pages, &le; 24 MB) &bull; Computational Telemetry Verified via Reproducible Python Suite
      </p>
    </div>
  </div>

  <!-- ==================== PAGE 2: FRONT MATTER ==================== -->
  <div class="page-break">
    <h2>Abstract &amp; Monograph Navigation</h2>
    <p style="font-size:9.3pt; line-height:1.38;">
      <strong>Abstract:</strong> Permanent human expansion into cislunar free space requires solving two tightly coupled engineering challenges: sustaining 10,000 residents inside a radiation-shielded, rotationally stable 1.0&nbsp;<em>g</em> habitat with near-complete material closure, and deploying an affordable, launch-safe fleet of inspection and debris-deflection spacecraft that operate without heavy propellant overhead or leak-prone multi-nozzle Reaction Control Systems (RCS). This monograph presents the integrated engineering design of <strong>Aegis-Torus</strong>, a Stanford-Torus-class settlement (<em>R</em>&nbsp;=&nbsp;900&nbsp;m, <em>r</em>&nbsp;=&nbsp;65&nbsp;m, 1.0&nbsp;rpm yielding 1.006&nbsp;<em>g</em>) stationed at Earth&ndash;Moon L5 after initial 500&nbsp;km Low Earth Orbit (LEO) corridor validation. An Al-Li 2195 pressure hull ({fmt_int(hab['hull_mass_tons'])}&nbsp;t, toroidal von Mises safety factor {hab['torus_safety_factor']:.2f}) spins inside a non-rotating 2.0&nbsp;m sintered lunar-regolith sleeve (360.0&nbsp;g/cm<sup>2</sup>, {fmt_int(hab['shield_mass_tons'])}&nbsp;t, reducing L5 dose to {hab['annual_dose_msv']:.2f}&nbsp;mSv/yr), proving passive major-axis spin stability (<em>I<sub>zz</sub>/I<sub>xx</sub></em>&nbsp;=&nbsp;{hab['rotational_inertia_ratio']:.3f}&nbsp;&gt;&nbsp;1.2) per Kalpana One criteria. Closed-loop hydroponics (250,000&nbsp;m<sup>2</sup>), supercritical water oxidation (SCWO), and composting/pyrolysis recover {eclss['nutrient_closure_pct']:.1f}% of NPK mineral nutrients and 98.5% of circulating water. Orbiting patrol defense is executed by a 100-unit fleet of 10&nbsp;kg (6U) <strong>ShiftVector</strong> craft using 0&nbsp;kPa solid H<sub>2</sub>O or NH<sub>4</sub>CO<sub>2</sub>NH<sub>2</sub> vaporized via electrochromic windows into a 20&times; Kevlar origami plenum ({sub['peak_pressure_kpa']:.2f}&nbsp;kPa, {sub['peak_temperature_k']:.2f}&nbsp;K), steered by Moving-Mass Thrust Vector Control (MM-TVC: 5.635&nbsp;s 90&deg; slew, {orb['miss_distance_4_orbits_km']:.2f}&nbsp;km debris miss distance, 15.0% dry mass savings) while consuming &lt;&nbsp;{eclss['shiftvector_water_share_pct']:.4f}% of habitat water circulation.
    </p>

    <div class="toc-grid">
      <div>
        <h3 style="margin-top:6px;">Table of Contents</h3>
        <ol class="toc-list">
          <li><strong>Executive Summary &amp; Master KPI Table</strong></li>
          <li><strong>Ch. 1:</strong> Mission Context, Orbital Trade &amp; L5 Scaling</li>
          <li><strong>Ch. 2:</strong> Structural Mechanics, <em>I<sub>zz</sub>/I<sub>xx</sub></em> Stability &amp; Hub Seals</li>
          <li><strong>Ch. 3:</strong> Radiation Attenuation, 120 MW Power &amp; Thermal Transient</li>
          <li><strong>Ch. 4:</strong> Closed-Loop ECLSS, 5-Crop Farm &amp; Solid-Waste Closure</li>
          <li><strong>Ch. 5:</strong> <em>ShiftVector</em> Patrol Fleet (Origami + MM-TVC + LEO)</li>
          <li><strong>Ch. 6:</strong> Human Factors, Daily Life, Medical &amp; Emergencies</li>
          <li><strong>Ch. 7:</strong> 14-Year Construction &amp; Lunar Mass-Driver ISRU</li>
          <li><strong>Ch. 8:</strong> Resource-Export Rationale &amp; 5-Branch Governance</li>
          <li><strong>Ch. 9:</strong> FMEA Risk Matrix &amp; Computational Verification</li>
          <li><strong>Ch. 10:</strong> AI Disclosure, Citations &amp; Appendix A Telemetry</li>
        </ol>
      </div>
      <div>
        <h3 style="margin-top:6px;">List of Master Engineering Tables</h3>
        <ol class="toc-list">
          <li><strong>Table 1:</strong> Master System KPI Baseline (Aegis-Torus Venkatamma &amp; ShiftVector)</li>
          <li><strong>Table 2:</strong> Orbital Location Trade (LEO vs. GEO vs. L5)</li>
          <li><strong>Table 3:</strong> Multi-Settlement L5 Cluster Scaling (1&ndash;4 Habitats)</li>
          <li><strong>Table 4:</strong> Artificial Gravity Gradient Across Habitat Decks</li>
          <li><strong>Table 5:</strong> Rotating vs. Non-Rotating Mass &amp; Inertia Budget</li>
          <li><strong>Table 6:</strong> 120.0 MW Bottom-Up Electrical Power Allocation</li>
          <li><strong>Table 7:</strong> Thermal Control &amp; 500 km LEO Eclipse Transient</li>
          <li><strong>Table 8:</strong> 5-Crop Hydroponic Stoichiometry (250,000 m<sup>2</sup>)</li>
          <li><strong>Table 9:</strong> Solid, Human &amp; Agricultural Waste Recovery Ledger</li>
          <li><strong>Table 10:</strong> Atmospheric Composition &amp; Trace Control Limits</li>
          <li><strong>Table 11:</strong> 4-Propellant &amp; 3-Architecture ShiftVector Trade Studies</li>
          <li><strong>Table 12:</strong> MM-TVC &amp; Origami Plenum Parametric Sweeps</li>
          <li><strong>Table 13:</strong> Civic Zoning, Medical &amp; Evacuation Capacity Budgets</li>
          <li><strong>Table 14:</strong> Rocket-Equation ISRU Leverage &amp; Master Mass Budget</li>
          <li><strong>Table 15:</strong> Physical Export Streams &amp; 5-Branch Governance</li>
          <li><strong>Table 16:</strong> FMEA Risk Matrix &amp; Ground-Test Verification Plan</li>
        </ol>
      </div>
    </div>

    <h3 style="margin-top:4px;">List of Verified Engineering Figures &amp; 3D CAD Renders</h3>
    <ol class="fig-list">
      <li><strong>Fig. 1:</strong> L5 Cluster Scaling (<code>orbital_isru_scaling.svg</code>)</li>
      <li><strong>Fig. 2:</strong> 3D Exterior CAD (<code>render_3d_aegis_torus.svg</code>)</li>
      <li><strong>Fig. 3:</strong> Habitat Cross-Section (<code>aegis_torus_cross_section.svg</code>)</li>
      <li><strong>Fig. 4:</strong> Interior Deck Zoning (<code>torus_deck_layout.svg</code>)</li>
      <li><strong>Fig. 5:</strong> 3D Cutaway 0-<em>g</em> Hub (<code>render_3d_torus_cutaway_hub.svg</code>)</li>
      <li><strong>Fig. 6:</strong> Torus Stress &amp; Spokes (<code>torus_stress_gravity_profile.svg</code>)</li>
      <li><strong>Fig. 7:</strong> Radiation Shield Curve (<code>radiation_shield_curve.svg</code>)</li>
      <li><strong>Fig. 8:</strong> Thermal LEO Eclipse (<code>thermal_eclipse_transient.svg</code>)</li>
      <li><strong>Fig. 9:</strong> 3D Interior View (<code>render_3d_interior_neighborhood.svg</code>)</li>
      <li><strong>Fig. 10:</strong> 3D ShiftVector 6U (<code>render_3d_shiftvector_6u.svg</code>)</li>
      <li><strong>Fig. 11:</strong> ShiftVector Schematic (<code>shiftvector_schematic.svg</code>)</li>
      <li><strong>Fig. 12:</strong> Solar Plenum Cycle (<code>solar_sublimation_plenum.svg</code>)</li>
      <li><strong>Fig. 13:</strong> Bang-Bang MM-TVC Slew (<code>mm_tvc_slew.svg</code>)</li>
      <li><strong>Fig. 14:</strong> LEO Debris Phasing (<code>orbital_debris_avoidance.svg</code>)</li>
      <li><strong>Fig. 15:</strong> 4-Propellant Trade (<code>propellant_comparison.svg</code>)</li>
      <li><strong>Fig. 16:</strong> MM-TVC Sensitivity (<code>sensitivity_study.svg</code>)</li>
      <li><strong>Fig. 17:</strong> 14-Year Timeline (<code>construction_timeline.svg</code>)</li>
    </ol>
  </div>

  <!-- ==================== PAGE 3: 1-PAGE EXECUTIVE SUMMARY ==================== -->
  <div class="page-break">
    <h2>Executive Summary &amp; Architectural Thesis</h2>
    <p style="font-size:9.4pt; line-height:1.38;">
      Humanity's transition to permanent free-space civilization demands a coupled solution: (1) a self-sustaining, rotationally stable orbital habitat delivering Earth-normal 1.0&nbsp;<em>g</em> gravity, deep-space Galactic Cosmic Ray (GCR) shielding, and near-total material closure for 10,000 residents; and (2) a low-mass, non-toxic orbital inspection and debris-deflection spacecraft architecture that operates without heavy pressurized tanks or multi-nozzle Reaction Control Systems (RCS). <strong>Aegis-Torus Venkatamma &amp; ShiftVector</strong> integrates both systems in a single quantitative framework verified by reproducible Python physics models.
    </p>
    <div class="kpi-cards">
      <div class="kpi-card">
        <div class="k">Habitat Geometry &amp; Spin</div>
        <div class="v">R = {hab['major_radius_m']:.0f} m &bull; {hab['artificial_gravity_g']:.3f} g</div>
        <div class="s">r = {hab['minor_radius_m']:.0f} m, 1.0 rpm, {fmt_int(eclss['population'])} residents</div>
      </div>
      <div class="kpi-card">
        <div class="k">Spin Stability (Kalpana One)</div>
        <div class="v">I<sub>zz</sub> / I<sub>xx</sub> = {hab['rotational_inertia_ratio']:.3f}</div>
        <div class="s">Passive major-axis spin (&gt; 1.2 criterion)</div>
      </div>
      <div class="kpi-card">
        <div class="k">Al-Li 2195 Torus Hull</div>
        <div class="v">&sigma;<sub>vM</sub> = {hab['torus_von_mises_mpa']:.2f} MPa</div>
        <div class="s">SF = {hab['torus_safety_factor']:.2f} (cyl. SF = {hab['safety_factor']:.2f}), {fmt_int(hab['hull_mass_tons'])} t</div>
      </div>
      <div class="kpi-card">
        <div class="k">ISRU Regolith Shield</div>
        <div class="v">{hab['annual_dose_msv']:.2f} mSv/yr (L5)</div>
        <div class="s">360.0 g/cm<sup>2</sup> (2.0 m), {fmt_int(hab['shield_mass_tons'])} t</div>
      </div>
      <div class="kpi-card">
        <div class="k">ECLSS &amp; Solid Waste Closure</div>
        <div class="v">98.5% H<sub>2</sub>O &bull; {eclss['nutrient_closure_pct']:.1f}% NPK</div>
        <div class="s">250,000 m<sup>2</sup> crops, {fmt_int(eclss['calories_per_person_day'])} kcal/p/d</div>
      </div>
      <div class="kpi-card">
        <div class="k">ShiftVector 6U Patrol Fleet</div>
        <div class="v">{sub['peak_pressure_kpa']:.2f} kPa &bull; {tvc90['slew_duration_s']:.3f} s</div>
        <div class="s">H<sub>2</sub>O 900 m/s, {orb['miss_distance_4_orbits_km']:.2f} km miss, 15% mass saved</div>
      </div>
    </div>
    <h3 style="margin-top:6px;">Original Engineering Contributions</h3>
    <ul style="font-size:9.1pt; line-height:1.35; margin-bottom:6px;">
      <li><strong>Decoupled Non-Rotating Regolith Sleeve &amp; Verified Inertia Ratio:</strong> Separating the {fmt_int(hab['shield_mass_tons'])}&nbsp;t sintered lunar-regolith sleeve from the {fmt_int(hab['total_rotating_mass_tons'])}&nbsp;t rotating torus assembly via central 0-<em>g</em> hub magnetic bearings and ferrofluid seals (<em>v</em><sub>seal</sub>&nbsp;=&nbsp;{hab['hub_seal_rim_speed_m_s']:.3f}&nbsp;m/s, {hab['bearing_seal_power_mw']:.1f}&nbsp;MW) eliminates rim-bearing friction while achieving <em>I<sub>zz</sub>/I<sub>xx</sub></em>&nbsp;=&nbsp;{hab['rotational_inertia_ratio']:.3f}&nbsp;&gt;&nbsp;1.2.</li>
      <li><strong>Electrochromic Kevlar Origami &amp; Moving-Mass TVC (MM-TVC):</strong> Replacing 8&ndash;12 RCS nozzles with a 0&nbsp;kPa folded 0.20&nbsp;L Kevlar plenum (expanding 20&times; to 4.00&nbsp;L under 1,361&nbsp;W/m<sup>2</sup> solar heating) and sliding the existing 2.0&nbsp;kg battery pack &plusmn;10&nbsp;cm steers a single 1&nbsp;N thruster in {tvc90['slew_duration_s']:.3f}&nbsp;s (90.01&deg;, &omega;&nbsp;&rarr;&nbsp;0) using {tvc90['propellant_used_g']:.3f}&nbsp;g H<sub>2</sub>O.</li>
      <li><strong>Closed-Loop Propellant-Habitat Coupling:</strong> A 100-unit ShiftVector patrol fleet executes 100 daily maneuvers using only {eclss['shiftvector_fleet_h2o_kg_day']:.1f}&nbsp;kg/d of ECLSS-purified water ({eclss['shiftvector_water_share_pct']:.4f}% of daily habitat circulation), eliminating toxic hydrazine or corrosive iodine supply chains.</li>
    </ul>
    <table class="exec-table">
      <thead>
        <tr><th>Table 1: Master System KPI Baseline</th><th>Design Parameter</th><th>Computed Value</th><th>Module</th></tr>
      </thead>
      <tbody>
        <tr><td>Habitat Geometry &amp; Artificial Gravity</td><td>R = 900 m, r = 65 m, 1.0 rpm</td><td>{hab['artificial_gravity_g']:.3f} g (v<sub>rim</sub> = 94.25 m/s)</td><td><code>habitat.py</code></td></tr>
        <tr><td>Structural Hull (Al-Li 2195, 55 mm)</td><td>Combined / Torus von Mises Stress</td><td>{hab['combined_hoop_stress_mpa']:.1f} MPa (SF {hab['safety_factor']:.2f}) / {hab['torus_von_mises_mpa']:.2f} MPa (SF {hab['torus_safety_factor']:.2f})</td><td><code>habitat.py</code></td></tr>
        <tr><td>Rotational Stability (Spin vs. Transverse)</td><td>I<sub>zz</sub> = 3.394&times;10<sup>14</sup>, I<sub>xx</sub> = 1.705&times;10<sup>14</sup> kg&middot;m<sup>2</sup></td><td>I<sub>zz</sub>/I<sub>xx</sub> = {hab['rotational_inertia_ratio']:.3f} (&gt; 1.2 Kalpana One)</td><td><code>habitat.py</code></td></tr>
        <tr><td>Radiation Shielding (2.0 m Regolith)</td><td>360.0 g/cm<sup>2</sup> Areal Density</td><td>{hab['annual_dose_msv']:.2f} mSv/yr at L5 ({hab['leo_annual_dose_msv']:.2f} mSv/yr LEO)</td><td><code>habitat.py</code></td></tr>
        <tr><td>Power &amp; Stefan-Boltzmann Thermal</td><td>120.0 MW Load, 295 K Two-Sided</td><td>{fmt_int(hab['solar_array_area_m2'])} m<sup>2</sup> Solar / {fmt_int(hab['radiator_area_m2'])} m<sup>2</sup> Rad</td><td><code>settlement_ops.py</code></td></tr>
        <tr><td>Closed-Loop ECLSS &amp; Solid Waste</td><td>10,000 Residents, SCWO + Pyrolysis</td><td>{fmt_int(eclss['daily_water_circulation_kg'])} kg/d H<sub>2</sub>O, {eclss['nutrient_closure_pct']:.1f}% NPK, {eclss['waste_heat_recovered_mw']:.2f} MW</td><td><code>settlement_ops.py</code></td></tr>
        <tr><td>Lunar ISRU Mass-Driver Leverage</td><td>Earth 13.1 km/s vs. Lunar 2.38 + 0.60 km/s</td><td>{isru['earth_launch_mass_saved_pct']:.2f}% Propellant Mass Leverage Saved</td><td><code>settlement_ops.py</code></td></tr>
        <tr><td>ShiftVector H<sub>2</sub>O Plenum &amp; MM-TVC</td><td>0.20 &rarr; 4.00 L, 2 kg @ &plusmn;10 cm (0.20 m/s)</td><td>{sub['peak_pressure_kpa']:.2f} kPa, {tvc90['slew_duration_s']:.3f} s, {orb['miss_distance_4_orbits_km']:.2f} km Miss</td><td><code>sublimation.py</code> / <code>mm_tvc.py</code></td></tr>
      </tbody>
    </table>
  </div>

  <!-- ==================== CHAPTER 1 (3 PAGES) ==================== -->
  <div class="page-break">
    <h2>Chapter 1: Mission Context, Orbital Location Trade &amp; L5 Scaling</h2>
    <h3>1.1 Free-Space Non-Planetary Settlement Philosophy</h3>
    <p>
      Following Gerard K. O'Neill's foundational orbital-colony thesis [1] and NASA SP-413 [2], Aegis-Torus rejects planetary or lunar surface bases in favor of a free-space orbital settlement. Surface bases lock residents into partial gravity wells (0.165&nbsp;<em>g</em> on the Moon or 0.379&nbsp;<em>g</em> on Mars) with unknown multi-generational musculoskeletal and developmental risks, incur deep-gravity-well launch penalties for industrial exports, and restrict solar illumination to diurnal day/night cycles. By contrast, a rotating free-space torus provides continuous 1.006&nbsp;<em>g</em> Earth-normal artificial gravity, nearly uninterrupted 1,361&nbsp;W/m<sup>2</sup> solar irradiance, and frictionless zero-gravity manufacturing inside its central hub.
    </p>
    <p>
      However, any free-space infrastructure faces two coupled operational hazards: high-velocity orbital debris in Low Earth Orbit (LEO) assembly corridors and deep-space radiation plus bulk-material logistics at cislunar Lagrange points. Aegis-Torus resolves both through a phased orbital architecture: early spacecraft validation and debris-clearing patrols in 500&nbsp;km LEO using the <strong>ShiftVector</strong> fleet, paired with permanent settlement construction and expansion at the dynamically stable <strong>Earth&ndash;Moon L5</strong> point.
    </p>

    <h3>1.2 Quantitative Orbital Location Trade Study (LEO vs. GEO vs. L5)</h3>
    <p>
      Table 2 compares three candidate orbital regimes computed in <code>settlement_ops.py</code>: 500&nbsp;km circular LEO, Geostationary Orbit (GEO, 35,786&nbsp;km), and Earth&ndash;Moon L5 (384,400&nbsp;km, trailing the Moon by 60&deg;). In the restricted three-body problem [12], triangular Lagrange points L4 and L5 are linearly stable whenever the primary-secondary mass parameter &mu;&nbsp;=&nbsp;<em>M</em><sub>Moon</sub>/(<em>M</em><sub>Earth</sub>&nbsp;+&nbsp;<em>M</em><sub>Moon</sub>) satisfies Routh's criterion:
    </p>
    <div class="eq">
      &mu;<sub>Earth&ndash;Moon</sub> = 7.342&times;10<sup>22</sup> / (5.9722&times;10<sup>24</sup> + 7.342&times;10<sup>22</sup>) = <strong>{isru['em_mass_parameter_mu']:.5f}</strong> &lt; &mu;<sub>crit</sub> = &frac12;(1 &minus; &radic;(23/27)) = <strong>{isru['routh_critical_mu']:.5f}</strong> &nbsp;&rArr;&nbsp; Linearly Stable
    </div>
    <table>
      <thead>
        <tr>
          <th>Table 2: Orbital Regime</th><th>Altitude / Dist.</th><th>Earth &Delta;v</th><th>Stationkeeping</th><th>Eclipse</th><th>Debris Environment</th><th>Stability Margin</th>
        </tr>
      </thead>
      <tbody>
        {orb_trade_rows}
      </tbody>
    </table>
    <p>
      Although 500&nbsp;km LEO offers the lowest Earth-surface &Delta;<em>v</em> (9.3&nbsp;km/s), it suffers a 37.0% orbital eclipse fraction (35&nbsp;min darkness every 94.6&nbsp;min), significant residual atmospheric drag requiring ~45&nbsp;m/s/yr stationkeeping, and severe cataloged debris flux. GEO reduces eclipse fraction to 1.4% (seasonal equinoxes) but lies in a congested graveyard-adjacent corridor with high Earth &Delta;<em>v</em> (13.2&nbsp;km/s) and inclination drift. Earth&ndash;Moon L5 achieves 99.8% continuous solar availability, negligible 3.5&nbsp;m/s/yr stationkeeping, minimal debris flux, and immediate reception of lunar electromagnetic mass-driver payloads (&Delta;<em>v</em><sub>esc</sub>&nbsp;=&nbsp;2.38&nbsp;km/s, L5 capture 0.60&nbsp;km/s) [11].
    </p>
  </div>

  <div class="page-break">
    <h3>1.3 Multi-Settlement L5 Cluster Growth &amp; Industrial Amortization</h3>
    <p>
      A single 10,000-resident Aegis-Torus establishes the core industrial infrastructure—including orbital solar smelters, automated regolith-sintering gantry trusses, L5 mass-driver catcher nets, and expanded ShiftVector servicing depots—needed to replicate sister habitats in the Earth&ndash;Moon L5 Trojan corridor. Rather than projecting speculative financial returns, Table 3 models physical growth metrics across Toruses 1 through 4. As in-situ aluminum-lithium smelting and glass/composite fabrication scale up inside L5 industrial nodes, the mass fraction of high-precision avionics, optical components, and specialty pharmaceuticals imported from Earth drops from 4.50% on Torus 1 to 2.20% by Torus 4.
    </p>
    <table>
      <thead>
        <tr><th>Table 3: Cluster Stage</th><th>Residents</th><th>Solar Power</th><th>Hydroponic Area</th><th>Cumulative Regolith Shield</th><th>Earth-Import Mass Share</th><th>Patrol Fleet</th></tr>
      </thead>
      <tbody>
        {scaling_rows}
      </tbody>
    </table>
    <div class="fig tall">
      <img src="../results/orbital_isru_scaling.svg" alt="Orbital ISRU Scaling" />
      <div class="caption"><strong>Figure 1.</strong> Multi-settlement L5 cluster scaling (Toruses 1&ndash;4) showing linear population and solar capacity growth (120 MW to 480 MW) alongside declining Earth-import mass fraction (4.50% &rarr; 2.20%) as L5 industrial capacity matures. Credit: Generated via <code>shiftvector/plotting.py</code> from <code>settlement_ops.py</code>.</div>
    </div>
    <p>
      Each habitat torus maintains a minimum 15&nbsp;km physical separation within the broad L5 libration envelope so that mutual gravitational perturbations, thruster exhaust plumes, and docking approach corridors remain isolated. Inter-torus logistics are served by solar-thermal water-vapor tugs derived from scaled ShiftVector propulsion modules, transferring surplus agricultural seed stock, refined metals, and scientific personnel across low-&Delta;<em>v</em> (&lt;&nbsp;5&nbsp;m/s) co-orbital transfer trajectories.
    </p>
  </div>

  <div class="page-break">
    <h3>1.4 System Integration Overview: Habitat &amp; Patrol Fleet Coupling</h3>
    <p>
      Traditional space settlement studies treat orbital propulsion and life support as disconnected domains. In Aegis-Torus, the closed-loop life-support architecture directly feeds the 100-unit ShiftVector patrol fleet. Each 6U patrol craft stores solid water-ice (or ammonium carbamate) harvested from the settlement's potable/Sabatier water loop. At {eclss['shiftvector_fleet_h2o_kg_day']:.1f}&nbsp;kg/day across 100 maneuvers, total fleet propellant demand is {eclss['shiftvector_water_share_pct']:.4f}% of the 300,000&nbsp;kg/day habitat water cycle—eliminating toxic hydrazine and corrosive iodine logistics while securing both the LEO assembly staging corridor and L5 approach lanes.
    </p>
    <div class="callout">
      <strong>Design Heritage &amp; Contest Scope Note:</strong> In strict compliance with NSS Gerard K. O'Neill contest guidelines, all residential, agricultural, and civic spaces reside in free space (Earth&ndash;Moon L5). The lunar surface is utilized exclusively as an automated, uncrewed mass-driver quarry source for non-terrestrial regolith and structural ore, preserving the orbital focus of human habitation.
    </div>
    <div class="fig tall">
      <img src="../results/render_3d_aegis_torus.svg" alt="3D Isometric Exterior Render" />
      <div class="caption"><strong>Figure 2.</strong> Depth-sorted 3D CAD exterior cutaway render of Aegis-Torus (<em>R</em> = 900 m, <em>r</em> = 65 m), illustrating the 2.0 m non-rotating regolith sleeve cutaway revealing the Al-Li 2195 pressure hull, 6 radial maglev spokes, 0-<em>g</em> central hub, 293,902 m<sup>2</sup> GaAs solar wings, 155,242 m<sup>2</sup> thermal radiators, and orbiting ShiftVector patrol craft. Credit: <code>shiftvector/diagrams.py</code>.</div>
    </div>
  </div>

  <!-- ==================== CHAPTER 2 (6 PAGES) ==================== -->
  <div class="page-break">
    <h2>Chapter 2: Structural &amp; Rotating-Habitat Engineering</h2>
    <h3>2.1 Artificial Gravity &amp; Vestibular Coriolis Limits</h3>
    <p>
      Generating Earth-normal artificial gravity without inducing cross-coupled semicircular-canal motion sickness requires keeping rotational angular velocity &omega; below 1.0&ndash;2.0&nbsp;rpm [2]. Aegis-Torus adopts a conservative <strong>1.00&nbsp;rpm</strong> (&omega;&nbsp;=&nbsp;0.10472&nbsp;rad/s) at major radius <em>R</em>&nbsp;=&nbsp;900.0&nbsp;m, yielding a rim tangential velocity <em>v</em><sub>rim</sub>&nbsp;=&nbsp;&omega;<em>R</em>&nbsp;=&nbsp;94.25&nbsp;m/s and floor centripetal acceleration:
    </p>
    <div class="eq">
      <em>a<sub>c</sub></em> = &omega;<sup>2</sup> <em>R</em> = (2&pi; &times; 1.0 / 60)<sup>2</sup> &times; 900.0&nbsp;m = 9.8696&nbsp;m/s<sup>2</sup> = <strong>{hab['artificial_gravity_g']:.3f}&nbsp;<em>g</em></strong>
    </div>
    <p>
      Inside the <em>r</em>&nbsp;=&nbsp;65&nbsp;m minor tube (130&nbsp;m total cross-sectional span), multi-tier decks experience a gentle radial gravity gradient (Table 4). Main residential neighborhoods sit at 1.006&nbsp;<em>g</em>, upper agricultural terraces operate at 0.939&nbsp;<em>g</em> (reducing structural floor loading while retaining normal plant gravitropism), and the central docking hub transitions cleanly to microgravity (0.028&nbsp;<em>g</em> at the 25&nbsp;m rim and 0.000&nbsp;<em>g</em> along the axis).
    </p>
    <table>
      <thead>
        <tr><th>Table 4: Habitat Deck Tier</th><th>Local Radius (m)</th><th>Artificial Gravity</th><th>Tangential Speed</th></tr>
      </thead>
      <tbody>
        {deck_rows}
      </tbody>
    </table>
    <div class="fig">
      <img src="../results/aegis_torus_cross_section.svg" alt="Aegis-Torus Cross Section" />
      <div class="caption"><strong>Figure 3.</strong> Engineering cross-section of Aegis-Torus showing the 900 m major radius, 4.0 m radial clearance gap between the rotating Al-Li 2195 hull (<em>r</em> = 65 m) and non-rotating regolith shield (<em>r</em><sub>in</sub> = 69 m), central 0-<em>g</em> hub seals, and ShiftVector patrol bays. Credit: <code>shiftvector/diagrams.py</code>.</div>
    </div>
  </div>

  <div class="page-break">
    <h3>2.2 Analytical Toroidal Membrane Stress &amp; Al-Li 2195 Hull Sizing</h3>
    <p>
      Unlike a straight cylinder, a pressurized torus exhibits doubly curved shell geometry where hoop (circumferential along the major ring) and meridional (around the minor tube cross-section) membrane stresses differ between the inner and outer equators [9]. The pressure hull encloses a 101.325&nbsp;kPa sea-level nitrogen&ndash;oxygen atmosphere plus the equivalent radial centrifugal load of interior decks, soil beds, and water tanks (~2,500&nbsp;kg/m<sup>2</sup> distributed over a 0.35 lower-arc factor, giving <em>P</em><sub>cent,eq</sub>&nbsp;=&nbsp;8,635.9&nbsp;Pa and total effective internal pressure <em>P</em><sub>eq</sub>&nbsp;=&nbsp;109,961&nbsp;Pa).
    </p>
    <p>
      Constructing the hull from aerospace-grade <strong>Aluminum-Lithium 2195</strong> (&rho;&nbsp;=&nbsp;2,700&nbsp;kg/m<sup>3</sup>, yield strength &sigma;<sub>y</sub>&nbsp;=&nbsp;500.0&nbsp;MPa) at an effective rib-stiffened shell thickness <em>t</em><sub>eff</sub>&nbsp;=&nbsp;0.055&nbsp;m (55&nbsp;mm) gives an atmospheric hoop tension <em>N</em><sub>&theta;,atm</sub>&nbsp;=&nbsp;<em>P</em><sub>atm</sub><em>r</em>&nbsp;=&nbsp;{hab['atm_hoop_tension_mn_m']:.3f}&nbsp;MN/m. Evaluating both the conservative cylindrical thin-wall benchmark and the exact analytical toroidal shell solution [9]:
    </p>
    <div class="eq">
      &sigma;<sub>comb,cyl</sub> = <em>P</em><sub>eq</sub><em>r</em> / <em>t</em><sub>eff</sub> = <strong>{hab['combined_hoop_stress_mpa']:.1f}&nbsp;MPa</strong> (SF = {hab['safety_factor']:.2f}) &nbsp;|&nbsp;
      &sigma;<sub>&theta;</sub> = <em>P</em><sub>eq</sub><em>r</em> / (2<em>t</em><sub>eff</sub>) = <strong>{hab['torus_meridional_stress_mpa']:.2f}&nbsp;MPa</strong><br />
      &sigma;<sub>&phi;,inner</sub> = &sigma;<sub>&theta;</sub> (2<em>R</em> &minus; <em>r</em>)/(<em>R</em> &minus; <em>r</em>) = <strong>{hab['torus_hoop_stress_inner_mpa']:.2f}&nbsp;MPa</strong> &nbsp;&rArr;&nbsp;
      &sigma;<sub>vM</sub> = &radic;(&sigma;<sub>&phi;,in</sub><sup>2</sup> &minus; &sigma;<sub>&phi;,in</sub>&sigma;<sub>&theta;</sub> + &sigma;<sub>&theta;</sub><sup>2</sup>) = <strong>{hab['torus_von_mises_mpa']:.2f}&nbsp;MPa</strong> (<strong>SF = {hab['torus_safety_factor']:.2f}</strong>)
    </div>
    <p>
      At the outer equator, toroidal curvature lowers hoop stress to {hab['torus_hoop_stress_outer_mpa']:.2f}&nbsp;MPa. Because the maximum inner-equator von Mises equivalent stress ({hab['torus_von_mises_mpa']:.2f}&nbsp;MPa) remains well below the 500&nbsp;MPa yield threshold, the pressure hull achieves a true biaxial safety factor of <strong>{hab['torus_safety_factor']:.2f}</strong> (and 3.85 under the conservative uniaxial benchmark). Total hull surface area <em>S</em><sub>hull</sub>&nbsp;=&nbsp;4&pi;<sup>2</sup><em>Rr</em>&nbsp;=&nbsp;2,309,488&nbsp;m<sup>2</sup> yields a structural hull mass of <strong>{fmt_int(hab['hull_mass_tons'])} metric tons</strong>. A dedicated <strong>{hab['hull_to_shield_clearance_m']:.1f}&nbsp;m radial clearance gap</strong> separates the rotating hull (<em>r</em>&nbsp;=&nbsp;65.0&nbsp;m) from the non-rotating shield sleeve inner wall (<em>r</em><sub>in</sub>&nbsp;=&nbsp;{hab['shield_inner_radius_m']:.1f}&nbsp;m), accommodating thermal expansion, flexural ovalization, Whipple bumpers, and exterior robotic inspection tracks.
    </p>
    <div class="fig">
      <img src="../results/torus_deck_layout.svg" alt="Torus Deck Layout" />
      <div class="caption"><strong>Figure 4.</strong> Interior multi-deck cross-section of the 130 m diameter habitat tube showing Upper Agro-Tier (0.939 <em>g</em>), Mid Residential &amp; Civic Deck (0.973 <em>g</em>), Main Habitat Floor (1.006 <em>g</em>), Sub-Floor Utility Deck (1.020 <em>g</em>), and the 4.0 m clearance gap to the regolith shield. Credit: <code>shiftvector/diagrams.py</code>.</div>
    </div>
  </div>

  <div class="page-break">
    <h3>2.3 Rotational Stability Proof (<em>I<sub>zz</sub>/I<sub>xx</sub></em> &gt; 1.2) vs. <em>Kalpana One</em></h3>
    <p>
      As demonstrated by Globus et al. in the <em>Kalpana One</em> design study [3], any rotating space settlement containing internal fluid and damping structures is subject to polhode nutation instability if spun about an axis other than its maximum principal moment of inertia. If the spin-to-transverse inertia ratio falls below unity (or near unity, as in tall cylinders like O'Neill's Island Three), internal energy dissipation causes the habitat to tumble end-over-end unless actively stabilized. To guarantee passive major-axis spin stability with margin for structural flexibility and mobile mass shifts, <em>Kalpana One</em> establishes the design criterion <strong><em>I<sub>zz</sub> / I<sub>xx</sub></em> &gt; 1.2</strong>.
    </p>
    <p>
      We evaluate this criterion strictly across all <em>rotating</em> components of Aegis-Torus while excluding the non-rotating regolith shield sleeve, solar wings, radiators, and hub stator (Table 5). For a torus of mass <em>M</em>, major radius <em>R</em>, and minor radius <em>r</em>, the exact principal moments of inertia are <em>I<sub>zz</sub></em>&nbsp;=&nbsp;<em>M</em>(<em>R</em><sup>2</sup>&nbsp;+&nbsp;3/2&thinsp;<em>r</em><sup>2</sup>) and <em>I<sub>xx</sub></em>&nbsp;=&nbsp;<em>M</em>(1/2&thinsp;<em>R</em><sup>2</sup>&nbsp;+&nbsp;5/4&thinsp;<em>r</em><sup>2</sup>). Summing the Al-Li hull, interior decks/soil/ECLSS, 6 radial spokes (spanning <em>R</em><sub>hub</sub>&nbsp;=&nbsp;25&nbsp;m to <em>R</em>&nbsp;=&nbsp;900&nbsp;m), and the rotating inner hub cylinder:
    </p>
    <div class="eq">
      <em>I<sub>zz,rot</sub></em> = <strong>3.3939&times;10<sup>14</sup>&nbsp;kg&middot;m<sup>2</sup></strong> &nbsp;&nbsp;|&nbsp;&nbsp; <em>I<sub>xx,rot</sub></em> = <strong>1.7049&times;10<sup>14</sup>&nbsp;kg&middot;m<sup>2</sup></strong> &nbsp;&rArr;&nbsp;
      <strong><em>I<sub>zz</sub> / I<sub>xx</sub></em> = {hab['rotational_inertia_ratio']:.3f} &gt; 1.20</strong> (Passively Stable)
    </div>
    <table>
      <thead>
        <tr><th>Table 5: Subsystem Mass Component</th><th>Mass (Metric Tons)</th><th>Spin State</th><th>Contribution to Stability / Function</th></tr>
      </thead>
      <tbody>
        <tr><td>Al-Li 2195 Toroidal Pressure Hull</td><td>{fmt_int(hab['hull_mass_tons'])} t</td><td>Rotating (1.0 rpm)</td><td>Primary <em>I<sub>zz</sub></em> dominance (<em>R</em> = 900 m)</td></tr>
        <tr><td>Interior Decks, Soil, Water &amp; ECLSS</td><td>{fmt_int(hab['rotating_decks_eclss_mass_tons'])} t</td><td>Rotating (1.0 rpm)</td><td>Distributed around <em>r</em><sub>eff</sub> = 45.5 m</td></tr>
        <tr><td>6 Radial Maglev Elevator Spokes</td><td>{fmt_int(hab['rotating_spokes_mass_tons'])} t</td><td>Rotating (1.0 rpm)</td><td>1,500 t/spoke spanning 25&ndash;900 m</td></tr>
        <tr><td>Rotating Inner Hub Cylinder</td><td>{fmt_int(hab['rotating_hub_mass_tons'])} t</td><td>Rotating (1.0 rpm)</td><td><em>R</em><sub>hub</sub> = 25 m, <em>H</em> = 80 m pressure core</td></tr>
        <tr><td><strong>Total Rotating Mass</strong></td><td><strong>{fmt_int(hab['total_rotating_mass_tons'])} t</strong></td><td><strong>1.0 rpm</strong></td><td><strong><em>I<sub>zz</sub>/I<sub>xx</sub></em> = {hab['rotational_inertia_ratio']:.3f} (Passive Spin Stable)</strong></td></tr>
        <tr><td>2.0 m Sintered Lunar Regolith Sleeve</td><td>{fmt_int(hab['shield_mass_tons'])} t</td><td>Non-Rotating</td><td>360 g/cm<sup>2</sup> radiation shield (4.0 m gap)</td></tr>
        <tr><td>GaAs Solar Wings, Truss &amp; Batteries</td><td>{fmt_int(hab['non_rotating_solar_mass_tons'])} t</td><td>Non-Rotating</td><td>Continuous sun-tracking at 1,361 W/m<sup>2</sup></td></tr>
        <tr><td>Two-Sided Thermal Radiator Panels</td><td>{fmt_int(hab['non_rotating_radiator_mass_tons'])} t</td><td>Non-Rotating</td><td>Edge-on to Sun, 120 MW rejection at 295 K</td></tr>
        <tr><td>Outer Hub Stator &amp; Docking Collar</td><td>{fmt_int(hab['non_rotating_hub_stator_mass_tons'])} t</td><td>Non-Rotating</td><td>Supports regolith sleeve &amp; ShiftVector bays</td></tr>
        <tr><td><strong>Total Non-Rotating Mass</strong></td><td><strong>{fmt_int(hab['total_non_rotating_mass_tons'])} t</strong></td><td><strong>0.0 rpm</strong></td><td><strong>Excluded from spin inertia tensor</strong></td></tr>
        <tr><td><strong>Total Settlement Mass</strong></td><td><strong>{fmt_int(hab['total_settlement_mass_tons'])} t</strong></td><td><strong>Coupled at Hub</strong></td><td><strong>95.3% ISRU Regolith + 4.7% Structure/Equip.</strong></td></tr>
      </tbody>
    </table>
  </div>

  <div class="page-break">
    <h3>2.4 Rotating / Non-Rotating Hub Interface: Magnetic Bearings &amp; Ferrofluid Seals</h3>
    <p>
      Supporting the {fmt_int(hab['shield_mass_tons'])}&nbsp;t regolith sleeve directly on bearings at the 900&nbsp;m outer rim (<em>v</em><sub>rim</sub>&nbsp;=&nbsp;94.25&nbsp;m/s) would induce severe mechanical wear and gigawatt-scale parasitic drag. Instead, Aegis-Torus routes all structural loads of the non-rotating shield sleeve, solar wings, and radiators into an external truss frame anchored to the <strong>central zero-<em>g</em> hub stator</strong> at <em>R</em><sub>hub</sub>&nbsp;=&nbsp;{hab['hub_radius_m']:.0f}&nbsp;m (<em>H</em><sub>hub</sub>&nbsp;=&nbsp;{hab['hub_height_m']:.0f}&nbsp;m). Because tangential velocity scales linearly with radius, the relative rim speed at the hub seal interface drops by 36&times; to <strong><em>v</em><sub>seal</sub>&nbsp;=&nbsp;&omega;<em>R</em><sub>hub</sub>&nbsp;=&nbsp;{hab['hub_seal_rim_speed_m_s']:.3f}&nbsp;m/s</strong> (comparable to a brisk human walk).
    </p>
    <p>
      Across both axial ends of the rotating inner hub cylinder, active electromagnetic Halbach <strong>magnetic bearings</strong> maintain a non-contact 2.0&nbsp;mm radial and axial air gap (0.95&nbsp;MW active control + 0.40&nbsp;MW eddy-current losses). Atmospheric pressure containment across the rotating-to-stator airlock interface is achieved with dual-stage <strong>ferrofluid and labyrinth dynamic vacuum seals</strong> backed by scavenger pumps (0.30&nbsp;MW viscous shear + 0.15&nbsp;MW pumpback), yielding a total continuous interface power draw of <strong>{hab['bearing_seal_power_mw']:.2f}&nbsp;MW</strong> (1.5% of total plant power) and a recoverable N<sub>2</sub>/O<sub>2</sub> seal leakage rate of {hab['daily_seal_leak_n2_o2_kg']:.2f}&nbsp;kg/day.
    </p>
    <div class="fig tall">
      <img src="../results/render_3d_torus_cutaway_hub.svg" alt="3D Cutaway Hub Render" />
      <div class="caption"><strong>Figure 5.</strong> Depth-sorted 3D CAD cutaway of the central 0-<em>g</em> hub (<em>R</em><sub>hub</sub> = 25 m, <em>H</em> = 80 m), detailing the rotating inner core, dual annular ferrofluid vacuum seals (<em>v</em><sub>rim</sub> = 2.618 m/s), active Halbach magnetic bearings (1.80 MW total), non-rotating outer stator collar, and 6 radial maglev spoke roots. Credit: <code>shiftvector/diagrams.py</code>.</div>
    </div>
  </div>

  <div class="page-break">
    <h3>2.5 Radial Maglev Elevator Spokes &amp; Coriolis Transit Dynamics</h3>
    <p>
      Six pressurized structural spokes (1,500&nbsp;t each, 9,000&nbsp;t total) connect the central 0-<em>g</em> hub to the 1.006&nbsp;<em>g</em> torus rim over an 875&nbsp;m radial span. Inside each spoke, dual-track evacuated magnetic-levitation capsules transport up to 50&nbsp;t of cargo or 120 passengers at a peak radial velocity of <strong><em>v<sub>r</sub></em>&nbsp;=&nbsp;{hab['maglev_speed_m_s']:.1f}&nbsp;m/s</strong> (18&nbsp;s cruise, ~30&nbsp;s hub-to-rim trip at &le;&nbsp;0.35&nbsp;<em>g</em> longitudinal acceleration). Because an object moving radially in a rotating reference frame experiences a lateral Coriolis acceleration <strong><em>a</em><sub>Cor</sub>&nbsp;=&nbsp;2&omega;<em>v<sub>r</sub></em>&nbsp;=&nbsp;{hab['maglev_coriolis_accel_m_s2']:.2f}&nbsp;m/s<sup>2</sup></strong> (~1.07&nbsp;<em>g</em>), the maglev cars ride on tilted reaction guideways and gimballed passenger cabins so occupants perceive only a smooth vector sum of artificial gravity and longitudinal acceleration.
    </p>
    <p>
      Each spoke must also carry its own centrifugal self-weight integrated from radius <em>r</em> to <em>R</em> plus the 50&nbsp;t end-station elevator car load. Integrating &sigma;<sub>spoke</sub>(<em>r</em>)&nbsp;=&nbsp;&frac12;&rho;<sub>Al-Li</sub>&omega;<sup>2</sup>(<em>R</em><sup>2</sup>&nbsp;&minus;&nbsp;<em>r</em><sup>2</sup>)&nbsp;+&nbsp;<em>m</em><sub>car</sub>&omega;<sup>2</sup><em>R</em>/<em>A</em><sub>spoke</sub> yields a peak tensile stress at the hub root (<em>r</em>&nbsp;=&nbsp;25&nbsp;m) of only <strong>{hab['spoke_peak_tension_mpa']:.2f}&nbsp;MPa</strong>—an enormous 39&times; structural margin below Al-Li 2195 yield strength.
    </p>
    <div class="fig tall">
      <img src="../results/torus_stress_gravity_profile.svg" alt="Torus Stress Profile" />
      <div class="caption"><strong>Figure 6.</strong> Left: Combined cylindrical hoop stress, inner-equator toroidal von Mises stress (&sigma;<sub>vM</sub> = 116.95 MPa at 55 mm), and meridional stress vs. Al-Li 2195 hull thickness. Right: Radial maglev spoke tensile stress profile from the hub root (12.76 MPa at 25 m) to the outer rim (900 m). Credit: <code>shiftvector/plotting.py</code> from <code>habitat.py</code>.</div>
    </div>

    <h3>2.6 Micrometeoroid Whipple Bumpers, Fatigue &amp; Bulkhead Isolation</h3>
    <p>
      While the 2.0&nbsp;m sintered regolith sleeve stops virtually all high-speed micrometeoroids around the main torus circumference, exposed pressure conduits at the central hub, docking airlocks, and radial spoke roots incorporate dual-wall aluminum <strong>Whipple bumpers</strong> (10&nbsp;cm honeycomb standoff) capable of shock-vaporizing rocky micrometeoroids up to 1.2&nbsp;cm diameter at 20&nbsp;km/s before inner-wall penetration.
    </p>
    <ul>
      <li><strong>Segmented Pressure Bulkheads:</strong> The 5,655&nbsp;m circumference of the torus is partitioned into 12 equal sectors by reinforced pressure bulkheads every 471&nbsp;m, equipped with automated sliding blast doors that seal within 10&nbsp;seconds upon local &Delta;<em>P</em> detection, confining any depressurization event to &le;&nbsp;8.3% of total habitat volume.</li>
      <li><strong>Acoustic &amp; Strain Health Monitoring:</strong> Distributed fiber-optic Bragg grating strain sensors and piezoelectric acoustic emission arrays bonded to the Al-Li 2195 rib frames continuously monitor hoop fatigue cycles induced by diurnal agricultural watering shifts and maglev transit loads.</li>
      <li><strong>Sleeve Stationkeeping Actuators:</strong> The non-rotating regolith sleeve maintains concentric 4.0&nbsp;m radial clearance around the rotating torus via low-bandwidth magnetic damper shoes and optical laser rangefinders at the 6 spoke passage rings, preventing contact even during off-nominal docking impulses.</li>
    </ul>
    <div class="callout">
      <strong>Chapter 2 Structural Verification Summary:</strong> Across both biaxial toroidal shell theory (&sigma;<sub>vM</sub>&nbsp;=&nbsp;116.95&nbsp;MPa, SF&nbsp;=&nbsp;4.28) and Kalpana One rotational spin stability (<em>I<sub>zz</sub>/I<sub>xx</sub></em>&nbsp;=&nbsp;1.991&nbsp;&gt;&nbsp;1.2), Aegis-Torus satisfies all static, dynamic, and damage-tolerance margins using validated aerospace Al-Li 2195 metallurgy.
    </div>
  </div>

  <!-- ==================== CHAPTER 3 (4 PAGES) ==================== -->
  <div class="page-break">
    <h2>Chapter 3: Radiation Shielding, 120 MW Power &amp; Deep-Space Thermal Control</h2>
    <h3>3.1 GCR &amp; SPE Radiation Attenuation Model <em>D(&Sigma;)</em></h3>
    <p>
      Outside Earth's magnetosphere at L5, unshielded solar-minimum Galactic Cosmic Rays (GCR, ~450&nbsp;mSv/yr) and episodic Solar Particle Events (SPE, ~1,500&nbsp;mSv/yr annual equivalent) pose severe carcinogenic and neurological hazards [4]. Aegis-Torus surrounds the pressurized torus at <em>r</em><sub>in</sub>&nbsp;=&nbsp;69.0&nbsp;m with a non-rotating <strong>2.0&nbsp;m sintered lunar-regolith sleeve</strong> (&rho;&nbsp;=&nbsp;1,800&nbsp;kg/m<sup>3</sup>). Computing areal mass density &Sigma; and two-component exponential attenuation in <code>habitat.py</code>:
    </p>
    <div class="eq">
      &Sigma; = &rho; &middot; <em>d</em> = 1,800&nbsp;kg/m<sup>3</sup> &times; 2.0&nbsp;m = 3,600&nbsp;kg/m<sup>2</sup> = <strong>{hab['shield_areal_density_g_cm2']:.1f}&nbsp;g/cm<sup>2</sup></strong><br />
      <em>D</em>(&Sigma;) = 450&thinsp;<em>e</em><sup>&minus;&Sigma;/118</sup> + 1500&thinsp;<em>e</em><sup>&minus;&Sigma;/45</sup> = <strong>{hab['annual_dose_msv']:.2f}&nbsp;mSv/yr at L5</strong> &nbsp;(&lt; 50 mSv/yr NASA Limit [4]; {hab['leo_annual_dose_msv']:.2f}&nbsp;mSv/yr in LEO)
    </div>
    <p>
      At 360.0&nbsp;g/cm<sup>2</sup>, SPE protons (&lambda;<sub>SPE</sub>&nbsp;&approx;&nbsp;45&nbsp;g/cm<sup>2</sup>) are attenuated by 99.97% and heavy-ion GCR primaries are reduced below 22&nbsp;mSv/yr—comparable to terrestrial high-altitude cities and safely under NASA's 50&nbsp;mSv/yr occupational threshold. Total sleeve mass across the 2.45&times;10<sup>6</sup>&nbsp;m<sup>2</sup> outer shell is <strong>{fmt_int(hab['shield_mass_tons'])} metric tons</strong>.
    </p>
    <div class="fig tall">
      <img src="../results/radiation_shield_curve.svg" alt="Radiation Shield Curve" />
      <div class="caption"><strong>Figure 7.</strong> Left: L5 annual effective dose <em>D(&Sigma;)</em> vs. sintered lunar regolith thickness <em>d</em>, crossing the 50 mSv/yr NASA limit near 1.3 m and reaching 21.80 mSv/yr at the 2.0 m baseline. Right: Non-rotating sleeve mass scaling to 8.83M metric tons at <em>d</em> = 2.0 m. Credit: <code>shiftvector/plotting.py</code> from <code>habitat.py</code>.</div>
    </div>
  </div>

  <div class="page-break">
    <h3>3.2 Bottom-Up 120.0 MW Electrical Power Budget &amp; GaAs Solar Arrays</h3>
    <p>
      Total continuous electrical generation for the 10,000-resident settlement is sized bottom-up at <strong>{hab['total_power_mw']:.1f}&nbsp;MW</strong> (12.0&nbsp;kW<sub>e</sub> per resident, Table 6). Agricultural LED grow-lighting dominates at 52.1% (250&nbsp;W/m<sup>2</sup> PAR across 250,000&nbsp;m<sup>2</sup> of indoor hydroponic tiers), followed by residential/civic/industrial loads (30.0&nbsp;MW), closed-loop ECLSS and SCWO pumps (25.7&nbsp;MW), and hub magnetic bearings/ferrofluid seals (1.8&nbsp;MW).
    </p>
    <table>
      <thead>
        <tr><th>Table 6: Electrical Subsystem</th><th>Power (MW)</th><th>Share</th><th>Bottom-Up Engineering Basis</th></tr>
      </thead>
      <tbody>
        <tr><td>Residential, Civic &amp; Light Industry</td><td>30.0 MW</td><td>25.0%</td><td>3.0 kW/person &times; 10,000 residents</td></tr>
        <tr><td>Intensive Hydroponic LED Arrays</td><td>62.5 MW</td><td>52.1%</td><td>250 W/m<sup>2</sup> &times; 250,000 m<sup>2</sup> multi-tier crop bays</td></tr>
        <tr><td>ECLSS, Sabatier, SCWO &amp; Thermal Pumps</td><td>25.7 MW</td><td>21.4%</td><td>300,000 kg/d H<sub>2</sub>O + air/cooling loops</td></tr>
        <tr><td>Hub Magnetic Bearings &amp; Vacuum Seals</td><td>{hab['bearing_seal_power_mw']:.1f} MW</td><td>1.5%</td><td>Active EMS levitation + 2.618 m/s ferrofluid seals</td></tr>
        <tr><td><strong>Total Habitat Electrical Load</strong></td><td><strong>{hab['total_power_mw']:.1f} MW</strong></td><td><strong>100.0%</strong></td><td><strong>Supplied via 30% Triple-Junction GaAs Wings</strong></td></tr>
      </tbody>
    </table>
    <p>
      At Earth&ndash;Moon L5 solar irradiance <em>G</em><sub>sun</sub>&nbsp;=&nbsp;1,361&nbsp;W/m<sup>2</sup>, 30%-efficient triple-junction GaAs photovoltaic wings generate 408.3&nbsp;W<sub>e</sub>/m<sup>2</sup> at Beginning-of-Life (BOL) [8], requiring <strong>{fmt_int(hab['solar_array_area_m2'])}&nbsp;m<sup>2</sup></strong> nominal array area. Including a 15% End-of-Life (EOL) radiation-degradation and micrometeoroid-pitting margin expands installed wing area to <strong>{fmt_int(hab['solar_array_area_eol_m2'])}&nbsp;m<sup>2</sup></strong> (~0.346&nbsp;km<sup>2</sup>), mounted symmetrically along the non-rotating central hub mast and linked to the rotating torus via non-contact rotary inductive power couplers.
    </p>
    <h3>3.3 Stefan-Boltzmann Deep-Space Thermal Rejection &amp; MLI Heat-Leak Budget</h3>
    <p>
      In vacuum, virtually all 120.0&nbsp;MW of internal electrical work degrades to low-grade thermal energy that must be rejected solely by infrared radiation. Using two-sided ammonia/water-loop radiator panels (&epsilon;&nbsp;=&nbsp;0.90) oriented edge-on to the Sun at <em>T</em><sub>rad</sub>&nbsp;=&nbsp;{therm['nominal_radiator_temp_k']:.0f}&nbsp;K against a 3.0&nbsp;K deep-space sink [8]:
    </p>
    <div class="eq">
      <em>Q</em><sub>rad</sub> = 2&thinsp;&epsilon;&thinsp;&sigma;&thinsp;<em>A</em><sub>rad</sub>&thinsp;(<em>T</em><sub>rad</sub><sup>4</sup> &minus; <em>T</em><sub>space</sub><sup>4</sup>) &nbsp;&rArr;&nbsp;
      <em>A</em><sub>rad</sub> = 120.0&times;10<sup>6</sup> / 772.99&nbsp;W/m<sup>2</sup> = <strong>{fmt_int(therm['nominal_radiator_area_m2'])}&nbsp;m<sup>2</sup></strong>
    </div>
    <p>
      Across the 4.0&nbsp;m vacuum gap separating the 295&nbsp;K Al-Li hull from the shaded inner face of the regolith sleeve (~210&nbsp;K in deep space), aluminized Kapton multi-layer insulation (&epsilon;<sub>eff</sub>&nbsp;=&nbsp;0.015) limits parasitic radiative heat leak across the 2.31&times;10<sup>6</sup>&nbsp;m<sup>2</sup> hull to <strong>{therm['mli_heat_leak_mw']:.3f}&nbsp;MW</strong>—less than 10% of internal thermal generation, maintaining steady 297.0&nbsp;K habitat air temperature at L5 without supplemental heaters.
    </p>
  </div>

  <div class="page-break">
    <h3>3.4 500 km LEO 35-Minute Eclipse Thermal Transient Simulation</h3>
    <p>
      While the completed L5 settlement enjoys 99.8% continuous sunlight, Phase 1&ndash;3 LEO validation hardware and staging modules experience a <strong>35.0-minute Earth eclipse</strong> during every 94.6-minute orbit at 500&nbsp;km altitude. To verify thermal stability across orbital day/night transitions, <code>settlement_ops.py</code> integrates a coupled two-node thermal capacitance model (16&nbsp;GJ/K radiator coolant loop and 45&nbsp;GJ/K internal air/hull mass, 60&nbsp;MW/K heat exchanger) at 15&nbsp;s time steps across one full LEO orbit (Figure 8, Table 7).
    </p>
    <p>
      During eclipse entry (<em>t</em>&nbsp;=&nbsp;59.6&nbsp;min), agricultural LEDs dim by 50% (reducing internal heat generation from 120&nbsp;MW to 89&nbsp;MW while saving battery capacity) and active bypass valves throttle radiator coupling to 85%. Because the regolith-insulated habitat shell possesses massive thermal inertia and low MLI emissivity, bulk habitat air temperature drops by only <strong>{therm['leo_max_temp_drop_k']:.3f}&nbsp;K</strong> (from 297.0&nbsp;K to 294.3&nbsp;K), while the exposed radiator loop cools by {therm['leo_radiator_max_drop_k']:.2f}&nbsp;K before recovering during the 59.6&nbsp;min sunlit arc. Supporting a full 120&nbsp;MW load across 35&nbsp;minutes of LEO eclipse requires 70.0&nbsp;MWh nominal energy storage, or <strong>{therm['eclipse_storage_installed_mwh']:.2f}&nbsp;MWh</strong> installed (88% round-trip efficiency, 20% DoD margin).
    </p>
    <table>
      <thead>
        <tr><th>Table 7: Thermal / Eclipse Parameter</th><th>500 km LEO Staging</th><th>Earth&ndash;Moon L5 Permanent</th></tr>
      </thead>
      <tbody>
        <tr><td>Radiator Area &amp; Nominal Temp</td><td>{fmt_int(therm['nominal_radiator_area_m2'])} m<sup>2</sup> @ 295 K</td><td>{fmt_int(therm['nominal_radiator_area_m2'])} m<sup>2</sup> @ 295 K</td></tr>
        <tr><td>MLI Hull Heat Leak (&epsilon;<sub>eff</sub> = 0.015)</td><td>{therm['mli_heat_leak_mw']:.3f} MW</td><td>{therm['mli_heat_leak_mw']:.3f} MW (steady)</td></tr>
        <tr><td>Eclipse Duration / Orbit Period</td><td>{therm['leo_eclipse_duration_min']:.1f} min / 94.6 min (37%)</td><td>&lt; 0.2% seasonal penumbra</td></tr>
        <tr><td>Max Habitat Air Temp Swing (&Delta;T<sub>hab</sub>)</td><td><strong>{therm['leo_max_temp_drop_k']:.3f} K</strong> (Rad: {therm['leo_radiator_max_drop_k']:.2f} K)</td><td>&lt; 0.1 K steady-state</td></tr>
        <tr><td>Eclipse Battery Storage (Installed)</td><td>{therm['eclipse_storage_installed_mwh']:.2f} MWh ({therm['eclipse_storage_nominal_mwh']:.1f} MWh nom.)</td><td>Emergency reserve only</td></tr>
      </tbody>
    </table>
    <div class="fig">
      <img src="../results/thermal_eclipse_transient.svg" alt="Thermal Eclipse Transient" />
      <div class="caption"><strong>Figure 8.</strong> Left: Two-sided Stefan-Boltzmann radiator area vs. rejection temperature (155,242 m<sup>2</sup> at 295 K). Right: Coupled 500 km LEO 35-min eclipse transient showing habitat bulk air cooling by only 2.669 K compared against L5 steady-state 297.0 K. Credit: <code>shiftvector/plotting.py</code> from <code>settlement_ops.py</code>.</div>
    </div>

    <h3>3.5 Power Conditioning, High-Voltage Distribution &amp; Thermal Redundancy</h3>
    <p>
      Transmitting 120.0&nbsp;MW from the non-rotating central GaAs solar wings into the rotating torus rim without unacceptable resistive <em>I</em><sup>2</sup><em>R</em> losses requires stepped high-voltage distribution. Power crosses the central hub interface via non-contact rotary inductive transformers at 20&nbsp;kV AC (eliminating sliding carbon-brush arcing in vacuum), travels down all 6 radial spokes over redundant dual-circuit aluminum busbars (40&nbsp;MW capacity per spoke, allowing full habitat operation even with 2 spokes isolated for maintenance), and steps down to 480&nbsp;V three-phase and 48&nbsp;V DC at sector substations every 471&nbsp;m.
    </p>
    <ul>
      <li><strong>Thermal Loop Partitioning:</strong> Each of the 12 bulkhead-isolated torus sectors maintains an independent internal chilled-water loop (285&nbsp;K supply) coupled via plate heat exchangers to external non-toxic ammonia radiator loops on the non-rotating mast, preventing any external micrometeoroid puncture from contaminating breathing air.</li>
      <li><strong>Waste Heat Reuse:</strong> Low-grade 315&nbsp;K exhaust heat from the 62.5&nbsp;MW agricultural LEDs and 1.65&nbsp;MW SCWO waste reactors preheats greywater distillation boilers and maintains warm root-zone temperatures in the hydroponic bays before surplus heat enters the main radiator manifold.</li>
    </ul>
  </div>

  <!-- ==================== CHAPTER 4 (4 PAGES) ==================== -->
  <div class="page-break">
    <h2>Chapter 4: Closed-Loop ECLSS, 5-Crop Agriculture &amp; Full Waste Closure</h2>
    <h3>4.1 Metabolic Stoichiometry &amp; 250,000 m<sup>2</sup> Five-Crop Farm</h3>
    <p>
      A permanent 10,000-resident settlement cannot rely on terrestrial resupply of oxygen, water, or food. Using NASA crew metabolic baselines [4, 5] (0.84&nbsp;kg/person/day O<sub>2</sub> consumed, 1.00&nbsp;kg/person/day CO<sub>2</sub> exhaled, 2,800&nbsp;kcal/person/day dietary target) and NASA Kennedy Space Center controlled-environment crop productivity benchmarks [6], <code>settlement_ops.py</code> models a <strong>250,000&nbsp;m<sup>2</sup> (25.0&nbsp;m<sup>2</sup>/person)</strong> multi-tier hydroponic and aeroponic agricultural deck divided across five crop classes (Table 8).
    </p>
    <table>
      <thead>
        <tr><th>Table 8: Crop Class</th><th>Area</th><th>Edible Yield</th><th>Inedible Stover</th><th>Daily Calories</th><th>O<sub>2</sub> Produced</th><th>CO<sub>2</sub> Fixed</th></tr>
      </thead>
      <tbody>
        {crop_rows}
        <tr>
          <td><strong>Total 5-Crop Farm</strong></td>
          <td><strong>{fmt_int(eclss['total_crop_area_m2'])} m<sup>2</sup></strong></td>
          <td><strong>{fmt_num(eclss['total_edible_yield_kg_day'], 1)} kg/d</strong></td>
          <td><strong>{fmt_num(eclss['inedible_crop_biomass_kg_day'], 1)} kg/d</strong></td>
          <td><strong>{fmt_int(eclss['total_calories_kcal_day'])} kcal/d</strong></td>
          <td><strong>{fmt_num(eclss['crop_o2_produced_kg_day'], 1)} kg/d</strong></td>
          <td><strong>{fmt_num(eclss['crop_co2_fixed_kg_day'], 1)} kg/d</strong></td>
        </tr>
      </tbody>
    </table>
    <p>
      Total edible dry output reaches <strong>{fmt_num(eclss['total_edible_yield_kg_day'], 1)}&nbsp;kg/day</strong>, supplying <strong>{fmt_int(eclss['calories_per_person_day'])}&nbsp;kcal/person/day</strong> (an 8.5% caloric buffer above the 2,800&nbsp;kcal/person/day baseline). Simultaneously, net crop photosynthesis generates <strong>{fmt_num(eclss['crop_o2_produced_kg_day'], 1)}&nbsp;kg/day of O<sub>2</sub></strong>—more than double the <strong>{fmt_int(eclss['human_o2_demand_kg_day'])}&nbsp;kg/day</strong> human metabolic demand—while fixing <strong>{fmt_num(eclss['crop_co2_fixed_kg_day'], 1)}&nbsp;kg/day of CO<sub>2</sub></strong>, with surplus O<sub>2</sub> buffered by controlled biomass oxidation inside the solid-waste loop.
    </p>
    <div class="fig">
      <img src="../results/render_3d_interior_neighborhood.svg" alt="3D Interior Neighborhood" />
      <div class="caption"><strong>Figure 9.</strong> 3D perspective interior CAD render of an Aegis-Torus neighborhood sector (<em>r</em> = 65 m), displaying terraced residential housing along the 1.006 <em>g</em> curve, central freshwater canal, 250,000 m<sup>2</sup> vertical hydroponic bays, and circadian overhead LED sky-strips. Credit: <code>shiftvector/diagrams.py</code>.</div>
    </div>
  </div>

  <div class="page-break">
    <h3>4.2 Closed-Loop Water Cycle &amp; ShiftVector Propellant Margin</h3>
    <p>
      Daily total habitat water circulation—spanning drinking, hygiene, cooling loops, and agricultural evapotranspiration—equals <strong>{fmt_int(eclss['daily_water_circulation_kg'])}&nbsp;kg/day</strong> (30.0&nbsp;kg/person/day). Vapor-compression distillation, multifiltration greywater beds, and condensing humidity heat exchangers recover <strong>{eclss['water_recovery_pct']:.1f}%</strong> ({fmt_int(eclss['recovered_water_kg_day'])}&nbsp;kg/day), while Sabatier CO<sub>2</sub> reduction polishes an additional {fmt_num(eclss['sabatier_water_recovered_kg_day'], 1)}&nbsp;kg/day alongside a 1.5% lunar-polar/asteroid ice makeup reserve loop (maintaining a 0.5% operational surplus buffer of 1,500&nbsp;kg/day). Dedicated sub-floor ballast tanks store a 30-day emergency reserve of <strong>{fmt_int(eclss['reserve_water_30day_tons'])} metric tons of H<sub>2</sub>O</strong> and <strong>{fmt_num(eclss['reserve_o2_30day_tons'], 1)} metric tons of O<sub>2</sub></strong>.
    </p>
    <p>
      Crucially, refueling the entire 100-unit <strong>ShiftVector</strong> patrol fleet for 100 orbital slews and burns per day requires only <strong>{eclss['shiftvector_fleet_h2o_kg_day']:.1f}&nbsp;kg/day of H<sub>2</sub>O</strong>—representing <strong>{eclss['shiftvector_water_share_pct']:.4f}%</strong> of habitat daily water circulation, well inside normal loop variance.
    </p>

    <h3>4.3 Full Solid, Human &amp; Agricultural Waste Closure (97.6% NPK Recovery)</h3>
    <p>
      A critical failure point in many settlement proposals is treating air and water closure while ignoring solid human and agricultural waste, which otherwise accumulates thousands of tons of locked nitrogen, phosphorus, and potassium (NPK). Aegis-Torus closes the solid-nutrient loop through a dual-train <strong>Supercritical Water Oxidation (SCWO) + Thermophilic Composting / Pyrolysis</strong> plant processing <strong>{fmt_num(eclss['total_dry_waste_kg_day'], 1)}&nbsp;kg/day</strong> of dry waste (Table 9).
    </p>
    <table>
      <thead>
        <tr><th>Table 9: Solid / Nutrient Waste Stream</th><th>Daily Mass / Flux</th><th>Processing Pathway</th><th>Recovered Resource Output</th></tr>
      </thead>
      <tbody>
        <tr><td>Human Fecal Dry Solids (0.12 kg/p/d)</td><td>{fmt_num(eclss['human_fecal_dry_kg_day'], 1)} kg/d</td><td>SCWO Reactor (650 K, 25 MPa)</td><td>Sterile CO<sub>2</sub> + mineral ash + H<sub>2</sub>O</td></tr>
        <tr><td>Urine Total Solids (0.06 kg/p/d)</td><td>{fmt_num(eclss['human_urine_solids_kg_day'], 1)} kg/d</td><td>SCWO + Ammonia Stripping</td><td>Nitrates, phosphates &amp; K salts</td></tr>
        <tr><td>Greywater Biosolids &amp; Kitchen Organics</td><td>{fmt_num(eclss['greywater_organics_kg_day'], 1)} kg/d</td><td>SCWO Oxidation Train ({fmt_num(eclss['scwo_throughput_kg_day'], 1)} kg/d)</td><td>Sterile potable condensate</td></tr>
        <tr><td>Inedible Crop Biomass (Stover &amp; Husks)</td><td>{fmt_num(eclss['inedible_crop_biomass_kg_day'], 1)} kg/d</td><td>Thermophilic Compost + Biochar Pyrolysis</td><td>Humic substrate + ash leachates</td></tr>
        <tr><td><strong>Recovered Macronutrients (N / P / K)</strong></td><td><strong>{eclss['nitrogen_recovered_kg_day']:.2f} / {eclss['phosphorus_recovered_kg_day']:.2f} / {eclss['potassium_recovered_kg_day']:.2f} kg/d</strong></td><td><strong>Acid-Leach Mineral Polishing</strong></td><td><strong>{eclss['nutrient_closure_pct']:.1f}% Closed-Loop Hydroponic Feed</strong></td></tr>
        <tr><td>Exothermic Waste Heat &amp; Sabatier H<sub>2</sub>O</td><td>{eclss['waste_heat_recovered_mw']:.3f} MW / {fmt_num(eclss['sabatier_water_recovered_kg_day'], 1)} kg/d</td><td>Heat Exchanger + Sabatier Reactor</td><td>Reused in distillation &amp; crop loop</td></tr>
      </tbody>
    </table>

    <h3>4.4 Atmospheric Composition, Trace Scrubbing &amp; Microbial Biosecurity</h3>
    <p>
      To minimize fire flammability while maintaining Earth-equivalent alveolar oxygen partial pressure and acoustic voice propagation, Aegis-Torus maintains a sea-level 101.325&nbsp;kPa nitrogen&ndash;oxygen atmosphere (Table 10). Nitrogen buffer gas accounts for 79.0&nbsp;kPa, oxygen is regulated at 21.3&nbsp;kPa, and carbon dioxide is held below 500&nbsp;ppm via coupled agricultural uptake and amine-bed scrubbers. Microbial biosecurity between crop zones and residential decks is enforced via ultraviolet-C (254&nbsp;nm) water sterilization, ULPA sector filtration, and isolatable quarantine hydroponic bays.
    </p>
    <table>
      <thead>
        <tr><th>Table 10: Atmospheric Component</th><th>Nominal Partial Pressure / Limit</th><th>Closed-Loop Control Mechanism</th></tr>
      </thead>
      <tbody>
        <tr><td>Nitrogen (N<sub>2</sub> Buffer)</td><td>79.0 kPa (78.0%)</td><td>Cryogenic reserve + 18.54 kg/d hub-seal makeup loop</td></tr>
        <tr><td>Oxygen (O<sub>2</sub>)</td><td>21.3 kPa (21.0%)</td><td>5-crop photosynthesis (18,899 kg/d) + electrolysis backup</td></tr>
        <tr><td>Carbon Dioxide (CO<sub>2</sub>)</td><td>&lt; 0.05 kPa (&lt; 500 ppm)</td><td>Crop uptake (25,972 kg/d) + amine-bed + Sabatier polishing</td></tr>
        <tr><td>Water Vapor (RH 45&ndash;55%)</td><td>1.0&ndash;1.3 kPa</td><td>Condensing heat exchangers &rarr; potable/agricultural loop</td></tr>
        <tr><td>Trace VOCs, NH<sub>3</sub> &amp; CH<sub>4</sub></td><td>&lt; 1.0 ppm</td><td>Activated carbon beds + catalytic thermal oxidizers + HEPA</td></tr>
      </tbody>
    </table>
  </div>

  <!-- ==================== CHAPTER 5 (6 PAGES) ==================== -->
  <div class="page-break">
    <h2>Chapter 5: <em>ShiftVector</em> Orbital Defense &amp; Logistics Fleet</h2>
    <h3>5.1 Four-Stage Architecture &amp; Propellant Selection</h3>
    <p>
      <em>Baseline Propellant Note:</em> The standalone <code>shiftvector-cubesat-sim</code> repository models solid iodine (I<sub>2</sub>) as its baseline propellant, whereas this <em>Aegis-Torus</em> settlement architecture swaps to ECLSS-harvested water (H<sub>2</sub>O) and solid ammonium carbamate (NH<sub>4</sub>CO<sub>2</sub>NH<sub>2</sub>) for higher thermal exhaust velocity (900&nbsp;m/s and 780&nbsp;m/s), non-corrosive valve operation, and closed-loop habitat water resupply.
    </p>
    <p>
      Conventional 6U CubeSat attitude control relies either on 8&ndash;12 cold-gas RCS nozzles (adding 1.80&nbsp;kg of leak-prone plumbing and valves) or 3-axis reaction wheels paired with magnetorquers (which saturate under off-axis main-thruster burns and cannot desaturate in deep-space cislunar orbits where Earth's geomagnetic field vanishes) [8]. <strong>ShiftVector</strong> eliminates both failure modes on a 10.0&nbsp;kg (6U, 10&times;20&times;30&nbsp;cm, <em>I<sub>zz</sub></em>&nbsp;=&nbsp;0.10&nbsp;kg&middot;m<sup>2</sup>) autonomous inspection and debris-avoidance craft by coupling four mechanisms (Figures 10 &amp; 11):
    </p>
    <ol>
      <li><strong>Stage 1 &mdash; Zero-Pressure Solid Launch Storage:</strong> Frozen H<sub>2</sub>O or solid NH<sub>4</sub>CO<sub>2</sub>NH<sub>2</sub> rests at 0&nbsp;kPa inside a folded <strong>0.20&nbsp;L</strong> Kevlar-reinforced aluminized-Mylar origami plenum [10], bypassing pressurized-vessel rideshare restrictions.</li>
      <li><strong>Stage 2 &mdash; Electrochromic Solar Shuttering:</strong> Switching a 20&times;20&nbsp;cm (0.04&nbsp;m<sup>2</sup>) electrochromic window from 0&nbsp;V opaque (&tau;<sub>ec</sub>&nbsp;=&nbsp;0.05) to 5&nbsp;V transparent (&tau;<sub>ec</sub>&nbsp;=&nbsp;0.85) admits <em>G</em><sub>sun</sub>&nbsp;=&nbsp;1,361&nbsp;W/m<sup>2</sup> solar flux (&alpha;&nbsp;=&nbsp;0.90, &eta;<sub>th</sub>&nbsp;=&nbsp;0.72), heating the plenum against Stefan-Boltzmann radiative loss (&epsilon;&nbsp;=&nbsp;0.25).</li>
      <li><strong>Stage 3 &mdash; 20&times; Kevlar Origami Plenum Expansion:</strong> Once chamber temperature exceeds 310&nbsp;K, sublimation/vaporization governed by the Clausius-Clapeyron relation inflates the origami bellows 20&times; from 0.20&nbsp;L to <strong>4.00&nbsp;L</strong> before building burst pressure.</li>
      <li><strong>Stage 4 &mdash; Moving-Mass Thrust Vector Control (MM-TVC):</strong> Sliding the spacecraft's existing <strong>2.0&nbsp;kg</strong> Li-ion battery pack &plusmn;10.0&nbsp;cm along an internal lead-screw rail (<em>v</em><sub>rail</sub>&nbsp;=&nbsp;0.20&nbsp;m/s) shifts the spacecraft Center of Mass by <em>r</em><sub>COM</sub>&nbsp;=&nbsp;&plusmn;2.00&nbsp;cm, producing &tau;&nbsp;=&nbsp;0.020&nbsp;N&middot;m from a single fixed 1.0&nbsp;N thruster.</li>
    </ol>
    <div class="fig">
      <img src="../results/render_3d_shiftvector_6u.svg" alt="3D ShiftVector 6U Render" />
      <div class="caption"><strong>Figure 10.</strong> Depth-sorted 3D cutaway CAD render of the 10 kg (6U) ShiftVector patrol spacecraft illustrating the electrochromic solar window, 2.0 kg sliding battery pack on the &plusmn;10 cm lead-screw rail, 20&times; deployed Kevlar origami plenum (4.00 L), and fixed 1.0 N nozzle. Credit: <code>shiftvector/diagrams.py</code>.</div>
    </div>
  </div>

  <div class="page-break">
    <h3>5.2 Solar-Thermal Sublimation &amp; Origami Plenum Cycle</h3>
    <p>
      In <code>sublimation.py</code>, net solar heating <em>P</em><sub>abs</sub>&nbsp;&minus;&nbsp;<em>P</em><sub>rad</sub> raises chamber temperature from 290&nbsp;K (with <em>C</em><sub>ch</sub>&nbsp;=&nbsp;120&nbsp;J/K) until crossing the 310&nbsp;K vaporization threshold, after which 65% of net power drives mass sublimation &Delta;<em>m</em>/&Delta;<em>t</em> up to the Clausius-Clapeyron saturation limit <em>P</em><sub>sat</sub>(<em>T</em>) while 35% drives sensible heating:
    </p>
    <div class="eq">
      <em>P</em><sub>abs</sub> = <em>G</em><sub>sun</sub><em>A</em><sub>win</sub>&tau;<sub>ec</sub>&alpha;&eta;<sub>th</sub> &nbsp;|&nbsp;
      <em>P</em><sub>rad</sub> = &epsilon;&sigma;<em>A</em><sub>win</sub>(<em>T</em><sup>4</sup> &minus; <em>T</em><sub>space</sub><sup>4</sup>) &nbsp;|&nbsp;
      <em>P</em><sub>sat</sub>(<em>T</em>) = <em>P</em><sub>ref</sub> exp[&minus;(&Delta;<em>H</em><sub>sub</sub>/<em>R<sub>s</sub></em>)(1/<em>T</em> &minus; 1/<em>T</em><sub>ref</sub>)]
    </div>
    <p>
      Over a 900&nbsp;s sunlit charge followed by a 16&nbsp;s opaque-shuttered micro-valve burst (<em>C<sub>d</sub></em>&nbsp;=&nbsp;0.90, <em>A<sub>t</sub></em>&nbsp;=&nbsp;3.5&times;10<sup>&minus;6</sup>&nbsp;m<sup>2</sup>, &gamma;<sub>flow</sub>&nbsp;=&nbsp;0.667), the H<sub>2</sub>O baseline reaches <strong>{sub['peak_temperature_k']:.2f}&nbsp;K</strong> and <strong>{sub['peak_pressure_kpa']:.2f}&nbsp;kPa</strong> at {sub['deployed_volume_l']:.2f}&nbsp;L, delivering <strong>{sub['total_impulse_n_s']:.2f}&nbsp;N&middot;s</strong> per burst while consuming {sub['propellant_consumed_g']:.2f}&nbsp;g of water.
    </p>
    <div class="fig">
      <img src="../results/shiftvector_schematic.svg" alt="ShiftVector Schematic" />
      <div class="caption"><strong>Figure 11.</strong> Coupled four-stage functional schematic of ShiftVector from 0 kPa launch-folded storage through electrochromic solar heating, 20&times; Kevlar origami inflation, and MM-TVC slewing/phasing. Credit: <code>shiftvector/diagrams.py</code>.</div>
    </div>
    <div class="fig">
      <img src="../results/solar_sublimation_plenum.svg" alt="Solar Sublimation Curve" />
      <div class="caption"><strong>Figure 12.</strong> Simulated 900 s solar charging and 16 s burst discharge cycle for ECLSS H<sub>2</sub>O vapor, peaking at 151.51 kPa (385.06 K) inside the 4.00 L origami plenum. Credit: <code>shiftvector/plotting.py</code> from <code>sublimation.py</code>.</div>
    </div>
  </div>

  <div class="page-break">
    <h3>5.3 Bang-Bang MM-TVC Dynamics, Finite Rail Speed &amp; Debris Phasing</h3>
    <p>
      To rotate the spacecraft by target angle &theta;<sub>target</sub> with zero residual angular rate (&omega;&nbsp;&rarr;&nbsp;0), <code>mm_tvc.py</code> drives the 2.0&nbsp;kg battery from +<em>x</em><sub>eff</sub> to &minus;<em>x</em><sub>eff</sub> at finite lead-screw speed <em>v</em><sub>rail</sub>&nbsp;=&nbsp;0.20&nbsp;m/s (<em>t</em><sub>ramp</sub>&nbsp;=&nbsp;2<em>x</em><sub>eff</sub>/<em>v</em><sub>rail</sub>&nbsp;=&nbsp;1.00&nbsp;s at full &plusmn;10&nbsp;cm stroke). Because torque transitions linearly during the reversal ramp, an analytical triangular-ramp switching law governs full-stroke slews (&theta;<sub>target</sub>&nbsp;&ge;&nbsp;&theta;<sub>ramp,full</sub>&nbsp;=&nbsp;1/6&thinsp;&alpha;<sub>max</sub><em>t</em><sub>ramp</sub><sup>2</sup>):
    </p>
    <div class="eq">
      <em>r</em><sub>COM</sub> = (<em>m</em><sub>slide</sub>/<em>M</em><sub>sat</sub>)<em>x</em><sub>rail</sub> = <strong>{sc['max_com_offset_cm']:.2f}&nbsp;cm</strong> &nbsp;|&nbsp;
      <em>t</em><sub>switch</sub> = &frac12;[&minus;<em>t</em><sub>ramp</sub> + &radic;(<em>t</em><sub>ramp</sub><sup>2</sup> + 4(&theta;<sub>target</sub> &minus; &theta;<sub>ramp,full</sub>)/&alpha;<sub>max</sub>)] &nbsp;|&nbsp;
      <em>t</em><sub>slew</sub> = 2<em>t</em><sub>switch</sub> + <em>t</em><sub>ramp</sub>
    </div>
    <p>
      For the baseline 90&deg; slew, the RK2 rigid-body integrator completes rotation in <strong>{tvc90['slew_duration_s']:.3f}&nbsp;s</strong>, terminating at <strong>{tvc90['final_angle_deg']:.4f}&deg;</strong> and <strong>{tvc90['final_angular_vel_deg_s']:.1f}&deg;/s</strong> using <strong>{tvc90['propellant_used_g']:.3f}&nbsp;g</strong> of H<sub>2</sub>O (Figure 13). For small-angle slews below the full-stroke threshold (&theta;<sub>target</sub>&nbsp;&lt;&nbsp;&theta;<sub>ramp,full</sub>), <code>mm_tvc.py</code> scales the stroke smoothly to <em>x</em><sub>eff</sub>&nbsp;=&nbsp;<em>x</em><sub>rail</sub>(&theta;<sub>target</sub>/&theta;<sub>ramp,full</sub>)<sup>1/3</sup>; a 15&deg; pointing maneuver settles cleanly in <strong>{tvc15['slew_duration_s']:.3f}&nbsp;s</strong> ({tvc15['final_angle_deg']:.2f}&deg;, &omega;&nbsp;=&nbsp;0.0&deg;/s, {tvc15['propellant_used_g']:.3f}&nbsp;g H<sub>2</sub>O) with zero overshoot. Following re-centering, a 10&nbsp;s prograde burn (&Delta;<em>v</em>&nbsp;=&nbsp;1.00&nbsp;m/s) shifts the 500&nbsp;km LEO orbit semi-major axis by +1.805&nbsp;km, yielding <strong>{orb['miss_distance_4_orbits_km']:.2f}&nbsp;km</strong> debris miss distance in 4 orbits (Figure 14).
    </p>
    <div class="fig">
      <img src="../results/mm_tvc_slew.svg" alt="MM-TVC Slew" />
      <div class="caption"><strong>Figure 13.</strong> Bang-bang MM-TVC 90&deg; attitude slew telemetry with 0.20 m/s finite rail ramp, reaching 90.0114&deg; at &omega; = 0.0&deg;/s in 5.635 s using 6.261 g H<sub>2</sub>O. Credit: <code>shiftvector/plotting.py</code> from <code>mm_tvc.py</code>.</div>
    </div>
    <div class="fig">
      <img src="../results/orbital_debris_avoidance.svg" alt="Orbital Debris Avoidance" />
      <div class="caption"><strong>Figure 14.</strong> 2D Keplerian RK4 orbital phasing simulation at 500 km LEO: a 10 s (&Delta;v = 1.00 m/s) burn shifts semi-major axis by +1.805 km and orbital period by +2.233 s, producing 68.05 km miss distance over 4 orbits. Credit: <code>shiftvector/plotting.py</code> from <code>orbital_avoidance.py</code>.</div>
    </div>
  </div>

  <div class="page-break">
    <h3>5.4 Propellant, Architecture &amp; Parametric Sensitivity Trade Studies</h3>
    <p>
      To verify why ECLSS-compatible H<sub>2</sub>O and solid ammonium carbamate outperform legacy CubeSat propellants, <code>sensitivity.py</code> and <code>trade_study.py</code> benchmark all four candidates under identical 900&nbsp;s solar heating and compare ShiftVector against 8-thruster RCS and reaction wheels (Table 11, Figure 15). Ammonium carbamate achieves the highest single-burst impulse ({prop_carb['total_impulse_n_s']:.2f}&nbsp;N&middot;s at {prop_carb['peak_pressure_kpa']:.2f}&nbsp;kPa and {prop_carb['peak_temp_k']:.2f}&nbsp;K) due to rapid dissociation at 60&deg;C, while H<sub>2</sub>O achieves the highest thermal exhaust velocity ({prop_h2o['exhaust_velocity_m_s']:.0f}&nbsp;m/s) and seamless ECLSS resupply—cutting 90&deg; slew propellant mass to {tvc90['propellant_used_g']:.3f}&nbsp;g (57% lower than 8-thruster cold-gas RCS) while saving <strong>{orb['rcs_mass_saved_kg']:.1f}&nbsp;kg ({orb['rcs_mass_saved_pct']:.1f}%)</strong> of total CubeSat dry mass.
    </p>
    <table>
      <thead>
        <tr><th>Table 11A: Propellant Candidate</th><th>Molar Mass (g/mol)</th><th>Thermal <em>v<sub>e</sub></em></th><th>Peak Temp</th><th>Peak Pressure</th><th>16 s Impulse</th></tr>
      </thead>
      <tbody>
        {prop_rows}
      </tbody>
    </table>
    <table>
      <thead>
        <tr><th>Table 11B: Attitude Architecture (6U, 10 kg)</th><th>Hardware Mass</th><th>Actuators</th><th>Propellant / 90&deg;</th><th>Deep-Space</th><th>High-Thrust TVC</th></tr>
      </thead>
      <tbody>
        {trade_rows}
      </tbody>
    </table>
    <div class="fig">
      <img src="../results/propellant_comparison.svg" alt="Propellant Comparison" />
      <div class="caption"><strong>Figure 15.</strong> Comparison of H<sub>2</sub>O, NH<sub>4</sub>CO<sub>2</sub>NH<sub>2</sub>, Camphor, and I<sub>2</sub> under identical 900 s solar-charging and 16 s burst conditions. Credit: <code>shiftvector/plotting.py</code> from <code>sensitivity.py</code>.</div>
    </div>
  </div>

  <div class="page-break">
    <h3>5.5 Parametric Sensitivity &amp; Plenum Expansion Sweeps</h3>
    <p>
      Table 12 and Figure 16 quantify the trade-offs across sliding-mass magnitude (1.0&ndash;3.0&nbsp;kg), rail travel (&plusmn;5&ndash;15&nbsp;cm), and Kevlar origami expansion ratio (5&times;&ndash;25&times;). Increasing expansion ratio from 5&times; (1.0&nbsp;L) to 20&times; (4.0&nbsp;L) lowers peak plenum pressure from 310.49&nbsp;kPa to 151.51&nbsp;kPa—reducing Kevlar fabric membrane stress by half—while more than doubling total burst impulse from 1.48&nbsp;N&middot;s to 3.07&nbsp;N&middot;s because lower vapor partial pressure permits sustained vaporization below <em>P</em><sub>sat</sub>(<em>T</em>). Similarly, shifting from a 1.0&nbsp;kg to 2.0&nbsp;kg moving battery cuts 90&deg; slew duration and propellant consumption by 29.1% (7.948&nbsp;s &rarr; 5.635&nbsp;s).
    </p>
    <table>
      <thead>
        <tr><th>Table 12A: Moving Mass</th><th>Rail Stroke</th><th>COM Shift</th><th>Torque</th><th>Slew Time</th><th>Final Angle</th><th>H<sub>2</sub>O Used</th></tr>
      </thead>
      <tbody>
        {mm_sweep_rows}
      </tbody>
    </table>
    <table>
      <thead>
        <tr><th>Table 12B: Expansion Ratio</th><th>Deployed Volume</th><th>Peak Temp</th><th>Peak Pressure</th><th>16 s Burst Impulse</th></tr>
      </thead>
      <tbody>
        {plenum_sweep_rows}
      </tbody>
    </table>
    <div class="fig">
      <img src="../results/sensitivity_study.svg" alt="Sensitivity Study" />
      <div class="caption"><strong>Figure 16.</strong> Parametric sensitivity of 90&deg; bang-bang MM-TVC slew duration across moving battery masses from 1.0 to 3.5 kg at &plusmn;10 cm rail offset. Credit: <code>shiftvector/plotting.py</code> from <code>sensitivity.py</code>.</div>
    </div>
  </div>

  <!-- ==================== CHAPTER 6 (3 PAGES) ==================== -->
  <div class="page-break">
    <h2>Chapter 6: Human Factors, Daily Life, Medical Care &amp; Emergencies</h2>
    <h3>6.1 Circadian Architecture, Neighborhood Zoning &amp; Acoustic Control</h3>
    <p>
      Sustaining psychological and physiological health across 10,000 permanent residents requires designing Aegis-Torus as a livable civic community rather than a utilitarian spacecraft. The 5,655&nbsp;m ring circumference is organized into 12 neighborhoods (471&nbsp;m long each, ~833 residents per neighborhood) separated by acoustic-damped sector bulkheads and linked by pedestrian greenways and electric rim trams. Along the Main Habitat Floor (1.006&nbsp;<em>g</em>) and Mid Residential Deck (0.973&nbsp;<em>g</em>), terraced timber-composite and regolith-tile apartments step upward along the curved walls (Figure 9), maintaining ~350&nbsp;m visual sightlines across a central freshwater canal and 40,000&nbsp;m<sup>2</sup> of public parkland.
    </p>
    <table>
      <thead>
        <tr><th>Table 13A: Civic &amp; Architectural Zone</th><th>Allocated Area / Capacity</th><th>Deck &amp; Gravity</th><th>Environmental &amp; Human-Factors Standard</th></tr>
      </thead>
      <tbody>
        <tr><td>Residential Terraced Apartments</td><td>360,000 m<sup>2</sup> (36 m<sup>2</sup>/person private)</td><td>Main &amp; Mid (1.006 / 0.973 <em>g</em>)</td><td>&le; 42 dBA acoustic ceiling; circadian 2,200&ndash;5,800 K LEDs</td></tr>
        <tr><td>Civic Commons, Schools &amp; Parkland</td><td>310,000 m<sup>2</sup> (31 m<sup>2</sup>/person civic)</td><td>Main Floor (1.006 <em>g</em>)</td><td>40,000 m<sup>2</sup> greenspace + 5.65 km central freshwater canal</td></tr>
        <tr><td>200-Bed Variable-<em>g</em> Medical Center</td><td>18,000 m<sup>2</sup> (20 beds / 1,000 res.)</td><td>Mid Deck (0.973 <em>g</em>)</td><td>0.2&ndash;1.5 <em>g</em> recovery centrifuge + trauma/surgical suites</td></tr>
        <tr><td>Zero-<em>g</em> Hub Recreation &amp; Sports Dome</td><td>39,270 m<sup>3</sup> pressurized volume</td><td>Hub (0.000&ndash;0.028 <em>g</em>)</td><td>30 s maglev transit; 0-<em>g</em> athletics &amp; fabrication labs</td></tr>
      </tbody>
    </table>

    <h3>6.2 Zero-<em>g</em> Hub Recreation, Education &amp; Civic Culture</h3>
    <p>
      Because the central hub (<em>R</em><sub>hub</sub>&nbsp;=&nbsp;25&nbsp;m, <em>H</em>&nbsp;=&nbsp;80&nbsp;m) transitions smoothly to 0.00&ndash;0.028&nbsp;<em>g</em>, it serves as both the orbital port and a signature cultural venue. Residents travel 30&nbsp;seconds up any of the 6 maglev spokes for zero-gravity handball, three-dimensional gymnastics, human-powered ornithopter flight, and low-gravity aquatic domes. Education spans K&ndash;12 academies paired with university-affiliated orbital apprenticeships in closed-loop hydroponics, regolith sintering, medical physics, and autonomous ShiftVector flight operations, ensuring every generation maintains the technical literacy required to operate a closed-loop habitat.
    </p>
  </div>

  <div class="page-break">
    <h3>6.3 Long-Duration Health Countermeasures &amp; Four-Tier Emergency Protocols</h3>
    <p>
      Maintaining 1.006&nbsp;<em>g</em> continuously across living and working decks eliminates the bone demineralization, cephalad fluid shift, and spaceflight-associated neuro-ocular syndrome observed in microgravity [4]. Workers commuting into the 0-<em>g</em> hub for manufacturing or port shifts return to 1.006&nbsp;<em>g</em> daily, receiving full-body gravitational loading during sleep and off-duty hours. Medical surveillance tracks cumulative dosimetry against the 50&nbsp;mSv/yr ceiling, supports on-site sterile pharmaceutical compounding, and maintains dual-redundant laser optical telemedicine links to Earth clinical centers.
    </p>
    <table>
      <thead>
        <tr><th>Table 13B: Emergency Tier</th><th>Trigger Condition</th><th>Automated Detection</th><th>Response &amp; Reserve Capacity</th></tr>
      </thead>
      <tbody>
        <tr><td>Tier 1: Solar Particle Event (SPE)</td><td>L1/L5 proton flux &gt; threshold</td><td>Heliophysics X-ray &amp; proton beacons (&ge; 20 min lead)</td><td>Pause hub EVAs; all personnel inside 360 g/cm<sup>2</sup> sleeve (99.97% attenuation)</td></tr>
        <tr><td>Tier 2: Sector Pressure Breach</td><td>Local &Delta;P/dt &gt; 0.2 kPa/min</td><td>Fiber Bragg strain + sector acoustic arrays</td><td>12 bulkhead blast doors seal in &lt; 10 s (&le; 8.3% volume); 30 d O<sub>2</sub>/H<sub>2</sub>O reserves</td></tr>
        <tr><td>Tier 3: Debris Conjunction</td><td>Trackable object &lt; 10 km miss</td><td>Optical/radar orbital catalog + hub LIDAR</td><td>100-unit ShiftVector fleet performs 68.05 km phasing or tug deflection</td></tr>
        <tr><td>Tier 4: Full Habitat Evacuation</td><td>Uncontained multi-sector loss</td><td>Safety Board autonomous abort quorum</td><td>40 docked 250-seat return/lifeboat craft at 0-<em>g</em> hub (10,000 seats, 14 d ECLSS)</td></tr>
      </tbody>
    </table>
    <div class="callout">
      <strong>Human-Factors &amp; Evacuation Margin:</strong> Every resident lives within 235&nbsp;m of two independent bulkhead airlocks and within 90&nbsp;seconds of a radial maglev spoke to the central 0-<em>g</em> hub lifeboat port, guaranteeing 100% seat coverage without external rescue dependency.
    </div>
  </div>

  <!-- ==================== CHAPTER 7 (3 PAGES) ==================== -->
  <div class="page-break">
    <h2>Chapter 7: 14-Year Construction, Lunar Mass-Driver ISRU &amp; Mass Budget</h2>
    <h3>7.1 Phased 14-Year Assembly Sequence</h3>
    <p>
      Aegis-Torus is constructed over a disciplined 14-year schedule (Figure 17) engineered to protect early assembly crews from debris and radiation from Year 1 onward:
    </p>
    <ul>
      <li><strong>Phase 1 (Years 1&ndash;3) &mdash; Core Hub, Power &amp; Patrol Validation:</strong> Deploy the central 0-<em>g</em> hub stator, 120.0&nbsp;MW GaAs solar wings, 155,242&nbsp;m<sup>2</sup> radiators, and the 100-unit ShiftVector fleet (demonstrated first in 500&nbsp;km LEO debris corridors, then transferred to L5).</li>
      <li><strong>Phase 2 (Years 4&ndash;7) &mdash; Lunar Mass-Driver ISRU &amp; Shield Sintering:</strong> Automated lunar mass drivers launch 10&nbsp;kg sintered regolith packets into L2/L5 catcher nets, where robotic microwave/solar sinterers assemble the 2.0&nbsp;m non-rotating shield sleeve ({fmt_int(hab['shield_mass_tons'])}&nbsp;t) before crewed interior welding begins.</li>
      <li><strong>Phase 3 (Years 8&ndash;11) &mdash; Pressure Hull, Spokes &amp; Spin-Up:</strong> Inside the completed radiation sleeve, autonomous welders assemble the {fmt_int(hab['hull_mass_tons'])}&nbsp;t Al-Li 2195 hull, install the 6 radial maglev spokes, commission the 25&nbsp;m magnetic bearings/ferrofluid seals, pressurize to 101.325&nbsp;kPa, and spin the inner torus smoothly to 1.00&nbsp;rpm.</li>
      <li><strong>Phase 4 (Years 12&ndash;14) &mdash; Ecological Commissioning &amp; Onboarding:</strong> Seed the 250,000&nbsp;m<sup>2</sup> five-crop farm, balance SCWO/Sabatier nutrient loops over 12 months of uncrewed stability testing, and onboard 10,000 residents in 1,000-person cohorts.</li>
    </ul>
    <div class="fig">
      <img src="../results/construction_timeline.svg" alt="14-Year Construction Timeline" />
      <div class="caption"><strong>Figure 17.</strong> Phased 14-year construction sequence demonstrating how the 2.0 m regolith radiation sleeve is completed in Years 4&ndash;7 prior to inner hull pressurization and human onboarding. Credit: <code>shiftvector/diagrams.py</code>.</div>
    </div>
  </div>

  <div class="page-break">
    <h3>7.2 Rocket-Equation ISRU Mass Leverage &amp; Master Mass Budget</h3>
    <p>
      To demonstrate why lunar ISRU is physically mandatory without relying on speculative dollar estimates, <code>settlement_ops.py</code> evaluates the Tsiolkovsky rocket equation <em>m</em><sub>0</sub>/<em>m<sub>f</sub></em>&nbsp;=&nbsp;exp(&Delta;<em>v</em>/<em>v<sub>e</sub></em>) comparing Earth-surface chemical launch (&Delta;<em>v</em>&nbsp;=&nbsp;{isru['earth_to_l5_dv_km_s']:.1f}&nbsp;km/s to L5) against an uncrewed lunar electromagnetic mass driver (&Delta;<em>v</em><sub>esc</sub>&nbsp;=&nbsp;{isru['lunar_escape_dv_km_s']:.2f}&nbsp;km/s at {isru['lunar_mass_driver_specific_energy_mj_kg']:.2f}&nbsp;MJ/kg electrical launch energy, 70% efficiency, plus {isru['lunar_to_l5_capture_dv_km_s']:.2f}&nbsp;km/s L5 chemical capture) [11].
    </p>
    <div class="eq">
      (<em>m</em><sub>0</sub>/<em>m<sub>f</sub></em>)<sub>Earth,LOX/LH2</sub> = exp(13.10 / 4.413) = <strong>{isru['earth_lox_lh2_mass_ratio']:.2f}</strong> &nbsp;|&nbsp;
      (<em>m</em><sub>prop</sub>/<em>m<sub>f</sub></em>)<sub>Lunar&rarr;L5</sub> = exp(0.60 / 4.413) &minus; 1 = <strong>{isru['lunar_capture_prop_fraction']:.4f}</strong> &nbsp;&rArr;&nbsp;
      <strong>{isru['earth_launch_mass_saved_pct']:.2f}% Propellant Leverage Saved</strong>
    </div>
    <p>
      Delivering 1&nbsp;kg from Earth via hydrolox (<em>I</em><sub>sp</sub>&nbsp;=&nbsp;450&nbsp;s) requires <strong>{isru['earth_lox_lh2_mass_ratio']:.2f}&nbsp;kg</strong> initial launch mass (and {isru['earth_methalox_mass_ratio']:.2f}&nbsp;kg via methalox), whereas lunar mass-driver payloads require only a {isru['lunar_capture_prop_fraction']:.4f} propellant-to-payload fraction at L5 capture. Across Phase 2 (4.0&nbsp;years), the lunar mass driver delivers {fmt_int(isru['regolith_rate_tons_year'])}&nbsp;t/yr ({fmt_num(isru['regolith_rate_tons_day'], 1)}&nbsp;t/day, or {fmt_int(isru['buckets_10kg_per_day'])} buckets/day at 10&nbsp;kg/bucket—one launch every {isru['bucket_launch_interval_s']:.2f}&nbsp;s across two parallel tracks powered by a dedicated lunar solar farm).
    </p>
    <table>
      <thead>
        <tr><th>Table 14: Master Mass &amp; Origin Ledger</th><th>Mass (Metric Tons)</th><th>Mass Share</th><th>Material Origin &amp; Physical Logistics Rationale</th></tr>
      </thead>
      <tbody>
        <tr><td>2.0 m Sintered Lunar Regolith Shield</td><td>{fmt_int(hab['shield_mass_tons'])} t</td><td>95.27%</td><td>100% Lunar Mass-Driver ISRU (99.21% propellant leverage)</td></tr>
        <tr><td>Al-Li 2195 Pressurized Torus Hull</td><td>{fmt_int(hab['hull_mass_tons'])} t</td><td>3.70%</td><td>Lunar Al/O<sub>2</sub> smelting + ~5% Earth Li/Cu alloying imports</td></tr>
        <tr><td>Rotating Decks, Spokes, Hub &amp; ECLSS</td><td>82,000 t</td><td>0.89%</td><td>Lunar structural steel/glass + Earth avionics &amp; biotech</td></tr>
        <tr><td>Non-Rotating Solar, Radiators &amp; Stator</td><td>13,000 t</td><td>0.14%</td><td>Earth GaAs cells &amp; heat-pipe cores + lunar Al trusses</td></tr>
        <tr><td>100-Unit ShiftVector Fleet (6U, 10 kg)</td><td>1.0 t (0.15 t saved)</td><td>&lt; 0.001%</td><td>Earth rideshare; ECLSS H<sub>2</sub>O resupplied in orbit</td></tr>
        <tr><td><strong>Total Integrated Settlement Mass</strong></td><td><strong>{fmt_int(hab['total_settlement_mass_tons'])} t</strong></td><td><strong>100.00%</strong></td><td><strong>&gt; 95% Non-Terrestrial Material Mass</strong></td></tr>
      </tbody>
    </table>
  </div>

  <!-- ==================== CHAPTER 8 (2 PAGES) ==================== -->
  <div class="page-break">
    <h2>Chapter 8: Resource-Export Economic Rationale &amp; Constitutional Governance</h2>
    <h3>8.1 Grounded Physical Resource-Export Rationale</h3>
    <p>
      In accordance with NSS Chief Judge guidance discouraging unverified multi-billion-dollar financial guesses, Aegis-Torus anchors its long-term economic viability strictly in physical mass-energy throughput and &Delta;<em>v</em> comparative advantage rather than speculative currency forecasts (Table 15A):
    </p>
    <table>
      <thead>
        <tr><th>Table 15A: Physical Export / Service Stream</th><th>Throughput / Physical Advantage</th><th>Cislunar Comparative Rationale</th></tr>
      </thead>
      <tbody>
        <tr><td>Cislunar O<sub>2</sub>, H<sub>2</sub>O &amp; Al-Alloy Depots</td><td>99.21% propellant leverage vs. Earth launch</td><td>Mass-driver ore reaches L5 at 4.05 MJ/kg vs. 13.1 km/s Earth well</td></tr>
        <tr><td>Zero-<em>g</em> Hub ZBLAN &amp; Bioprocessing</td><td>0.000&ndash;0.028 <em>g</em> vibration-isolated core</td><td>Eliminates buoyancy convection &amp; crystal-defect nucleation</td></tr>
        <tr><td>ShiftVector Debris &amp; Inspection Fleet</td><td>100-unit 6U craft (1.5 kg/d H<sub>2</sub>O total)</td><td>15% lower dry mass; sustained indefinitely by ECLSS water</td></tr>
        <tr><td>L5 Solar Industrial Refining &amp; Beaming</td><td>99.8% continuous 1,361 W/m<sup>2</sup> solar flux</td><td>Zero diurnal interruption; expandable non-rotating GaAs wings</td></tr>
      </tbody>
    </table>

    <h3>8.2 Five-Branch Constitutional Habitat Governance Charter</h3>
    <p>
      Long-duration closed-loop habitats cannot separate civic freedom from life-support engineering integrity. Aegis-Torus adopts a <strong>Five-Branch Constitutional Charter</strong> (Table 15B) preventing political majorities from overriding physics-based safety margins while guaranteeing democratic representation:
    </p>
    <table>
      <thead>
        <tr><th>Table 15B: Governance Branch</th><th>Composition &amp; Selection</th><th>Statutory Authority &amp; Safety Veto Scope</th></tr>
      </thead>
      <tbody>
        <tr><td>1. Elected Habitat Assembly</td><td>15 residents, biennial ranked-choice</td><td>Civic budgets, housing zoning, labor law, schools &amp; culture</td></tr>
        <tr><td>2. ECLSS &amp; Structural Safety Board</td><td>Certified environmental &amp; structural engineers</td><td>Statutory veto over policies reducing 30 d reserves or SF &lt; 3.0</td></tr>
        <tr><td>3. Orbital Traffic &amp; ShiftVector Auth.</td><td>Astrodynamics &amp; autonomous ops directors</td><td>Hub docking slots, cislunar traffic &amp; debris-deflection tasking</td></tr>
        <tr><td>4. ISRU &amp; External Trade Commission</td><td>Joint Assembly &amp; industrial delegates</td><td>Lunar mass-driver allocations, export manifests &amp; Earth imports</td></tr>
        <tr><td>5. Resident Judiciary &amp; Rights Charter</td><td>Independent judges &amp; citizen ombudsmen</td><td>Due process, free speech, guaranteed air/H<sub>2</sub>O/medical &amp; Earth return</td></tr>
      </tbody>
    </table>
  </div>

  <!-- ==================== CHAPTER 9 (2 PAGES) ==================== -->
  <div class="page-break">
    <h2>Chapter 9: Failure Modes &amp; Effects Analysis (FMEA) &amp; Verification</h2>
    <h3>9.1 Quantitative FMEA Risk Matrix</h3>
    <p>
      Table 16 evaluates eight primary single-point and systemic failure modes across Aegis-Torus and ShiftVector, pairing each hazard with automated detection telemetry and physical fail-safe mitigation.
    </p>
    <table>
      <thead>
        <tr><th>Table 16: Failure Mode</th><th>Subsystem</th><th>Physical Consequence</th><th>Detection Telemetry</th><th>Autonomous / Structural Mitigation</th></tr>
      </thead>
      <tbody>
        <tr><td>Pressure Hull Micro-Crack / Breach</td><td>Al-Li 2195 Shell</td><td>Local cabin depressurization</td><td>Fiber Bragg strain + &Delta;<em>P</em> acoustic array</td><td>12 bulkhead blast doors close &lt; 10 s (&le; 8.3% vol.); patch kit</td></tr>
        <tr><td>Hub Magnetic Bearing Coil Fault</td><td>0-<em>g</em> Hub (25 m)</td><td>Air-gap drift toward stator</td><td>Eddy-current gap sensors (1 kHz)</td><td>Triple-redundant Halbach coils + mechanical catcher touchdown rollers</td></tr>
        <tr><td>Ferrofluid Seal Vapor Leak</td><td>Hub Airlock Interface</td><td>N<sub>2</sub>/O<sub>2</sub> loss above 18.5 kg/d</td><td>Mass-spec &amp; labyrinth pressure taps</td><td>Dual-stage seal redundancy + scavenger pumpback + N<sub>2</sub> reserves</td></tr>
        <tr><td>Extreme Solar Particle Event (SPE)</td><td>L5 Space Weather</td><td>Elevated transient proton flux</td><td>L1/L5 solar X-ray &amp; proton monitors</td><td>360 g/cm<sup>2</sup> shield cuts SPE 99.97%; pause exterior EVAs</td></tr>
        <tr><td>Hydroponic Crop Pathogen Outbreak</td><td>250,000 m<sup>2</sup> Farm</td><td>Reduced O<sub>2</sub> / calorie output</td><td>Optical chlorophyll &amp; PCR water assay</td><td>Isolated bay UV-C sterilization + Sabatier/electrolysis + 30 d stores</td></tr>
        <tr><td>SCWO Reactor Over-Pressure</td><td>Solid Waste Plant</td><td>Interrupts mineral recovery</td><td>25 MPa burst discs &amp; temp sensors</td><td>Dual parallel SCWO trains + pyrolysis buffer storage</td></tr>
        <tr><td>ShiftVector Window Actuator Jam</td><td>6U Patrol Craft</td><td>Loss of solar heating control</td><td>Chamber temp &amp; current feedback</td><td>Dual-pane redundant EC cell + passive radiative cooling equilibrium</td></tr>
        <tr><td>ShiftVector Battery Rail Jam</td><td>MM-TVC Actuator</td><td>Fixed COM offset during burn</td><td>Linear encoder &amp; IMU rate gyro</td><td>Pulse-width thrust duty cycling + backup craft dispatch from 100-unit fleet</td></tr>
      </tbody>
    </table>

    <h3>9.2 Computational Verification &amp; Pre-Deployment Hardware Roadmap</h3>
    <p>
      Every quantitative result in this monograph—across toroidal shell mechanics, inertia tensors, GCR+SPE attenuation, 500&nbsp;km LEO thermal eclipse transients, 5-crop/SCWO waste stoichiometry, Tsiolkovsky ISRU mass leverage, 900&nbsp;s solar vaporization, RK2 bang-bang MM-TVC slews, and 4-orbit RK4 debris phasing—is generated directly from deterministic Python modules in <code>shiftvector/</code>, exported to <code>results/summary.json</code>, and verified against conservation laws and numerical convergence tolerances by an automated <code>unittest</code> suite (<code>tests/test_physics.py</code> and <code>tests/test_settlement_and_assets.py</code>).
    </p>
    <p>
      No laboratory measurements or human-subject surveys were fabricated; future ground-test protocols remain cleanly segregated in <code>experiments/rc_validation_template.csv</code>. Planned Phase-0 terrestrial hardware tests include: (1) air-bearing turntable validation of the &plusmn;10&nbsp;cm, 0.20&nbsp;m/s lead-screw MM-TVC controller against predicted 5.635&nbsp;s 90&deg; slews; (2) vacuum-chamber solar-simulator inflation of a 0.20&nbsp;L &rarr; 4.00&nbsp;L Kevlar origami plenum using H<sub>2</sub>O and NH<sub>4</sub>CO<sub>2</sub>NH<sub>2</sub>; and (3) subscale 2.62&nbsp;m/s ferrofluid rotary seal leak-rate characterization.
    </p>
  </div>

  <!-- ==================== CHAPTER 10 & APPENDIX A ==================== -->
  <div class="page-break">
    <h2>Chapter 10: AI Usage Disclosure, Verified Citations &amp; Appendix A</h2>
    <div class="disclosure">
      <strong>Mandatory AI Usage Disclosure (Draft for Author Review per NSS Rules):</strong><br />
      The core architectural thesis—coupling a 10,000-resident L5 toroidal settlement with a 100-unit ShiftVector patrol fleet utilizing launch-folded Kevlar origami plenums, electrochromic solar shuttering, ECLSS-harvested H<sub>2</sub>O / NH<sub>4</sub>CO<sub>2</sub>NH<sub>2</sub> propellants, and moving-mass thrust vector control—was originated and directed by Prince Nebhwani. AI coding and editorial assistance (Antigravity / Gemini) was utilized under author supervision to structure and refactor the Python physics simulation modules (<code>shiftvector/</code>), implement the pure-Python SVG plotting and depth-sorted 3D CAD vector rendering scripts (<code>diagrams.py</code>), debug numerical parity in the interactive HTML/JavaScript web simulator (<code>index.html</code>), and assemble/typeset this HTML monograph into PDF format. All governing equations, boundary conditions, unit tests, and simulation outputs were executed, cross-checked across Python/JS/PDF, and verified directly on the author's workstation; all external references were verified against canonical scientific literature with zero fabricated measurements or citations.
    </div>

    <h3>10.1 Inline-Matched References &amp; Bibliography</h3>
    <div class="refs">
      <p>[1] O'Neill, G. K. (1974). &ldquo;The Colonization of Space.&rdquo; <em>Physics Today</em>, 27(9), 32&ndash;40.</p>
      <p>[2] Johnson, R. D., &amp; Holbrow, C. (Eds.) (1977). <em>Space Settlements: A Design Study</em>. NASA SP-413, NASA Ames Research Center.</p>
      <p>[3] Globus, A., Arora, N., Bajoria, A., &amp; Strout, J. (2007). &ldquo;The Kalpana One Orbital Space Settlement Revised.&rdquo; <em>NSS / AIAA Space Settlement Literature</em> (<em>I<sub>zz</sub>/I<sub>xx</sub></em> &gt; 1.2 rotational stability criterion).</p>
      <p>[4] NASA (2022). <em>NASA Space Flight Human-System Standard, Vol. 1: Crew Health</em> (NASA-STD-3001 Rev. B; 50 mSv/yr occupational limit &amp; metabolic O<sub>2</sub>/CO<sub>2</sub> baselines).</p>
      <p>[5] Larson, W. J., &amp; Pranke, L. K. (Eds.) (1999). <em>Human Spaceflight: Mission Analysis and Design</em>. McGraw-Hill (ECLSS, Sabatier, and SCWO waste treatment).</p>
      <p>[6] Wheeler, R. M., et al. (2003). &ldquo;Crop Production for Advanced Life Support Systems: Observations from the KSC Breadboard Project.&rdquo; NASA/TM-2003-211184.</p>
      <p>[7] Rafalskyi, D., Mart&iacute;nez Mart&iacute;nez, J., Habl, L., et al. (2021). &ldquo;In-orbit demonstration of an iodine electric propulsion system.&rdquo; <em>Nature</em>, 599, 411&ndash;415.</p>
      <p>[8] Wertz, J. R., Everett, D. F., &amp; Puschell, J. J. (Eds.) (2011). <em>Space Mission Engineering: The New SMAD</em>. Microcosm Press.</p>
      <p>[9] Budynas, R. G., &amp; Sadegh, A. M. (2011). <em>Roark's Formulas for Stress and Strain</em> (8th ed.). McGraw-Hill (toroidal membrane shell stress formulas).</p>
      <p>[10] Lang, R. J., &amp; Howell, L. L. (2018). &ldquo;Origami-Inspired Deployable Aerospace Mechanisms.&rdquo; <em>ASME Journal of Mechanical Design</em> / BYU &amp; NASA JPL.</p>
      <p>[11] Chilton, F., Hibbs, B., Kolm, H., O'Neill, G. K., &amp; Phillips, J. (1977). &ldquo;Electromagnetic Mass Drivers.&rdquo; <em>Progress in Astronautics and Aeronautics</em>, Vol. 57, AIAA.</p>
      <p>[12] Szebehely, V. (1967). <em>Theory of Orbits: The Restricted Problem of Three Bodies</em>. Academic Press (Routh L4/L5 stability criterion).</p>
      <p>[13] Nebhwani, P. (2026). <em>Aegis-Torus Venkatamma &amp; ShiftVector Physics Simulation Suite and Interactive Web Model</em>. https://doi.org/10.5281/zenodo.24969401</p>
    </div>

    <h3>10.2 Figure &amp; Image Attribution Credits</h3>
    <table>
      <thead>
        <tr><th>Monograph Figures</th><th>Generator / Source Module</th><th>Verification Status</th></tr>
      </thead>
      <tbody>
        <tr><td>Cover &amp; Figs. 2, 3, 4, 5, 9, 10, 11, 17</td><td>Original programmatic 3D CAD vector &amp; 2D schematic renders by Prince Nebhwani with AI vector-projection coding assistance (<code>shiftvector/diagrams.py</code>)</td><td>XML-validated via <code>ElementTree</code></td></tr>
        <tr><td>Figs. 1, 6, 7, 8, 12, 13, 14, 15, 16</td><td>Deterministic Python scientific plots computed directly from governing physics modules (<code>shiftvector/plotting.py</code>)</td><td>XML-validated &amp; matched to <code>summary.json</code></td></tr>
      </tbody>
    </table>
  </div>

  <div class="page-break">
    <h3>Appendix A: Full Python Simulation Telemetry Ledger (<code>results/summary.json</code>)</h3>
    <p>
      The telemetry ledger below is populated verbatim from <code>results/summary.json</code> during PDF compilation to guarantee single-source consistency across Python, the live GitHub Pages web simulator, <code>README.md</code>, and this contest monograph.
    </p>
    <pre style="font-size:5.6pt; line-height:1.12;">{json.dumps(summary, indent=2)}</pre>
  </div>

  <!-- ==================== APPENDIX B: DERIVATIONS ==================== -->
  <div class="page-break">
    <h2>Appendix B: Complete First-Principles Mathematical Derivations</h2>
    <p>
      This appendix collects the step-by-step analytical derivations behind the numerical models implemented in <code>shiftvector/</code> so technical judges can audit every governing equation directly from first principles.
    </p>

    <h3>B.1 Toroidal Membrane Shell Stress Equilibrium</h3>
    <p>
      Consider a thin-walled toroidal pressure vessel of major radius <em>R</em> = 900&nbsp;m, minor tube radius <em>r</em> = 65&nbsp;m, equivalent shell thickness <em>t</em><sub>eff</sub> = 0.055&nbsp;m, and internal atmospheric pressure <em>P</em><sub>atm</sub> = 101.325&nbsp;kPa. By axial force balance across a meridional cross-section cut at tube latitude angle &psi; (where radial distance from the spin axis is &rho; = <em>R</em> + <em>r</em>&thinsp;sin&psi;), the two principal membrane stresses follow Roark's toroidal shell equations [9]:
    </p>
    <div class="eq">
      &sigma;<sub>&phi;</sub>(&psi;) = (<em>P</em><sub>eff</sub> <em>r</em> / 2<em>t</em><sub>eff</sub>) &middot; [ (2<em>R</em> + <em>r</em>&thinsp;sin&psi;) / (<em>R</em> + <em>r</em>&thinsp;sin&psi;) ], &nbsp;&nbsp;&nbsp;
      &sigma;<sub>&theta;</sub> = <em>P</em><sub>eff</sub> <em>r</em> / 2<em>t</em><sub>eff</sub>
    </div>
    <p>
      The peak meridional stress occurs along the inner equator (&psi; = &minus;&pi;/2, closest to the spin axis), where the ring curvature concentrates force. Including the equivalent radial floor/deck load <em>P</em><sub>cent,eq</sub> at 1.006&nbsp;<em>g</em> ensures the peak combined stress stays well below the 500&nbsp;MPa yield strength of Al-Li&nbsp;2195.
    </p>

    <h3>B.2 Rotational Spin Stability Proof (Principal Moments of Inertia)</h3>
    <p>
      An isolated rigid body spinning freely in space is passively stable against small nutation disturbances <em>only</em> when rotating about its axis of maximum principal moment of inertia (<em>I<sub>zz</sub></em> &gt; <em>I<sub>xx</sub></em> = <em>I<sub>yy</sub></em>). For a thin torus of mass <em>M</em>, major radius <em>R</em>, and minor radius <em>r</em>:
    </p>
    <div class="eq">
      <em>I<sub>zz</sub></em> = <em>M</em> (<em>R</em><sup>2</sup> + <sup>3</sup>/<sub>2</sub>&thinsp;<em>r</em><sup>2</sup>), &nbsp;&nbsp;&nbsp;
      <em>I<sub>xx</sub></em> = <em>I<sub>yy</sub></em> = <em>M</em> (<sup>1</sup>/<sub>2</sub>&thinsp;<em>R</em><sup>2</sup> + <sup>5</sup>/<sub>4</sub>&thinsp;<em>r</em><sup>2</sup>)
    </div>
    <p>
      For <em>r</em> / <em>R</em> = 65 / 900 = 0.0722, the pure torus ratio approaches <em>I<sub>zz</sub></em> / <em>I<sub>xx</sub></em> &rarr; 2.00. Even after adding the rotating interior decks, six 900&nbsp;m radial spokes, and central docking hub mass, the computed rotating assembly satisfies <em>I<sub>zz</sub></em> / <em>I<sub>xx</sub></em> = <strong>{summary['aegis_torus_habitat']['rotational_inertia_ratio']}</strong>, comfortably exceeding the Globus et&nbsp;al. <em>Kalpana One</em> stability threshold of 1.20 [3].
    </p>

    <h3>B.3 Restricted Three-Body L4/L5 Stability (Routh Criterion)</h3>
    <p>
      In the circular restricted three-body problem (Earth mass <em>M</em><sub>1</sub>, Moon mass <em>M</em><sub>2</sub>, mass parameter &mu; = <em>M</em><sub>2</sub> / (<em>M</em><sub>1</sub> + <em>M</em><sub>2</sub>)), the triangular Lagrange points L4 and L5 are linearly stable if and only if the roots of the linearized characteristic quartic are purely imaginary [12]:
    </p>
    <div class="eq">
      &lambda;<sup>4</sup> + &lambda;<sup>2</sup> + <sup>27</sup>/<sub>4</sub>&thinsp;&mu;(1 &minus; &mu;) = 0 &nbsp;&rArr;&nbsp;
      &mu; &lt; &mu;<sub>crit</sub> = (1 &minus; &radic;(23/27)) / 2 &approx; 0.03852
    </div>
    <p>
      The Earth&ndash;Moon system has &mu;<sub>EM</sub> &approx; 0.01215 &lt; 0.03852, providing a 3.17&times; linear stability margin (with minor solar-perturbation halo stationkeeping supplied by low-thrust electric/water-vapor thrusters).
    </p>

    <h3>B.4 Thermal Balance &amp; Clausius-Clapeyron Vapor Pressure</h3>
    <p>
      At Earth&ndash;Moon L5 (&gt;99% continuous solar irradiance <em>G</em><sub>sun</sub> = 1,361&nbsp;W/m<sup>2</sup>), two-sided thermal radiators at temperature <em>T</em><sub>rad</sub> and emissivity &epsilon; = 0.90 reject habitat waste heat <em>Q</em> = 120.0&nbsp;MW to 3&nbsp;K deep space according to <em>Q</em> = 2&epsilon;&sigma;<em>A</em><sub>rad</sub>(<em>T</em><sub>rad</sub><sup>4</sup> &minus; <em>T</em><sub>space</sub><sup>4</sup>). Inside the ShiftVector plenum, electrochromic panel switching (&tau;<sub>ec</sub>: 0.05 &harr; 0.85) governs absorbed solar power while vapor pressure is bounded by the Clausius-Clapeyron curve:
    </p>
    <div class="eq">
      d(ln&nbsp;<em>P</em><sub>sat</sub>) / d<em>T</em> = &Delta;<em>H</em><sub>vap</sub> / (<em>R</em><sub>s</sub> <em>T</em><sup>2</sup>) &nbsp;&rArr;&nbsp;
      <em>P</em><sub>sat</sub>(<em>T</em>) = <em>P</em><sub>ref</sub> exp[ &minus;(&Delta;<em>H</em><sub>vap</sub> / <em>R</em><sub>s</sub>)(1/<em>T</em> &minus; 1/<em>T</em><sub>ref</sub>) ]
    </div>

    <h3>B.5 Exact Finite-Rail Bang-Bang MM-TVC Switching Time</h3>
    <p>
      With finite lead-screw actuator speed <em>v</em><sub>rail</sub> = 0.20&nbsp;m/s over travel &plusmn;<em>x</em><sub>max</sub> (&plusmn;0.10&nbsp;m), reversing the moving battery pack requires ramp duration <em>t</em><sub>ramp</sub> = 2<em>x</em><sub>max</sub> / <em>v</em><sub>rail</sub> = 1.0&nbsp;s. During the symmetric ramp from +&alpha;<sub>max</sub> to &minus;&alpha;<sub>max</sub>, the net angular velocity change is zero, while integrating the parabolic velocity excess contributes an additional angle &Delta;&theta;<sub>ramp</sub> = (1/6)&alpha;<sub>max</sub><em>t</em><sub>ramp</sub><sup>2</sup>. Equating total swept angle to &theta;<sub>target</sub> yields the exact quadratic switching time:
    </p>
    <div class="eq">
      &theta;<sub>rem</sub> = &theta;<sub>target</sub> &minus; <sup>1</sup>/<sub>6</sub>&thinsp;&alpha;<sub>max</sub> <em>t</em><sub>ramp</sub><sup>2</sup>, &nbsp;&nbsp;&nbsp;
      <em>t</em><sub>switch</sub> = [ &minus;<em>t</em><sub>ramp</sub> + &radic;(<em>t</em><sub>ramp</sub><sup>2</sup> + 4&theta;<sub>rem</sub> / &alpha;<sub>max</sub>) ] / 2, &nbsp;&nbsp;&nbsp;
      <em>t</em><sub>slew</sub> = 2<em>t</em><sub>switch</sub> + <em>t</em><sub>ramp</sub>
    </div>
    <p>
      At <em>t</em> = <em>t</em><sub>slew</sub>, angular rate &omega; returns cleanly to 0.0&deg;/s at &theta; = 90.01&deg; (0.01&deg; discrete RK2 residual at <em>dt</em> = 5&nbsp;ms).
    </p>
  </div>

  <!-- ==================== APPENDIX C: TEST PROTOCOL ==================== -->
  <div class="page-break">
    <h2>Appendix C: Phase-0 Ground Validation Protocol (Unmeasured Plan)</h2>
    <p>
      <em>Integrity Statement:</em> No laboratory measurements are claimed or fabricated in this monograph. The protocol below defines the exact terrestrial experiments queued for Phase-0 validation before flight qualification, matching <code>experiments/rc_validation_template.csv</code>.
    </p>
    <h3>C.1 Test Rig 1: Low-Friction MM-TVC Air-Bearing Turntable</h3>
    <ul>
      <li><strong>Objective:</strong> Empirically verify &tau; = <em>r</em><sub>COM</sub> &times; <em>F</em> and the finite-rail bang-bang switching time formula across three COM offsets (1.0&nbsp;cm, 1.5&nbsp;cm, 2.0&nbsp;cm).</li>
      <li><strong>Hardware:</strong> 6U mockup frame on a central air-bearing / lazy-Susan pivot, NEMA-17 stepper lead-screw rail (&plusmn;10&nbsp;cm), calibrated ducted-fan thrust source (<em>F</em> measured via load cell), and 6-axis IMU logging &omega;(<em>t</em>) at 200&nbsp;Hz.</li>
      <li><strong>Pass Criteria:</strong> Measured 90&deg; slew duration within &plusmn;8% of Python prediction after bearing drag subtraction; residual rate |&omega;<sub>final</sub>| &le; 2.0&deg;/s after counter-torque braking.</li>
    </ul>
    <h3>C.2 Test Rig 2: Vacuum Solar-Simulator Kevlar Origami Inflation</h3>
    <ul>
      <li><strong>Objective:</strong> Validate 0.20&nbsp;L &rarr; 4.00&nbsp;L deployment without seam delamination using H<sub>2</sub>O and NH<sub>4</sub>CO<sub>2</sub>NH<sub>2</sub> under 1-sun (1,361&nbsp;W/m<sup>2</sup>) solar-lamp illumination.</li>
      <li><strong>Instrumentation:</strong> Absolute pressure transducer (0&ndash;300&nbsp;kPa), K-type thermocouples on chamber skin &amp; propellant bed, and electrochromic transmittance meter (&tau;<sub>ec</sub> at 5&nbsp;V vs. 0&nbsp;V).</li>
      <li><strong>Pass Criteria:</strong> Full bellows unfold below 30&nbsp;kPa; zero measurable leak rate drop (&lt;0.5&nbsp;kPa/min) over a 15-minute sealed hold.</li>
    </ul>
    <h3>C.3 Planned Trial Matrix (Blank Log Template)</h3>
    <table>
      <thead>
        <tr><th>Trial ID</th><th>Moving Mass (kg)</th><th>Rail Offset (cm)</th><th>COM Shift (cm)</th><th>Predicted 90&deg; Slew (s)</th><th>Measured Slew (s)</th><th>Residual &omega; (&deg;/s)</th></tr>
      </thead>
      <tbody>
        <tr><td>T-01</td><td>1.0</td><td>10.0</td><td>1.00</td><td>7.948</td><td><em>[Planned]</em></td><td><em>[Planned]</em></td></tr>
        <tr><td>T-02</td><td>1.5</td><td>10.0</td><td>1.50</td><td>6.498</td><td><em>[Planned]</em></td><td><em>[Planned]</em></td></tr>
        <tr><td>T-03</td><td>2.0</td><td>5.0</td><td>1.00</td><td>7.932</td><td><em>[Planned]</em></td><td><em>[Planned]</em></td></tr>
        <tr><td>T-04</td><td>2.0</td><td>10.0</td><td>2.00</td><td>5.635</td><td><em>[Planned]</em></td><td><em>[Planned]</em></td></tr>
        <tr><td>T-05</td><td>2.5</td><td>10.0</td><td>2.50</td><td>5.046</td><td><em>[Planned]</em></td><td><em>[Planned]</em></td></tr>
        <tr><td>T-06</td><td>3.0</td><td>10.0</td><td>3.00</td><td>4.613</td><td><em>[Planned]</em></td><td><em>[Planned]</em></td></tr>
      </tbody>
    </table>
    <h3>C.4 Uncertainty Propagation Formula</h3>
    <p>
      For experimental angular acceleration &alpha; = <em>m</em><sub>slide</sub> <em>x</em><sub>rail</sub> <em>F</em> / (<em>M</em><sub>sat</sub> <em>I</em>), first-order RMS relative uncertainty is computed from individual sensor tolerances as:
    </p>
    <div class="eq">
      &delta;&alpha;/&alpha; = &radic;[ (&delta;<em>m</em>/<em>m</em>)<sup>2</sup> + (&delta;<em>x</em>/<em>x</em>)<sup>2</sup> + (&delta;<em>F</em>/<em>F</em>)<sup>2</sup> + (&delta;<em>M</em>/<em>M</em>)<sup>2</sup> + (&delta;<em>I</em>/<em>I</em>)<sup>2</sup> ]
    </div>
  </div>

  <!-- ==================== APPENDIX D: ARCHITECTURE & REPRODUCIBILITY ==================== -->
  <div class="page-break">
    <h2>Appendix D: Repository Architecture &amp; Reproducibility Guide</h2>
    <p>
      All code, unit tests, SVG assets, interactive web UI, and PDF compilation scripts are version-controlled openly at <code>https://github.com/Prince-nebhwani/aegis-torus-venkatamma</code> with the live simulator hosted at <code>https://prince-nebhwani.github.io/aegis-torus-venkatamma/</code>.
    </p>
    <table>
      <thead>
        <tr><th>Repository Path</th><th>Role &amp; Engineering Scope</th><th>Verification Mechanism</th></tr>
      </thead>
      <tbody>
        <tr><td><code>shiftvector/config.py</code></td><td>6U spacecraft, propellant, thermal, and LEO constants</td><td>Clean H<sub>2</sub>O default; tested</td></tr>
        <tr><td><code>shiftvector/sublimation.py</code></td><td>Stefan-Boltzmann + Clausius-Clapeyron + 20&times; Kevlar expansion</td><td>4-propellant test</td></tr>
        <tr><td><code>shiftvector/mm_tvc.py</code></td><td>RK2 bang-bang MM-TVC slew with finite rail speed</td><td>90&deg; + sub-ramp tests</td></tr>
        <tr><td><code>shiftvector/orbital_avoidance.py</code></td><td>2D Keplerian RK4 orbit propagator (4 orbits, 500&nbsp;km LEO)</td><td>Miss-distance bounds test</td></tr>
        <tr><td><code>shiftvector/sensitivity.py</code></td><td>Mass/rail sweeps, plenum optimization, propellant comparison</td><td>Verified in <code>summary.json</code></td></tr>
        <tr><td><code>shiftvector/habitat.py</code></td><td>Toroidal hull stress, <em>I<sub>zz</sub>/I<sub>xx</sub></em> inertia, shielding, power, spokes</td><td>4 habitat unit tests</td></tr>
        <tr><td><code>shiftvector/settlement_ops.py</code></td><td>5-crop ECLSS, SCWO waste closure, 35-min eclipse, ISRU/Routh</td><td>3 ops unit tests</td></tr>
        <tr><td><code>shiftvector/diagrams.py</code></td><td>Pure-Python 3D depth-sorted CAD &amp; 2D schematic SVG generator</td><td>XML <code>ElementTree</code> test</td></tr>
        <tr><td><code>shiftvector/plotting.py</code></td><td>Zero-dependency publication SVG chart renderer</td><td>XML <code>ElementTree</code> test</td></tr>
        <tr><td><code>docs/build_proposal.py</code></td><td>Single-source HTML/PDF builder enforcing NSS limits</td><td>Page/size/link assertions</td></tr>
        <tr><td><code>index.html</code></td><td>Interactive web simulator matching Python baseline</td><td>GitHub Pages HTTP 200</td></tr>
      </tbody>
    </table>
    <p>
      An interactive dual-canvas browser simulator hosting both the <strong>live rotating Aegis-Torus habitat</strong> (with 6 radial maglev spokes, regolith shield cutaway, L5/LEO eclipse mode, and orbiting patrol craft) and the <strong>4-stage ShiftVector H<sub>2</sub>O/ammonium carbamate propulsion loop</strong> is deployed publicly at <code>https://prince-nebhwani.github.io/aegis-torus-venkatamma/</code>.
    </p>
    <h3>D.1 Exact Reproduction Commands</h3>
    <pre>git clone https://github.com/Prince-nebhwani/aegis-torus-venkatamma.git
cd aegis-torus-venkatamma
pip install -r requirements.txt
python3 run_simulation.py              # Recomputes results/summary.json &amp; all 17 SVGs
python3 -m unittest discover -s tests -v  # Verifies 17/17 physics &amp; asset unit tests
python3 docs/build_proposal.py         # Compiles PDF, checks limits, syncs output</pre>
    <h3>D.2 Subsystem Interface Control Document (ICD) &amp; Safety Reserves</h3>
    <table>
      <thead>
        <tr><th>Interface Pair</th><th>Physical Coupling</th><th>Design Load / Flow</th><th>Minimum Safety Reserve</th></tr>
      </thead>
      <tbody>
        <tr><td>Al-Li Hull &harr; Regolith Sleeve</td><td>Non-contact magnetic gap</td><td>4.0&nbsp;m radial clearance</td><td>Active damping + 2&times; coil redundancy</td></tr>
        <tr><td>0-<em>g</em> Hub &harr; Spoke Elevators</td><td>Rotating ferrofluid seal</td><td>2.62&nbsp;m/s slip speed</td><td>Dual-stage labyrinth backup seal</td></tr>
        <tr><td>Solar Wings &harr; Habitat Bus</td><td>Rotary slip-ring transfer</td><td>120.0&nbsp;MW DC bus</td><td>4 independent quadrant feeders</td></tr>
        <tr><td>ECLSS &harr; ShiftVector Bays</td><td>Quick-disconnect H<sub>2</sub>O line</td><td>1.5&nbsp;kg/day fleet draw</td><td>1,500&nbsp;kg/day surplus (1,000&times; margin)</td></tr>
        <tr><td>Habitat &harr; L5 Mass Catcher</td><td>Autonomous docking tug</td><td>~6,050&nbsp;t/day regolith</td><td>No structural load on living decks</td></tr>
      </tbody>
    </table>
  </div>

  <!-- ==================== APPENDIX E: SOURCE CODE ==================== -->
  <div class="page-break">
    <h2>Appendix E: Core Physics Source Code Listings</h2>
    <p>
      To support full technical auditability, the core simulation modules are reproduced verbatim from the repository at build time.
    </p>
    <h3>E.1 <code>shiftvector/habitat.py</code> (Habitat Structural, Inertia, Radiation &amp; Power Model)</h3>
    <pre style="font-size:5.3pt; line-height:1.10;">{html_escape(Path(__file__).resolve().parent.parent.joinpath("shiftvector/habitat.py").read_text(encoding="utf-8"))}</pre>
  </div>

  <div>
    <h3>E.2 <code>shiftvector/sublimation.py</code> (Thermal Balance, Clausius-Clapeyron &amp; Kevlar Plenum)</h3>
    <pre style="font-size:5.3pt; line-height:1.10;">{html_escape(Path(__file__).resolve().parent.parent.joinpath("shiftvector/sublimation.py").read_text(encoding="utf-8"))}</pre>
  </div>

  <div>
    <h3>E.3 <code>shiftvector/mm_tvc.py</code> (Finite-Rail Bang-Bang Moving-Mass TVC)</h3>
    <pre style="font-size:5.3pt; line-height:1.10;">{html_escape(Path(__file__).resolve().parent.parent.joinpath("shiftvector/mm_tvc.py").read_text(encoding="utf-8"))}</pre>
  </div>

</body>
</html>
"""
    return html


def main() -> None:
    if not SUMMARY_PATH.exists():
        raise FileNotFoundError(f"Missing {SUMMARY_PATH}; run python3 run_simulation.py first.")
    svgs = validate_svgs()
    summary = json.loads(SUMMARY_PATH.read_text(encoding="utf-8"))
    html = build_html(summary, svgs)

    for bad in FORBIDDEN_STRINGS:
        if bad in html:
            raise AssertionError(f"Forbidden stale/speculative string found in HTML: {bad!r}")

    cover_block = html.split("<!-- ==================== PAGE 2: FRONT MATTER")[0]
    if "shiftvector-cubesat-sim" in cover_block:
        raise AssertionError("Cover page must NOT contain shiftvector-cubesat-sim")
    if re.search(r"original", cover_block, re.IGNORECASE):
        raise AssertionError("Cover page must NOT contain the word 'original'")
    for required_link in (
        "https://github.com/Prince-nebhwani/aegis-torus-venkatamma",
        "https://prince-nebhwani.github.io/aegis-torus-venkatamma/",
        "https://doi.org/10.5281/zenodo.24969401",
    ):
        if required_link not in cover_block:
            raise AssertionError(f"Cover page missing required link: {required_link}")

    HTML_PATH.write_text(html, encoding="utf-8")

    cmd = [
        str(CHROME_BIN),
        "--headless",
        "--disable-gpu",
        "--no-pdf-header-footer",
        f"--print-to-pdf={PDF_PATH}",
        HTML_PATH.resolve().as_uri(),
    ]
    subprocess.run(cmd, check=True)

    pdfinfo_out = subprocess.check_output(["pdfinfo", str(PDF_PATH)], text=True)
    m_pages = re.search(r"Pages:\s+(\d+)", pdfinfo_out)
    if not m_pages:
        raise RuntimeError(f"Could not parse page count from pdfinfo:\n{pdfinfo_out}")
    pages = int(m_pages.group(1))
    size_bytes = PDF_PATH.stat().st_size
    size_mb = size_bytes / (1024.0 * 1024.0)

    print(f"PDF compiled: {PDF_PATH}")
    print(f"Pages: {pages} | Size: {size_bytes:,} bytes ({size_mb:.2f} MB)")

    if not (44 <= pages <= 48):
        raise AssertionError(f"PDF page count {pages} outside target 44-48 page window (must be <= 50)")
    if size_mb > 24.0:
        raise AssertionError(f"PDF size {size_mb:.2f} MB exceeds 24 MB contest limit")

    DESKTOP_PDF_PATH.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(PDF_PATH, DESKTOP_PDF_PATH)

    md5_repo = hashlib.md5(PDF_PATH.read_bytes()).hexdigest()
    md5_desk = hashlib.md5(DESKTOP_PDF_PATH.read_bytes()).hexdigest()
    if md5_repo != md5_desk:
        raise AssertionError(f"MD5 mismatch: {md5_repo} != {md5_desk}")
    print(f"MD5 verified identical: {md5_repo}")


if __name__ == "__main__":
    main()
