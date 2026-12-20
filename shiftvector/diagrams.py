"""Generate parameterized 2D engineering schematics and depth-sorted 3D CAD SVG renders."""

from html import escape
from pathlib import Path
import math
import numpy as np

from .config import CubeSatConfig
from .habitat import HabitatSummary, compute_deck_gravity_profile, compute_habitat_engineering
from .mm_tvc import MMTVCResult
from .orbital_avoidance import OrbitalAvoidanceResult
from .sublimation import SublimationResult


def _shade_hex(base_rgb: tuple[int, int, int], factor: float) -> str:
    r = max(0, min(255, int(round(base_rgb[0] * factor))))
    g = max(0, min(255, int(round(base_rgb[1] * factor))))
    b = max(0, min(255, int(round(base_rgb[2] * factor))))
    return f"#{r:02x}{g:02x}{b:02x}"


class _CADScene3D:
    """Minimal pure-Python/NumPy 3D CAD polygon projector with z-sorting and directional shading."""

    def __init__(
        self,
        yaw_deg: float = 32.0,
        pitch_deg: float = 24.0,
        roll_deg: float = 0.0,
        cx: float = 430.0,
        cy: float = 240.0,
        scale: float = 1.0,
        cam_dist: float = 4500.0,
    ) -> None:
        a = math.radians(yaw_deg)
        b = math.radians(pitch_deg)
        g = math.radians(roll_deg)
        rz = np.array([[math.cos(a), -math.sin(a), 0.0], [math.sin(a), math.cos(a), 0.0], [0.0, 0.0, 1.0]])
        rx = np.array([[1.0, 0.0, 0.0], [0.0, math.cos(b), -math.sin(b)], [0.0, math.sin(b), math.cos(b)]])
        ry = np.array([[math.cos(g), 0.0, math.sin(g)], [0.0, 1.0, 0.0], [-math.sin(g), 0.0, math.cos(g)]])
        self.rot = rx @ ry @ rz
        self.cx = cx
        self.cy = cy
        self.scale = scale
        self.cam_dist = cam_dist
        self.light = np.array([0.42, -0.58, 0.70])
        self.light /= np.linalg.norm(self.light)
        self.items: list[tuple[float, str]] = []

    def project(self, pt: np.ndarray) -> tuple[float, float, float]:
        p = self.rot @ pt
        # Camera sits along +z in view coordinates; y points down on screen
        denom = max(1e-3, 1.0 - p[2] / self.cam_dist)
        sx = self.cx + (p[0] * self.scale) / denom
        sy = self.cy - (p[1] * self.scale) / denom
        return sx, sy, float(p[2])

    def add_quad(
        self,
        pts: list[np.ndarray],
        base_rgb: tuple[int, int, int],
        stroke: str = "#0f172a",
        stroke_w: float = 0.6,
        opacity: float = 1.0,
        double_sided: bool = True,
        z_bias: float = 0.0,
    ) -> None:
        v_rot = [self.rot @ np.asarray(p, dtype=float) for p in pts]
        e1 = v_rot[1] - v_rot[0]
        e2 = v_rot[2] - v_rot[0]
        norm = np.cross(e1, e2)
        n_len = float(np.linalg.norm(norm))
        if n_len < 1e-9:
            return
        n_unit = norm / n_len
        if not double_sided and n_unit[2] < 0.0:
            return
        diff = abs(float(np.dot(n_unit, self.light)))
        shade = 0.42 + 0.58 * diff
        fill = _shade_hex(base_rgb, shade)

        proj = [self.project(np.asarray(p, dtype=float)) for p in pts]
        z_avg = sum(p[2] for p in proj) / len(proj) + z_bias
        pts_str = " ".join(f"{p[0]:.1f},{p[1]:.1f}" for p in proj)
        op_attr = f' fill-opacity="{opacity:.2f}"' if opacity < 0.99 else ""
        svg = (
            f'<polygon points="{pts_str}" fill="{fill}"{op_attr} '
            f'stroke="{stroke}" stroke-width="{stroke_w:.2f}" stroke-linejoin="round"/>'
        )
        self.items.append((z_avg, svg))

    def add_box(
        self,
        center: tuple[float, float, float],
        size: tuple[float, float, float],
        base_rgb: tuple[int, int, int],
        stroke: str = "#1e293b",
        stroke_w: float = 0.8,
        opacity: float = 1.0,
        skip_faces: set[str] | None = None,
    ) -> None:
        cx, cy, cz = center
        hx, hy, hz = size[0] / 2.0, size[1] / 2.0, size[2] / 2.0
        v = {
            "000": np.array([cx - hx, cy - hy, cz - hz]),
            "100": np.array([cx + hx, cy - hy, cz - hz]),
            "110": np.array([cx + hx, cy + hy, cz - hz]),
            "010": np.array([cx - hx, cy + hy, cz - hz]),
            "001": np.array([cx - hx, cy - hy, cz + hz]),
            "101": np.array([cx + hx, cy - hy, cz + hz]),
            "111": np.array([cx + hx, cy + hy, cz + hz]),
            "011": np.array([cx - hx, cy + hy, cz + hz]),
        }
        faces = {
            "top": [v["001"], v["101"], v["111"], v["011"]],
            "bottom": [v["000"], v["010"], v["110"], v["100"]],
            "front": [v["000"], v["100"], v["101"], v["001"]],
            "back": [v["010"], v["011"], v["111"], v["110"]],
            "right": [v["100"], v["110"], v["111"], v["101"]],
            "left": [v["000"], v["001"], v["011"], v["010"]],
        }
        skip = skip_faces or set()
        for fname, quad in faces.items():
            if fname not in skip:
                self.add_quad(quad, base_rgb, stroke=stroke, stroke_w=stroke_w, opacity=opacity)

    def add_line(
        self,
        p1: np.ndarray,
        p2: np.ndarray,
        stroke: str,
        width: float = 2.0,
        dasharray: str = "",
        z_bias: float = 0.0,
    ) -> None:
        a = self.project(np.asarray(p1, dtype=float))
        b = self.project(np.asarray(p2, dtype=float))
        z_avg = 0.5 * (a[2] + b[2]) + z_bias
        da = f' stroke-dasharray="{dasharray}"' if dasharray else ""
        svg = (
            f'<line x1="{a[0]:.1f}" y1="{a[1]:.1f}" x2="{b[0]:.1f}" y2="{b[1]:.1f}" '
            f'stroke="{stroke}" stroke-width="{width:.1f}" stroke-linecap="round"{da}/>'
        )
        self.items.append((z_avg, svg))

    def render_sorted(self) -> str:
        # Sort back-to-front (smaller z first)
        ordered = sorted(self.items, key=lambda item: item[0])
        return "\n  ".join(item[1] for item in ordered)


def _callout(
    anchor_xy: tuple[float, float],
    label_xy: tuple[float, float],
    title: str,
    subtitle: str,
    color: str = "#38bdf8",
    align: str = "start",
    elbow_x: float | None = None,
) -> str:
    ax, ay = anchor_xy
    lx, ly = label_xy
    ex = elbow_x if elbow_x is not None else (lx + (-14 if align == "end" else 14))
    return (
        f'<circle cx="{ax:.1f}" cy="{ay:.1f}" r="3.2" fill="{color}"/>\n'
        f'  <polyline points="{ax:.1f},{ay:.1f} {ex:.1f},{ly - 3:.1f} {lx:.1f},{ly - 3:.1f}" '
        f'fill="none" stroke="{color}" stroke-width="1.2" stroke-opacity="0.9"/>\n'
        f'  <text x="{lx:.1f}" y="{ly - 6:.1f}" fill="{color}" font-size="10.5" font-weight="700" '
        f'text-anchor="{align}">{escape(title)}</text>\n'
        f'  <text x="{lx:.1f}" y="{ly + 8:.1f}" fill="#cbd5e1" font-size="9.5" '
        f'text-anchor="{align}">{escape(subtitle)}</text>'
    )


def generate_aegis_torus_diagram(out_path: str | Path, hab: HabitatSummary | None = None) -> Path:
    """Generate parameterized Aegis-Torus cross-section schematic from HabitatSummary."""
    h = hab or compute_habitat_engineering()
    path = Path(out_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    shield_mt = h.shield_mass_tons / 1e6
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="880" height="460" viewBox="0 0 880 460" style="background:#0b1120;font-family:system-ui,sans-serif;">
  <text x="440" y="28" fill="#f8fafc" font-size="15.5" font-weight="700" text-anchor="middle">Aegis-Torus Free-Space Habitat Engineering Cross-Section (R = {h.major_radius_m:.0f} m, {h.rpm:.1f} rpm = {h.artificial_gravity_g:.3f} g)</text>

  <!-- Solar & Radiator Wings (Non-Rotating) -->
  <rect x="310" y="50" width="260" height="26" rx="4" fill="#1e3a8a" stroke="#38bdf8" stroke-width="1.5"/>
  <text x="440" y="67" fill="#e0f2fe" font-size="10.5" font-weight="600" text-anchor="middle">Solar Arrays ({h.solar_array_area_m2:,.0f} m², {h.total_power_mw:.0f} MW)</text>
  <rect x="305" y="384" width="270" height="26" rx="4" fill="#7f1d1d" stroke="#f87171" stroke-width="1.5"/>
  <text x="440" y="401" fill="#fee2e2" font-size="10.5" font-weight="600" text-anchor="middle">Waste-Heat Radiators ({h.radiator_area_m2:,.0f} m², 295 K)</text>

  <!-- Central Zero-G Hub & Bearings -->
  <line x1="440" y1="76" x2="440" y2="384" stroke="#475569" stroke-width="4"/>
  <circle cx="440" cy="230" r="36" fill="#1e293b" stroke="#38bdf8" stroke-width="2.5"/>
  <text x="440" y="226" fill="#38bdf8" font-size="11" font-weight="700" text-anchor="middle">0-g Hub</text>
  <text x="440" y="241" fill="#cbd5e1" font-size="9.5" text-anchor="middle">R_hub = {h.hub_radius_m:.0f} m</text>

  <!-- Magnetic Bearings / Seals -->
  <circle cx="440" cy="230" r="49" fill="none" stroke="#facc15" stroke-width="2" stroke-dasharray="6,4"/>
  <text x="440" y="138" fill="#facc15" font-size="10.5" font-weight="600" text-anchor="middle">Magnetic Bearings &amp; Ferrofluid Seals</text>
  <text x="440" y="152" fill="#94a3b8" font-size="9.5" text-anchor="middle">({h.bearing_seal_power_mw:.1f} MW, {h.hub_seal_rim_speed_m_s:.2f} m/s rim, {h.daily_seal_leak_n2_o2_kg:.1f} kg/d N2/O2)</text>
  <line x1="440" y1="158" x2="440" y2="181" stroke="#facc15" stroke-width="1.3"/>

  <!-- Spokes -->
  <line x1="184" y1="230" x2="404" y2="230" stroke="#64748b" stroke-width="6"/>
  <line x1="476" y1="230" x2="696" y2="230" stroke="#64748b" stroke-width="6"/>
  <text x="292" y="216" fill="#cbd5e1" font-size="9.5" text-anchor="middle">6 Maglev Spokes ({h.maglev_speed_m_s:.0f} m/s)</text>
  <text x="588" y="216" fill="#94a3b8" font-size="9.5" text-anchor="middle">Coriolis a = {h.maglev_coriolis_accel_m_s2:.2f} m/s²</text>

  <!-- Left Torus Tube Cross-Section (with 4.0 m clearance gap) -->
  <circle cx="116" cy="230" r="80" fill="none" stroke="#94a3b8" stroke-width="11"/>
  <circle cx="116" cy="230" r="65" fill="#0f172a" stroke="#38bdf8" stroke-width="2.5"/>
  <path d="M 62 252 Q 116 272 170 252" fill="none" stroke="#34d399" stroke-width="3.5"/>
  <text x="116" y="216" fill="#f8fafc" font-size="10.5" font-weight="700" text-anchor="middle">Habitat Deck</text>
  <text x="116" y="232" fill="#34d399" font-size="9.5" text-anchor="middle">{h.artificial_gravity_g:.3f} g • 101.3 kPa</text>
  <text x="116" y="274" fill="#94a3b8" font-size="9" text-anchor="middle">r={h.minor_radius_m:.0f} m • Al-Li 2195</text>
  <text x="116" y="118" fill="#cbd5e1" font-size="10" font-weight="600" text-anchor="middle">{h.shield_thickness_m:.1f} m Regolith Sleeve</text>
  <text x="116" y="132" fill="#94a3b8" font-size="9.5" text-anchor="middle">({h.shield_areal_density_g_cm2:.0f} g/cm², {h.annual_dose_msv:.2f} mSv/yr L5)</text>
  <text x="116" y="334" fill="#38bdf8" font-size="9.5" text-anchor="middle">{h.hull_to_shield_clearance_m:.1f} m Clearance (r_in={h.shield_inner_radius_m:.0f} m)</text>

  <!-- Right Torus Tube Cross-Section -->
  <circle cx="764" cy="230" r="80" fill="none" stroke="#94a3b8" stroke-width="11"/>
  <circle cx="764" cy="230" r="65" fill="#0f172a" stroke="#38bdf8" stroke-width="2.5"/>
  <path d="M 710 252 Q 764 272 818 252" fill="none" stroke="#34d399" stroke-width="3.5"/>
  <text x="764" y="216" fill="#f8fafc" font-size="10.5" font-weight="700" text-anchor="middle">Agri &amp; ECLSS</text>
  <text x="764" y="232" fill="#34d399" font-size="9.5" text-anchor="middle">{h.crop_area_m2:,.0f} m² Crops</text>
  <text x="764" y="274" fill="#94a3b8" font-size="9" text-anchor="middle">98.5% H2O Recovery</text>

  <!-- ShiftVector Patrol Bays -->
  <rect x="704" y="102" width="120" height="24" rx="4" fill="#1e293b" stroke="#34d399" stroke-width="1.5"/>
  <text x="764" y="118" fill="#34d399" font-size="10" font-weight="600" text-anchor="middle">ShiftVector Bays (100x)</text>
  <line x1="764" y1="126" x2="764" y2="146" stroke="#34d399" stroke-width="1.5"/>

  <text x="440" y="438" fill="#94a3b8" font-size="10" text-anchor="middle">ISRU Shield: {shield_mt:.2f}M t ({h.shield_mass_tons:,.0f} t) • Rotating Hull: {h.hull_mass_tons:,.0f} t (SF = {h.safety_factor:.2f}, Torus vM SF = {h.torus_safety_factor:.2f}, I_zz/I_xx = {h.rotational_inertia_ratio:.3f})</text>
</svg>"""
    path.write_text(svg, encoding="utf-8")
    return path


def generate_shiftvector_schematic(
    out_path: str | Path,
    cfg: CubeSatConfig | None = None,
    sub_res: SublimationResult | None = None,
    tvc_res: MMTVCResult | None = None,
    orb_res: OrbitalAvoidanceResult | None = None,
) -> Path:
    """Generate XML-valid 3-stage ShiftVector 6U craft schematic using computed telemetry."""
    c = cfg or CubeSatConfig()
    peak_kpa = sub_res.peak_pressure_kpa if sub_res else 151.51
    fold_l = c.plenum_folded_volume_m3 * 1000.0
    dep_l = sub_res.deployed_volume_l if sub_res else (c.plenum_deployed_volume_m3 * 1000.0)
    slew_s = tvc_res.slew_duration_s if tvc_res else 5.635
    tau_nm = c.max_com_offset_m * c.nominal_thrust_n
    miss_km = orb_res.final_miss_distance_km if orb_res else 68.05
    da_km = orb_res.delta_a_km if orb_res else 1.805
    dt_s = orb_res.delta_period_s if orb_res else 2.233
    dv = orb_res.delta_v_m_s if orb_res else 1.0

    path = Path(out_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="860" height="360" viewBox="0 0 860 360" style="background:#0b1120;font-family:system-ui,sans-serif;">
  <text x="430" y="28" fill="#f8fafc" font-size="16" font-weight="700" text-anchor="middle">ShiftVector 6U Patrol Craft Schematic (Kevlar Origami + MM-TVC + Debris Phasing)</text>

  <!-- Box 1: Solar Origami -->
  <rect x="24" y="52" width="256" height="270" rx="8" fill="#111827" stroke="#334155" stroke-width="1.5"/>
  <text x="152" y="74" fill="#38bdf8" font-size="12" font-weight="700" text-anchor="middle">1. Kevlar Origami Plenum</text>
  <circle cx="62" cy="118" r="14" fill="#facc15"/>
  <text x="62" y="144" fill="#cbd5e1" font-size="9.5" text-anchor="middle">1,361 W/m²</text>
  <rect x="96" y="96" width="10" height="90" fill="#38bdf8" fill-opacity="0.35" stroke="#38bdf8" stroke-width="2"/>
  <text x="101" y="202" fill="#38bdf8" font-size="9.5" text-anchor="middle">EC Window (5V)</text>
  <polygon points="122,108 242,96 242,186 122,174" fill="#38bdf8" fill-opacity="0.18" stroke="#eab308" stroke-width="2"/>
  <text x="182" y="142" fill="#f8fafc" font-size="10.5" font-weight="600" text-anchor="middle">{fold_l:.2f} L → {dep_l:.2f} L</text>
  <text x="182" y="157" fill="#34d399" font-size="9.5" text-anchor="middle">H2O: {peak_kpa:.2f} kPa</text>
  <text x="152" y="242" fill="#cbd5e1" font-size="10" text-anchor="middle">0 kPa Solid/Ice at Launch</text>
  <text x="152" y="258" fill="#94a3b8" font-size="9.5" text-anchor="middle">20x Expansion in Orbit</text>
  <text x="152" y="274" fill="#94a3b8" font-size="9.5" text-anchor="middle">ve = {c.exhaust_velocity_m_s:.0f} m/s (ECLSS Resupply)</text>

  <!-- Box 2: MM-TVC -->
  <rect x="302" y="52" width="256" height="270" rx="8" fill="#111827" stroke="#334155" stroke-width="1.5"/>
  <text x="430" y="74" fill="#f472b6" font-size="12" font-weight="700" text-anchor="middle">2. Moving-Mass TVC</text>
  <rect x="386" y="102" width="88" height="118" fill="#1e293b" stroke="#38bdf8" stroke-width="2"/>
  <line x1="398" y1="160" x2="462" y2="160" stroke="#64748b" stroke-width="3"/>
  <rect x="438" y="148" width="18" height="24" fill="#facc15"/>
  <text x="430" y="130" fill="#facc15" font-size="9.5" text-anchor="middle">{c.moving_mass_kg:.1f} kg Battery (±{c.max_rail_offset_m*100:.0f} cm)</text>
  <polygon points="422,220 438,220 430,256" fill="#38bdf8"/>
  <text x="430" y="274" fill="#cbd5e1" font-size="10" text-anchor="middle">τ = r_COM × F = {tau_nm:.3f} N·m</text>
  <text x="430" y="290" fill="#94a3b8" font-size="9.5" text-anchor="middle">90° Slew in {slew_s:.3f} s (ω → 0)</text>
  <text x="430" y="306" fill="#34d399" font-size="9.5" text-anchor="middle">Saves 1.5 kg (15%) vs. RCS</text>

  <!-- Box 3: Debris Phasing -->
  <rect x="580" y="52" width="256" height="270" rx="8" fill="#111827" stroke="#334155" stroke-width="1.5"/>
  <text x="708" y="74" fill="#34d399" font-size="12" font-weight="700" text-anchor="middle">3. Orbital Debris Phasing</text>
  <path d="M 605 230 Q 708 125 812 180" fill="none" stroke="#f87171" stroke-width="2" stroke-dasharray="5,4"/>
  <path d="M 605 230 Q 708 100 812 125" fill="none" stroke="#34d399" stroke-width="2.5"/>
  <circle cx="812" cy="180" r="5" fill="#f87171"/>
  <circle cx="812" cy="125" r="5" fill="#34d399"/>
  <line x1="812" y1="125" x2="812" y2="180" stroke="#facc15" stroke-width="1.8"/>
  <text x="795" y="156" fill="#facc15" font-size="10" font-weight="700" text-anchor="end">{miss_km:.2f} km</text>
  <text x="708" y="262" fill="#cbd5e1" font-size="10" text-anchor="middle">Δv = {dv:.1f} m/s ({c.phasing_burn_duration_s:.0f} s Burn)</text>
  <text x="708" y="278" fill="#94a3b8" font-size="9.5" text-anchor="middle">Δa = {da_km:.3f} km • ΔT = {dt_s:.3f} s</text>
  <text x="708" y="294" fill="#94a3b8" font-size="9.5" text-anchor="middle">{c.avoidance_lead_orbits} Orbits (~6.3 hrs) Lead Time</text>
</svg>"""
    path.write_text(svg, encoding="utf-8")
    return path


def generate_deck_layout_diagram(out_path: str | Path, hab: HabitatSummary | None = None) -> Path:
    """Generate clean non-overlapping torus tube interior zoning diagram from HabitatSummary."""
    h = hab or compute_habitat_engineering()
    decks = compute_deck_gravity_profile(h.major_radius_m, h.rpm)
    g_sub = decks[0]["gravity_g"]
    g_main = decks[1]["gravity_g"]
    g_mid = decks[2]["gravity_g"]
    g_upper = decks[3]["gravity_g"]

    path = Path(out_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="900" height="420" viewBox="0 0 900 420" style="background:#0b1120;font-family:system-ui,sans-serif;">
  <text x="450" y="28" fill="#f8fafc" font-size="15.5" font-weight="700" text-anchor="middle">Aegis-Torus Interior Tube Cross-Section &amp; Multi-Deck Zoning (r = {h.minor_radius_m:.0f} m, {2*h.minor_radius_m:.0f} m Diameter)</text>

  <!-- Outer Shield Sleeve & 4.0 m Clearance & Al-Li Hull -->
  <circle cx="450" cy="215" r="158" fill="none" stroke="#64748b" stroke-width="14"/>
  <circle cx="450" cy="215" r="145" fill="none" stroke="#334155" stroke-width="6" stroke-dasharray="5,4"/>
  <circle cx="450" cy="215" r="136" fill="#0f172a" stroke="#38bdf8" stroke-width="3"/>

  <!-- Deck Floors (inside r = 136 px) -->
  <line x1="336" y1="285" x2="564" y2="285" stroke="#94a3b8" stroke-width="2.5"/>
  <line x1="322" y1="248" x2="578" y2="248" stroke="#34d399" stroke-width="3"/>
  <line x1="316" y1="200" x2="584" y2="200" stroke="#38bdf8" stroke-width="2.5"/>
  <line x1="336" y1="150" x2="564" y2="150" stroke="#facc15" stroke-width="2"/>

  <!-- Interior Deck Labels (compact & strictly inside chord widths) -->
  <text x="450" y="138" fill="#facc15" font-size="10.5" font-weight="700" text-anchor="middle">Upper Agro-Tier ({g_upper:.3f} g)</text>
  <text x="450" y="176" fill="#38bdf8" font-size="10.5" font-weight="700" text-anchor="middle">Mid Residential &amp; Civic ({g_mid:.3f} g)</text>
  <text x="450" y="191" fill="#cbd5e1" font-size="9.2" text-anchor="middle">Housing, Schools, Medical</text>
  <text x="450" y="226" fill="#34d399" font-size="10.5" font-weight="700" text-anchor="middle">Main Habitat Floor ({g_main:.3f} g)</text>
  <text x="450" y="240" fill="#cbd5e1" font-size="9.2" text-anchor="middle">Parks, Transit, Hydroponic Staples</text>
  <text x="450" y="271" fill="#e2e8f0" font-size="10" font-weight="600" text-anchor="middle">Sub-Floor Utility ({g_sub:.3f} g)</text>
  <text x="450" y="308" fill="#94a3b8" font-size="9.2" text-anchor="middle">SCWO, Sabatier &amp; Water Loops</text>

  <!-- Left Margin Annotations -->
  <text x="26" y="108" fill="#cbd5e1" font-size="10.5" font-weight="600" text-anchor="start">{h.shield_thickness_m:.1f} m Sintered Regolith</text>
  <text x="26" y="122" fill="#94a3b8" font-size="9.5" text-anchor="start">{h.shield_areal_density_g_cm2:.0f} g/cm² • Non-Rotating</text>
  <polyline points="200,112 296,112 315,130" fill="none" stroke="#94a3b8" stroke-width="1.2"/>

  <text x="26" y="206" fill="#94a3b8" font-size="10.5" font-weight="600" text-anchor="start">{h.hull_to_shield_clearance_m:.1f} m Radial Clearance</text>
  <text x="26" y="220" fill="#64748b" font-size="9.5" text-anchor="start">Whipple Bumpers &amp; Inspection Gap</text>
  <polyline points="200,210 278,210 305,215" fill="none" stroke="#64748b" stroke-width="1.2"/>

  <!-- Right Margin Annotations -->
  <text x="874" y="108" fill="#38bdf8" font-size="10.5" font-weight="600" text-anchor="end">Al-Li 2195 Pressure Shell</text>
  <text x="874" y="122" fill="#94a3b8" font-size="9.5" text-anchor="end">t_eff = {h.hull_thickness_m*100:.1f} cm • σ_comb = {h.combined_hoop_stress_mpa:.1f} MPa (SF {h.safety_factor:.2f})</text>
  <polyline points="692,112 606,112 565,140" fill="none" stroke="#38bdf8" stroke-width="1.2"/>

  <text x="874" y="206" fill="#f472b6" font-size="10.5" font-weight="600" text-anchor="end">Toroidal Membrane Stress</text>
  <text x="874" y="220" fill="#94a3b8" font-size="9.5" text-anchor="end">σ_vM = {h.torus_von_mises_mpa:.1f} MPa (SF {h.torus_safety_factor:.2f})</text>
  <polyline points="692,210 618,210 586,215" fill="none" stroke="#f472b6" stroke-width="1.2"/>

  <text x="450" y="400" fill="#94a3b8" font-size="10" text-anchor="middle">Compartmentalized Pressure Bulkheads every 450 m with Emergency Crew-Return Capsules • 101.3 kPa N2/O2</text>
</svg>"""
    path.write_text(svg, encoding="utf-8")
    return path


def generate_construction_diagram(out_path: str | Path, hab: HabitatSummary | None = None) -> Path:
    h = hab or compute_habitat_engineering()
    rate_mt_yr = (h.shield_mass_tons / 4.0) / 1e6
    path = Path(out_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="880" height="320" viewBox="0 0 880 320" style="background:#0b1120;font-family:system-ui,sans-serif;">
  <text x="440" y="28" fill="#f8fafc" font-size="16" font-weight="700" text-anchor="middle">14-Year Phased Assembly &amp; Lunar ISRU Deployment Timeline</text>

  <!-- Year Axis -->
  <line x1="40" y1="54" x2="840" y2="54" stroke="#334155" stroke-width="1.5"/>
  <text x="140" y="48" fill="#94a3b8" font-size="9.5" text-anchor="middle">Yr 1-3</text>
  <text x="340" y="48" fill="#94a3b8" font-size="9.5" text-anchor="middle">Yr 4-7</text>
  <text x="540" y="48" fill="#94a3b8" font-size="9.5" text-anchor="middle">Yr 8-11</text>
  <text x="740" y="48" fill="#94a3b8" font-size="9.5" text-anchor="middle">Yr 12-14</text>

  <!-- Phase Bars -->
  <rect x="40" y="70" width="190" height="44" rx="6" fill="#1e3a8a" stroke="#38bdf8" stroke-width="2"/>
  <text x="135" y="90" fill="#f8fafc" font-size="11" font-weight="700" text-anchor="middle">Phase 1 (Yr 1-3)</text>
  <text x="135" y="105" fill="#bae6fd" font-size="9.5" text-anchor="middle">0-g Hub, 120 MW Solar &amp; Fleet</text>

  <rect x="240" y="126" width="210" height="44" rx="6" fill="#3f3f46" stroke="#facc15" stroke-width="2"/>
  <text x="345" y="146" fill="#fef08a" font-size="11" font-weight="700" text-anchor="middle">Phase 2 (Yr 4-7): ISRU Shield</text>
  <text x="345" y="161" fill="#fde68a" font-size="9.5" text-anchor="middle">{rate_mt_yr:.2f}M t/yr Regolith ({h.shield_mass_tons/1e6:.2f}M t)</text>

  <rect x="460" y="182" width="200" height="44" rx="6" fill="#064e3b" stroke="#34d399" stroke-width="2"/>
  <text x="560" y="202" fill="#d1fae5" font-size="11" font-weight="700" text-anchor="middle">Phase 3 (Yr 8-11): Hull &amp; Spin</text>
  <text x="560" y="217" fill="#a7f3d0" font-size="9.5" text-anchor="middle">{h.hull_mass_tons:,.0f} t Al-Li • 1.0 rpm Spin-Up</text>

  <rect x="670" y="238" width="170" height="44" rx="6" fill="#581c87" stroke="#c084fc" stroke-width="2"/>
  <text x="755" y="258" fill="#f3e8ff" font-size="11" font-weight="700" text-anchor="middle">Phase 4 (Yr 12-14)</text>
  <text x="755" y="273" fill="#e9d5ff" font-size="9.5" text-anchor="middle">250k m² Crops • 10,000 Residents</text>

  <text x="440" y="304" fill="#94a3b8" font-size="10" text-anchor="middle">100-Unit ShiftVector Patrol Fleet active from Year 1 protecting L5/LEO logistics corridor</text>
</svg>"""
    path.write_text(svg, encoding="utf-8")
    return path


def generate_3d_aegis_torus_render(out_path: str | Path, hab: HabitatSummary | None = None) -> Path:
    """Genuine depth-sorted 3D CAD exterior + cutaway render of Aegis-Torus."""
    h = hab or compute_habitat_engineering()
    scene = _CADScene3D(yaw_deg=26.0, pitch_deg=56.0, roll_deg=-8.0, cx=450.0, cy=255.0, scale=0.255, cam_dist=4200.0)

    r_maj = 900.0
    r_shield = 110.0  # Visual CAD exaggeration so 65 m hull + regolith cutaway remain crisp
    r_hull = 74.0
    n_phi = 48
    n_theta = 16

    # Build torus mesh with a 90-degree front-right cutaway (phi in [0.15*pi, 0.55*pi] omitted on shield)
    phis = np.linspace(0.0, 2.0 * math.pi, n_phi + 1)
    thetas = np.linspace(0.0, 2.0 * math.pi, n_theta + 1)

    for i in range(n_phi):
        phi0, phi1 = phis[i], phis[i + 1]
        phi_mid = 0.5 * (phi0 + phi1)
        is_cutaway = (1.18 * math.pi) <= phi_mid <= (1.68 * math.pi)
        for j in range(n_theta):
            th0, th1 = thetas[j], thetas[j + 1]
            # Draw inner Al-Li 2195 pressure hull inside the cutaway sector
            if is_cutaway:
                pts_h = []
                for p, t in ((phi0, th0), (phi1, th0), (phi1, th1), (phi0, th1)):
                    rr = r_maj + r_hull * math.cos(t)
                    pts_h.append(np.array([rr * math.cos(p), rr * math.sin(p), r_hull * math.sin(t)]))
                scene.add_quad(pts_h, (56, 189, 248), stroke="#0c4a6e", stroke_w=0.45)
            else:
                pts_s = []
                for p, t in ((phi0, th0), (phi1, th0), (phi1, th1), (phi0, th1)):
                    rr = r_maj + r_shield * math.cos(t)
                    pts_s.append(np.array([rr * math.cos(p), rr * math.sin(p), r_shield * math.sin(t)]))
                scene.add_quad(pts_s, (148, 163, 184), stroke="#334155", stroke_w=0.4)

    # 6 Radial Elevator Spokes
    for k in range(6):
        ang = math.radians(k * 60.0)
        p_in = np.array([75.0 * math.cos(ang), 75.0 * math.sin(ang), 0.0])
        p_out = np.array([(r_maj - r_hull) * math.cos(ang), (r_maj - r_hull) * math.sin(ang), 0.0])
        scene.add_line(p_in, p_out, "#94a3b8", width=4.0)

    # Central 0-g Hub Cylinder (faceted prism)
    n_hub = 16
    r_h = 95.0
    hz = 135.0
    h_angs = np.linspace(0.0, 2.0 * math.pi, n_hub + 1)
    for i in range(n_hub):
        a0, a1 = h_angs[i], h_angs[i + 1]
        q_side = [
            np.array([r_h * math.cos(a0), r_h * math.sin(a0), -hz]),
            np.array([r_h * math.cos(a1), r_h * math.sin(a1), -hz]),
            np.array([r_h * math.cos(a1), r_h * math.sin(a1), hz]),
            np.array([r_h * math.cos(a0), r_h * math.sin(a0), hz]),
        ]
        scene.add_quad(q_side, (51, 65, 85), stroke="#38bdf8", stroke_w=0.6)
        q_top = [
            np.array([0.0, 0.0, hz]),
            np.array([r_h * math.cos(a0), r_h * math.sin(a0), hz]),
            np.array([r_h * math.cos(a1), r_h * math.sin(a1), hz]),
            np.array([0.0, 0.0, hz]),
        ]
        scene.add_quad(q_top, (30, 41, 59), stroke="#facc15", stroke_w=0.5)

    # Non-rotating Solar Array Wings (+z) & Thermal Radiator Wings (-z)
    scene.add_line(np.array([0.0, 0.0, -430.0]), np.array([0.0, 0.0, 430.0]), "#cbd5e1", width=4.5)
    for side in (-1.0, 1.0):
        scene.add_box(
            center=(side * 250.0, 0.0, 320.0),
            size=(340.0, 180.0, 12.0),
            base_rgb=(37, 99, 235),
            stroke="#7dd3fc",
            stroke_w=0.9,
        )
        scene.add_box(
            center=(side * 240.0, 0.0, -320.0),
            size=(320.0, 160.0, 10.0),
            base_rgb=(185, 28, 28),
            stroke="#fca5a5",
            stroke_w=0.9,
        )

    # Two ShiftVector 6U Patrol Craft in exterior watch orbit
    for px, py, pz in ((-740.0, -460.0, 260.0), (820.0, 390.0, 240.0)):
        scene.add_box((px, py, pz), (70.0, 40.0, 35.0), (52, 211, 153), stroke="#f8fafc", stroke_w=1.0)

    # Anchor points for margin-routed callouts
    a_solar = scene.project(np.array([250.0, 0.0, 320.0]))
    a_hub = scene.project(np.array([0.0, 0.0, 135.0]))
    a_cut = scene.project(np.array([r_maj * math.cos(1.42 * math.pi), r_maj * math.sin(1.42 * math.pi), 40.0]))
    a_rad = scene.project(np.array([-240.0, 0.0, -320.0]))
    a_sv = scene.project(np.array([-740.0, -460.0, 260.0]))
    a_shield = scene.project(np.array([r_maj * math.cos(0.15 * math.pi), r_maj * math.sin(0.15 * math.pi), 60.0]))

    path = Path(out_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="900" height="500" viewBox="0 0 900 500" style="background:#050814;font-family:system-ui,sans-serif;">
  <text x="450" y="28" fill="#f8fafc" font-size="16" font-weight="700" text-anchor="middle">3D Depth-Sorted CAD Cutaway: Aegis-Torus Free-Space Settlement (R = {h.major_radius_m:.0f} m)</text>
  <circle cx="70" cy="68" r="1.2" fill="#94a3b8"/><circle cx="830" cy="80" r="1.4" fill="#e2e8f0"/>
  <circle cx="110" cy="435" r="1.2" fill="#94a3b8"/><circle cx="790" cy="425" r="1.3" fill="#cbd5e1"/>

  {scene.render_sorted()}

  <!-- Clean Margin-Routed Callouts -->
  {_callout((a_solar[0], a_solar[1]), (876.0, 68.0), f"30% GaAs Solar Wings ({h.solar_array_area_m2:,.0f} m²)", f"{h.total_power_mw:.0f} MW Continuous L5 Supply", "#38bdf8", "end", 690.0)}
  {_callout((a_shield[0], a_shield[1]), (876.0, 148.0), f"Non-Rotating Regolith Sleeve ({h.shield_thickness_m:.1f} m)", f"{h.shield_areal_density_g_cm2:.0f} g/cm² • {h.annual_dose_msv:.2f} mSv/yr L5", "#cbd5e1", "end", 690.0)}
  {_callout((a_rad[0], a_rad[1]), (876.0, 422.0), f"Thermal Radiators ({h.radiator_area_m2:,.0f} m²)", "295 K Two-Sided ε=0.90 Rejection", "#f87171", "end", 690.0)}
  {_callout((a_sv[0], a_sv[1]), (24.0, 74.0), "ShiftVector 6U Patrol Fleet (100x)", f"H2O Vapor • {h.shiftvector_daily_h2o_kg:.1f} kg/d (<0.0005% ECLSS)", "#34d399", "start", 215.0)}
  {_callout((a_hub[0], a_hub[1]), (24.0, 152.0), f"0-g Docking Hub (I_zz/I_xx = {h.rotational_inertia_ratio:.3f})", f"Mag Bearings + Ferrofluid Seal ({h.bearing_seal_power_mw:.1f} MW)", "#facc15", "start", 215.0)}
  {_callout((a_cut[0], a_cut[1]), (24.0, 422.0), "Cutaway: Al-Li 2195 Pressure Hull", f"{h.hull_mass_tons:,.0f} t • {h.hull_to_shield_clearance_m:.1f} m Shield Gap • {h.artificial_gravity_g:.3f} g", "#7dd3fc", "start", 215.0)}
</svg>"""
    path.write_text(svg, encoding="utf-8")
    return path


def generate_3d_torus_cutaway_hub_render(out_path: str | Path, hab: HabitatSummary | None = None) -> Path:
    """3D angled CAD cutaway of the central 0-g hub, magnetic bearings, ferrofluid seal, and spoke roots."""
    h = hab or compute_habitat_engineering()
    scene = _CADScene3D(yaw_deg=34.0, pitch_deg=28.0, roll_deg=0.0, cx=450.0, cy=255.0, scale=2.2, cam_dist=1800.0)

    n_seg = 28
    angs = np.linspace(0.0, 2.0 * math.pi, n_seg + 1)

    def add_cylinder_cutaway(
        r_out: float,
        r_in: float,
        z0: float,
        z1: float,
        rgb: tuple[int, int, int],
        stroke: str,
        cut_start_deg: float = 205.0,
        cut_end_deg: float = 315.0,
    ) -> None:
        for i in range(n_seg):
            a0, a1 = angs[i], angs[i + 1]
            amid_deg = math.degrees(0.5 * (a0 + a1)) % 360.0
            if cut_start_deg <= amid_deg <= cut_end_deg:
                continue
            # Outer wall
            scene.add_quad(
                [
                    np.array([r_out * math.cos(a0), r_out * math.sin(a0), z0]),
                    np.array([r_out * math.cos(a1), r_out * math.sin(a1), z0]),
                    np.array([r_out * math.cos(a1), r_out * math.sin(a1), z1]),
                    np.array([r_out * math.cos(a0), r_out * math.sin(a0), z1]),
                ],
                rgb,
                stroke=stroke,
                stroke_w=0.45,
            )
            # Inner wall
            scene.add_quad(
                [
                    np.array([r_in * math.cos(a0), r_in * math.sin(a0), z0]),
                    np.array([r_in * math.cos(a0), r_in * math.sin(a0), z1]),
                    np.array([r_in * math.cos(a1), r_in * math.sin(a1), z1]),
                    np.array([r_in * math.cos(a1), r_in * math.sin(a1), z0]),
                ],
                (max(10, rgb[0] - 25), max(10, rgb[1] - 25), max(10, rgb[2] - 20)),
                stroke=stroke,
                stroke_w=0.35,
            )
            # Top cap ring
            scene.add_quad(
                [
                    np.array([r_in * math.cos(a0), r_in * math.sin(a0), z1]),
                    np.array([r_out * math.cos(a0), r_out * math.sin(a0), z1]),
                    np.array([r_out * math.cos(a1), r_out * math.sin(a1), z1]),
                    np.array([r_in * math.cos(a1), r_in * math.sin(a1), z1]),
                ],
                rgb,
                stroke=stroke,
                stroke_w=0.4,
            )

    # 1. Rotating Inner Pressure Hub (R_hub = 25 m -> scaled 25 units, H = 80 -> [-40, +40])
    add_cylinder_cutaway(25.0, 21.0, -40.0, 40.0, (56, 189, 248), "#0369a1", 200.0, 325.0)
    # 2. Non-Rotating Outer Stator / Docking Collar (R = 31..35 m, upper & lower bands)
    add_cylinder_cutaway(35.0, 31.0, 22.0, 44.0, (100, 116, 139), "#475569", 200.0, 325.0)
    add_cylinder_cutaway(35.0, 31.0, -44.0, -22.0, (100, 116, 139), "#475569", 200.0, 325.0)
    # 3. Active Halbach Magnetic Bearing Rings (R = 26..30.5 m)
    add_cylinder_cutaway(30.5, 26.0, 25.0, 34.0, (250, 204, 21), "#ca8a04", 200.0, 325.0)
    add_cylinder_cutaway(30.5, 26.0, -34.0, -25.0, (250, 204, 21), "#ca8a04", 200.0, 325.0)
    # 4. Dual Annular Ferrofluid Seals (R = 25.5..30 m)
    add_cylinder_cutaway(30.0, 25.5, 35.0, 39.0, (244, 114, 182), "#be185d", 200.0, 325.0)
    add_cylinder_cutaway(30.0, 25.5, -39.0, -35.0, (244, 114, 182), "#be185d", 200.0, 325.0)

    # 5. Central 0-g Docking Axis & Solar/Radiator Mast
    scene.add_line(np.array([0.0, 0.0, -68.0]), np.array([0.0, 0.0, 68.0]), "#e2e8f0", width=4.0)

    # 6. Six Radial Maglev Elevator Spoke Roots emerging at z = 0
    for k in range(6):
        ang = math.radians(k * 60.0)
        ux, uy = math.cos(ang), math.sin(ang)
        perp_x, perp_y = -uy, ux
        # Draw rectangular spoke truss root from r = 25 to r = 115
        r0, r1 = 25.0, 108.0
        w = 4.0
        for z_top in (-4.0, 4.0):
            scene.add_quad(
                [
                    np.array([r0 * ux - w * perp_x, r0 * uy - w * perp_y, z_top]),
                    np.array([r1 * ux - w * perp_x, r1 * uy - w * perp_y, z_top]),
                    np.array([r1 * ux + w * perp_x, r1 * uy + w * perp_y, z_top]),
                    np.array([r0 * ux + w * perp_x, r0 * uy + w * perp_y, z_top]),
                ],
                (52, 211, 153),
                stroke="#065f46",
                stroke_w=0.6,
            )

    a_stator = scene.project(np.array([35.0, 0.0, 33.0]))
    a_mag = scene.project(np.array([28.0, 22.0, 29.0]))
    a_ferro = scene.project(np.array([-26.0, 12.0, 37.0]))
    a_inner = scene.project(np.array([-22.0, -10.0, 0.0]))
    a_spoke = scene.project(np.array([92.0, 0.0, 2.0]))
    a_axis = scene.project(np.array([0.0, 0.0, -64.0]))

    path = Path(out_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="900" height="480" viewBox="0 0 900 480" style="background:#050814;font-family:system-ui,sans-serif;">
  <text x="450" y="28" fill="#f8fafc" font-size="15.5" font-weight="700" text-anchor="middle">3D CAD Cutaway: Central 0-g Hub, Magnetic Bearings, Ferrofluid Seal &amp; Spoke Roots</text>
  {scene.render_sorted()}

  {_callout((a_ferro[0], a_ferro[1]), (24.0, 82.0), "Dual Annular Ferrofluid Seals", f"v_rim = {h.hub_seal_rim_speed_m_s:.3f} m/s • {h.daily_seal_leak_n2_o2_kg:.1f} kg/d N2/O2", "#f472b6", "start", 215.0)}
  {_callout((a_inner[0], a_inner[1]), (24.0, 200.0), f"Rotating Inner Hub ({h.rotating_hub_mass_tons:,.0f} t)", f"R_hub = {h.hub_radius_m:.0f} m, H = {h.hub_height_m:.0f} m • 101.3 kPa Core", "#38bdf8", "start", 215.0)}
  {_callout((a_axis[0], a_axis[1]), (24.0, 412.0), "Non-Rotating Solar/Radiator Mast", "Despun Power Slip-Rings & Cryo Bus", "#cbd5e1", "start", 215.0)}

  {_callout((a_mag[0], a_mag[1]), (876.0, 82.0), "Active Halbach Magnetic Bearings", f"Total Bearing + Seal Load: {h.bearing_seal_power_mw:.2f} MW", "#facc15", "end", 680.0)}
  {_callout((a_stator[0], a_stator[1]), (876.0, 175.0), f"Outer Stator & Docking Collar ({h.non_rotating_hub_stator_mass_tons:,.0f} t)", "Non-Rotating Cargo & Crew Transfer Bay", "#94a3b8", "end", 680.0)}
  {_callout((a_spoke[0], a_spoke[1]), (876.0, 395.0), f"6 Radial Maglev Spoke Roots ({h.rotating_spokes_mass_tons:,.0f} t)", f"v={h.maglev_speed_m_s:.0f} m/s • a_Cor={h.maglev_coriolis_accel_m_s2:.2f} m/s² • σ={h.spoke_peak_tension_mpa:.1f} MPa", "#34d399", "end", 680.0)}
</svg>"""
    path.write_text(svg, encoding="utf-8")
    return path


def generate_3d_interior_render(out_path: str | Path, hab: HabitatSummary | None = None) -> Path:
    """Genuine 3D curved-torus interior CAD perspective of residential & agricultural terraces."""
    h = hab or compute_habitat_engineering()
    # Camera inside the torus looking forward along +y as the floor curves upward into the distance
    scene = _CADScene3D(yaw_deg=0.0, pitch_deg=78.0, roll_deg=0.0, cx=450.0, cy=320.0, scale=1.55, cam_dist=650.0)

    # Upward-curving torus floor segments along y in [0, 380]
    n_arc = 14
    ys = np.linspace(0.0, 380.0, n_arc + 1)
    for i in range(n_arc):
        y0, y1 = ys[i], ys[i + 1]
        z0 = 0.00075 * (y0**2)
        z1 = 0.00075 * (y1**2)
        # Left park terrace
        scene.add_quad(
            [np.array([-210, y0, z0]), np.array([-32, y0, z0]), np.array([-32, y1, z1]), np.array([-210, y1, z1])],
            (16, 120, 74),
            stroke="#059669",
            stroke_w=0.5,
        )
        # Central water canal
        scene.add_quad(
            [np.array([-32, y0, z0]), np.array([32, y0, z0]), np.array([32, y1, z1]), np.array([-32, y1, z1])],
            (14, 116, 144),
            stroke="#38bdf8",
            stroke_w=0.5,
        )
        # Right agro/park terrace
        scene.add_quad(
            [np.array([32, y0, z0]), np.array([210, y0, z0]), np.array([210, y1, z1]), np.array([32, y1, z1])],
            (20, 83, 45),
            stroke="#22c55e",
            stroke_w=0.5,
        )

    # 3D Terraced Residential Modules (Left Bank)
    for idx, (bx, by, bw, bd, bh) in enumerate(
        [
            (-135, 55, 58, 36, 34),
            (-80, 115, 50, 34, 42),
            (-145, 165, 62, 38, 48),
            (-88, 225, 48, 32, 36),
        ]
    ):
        bz = 0.00075 * (by**2) + bh / 2.0
        col = (30, 58, 138) if idx % 2 == 0 else (51, 65, 85)
        scene.add_box((bx, by, bz), (bw, bd, bh), col, stroke="#38bdf8", stroke_w=0.8)

    # 3D Multi-Tier Hydroponic Agro-Bays (Right Bank)
    for tier_z in (12.0, 30.0, 48.0):
        scene.add_box((125, 110, 0.00075 * (110**2) + tier_z), (110, 120, 9.0), (22, 163, 74), stroke="#86efac", stroke_w=0.7)

    # Overhead Circadian LED Sky-Strip Arch
    for i in range(n_arc - 1):
        y0, y1 = ys[i], ys[i + 1]
        z0 = 135.0 + 0.00075 * (y0**2)
        z1 = 135.0 + 0.00075 * (y1**2)
        scene.add_line(np.array([0.0, y0, z0]), np.array([0.0, y1, z1]), "#fef08a", width=3.5, dasharray="8,5")

    a_res = scene.project(np.array([-135, 55, 36]))
    a_canal = scene.project(np.array([0, 95, 7]))
    a_agro = scene.project(np.array([125, 110, 56]))
    a_led = scene.project(np.array([0, 160, 154]))

    path = Path(out_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="900" height="440" viewBox="0 0 900 440" style="background:#070d1a;font-family:system-ui,sans-serif;">
  <defs>
    <linearGradient id="skyDome" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#0284c7" stop-opacity="0.30"/>
      <stop offset="100%" stop-color="#0b1120" stop-opacity="0.95"/>
    </linearGradient>
  </defs>
  <text x="450" y="28" fill="#f8fafc" font-size="15.5" font-weight="700" text-anchor="middle">3D Perspective CAD Render: Curved Torus Neighborhood &amp; Hydroponic Terrace ({h.artificial_gravity_g:.3f} g)</text>
  <rect x="36" y="48" width="828" height="350" rx="10" fill="url(#skyDome)" stroke="#334155" stroke-width="1.8"/>

  {scene.render_sorted()}

  {_callout((a_res[0], a_res[1]), (52.0, 88.0), "Terraced Residential Modules", "10,000 Residents • 101.3 kPa Air", "#38bdf8", "start", 230.0)}
  {_callout((a_canal[0], a_canal[1]), (52.0, 362.0), "Central Water Canal & Reserve", f"{h.daily_h2o_circulation_kg:,.0f} kg/d (98.5% Closed Loop)", "#7dd3fc", "start", 230.0)}
  {_callout((a_led[0], a_led[1]), (848.0, 88.0), "Circadian Full-Spectrum LED Strip", "24-hr Simulated Day/Night Cycle", "#fef08a", "end", 660.0)}
  {_callout((a_agro[0], a_agro[1]), (848.0, 362.0), f"5-Crop Agro-Bays ({h.crop_area_m2:,.0f} m²)", f"{h.daily_o2_kg:,.0f} kg/d O2 • SCWO Mineral Loop", "#4ade80", "end", 660.0)}

  <text x="450" y="422" fill="#94a3b8" font-size="10" text-anchor="middle">5.65 km Upward-Curving Torus Circumference • 67 m²/person Civic &amp; Residential Allocation • 450 m Bulkhead Sectors</text>
</svg>"""
    path.write_text(svg, encoding="utf-8")
    return path


def generate_3d_shiftvector_render(
    out_path: str | Path,
    cfg: CubeSatConfig | None = None,
    sub_res: SublimationResult | None = None,
    tvc_res: MMTVCResult | None = None,
) -> Path:
    """Genuine depth-sorted 3D CAD cutaway render of the ShiftVector 6U spacecraft."""
    c = cfg or CubeSatConfig()
    peak_kpa = sub_res.peak_pressure_kpa if sub_res else 151.51
    dep_l = sub_res.deployed_volume_l if sub_res else 4.00
    slew_s = tvc_res.slew_duration_s if tvc_res else 5.635

    scene = _CADScene3D(yaw_deg=-34.0, pitch_deg=24.0, roll_deg=4.0, cx=390.0, cy=225.0, scale=1.32, cam_dist=2000.0)

    # 1. 6U Bus (30 x 20 x 10 cm -> scaled 180 x 120 x 80) with front & right cutaway open
    scene.add_box(
        center=(-55.0, 0.0, 0.0),
        size=(180.0, 110.0, 84.0),
        base_rgb=(30, 58, 138),
        stroke="#38bdf8",
        stroke_w=1.2,
        opacity=0.88,
        skip_faces={"front", "right"},
    )
    # 2. Top Electrochromic Solar Window
    scene.add_box(
        center=(-55.0, 0.0, 44.0),
        size=(115.0, 82.0, 5.0),
        base_rgb=(14, 165, 233),
        stroke="#facc15",
        stroke_w=1.2,
        opacity=0.82,
    )
    # 3. Internal Linear Lead-Screw Rail & 2.0 kg Sliding Battery Pack
    scene.add_line(np.array([-135.0, 0.0, -5.0]), np.array([25.0, 0.0, -5.0]), "#cbd5e1", width=4.0)
    scene.add_box(
        center=(-25.0, 0.0, -2.0),
        size=(44.0, 48.0, 36.0),
        base_rgb=(234, 179, 8),
        stroke="#fef08a",
        stroke_w=1.1,
    )
    # 4. Deployed 20x Kevlar Origami Bellows Plenum (x in [35, 135], 3 pleated rings)
    r_bellows = [36.0, 48.0, 40.0, 50.0, 42.0, 32.0]
    x_bellows = [35.0, 55.0, 75.0, 95.0, 115.0, 135.0]
    n_b = 12
    angs = np.linspace(0.0, 2.0 * math.pi, n_b + 1)
    for k in range(len(x_bellows) - 1):
        x0, x1 = x_bellows[k], x_bellows[k + 1]
        r0, r1 = r_bellows[k], r_bellows[k + 1]
        for i in range(n_b):
            a0, a1 = angs[i], angs[i + 1]
            scene.add_quad(
                [
                    np.array([x0, r0 * math.cos(a0), r0 * math.sin(a0)]),
                    np.array([x1, r1 * math.cos(a0), r1 * math.sin(a0)]),
                    np.array([x1, r1 * math.cos(a1), r1 * math.sin(a1)]),
                    np.array([x0, r0 * math.cos(a1), r0 * math.sin(a1)]),
                ],
                (56, 189, 248) if k % 2 == 0 else (202, 138, 4),
                stroke="#eab308",
                stroke_w=0.65,
                opacity=0.80,
            )

    # 5. Fixed 1 N Nozzle + Exhaust Plume Cone
    for i in range(n_b):
        a0, a1 = angs[i], angs[i + 1]
        # Nozzle throat -> exit bell
        scene.add_quad(
            [
                np.array([135.0, 12.0 * math.cos(a0), 12.0 * math.sin(a0)]),
                np.array([162.0, 22.0 * math.cos(a0), 22.0 * math.sin(a0)]),
                np.array([162.0, 22.0 * math.cos(a1), 22.0 * math.sin(a1)]),
                np.array([135.0, 12.0 * math.cos(a1), 12.0 * math.sin(a1)]),
            ],
            (100, 116, 139),
            stroke="#e2e8f0",
            stroke_w=0.6,
        )
        # H2O vapor exhaust plume
        scene.add_quad(
            [
                np.array([162.0, 20.0 * math.cos(a0), 20.0 * math.sin(a0)]),
                np.array([225.0, 42.0 * math.cos(a0), 42.0 * math.sin(a0)]),
                np.array([225.0, 42.0 * math.cos(a1), 42.0 * math.sin(a1)]),
                np.array([162.0, 20.0 * math.cos(a1), 20.0 * math.sin(a1)]),
            ],
            (56, 189, 248),
            stroke="#7dd3fc",
            stroke_w=0.3,
            opacity=0.35,
        )

    a_ec = scene.project(np.array([-55.0, 0.0, 46.0]))
    a_bus = scene.project(np.array([-130.0, 45.0, -35.0]))
    a_bat = scene.project(np.array([-25.0, -24.0, -18.0]))
    a_plenum = scene.project(np.array([85.0, 0.0, 48.0]))
    a_nozzle = scene.project(np.array([162.0, 0.0, -20.0]))

    path = Path(out_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="900" height="440" viewBox="0 0 900 440" style="background:#050814;font-family:system-ui,sans-serif;">
  <text x="450" y="28" fill="#f8fafc" font-size="16" font-weight="700" text-anchor="middle">3D Depth-Sorted CAD Cutaway: ShiftVector 6U Patrol Spacecraft ({c.total_mass_kg:.0f} kg)</text>
  {scene.render_sorted()}

  {_callout((a_ec[0], a_ec[1]), (24.0, 72.0), "Electrochromic Solar Window", "5V Clear (85%) / 0V Opaque (5%)", "#38bdf8", "start", 210.0)}
  {_callout((a_bus[0], a_bus[1]), (24.0, 368.0), "6U Chassis (10 × 20 × 30 cm)", "15% Mass Saved vs. 8-Thruster RCS", "#94a3b8", "start", 210.0)}
  {_callout((a_bat[0], a_bat[1]), (460.0, 396.0), f"{c.moving_mass_kg:.1f} kg Sliding Battery (±{c.max_rail_offset_m*100:.0f} cm Rail)", f"τ = {c.max_com_offset_m*c.nominal_thrust_n:.3f} N·m • 90° Slew in {slew_s:.3f} s", "#facc15", "start", 415.0)}
  {_callout((a_plenum[0], a_plenum[1]), (876.0, 72.0), "20x Kevlar Origami Plenum", f"0.20 L → {dep_l:.2f} L • H2O {peak_kpa:.2f} kPa", "#eab308", "end", 685.0)}
  {_callout((a_nozzle[0], a_nozzle[1]), (876.0, 368.0), f"Fixed {c.nominal_thrust_n:.1f} N H2O Nozzle", f"ve = {c.exhaust_velocity_m_s:.0f} m/s • ECLSS Water Resupply", "#7dd3fc", "end", 685.0)}

  <text x="450" y="424" fill="#94a3b8" font-size="10" text-anchor="middle">Zero-Pressure Solid/Ice Launch • 100-Unit Fleet Consumes {1.5:.1f} kg/day H2O (&lt;0.0005% of Habitat Circulation)</text>
</svg>"""
    path.write_text(svg, encoding="utf-8")
    return path
