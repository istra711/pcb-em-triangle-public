"""Test PCB: one x-oriented and one y-oriented series lumped component.

The trace runs from the left edge (P1) horizontally, through Cx, turns down
through Ly, and leaves at the right edge (P2).  Cx bridges a deliberate gap in
the horizontal trace; Ly bridges a deliberate gap in the vertical trace.  Both
are series R/L/C components; see ``docs/notes/lumped.md``.

    $env:PYTHONPATH='src'
    python tools/test_pcb_lumped.py
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys
import tempfile

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from mom2d.job import run_job                     # noqa: E402
from mom2d.sparams import read_touchstone         # noqa: E402

CELL = 0.25
FREQS = [1e9, 2e9, 5e9, 10e9]


def geometry():
    copper = [
        # input horizontal trace, ending at the Cx gap
        {"x0_mm": 0.0, "y0_mm": 2.75, "x1_mm": 3.0, "y1_mm": 3.25},
        # middle horizontal trace, after Cx, into the corner
        {"x0_mm": 3.5, "y0_mm": 2.75, "x1_mm": 5.0, "y1_mm": 3.25},
        # corner / upper vertical trace, ending at the Ly gap
        {"x0_mm": 4.5, "y0_mm": 2.25, "x1_mm": 5.0, "y1_mm": 3.25},
        # lower vertical trace, after Ly
        {"x0_mm": 4.5, "y0_mm": 1.0, "x1_mm": 5.0, "y1_mm": 1.75},
        # output horizontal trace to the right edge
        {"x0_mm": 4.5, "y0_mm": 0.75, "x1_mm": 5.5, "y1_mm": 1.25},
    ]
    return {
        "version": 1,
        "stackup": {"layers": [{"h_mm": 0.5, "eps_r": 3.66,
                                "tan_d": 0.0}],
                    "top": "open", "bottom": "pec"},
        "grid": {"cell_mm": CELL, "margin_mm": 1.0},
        "copper": {"0": copper},
        "ports": [
            {"name": "P1", "type": "line", "layer": 0,
             "x_mm": 0.0, "y_mm": 3.0},
            {"name": "P2", "type": "line", "layer": 0,
             "x_mm": 5.5, "y_mm": 1.0},
        ],
        "lumped": [
            {"type": "series", "name": "Cx", "layer": 0,
             "x0_mm": 3.0, "y0_mm": 3.0,
             "x1_mm": 3.5, "y1_mm": 3.0, "c_pf": 0.5},
            {"type": "series", "name": "Ly", "layer": 0,
             "x0_mm": 4.75, "y0_mm": 1.75,
             "x1_mm": 4.75, "y1_mm": 2.25, "l_nh": 1.0},
        ],
        "sweep": {"f_hz": FREQS},
        "solver": {"z0": 50.0, "horizontal": "fft", "n_z": 11, "nseg": 2},
    }


def _box(ax, x0, x1, y0, y1, z0, z1, color, alpha=1.0, edge=None,
         zorder=2):
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection
    v = np.array([
        [x0, y0, z0], [x1, y0, z0], [x1, y1, z0], [x0, y1, z0],
        [x0, y0, z1], [x1, y0, z1], [x1, y1, z1], [x0, y1, z1],
    ])
    faces = [[v[0], v[1], v[2], v[3]], [v[4], v[5], v[6], v[7]],
             [v[0], v[1], v[5], v[4]], [v[1], v[2], v[6], v[5]],
             [v[2], v[3], v[7], v[6]], [v[3], v[0], v[4], v[7]]]
    poly = Poly3DCollection(faces, facecolor=color,
                            edgecolor=edge or color, linewidths=0.4,
                            alpha=alpha)
    poly.set_zorder(zorder)
    ax.add_collection3d(poly)


def draw_3d(path, job):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle

    fig = plt.figure(figsize=(11.2, 7.2))
    ax = fig.add_subplot(111, projection="3d")
    ax.computed_zorder = False
    # substrate, bottom ground, top copper
    _box(ax, 0.0, 5.5, 0.0, 3.5, -0.5, 0.0, "#cfe3d2", alpha=0.22,
         edge="#9fb8a4", zorder=0)
    _box(ax, 0.0, 5.5, 0.0, 3.5, -0.55, -0.5, "#b08d57", alpha=0.9,
         zorder=1)
    for r in job["copper"]["0"]:
        _box(ax, r["x0_mm"], r["x1_mm"], r["y0_mm"], r["y1_mm"],
             0.0, 0.08, "#c47f2c", alpha=1.0, edge="#8d5a1c", zorder=3)

    # components: x = blue, y = purple, raised so neither is buried in a trace
    colors = {"x": "#1565c0", "y": "#d81b60"}
    for c in job["lumped"]:
        if c["type"] == "shunt":
            x, y = c["x_mm"], c["y_mm"]
            _box(ax, x - 0.18, x + 0.18, y - 0.18, y + 0.18, 0.10, 0.65,
                 "#1f5fa8", 1.0, "#13233a", zorder=6)
        else:
            axis = c.get("axis")
            if axis is None:
                axis = ("y" if abs(c["y1_mm"] - c["y0_mm"])
                        > abs(c["x1_mm"] - c["x0_mm"]) else "x")
            if axis == "y":
                x = c["x0_mm"]
                _box(ax, x - 0.16, x + 0.16, c["y0_mm"], c["y1_mm"],
                     0.10, 0.65, colors["y"], 1.0, "#3b0a4a", zorder=6)
            else:
                y = c["y0_mm"]
                _box(ax, c["x0_mm"], c["x1_mm"], y - 0.16, y + 0.16,
                     0.10, 0.65, colors["x"], 1.0, "#13233a", zorder=6)

    for name, (x, y) in (("P1", (0.0, 3.0)), ("P2", (5.5, 1.0))):
        ax.quiver(x, y, 0.1, 0.0, 0.0, 0.9, color="#b03030",
                  arrow_length_ratio=0.25, linewidth=1.5, zorder=10)
        ax.text(x, y, 1.12, name, color="#b03030", fontsize=10,
                fontweight="bold", zorder=10)

    # both component labels get leader lines; neither is at the clipped edge
    ax.plot([3.25, 3.25], [3.60, 3.16], [0.95, 0.65],
            color=colors["x"], lw=1.2, zorder=9)
    ax.text(2.55, 3.62, 1.02, "Cx = 0.5 pF\nx-oriented series",
            color=colors["x"], fontsize=9, zorder=10)
    ax.plot([4.05, 4.62], [0.98, 1.78], [1.02, 0.65],
            color=colors["y"], lw=1.2, zorder=9)
    ax.text(3.42, 0.56, 1.10, "Ly = 1 nH\ny-oriented series",
            color=colors["y"], fontsize=9, zorder=10)

    ax.set_xlim(0.0, 5.5)
    ax.set_ylim(0.0, 3.5)
    ax.set_zlim(-0.6, 1.35)
    ax.set_xlabel("x / mm")
    ax.set_ylabel("y / mm")
    ax.set_zlabel("z / mm")
    ax.set_title("Test PCB: x-oriented Cx and y-oriented Ly series components",
                 loc="left")
    ax.view_init(elev=34, azim=-58)
    ax.set_box_aspect((5.5, 3.5, 1.9))

    # 2D top-view inset: unambiguously shows both component locations.
    # Keep it in the empty lower-left so it never covers the Ly/P2 corner.
    axi = fig.add_axes([0.04, 0.06, 0.28, 0.28])
    for r in job["copper"]["0"]:
        axi.add_patch(Rectangle(
            (r["x0_mm"], r["y0_mm"]),
            r["x1_mm"] - r["x0_mm"], r["y1_mm"] - r["y0_mm"],
            facecolor="#e8b06a", edgecolor="#8d5a1c", linewidth=0.7))
    axi.add_patch(Rectangle((3.0, 2.84), 0.5, 0.32, facecolor=colors["x"],
                            edgecolor="#13233a", linewidth=0.8))
    axi.add_patch(Rectangle((4.59, 1.75), 0.32, 0.5, facecolor=colors["y"],
                            edgecolor="#3b0a4a", linewidth=0.8))
    axi.text(3.25, 3.34, "Cx", color=colors["x"], ha="center",
             fontweight="bold")
    axi.text(4.75, 2.0, "Ly", color=colors["y"], ha="center",
             fontweight="bold")
    axi.plot([0.0], [3.0], "o", color="#b03030", ms=4)
    axi.plot([5.5], [1.0], "o", color="#b03030", ms=4)
    axi.text(0.08, 3.05, "P1", color="#b03030")
    axi.text(5.2, 1.0, "P2", color="#b03030")
    axi.set_xlim(-0.15, 5.65)
    axi.set_ylim(0.55, 3.55)
    axi.set_aspect("equal")
    axi.set_xlabel("x / mm", fontsize=8)
    axi.set_ylabel("y / mm", fontsize=8)
    axi.tick_params(labelsize=7)
    axi.set_title("top view: both components", fontsize=9)

    fig.subplots_adjust(left=0.02, right=0.98, top=0.93, bottom=0.02)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=180, facecolor="white")
    plt.close(fig)


def draw_s(path, f, s):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(7.6, 4.2))
    ax.plot(f / 1e9, 20 * np.log10(np.maximum(abs(s[:, 0, 0]), 1e-30)),
            "o-", color="#b03030", lw=1.5, label="S11")
    ax.plot(f / 1e9, 20 * np.log10(np.maximum(abs(s[:, 1, 0]), 1e-30)),
            "o-", color="#1f5fa8", lw=1.5, label="S21")
    ax.set_xlabel("frequency / GHz")
    ax.set_ylabel("magnitude / dB")
    ax.set_title("Test PCB: Cx = 0.5 pF (x series), Ly = 1 nH (y series)",
                 loc="left")
    ax.grid(True, color="#e3e7ec")
    ax.legend()
    fig.tight_layout()
    fig.savefig(path, dpi=180, facecolor="white")
    plt.close(fig)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default=str(ROOT / "docs" / "figures"
                                         / "test_pcb_lumped.s2p"))
    ap.add_argument("--csv", default=str(ROOT / "docs" / "figures"
                                         / "test_pcb_lumped.csv"))
    ap.add_argument("--png", default=str(ROOT / "docs" / "figures"
                                         / "test_pcb_lumped_3d.png"))
    ap.add_argument("--spng", default=str(ROOT / "docs" / "figures"
                                          / "test_pcb_lumped_s.png"))
    ap.add_argument("--draw-only", action="store_true",
                    help="reuse the existing Touchstone; redraw only")
    args = ap.parse_args(argv)
    job = geometry()
    if args.draw_only:
        f, s, _ = read_touchstone(args.out)
        draw_3d(pathlib.Path(args.png), job)
        draw_s(pathlib.Path(args.spng), f, s)
        print("wrote", args.png)
        print("wrote", args.spng)
        return 0
    with tempfile.TemporaryDirectory() as tmp:
        p = pathlib.Path(tmp) / "test_pcb_lumped.json"
        p.write_text(json.dumps(job), encoding="utf-8")
        rep = run_job(p, out=args.out, progress=True)
        f, s, _ = read_touchstone(args.out)
    pathlib.Path(args.csv).write_text(
        "f_hz,S11,S21,S12,S22\n" + "\n".join(
            f"{fk:.6e},{s[k,0,0]:.9e},{s[k,1,0]:.9e},"
            f"{s[k,0,1]:.9e},{s[k,1,1]:.9e}"
            for k, fk in enumerate(f)) + "\n", encoding="utf-8")
    print("report:", {k: rep[k] for k in ("cells", "unknowns", "ports",
                                          "horizontal", "vias")})
    print("series:", rep["series"])
    print(f"{'f/GHz':>7} {'|S11|/dB':>9} {'|S21|/dB':>9} {'|S22|/dB':>9}")
    for k, fk in enumerate(f):
        print(f"{fk/1e9:7.2f} {20*np.log10(max(abs(s[k,0,0]),1e-30)):9.2f} "
              f"{20*np.log10(max(abs(s[k,1,0]),1e-30)):9.2f} "
              f"{20*np.log10(max(abs(s[k,1,1]),1e-30)):9.2f}")
    draw_3d(pathlib.Path(args.png), job)
    draw_s(pathlib.Path(args.spng), f, s)
    print("wrote", args.png)
    print("wrote", args.spng)
    print("wrote", args.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
