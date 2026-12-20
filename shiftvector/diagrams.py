"""Generate labeled engineering SVG schematics for Aegis-Torus and ShiftVector."""

from pathlib import Path


def generate_aegis_torus_diagram(out_path: str | Path) -> Path:
    path = Path(out_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    svg = """<svg xmlns="http://www.w3.org/2000/svg" width="860" height="440" viewBox="0 0 860 440" style="background:#0b1120;font-family:system-ui,sans-serif;">
  <text x="430" y="28" fill="#f8fafc" font-size="16" font-weight="700" text-anchor="middle">Aegis-Torus Free-Space Habitat Engineering Cross-Section (R = 900 m, 1.0 rpm = 1.00 g)</text>

  <!-- Solar & Radiator Wings -->
  <rect x="330" y="52" width="200" height="24" fill="#1e3a8a" stroke="#38bdf8" stroke-width="1.5"/>
  <text x="430" y="68" fill="#e0f2fe" font-size="11" text-anchor="middle">Solar Arrays (293,900 m², 120 MW)</text>
  <rect x="315" y="376" width="230" height="24" fill="#7f1d1d" stroke="#f87171" stroke-width="1.5"/>
  <text x="430" y="392" fill="#fee2e2" font-size="11" text-anchor="middle">Waste-Heat Radiators (155,242 m², 295 K)</text>

  <!-- Central Zero-G Hub & Bearings -->
  <line x1="430" y1="76" x2="430" y2="376" stroke="#475569" stroke-width="4"/>
  <circle cx="430" cy="220" r="34" fill="#1e293b" stroke="#38bdf8" stroke-width="2.5"/>
  <text x="430" y="216" fill="#38bdf8" font-size="11" font-weight="700" text-anchor="middle">0-g Hub</text>
  <text x="430" y="231" fill="#cbd5e1" font-size="9.5" text-anchor="middle">Docking &amp; Sports</text>

  <!-- Magnetic Bearings / Seals -->
  <circle cx="430" cy="220" r="46" fill="none" stroke="#facc15" stroke-width="2" stroke-dasharray="6,4"/>
  <text x="430" y="138" fill="#facc15" font-size="10.5" font-weight="600" text-anchor="middle">Magnetic Bearings &amp; Ferrofluid Seals</text>
  <text x="430" y="152" fill="#94a3b8" font-size="9.5" text-anchor="middle">(1.8 MW, 2.62 m/s hub interface)</text>
  <line x1="430" y1="158" x2="430" y2="174" stroke="#facc15" stroke-width="1.2"/>

  <!-- Spokes -->
  <line x1="160" y1="220" x2="396" y2="220" stroke="#64748b" stroke-width="6"/>
  <line x1="464" y1="220" x2="700" y2="220" stroke="#64748b" stroke-width="6"/>
  <text x="275" y="210" fill="#cbd5e1" font-size="10" text-anchor="middle">Elevator Spokes (900 m)</text>

  <!-- Left Torus Tube Cross-Section -->
  <circle cx="120" cy="220" r="72" fill="none" stroke="#94a3b8" stroke-width="12"/>
  <circle cx="120" cy="220" r="60" fill="#0f172a" stroke="#38bdf8" stroke-width="2.5"/>
  <path d="M 68 242 Q 120 262 172 242" fill="none" stroke="#34d399" stroke-width="4"/>
  <text x="120" y="215" fill="#f8fafc" font-size="10.5" font-weight="700" text-anchor="middle">Habitat Deck</text>
  <text x="120" y="229" fill="#34d399" font-size="9.5" text-anchor="middle">1.00 g • 101.3 kPa</text>
  <text x="120" y="274" fill="#94a3b8" font-size="9.5" text-anchor="middle">r = 65 m • Al-Li 2195</text>
  <text x="120" y="132" fill="#cbd5e1" font-size="10" text-anchor="middle">2.0 m Regolith Sleeve</text>
  <text x="120" y="145" fill="#94a3b8" font-size="9.5" text-anchor="middle">(360 g/cm², 22 mSv/yr)</text>

  <!-- Right Torus Tube Cross-Section -->
  <circle cx="740" cy="220" r="72" fill="none" stroke="#94a3b8" stroke-width="12"/>
  <circle cx="740" cy="220" r="60" fill="#0f172a" stroke="#38bdf8" stroke-width="2.5"/>
  <path d="M 688 242 Q 740 262 792 242" fill="none" stroke="#34d399" stroke-width="4"/>
  <text x="740" y="215" fill="#f8fafc" font-size="10.5" font-weight="700" text-anchor="middle">Agri &amp; ECLSS</text>
  <text x="740" y="229" fill="#34d399" font-size="9.5" text-anchor="middle">250,000 m² Crops</text>
  <text x="740" y="274" fill="#94a3b8" font-size="9.5" text-anchor="middle">98.5% H2O Recovery</text>

  <!-- ShiftVector Patrol Bays -->
  <rect x="695" y="110" width="90" height="24" rx="4" fill="#1e293b" stroke="#34d399" stroke-width="1.5"/>
  <text x="740" y="126" fill="#34d399" font-size="10" font-weight="600" text-anchor="middle">ShiftVector Bays</text>
  <line x1="740" y1="134" x2="740" y2="148" stroke="#34d399" stroke-width="1.5"/>

  <text x="430" y="424" fill="#94a3b8" font-size="10.5" text-anchor="middle">ISRU Regolith Shield: 8.82M metric tons (Lunar/Asteroid) • Structural Hull: 343,000 tons (SF = 3.2)</text>
</svg>"""
    path.write_text(svg, encoding="utf-8")
    return path


def generate_shiftvector_schematic(out_path: str | Path) -> Path:
    path = Path(out_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    svg = """<svg xmlns="http://www.w3.org/2000/svg" width="860" height="360" viewBox="0 0 860 360" style="background:#0b1120;font-family:system-ui,sans-serif;">
  <text x="430" y="28" fill="#f8fafc" font-size="16" font-weight="700" text-anchor="middle">ShiftVector 6U Patrol Craft Schematic (Kevlar Origami + MM-TVC + Debris Phasing)</text>

  <!-- Box 1: Solar Origami -->
  <rect x="24" y="52" width="256" height="270" rx="8" fill="#111827" stroke="#334155" stroke-width="1.5"/>
  <text x="152" y="74" fill="#38bdf8" font-size="12" font-weight="700" text-anchor="middle">1. Kevlar Origami Plenum</text>
  <circle cx="62" cy="118" r="14" fill="#facc15"/>
  <text x="62" y="144" fill="#cbd5e1" font-size="9.5" text-anchor="middle">1,361 W/m²</text>
  <rect x="96" y="96" width="10" height="90" fill="#38bdf8" fill-opacity="0.35" stroke="#38bdf8" stroke-width="2"/>
  <text x="101" y="202" fill="#38bdf8" font-size="9.5" text-anchor="middle">EC Window (5V)</text>
  <polygon points="122,108 242,96 242,186 122,174" fill="#38bdf8" fill-opacity="0.18" stroke="#eab308" stroke-width="2"/>
  <text x="182" y="142" fill="#f8fafc" font-size="10.5" font-weight="600" text-anchor="middle">0.20 L &rarr; 4.00 L</text>
  <text x="182" y="157" fill="#34d399" font-size="9.5" text-anchor="middle">H2O: 151.5 kPa</text>
  <text x="152" y="242" fill="#cbd5e1" font-size="10" text-anchor="middle">0 kPa Solid/Ice at Launch</text>
  <text x="152" y="258" fill="#94a3b8" font-size="9.5" text-anchor="middle">20x Expansion in Orbit</text>
  <text x="152" y="274" fill="#94a3b8" font-size="9.5" text-anchor="middle">ve = 900 m/s (ECLSS Resupply)</text>

  <!-- Box 2: MM-TVC -->
  <rect x="302" y="52" width="256" height="270" rx="8" fill="#111827" stroke="#334155" stroke-width="1.5"/>
  <text x="430" y="74" fill="#f472b6" font-size="12" font-weight="700" text-anchor="middle">2. Moving-Mass TVC</text>
  <rect x="386" y="102" width="88" height="118" fill="#1e293b" stroke="#38bdf8" stroke-width="2"/>
  <line x1="398" y1="160" x2="462" y2="160" stroke="#64748b" stroke-width="3"/>
  <rect x="438" y="148" width="18" height="24" fill="#facc15"/>
  <text x="430" y="130" fill="#facc15" font-size="9.5" text-anchor="middle">2 kg Battery (±10 cm)</text>
  <polygon points="422,220 438,220 430,256" fill="#38bdf8"/>
  <text x="430" y="274" fill="#cbd5e1" font-size="10" text-anchor="middle">τ = r_COM × F = 0.020 N·m</text>
  <text x="430" y="290" fill="#94a3b8" font-size="9.5" text-anchor="middle">90° Slew in 5.635 s (ω &rarr; 0)</text>
  <text x="430" y="306" fill="#34d399" font-size="9.5" text-anchor="middle">Saves 1.5 kg (15%) vs. RCS</text>

  <!-- Box 3: Debris Phasing -->
  <rect x="580" y="52" width="256" height="270" rx="8" fill="#111827" stroke="#334155" stroke-width="1.5"/>
  <text x="708" y="74" fill="#34d399" font-size="12" font-weight="700" text-anchor="middle">3. Orbital Debris Phasing</text>
  <path d="M 605 230 Q 708 125 812 180" fill="none" stroke="#f87171" stroke-width="2" stroke-dasharray="5,4"/>
  <path d="M 605 230 Q 708 100 812 125" fill="none" stroke="#34d399" stroke-width="2.5"/>
  <circle cx="812" cy="180" r="5" fill="#f87171"/>
  <circle cx="812" cy="125" r="5" fill="#34d399"/>
  <line x1="812" y1="125" x2="812" y2="180" stroke="#facc15" stroke-width="1.8"/>
  <text x="760" y="158" fill="#facc15" font-size="10" font-weight="700" text-anchor="end">68.05 km</text>
  <text x="708" y="262" fill="#cbd5e1" font-size="10" text-anchor="middle">Δv = 1.0 m/s (10 s Burn)</text>
  <text x="708" y="278" fill="#94a3b8" font-size="9.5" text-anchor="middle">Δa = 1.805 km • ΔT = 2.233 s</text>
  <text x="708" y="294" fill="#94a3b8" font-size="9.5" text-anchor="middle">4 Orbits (~6.3 hrs) Lead Time</text>
</svg>"""
    path.write_text(svg, encoding="utf-8")
    return path


def generate_deck_layout_diagram(out_path: str | Path) -> Path:
    path = Path(out_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    svg = """<svg xmlns="http://www.w3.org/2000/svg" width="860" height="400" viewBox="0 0 860 400" style="background:#0b1120;font-family:system-ui,sans-serif;">
  <text x="430" y="28" fill="#f8fafc" font-size="16" font-weight="700" text-anchor="middle">Aegis-Torus Interior Tube Cross-Section &amp; Multi-Deck Zoning (r = 65 m, 130 m Width)</text>

  <!-- Outer Shield & Hull -->
  <circle cx="430" cy="215" r="158" fill="none" stroke="#64748b" stroke-width="14"/>
  <circle cx="430" cy="215" r="144" fill="#0f172a" stroke="#38bdf8" stroke-width="3"/>

  <!-- Deck Floors -->
  <line x1="296" y1="265" x2="564" y2="265" stroke="#34d399" stroke-width="3"/>
  <line x1="306" y1="215" x2="554" y2="215" stroke="#38bdf8" stroke-width="2.5"/>
  <line x1="326" y1="165" x2="534" y2="165" stroke="#facc15" stroke-width="2"/>

  <!-- Labels -->
  <text x="430" y="138" fill="#facc15" font-size="11.5" font-weight="700" text-anchor="middle">Upper Agro-Tier (0.93 g): Aeroponic Greens &amp; LED Arrays</text>
  <text x="430" y="192" fill="#38bdf8" font-size="12" font-weight="700" text-anchor="middle">Mid Residential &amp; Civic Deck (0.97 g): Housing, Schools, Medical</text>
  <text x="430" y="244" fill="#34d399" font-size="12" font-weight="700" text-anchor="middle">Main Habitat Floor (1.00 g): Parks, Main Transit, Hydroponic Staples</text>
  <text x="430" y="302" fill="#cbd5e1" font-size="11" font-weight="600" text-anchor="middle">Sub-Floor Utility Deck: ECLSS Water Loops, Sabatier, Power Buses</text>

  <!-- Annotations -->
  <text x="125" y="130" fill="#94a3b8" font-size="10.5" text-anchor="middle">2.0 m Sintered Regolith</text>
  <text x="125" y="145" fill="#94a3b8" font-size="10" text-anchor="middle">(360 g/cm², Non-Rotating)</text>
  <line x1="205" y1="138" x2="288" y2="150" stroke="#94a3b8" stroke-width="1.2"/>

  <text x="735" y="130" fill="#38bdf8" font-size="10.5" text-anchor="middle">Al-Li 2195 Pressure Shell</text>
  <text x="735" y="145" fill="#94a3b8" font-size="10" text-anchor="middle">(t_eff = 5.5 cm, SF = 3.85)</text>
  <line x1="655" y1="138" x2="572" y2="155" stroke="#38bdf8" stroke-width="1.2"/>

  <text x="430" y="390" fill="#94a3b8" font-size="10" text-anchor="middle">Compartmentalized Pressure Bulkheads every 450 m with Emergency Crew-Return Capsules</text>
</svg>"""
    path.write_text(svg, encoding="utf-8")
    return path


def generate_construction_diagram(out_path: str | Path) -> Path:
    path = Path(out_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    svg = """<svg xmlns="http://www.w3.org/2000/svg" width="860" height="300" viewBox="0 0 860 300" style="background:#0b1120;font-family:system-ui,sans-serif;">
  <text x="430" y="28" fill="#f8fafc" font-size="16" font-weight="700" text-anchor="middle">14-Year Phased Assembly &amp; ISRU Deployment Timeline</text>

  <!-- Phase Bars -->
  <rect x="40" y="68" width="180" height="38" rx="6" fill="#1e3a8a" stroke="#38bdf8" stroke-width="2"/>
  <text x="130" y="91" fill="#f8fafc" font-size="11" font-weight="700" text-anchor="middle">Phase 1 (Yr 1-3): Hub &amp; Fleet</text>

  <rect x="235" y="118" width="200" height="38" rx="6" fill="#3f3f46" stroke="#facc15" stroke-width="2"/>
  <text x="335" y="141" fill="#fef08a" font-size="11" font-weight="700" text-anchor="middle">Phase 2 (Yr 4-7): ISRU Shield</text>

  <rect x="450" y="168" width="200" height="38" rx="6" fill="#064e3b" stroke="#34d399" stroke-width="2"/>
  <text x="550" y="191" fill="#d1fae5" font-size="11" font-weight="700" text-anchor="middle">Phase 3 (Yr 8-11): Hull &amp; Spin</text>

  <rect x="665" y="218" width="160" height="38" rx="6" fill="#581c87" stroke="#c084fc" stroke-width="2"/>
  <text x="745" y="241" fill="#f3e8ff" font-size="11" font-weight="700" text-anchor="middle">Phase 4 (Yr 12-14): 10k Pop</text>

  <text x="430" y="282" fill="#94a3b8" font-size="10" text-anchor="middle">ShiftVector 6U Patrol Fleet active from Year 1 to protect construction corridor from orbital debris</text>
</svg>"""
    path.write_text(svg, encoding="utf-8")
    return path
