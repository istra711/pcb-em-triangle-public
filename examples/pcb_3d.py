"""3D picture of the 4-layer FR-4 board, and of what the solver actually meshes.

    python examples/pcb_3d.py   ->  docs/figures/pcb-3d.png

Panel A: the board from `examples/fr4_4layer.py` in 3D -- 1.64 mm of FR-4 between
four copper layers, the microstrip on L1, the two port vias down to the L2 ground
plane (with their clearance holes), and one through-via as context.

Panel B: the cross-section the solver integrates.  The solver is 2.5D: **one**
dielectric layer, strip currents at z = 0, a PEC at z = t, vertical currents on
cylinders of radius a.  Everything below L2 in panel A is context, not model.
Panel B is therefore the honest picture of the geometry behind every number in
`validation/acceptance.md` -- strip rooftops (with terminal ramps at both ends),
two via chains of `nseg + 1` nodes, and the delta gap at each via foot, which is
the port.

Colours follow `examples/fr4_4layer.py`: `#dbeafe` dielectric, `#b45309` plane,
`#c0392b` strip, `#dc2626` port.
"""

from __future__ import annotations

import pathlib

import numpy as np

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Rectangle
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

OUT = pathlib.Path(__file__).resolve().parents[1] / "docs" / "figures" / "pcb-3d.png"

CU = 0.035
PREPREG = 0.200
CORE = 1.100
EPS_R = 4.3

DIELECTRIC = "#dbeafe"
LAYER_EDGE = "#64748b"
PLANE = "#b45309"
POWER = "#d97706"
STRIP = "#c0392b"
PORT = "#dc2626"
INK = "#1b2733"

BOARD_X, BOARD_Y = 12.0, 8.0
TRACE_W, TRACE_L = 0.4, 6.0
TOTAL = 4 * CU + 2 * PREPREG + CORE


def _box(ax, x0, x1, y0, y1, z0, z1, face, alpha=1.0, edge=None, lw=0.5):
    v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
         (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    faces = [[v[0], v[1], v[2], v[3]], [v[4], v[5], v[6], v[7]],
             [v[0], v[1], v[5], v[4]], [v[2], v[3], v[7], v[6]],
             [v[1], v[2], v[6], v[5]], [v[0], v[3], v[7], v[4]]]
    ax.add_collection3d(Poly3DCollection(
        faces, facecolor=face, edgecolor=edge or face, linewidths=lw, alpha=alpha))


def _plate(ax, z, face, alpha, label_z=None):
    """A copper layer: light fill so the interior stays visible, strong edges."""
    _box(ax, 0, BOARD_X, 0, BOARD_Y, z, z + 1e-3, face, alpha=alpha,
         edge=face, lw=1.1)


def _cylinder(ax, x, y, z0, z1, r, color, n=28, alpha=1.0):
    th = np.linspace(0.0, 2.0 * np.pi, n)
    xs = x + r * np.cos(th)
    ys = y + r * np.sin(th)
    ax.plot_surface(np.vstack([xs, xs]), np.vstack([ys, ys]),
                    np.vstack([np.full(n, z0), np.full(n, z1)]),
                    color=color, linewidth=0, antialiased=True, shade=True,
                    alpha=alpha)


def panel_a(ax) -> None:
    z_l4 = 0.0
    z_prep2 = z_l4 + CU
    z_l3 = z_prep2 + PREPREG
    z_core = z_l3 + CU
    z_l2 = z_core + CORE
    z_prep1 = z_l2 + CU
    z_l1 = z_prep1 + PREPREG

    # dielectric: three glass blocks, very light so nothing hides behind them
    for z0, z1 in ((z_prep2, z_l3), (z_core, z_l2), (z_prep1, z_l1)):
        _box(ax, 0, BOARD_X, 0, BOARD_Y, z0, z1, DIELECTRIC, alpha=0.10)

    # L4 traces (context), L3 power plane, L2 ground plane
    for y in (0.28 * BOARD_Y, 0.72 * BOARD_Y):
        _box(ax, 0.15 * BOARD_X, 0.80 * BOARD_X, y - 0.14, y + 0.14,
             z_l4, z_l4 + CU, STRIP, alpha=0.45)
    _plate(ax, z_l3, POWER, 0.14)
    _plate(ax, z_l2, PLANE, 0.20)

    x0, x1 = 0.35 * BOARD_X, 0.35 * BOARD_X + TRACE_L
    yc = 0.5 * BOARD_Y
    r_via = 0.18

    # vias first, then the strip on top of them
    for x in (x0, x1):
        _cylinder(ax, x, yc, z_l2, z_l1 + CU, r_via, STRIP)
        ax.add_collection3d(Poly3DCollection(
            [[(x + 0.9 * r_via * np.cos(t), yc + 0.9 * r_via * np.sin(t),
               z_l2 + 0.004) for t in np.linspace(0, 2 * np.pi, 24)]],
            facecolor="#f8fafc", edgecolor=PORT, linewidths=0.7, alpha=1.0))

    _box(ax, x0, x1, yc - TRACE_W / 2, yc + TRACE_W / 2, z_l1, z_l1 + CU,
         STRIP, alpha=1.0, edge="#7f1d1d", lw=0.6)

    xt = 0.74 * BOARD_X
    _cylinder(ax, xt, 0.80 * BOARD_Y, z_l4, z_l1 + CU, r_via, "#94a3b8", alpha=0.85)
    ax.text(xt + 0.3, 0.80 * BOARD_Y + 0.9, z_l1 + 0.10,
            "via through L1..L4\n(context)", fontsize=6.4, color="#475569")

    for z, name in ((z_l1, "L1 signal"), (z_l2, "L2 ground"),
                    (z_l3, "L3 power"), (z_l4, "L4 signal")):
        ax.text(-0.7, -1.05, z, name, fontsize=6.6, color=INK, ha="left",
                va="center")

    for x, n in ((x0, 1), (x1, 2)):
        ax.text(x, yc + 1.05, z_l1 + 0.05, f"port {n}", fontsize=6.8,
                color=PORT, ha="center", va="bottom",
                bbox=dict(fc="white", ec="none", alpha=0.75, pad=0.8))

    ax.set_xlim(0, BOARD_X)
    ax.set_ylim(-1.6, BOARD_Y + 0.2)
    ax.set_zlim(0, TOTAL * 1.02)
    ax.set_box_aspect((BOARD_X, BOARD_Y + 1.8, TOTAL * 2.6), zoom=1.34)
    ax.set_xlabel("x  [mm]", fontsize=7.0, labelpad=-1)
    ax.set_ylabel("y  [mm]", fontsize=7.0, labelpad=-1)
    ax.set_zlabel("z  [mm]", fontsize=7.0, labelpad=-2)
    ax.tick_params(labelsize=5.8, pad=-2)
    ax.view_init(elev=18, azim=-72)


def panel_b(ax) -> None:
    """Cross-section of the DUT: strip at the top, PEC at the bottom."""
    cell, height, radius, nseg, ncell = 0.4, 0.8, 0.1, 8, 10
    length = ncell * cell

    ax.add_patch(Rectangle((0, 0), length, height, fc=DIELECTRIC, ec=LAYER_EDGE,
                           lw=0.8, alpha=0.55, zorder=1))
    # PEC at the bottom
    ax.plot([0, length], [0, 0], color=INK, lw=2.6, solid_capstyle="butt", zorder=4)
    for i in range(31):
        x = i * length / 30.0
        ax.plot([x, x + length / 30.0], [0, -0.05], color=INK, lw=0.8, zorder=3)
    ax.text(length / 2, -0.115, "PEC  (z = t)", fontsize=6.8, color=INK, ha="center")

    # strip on top
    ax.add_patch(Rectangle((0, height - 0.012), length, 0.024, fc=STRIP,
                           ec="#7f1d1d", lw=0.6, zorder=6))

    # basis functions, drawn below the strip inside the dielectric as the hat
    # peaks they are, with a light fill
    for k in range(-1, ncell + 1):
        xp = (k + 1) * cell
        if xp < -1e-9 or xp > length + 1e-9:
            continue
        lo = max(xp - cell, 0.0)
        hi = min(xp + cell, length)
        ax.fill([lo, xp, hi], [height - 0.012, height - 0.085, height - 0.012],
                color=STRIP, alpha=0.22, lw=0.0, zorder=5)
        ax.plot([lo, xp, hi], [height - 0.012, height - 0.085, height - 0.012],
                color=STRIP, lw=0.5, alpha=0.55, zorder=5)
    ax.text(length * 0.5, height - 0.175,
            f"rooftop basis: {ncell + 2} unknowns, ramps at both ends",
            fontsize=6.2, color=STRIP, ha="center")

    # current directions, the point of the picture
    ax.annotate("", xy=(length * 0.40, height + 0.028), xytext=(length * 0.26, height + 0.028),
                arrowprops=dict(arrowstyle="-|>", color="#7f1d1d", lw=1.3), zorder=11)
    ax.text(length * 0.33, height + 0.055, r"$J_x$", fontsize=7.5, color="#7f1d1d",
            ha="center")
    ax.annotate("", xy=(length * 0.10, height * 0.60), xytext=(length * 0.10, height * 0.80),
                arrowprops=dict(arrowstyle="-|>", color="#7f1d1d", lw=1.3), zorder=11)
    ax.text(length * 0.115, height * 0.70, r"$J_z$", fontsize=7.5, color="#7f1d1d",
            ha="left")

    for x in (0.0, length):
        nodes = np.linspace(0, height, nseg + 1)
        ax.plot([x, x], [0, height], color=STRIP, lw=2.4, solid_capstyle="round",
                zorder=7)
        for z in nodes:
            ax.plot([x], [z], marker="o", ms=2.0, color="white", mec=STRIP,
                    mew=0.8, zorder=8)
        ax.add_patch(Circle((x, 0.0), 0.085, fc="white", ec=PORT, lw=1.3, zorder=9))
        ax.annotate("", xy=(x + 0.0, 0.02), xytext=(x + 0.0, -0.075),
                    arrowprops=dict(arrowstyle="<|-|>", color=PORT, lw=1.0), zorder=10)
        side = -0.55 if x == 0.0 else 0.55
        ax.text(x + side, -0.075, "delta gap\n= port", fontsize=6.4, color=PORT,
                ha="center", va="top",
                bbox=dict(fc="white", ec="none", alpha=0.85, pad=0.6))
        ax.text(x, height * 0.45, "  " if x else "", fontsize=6)

    ax.annotate("via, r = 0.1 mm, 8 segments", xy=(length * 0.5, height * 0.52),
                xytext=(length * 0.62, height * 0.66), fontsize=6.4, color=STRIP,
                ha="center",
                arrowprops=dict(arrowstyle="-", color=STRIP, lw=0.7, ls=":"))
    ax.annotate("", xy=(length * 0.90, 0.0), xytext=(length * 0.90, height),
                arrowprops=dict(arrowstyle="<->", color="#5b6b7c", lw=0.9))
    ax.text(length * 0.905, height / 2, "t", fontsize=8, color="#5b6b7c",
            va="center")
    ax.text(length * 0.06, height * 0.17, f"eps_r = {EPS_R}", fontsize=6.8,
            color="#5b6b7c", ha="left")
    ax.text(length * 0.06, height * 0.38,
            f"strip  W = {ncell * cell:.1f} mm  ({ncell} cells of {cell} mm)",
            fontsize=6.6, color=STRIP, ha="left")

    ax.set_xlim(-0.95, length + 0.95)
    ax.set_ylim(-0.45, height + 0.10)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_title("B — what the solver meshes: one layer, strip at z = 0, PEC at z = t",
                 fontsize=10.5, color=INK, loc="left", y=0.98)


def main() -> None:
    fig = plt.figure(figsize=(13.2, 5.2))
    ax3d = fig.add_axes((-0.02, 0.03, 0.60, 0.86), projection="3d")
    ax2d = fig.add_axes((0.605, 0.10, 0.385, 0.80))

    panel_a(ax3d)
    panel_b(ax2d)

    fig.text(0.012, 0.965, "The PCB, and the part of it the solver integrates",
             fontsize=12.5, color=INK, ha="left", va="top")
    fig.text(0.012, 0.905, "A — 4-layer board, 1.64 mm", fontsize=10.5, color=INK,
             ha="left", va="top")
    fig.text(0.012, 0.028,
             "1.64 mm stackup: 4 copper foils of 0.035 mm, prepreg 0.20 + 0.20 mm, core 1.10 mm, "
             "eps_r = 4.3, tan_d = 0.02.   L3, L4 and the through-via are board context; "
             "the model is panel B.",
             fontsize=7.2, color="#5b6b7c", ha="left")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT, dpi=170, facecolor="white")
    plt.close(fig)
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
