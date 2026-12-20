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


def generate_3d_aegis_torus_render(out_path: str | Path) -> Path:
    path = Path(out_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    svg = """<svg xmlns="http://www.w3.org/2000/svg" width="860" height="460" viewBox="0 0 860 460" style="background:#050814;font-family:system-ui,sans-serif;">
  <defs>
    <radialGradient id="torusGrad" cx="50%" cy="45%" r="55%">
      <stop offset="0%" stop-color="#38bdf8" stop-opacity="0.25"/>
      <stop offset="100%" stop-color="#0f172a" stop-opacity="0.95"/>
    </radialGradient>
    <linearGradient id="wingGrad" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#1e3a8a"/>
      <stop offset="50%" stop-color="#2563eb"/>
      <stop offset="100%" stop-color="#1e3a8a"/>
    </linearGradient>
  </defs>
  <text x="430" y="28" fill="#f8fafc" font-size="16" font-weight="700" text-anchor="middle">3D Isometric Exterior Render: Aegis-Torus Free-Space Settlement (R = 900 m)</text>

  <!-- Stars -->
  <circle cx="90" cy="70" r="1.2" fill="#94a3b8"/><circle cx="770" cy="85" r="1.5" fill="#e2e8f0"/>
  <circle cx="140" cy="390" r="1.2" fill="#94a3b8"/><circle cx="720" cy="380" r="1.3" fill="#cbd5e1"/>

  <!-- Outer 3D Torus Shadow & Regolith Sleeve -->
  <ellipse cx="430" cy="245" rx="310" ry="125" fill="none" stroke="#475569" stroke-width="46"/>
  <ellipse cx="430" cy="238" rx="310" ry="125" fill="none" stroke="#94a3b8" stroke-width="38"/>
  <ellipse cx="430" cy="238" rx="310" ry="125" fill="none" stroke="#38bdf8" stroke-width="2" stroke-dasharray="10,6"/>

  <!-- 6 Radial Elevator Spokes in Perspective -->
  <line x1="120" y1="238" x2="740" y2="238" stroke="#64748b" stroke-width="6"/>
  <line x1="275" y1="130" x2="585" y2="346" stroke="#64748b" stroke-width="5"/>
  <line x1="585" y1="130" x2="275" y2="346" stroke="#64748b" stroke-width="5"/>

  <!-- Non-Rotating Solar Wings -->
  <polygon points="340,72 520,72 505,112 355,112" fill="url(#wingGrad)" stroke="#38bdf8" stroke-width="1.5"/>
  <polygon points="355,368 505,368 520,408 340,408" fill="#7f1d1d" stroke="#f87171" stroke-width="1.5"/>
  <line x1="430" y1="112" x2="430" y2="368" stroke="#cbd5e1" stroke-width="5"/>

  <!-- Central Zero-G Hub Cylinder -->
  <ellipse cx="430" cy="238" rx="48" ry="26" fill="#1e293b" stroke="#38bdf8" stroke-width="2.5"/>
  <ellipse cx="430" cy="224" rx="48" ry="22" fill="#0f172a" stroke="#facc15" stroke-width="2"/>
  <text x="430" y="228" fill="#f8fafc" font-size="10.5" font-weight="700" text-anchor="middle">0-g Hub</text>

  <!-- ShiftVector Patrol Craft in Orbit -->
  <rect x="690" y="95" width="22" height="12" rx="2" fill="#34d399" stroke="#f8fafc" stroke-width="1"/>
  <text x="701" y="88" fill="#34d399" font-size="9.5" font-weight="600" text-anchor="middle">ShiftVector Patrol</text>
  <rect x="135" y="102" width="22" height="12" rx="2" fill="#34d399" stroke="#f8fafc" stroke-width="1"/>
  <text x="146" y="95" fill="#34d399" font-size="9.5" font-weight="600" text-anchor="middle">ShiftVector Patrol</text>

  <!-- Callouts -->
  <text x="430" y="62" fill="#38bdf8" font-size="10.5" font-weight="600" text-anchor="middle">293,902 m² GaAs Solar Array (120 MW)</text>
  <text x="430" y="425" fill="#f87171" font-size="10.5" font-weight="600" text-anchor="middle">155,242 m² Thermal Radiators (295 K)</text>
  <text x="430" y="446" fill="#94a3b8" font-size="10" text-anchor="middle">2.0 m Sintered Regolith Shield (360 g/cm²) • 1.0 rpm Rotating Torus (1.006 g) • 10,000 Residents</text>
</svg>"""
    path.write_text(svg, encoding="utf-8")
    return path


def generate_3d_interior_render(out_path: str | Path) -> Path:
    path = Path(out_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    svg = """<svg xmlns="http://www.w3.org/2000/svg" width="860" height="400" viewBox="0 0 860 400" style="background:#0b1120;font-family:system-ui,sans-serif;">
  <defs>
    <linearGradient id="skyDome" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#0284c7" stop-opacity="0.45"/>
      <stop offset="100%" stop-color="#0f172a" stop-opacity="0.95"/>
    </linearGradient>
  </defs>
  <text x="430" y="28" fill="#f8fafc" font-size="16" font-weight="700" text-anchor="middle">3D Perspective Interior Render: Torus Residential &amp; Agricultural Terrace (1.00 g)</text>

  <!-- Curved Torus Sky & Horizon -->
  <rect x="40" y="48" width="780" height="310" rx="10" fill="url(#skyDome)" stroke="#334155" stroke-width="2"/>
  <path d="M 40 280 Q 430 220 820 280 L 820 358 L 40 358 Z" fill="#064e3b" stroke="#34d399" stroke-width="2"/>
  <!-- Water Canal -->
  <path d="M 350 358 L 410 250 L 450 250 L 510 358 Z" fill="#0369a1" stroke="#38bdf8" stroke-width="1.5"/>

  <!-- Terraced Residential Modules (Left) -->
  <rect x="95" y="235" width="75" height="55" fill="#1e293b" stroke="#38bdf8" stroke-width="1.5"/>
  <rect x="185" y="220" width="85" height="62" fill="#1e293b" stroke="#38bdf8" stroke-width="1.5"/>
  <rect x="115" y="190" width="60" height="45" fill="#334155" stroke="#94a3b8" stroke-width="1"/>
  <text x="185" y="315" fill="#e0f2fe" font-size="11" font-weight="600" text-anchor="middle">Terraced Residential Neighborhoods</text>

  <!-- Hydroponic Agro-Tiers (Right) -->
  <rect x="570" y="215" width="190" height="18" fill="#14532d" stroke="#4ade80" stroke-width="1.5"/>
  <rect x="580" y="242" width="190" height="18" fill="#14532d" stroke="#4ade80" stroke-width="1.5"/>
  <rect x="590" y="269" width="190" height="18" fill="#14532d" stroke="#4ade80" stroke-width="1.5"/>
  <text x="675" y="315" fill="#bbf7d0" font-size="11" font-weight="600" text-anchor="middle">Multi-Tier Hydroponic Crop Bays (250,000 m²)</text>

  <!-- Overhead Circadian LED Strip -->
  <path d="M 120 82 Q 430 58 740 82" fill="none" stroke="#fef08a" stroke-width="4" stroke-dasharray="14,6"/>
  <text x="430" y="102" fill="#fef08a" font-size="11" font-weight="600" text-anchor="middle">Circadian Full-Spectrum LED Sky-Strip (Day/Night Cycle)</text>

  <text x="430" y="384" fill="#94a3b8" font-size="10" text-anchor="middle">Central Water Canal &amp; Parklands • 101.3 kPa N2/O2 Atmosphere • Upward-Curving 5.65 km Torus Floor</text>
</svg>"""
    path.write_text(svg, encoding="utf-8")
    return path


def generate_3d_shiftvector_render(out_path: str | Path) -> Path:
    path = Path(out_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    svg = """<svg xmlns="http://www.w3.org/2000/svg" width="860" height="380" viewBox="0 0 860 380" style="background:#050814;font-family:system-ui,sans-serif;">
  <text x="430" y="28" fill="#f8fafc" font-size="16" font-weight="700" text-anchor="middle">3D Isometric Cutaway Render: ShiftVector 6U Patrol Spacecraft (10 kg)</text>

  <!-- 6U Isometric Chassis -->
  <polygon points="180,140 420,90 540,150 300,200" fill="#1e293b" stroke="#38bdf8" stroke-width="2"/>
  <polygon points="180,140 300,200 300,295 180,235" fill="#0f172a" stroke="#38bdf8" stroke-width="2"/>
  <polygon points="300,200 540,150 540,245 300,295" fill="#111827" stroke="#38bdf8" stroke-width="2"/>

  <!-- Electrochromic Window on Top Face -->
  <polygon points="235,142 365,115 430,147 300,174" fill="#38bdf8" fill-opacity="0.35" stroke="#facc15" stroke-width="2"/>
  <text x="330" y="102" fill="#facc15" font-size="10.5" font-weight="600" text-anchor="middle">Electrochromic Solar Window (5V Clear / 0V Opaque)</text>

  <!-- Internal Linear Rail + Sliding 2kg Battery -->
  <line x1="330" y1="245" x2="505" y2="208" stroke="#94a3b8" stroke-width="4"/>
  <polygon points="415,212 455,204 475,214 435,222" fill="#facc15" stroke="#fef08a" stroke-width="1.5"/>
  <polygon points="415,212 435,222 435,248 415,238" fill="#ca8a04" stroke="#fef08a" stroke-width="1"/>
  <text x="445" y="322" fill="#facc15" font-size="10.5" font-weight="600" text-anchor="middle">2 kg Sliding Battery Pack (±10 cm Lead Screw)</text>

  <!-- Deployed 20x Kevlar Origami Bellows -->
  <polygon points="540,168 655,145 695,185 695,245 655,265 540,235" fill="#38bdf8" fill-opacity="0.20" stroke="#eab308" stroke-width="2.5"/>
  <line x1="578" y1="160" x2="578" y2="245" stroke="#eab308" stroke-width="1.5" stroke-dasharray="4,3"/>
  <line x1="618" y1="152" x2="618" y2="255" stroke="#eab308" stroke-width="1.5" stroke-dasharray="4,3"/>
  <text x="645" y="132" fill="#eab308" font-size="10.5" font-weight="600" text-anchor="middle">20x Kevlar Origami Plenum (4.00 L, 151.5 kPa)</text>

  <!-- Fixed 1N Nozzle + Plume -->
  <polygon points="695,202 732,190 732,240 695,228" fill="#64748b" stroke="#cbd5e1" stroke-width="1.5"/>
  <polygon points="732,195 815,175 815,255 732,235" fill="#38bdf8" fill-opacity="0.45"/>
  <text x="765" y="275" fill="#38bdf8" font-size="10.5" font-weight="600" text-anchor="middle">Fixed 1 N Nozzle (900 m/s H2O)</text>

  <text x="430" y="362" fill="#94a3b8" font-size="10" text-anchor="middle">Zero-Pressure Solid/Ice Launch (0.20 L) • 15% Hardware Mass Saved vs. 8-Thruster RCS</text>
</svg>"""
    path.write_text(svg, encoding="utf-8")
    return path
