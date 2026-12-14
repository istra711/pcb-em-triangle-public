"""Render the solved test circuits as a picture: isometric view and true plan.

The solids come from `tools/export_board.py` (`board` = the 50 mm / 10 mm
4-port, `g4` = the 6 mm / 2 mm-gap gate), so the picture is drawn from the
same geometry that is written to STEP, not from a separate sketch.

    $env:PYTHONPATH='src'
    python tools/render_board.py --out exports/test_circuits.png

The isometric view exaggerates z by ``--z-exaggeration`` (the board is 0.5 mm
thick against 50 mm of length); the plan view is true scale.
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt                     # noqa: E402
from matplotlib.patches import Circle, Patch, Rectangle   # noqa: E402
from mpl_toolkits.mplot3d.art3d import Poly3DCollection   # noqa: E402
import numpy as np                                   # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from export_board import board, g4                   # noqa: E402

from mom2d.export import Box, Cylinder, bodies, mesh  # noqa: E402

COLORS = {
    "substrate": "#d5ead0",
    "L1_trace": "#c8641e",
    "L2_trace": "#2b6cb0",
    "L3_ground": "#444444",
    "via": "#8a8a8a",
}


def color_of(name: str) -> str:
    return COLORS["via"] if name.startswith("via") else COLORS.get(name, "#999999")


def _triangles(solid):
    v, f = mesh([solid])[0]
    return v, f


def plot_iso(ax, solids, title, zex):
    lo, hi = None, None
    for name, s in bodies(solids):
        v, f = _triangles(s)
        v = v.copy()
        v[:, 2] *= zex
        ax.add_collection3d(Poly3DCollection(
            v[f], facecolors=color_of(name), edgecolors="none",
            alpha=0.40 if name == "substrate" else 1.0))
        lo = v.min(0) if lo is None else np.minimum(lo, v.min(0))
        hi = v.max(0) if hi is None else np.maximum(hi, v.max(0))
    # millimetres for display
    span = hi - lo
    ax.set_xlim(lo[0], hi[0])
    ax.set_ylim(lo[1], hi[1])
    ax.set_zlim(lo[2], hi[2])
    ax.set_box_aspect((span[0], span[1], max(span[2], 0.08 * span[0])))
    ax.set_xlabel("x / m")
    ax.set_ylabel("y / m")
    ax.set_zlabel(f"z x{zex:g} / m")
    ax.invert_zaxis()          # z = 0 is L1, the visible top of the board
    ax.set_title(title, fontsize=10)
    ax.view_init(elev=22, azim=-62)


def plot_plan(ax, solids, title):
    sub = None
    for name, s in bodies(solids):
        if isinstance(s, Box) and name == "substrate":
            sub = s
    if sub is None:
        raise ValueError("the preset has no substrate body")
    # the ground is a plane under everything: draw it first and light, so the
    # traces stay readable (it spans the whole outline)
    for name, s in bodies(solids):
        if isinstance(s, Box) and name == "L3_ground":
            ax.add_patch(Rectangle((s.x0 * 1e3, s.y0 * 1e3),
                                   (s.x1 - s.x0) * 1e3, (s.y1 - s.y0) * 1e3,
                                   facecolor="#cfcfcf", edgecolor="#666666",
                                   linewidth=0.5, zorder=1))
    ax.add_patch(Rectangle((sub.x0 * 1e3, sub.y0 * 1e3),
                           (sub.x1 - sub.x0) * 1e3, (sub.y1 - sub.y0) * 1e3,
                           facecolor="none", edgecolor="#4a7a44",
                           linewidth=1.0, linestyle="--", zorder=2))
    order = {"L2_trace": 3, "L1_trace": 4}
    for name, s in bodies(solids):
        if isinstance(s, Box) and name in order:
            ax.add_patch(Rectangle((s.x0 * 1e3, s.y0 * 1e3),
                                   (s.x1 - s.x0) * 1e3, (s.y1 - s.y0) * 1e3,
                                   facecolor=color_of(name), edgecolor="k",
                                   linewidth=0.6, zorder=order[name]))
        if isinstance(s, Cylinder):
            ax.add_patch(Circle((s.x * 1e3, s.y * 1e3), s.r * 1e3,
                                facecolor=COLORS["via"], edgecolor="k",
                                linewidth=0.4, zorder=5))
    ax.set_xlim(sub.x0 * 1e3 - 1.0, sub.x1 * 1e3 + 1.0)
    ax.set_ylim(sub.y0 * 1e3 - 1.0, sub.y1 * 1e3 + 1.0)
    ax.set_aspect("equal", adjustable="box")
    ax.set_xlabel("x / mm")
    ax.set_ylabel("y / mm")
    ax.set_title(title, fontsize=10)
    ax.grid(True, linewidth=0.3, alpha=0.4)


def plot_section(ax, solids, title, zex=8.0):
    """y-z cut: the stack-up that the solver actually models."""
    sub = [s for n, s in bodies(solids) if n == "substrate"][0]
    for name, s in bodies(solids):
        if not isinstance(s, Box):
            continue
        if name not in ("substrate", "L1_trace", "L2_trace", "L3_ground"):
            continue
        ax.add_patch(Rectangle((s.y0 * 1e3, s.z0 * 1e3 * zex),
                               (s.y1 - s.y0) * 1e3,
                               (s.z1 - s.z0) * 1e3 * zex,
                               facecolor=color_of(name), edgecolor="k",
                               linewidth=0.5,
                               alpha=0.45 if name == "substrate" else 1.0,
                               zorder=1 if name == "substrate" else 2))
    zlo = min(s.z0 for n, s in bodies(solids)
              if isinstance(s, Box) and n in ("L1_trace", "substrate"))
    zhi = max(s.z1 for n, s in bodies(solids)
              if isinstance(s, Box) and n in ("L3_ground", "substrate"))
    ax.set_xlim(sub.y0 * 1e3 - 1.0, sub.y1 * 1e3 + 1.0)
    ax.set_ylim((zlo * 1e3 - 0.02) * zex, (zhi * 1e3 + 0.02) * zex)
    ax.invert_yaxis()              # z = 0 (L1) at the top, ground at the bottom
    ax.set_aspect("equal", adjustable="box")
    ax.set_xlabel("y / mm")
    ax.set_ylabel(f"z / mm (x{zex:g})")
    ax.set_title(title, fontsize=10)
    ax.grid(True, linewidth=0.3, alpha=0.4)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="exports/test_circuits.png")
    ap.add_argument("--z-exaggeration", type=float, default=8.0)
    ap.add_argument("--dpi", type=int, default=200)
    args = ap.parse_args(argv)

    items = [
        (board(), "50 mm board: two 0.5 mm traces, 10 mm centres, 4 via ports"),
        (g4(), "G4: 6 mm 4-port, 3 mm traces, 2 mm gap"),
    ]

    fig = plt.figure(figsize=(13, 7.6))
    for k, (solids, title) in enumerate(items):
        axp = fig.add_subplot(2, 2, k + 1)
        plot_plan(axp, solids, "plan: " + title)
        axs = fig.add_subplot(2, 2, k + 3)
        plot_section(axs, solids, "cross-section (y-z)", args.z_exaggeration)

    handles = [
        Patch(facecolor=COLORS["substrate"], edgecolor="#4a7a44",
              label="dielectric (0.508 mm, eps_r 3.66)"),
        Patch(facecolor=COLORS["L1_trace"], label="L1 trace"),
        Patch(facecolor=COLORS["L2_trace"], label="L2 trace (buried, z = 0.254 mm)"),
        Patch(facecolor=COLORS["L3_ground"], label="L3 ground"),
        Patch(facecolor=COLORS["via"], label="via to L3"),
    ]
    fig.legend(handles=handles, loc="lower center", ncol=5, frameon=False,
               fontsize=8.5)
    fig.suptitle("Solved test circuits — same geometry as the STEP/STL export",
                 fontsize=12)
    fig.tight_layout(rect=(0, 0.05, 1, 0.96))
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=args.dpi)
    print(f"wrote {out} ({out.stat().st_size / 1024:.0f} kB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
