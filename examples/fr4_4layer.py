"""A real 4-layer FR-4 board: stackup, cross-section, and a solved microstrip.

    python examples/fr4_4layer.py

What this does and does not do
------------------------------
It builds a standard 1.6 mm four-layer FR-4 stackup, renders it, meshes a 50 ohm
microstrip on L1 over the L2 ground plane, and solves it with the layered
kernel (eps_r = 4.3, tan_d = 0.02) rather than the air image kernel.

It does **not** produce an S-parameter or a Z0 measurement, because the port is
still a planar gap and a microstrip port must be vertical (strip -> L2 ground).
See docs/adr/0002-vertical-ports.md. The Hammerstad number printed below is an
analytic target, not a solver result, and is labelled as such.
"""

from __future__ import annotations

import math
import os
import pathlib
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyArrowPatch, Rectangle

from mom2d.analysis import solve_ports
from mom2d.basis import RooftopSpace
from mom2d.geometry import BBox, GridSpec, rasterize, rect
from mom2d.greens.layered import LayeredGreen
from mom2d.ports import ModalPort, PortSpec, find_rooftops_on_edge
from mom2d.stackup import Layer, Stackup

OUT = ROOT / "docs" / "figures"
OUT.mkdir(parents=True, exist_ok=True)

ETA0 = 376.730313668
CU = 0.035          # copper foil, mm
PREPREG = 0.200     # L1 -> L2, mm
CORE = 1.100        # L2 -> L3, mm
EPS_R = 4.3
TAN_D = 0.020

# (label, thickness mm, eps_r or None for copper, kind)
STACK = [
    ("L1  signal", CU, None, "signal"),
    ("prepreg", PREPREG, EPS_R, "dielectric"),
    ("L2  ground", CU, None, "plane"),
    ("core", CORE, EPS_R, "dielectric"),
    ("L3  power", CU, None, "plane"),
    ("prepreg", PREPREG, EPS_R, "dielectric"),
    ("L4  signal", CU, None, "signal"),
]

# Microstrip solve: 0.1 mm cells, 0.4 mm wide line, 0.2 mm above L2.
CELL = 0.1e-3
W_CELLS, H_CELLS = 4, 2
L_CELLS = int(os.environ.get("FR4_CELLS", "20"))
F_HZ = 5e9


def hammerstad(u: float, er: float) -> tuple[float, float]:
    """Analytic (Wheeler/Hammerstad) Z0 and eps_eff. Target, not a result."""
    if u <= 1.0:
        f = 6.0 + (2 * math.pi - 6.0) * math.exp(-(30.666 / u) ** 0.7528)
        ee = (er + 1) / 2 + (er - 1) / 2 * (1 / math.sqrt(1 + 12 / u)
                                            + 0.04 * (1 - u) ** 2)
        return (ETA0 / (2 * math.pi)) * math.log(f / u + math.sqrt(1 + (2 / u) ** 2)) / math.sqrt(ee), ee
    ee = (er + 1) / 2 + (er - 1) / 2 * (1 + 12 / u) ** -0.5
    z0 = ETA0 / (math.sqrt(ee) * (u + 1.393 + 0.667 * math.log(u + 1.444)))
    return z0, ee


def fig_stackup(path: pathlib.Path) -> None:
    fig, ax = plt.subplots(figsize=(9, 5.2))
    z = 0.0
    for label, t, er, kind in STACK:
        if kind == "dielectric":
            ax.add_patch(Rectangle((0, z), 30, t, facecolor="#dbeafe",
                                   edgecolor="#64748b", lw=0.8))
            ax.text(15, z + t / 2, f"{label}   eps_r = {er}   tan_d = {TAN_D}",
                    ha="center", va="center", fontsize=8.5)
        else:
            face = "#b45309" if kind == "plane" else "#d97706"
            ax.add_patch(Rectangle((0, z), 30, t, facecolor=face,
                                   edgecolor="#7c2d12", lw=0.6))
            ax.text(0.3, z + t / 2, label + ("" if kind == "plane" else "  (patterned)"),
                    va="center", fontsize=7.5, color="white", fontweight="bold")
        z += t

    # microstrip drawn *inside* the L1 copper band, not floating above it
    ax.add_patch(Rectangle((9.0, 0.0), 12.0, CU, facecolor="#c0392b",
                           edgecolor="#7f1d1d", lw=0.8))
    ax.text(15, -0.16, "microstrip  W = 0.4 mm", ha="center", fontsize=8.5,
            color="#7f1d1d")

    # the electrical reference distance: bottom of L1 to top of L2
    ax.annotate("", xy=(2.0, CU), xytext=(2.0, CU + PREPREG),
                arrowprops=dict(arrowstyle="<->", lw=1.1, color="#111827"))
    ax.text(2.3, CU + PREPREG / 2, "h = 0.20 mm", fontsize=8, va="center")

    # the port that does not exist yet
    ax.add_patch(FancyArrowPatch((21.0, -0.05), (21.0, CU + PREPREG),
                                 arrowstyle="-|>", mutation_scale=14,
                                 lw=1.6, ls="--", color="#dc2626"))
    ax.text(21.3, (CU + PREPREG) / 2, "vertical port\n(NOT IMPLEMENTED)",
            fontsize=8, color="#dc2626", va="center")

    ax.set_xlim(0, 30)
    ax.set_ylim(z + 0.15, -0.55)
    ax.set_xlabel("x  [mm]  (not to scale)")
    ax.set_ylabel("z  [mm]")
    ax.set_yticks(np.arange(0, z + 0.01, 0.2))
    ax.set_title("4-layer FR-4 stackup, 1.64 mm total", fontsize=11)
    ax.grid(axis="y", alpha=0.25)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def fig_board(path: pathlib.Path) -> None:
    fig, ax = plt.subplots(figsize=(8.4, 5.2))
    ax.add_patch(Rectangle((0, 0), 40, 25, facecolor="#065f46", alpha=0.18,
                           edgecolor="#065f46", lw=1.4))
    # L2 ground pour hinted with a hatch border
    ax.add_patch(Rectangle((1, 1), 38, 23, facecolor="none", edgecolor="#334155",
                           lw=0.8, ls=":"))
    ax.text(2, 23.2, "L2 ground plane (reference)", fontsize=8.5, color="#334155")

    ax.add_patch(Rectangle((2, 11.8), 34, 0.4, facecolor="#c0392b"))
    ax.text(19, 13.0, "microstrip  0.4 mm", ha="center", fontsize=9, color="#7f1d1d")
    for x in (2.0, 36.0):
        ax.axvline(x, color="#dc2626", ls="--", lw=1.2)
    ax.text(2.3, 10.2, "port 1", color="#dc2626", fontsize=8)
    ax.text(35.2, 10.2, "port 2", color="#dc2626", fontsize=8, ha="right")

    for (x, y) in ((6, 4), (12, 20), (28, 5), (33, 19)):
        ax.add_patch(Circle((x, y), 0.45, facecolor="#9ca3af", edgecolor="#374151"))
    ax.text(6.0, 2.7, "vias / return path", fontsize=7.5, color="#374151", ha="center")

    ax.set_xlim(-1, 41)
    ax.set_ylim(-1, 26)
    ax.set_aspect("equal")
    ax.set_xlabel("x  [mm]")
    ax.set_ylabel("y  [mm]")
    ax.set_title("Top view: L1 signal layer over the L2 ground", fontsize=11)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def solve_microstrip():
    w, L, h = W_CELLS * CELL, L_CELLS * CELL, H_CELLS * CELL
    grid = GridSpec(CELL, BBox(0.0, 0.0, L, w))
    cells = rasterize([rect(0, 0, L, w)], grid)
    space = RooftopSpace(cells)
    stack = Stackup((Layer("prepreg", h, eps_r=EPS_R, tan_delta=TAN_D),))
    green = LayeredGreen(stack, top="open", bottom="pec", top_eps_r=1.0)
    left = find_rooftops_on_edge(space, 0, CELL, axis=0)
    right = find_rooftops_on_edge(space, 0, L - CELL, axis=0)
    ports = [
        ModalPort(PortSpec("p1", 0, BBox(0, 0, CELL, w), axis=0), left, direction=+1.0),
        ModalPort(PortSpec("p2", 0, BBox(0, 0, CELL, w), axis=0), right, direction=+1.0),
    ]
    # LayeredGreen puts the substrate's top interface at z = 0, so the metal
    # sits there and the PEC ground is the bottom of the layer (z = h).
    sol = solve_ports(space, green, ports, F_HZ, layer_z_m={0: 0.0})
    return space, sol


def fig_currents(space, sol, path: pathlib.Path) -> np.ndarray:
    nx, ny = space.cells.grid.nx, space.cells.grid.ny
    J = np.full((ny, nx - 1), np.nan)
    for k, u in enumerate(space.unknowns):
        if u.axis == 0 and 0 <= u.ix < nx - 1:
            J[u.iy, u.ix] = abs(sol.currents[k, 0])

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10, 3.4),
                                   gridspec_kw={"width_ratios": [1.3, 1]})
    im = ax1.imshow(J, origin="lower", cmap="inferno",
                    extent=[0.5, L_CELLS - 0.5, 0.5, W_CELLS - 0.5], aspect="equal")
    ax1.set_xlabel("x  [cell]")
    ax1.set_ylabel("y  [cell]")
    ax1.set_title("|J| on the FR-4 microstrip (L1 over L2)", fontsize=10)
    fig.colorbar(im, ax=ax1, fraction=0.046, label="A/m")

    profile = np.nansum(J, axis=0)
    ax2.plot(np.arange(len(profile)), profile, "o-", color="#c0392b")
    ax2.set_xlabel("x  [cell]")
    ax2.set_ylabel("summed |I|  [A/m]")
    ax2.set_title("Same open-ended decay as the air case", fontsize=10)
    ax2.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return profile


def main() -> None:
    p_stack = OUT / "fr4_stackup.png"
    p_board = OUT / "fr4_board.png"
    p_cur = OUT / "fr4_currents.png"

    fig_stackup(p_stack)
    fig_board(p_board)

    total = sum(t for _, t, _, _ in STACK)
    print("4-layer FR-4 stackup")
    print("  {:<14}{:>10}{:>8}{:>10}".format("layer", "t [mm]", "eps_r", "tan_d"))
    for label, t, er, kind in STACK:
        print("  {:<14}{:>10.3f}{:>8}{:>10}".format(
            label, t, "-" if er is None else f"{er:.1f}",
            "-" if kind != "dielectric" else f"{TAN_D:.3f}"))
    print(f"  total: {total:.2f} mm")

    u = W_CELLS / H_CELLS
    z0, eeff = hammerstad(u, EPS_R)
    print()
    print(f"microstrip W/h = {u:.1f}  (W = {W_CELLS*CELL*1e3:.2f} mm, "
          f"h = {H_CELLS*CELL*1e3:.2f} mm)")
    print(f"  Hammerstad target: Z0 = {z0:.1f} ohm, eps_eff = {eeff:.2f}   "
          f"[analytic, NOT a solver result]")

    figures = [p_stack, p_board]
    if "--solve" in sys.argv:
        try:
            space, sol = solve_microstrip()
            profile = fig_currents(space, sol, p_cur)
            figures.append(p_cur)
            print()
            print(f"  solved on FR-4 (eps_r = {EPS_R}), N = {space.n_unknowns}:")
            print("  current along x:", " ".join(f"{v:.2f}" for v in profile))
            print(f"  |S11| = {abs(sol.s_matrix[0, 0]):.4f}   "
                  f"|S21| = {abs(sol.s_matrix[1, 0]):.4f}   "
                  f"Z11 = {sol.z_matrix[0, 0].imag:.1f}j ohm")
            print("  (these S-parameters are NOT a measurement: the port is planar)")
        except Exception as exc:  # keep the figures even if the solve fails
            print(f"  solve failed: {type(exc).__name__}: {exc}")
    else:
        print()
        print("  solve skipped: dense assembly with the layered kernel measures")
        print("  ~20 s per self-term, i.e. roughly 45 min at N = 136.")
        print("  Pass --solve to attempt it anyway.")

    print()
    print("figures:")
    for p in figures:
        print(f"  {p.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
