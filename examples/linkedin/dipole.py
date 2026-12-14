"""A textbook dipole as a sanity check for the radiation path.

Free space and on 0.254 mm RO4350B, 5 GHz, 1 mm cells.  The free-space
resonance must land near 0.47 lambda with R near 73 ohm; the slab must shorten
it and suppress the radiation because the image is only h/lambda = 1/236 away.

    $env:PYTHONPATH='src'
    python examples/linkedin/dipole.py
"""

from __future__ import annotations

import json
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from mom2d.analysis import solve_ports
from mom2d.basis import RooftopSpace
from mom2d.geometry import BBox, GridSpec, rasterize, rect
from mom2d.greens.free_space import FreeSpaceGreen
from mom2d.greens.layered import LayeredGreen
from mom2d.ports import DeltaGapPort, PortSpec, find_rooftop
from mom2d.stackup import Layer, Stackup

HERE = os.path.abspath(os.path.dirname(__file__))
C0 = 299792458.0
CELL = 1e-3
FREQ = 5e9
LANG = os.environ.get("LINKEDIN_LANG", "de").lower()
SUFFIX = "_en" if LANG == "en" else ""


def T(en: str, de: str) -> str:
    return en if LANG == "en" else de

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
    "figure.dpi": 200,
    "savefig.dpi": 200,
    "savefig.bbox": "tight",
    "savefig.pad_inches": 0.06,
})

BLUE = "#1f5fa8"
RED = "#b3261e"
GREEN = "#2e7d32"
GREY = "#6b7280"


def dipole_z(green, n_cells: int, f_hz: float, layer_z=None):
    grid = GridSpec(CELL, BBox(0.0, 0.0, n_cells * CELL, CELL))
    cells = rasterize([rect(0, 0, n_cells * CELL, CELL)], grid)
    space = RooftopSpace(cells)
    spec = PortSpec("feed", layer=0, footprint=BBox(0, 0, CELL, CELL), axis=0,
                    z0_ohm=50.0)
    k = find_rooftop(space, 0, 0.5 * n_cells * CELL, 0.5 * CELL, axis=0)
    sol = solve_ports(space, green, [DeltaGapPort(spec, k)], f_hz,
                      layer_z_m=layer_z or {0: 0.0})
    return sol.z_matrix[0, 0]


def main() -> None:
    lengths = np.arange(12, 33, 2)
    free = FreeSpaceGreen()
    slab = LayeredGreen(Stackup((Layer("ro4350b", 0.254e-3, eps_r=3.66,
                                       tan_delta=0.0),)),
                        top="open", bottom="pec", top_eps_r=1.0)

    z_free = np.array([dipole_z(free, n, FREQ) for n in lengths])
    z_slab = np.array([dipole_z(slab, n, FREQ) for n in lengths])

    def res(n, z):
        i = int(np.where(np.sign(z.imag[:-1]) != np.sign(z.imag[1:]))[0][0])
        n0 = n[i] + (0.0 - z.imag[i]) * (n[i + 1] - n[i]) / (z.imag[i + 1] - z.imag[i])
        return float(n0)

    nf = res(lengths, z_free)
    ns = res(lengths, z_slab)
    zf = dipole_z(free, int(round(nf)), FREQ)
    zs = dipole_z(slab, int(round(ns)), FREQ)
    lam = C0 / FREQ / CELL
    out = {
        "freq_ghz": FREQ / 1e9,
        "cell_mm": CELL * 1e3,
        "free": {"length_cells": nf, "length_lambda": nf / lam,
                 "re_z": zf.real, "im_z": zf.imag},
        "slab": {"length_cells": ns, "length_lambda": ns / lam,
                 "re_z": zs.real, "im_z": zs.imag},
        "length_cells": lengths.tolist(),
        "z_free": [[z.real, z.imag] for z in z_free],
        "z_slab": [[z.real, z.imag] for z in z_slab],
    }
    with open(os.path.join(HERE, "dipole.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=2)

    fig, axes = plt.subplots(1, 2, figsize=(7.2, 3.2), sharex=True,
                             gridspec_kw={"wspace": 0.18})
    ax = axes[0]
    ax.plot(lengths, z_free.real, "o-", color=BLUE, lw=1.8, ms=4,
            label=T("Free space", "Freiraum"))
    ax.plot(lengths, z_slab.real, "s--", color=GREEN, lw=1.5, ms=4,
            label=T("on RO4350B, 0.254 mm", "auf RO4350B, 0,254 mm"))
    ax.axvline(nf, color=BLUE, lw=0.8, ls=":")
    ax.axhline(73.0, color=GREY, lw=0.8, ls=":")
    ax.set_xlabel(T("Dipole length / cells  (1 cell = 1 mm)",
                    "Dipollänge / Zellen  (1 Zelle = 1 mm)"))
    ax.set_ylabel(r"$R = \mathrm{Re}\,Z_{\rm in}$ / $\Omega$")
    ax.set_title(T("Radiation resistance", "Strahlungswiderstand"))
    ax.legend(loc="upper right")

    ax = axes[1]
    ax.plot(lengths, z_free.imag, "o-", color=BLUE, lw=1.8, ms=4)
    ax.plot(lengths, z_slab.imag, "s--", color=GREEN, lw=1.5, ms=4)
    ax.axhline(0.0, color=GREY, lw=0.8)
    ax.axvline(nf, color=BLUE, lw=0.8, ls=":")
    ax.axvline(ns, color=GREEN, lw=0.8, ls=":")
    ax.set_xlabel(T("Dipole length / cells  (1 cell = 1 mm)",
                    "Dipollänge / Zellen  (1 Zelle = 1 mm)"))
    ax.set_ylabel(r"$X = \mathrm{Im}\,Z_{\rm in}$ / $\Omega$")
    ax.set_title(T("Resonance", "Resonanz"))
    fig.savefig(os.path.join(HERE, f"fig_dipole{SUFFIX}.png"), facecolor="white")
    plt.close(fig)
    print(json.dumps(out, indent=2))
    print("wrote", os.path.join(HERE, f"fig_dipole{SUFFIX}.png"))


if __name__ == "__main__":
    main()
