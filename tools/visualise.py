"""Visualise what the solver is actually modelling.

Run from the project root:

    python tools/visualise.py

Writes PNGs to docs/figures/ and prints an ASCII map of the current density so
the picture is visible in a terminal too.

The geometry is the validation case from tests/test_phase5.py: an air-filled
2 mm gap over a PEC ground, 12 x 4 cells of 1 mm, driven by a full-width port.
It is deliberately *not* a real board — see the note in the geometry figure.
"""

from __future__ import annotations

import pathlib
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

from mom2d.analysis import solve_ports
from mom2d.basis import RooftopSpace
from mom2d.geometry import BBox, GridSpec, rasterize, rect
from mom2d.greens.pec_ground import PecGroundGreen
from mom2d.ports import ModalPort, PortSpec, find_rooftops_on_edge

CELL = 1e-3
W_CELLS, L_CELLS, H_CELLS = 4, 12, 2
F_HZ = 2e9
OUT = ROOT / "docs" / "figures"
OUT.mkdir(parents=True, exist_ok=True)


def build():
    w, L, h = W_CELLS * CELL, L_CELLS * CELL, H_CELLS * CELL
    grid = GridSpec(CELL, BBox(0.0, 0.0, L, w))
    cells = rasterize([rect(0, 0, L, w)], grid)
    space = RooftopSpace(cells)
    green = PecGroundGreen(height_m=h)
    left = find_rooftops_on_edge(space, 0, CELL, axis=0)
    right = find_rooftops_on_edge(space, 0, L - CELL, axis=0)
    p1 = ModalPort(PortSpec("p1", 0, BBox(0, 0, CELL, w), axis=0), left, direction=+1.0)
    p2 = ModalPort(PortSpec("p2", 0, BBox(0, 0, CELL, w), axis=0), right, direction=+1.0)
    return space, green, [p1, p2], w, L, h


def fig_geometry(space, w, L, h):
    mask = space.cells.occupancy[0]
    fig, ax = plt.subplots(figsize=(7.5, 3.2))
    ax.imshow(mask, origin="lower", cmap="Blues", vmin=0, vmax=1.6,
              extent=[0, L * 1e3, 0, w * 1e3], aspect="equal")
    for x in (CELL * 1e3, (L - CELL) * 1e3):
        ax.axvline(x, color="crimson", lw=2, ls="--")
    ax.text(CELL * 1e3, w * 1e3 * 0.5, " port 1", color="crimson", va="center", fontsize=9)
    ax.text((L - CELL) * 1e3, w * 1e3 * 0.5, "port 2 ", color="crimson",
            va="center", ha="right", fontsize=9)
    ax.set_xlabel("x  [mm]")
    ax.set_ylabel("y  [mm]")
    ax.set_title(f"Metal occupancy: {mask.shape[1]} x {mask.shape[0]} cells of "
                 f"{CELL*1e3:.0f} mm,  N = {space.n_unknowns} unknowns", fontsize=10)
    fig.text(0.5, 0.01,
             "air-filled gap over PEC (eps_r = 1), h = 2 mm - a validation case, not a real board",
             ha="center", fontsize=8, style="italic")
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    p = OUT / "geometry.png"
    fig.savefig(p, dpi=140)
    plt.close(fig)
    return p


def fig_section(w, h):
    fig, ax = plt.subplots(figsize=(3.2, 4.2))
    ax.add_patch(Rectangle((0, 0), w * 1e3, 0.6, color="0.15"))
    ax.text(w * 1e3 / 2, 0.3, "PEC ground", color="white", ha="center",
            va="center", fontsize=8)
    ax.add_patch(Rectangle((0, 0.6), w * 1e3, h * 1e3 - 0.6, facecolor="#dcecff",
                           edgecolor="0.5"))
    ax.text(w * 1e3 / 2, h * 1e3 / 2, "air\neps_r = 1\nh = 2 mm", ha="center",
            va="center", fontsize=8)
    ax.add_patch(Rectangle((0, h * 1e3), w * 1e3, 0.4, color="#c0392b"))
    ax.text(w * 1e3 / 2, h * 1e3 + 0.2, "strip (port plane)", color="white",
            ha="center", va="center", fontsize=7)
    ax.annotate("", xy=(w * 1e3 + 0.7, h * 1e3), xytext=(w * 1e3 + 0.7, 0),
                arrowprops=dict(arrowstyle="<->", lw=1))
    ax.text(w * 1e3 + 0.9, h * 1e3 / 2, "h", va="center", fontsize=9)
    ax.set_xlim(-0.5, w * 1e3 + 2.2)
    ax.set_ylim(-0.4, h * 1e3 + 1.2)
    ax.set_xlabel("y  [mm]")
    ax.set_ylabel("z  [mm]")
    ax.set_title("Cross-section at the port", fontsize=10)
    fig.tight_layout()
    p = OUT / "section.png"
    fig.savefig(p, dpi=140)
    plt.close(fig)
    return p


def current_grid(space, currents):
    """|I| on the x-directed edges, shape (ny, nx-1)."""
    nx, ny = space.cells.grid.nx, space.cells.grid.ny
    grid = np.full((ny, nx - 1), np.nan)
    for k, u in enumerate(space.unknowns):
        if u.axis == 0 and 0 <= u.ix < nx - 1:
            grid[u.iy, u.ix] = abs(currents[k])
    return grid


def fig_currents(space, currents, w, L):
    grid = current_grid(space, currents)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10, 3.4),
                                   gridspec_kw={"width_ratios": [1.25, 1]})
    im = ax1.imshow(grid, origin="lower", cmap="inferno",
                    extent=[0.5, L_CELLS - 0.5, 0.5, W_CELLS - 0.5], aspect="equal")
    ax1.set_xlabel("x  [cell index]")
    ax1.set_ylabel("y  [cell index]")
    ax1.set_title("|J| on x-directed edges", fontsize=10)
    fig.colorbar(im, ax=ax1, fraction=0.046, label="A/m")

    profile = np.nansum(grid, axis=0)
    ax2.plot(np.arange(len(profile)), profile, "o-", color="#c0392b")
    ax2.set_xlabel("x  [cell index]")
    ax2.set_ylabel("summed |I| across width  [A/m]")
    ax2.set_title("Current decays to the open end", fontsize=10)
    ax2.grid(alpha=0.3)
    fig.tight_layout()
    p = OUT / "currents.png"
    fig.savefig(p, dpi=140)
    plt.close(fig)
    return p, profile


def fig_sweep(space, green, ports, h):
    freqs = np.array([3, 5, 6.2, 6.8, 7.4, 8, 10]) * 1e9
    s11, s21, z11 = [], [], []
    for f in freqs:
        sol = solve_ports(space, green, ports, float(f), layer_z_m={0: h})
        s11.append(abs(sol.s_matrix[0, 0]))
        s21.append(abs(sol.s_matrix[1, 0]))
        z11.append(sol.z_matrix[0, 0].imag)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10, 3.4))
    ax1.plot(freqs / 1e9, s11, "o-", label="|S11|")
    ax1.plot(freqs / 1e9, s21, "s-", label="|S21|")
    ax1.set_xlabel("frequency  [GHz]")
    ax1.set_ylabel("magnitude")
    ax1.set_ylim(0, 1.05)
    ax1.grid(alpha=0.3)
    ax1.legend()
    ax1.set_title("Port 2 open: nearly total reflection", fontsize=10)
    ax2.plot(freqs / 1e9, z11, "o-", color="#8e44ad")
    ax2.axhline(0.0, color="0.6", lw=1)
    ax2.set_xlabel("frequency  [GHz]")
    ax2.set_ylabel("Im Z11  [ohm]")
    ax2.grid(alpha=0.3)
    ax2.set_title("Always capacitive: no resonance", fontsize=10)
    fig.tight_layout()
    p = OUT / "sweep.png"
    fig.savefig(p, dpi=140)
    plt.close(fig)
    return p, freqs, s11, s21, z11


def ascii_map(grid):
    peak = np.nanmax(grid)
    ramp = " .:-=+*#%@"
    lines = []
    for iy in range(grid.shape[0] - 1, -1, -1):
        row = []
        for ix in range(grid.shape[1]):
            v = grid[iy, ix]
            row.append(" " if np.isnan(v) else ramp[int(min(v / peak, 1.0) * 9)])
        lines.append("  " + "".join(row))
    return "\n".join(lines)


def main():
    space, green, ports, w, L, h = build()
    sol = solve_ports(space, green, ports, F_HZ, layer_z_m={0: h})
    grid = current_grid(space, sol.currents[:, 0])

    p1 = fig_geometry(space, w, L, h)
    p2 = fig_section(w, h)
    p3, profile = fig_currents(space, sol.currents[:, 0], w, L)
    p4, freqs, s11, s21, z11 = fig_sweep(space, green, ports, h)

    print("figures written:")
    for p in (p1, p2, p3, p4):
        print(f"  {p.relative_to(ROOT)}")
    print()
    print("|J| on x-directed edges (2 GHz), y = 0 at the bottom:")
    print(ascii_map(grid))
    print()
    print("current along x, summed across the width:")
    print("  " + " ".join(f"{v:5.2f}" for v in profile))
    print()
    print("S-parameters at 2 GHz: |S11| = %.4f   |S21| = %.4f   Z11 = %.2fj ohm"
          % (abs(sol.s_matrix[0, 0]), abs(sol.s_matrix[1, 0]), sol.z_matrix[0, 0].imag))


if __name__ == "__main__":
    main()
