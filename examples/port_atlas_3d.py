"""3D construction atlas of the implemented port models.

Numbered callouts + a legend, so the geometry is readable without relying on
depth-sorted 3D text.  The drawings follow the code: the job ``line`` and
``via`` ports, the magnetic-frill via source used by ``via_sparams``, the
modal/full-width port in ``ports.py`` and the legacy one-cell delta gap.
``ThruCalibration`` is a stub and is not drawn.

    python examples/port_atlas_3d.py
"""

from __future__ import annotations

import pathlib

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "figures" / "ports3d"

SUB = "#dbeafe"
CU = "#b87333"          # copper trace / patch
CU_EDGE = "#7a4a1e"
GROUND = "#4b5563"      # graphite ground / PEC
PORT = "#7b1fa2"        # violet terminal / port
SRC = "#2e7d32"         # green source / current / M_phi
PLANE = "#1f5fa8"       # blue measurement plane
MARK = "#111827"        # black callout marker
INK = "#1b2733"
GREY = "#6b7280"


def box(ax, x0, x1, y0, y1, z0, z1, face, alpha=1.0, edge=None, lw=0.5):
    v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
         (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    faces = [[v[0], v[1], v[2], v[3]], [v[4], v[5], v[6], v[7]],
             [v[0], v[1], v[5], v[4]], [v[2], v[3], v[7], v[6]],
             [v[1], v[2], v[6], v[5]], [v[0], v[3], v[7], v[4]]]
    ax.add_collection3d(Poly3DCollection(
        faces, facecolor=face, edgecolor=edge or face, linewidths=lw, alpha=alpha))


def cylinder(ax, x, y, z0, z1, r, color, n=36, alpha=1.0):
    t = np.linspace(0.0, 2.0 * np.pi, n)
    xs = x + r * np.cos(t)
    ys = y + r * np.sin(t)
    ax.plot_surface(np.vstack([xs, xs]), np.vstack([ys, ys]),
                    np.vstack([np.full(n, z0), np.full(n, z1)]),
                    color=color, linewidth=0, antialiased=True, shade=True,
                    alpha=alpha)


def disk(ax, x, y, z, r, color, n=48, alpha=1.0):
    t = np.linspace(0.0, 2.0 * np.pi, n)
    verts = [[(x, y, z)] + [(x + r * np.cos(a), y + r * np.sin(a), z)
                             for a in t]]
    ax.add_collection3d(Poly3DCollection(
        verts, facecolor=color, edgecolor=color, linewidths=0.2, alpha=alpha))


def ring(ax, x, y, z, r_in, r_out, color, n=72, alpha=0.9):
    t = np.linspace(0.0, 2.0 * np.pi, n)
    quads = []
    for i in range(n - 1):
        a, b = t[i], t[i + 1]
        quads.append([
            (x + r_in * np.cos(a), y + r_in * np.sin(a), z),
            (x + r_out * np.cos(a), y + r_out * np.sin(a), z),
            (x + r_out * np.cos(b), y + r_out * np.sin(b), z),
            (x + r_in * np.cos(b), y + r_in * np.sin(b), z),
        ])
    ax.add_collection3d(Poly3DCollection(
        quads, facecolor=color, edgecolor=color, linewidths=0.2, alpha=alpha))


def marker(ax, x, y, z, n):
    ax.text(x, y, z, str(n), fontsize=7.0, color="white", ha="center",
            va="center", zorder=30,
            bbox=dict(boxstyle="circle,pad=0.28", fc=MARK, ec="white", lw=0.8))


def arrow(ax, x, y, z, dx, dy, dz, color=SRC, lw=2.2):
    ax.quiver(x, y, z, dx, dy, dz, color=color, linewidth=lw,
              arrow_length_ratio=0.24)


def substrate(ax, L, W, h, ground_alpha=0.30, hole=None):
    box(ax, 0, L, -0.5 * W, 0.5 * W, 0, h, SUB, alpha=0.13)
    if hole is None:
        box(ax, 0, L, -0.5 * W, 0.5 * W, -0.04, 0, GROUND, alpha=ground_alpha,
            edge="#374151", lw=0.6)
    else:
        hx, hy = hole
        # four rectangles leave a rectangular cutaway around the aperture
        box(ax, 0, hx[0], -0.5 * W, 0.5 * W, -0.04, 0, GROUND,
            alpha=ground_alpha, edge="#374151", lw=0.5)
        box(ax, hx[1], L, -0.5 * W, 0.5 * W, -0.04, 0, GROUND,
            alpha=ground_alpha, edge="#374151", lw=0.5)
        box(ax, hx[0], hx[1], -0.5 * W, hy[0], -0.04, 0, GROUND,
            alpha=ground_alpha, edge="#374151", lw=0.5)
        box(ax, hx[0], hx[1], hy[1], 0.5 * W, -0.04, 0, GROUND,
            alpha=ground_alpha, edge="#374151", lw=0.5)


def panel(ax, L, W, h, title, legend, elev=24, azim=-58):
    ax.set_xlim(-0.5, L + 0.5)
    ax.set_ylim(-0.8 * W, 0.8 * W)
    ax.set_zlim(-0.35, h + 0.55)
    ax.set_box_aspect((L + 1.0, 1.6 * W, 2.2 * (h + 0.5)))
    ax.view_init(elev=elev, azim=azim)
    ax.set_proj_type("ortho")
    ax.set_axis_off()
    ax.set_title(title, loc="left", fontsize=10.5, fontweight="bold",
                 color=INK, pad=0)
    ax.text2D(0.01, -0.02, legend, transform=ax.transAxes, fontsize=6.9,
              color=INK, va="top", ha="left", linespacing=1.35,
              clip_on=False)


def save(fig, name):
    OUT.mkdir(parents=True, exist_ok=True)
    p = OUT / name
    fig.savefig(p, dpi=190, facecolor="white", bbox_inches="tight")
    plt.close(fig)
    print("wrote", p)


# ---------------------------------------------------------------------------
def fig_line():
    L, W, h, w, cell = 7.0, 3.2, 0.9, 0.8, 0.5
    fig = plt.figure(figsize=(8.8, 6.8))
    ax = fig.add_subplot(111, projection="3d")
    substrate(ax, L, W, h)
    box(ax, 0, L, -0.5 * w, 0.5 * w, h, h + 0.05, CU, alpha=1.0,
        edge=CU_EDGE, lw=0.6)
    # 1: the terminal band at the edge (one half-rooftop per strip row)
    box(ax, 0, 0.025, -0.5 * w, 0.5 * w, h, h + 0.12, PORT, alpha=1.0)
    box(ax, 0, cell, -0.5 * w, 0.5 * w, h + 0.001, h + 0.055, PORT,
        alpha=0.22)
    marker(ax, 0.12, 0.0, h + 0.25, 1)
    # 2: one rank-one Z0 across the whole band, not one resistor per row
    xs = 0.5 * cell
    ax.plot([xs, xs], [0, 0], [h + 0.02, 0.05], color=PORT, lw=2.0)
    box(ax, xs - 0.16, xs + 0.16, -0.16, 0.16, 0.30, 0.55, "white",
        alpha=1.0, edge=PORT, lw=1.0)
    marker(ax, xs + 0.30, 0.0, 0.44, 2)
    # 3: the Thevenin source
    arrow(ax, xs, 0.0, 0.24, 0, 0, -0.18, color=SRC)
    marker(ax, xs + 0.30, 0.0, 0.16, 3)
    # current into the strip
    for x in (1.8, 3.2, 4.6, 6.0):
        arrow(ax, x, 0, h + 0.18, 0.85, 0, 0, color=SRC, lw=2.2)
    marker(ax, L * 0.72, -0.5 * W + 0.10, 0.02, 4)
    panel(ax, L, W, h,
          "Line port  —  job JSON \"type\": \"line\"",
          "1  terminal band at the domain edge: one half-rooftop per strip row; the copper is continuous (no gap).\n"
          "2  one rank-one $Z_0$ across the whole band (not one resistor per row).\n"
          "3  1 V Thevenin source behind $Z_0$; reference plane at the edge.\n"
          "4  bottom PEC (infinite in the model).  Display z is up; vertical scale exaggerated.")
    save(fig, "line-port-3d.png")


# ---------------------------------------------------------------------------
def fig_via():
    L, W, h, r, nseg = 5.0, 3.2, 1.2, 0.16, 2
    xc, yc = 2.5, 0.0
    fig = plt.figure(figsize=(8.8, 6.8))
    ax = fig.add_subplot(111, projection="3d")
    substrate(ax, L, W, h)
    box(ax, xc - 0.75, xc + 0.75, yc - 0.55, yc + 0.55, h, h + 0.06, CU,
        alpha=1.0, edge=CU_EDGE, lw=0.6)
    disk(ax, xc, yc, h + 0.061, 0.34, CU, alpha=1.0)
    zt, zb = h, h * (1.0 - 1.0 / nseg)
    cylinder(ax, xc, yc, 0.0, h, r, "#94a3b8", alpha=1.0)
    cylinder(ax, xc, yc, zb, zt, r * 1.05, PORT, alpha=1.0)
    ring(ax, xc, yc, 0.5 * (zb + zt), r * 1.15, r * 1.55, PORT, n=40)
    marker(ax, xc, yc + 0.45, h + 0.20, 1)
    marker(ax, xc + 0.45, yc, 0.5 * (zb + zt), 2)
    marker(ax, xc + 0.45, yc, 0.08, 3)
    marker(ax, L - 0.4, -0.5 * W + 0.15, 0.02, 4)
    arrow(ax, xc + 0.70, yc, 0.5 * (zb + zt), -0.30, 0, 0, color=SRC)
    panel(ax, L, W, h,
          "Via port  —  job JSON \"type\": \"via\"",
          f"1  via top welded to the copper land; the chain starts at the top layer.\n"
          f"2  the port is the first (top) via element, in series with the via; source/load across it.\n"
          f"3  via chain with nseg={nseg} (nseg+1 elements) down to the bottom PEC.\n"
          f"4  bottom PEC.  r={r:g} display units; vertical scale exaggerated.")
    save(fig, "via-port-3d.png")


# ---------------------------------------------------------------------------
def fig_frill():
    L, W, h, a, b = 5.0, 3.2, 1.2, 0.16, 0.55
    xc, yc = 2.5, 0.0
    hole = ((xc - 0.95, xc + 0.95), (yc - 0.95, yc + 0.95))
    fig = plt.figure(figsize=(8.8, 6.9))
    ax = fig.add_subplot(111, projection="3d")
    substrate(ax, L, W, h, ground_alpha=0.42, hole=hole)
    box(ax, xc - 0.9, xc + 0.9, yc - 0.65, yc + 0.65, h, h + 0.06, CU,
        alpha=1.0, edge=CU_EDGE, lw=0.6)
    disk(ax, xc, yc, h + 0.061, 0.40, CU, alpha=1.0)
    cylinder(ax, xc, yc, -0.55, h, a, "#94a3b8", alpha=1.0)
    cylinder(ax, xc, yc, -0.55, -0.03, b, "#cbd5e1", alpha=0.35)
    ring(ax, xc, yc, 0.012, a, b, PORT, n=72, alpha=0.92)
    for k in range(12):
        t = 2.0 * np.pi * k / 12
        rr = 0.5 * (a + b)
        px, py = xc + rr * np.cos(t), yc + rr * np.sin(t)
        arrow(ax, px, py, 0.16, 0.26 * -np.sin(t), 0.26 * np.cos(t), 0.0,
              color=SRC, lw=2.0)
    marker(ax, xc, yc + 0.55, h + 0.20, 1)
    marker(ax, xc + 0.72, yc, 0.10, 2)
    marker(ax, xc + 0.62, yc - 0.45, -0.35, 3)
    marker(ax, xc - 0.72, yc + 0.38, 0.12, 4)
    panel(ax, L, W, h,
          "Magnetic-frill via port  —  via_sparams (not a job JSON type)",
          "1  via inner conductor and top patch.\n"
          "2  annular aperture in the ground plane, $a<\\rho<b$; the ring is the aperture.\n"
          "3  coax outer conductor below the ground; the TEM mode feeds the annulus.\n"
          "4  magnetic current $M_\\phi=-V/(\\rho\\ln(b/a))$; it drives the via.  This is the accurate via source\n"
          "    used by the via S gates; the job \"via\" port is the lumped top-element source (previous figure).")
    save(fig, "frill-port-3d.png")


# ---------------------------------------------------------------------------
def fig_modal():
    L, W, h, w, cell = 8.0, 3.2, 0.9, 0.8, 0.6
    g0, g1 = 1.2, 1.2 + cell
    fig = plt.figure(figsize=(8.8, 6.8))
    ax = fig.add_subplot(111, projection="3d")
    substrate(ax, L, W, h)
    box(ax, 0, g0, -0.5 * w, 0.5 * w, h, h + 0.05, CU, alpha=1.0,
        edge=CU_EDGE, lw=0.6)
    box(ax, g1, L, -0.5 * w, 0.5 * w, h, h + 0.05, CU, alpha=1.0,
        edge=CU_EDGE, lw=0.6)
    box(ax, g0, g1, -0.5 * w, 0.5 * w, h + 0.001, h + 0.05, PORT,
        alpha=0.14)
    ax.plot([g0, g0], [-0.5 * w, 0.5 * w], [h + 0.06, h + 0.06],
            color=PORT, lw=2.2)
    ax.plot([g1, g1], [-0.5 * w, 0.5 * w], [h + 0.06, h + 0.06],
            color=PORT, lw=2.2)
    for y in np.linspace(-0.3 * w, 0.3 * w, 5):
        arrow(ax, g0 - 0.10, y, h + 0.14, cell + 0.20, 0, 0, color=SRC)
    for x, n in ((3.4, 2), (6.0, 3)):
        verts = [[(x, -0.5 * w, h + 0.06), (x, 0.5 * w, h + 0.06),
                  (x, 0.5 * w, h + 0.75), (x, -0.5 * w, h + 0.75)]]
        ax.add_collection3d(Poly3DCollection(
            verts, facecolor=PLANE, edgecolor=PLANE, linewidths=0.4, alpha=0.14))
        marker(ax, x, 0.5 * w + 0.12, h + 0.65, n)
    marker(ax, g0 + 0.30, -0.5 * w - 0.18, h + 0.28, 1)
    marker(ax, 4.6, 0.0, h + 0.30, 4)
    panel(ax, L, W, h,
          "Modal / full-width port  —  ports.ModalPort (measurement model)",
          "1  full-width gap source at the reference plane; every strip row is driven.\n"
          "2  reference plane A;  3  reference plane B.\n"
          "4  the wave is read from the current at A and B: $I(x)=A e^{-\\gamma x}+B e^{+\\gamma x}$;\n"
          "    S11 follows from A/B.  This is post-processing, not a physical connector.")
    save(fig, "modal-port-3d.png")


# ---------------------------------------------------------------------------
def fig_delta():
    L, W, h, w, cell = 7.0, 3.2, 0.9, 1.4, 0.5
    g0, g1 = 1.4, 1.9
    hole = 0.28
    fig = plt.figure(figsize=(8.8, 6.8))
    ax = fig.add_subplot(111, projection="3d")
    substrate(ax, L, W, h)
    box(ax, 0, g0, -0.5 * w, 0.5 * w, h, h + 0.05, CU, alpha=1.0,
        edge=CU_EDGE, lw=0.6)
    box(ax, g1, L, -0.5 * w, 0.5 * w, h, h + 0.05, CU, alpha=1.0,
        edge=CU_EDGE, lw=0.6)
    box(ax, g0, g1, -0.5 * w, -hole, h, h + 0.05, CU, alpha=1.0,
        edge=CU_EDGE, lw=0.5)
    box(ax, g0, g1, hole, 0.5 * w, h, h + 0.05, CU, alpha=1.0,
        edge=CU_EDGE, lw=0.5)
    box(ax, g0, g1, -hole, hole, h + 0.001, h + 0.05, PORT, alpha=0.12)
    ax.plot([g0, g0], [-hole, hole], [h + 0.06, h + 0.06], color=PORT,
            lw=2.2)
    ax.plot([g1, g1], [-hole, hole], [h + 0.06, h + 0.06], color=PORT,
            lw=2.2)
    arrow(ax, g0 - 0.15, 0.0, h + 0.14, 0.35, 0, 0, color=SRC)
    marker(ax, g0 + 0.25, 0.0, h + 0.25, 1)
    marker(ax, 3.9, 0.0, h + 0.22, 2)
    marker(ax, L - 0.3, -0.5 * W + 0.12, 0.02, 3)
    panel(ax, L, W, h,
          "Horizontal delta gap  —  ports.DeltaGapPort (legacy)",
          "1  a one-cell gap only; the source is a point feed across that cell.\n"
          "2  the wide strip is not terminated across its width: this cannot launch a line mode.\n"
          "3  bottom PEC.  Kept as a reference model; not a job JSON type.")
    save(fig, "delta-gap-port-3d.png")


def _via_gap_scene(name, title, legend, gap_kind):
    L, W, h, r, nseg = 5.0, 3.2, 1.2, 0.16, 2
    xc, yc = 2.5, 0.0
    fig = plt.figure(figsize=(8.8, 6.8))
    ax = fig.add_subplot(111, projection="3d")
    substrate(ax, L, W, h)
    box(ax, xc - 0.75, xc + 0.75, yc - 0.55, yc + 0.55, h, h + 0.06, CU,
        alpha=1.0, edge=CU_EDGE, lw=0.6)
    disk(ax, xc, yc, h + 0.061, 0.34, CU, alpha=1.0)
    cylinder(ax, xc, yc, 0.0, h, r, "#94a3b8", alpha=1.0)
    if gap_kind == "delta":
        ring(ax, xc, yc, 0.035, r * 1.1, r * 1.8, PORT, n=40)
        ax.plot([xc, xc], [yc, yc], [0.0, 0.035], color=PORT, lw=2.0)
        marker(ax, xc + 0.42, yc, 0.12, 3)
        arrow(ax, xc + 0.55, yc, 0.16, -0.20, 0, -0.08, color=SRC)
    else:
        hg = 0.38
        # the gap is a field volume, not a red conductor: a translucent sleeve
        cylinder(ax, xc, yc, 0.02, hg, r * 2.2, PORT, alpha=0.28)
        ring(ax, xc, yc, 0.025, r * 1.1, r * 2.2, PORT, n=48, alpha=0.7)
        ring(ax, xc, yc, hg, r * 1.1, r * 2.2, PORT, n=48, alpha=0.7)
        for z in np.linspace(0.08, hg - 0.02, 4):
            arrow(ax, xc + r * 2.2 + 0.08, yc, z, 0, 0, 0.12, color=SRC,
                  lw=1.8)
        marker(ax, xc + 0.62, yc, 0.5 * hg, 3)
    marker(ax, xc, yc + 0.45, h + 0.20, 1)
    marker(ax, xc + 0.45, yc, 0.78, 2)
    marker(ax, L - 0.4, -0.5 * W + 0.15, 0.02, 4)
    panel(ax, L, W, h, title, legend)
    save(fig, name)


def fig_via_delta():
    _via_gap_scene(
        "via-delta-gap-3d.png",
        "Via delta gap  —  via_sparams, gap_m = 0",
        "1  via top welded to the copper; the chain runs to the bottom PEC.\n"
        "2  via chain; 3  delta gap at the contact (gap_m = 0): a zero-length gap at the foot;\n"
        "    the port current is the reaction-consistent $b^T x$ per volt.\n"
        "4  bottom PEC.  The delta gap is the limit of the finite gap; its susceptance diverges under refinement.",
        "delta")


def fig_via_electric():
    _via_gap_scene(
        "via-electric-gap-3d.png",
        "Via electric gap  —  via_sparams, gap_m > 0",
        "1  via top welded to the copper; 2  via chain.\n"
        "3  the last $h_g$ next to the PEC is the finite electric gap ($h_g=gap_m$): $E=V/h_g$ over that length\n"
        "    (red sleeve = gap volume; the via is continuous; blue arrows = field).  It halves the delta-gap excess\n"
        "    but still does not converge.  4  bottom PEC.  The frill replaces this source with a coax aperture.",
        "electric")


def main() -> None:
    fig_line()
    fig_via()
    fig_via_delta()
    fig_via_electric()
    fig_frill()
    fig_modal()
    fig_delta()


if __name__ == "__main__":
    main()
