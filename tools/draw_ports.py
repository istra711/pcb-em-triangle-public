"""Draw where the four ports sit on the 50 mm / 10 mm board.

Plan view and a y-z section at the near end.  Geometry is the one the solver
builds (`tools/check_multiport.build_model`, preset `board`): 0.5 mm traces,
0.508 mm core, L1 on the surface, L2 at 0.254 mm, ground at 0.508 mm, ports at
x = 0 and x = 50 mm, via radius 50 um.

    $env:PYTHONPATH='src'
    python tools/draw_ports.py --out docs/figures/report/board_ports.png
"""

from __future__ import annotations

import argparse
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Circle, Rectangle  # noqa: E402

L, W, SEP = 50.0, 0.5, 10.0          # mm, traces at y in [0,0.5] and [10,10.5]
B, H2, R = 0.508, 0.254, 0.05        # mm
MARGIN = 2.0
PORTS = [("P1", 0.0, W / 2, 0.0), ("P2", 0.0, SEP + W / 2, H2),
         ("P3", L, W / 2, 0.0), ("P4", L, SEP + W / 2, H2)]
C1, C2, CG = "#b5651d", "#d9a441", "#7a7a7a"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="docs/figures/report/board_ports.png")
    args = ap.parse_args(argv)

    fig = plt.figure(figsize=(10.5, 4.6))
    ax = fig.add_axes([0.06, 0.12, 0.52, 0.80])
    ax.set_aspect("equal")
    x0, x1 = -MARGIN, L + MARGIN
    y0, y1 = -MARGIN, SEP + W + MARGIN

    ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, facecolor="#f2efe9",
                           edgecolor="#8a8a8a", lw=1.0, zorder=0))
    ax.add_patch(Rectangle((0, 0), L, W, facecolor=C1, edgecolor="k", lw=0.5,
                           zorder=2, label="L1 trace  (top, z = 0)"))
    ax.add_patch(Rectangle((0, SEP), L, W, facecolor=C2, edgecolor="k", lw=0.5,
                           zorder=1, alpha=0.85,
                           label="L2 trace  (buried, z = 0.254 mm)"))

    for name, x, y, z in PORTS:
        ax.add_patch(Circle((x, y), R + 0.35, facecolor="none", edgecolor="#c0392b",
                            lw=1.4, zorder=4))
        ax.annotate(name, (x, y), xytext=(0, 14 if y < 5 else -20),
                    textcoords="offset points", ha="center", fontsize=9,
                    color="#c0392b", fontweight="bold")

    ax.annotate("", xy=(0, -1.2), xytext=(L, -1.2),
                arrowprops=dict(arrowstyle="<->", lw=0.9))
    ax.text(L / 2, -1.75, "50 mm", ha="center", va="top", fontsize=8)
    ax.annotate("", xy=(-1.2, W / 2), xytext=(-1.2, SEP + W / 2),
                arrowprops=dict(arrowstyle="<->", lw=0.9))
    ax.text(-1.6, SEP / 2, "10 mm\ncentre-centre", rotation=90, ha="right",
            va="center", fontsize=7)
    ax.set_xlim(x0 - 3, x1 + 1.5)
    ax.set_ylim(y0 - 3, y1 + 1.0)
    ax.set_xlabel("x  [mm]")
    ax.set_ylabel("y  [mm]")
    ax.set_title("plan view — 0.5 mm traces, 9.5 mm edge gap", fontsize=9)
    ax.grid(alpha=0.25, lw=0.4)
    ax.legend(loc="upper left", fontsize=7, framealpha=0.9, borderpad=0.4)

    sec = fig.add_axes([0.66, 0.12, 0.31, 0.80])
    ys0, ys1 = -1.5, SEP + W + 1.5
    sec.add_patch(Rectangle((ys0, 0), ys1 - ys0, B, facecolor="#e8e2d4",
                            edgecolor="none", zorder=0))
    sec.add_patch(Rectangle((ys0, B), ys1 - ys0, 0.06, facecolor=CG,
                            edgecolor="k", lw=0.4, zorder=2))
    sec.add_patch(Rectangle((0, -0.035), W, 0.07, facecolor=C1, edgecolor="k",
                            lw=0.4, zorder=3))
    sec.add_patch(Rectangle((SEP, H2 - 0.035), W, 0.07, facecolor=C2,
                            edgecolor="k", lw=0.4, zorder=3))
    for name, y, z in (("P1", W / 2, 0.0), ("P2", SEP + W / 2, H2),
                       ("P3", W / 2, 0.0), ("P4", SEP + W / 2, H2)):
        sec.plot([y, y], [z, B], color="#c0392b", lw=1.2, zorder=4)
        sec.plot([y], [B], marker="o", ms=3, color="#c0392b", zorder=4)
    sec.text(W / 2, B + 0.09, "P1 / P3 via", ha="center", fontsize=6.5,
             color="#c0392b")
    sec.text(SEP + W / 2, B + 0.09, "P2 / P4 via", ha="center", fontsize=6.5,
             color="#c0392b")
    sec.text(ys1 - 0.3, B - 0.06, "L3 ground (PEC)", ha="right", va="top",
             fontsize=6.5, color="#333333")
    sec.set_xlim(ys0, ys1)
    sec.set_ylim(-0.09, B + 0.2)
    sec.set_xlabel("y  [mm]")
    sec.set_ylabel("z  [mm]")
    sec.set_title("section at x = 0", fontsize=9)
    sec.grid(alpha=0.25, lw=0.4)

    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    fig.savefig(args.out, dpi=190, bbox_inches="tight", facecolor="white")
    print("wrote", args.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
