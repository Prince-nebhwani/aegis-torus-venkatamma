"""Lightweight SVG chart generator (zero external plotting dependencies)."""

from html import escape
from pathlib import Path
import numpy as np


def save_line_plot_svg(
    out_path: str | Path,
    title: str,
    x_label: str,
    y_label: str,
    series: list[tuple[str, np.ndarray, np.ndarray, str]],
    width: int = 840,
    height: int = 440,
) -> Path:
    """Render one or more (label, x, y, color) curves to a clean standalone SVG file."""
    path = Path(out_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    pad_l, pad_r, pad_t, pad_b = 76, 30, 52, 58
    plot_w = width - pad_l - pad_r
    plot_h = height - pad_t - pad_b

    all_x = np.concatenate([s[1] for s in series])
    all_y = np.concatenate([s[2] for s in series])
    x_min, x_max = float(np.min(all_x)), float(np.max(all_x))
    y_min, y_max = float(np.min(all_y)), float(np.max(all_y))
    if np.isclose(x_max, x_min):
        x_max = x_min + 1.0
    if np.isclose(y_max, y_min):
        y_max = y_min + 1.0
    y_pad = 0.08 * (y_max - y_min)
    y_min -= y_pad
    y_max += y_pad

    def sx(x: float) -> float:
        return pad_l + (x - x_min) / (x_max - x_min) * plot_w

    def sy(y: float) -> float:
        return pad_t + plot_h - (y - y_min) / (y_max - y_min) * plot_h

    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" style="background:#0f172a;font-family:system-ui,sans-serif;">',
        f'<text x="{width/2:.1f}" y="30" fill="#f8fafc" font-size="17" font-weight="600" '
        f'text-anchor="middle">{escape(title)}</text>',
    ]

    # Grid & axes ticks
    for k in range(6):
        gx = pad_l + k * plot_w / 5.0
        xv = x_min + k * (x_max - x_min) / 5.0
        lines.append(f'<line x1="{gx:.1f}" y1="{pad_t}" x2="{gx:.1f}" y2="{pad_t+plot_h}" stroke="#1e293b" stroke-width="1"/>')
        lines.append(f'<text x="{gx:.1f}" y="{pad_t+plot_h+20}" fill="#94a3b8" font-size="11" text-anchor="middle">{xv:.2f}</text>')

        gy = pad_t + k * plot_h / 5.0
        yv = y_max - k * (y_max - y_min) / 5.0
        lines.append(f'<line x1="{pad_l}" y1="{gy:.1f}" x2="{pad_l+plot_w}" y2="{gy:.1f}" stroke="#1e293b" stroke-width="1"/>')
        lines.append(f'<text x="{pad_l-10}" y="{gy+4:.1f}" fill="#94a3b8" font-size="11" text-anchor="end">{yv:.2f}</text>')

    lines.append(f'<rect x="{pad_l}" y="{pad_t}" width="{plot_w}" height="{plot_h}" fill="none" stroke="#475569" stroke-width="1.5"/>')

    # Data polylines (downsample to <= 400 points for compact SVG)
    for idx, (label, xs, ys, color) in enumerate(series):
        step = max(1, len(xs) // 400)
        pts = " ".join(f"{sx(float(x)):.2f},{sy(float(y)):.2f}" for x, y in zip(xs[::step], ys[::step]))
        lines.append(f'<polyline fill="none" stroke="{color}" stroke-width="2.4" points="{pts}"/>')
        lx = pad_l + 14 + idx * 210
        ly = pad_t + 18
        lines.append(f'<line x1="{lx}" y1="{ly-4}" x2="{lx+20}" y2="{ly-4}" stroke="{color}" stroke-width="3"/>')
        lines.append(f'<text x="{lx+26}" y="{ly}" fill="#e2e8f0" font-size="12">{escape(label)}</text>')

    lines.append(f'<text x="{pad_l+plot_w/2:.1f}" y="{height-14}" fill="#cbd5e1" font-size="13" text-anchor="middle">{escape(x_label)}</text>')
    lines.append(
        f'<text x="20" y="{pad_t+plot_h/2:.1f}" fill="#cbd5e1" font-size="13" text-anchor="middle" '
        f'transform="rotate(-90 20 {pad_t+plot_h/2:.1f})">{escape(y_label)}</text>'
    )
    lines.append("</svg>")

    path.write_text("\n".join(lines), encoding="utf-8")
    return path
