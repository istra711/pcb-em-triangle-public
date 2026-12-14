"""Every figure in the implementation report, generated from the measured numbers.

Run from the project root::

    $env:PYTHONPATH='src'
    python examples/report_figures.py          # English -> docs/figures/report/
    python examples/report_figures.py de       # German  -> docs/figures/report/de/

Outputs go to ``docs/figures/report/`` (or its ``de/`` subdirectory).  Nothing
here re-runs the solver except figure 9, which reads ``data/sweep.csv`` written
by ``examples/report_sweep.py`` (and falls back to a note if it is absent).

Design notes
------------
The figures are drawn for a 16 cm text column at 200 dpi, so line widths and
font sizes are set in points and not scaled afterwards.  Numbers on the plots are
the *measured* values from ``validation/acceptance.md`` and the ADRs; where a
curve is a model fit or a proposed plan it says so in the label.

Translation: every user-visible string goes through ``T(english, german)``.  The
English text is the original; the German text is a translation of it, written to
be read rather than to be decoded.  Identifiers, units and numbers are shared.
"""

from __future__ import annotations

import csv
import os
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np
from matplotlib.patches import (Annulus, Circle, FancyArrowPatch, FancyBboxPatch,
                                Rectangle)

HERE = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
LANG = (sys.argv[1] if len(sys.argv) > 1 else os.environ.get("REPORT_LANG", "en")).lower()
if LANG not in ("en", "de"):
    raise SystemExit(f"unknown language {LANG!r}; use 'en' or 'de'")

OUT = os.path.join(HERE, "docs", "figures", "report")
if LANG == "de":
    OUT = os.path.join(OUT, "de")
DATA = os.path.join(HERE, "docs", "figures", "report", "data")


def T(en: str, de: str) -> str:
    """Pick the string for the active language."""
    return de if LANG == "de" else en


BLUE = "#1f5fa8"
RED = "#b3261e"
GREEN = "#2e7d32"
ORANGE = "#c77700"
PURPLE = "#5b3f9e"
GREY = "#6b7280"
INK = "#1a1a1a"

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 9.5,
    "axes.titlesize": 10.5,
    "axes.titleweight": "bold",
    "axes.labelsize": 9.5,
    "axes.edgecolor": "#9aa0a6",
    "axes.linewidth": 0.9,
    "axes.grid": True,
    "grid.color": "#d9dde3",
    "grid.linewidth": 0.7,
    "legend.frameon": False,
    "legend.fontsize": 8.5,
    "axes.axisbelow": True,
    "xtick.color": "#3c4043",
    "ytick.color": "#3c4043",
    "figure.dpi": 200,
    "savefig.dpi": 200,
    "savefig.bbox": "tight",
    "savefig.pad_inches": 0.06,
})


def save(fig, name: str) -> None:
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, name)
    fig.savefig(path, facecolor="white")
    plt.close(fig)
    print("wrote", path)


def spiral(ax) -> None:
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)


# --------------------------------------------------------------------------
# 1. architecture
# --------------------------------------------------------------------------
def fig_pipeline() -> None:
    fig, ax = plt.subplots(figsize=(9.4, 4.9))
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 56)
    ax.axis("off")

    def box(x, y, w, h, title, sub, color):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.6,rounding_size=1.2",
                                    linewidth=1.2, edgecolor=color, facecolor=color + "14"))
        ax.text(x + w / 2, y + h - 3.2, title, ha="center", va="top",
                fontsize=9.2, fontweight="bold", color=color)
        ax.text(x + w / 2, y + h - 8.0, sub, ha="center", va="top",
                fontsize=7.4, color="#37474f", linespacing=1.35)

    def arrow(x0, y0, x1, y1, color=GREY):
        ax.add_patch(FancyArrowPatch((x0, y0), (x1, y1), arrowstyle="-|>",
                                     mutation_scale=11, linewidth=1.1, color=color,
                                     shrinkA=1, shrinkB=1))

    box(1.5, 34, 20, 15, "geometry.py",
        T("grid, rasteriser,\nthin-feature rejection,\nCellSet occupancy",
          "Gitter, Rasterung,\nDünnfilm-Abweisung,\nCellSet-Belegung"), BLUE)
    box(1.5, 14, 20, 15, "basis.py",
        T("rooftops, tents,\nterminal ramps,\ndivergence samples",
          "Dach- und Zeltfunktionen,\nAnschlussrampen,\nDivergenzabtastung"), BLUE)
    box(27, 34, 22, 15, "greens/",
        T("free space, PEC image,\nN-layer cascade,\nfour-image transfer",
          "Freiraum, PEC-Spiegel,\nN-Schicht-Kaskade,\nVier-Spiegel-Transfer"), PURPLE)
    box(27, 14, 22, 15, "assembly.py",
        T("mixed_assembly.py:\nGalerkin fill, polar\nquadrature, Zhh Zhv Zvv",
          "mixed_assembly.py:\nGalerkin-Füllung, Polar-\nQuadratur, Zhh Zhv Zvv"), PURPLE)
    box(54, 26, 18, 14, "via_assembly.py",
        T("weld T^H Z T,\nS = diag(cell,1),\nblock system",
          "Verschmelzung T^H Z T,\nS = diag(cell,1),\nBlocksystem"), GREEN)
    box(76, 26, 10.5, 14, "solver",
        T("dense solve\n(or FFT +\nBiCGStab)",
          "dichtes Lösen\n(oder FFT +\nBiCGStab)"), GREEN)
    box(54, 4, 32.5, 14, "ports / sparams",
        T("frill or gap excitation,\nreaction current, Y -> S,\nTouchstone I/O",
          "Frill- oder Spaltanregung,\nReaktionsstrom, Y -> S,\nTouchstone-I/O"), ORANGE)

    arrow(21.5, 41.5, 27, 41.5)
    arrow(21.5, 21.5, 27, 21.5)
    arrow(38, 34, 38, 29)
    arrow(49, 41.5, 54, 37)
    arrow(49, 21.5, 54, 28)
    arrow(72, 33, 76, 33)
    arrow(81.2, 26, 81.2, 18)
    arrow(63, 26, 63, 18)

    ax.text(50, 55.5,
            T("The model pipeline: one direction, gated at every joint",
              "Die Modellkette: eine Richtung, an jeder Nahtstelle geprüft"),
            ha="center", va="top", fontsize=11.5, fontweight="bold", color=INK)
    ax.text(50, 0.4,
            T("Gates: tests/test_*.py  (172 tests)   |   measurements: tools/check_*.py   |   "
              "proof record: validation/acceptance.md",
              "Prüfungen: tests/test_*.py  (172 Tests)   |   Messungen: tools/check_*.py   |   "
              "Nachweisakte: validation/acceptance.md"),
            ha="center", va="bottom", fontsize=7.6, color=GREY)
    save(fig, "fig01-pipeline.png")


# --------------------------------------------------------------------------
# 2. what is meshed
# --------------------------------------------------------------------------
def fig_geometry() -> None:
    fig = plt.figure(figsize=(9.6, 4.4))
    gs = fig.add_gridspec(1, 2, width_ratios=[2.35, 1.0], wspace=0.18)
    ax = fig.add_subplot(gs[0])
    L, t = 10.0, 2.2
    ax.set_xlim(-1.0, L + 1.1)
    ax.set_ylim(t + 1.35, -1.15)          # z points down, as in the code

    ax.add_patch(Rectangle((0, 0), L, t, facecolor="#eaf1fa", edgecolor="#b7c6d9",
                           linewidth=1.0, zorder=1))
    for k in range(11):
        ax.plot([k * L / 10, k * L / 10], [0, t], color="#c9d3e0", lw=0.6, zorder=2)
    for k in range(1, 9):
        ax.plot([0, L], [k * t / 9, k * t / 9], color="#c9d3e0", lw=0.6, zorder=2)

    ax.add_patch(Rectangle((0, -0.14), L, 0.14, facecolor="#8c4a2f", edgecolor="#5d2f1b",
                           lw=0.8, zorder=5))
    ax.plot([0, L], [t, t], color="#222", lw=2.4, zorder=5)

    for x in (0.5, 9.5):
        ax.add_patch(Rectangle((x - 0.05, 0), 0.10, t, facecolor="#b03a2e",
                               edgecolor="#6d1d16", lw=0.7, zorder=6))
        ax.add_patch(Rectangle((x - 0.26, t - 0.06), 0.52, 0.12, facecolor="white",
                               edgecolor="none", zorder=7))
        ax.plot([x - 0.26, x - 0.05], [t, t], color="#222", lw=2.4, zorder=8)
        ax.plot([x + 0.05, x + 0.26], [t, t], color="#222", lw=2.4, zorder=8)

    ax.annotate(T("strip  w = 0.4 mm  at  z = 0", "Streifen  w = 0.4 mm  bei  z = 0"),
                xy=(5.0, -0.14), xytext=(4.2, -0.95),
                ha="center", fontsize=8.4, color="#5d2f1b",
                arrowprops=dict(arrowstyle="-", color="#5d2f1b", lw=0.8))
    ax.annotate(T("PEC ground at  z = t", "PEC-Masse bei  z = t"),
                xy=(2.6, t), xytext=(3.0, t + 0.55),
                ha="left", fontsize=8.4, color="#222",
                arrowprops=dict(arrowstyle="-", color="#222", lw=0.8))
    ax.annotate(T("via: tube of radius a,\ncurrent I_z on its surface",
                  "Via: Rohr mit Radius a,\nStrom I_z auf der Wand"),
                xy=(9.5, 1.2),
                xytext=(8.9, 0.50), ha="right", fontsize=7.8, color="#6d1d16",
                arrowprops=dict(arrowstyle="-|>", color="#6d1d16", lw=0.8))
    ax.annotate("", xy=(L + 0.3, 0), xytext=(L + 0.3, t),
                arrowprops=dict(arrowstyle="<|-|>", color=GREY, lw=1.0))
    ax.text(L + 0.42, t / 2, "t = 0.8 mm", va="center", fontsize=8.4, color=GREY)
    ax.annotate("", xy=(8.0, t + 0.34), xytext=(9.0, t + 0.34),
                arrowprops=dict(arrowstyle="<|-|>", color=GREY, lw=1.0))
    ax.text(8.5, t + 0.55, T("cell 0.4 mm", "Zelle 0.4 mm"), ha="center", fontsize=7.6,
            color=GREY)
    ax.annotate(T("frill aperture\n= the port", "Frill-Apertur\n= der Tor"),
                xy=(0.72, t - 0.02), xytext=(0.15, t + 1.02),
                fontsize=7.6, color=ORANGE,
                arrowprops=dict(arrowstyle="-|>", color=ORANGE, lw=0.8))
    ax.set_xlabel(T("x  [mm]   (the strip is one cell wide in y)",
                    "x  [mm]   (der Streifen ist eine Zelle breit in y)"))
    ax.set_ylabel("z  [mm]")
    ax.set_yticks([0, t / 2, t]); ax.set_yticklabels(["0", "0.4", "0.8"])
    ax.set_xticks(range(0, 11, 2))
    ax.grid(False)
    spiral(ax)
    ax.set_title(T("(a) the slice the solver integrates",
                   "(a) die Scheibe, die der Löser integriert"), loc="left")

    # zoom on the aperture, cross-section
    az = fig.add_subplot(gs[1])
    az.set_xlim(-0.62, 0.62)
    az.set_ylim(0.62, -0.36)
    az.add_patch(Rectangle((-0.60, -0.31), 1.20, 0.29, facecolor="#eaf1fa",
                           edgecolor="#b7c6d9", lw=0.8, zorder=1))
    for x0 in (-0.60, 0.30):
        az.add_patch(Rectangle((x0, -0.02), 0.30, 0.08, facecolor="#cfd4da",
                               edgecolor="#666", lw=0.7, zorder=4))
    for x0 in (-0.30, 0.10):
        az.add_patch(Rectangle((x0, -0.02), 0.20, 0.08, facecolor=ORANGE, alpha=0.30,
                               edgecolor=ORANGE, lw=0.7, zorder=4))
    az.add_patch(Rectangle((-0.10, -0.31), 0.20, 0.63, facecolor="#b03a2e",
                           edgecolor="#6d1d16", lw=0.8, zorder=5))
    for x0 in (-0.34, 0.34):
        az.plot([x0, x0], [0.06, 0.55], color="#9aa0a6", lw=2.2, solid_capstyle="butt")
    for dx in (-0.20, 0.20):
        az.annotate("", xy=(dx, -0.24), xytext=(dx, -0.05),
                    arrowprops=dict(arrowstyle="-|>", color=ORANGE, lw=1.2))
    az.text(-0.56, -0.245, "$E_z$", fontsize=9, color=ORANGE)
    az.annotate("$a$", xy=(0.10, 0.10), xytext=(0.22, 0.14), fontsize=9,
                arrowprops=dict(arrowstyle="-|>", lw=0.7, color=INK))
    az.annotate("$b$", xy=(0.30, 0.03), xytext=(0.40, 0.18), fontsize=9,
                arrowprops=dict(arrowstyle="-|>", lw=0.7, color=INK))
    az.text(-0.58, 0.11, T("ground", "Masse"), fontsize=7.4, color="#444")
    az.text(-0.58, 0.50, T("coax", "Koax"), fontsize=7.4, color="#444")
    az.text(-0.56, 0.40, "$M_\\varphi$", fontsize=8.5, color=ORANGE)
    az.set_xticks([-0.4, 0, 0.4]); az.set_yticks([-0.3, 0, 0.3])
    az.set_xlabel(T("radial  [mm]", "radial  [mm]"))
    az.set_title(T("(b) the frill aperture", "(b) die Frill-Apertur"), loc="left")
    az.grid(False)
    spiral(az)

    save(fig, "fig02-geometry.png")


# --------------------------------------------------------------------------
# 3. basis functions
# --------------------------------------------------------------------------
def fig_basis() -> None:
    fig, axes = plt.subplots(1, 3, figsize=(9.6, 3.1))

    # (a) rooftop on the strip
    ax = axes[0]
    x = np.linspace(0, 3, 400)
    y = np.where(x <= 1, np.where(x >= 0, x, 0), np.where(x <= 2, 2 - x, 0))
    ax.fill_between(x, 0, y, color=BLUE + "33")
    ax.plot(x, y, color=BLUE, lw=1.8)
    for k in range(4):
        ax.axvline(k, color="#b0b7c3", lw=0.7, ls=":")
    ax.text(1.0, 1.05, r"$\Lambda_i(x)$", ha="center", color=BLUE, fontsize=10)
    ax.text(1.5, 0.12, T("support: two cells", "Träger: zwei Zellen"), ha="center",
            fontsize=7.8, color=GREY)
    ax.set_title(T("(a) rooftop on the strip", "(a) Dachfunktion auf dem Streifen"), loc="left")
    ax.set_xlabel(T("x / cell", "x / Zelle"))
    ax.set_ylabel(T("basis value", "Basisfunktion"))
    ax.set_ylim(0, 1.25); ax.set_xlim(-0.2, 3.2); ax.set_yticks([0, 1])
    spiral(ax)

    # (b) tent on the via
    ax = axes[1]
    z = np.linspace(0, 4, 400)
    for lo, hi, pk in ((0, 2, 1), (1, 3, 2), (2, 4, 3)):
        y = np.clip(np.minimum((z - lo) / (pk - lo), (hi - z) / (hi - pk)), 0, 1)
        ax.plot(z, y, lw=1.5, color=RED, alpha=0.85)
    ax.axhline(0, color="#b0b7c3", lw=0.8)
    ax.text(2.0, 1.12,
            T("zero at both ends; the peak sits on a node",
              "an den Enden null, Spitze auf einem Knoten"),
            ha="center", fontsize=7.2, color=GREY)
    ax.set_title(T("(b) tent $Z_{k}$ on the via", "(b) Zeltfunktion $Z_{k}$ auf dem Via"),
                 loc="left")
    ax.set_xlabel(T("z / segment", "z / Segment"))
    ax.set_ylabel(T("basis value", "Basisfunktion"))
    ax.set_xlim(-0.1, 4.1); ax.set_ylim(-0.05, 1.25); ax.set_yticks([0, 1])
    spiral(ax)

    # (c) terminal ramp and weld, as an L corner
    ax = axes[2]
    ax.set_xlim(-2.6, 1.5)
    ax.set_ylim(2.5, -1.25)
    ax.plot([-2.4, 0.0], [0, 0], color="#8c4a2f", lw=3.0, solid_capstyle="butt")
    ax.plot([0.0, 0.0], [0.0, 2.3], color="#b03a2e", lw=3.0, solid_capstyle="butt")
    ax.fill([-2.0, 0.0, 0.0], [0.0, -0.95, 0.0], color=GREEN + "33", lw=0)
    ax.plot([-2.0, 0.0], [0.0, -0.95], color=GREEN, lw=1.7)
    ax.fill([0.0, 0.95, 0.0], [0.0, 0.0, 2.0], color=ORANGE + "33", lw=0)
    ax.plot([0.95, 0.0], [0.0, 2.0], color=ORANGE, lw=1.7)
    ax.scatter([0.0], [0.0], s=50, color=INK, zorder=6)
    ax.annotate(T("one unknown\n(the weld)", "eine Unbekannte\n(die Verschmelzung)"),
                xy=(0.0, 0.0), xytext=(0.12, -0.70),
                fontsize=7.2, color=INK,
                arrowprops=dict(arrowstyle="-|>", color=INK, lw=0.7))
    ax.text(-1.95, -0.75, T("strip ramp", "Streifenrampe"), fontsize=7.8, color=GREEN)
    ax.text(0.30, 1.30, T("via ramp", "Via-Rampe"), fontsize=7.8, color=ORANGE)
    ax.set_title(T("(c) terminal ramp and weld", "(c) Anschlussrampe und Verschmelzung"),
                 loc="left")
    ax.set_xlabel(T("along the metal", "entlang des Metalls"))
    ax.set_ylabel(T("z / segment", "z / Segment"))
    ax.set_xticks([]); ax.set_yticks([])
    ax.grid(False)
    spiral(ax)

    fig.suptitle(T("Basis functions: the three pieces the junction needed",
                   "Basisfunktionen: die drei Teile, die die Nahtstelle brauchte"),
                 x=0.01, ha="left", fontsize=11.5, fontweight="bold")
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    save(fig, "fig03-basis.png")


# --------------------------------------------------------------------------
# 4. Z0 convergence
# --------------------------------------------------------------------------
def fig_z0() -> None:
    fig, ax = plt.subplots(figsize=(6.4, 3.8))
    cells = np.array([2, 4, 6, 8])
    z0 = np.array([98.61, 98.61, 97.16, 96.54])
    ax.axhspan(95.4 * 0.98, 95.4 * 1.02, color=GREEN, alpha=0.10, lw=0)
    ax.axhline(95.4, color=GREEN, lw=1.3, ls="--")
    ax.plot(cells, z0, "o-", color=BLUE, lw=1.8, ms=7, mfc="white", mew=1.8)
    for c, z in zip(cells, z0):
        ax.annotate(f"{z:.1f}", (c, z), textcoords="offset points", xytext=(0, 10),
                    ha="center", fontsize=8.4, color=BLUE, fontweight="bold")
    ax.text(8.05, 95.4, "  Hammerstad 95.4 Ω", va="center", fontsize=8.2, color=GREEN)
    ax.text(4.3, 95.75, T("±2 % criterion", "±2-%-Kriterium"), fontsize=7.8, color=GREEN)
    ax.annotate(T("transverse rows\nbecome free", "Querreihen\nwerden frei"),
                xy=(6.0, 97.16), xytext=(4.35, 97.95), fontsize=7.2, color=GREY,
                arrowprops=dict(arrowstyle="-|>", color=GREY, lw=0.7))
    ax.set_xscale("log", base=2)
    ax.set_xticks([2, 4, 6, 8]); ax.set_xticklabels(["2", "4", "6", "8"])
    ax.set_xlabel(T("cells per substrate height", "Zellen pro Substrathöhe"))
    ax.set_ylabel(r"$Z_0 = \sqrt{L'/C'}$  [Ω]")
    ax.set_ylim(93.5, 100.5)
    ax.set_title(T("Line impedance refines into the gate: 3.4 % → 1.2 %",
                   "Der Wellenwiderstand konvergiert ins Kriterium: 3.4 % → 1.2 %"),
                 loc="left")
    spiral(ax)
    save(fig, "fig04-z0.png")


# --------------------------------------------------------------------------
# 5. line parameters and the end-effect trap
# --------------------------------------------------------------------------
def fig_line_params() -> None:
    fig, axes = plt.subplots(1, 2, figsize=(9.4, 3.6))

    ax = axes[0]
    length = np.array([2, 4, 8, 16])
    ratio = np.array([0.828, 0.921, 0.976, 1.007])
    ax.axhline(1.0, color=GREEN, lw=1.2, ls="--")
    ax.plot(length, ratio, "o-", color=BLUE, lw=1.8, ms=6.5, mfc="white", mew=1.7)
    for l, r in zip(length, ratio):
        ax.annotate(f"{r:.3f}", (l, r), textcoords="offset points", xytext=(0, 9),
                    ha="center", fontsize=8.2, color=BLUE)
    ax.set_xscale("log", base=2)
    ax.set_xticks([2, 4, 8, 16]); ax.set_xticklabels(["2", "4", "8", "16"])
    ax.set_xlabel(T("strip length [mm]", "Streifenlänge [mm]"))
    ax.set_ylabel(T(r"total $L$ / length  ÷  Hammerstad $L'$",
                    r"Gesamt-$L$ / Länge  ÷  Hammerstad $L'$"))
    ax.set_ylim(0.78, 1.05)
    ax.set_title(T("(a) a short strip is not a line", "(a) ein kurzer Streifen ist keine Leitung"),
                 loc="left")
    ax.text(2.15, 0.80,
            T("the deficit is the missing far-end\nmutual inductance — it decays with length",
              "das Defizit ist die fehlende Gegeninduktivität\nam fernen Ende — sie klingt mit der Länge ab"),
            fontsize=7.4, color=GREY)
    spiral(ax)

    ax = axes[1]
    wh = np.array([0.25, 0.5, 1.0, 2.0])
    slope = np.array([1.011, 1.014, 1.015, 1.008])
    ax.axhspan(1.0, 1.02, color=GREEN, alpha=0.10, lw=0)
    ax.axhline(1.0, color=GREEN, lw=1.2, ls="--")
    ax.plot(wh, slope, "s-", color=ORANGE, lw=1.8, ms=6.5, mfc="white", mew=1.7)
    for w, s in zip(wh, slope):
        ax.annotate(f"{s:.3f}", (w, s), textcoords="offset points", xytext=(0, 9),
                    ha="center", fontsize=8.2, color=ORANGE)
    ax.set_xscale("log", base=2)
    ax.set_xticks(wh); ax.set_xticklabels(["0.25", "0.5", "1", "2"])
    ax.set_xlabel("w / h")
    ax.set_ylabel(T(r"interior $L'$ ÷ Hammerstad", r"inneres $L'$ ÷ Hammerstad"))
    ax.set_ylim(0.99, 1.03)
    ax.set_title(T("(b) the interior slope is flat and 1–1.5 % high",
                   "(b) die innere Steigung ist flach und 1–1.5 % zu hoch"), loc="left")
    ax.text(0.27, 1.0225,
            T("high side is correct: a uniform-across-width current\nis a variational upper bound",
              "zu hoch ist richtig: ein über die Breite gleichförmiger\nStrom ist eine Variationsschranke nach oben"),
            fontsize=7.4, color=GREY)
    spiral(ax)

    fig.tight_layout()
    save(fig, "fig05-lineparams.png")


# --------------------------------------------------------------------------
# 6. via inductance and the junction failure
# --------------------------------------------------------------------------
def fig_via() -> None:
    fig, axes = plt.subplots(1, 2, figsize=(9.4, 3.6))

    ax = axes[0]
    labels = [T("static image\nkernel", "statischer\nSpiegelkern"),
              T("layered\nSommerfeld", "geschichtetes\nSommerfeld")]
    vals = [1.43, 1.045]
    colors = [RED, GREEN]
    bars = ax.bar(labels, vals, color=colors, width=0.45, alpha=0.85)
    ax.axhline(1.0, color=INK, lw=1.1, ls="--")
    ax.axhspan(0.75, 1.25, color=GREEN, alpha=0.08, lw=0)
    ax.text(1.42, 1.0, T("analytic\n$j\\omega L$", "analytisch\n$j\\omega L$"),
            fontsize=7.6, color=INK, va="center")
    for b, v in zip(bars, vals):
        ax.text(b.get_x() + b.get_width() / 2, v + 0.03, f"{v:.2f}×", ha="center",
                fontsize=9.5, fontweight="bold")
    ax.set_ylim(0, 1.65)
    ax.set_xlim(-0.6, 1.95)
    ax.set_ylabel(T("measured ÷ analytic", "gemessen ÷ analytisch"))
    ax.set_title(T("(a) same post, two kernels, 37 % apart",
                   "(a) gleicher Pfosten, zwei Kerne: 37 %"), loc="left")
    spiral(ax)

    ax = axes[1]
    cell = np.array([0.4, 0.2, 0.1, 0.05])
    before = np.array([425, 466, 526, 577])
    ax.semilogy(cell, before, "o-", color=RED, lw=1.7, ms=6,
                label=T("weld without terminal ramp", "Verschmelzung ohne Anschlussrampe"))
    ax.axhline(17.2, color=GREEN, lw=1.6, ls="--",
               label=T("with the ramp: +j17.2 Ω", "mit Rampe: +j17.2 Ω"))
    ax.annotate(T("diverges as the cell shrinks", "divergiert mit kleinerer Zelle"),
                xy=(0.07, 545), xytext=(0.34, 24),
                fontsize=7.6, color=RED,
                arrowprops=dict(arrowstyle="-|>", color=RED, lw=0.8))
    ax.set_xlabel(T("cell size [mm]", "Zellgröße [mm]"))
    ax.set_ylabel(T("|Im Z| of the 1-cell loop  [Ω]", "|Im Z| der 1-Zellen-Schleife  [Ω]"))
    ax.set_title(T("(b) the junction, before and after", "(b) die Nahtstelle, vorher und nachher"),
                 loc="left")
    ax.set_xlim(0.45, 0.03)
    ax.set_xticks([0.4, 0.2, 0.1, 0.05])
    ax.set_xticklabels(["0.4", "0.2", "0.1", "0.05"])
    ax.set_yticks([20, 50, 100, 200, 400, 600])
    ax.yaxis.set_major_formatter(mticker.ScalarFormatter())
    ax.yaxis.set_minor_formatter(mticker.NullFormatter())
    ax.legend(loc="center right")
    spiral(ax)

    fig.tight_layout()
    save(fig, "fig06-via.png")


# --------------------------------------------------------------------------
# 7. the port: three models
# --------------------------------------------------------------------------
def fig_port() -> None:
    fig, axes = plt.subplots(1, 2, figsize=(9.6, 3.9))

    # C_eff = Im(1/Zin - 1/Z0) / omega, from the measured Zin at 1 GHz
    # (documented in validation/acceptance.md and ADR 0007; n_z = 41 since
    # 2026-10-30 -- tools/check_port_models.py regenerates this table)
    f0 = 1.0e9
    z0 = 95.4
    frill_zin = np.array([99.96 + 17.86j, 99.98 + 18.26j, 100.06 + 22.01j])
    frill_c = (1.0 / frill_zin - 1.0 / z0).imag / (2 * np.pi * f0) * 1e12

    ax = axes[0]
    delta = ([6, 8, 12, 16], [0.519, 0.666, 1.294, 2.940])
    gap = ([8, 16, 32], [0.262, 0.262, 0.312])
    ax.plot(*delta, "o-", color=RED, lw=1.6, ms=5.5,
            label=T("delta gap", "Delta-Spalt"))
    ax.plot(*gap, "s-", color=ORANGE, lw=1.6, ms=5.5,
            label=T("electric gap 0.2 mm", "elektrischer Spalt 0.2 mm"))
    ax.plot([8, 16, 32], frill_c, "^-", color=GREEN, lw=1.6, ms=6,
            label=T("magnetic frill (aperture)", "magnetischer Frill (Apertur)"))
    ax.axhline(0, color=INK, lw=0.9, ls=":")
    ax.text(5.9, 2.45, T("delta gap: ×5.7", "Delta-Spalt: ×5.7"),
            fontsize=7.6, color=RED)
    ax.annotate(T(f"{frill_c[0]:.2f} → {frill_c[-1]:.2f} pF:\n22 % drift",
                  f"{frill_c[0]:.2f} → {frill_c[-1]:.2f} pF:\n22 % Drift"),
                xy=(32, frill_c[-1]), xytext=(15.5, -0.58),
                fontsize=7.6, color=GREEN,
                arrowprops=dict(arrowstyle="-|>", color=GREEN, lw=0.7))
    ax.set_xlabel(T("nseg  (via segments)", "nseg  (Via-Segmente)"))
    ax.set_ylabel(r"$C_{eff}$ from $Z_{in}$  [pF]")
    ax.set_title(T("(a) the port's shunt capacitance vs refinement",
                   "(a) Querkapazität des Tors über der Verfeinerung"), loc="left")
    ax.legend(loc="upper right")
    ax.set_ylim(-0.75, 3.2)
    spiral(ax)

    ax = axes[1]
    gn = ([8, 16, 32], [0.0781, 0.0782, 0.0927])
    fn = ([8, 16, 32], [0.0939, 0.0959, 0.1144])
    ax.plot(*gn, "s-", color=ORANGE, lw=1.6, ms=5.5,
            label=T("electric gap", "elektrischer Spalt"))
    ax.plot(*fn, "^-", color=GREEN, lw=1.6, ms=6,
            label=T("magnetic frill", "magnetischer Frill"))
    ax.axhline(0.019, color=BLUE, lw=1.2, ls="--")
    ax.text(8.4, 0.024,
            T("via inductance alone predicts 0.019",
              "nur die Via-Induktivität sagt 0.019 voraus"),
            fontsize=7.6, color=BLUE)
    ax.set_xlabel("nseg")
    ax.set_ylabel(r"$|S_{11}|$ at 1 GHz")
    ax.set_title(T("(b) reflection: all three feeds drift",
                   "(b) Reflexion: alle drei Einspeisungen driften"), loc="left")
    ax.legend(loc="center right")
    ax.set_ylim(0, 0.20)
    spiral(ax)

    fig.tight_layout()
    save(fig, "fig07-port.png")


# --------------------------------------------------------------------------
# 8. the frill field
# --------------------------------------------------------------------------
def fig_frill() -> None:
    fig = plt.figure(figsize=(9.6, 3.7))
    gs = fig.add_gridspec(1, 3, width_ratios=[1.0, 1.35, 1.0], wspace=0.38)

    # (a) aperture schematic, top view
    ax = fig.add_subplot(gs[0])
    ax.set_aspect("equal")
    a, b = 0.10, 0.30
    ax.add_patch(Circle((0, 0), 0.58, facecolor="#cfd4da", edgecolor="#666", lw=0.8))
    ax.add_patch(Circle((0, 0), b, facecolor="white", edgecolor="#666", lw=0.8))
    ax.add_patch(Annulus((0, 0), b, b - a, facecolor=ORANGE, alpha=0.30, edgecolor=ORANGE))
    ax.add_patch(Circle((0, 0), a, facecolor="#b03a2e", edgecolor="#6d1d16"))
    for ang in np.linspace(0, 2 * np.pi, 12, endpoint=False):
        r = 0.5 * (a + b)
        ax.annotate("", xy=(r * np.cos(ang + 0.35), r * np.sin(ang + 0.35)),
                    xytext=(r * np.cos(ang), r * np.sin(ang)),
                    arrowprops=dict(arrowstyle="-|>", color=ORANGE, lw=0.8))
    ax.annotate("$a$", xy=(0.07, 0.07), xytext=(-0.30, 0.16), fontsize=9,
                arrowprops=dict(arrowstyle="-|>", lw=0.7, color=INK))
    ax.annotate("$b$", xy=(0.22, -0.20), xytext=(0.30, -0.42), fontsize=9,
                arrowprops=dict(arrowstyle="-|>", lw=0.7, color=INK))
    ax.text(-0.56, -0.52, T("ground", "Masse"), fontsize=7.4, color="#444")
    ax.text(-0.56, 0.50, "$M_\\varphi$", fontsize=9.5, color=ORANGE)
    ax.text(0.0, -0.68, T("$E_z$ out of the page", "$E_z$ aus der Seite heraus"),
            fontsize=7.2, ha="center", color=GREY)
    ax.set_xlim(-0.62, 0.62); ax.set_ylim(-0.72, 0.62)
    ax.axis("off")
    ax.set_title(T("(a) the aperture, from above", "(a) die Apertur von oben"), loc="left")

    # (b) E_z along the via
    ax = fig.add_subplot(gs[1])
    d = np.linspace(0.002, 0.8, 400)      # distance above the aperture, mm
    for bb, c in ((0.2, BLUE), (0.3, GREEN), (0.5, ORANGE), (1.0, RED)):
        ra = np.hypot(0.1, d) * 1e-3
        rb = np.hypot(bb, d) * 1e-3
        ez = (1 / ra - 1 / rb) / (2 * np.log(bb / 0.1))
        ax.plot(d, ez, lw=1.6, color=c, label=f"b = {bb} mm")
    ax.set_yscale("log")
    ax.set_xlabel(T("distance above the aperture  [mm]", "Abstand über der Apertur  [mm]"))
    ax.set_ylabel(T("$|E_z|$ per volt  [1/m]", "$|E_z|$ pro Volt  [1/m]"))
    ax.set_title(T("(b) the field along the via", "(b) das Feld entlang des Via"), loc="left")
    ax.set_ylim(bottom=8)
    ax.legend(loc="lower left", ncol=2)
    spiral(ax)

    # (c) antipad sweep
    ax = fig.add_subplot(gs[2])
    bb = [0.2, 0.3, 0.5, 1.0]
    s11 = [0.0885, 0.0939, 0.1030, 0.1228]
    ax.plot(range(len(bb)), s11, "o-", color=GREEN, lw=1.7, ms=6, mfc="white", mew=1.7)
    for x, y in zip(range(len(bb)), s11):
        ax.annotate(f"{y:.3f}", (x, y), textcoords="offset points", xytext=(0, 9),
                    ha="center", fontsize=7.8, color=GREEN)
    ax.set_xticks(range(len(bb))); ax.set_xticklabels(["0.2", "0.3", "0.5", "1.0"])
    ax.set_xlabel(T("antipad radius b  [mm]", "Antipad-Radius b  [mm]"))
    ax.set_ylabel(r"$|S_{11}|$ at 1 GHz")
    ax.set_title(T("(c) antipad dependence", "(c) Abhängigkeit vom Antipad"), loc="left")
    ax.set_ylim(0.085, 0.14)
    ax.set_xlim(-0.4, 3.4)
    spiral(ax)

    save(fig, "fig08-frill.png")


# --------------------------------------------------------------------------
# 9. S-parameters
# --------------------------------------------------------------------------
def _read_sweep():
    path = os.path.join(DATA, "sweep.csv")
    if not os.path.exists(path):
        return None
    rows = []
    with open(path, encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            rows.append({k: (v if k in ("model",) else float(v)) for k, v in r.items()})
    return rows


def fig_sparams() -> None:
    rows = _read_sweep()
    fig, axes = plt.subplots(1, 2, figsize=(9.6, 3.7))
    if rows is None:
        for ax in axes:
            ax.text(0.5, 0.5, T("run examples/report_sweep.py first",
                                "zuerst examples/report_sweep.py ausführen"),
                    ha="center", transform=ax.transAxes)
        save(fig, "fig09-sparams.png")
        return

    ax = axes[0]
    for (model, ncell), color, marker, lab in (
            (("frill", 10), GREEN, "o", T("frill, 4 mm", "Frill, 4 mm")),
            (("frill", 25), BLUE, "s", T("frill, 10 mm", "Frill, 10 mm")),
            (("gap", 10), ORANGE, "^", T("gap, 4 mm", "Spalt, 4 mm"))):
        sel = [r for r in rows if r["model"] == model and r["ncell"] == ncell]
        f = [r["f_ghz"] for r in sel]
        m = [abs(complex(r["re_s21"], r["im_s21"])) for r in sel]
        ax.plot(f, m, marker + "-", color=color, lw=1.5, ms=5, label=lab)
    ax.set_xlabel(T("frequency [GHz]", "Frequenz [GHz]"))
    ax.set_ylabel(r"$|S_{21}|$")
    ax.set_ylim(0.78, 1.02)
    ax.set_title(T("(a) transmission", "(a) Transmission"), loc="left")
    ax.legend(loc="lower left")
    spiral(ax)

    ax = axes[1]
    for (model, ncell), color, marker in (
            (("frill", 10), GREEN, "o"), (("frill", 25), BLUE, "s"),
            (("gap", 10), ORANGE, "^")):
        sel = [r for r in rows if r["model"] == model and r["ncell"] == ncell]
        f = [r["f_ghz"] for r in sel]
        m = [abs(complex(r["re_s11"], r["im_s11"])) for r in sel]
        name = {"frill": T("frill", "Frill"), "gap": T("gap", "Spalt")}[model]
        ax.plot(f, m, marker + "-", color=color, lw=1.5, ms=5,
                label=f"{name}, {ncell * 0.4:.1f} mm")
    ax.set_xlabel(T("frequency [GHz]", "Frequenz [GHz]"))
    ax.set_ylabel(r"$|S_{11}|$")
    ax.set_title(T("(b) reflection: capacitive gap vs inductive frill",
                   "(b) Reflexion: kapazitiver Spalt gegen induktiven Frill"), loc="left")
    ax.legend(loc="upper left")
    spiral(ax)

    fig.tight_layout()
    save(fig, "fig09-sparams.png")


# --------------------------------------------------------------------------
# 10. error budget
# --------------------------------------------------------------------------
def fig_error_budget() -> None:
    fig, axes = plt.subplots(1, 2, figsize=(9.6, 3.6))

    ax = axes[0]
    names = [r"$\varepsilon_{eff}$", "$C'$",
             T("via $L$ (layered)", "Via-$L$ (geschichtet)"), "$L'$", "$Z_0$"]
    vals = [3.6, 2.9, 4.5, 1.4, 1.2]
    labels = ["3.6 %", "2.9 %", "4.5 %", "1.4 %", "1.2 %"]
    colors = [ORANGE, ORANGE, ORANGE, GREEN, GREEN]
    y = np.arange(len(names))[::-1]
    ax.barh(y, vals, color=colors, alpha=0.85, height=0.55)
    for yy, v, lab in zip(y, vals, labels):
        ax.text(v + 0.12, yy, lab, va="center", fontsize=8.5, fontweight="bold")
    ax.set_yticks(y); ax.set_yticklabels(names)
    ax.set_xlim(0, 6.2)
    ax.set_xlabel(T("deviation from the reference  [%]", "Abweichung von der Referenz  [%]"))
    ax.set_title(T("(a) quasi-static quantities", "(a) quasistatische Größen"), loc="left")
    ax.axvline(2.0, color=GREY, lw=1.0, ls=":")
    ax.text(2.08, 4.42, T("2 % gate", "2-%-Gate"), fontsize=7.4, color=GREY)
    ax.set_ylim(-0.55, 4.75)
    spiral(ax)

    ax = axes[1]
    ax.axis("off")
    ax.set_xlim(0, 10); ax.set_ylim(0, 10)
    ax.text(0.0, 9.4, T("(b) the port, which is not a percentage",
                        "(b) das Tor, das kein Prozentwert ist"), fontsize=10.5,
            fontweight="bold")
    rows = [
        (r"$|S_{11}|$" + T(" measured", " gemessen"), "0.094", GREEN),
        (r"$|S_{11}|$" + T(" from the via alone", " nur aus dem Via"), "0.019", BLUE),
        (T("ratio", "Verhältnis"), "4.9×", RED),
        (r"$\mathrm{Im}\,Z_{in}$" + T(" measured", " gemessen"), "17.9 Ω", GREEN),
        (T("expected, $2\\omega L_{via}$", "erwartet, $2\\omega L_{via}$"), "3.6 Ω", BLUE),
        (T("excess, in inductance", "Überschuss, als Induktivität"), "2.3 nH", RED),
        (T("converged in nseg (8→32)", "konvergiert in nseg (8→32)"), "+4 %", GREEN),
        (T("still open", "noch offen"), T("yes — by 4.9×", "ja — um 4.9×"), ORANGE),
    ]
    for i, (a, b, c) in enumerate(rows):
        yy = 8.2 - i * 0.95
        ax.text(0.0, yy, a, fontsize=8.6, color=INK)
        ax.text(6.2, yy, b, fontsize=8.9, color=c, fontweight="bold")
    save(fig, "fig10-error-budget.png")


# --------------------------------------------------------------------------
# 11. roadmap
# --------------------------------------------------------------------------
def fig_roadmap() -> None:
    fig, ax = plt.subplots(figsize=(9.4, 4.2))
    tasks = [
        (T("1  References", "1  Referenzen"),
         T("probe reactance, 2-D cross-section, Richardson",
           "Tastkopf-Reaktanz, 2-D-Querschnitt, Richardson"), 0, 2, GREEN,
         T("halves the port gap", "halbiert die Torlücke")),
        (T("2  Port model", "2  Tormodell"),
         T("layered frill field, antipad in the ground",
           "geschichtetes Frill-Feld, Antipad in der Masse"), 1, 3, ORANGE,
         T("S-parameters become quotable", "S-Parameter werden zitierbar")),
        (T("3  FFT mixed block", "3  FFT-Mischblock"),
         T("vertical and cross blocks in the fast path",
           "vertikale und Kreuz-Blöcke im schnellen Pfad"), 2, 5, BLUE,
         T("20 cells/height becomes affordable", "20 Zellen/Höhe werden bezahlbar")),
        (T("4  Kernel resolution", "4  Kernauflösung"),
         T("n_z, rho-table, static-vs-layered via",
           "n_z, Rho-Tabelle, statisch gegen geschichtet"), 2, 2, PURPLE,
         T("the 1.43x question closes", "die 1.43x-Frage schließt")),
        (T("5  Physics", "5  Physik"),
         T("copper thickness, loss, via pad", "Kupferdicke, Verlust, Via-Pad"), 6, 3, GREY,
         T("a real board, not an ideal one", "eine echte Platine, keine ideale")),
        (T("6  External validation", "6  Externe Validierung"),
         T("probe-fed transition, 4-layer coupon",
           "tastkopfgespeister Übergang, 4-Lagen-Coupon"), 8, 3, RED,
         T("a number someone else measured", "eine Zahl, die jemand anderes gemessen hat")),
    ]
    for i, (name, sub, start, dur, color, payoff) in enumerate(tasks):
        y = len(tasks) - i - 1
        ax.barh(y, dur, left=start, height=0.46, color=color, alpha=0.85,
                edgecolor=color)
        ax.text(-0.15, y + 0.13, name, ha="right", va="center", fontsize=8.6,
                fontweight="bold", color=color)
        ax.text(-0.15, y - 0.19, sub, ha="right", va="center", fontsize=7.0, color=GREY)
        ax.text(start + dur + 0.15, y, payoff, va="center", fontsize=7.2, color="#37474f")

    # The acceptance-gate status at the report's baseline commit.  The gate
    # banner is deliberately separate from the weeks axis: the bars are the
    # proposed sequence, the banner is what has actually been taken.
    gate_taken = T("TAKEN", "BESTANDEN")
    gate_part = T("PARTIAL", "TEILWEISE")
    for k, ok in enumerate([True, True, True, True, False, False, False, False]):
        x0 = k * 1.5
        color = GREEN if ok else ORANGE
        ax.add_patch(Rectangle((x0, 5.55), 1.46, 0.32, color=color, alpha=0.92,
                               lw=0, zorder=3))
        ax.text(x0 + 0.73, 5.71, f"{k} {gate_taken if ok else gate_part}",
                ha="center", va="center", fontsize=6.2, color="white",
                fontweight="bold", zorder=4)
    ax.text(-0.15, 5.71, T("acceptance gates, 2026-11-07:",
                           "Abnahme-Gates, 2026-11-07:"),
            ha="right", va="center", fontsize=7.0, color=GREY)

    # Status of the six plan steps: no step is claimed finished; the partial
    # ones (1, 2, 4, 5, 6) and the open one (3) are marked on the bars.
    for i, mark in enumerate(["~", "~", "\u2013", "~", "~", "~"]):
        y = len(tasks) - i - 1
        start = tasks[i][2]
        dur = tasks[i][3]
        ax.text(start + dur - 0.12, y, mark, ha="right", va="center",
                color="white", fontsize=9.0, fontweight="bold", zorder=5)
    ax.text(12.55, -0.62, T("~ partly taken, \u2013 open",
                            "~ teilweise, \u2013 offen"),
            ha="right", va="center", fontsize=6.8, color=GREY)
    ax.set_yticks([])
    ax.set_xlim(-6.0, 12.6)
    ax.set_ylim(-0.7, 6.15)
    ax.set_xlabel(T("weeks (proposed; each step ends in a gate that can fail)",
                    "Wochen (geplant; jeder Schritt endet in einem Gate, das scheitern kann)"))
    ax.set_xticks(range(0, 13, 2))
    ax.grid(axis="x", color="#e3e7ec")
    ax.axvline(0, color="#c7ccd3", lw=0.8)
    ax.set_title(T("Accuracy roadmap: references first, then the enablers",
                   "Fahrplan zur Genauigkeit: erst Referenzen, dann die Befähiger"), loc="left")
    for x in (2, 4, 6, 8, 10):
        ax.axvline(x, color="#eef1f4", lw=0.8, zorder=0)
    spiral(ax)
    save(fig, "fig11-roadmap.png")


def fig_hairpin() -> None:
    """Hairpin first step: the open-ended coupled pair and its gate margins."""
    fig, (ax1, ax2) = plt.subplots(
        1, 2, figsize=(9.4, 3.7), gridspec_kw={"width_ratios": [2.15, 1.0]})
    L, w, gap = 15.0, 0.5, 0.5
    y1, y2 = 0.55, 0.55 + w + gap
    copper = "#b87333"
    for y in (y1, y2):
        ax1.add_patch(Rectangle((0, y), L, w, color=copper, ec="#7a4a1e",
                                lw=0.6, zorder=3))
    for k, y in enumerate((y1, y2)):
        yc = y + 0.5 * w
        ax1.annotate("", xy=(0, yc), xytext=(-1.7, yc),
                     arrowprops=dict(arrowstyle="->", color=BLUE, lw=1.3))
        ax1.text(-1.8, yc, f"P{k+1}\n50 $\\Omega$", ha="right", va="center",
                 fontsize=7.2, color=BLUE)
        ax1.plot([L, L + 0.7], [yc, yc], color=GREY, lw=0.9, ls=":", zorder=2)
        ax1.text(L + 0.85, yc, T("open", "offen"), ha="left", va="center",
                 fontsize=7.2, color=RED)
    ax1.annotate("", xy=(0.55 * L, y1), xytext=(0.55 * L, y2 + w),
                 arrowprops=dict(arrowstyle="<->", color=GREY, lw=0.8))
    ax1.text(0.55 * L + 0.18, 0.5 * (y1 + y2 + w),
             f"$s$ = {gap:g} mm\n$w$ = {w:g} mm", fontsize=7.0, color=GREY,
             va="center")
    ax1.annotate("", xy=(0, y1 - 0.55), xytext=(L, y1 - 0.55),
                 arrowprops=dict(arrowstyle="<->", color=GREY, lw=0.8))
    ax1.text(0.5 * L, y1 - 0.85, f"$L$ = {L:g} mm", ha="center", va="top",
             fontsize=7.0, color=GREY)
    ax1.text(0, y2 + w + 0.85,
             T("0.254 mm RO4350B, $\\varepsilon_r$ 3.66; top open, ground below",
               "0,254 mm RO4350B, $\\varepsilon_r$ 3,66; oben offen, Masse unten"),
             fontsize=6.8, color=INK)
    ax1.text(0, y2 + w + 0.38,
             T("schematic top view (not to scale)", "schematische Draufsicht (nicht maßstäblich)"),
             fontsize=7.0, color=GREY, style="italic")
    ax1.set_xlim(-3.0, L + 3.0)
    ax1.set_ylim(-0.65, y2 + w + 1.3)
    ax1.axis("off")

    vals = np.array([0.0368 / 0.05, 0.0046 / 0.05, 2.11 / 5.0])
    labels = [T("$|\\Delta S_{11}|$ / 0.05", "$|\\Delta S_{11}|$ / 0.05"),
              T("$|\\Delta S_{21}|$ / 0.05", "$|\\Delta S_{21}|$ / 0.05"),
              T("$|\\Delta\\varphi|$ / 5°", "$|\\Delta\\varphi|$ / 5°")]
    yy = np.arange(len(vals))
    ax2.barh(yy, vals, height=0.5, color=[GREEN if v < 1.0 else RED for v in vals],
             alpha=0.9)
    ax2.axvline(1.0, color=RED, lw=1.0, ls="--")
    ax2.text(1.03, yy[-1] + 0.34, T("gate", "Gate"), color=RED, fontsize=6.8,
             va="bottom")
    for y, v in zip(yy, vals):
        ax2.text(min(v, 1.0) + 0.03, y, f"{v:.2f}×", va="center", fontsize=7.2)
    ax2.set_yticks(yy)
    ax2.set_yticklabels(labels, fontsize=7.2)
    ax2.set_xlim(0.0, 1.18)
    ax2.set_xlabel(T("measured / gate", "gemessen / Gate"), fontsize=7.2)
    ax2.set_title(T("measured gate margin, 1 GHz", "gemessener Gate-Abstand, 1 GHz"),
                  fontsize=8.2, loc="left")
    ax2.grid(axis="x", color="#e3e7ec")

    fig.suptitle(T("Hairpin first step: the coupled pair with open ends",
                   "Hairpin-Schritt 1: das gekoppelte Paar mit offenen Enden"),
                 x=0.015, ha="left", fontsize=10.2, fontweight="bold")
    fig.subplots_adjust(left=0.015, right=0.985, bottom=0.19, top=0.82,
                        wspace=0.30)
    save(fig, "fig12-hairpin.png")


def fig_u_bend() -> None:
    """The U-bend: the square joint and its 1 GHz gate margins."""
    fig, (ax1, ax2) = plt.subplots(
        1, 2, figsize=(9.4, 3.7), gridspec_kw={"width_ratios": [2.15, 1.0]})
    L, w, gap = 15.0, 0.5, 0.5
    y1, y2 = 0.55, 0.55 + w + gap
    copper = "#b87333"
    for y in (y1, y2):
        ax1.add_patch(Rectangle((0, y), L, w, color=copper, ec="#7a4a1e",
                                lw=0.6, zorder=3))
    ax1.add_patch(Rectangle((L - 0.5 * w, y1), w, y2 + w - y1,
                            color=copper, ec="#7a4a1e", lw=0.6, zorder=4))
    for k, y in enumerate((y1, y2)):
        yc = y + 0.5 * w
        ax1.annotate("", xy=(0, yc), xytext=(-1.7, yc),
                     arrowprops=dict(arrowstyle="->", color=BLUE, lw=1.3))
        ax1.text(-1.8, yc, f"P{k+1}\n50 $\\Omega$", ha="right", va="center",
                 fontsize=7.2, color=BLUE)
    ax1.annotate("", xy=(0.55 * L, y1), xytext=(0.55 * L, y2 + w),
                 arrowprops=dict(arrowstyle="<->", color=GREY, lw=0.8))
    ax1.text(0.55 * L + 0.18, 0.5 * (y1 + y2 + w),
             f"$s$ = {gap:g} mm\n$w$ = {w:g} mm", fontsize=7.0, color=GREY,
             va="center")
    ax1.annotate("", xy=(0, y1 - 0.55), xytext=(L, y1 - 0.55),
                 arrowprops=dict(arrowstyle="<->", color=GREY, lw=0.8))
    ax1.text(0.5 * L, y1 - 0.85, f"$L$ = {L:g} mm", ha="center", va="top",
             fontsize=7.0, color=GREY)
    ax1.annotate(T("square bend, width w", "rechter Winkel, Breite w"),
                 xy=(L + 0.25, y2 + 0.5 * w), xytext=(L - 2.6, y2 + w + 1.0),
                 fontsize=7.0, color=RED,
                 arrowprops=dict(arrowstyle="->", color=RED, lw=1.0))
    ax1.text(0, y2 + w + 1.55,
             T("the reference joins the arms at one point (zero-length bend)",
               "die Referenz verbindet die Arme in einem Punkt (Biegung der Länge null)"),
             fontsize=6.8, color=INK)
    ax1.set_xlim(-3.0, L + 3.0)
    ax1.set_ylim(-0.65, y2 + w + 2.0)
    ax1.axis("off")

    vals = np.array([0.0369 / 0.05, 0.0312 / 0.05, 1.82 / 5.0])
    labels = [T("$|\\Delta S_{11}|$ / 0.05", "$|\\Delta S_{11}|$ / 0.05"),
              T("$|\\Delta S_{21}|$ / 0.05", "$|\\Delta S_{21}|$ / 0.05"),
              T("$|\\Delta\\varphi|$ / 5°", "$|\\Delta\\varphi|$ / 5°")]
    yy = np.arange(len(vals))
    ax2.barh(yy, vals, height=0.5, color=[GREEN if v < 1.0 else RED for v in vals],
             alpha=0.9)
    ax2.axvline(1.0, color=RED, lw=1.0, ls="--")
    ax2.text(1.03, yy[-1] + 0.34, T("gate", "Gate"), color=RED, fontsize=6.8,
             va="bottom")
    for y, v in zip(yy, vals):
        ax2.text(min(v, 1.0) + 0.03, y, f"{v:.2f}×", va="center", fontsize=7.2)
    ax2.set_yticks(yy)
    ax2.set_yticklabels(labels, fontsize=7.2)
    ax2.set_xlim(0.0, 1.18)
    ax2.set_xlabel(T("measured / gate", "gemessen / Gate"), fontsize=7.2)
    ax2.set_title(T("gate margin at 1 GHz", "Gate-Abstand bei 1 GHz"),
                  fontsize=8.2, loc="left")
    ax2.grid(axis="x", color="#e3e7ec")

    fig.suptitle(T("Hairpin U-bend: the square bend against the floating joint",
                   "Hairpin-U-Bogen: der rechte Winkel gegen den schwebenden Knoten"),
                 x=0.015, ha="left", fontsize=10.2, fontweight="bold")
    fig.subplots_adjust(left=0.015, right=0.985, bottom=0.19, top=0.82,
                        wspace=0.30)
    save(fig, "fig13-ubend.png")


def fig_feed_hairpin() -> None:
    """The coupled feed line and the hairpin: three traces, 1 GHz gate."""
    fig, (ax1, ax2) = plt.subplots(
        1, 2, figsize=(9.4, 3.8), gridspec_kw={"width_ratios": [2.15, 1.0]})
    L, w, gap = 15.0, 0.5, 0.5
    yf, y1, y2 = 0.5, 1.5, 2.5
    copper = "#b87333"
    for y in (yf, y1, y2):
        ax1.add_patch(Rectangle((0, y - 0.5 * w), L, w, color=copper,
                                ec="#7a4a1e", lw=0.6, zorder=3))
    ax1.text(-0.4, y1, T("arm 1", "Arm 1"), ha="right", va="center",
             fontsize=7.0, color=INK)
    ax1.text(-0.4, y2, T("arm 2", "Arm 2"), ha="right", va="center",
             fontsize=7.0, color=INK)
    ax1.text(2.0, yf + 0.55, T("feed", "Speise"), ha="left", va="bottom",
             fontsize=7.0, color=INK)
    ax1.add_patch(Rectangle((L - w, y1 - 0.5 * w), w, y2 - y1 + w,
                            color=copper, ec="#7a4a1e", lw=0.6, zorder=4))
    ax1.annotate("", xy=(0.0, yf), xytext=(-1.8, yf),
                 arrowprops=dict(arrowstyle="->", color=BLUE, lw=1.3))
    ax1.annotate("", xy=(L, yf), xytext=(L + 1.8, yf),
                 arrowprops=dict(arrowstyle="->", color=BLUE, lw=1.3))
    ax1.text(-2.1, yf, T("P1\n50 $\\Omega$", "P1\n50 $\\Omega$"),
             ha="right", va="center", fontsize=7.0, color=BLUE)
    ax1.text(L + 2.1, yf, T("P2\n50 $\\Omega$", "P2\n50 $\\Omega$"),
             ha="left", va="center", fontsize=7.0, color=BLUE)
    ax1.annotate(T("bend", "Biegung"), xy=(L - 0.5 * w, y2 + 0.25),
                 xytext=(L - 3.0, y2 + 1.0), fontsize=7.0, color=RED,
                 arrowprops=dict(arrowstyle="->", color=RED, lw=1.0))
    ax1.annotate("", xy=(0, yf - 0.5 * w - 0.12), xytext=(L, yf - 0.5 * w - 0.12),
                 arrowprops=dict(arrowstyle="<->", color=GREY, lw=0.8))
    ax1.text(0.5 * L, yf - 0.5 * w - 0.2, f"$L$ = {L:g} mm", ha="center",
             va="top", fontsize=7.0, color=GREY)
    ax1.text(0, y2 + 1.55,
             T("three coplanar traces, 0.5 mm wide, 0.5 mm apart; arms open at x = 0",
               "drei koplanare Leiter, 0.5 mm breit, 0.5 mm Abstand; Arme offen bei x = 0"),
             fontsize=6.8, color=INK)
    ax1.set_xlim(-3.4, L + 3.4)
    ax1.set_ylim(-0.9, y2 + 1.9)
    ax1.axis("off")

    vals = np.array([0.0211 / 0.05, 0.0012 / 0.05, 0.175 / 5.0])
    labels = [T("$|\\Delta S_{11}|$ / 0.05", "$|\\Delta S_{11}|$ / 0.05"),
              T("$|\\Delta S_{21}|$ / 0.05", "$|\\Delta S_{21}|$ / 0.05"),
              T("$|\\Delta\\varphi|$ / 5°", "$|\\Delta\\varphi|$ / 5°")]
    yy = np.arange(len(vals))
    ax2.barh(yy, vals, height=0.5, color=GREEN, alpha=0.9)
    ax2.axvline(1.0, color=RED, lw=1.0, ls="--")
    ax2.text(1.03, yy[-1] + 0.34, T("gate", "Gate"), color=RED, fontsize=6.8,
             va="bottom")
    for y, v in zip(yy, vals):
        ax2.text(max(v, 0.01) + 0.03, y, f"{v:.2f}×", va="center", fontsize=7.2)
    ax2.set_yticks(yy)
    ax2.set_yticklabels(labels, fontsize=7.2)
    ax2.set_xlim(0.0, 1.18)
    ax2.set_xlabel(T("measured / gate", "gemessen / Gate"), fontsize=7.2)
    ax2.set_title(T("gate margin at 1 GHz", "Gate-Abstand bei 1 GHz"),
                  fontsize=8.2, loc="left")
    ax2.grid(axis="x", color="#e3e7ec")

    fig.suptitle(T("Hairpin with coupled feed: three-trace gate at 1 GHz",
                   "Hairpin mit gekoppelter Speise: Drei-Leiter-Gate bei 1 GHz"),
                 x=0.015, ha="left", fontsize=10.2, fontweight="bold")
    fig.subplots_adjust(left=0.015, right=0.985, bottom=0.19, top=0.82,
                        wspace=0.30)
    save(fig, "fig14-feed.png")


def main() -> None:
    fig_pipeline()
    fig_geometry()
    fig_basis()
    fig_z0()
    fig_line_params()
    fig_via()
    fig_port()
    fig_frill()
    fig_sparams()
    fig_error_budget()
    fig_roadmap()
    fig_hairpin()
    fig_u_bend()
    fig_feed_hairpin()


if __name__ == "__main__":
    main()
