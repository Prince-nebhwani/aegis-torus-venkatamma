"""Lightweight SVG chart generator (zero external plotting dependencies)."""

from html import escape
from pathlib import Path
import numpy as np


def _draw_line_panel(
    lines: list[str],
    x0: float,
    y0: float,
    pw: float,
    ph: float,
    subtitle: str,
    x_label: str,
    y_label: str,
    series: list[tuple[str, np.ndarray, np.ndarray, str]],
    hlines: list[tuple[str, float, str]] | None = None,
    vlines: list[tuple[str, float, str]] | None = None,
) -> None:
    """Draw a single Cartesian line-plot panel inside an existing SVG."""
    all_x = np.concatenate([np.asarray(s[1], dtype=float) for s in series])
    all_y = np.concatenate([np.asarray(s[2], dtype=float) for s in series])
    if hlines:
        all_y = np.concatenate([all_y, np.array([h[1] for h in hlines], dtype=float)])

    x_min, x_max = float(np.min(all_x)), float(np.max(all_x))
    y_min, y_max = float(np.min(all_y)), float(np.max(all_y))
    if np.isclose(x_max, x_min):
        x_max = x_min + 1.0
    if np.isclose(y_max, y_min):
        y_max = y_min + 1.0
    y_span = y_max - y_min
    y_min -= 0.10 * y_span
    y_max += 0.24 * y_span

    def sx(x: float) -> float:
        return x0 + (x - x_min) / (x_max - x_min) * pw

    def sy(y: float) -> float:
        return y0 + ph - (y - y_min) / (y_max - y_min) * ph

    if subtitle:
        lines.append(
            f'<text x="{x0 + pw/2:.1f}" y="{y0 - 10:.1f}" fill="#e2e8f0" font-size="13" '
            f'font-weight="600" text-anchor="middle">{escape(subtitle)}</text>'
        )

    for k in range(6):
        gx = x0 + k * pw / 5.0
        xv = x_min + k * (x_max - x_min) / 5.0
        lines.append(
            f'<line x1="{gx:.1f}" y1="{y0:.1f}" x2="{gx:.1f}" y2="{y0 + ph:.1f}" '
            f'stroke="#1e293b" stroke-width="1"/>'
        )
        x_fmt = f"{xv:.0f}" if abs(x_max - x_min) >= 40 else f"{xv:.2f}"
        lines.append(
            f'<text x="{gx:.1f}" y="{y0 + ph + 18:.1f}" fill="#94a3b8" font-size="10.5" '
            f'text-anchor="middle">{x_fmt}</text>'
        )

        gy = y0 + k * ph / 5.0
        yv = y_max - k * (y_max - y_min) / 5.0
        lines.append(
            f'<line x1="{x0:.1f}" y1="{gy:.1f}" x2="{x0 + pw:.1f}" y2="{gy:.1f}" '
            f'stroke="#1e293b" stroke-width="1"/>'
        )
        if abs(y_max) >= 10000:
            y_fmt = f"{yv/1000:.0f}k"
        elif abs(y_max - y_min) >= 30:
            y_fmt = f"{yv:.1f}"
        else:
            y_fmt = f"{yv:.2f}"
        lines.append(
            f'<text x="{x0 - 8:.1f}" y="{gy + 4:.1f}" fill="#94a3b8" font-size="10.5" '
            f'text-anchor="end">{y_fmt}</text>'
        )

    lines.append(
        f'<rect x="{x0:.1f}" y="{y0:.1f}" width="{pw:.1f}" height="{ph:.1f}" '
        f'fill="none" stroke="#475569" stroke-width="1.5"/>'
    )

    if vlines:
        for v_label, vx, v_col in vlines:
            px = sx(vx)
            lines.append(
                f'<line x1="{px:.1f}" y1="{y0:.1f}" x2="{px:.1f}" y2="{y0 + ph:.1f}" '
                f'stroke="{v_col}" stroke-width="1.5" stroke-dasharray="5,4"/>'
            )
            anchor = "end" if px > x0 + 0.65 * pw else "start"
            dx = -5.0 if anchor == "end" else 5.0
            lines.append(
                f'<text x="{px + dx:.1f}" y="{y0 + ph - 8:.1f}" fill="{v_col}" font-size="9.5" '
                f'font-weight="600" text-anchor="{anchor}">{escape(v_label)}</text>'
            )

    if hlines:
        for h_label, hy, h_col in hlines:
            py = sy(hy)
            lines.append(
                f'<line x1="{x0:.1f}" y1="{py:.1f}" x2="{x0 + pw:.1f}" y2="{py:.1f}" '
                f'stroke="{h_col}" stroke-width="1.6" stroke-dasharray="6,4"/>'
            )
            lines.append(
                f'<text x="{x0 + pw - 6:.1f}" y="{py - 5:.1f}" fill="{h_col}" font-size="10" '
                f'font-weight="600" text-anchor="end">{escape(h_label)}</text>'
            )

    for idx, (label, xs, ys, color) in enumerate(series):
        xs_a = np.asarray(xs, dtype=float)
        ys_a = np.asarray(ys, dtype=float)
        step = max(1, len(xs_a) // 400)
        pts = " ".join(
            f"{sx(float(x)):.2f},{sy(float(y)):.2f}" for x, y in zip(xs_a[::step], ys_a[::step])
        )
        lines.append(f'<polyline fill="none" stroke="{color}" stroke-width="2.4" points="{pts}"/>')
        lx = x0 + 10 + (idx % 2) * (pw * 0.48)
        ly = y0 + 16 + (idx // 2) * 16
        lines.append(
            f'<line x1="{lx:.1f}" y1="{ly - 4:.1f}" x2="{lx + 18:.1f}" y2="{ly - 4:.1f}" '
            f'stroke="{color}" stroke-width="2.8"/>'
        )
        lines.append(
            f'<text x="{lx + 23:.1f}" y="{ly:.1f}" fill="#e2e8f0" font-size="10.5">{escape(label)}</text>'
        )

    lines.append(
        f'<text x="{x0 + pw/2:.1f}" y="{y0 + ph + 38:.1f}" fill="#cbd5e1" font-size="11.5" '
        f'text-anchor="middle">{escape(x_label)}</text>'
    )
    lines.append(
        f'<text x="{x0 - 52:.1f}" y="{y0 + ph/2:.1f}" fill="#cbd5e1" font-size="11.5" '
        f'text-anchor="middle" transform="rotate(-90 {x0 - 52:.1f} {y0 + ph/2:.1f})">{escape(y_label)}</text>'
    )


def save_line_plot_svg(
    out_path: str | Path,
    title: str,
    x_label: str,
    y_label: str,
    series: list[tuple[str, np.ndarray, np.ndarray, str]],
    width: int = 840,
    height: int = 440,
    hlines: list[tuple[str, float, str]] | None = None,
    vlines: list[tuple[str, float, str]] | None = None,
) -> Path:
    """Render one or more (label, x, y, color) curves to a clean standalone SVG file."""
    path = Path(out_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    pad_l, pad_r, pad_t, pad_b = 76, 30, 56, 56
    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" style="background:#0f172a;font-family:system-ui,sans-serif;">',
        f'<text x="{width/2:.1f}" y="30" fill="#f8fafc" font-size="16.5" font-weight="700" '
        f'text-anchor="middle">{escape(title)}</text>',
    ]
    _draw_line_panel(
        lines,
        pad_l,
        pad_t,
        width - pad_l - pad_r,
        height - pad_t - pad_b,
        "",
        x_label,
        y_label,
        series,
        hlines=hlines,
        vlines=vlines,
    )
    lines.append("</svg>")
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def save_dual_panel_plot_svg(
    out_path: str | Path,
    title: str,
    left_panel: dict,
    right_panel: dict,
    width: int = 920,
    height: int = 420,
) -> Path:
    """Render a side-by-side two-panel analytical engineering chart SVG."""
    path = Path(out_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" style="background:#0f172a;font-family:system-ui,sans-serif;">',
        f'<text x="{width/2:.1f}" y="28" fill="#f8fafc" font-size="16" font-weight="700" '
        f'text-anchor="middle">{escape(title)}</text>',
    ]
    pw = 355.0
    ph = 278.0
    _draw_line_panel(
        lines,
        74.0,
        76.0,
        pw,
        ph,
        left_panel["subtitle"],
        left_panel["x_label"],
        left_panel["y_label"],
        left_panel["series"],
        hlines=left_panel.get("hlines"),
        vlines=left_panel.get("vlines"),
    )
    _draw_line_panel(
        lines,
        530.0,
        76.0,
        pw,
        ph,
        right_panel["subtitle"],
        right_panel["x_label"],
        right_panel["y_label"],
        right_panel["series"],
        hlines=right_panel.get("hlines"),
        vlines=right_panel.get("vlines"),
    )
    lines.append("</svg>")
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def save_grouped_bar_svg(
    out_path: str | Path,
    title: str,
    categories: list[str],
    metrics: list[tuple[str, list[float], str]],
    width: int = 880,
    height: int = 420,
) -> Path:
    """Render a multi-panel horizontal/vertical metric comparison bar chart."""
    path = Path(out_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    n_panels = len(metrics)
    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" style="background:#0f172a;font-family:system-ui,sans-serif;">',
        f'<text x="{width/2:.1f}" y="28" fill="#f8fafc" font-size="16" font-weight="700" '
        f'text-anchor="middle">{escape(title)}</text>',
    ]
    margin_x = 30.0
    gap = 28.0
    panel_w = (width - 2.0 * margin_x - (n_panels - 1) * gap) / n_panels
    y0 = 76.0
    ph = height - 135.0
    n_cat = len(categories)

    for p_idx, (m_label, vals, color) in enumerate(metrics):
        x0 = margin_x + p_idx * (panel_w + gap)
        lines.append(
            f'<text x="{x0 + panel_w/2:.1f}" y="{y0 - 12:.1f}" fill="#e2e8f0" font-size="12.5" '
            f'font-weight="600" text-anchor="middle">{escape(m_label)}</text>'
        )
        lines.append(
            f'<rect x="{x0:.1f}" y="{y0:.1f}" width="{panel_w:.1f}" height="{ph:.1f}" '
            f'fill="#0b1120" stroke="#334155" stroke-width="1.2"/>'
        )
        vmax = max(vals) * 1.18 if max(vals) > 0 else 1.0
        slot_w = panel_w / n_cat
        bar_w = slot_w * 0.56
        for c_idx, (cat, val) in enumerate(zip(categories, vals)):
            bx = x0 + c_idx * slot_w + (slot_w - bar_w) / 2.0
            bh = (val / vmax) * (ph - 24.0)
            by = y0 + ph - bh
            lines.append(
                f'<rect x="{bx:.1f}" y="{by:.1f}" width="{bar_w:.1f}" height="{bh:.1f}" '
                f'rx="3" fill="{color}" fill-opacity="0.88" stroke="#f8fafc" stroke-opacity="0.25"/>'
            )
            v_str = f"{val:.2f}" if val < 10 else (f"{val:.1f}" if val < 200 else f"{val:.0f}")
            lines.append(
                f'<text x="{bx + bar_w/2:.1f}" y="{by - 6:.1f}" fill="#f8fafc" font-size="10.5" '
                f'font-weight="600" text-anchor="middle">{v_str}</text>'
            )
            short_cat = cat.split(" (")[0].replace("Ammonium Carbamate", "NH4CO2NH2")
            lines.append(
                f'<text x="{bx + bar_w/2:.1f}" y="{y0 + ph + 18:.1f}" fill="#cbd5e1" '
                f'font-size="9.2" text-anchor="middle">{escape(short_cat)}</text>'
            )

    lines.append("</svg>")
    path.write_text("\n".join(lines), encoding="utf-8")
    return path
