"""Illustration of the two routes to a measured port.

    python examples/port_options.py   ->  docs/figures/port-options.png

Panel A: a microstrip fed into a via. Current runs horizontally in the trace and
vertically in the via. The corner is **charge-coupled**: the two currents are
orthogonal, so the vector term vanishes and the block is the scalar kernel Gq
(ADR 0003, `mixed_assembly.assemble_cross`). No mixed kernel is needed.

Panel B: a via between two plate boundaries, fed by a gap in the wire. Every
current is vertical, so GAzz + Gq suffice. It never touches a microstrip.
"""

from __future__ import annotations

import pathlib

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Rectangle

OUT = pathlib.Path(__file__).resolve().parents[1] / "docs" / "figures" / "port-options.png"

RED = "#c0392b"
BLUE = "#2c6fa8"
GREY = "#9fb3c8"
FILL = "#eef2f6"
INK = "#1b2733"
L, H = 5.0, 1.0


def plate(ax, y, label, side="below"):
    ax.plot([0, L], [y, y], color=INK, lw=3.0, solid_capstyle="butt", zorder=3)
    step = L / 26.0
    sgn = -1.0 if side == "below" else 1.0
    for i in range(27):
        x = i * step
        ax.plot([x, x + step], [y, y + sgn * 0.045], color=INK, lw=0.9, zorder=2)
    ax.text(-0.12, y + sgn * 0.02, label, ha="right", va="center",
            fontsize=9.5, color=INK)


def arrow(ax, x0, y0, x1, y1, color=RED, lw=1.7):
    ax.annotate("", xy=(x1, y1), xytext=(x0, y0),
                arrowprops=dict(arrowstyle="-|>", color=color, lw=lw,
                                shrinkA=0, shrinkB=0), zorder=6)


def frame(ax, title):
    ax.set_title(title, fontsize=11.5, color=INK, loc="left", pad=10)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_xlim(-1.55, L + 1.25)
    ax.set_ylim(-0.72, H + 0.62)


def panel_a(ax):
    frame(ax, "A — microstrip fed into a via")
    ax.add_patch(Rectangle((0, 0), L, H, fc=FILL, ec=GREY, lw=1.0, zorder=1))
    ax.text(0.14, 0.50, "substrate", fontsize=9.5, color="#5b6b7c", zorder=2)
    plate(ax, 0.0, "ground (PEC)")

    xj = 4.15
    ax.plot([0.40, xj], [H, H], color=RED, lw=5, solid_capstyle="round", zorder=4)
    ax.plot([xj, xj], [H, 0.34], color=RED, lw=5, solid_capstyle="round", zorder=4)

    for x in (0.95, 1.85, 2.75):
        arrow(ax, x, H + 0.13, x + 0.50, H + 0.13)
    ax.text(2.15, H + 0.30, r"$J_x$  horizontal current", fontsize=9.5,
            color=RED, ha="center")

    for y in (0.80, 0.58):
        arrow(ax, xj - 0.22, y, xj - 0.22, y - 0.16)
    ax.text(xj - 0.36, 0.69, r"$J_z$", fontsize=10.5, color=RED, ha="right",
            va="center")

    ax.add_patch(Circle((xj, H), 0.14, fc="white", ec=INK, lw=1.5, zorder=7))
    ax.annotate("junction\ncharge-coupled", xy=(xj + 0.11, H + 0.09),
                xytext=(xj + 0.62, H + 0.47), fontsize=9.5, color=BLUE,
                ha="left", va="center", zorder=8,
                arrowprops=dict(arrowstyle="-", color=BLUE, lw=1.0,
                                shrinkA=2, shrinkB=2))

    ax.annotate("", xy=(xj, 0.30), xytext=(xj, 0.04),
                arrowprops=dict(arrowstyle="<|-|>", color=BLUE, lw=1.5), zorder=7)
    ax.text(xj + 0.18, 0.17, "feed", fontsize=9.5, color=BLUE, va="center")

    ax.text(-1.45, -0.48,
            "available: the corner is the charge term, not a mixed\n"
            "kernel (ADR 0003). gate: port impedance vs the stub.",
            fontsize=9, color=BLUE, va="top")


def panel_b(ax):
    frame(ax, "B — via between two plate boundaries")
    ax.add_patch(Rectangle((0, 0), L, H, fc=FILL, ec=GREY, lw=1.0, zorder=1))
    plate(ax, 0.0, "bottom PEC")
    plate(ax, H, "top PEC", side="above")

    xc, g0, g1 = 2.75, 0.32, 0.68
    ax.plot([xc, xc], [0.0, g0], color=RED, lw=5, solid_capstyle="round", zorder=4)
    ax.plot([xc, xc], [g1, H], color=RED, lw=5, solid_capstyle="round", zorder=4)

    for y in (0.955, 0.845):
        arrow(ax, xc - 0.22, y, xc - 0.22, y - 0.15)
    for y in (0.045, 0.155):
        arrow(ax, xc - 0.22, y + 0.15, xc - 0.22, y)
    ax.text(xc - 0.36, 0.50, r"$J_z$", fontsize=10.5, color=RED, ha="right",
            va="center")

    ax.annotate("", xy=(xc, g1), xytext=(xc, g0),
                arrowprops=dict(arrowstyle="<|-|>", color=BLUE, lw=1.5), zorder=7)
    ax.text(xc + 0.18, 0.50, "gap feed", fontsize=9.5, color=BLUE, va="center")

    xh = xc + 1.15
    ax.annotate("", xy=(xh, H - 0.01), xytext=(xh, 0.01),
                arrowprops=dict(arrowstyle="<|-|>", color="#5b6b7c", lw=1.0), zorder=5)
    ax.text(xh + 0.10, 0.50, r"$h$", fontsize=10, color="#5b6b7c", va="center")

    ax.text(-1.45, -0.48,
            "available now: only GAzz and Gq are used. gate: the\n"
            "capacitance against plate spacing h, which the planar port failed.",
            fontsize=9, color=BLUE, va="top")


def main() -> None:
    fig, axes = plt.subplots(1, 2, figsize=(11.0, 4.3))
    panel_a(axes[0])
    panel_b(axes[1])
    fig.suptitle("Two routes to a measured vertical port", fontsize=12.5,
                 color=INK, x=0.012, ha="left", y=0.975)
    fig.subplots_adjust(left=0.01, right=0.99, bottom=0.02, top=0.90, wspace=0.06)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT, dpi=170, facecolor="white")
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
