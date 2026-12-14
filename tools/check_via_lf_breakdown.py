"""Why a via's ``Z_in`` is not an antipad capacitance, measured two ways.

Part 1, bisection: remove one component of the antipad model at a time.  A bare
via already produces the enormous "capacitance", so neither the annulus nor the
stitching is implicated.

Part 2, the mechanism: ``Z = jw L + (1/jw) P``.  The charge block ``P`` is
singular on the charge-free (constant-current) mode, so as ``w -> 0`` the system
tends to a singular matrix and its condition number follows ``1/(k0 l)^2``.  A
small residual on such a matrix is still a wrong answer, because the port current
is amplified by the near-null mode.  The same sweep shows the reactance crossing
zero -- the via's self-resonance -- which is the direct evidence that the port is
not measuring a capacitance at all.

Run from the project root::

    $env:PYTHONPATH='src'
    python tools/check_via_lf_breakdown.py

The numbers this prints are the ones quoted in ADR 0008 ("Resolved 2026-11-02").
"""

from __future__ import annotations

import argparse
import sys

import numpy as np

try:
    from mom2d.basis import RooftopSpace
    from mom2d.geometry import BBox, CellSet, GridSpec
    from mom2d.greens.layered import LayeredGreen
    from mom2d.ground_transition import ground_mask, nearest_rooftop
    from mom2d.solve_check import SolveFailed, checked_solve
    from mom2d.stackup import Layer, Stackup
    from mom2d.transition import _chain
    from mom2d.via_assembly import assemble_block
except ImportError:  # running from the project root without PYTHONPATH
    sys.path.insert(0, "src")
    from mom2d.basis import RooftopSpace
    from mom2d.geometry import BBox, CellSet, GridSpec
    from mom2d.greens.layered import LayeredGreen
    from mom2d.ground_transition import ground_mask, nearest_rooftop
    from mom2d.solve_check import SolveFailed, checked_solve
    from mom2d.stackup import Layer, Stackup
    from mom2d.transition import _chain
    from mom2d.via_assembly import assemble_block

CELL = 0.125e-3
NX, NY = 12, 8
H = 0.512e-3
Z_ANN = 0.254e-3
VIA_R = 0.25e-3
HOLE = 0.625e-3
EPS = 3.66


def build(freq, *, annulus=True, stitch=True, gap=0.25e-3, h=H, z_top=None,
          nseg=8, n_z=21, order=2):
    """One assembly.  ``z_top`` defaults to ``h - gap`` but can be fixed, which
    is what keeps the "PEC 10 mm away" case the *same via* in a thicker layer
    rather than a 9.75 mm long one."""
    y0 = -0.5 * NY * CELL
    grid = GridSpec(CELL, BBox(0.0, y0, NX * CELL, y0 + NY * CELL))
    x_v, y_v = 0.5 * NX * CELL, 0.0
    gnd = (ground_mask(grid, (x_v, y_v), HOLE) if annulus
           else np.zeros((NY, NX), dtype=bool))
    space = RooftopSpace(CellSet(grid=grid, occupancy={1: gnd}))
    green = LayeredGreen(Stackup((Layer("d", h, eps_r=EPS, tan_delta=0.0),)),
                         top="open", bottom="pec")
    z_end = (h - gap) if z_top is None else z_top
    chain = list(_chain(0.0, z_end, x_v, y_v, VIA_R, nseg))
    verticals = list(chain)
    merges = {}
    if stitch:
        for ix, iy in ((0, 0), (NX - 1, NY - 1)):
            if not gnd[iy, ix]:
                continue
            xs, ys = grid.cell_centre(ix, iy)
            sc = _chain(Z_ANN, h, xs, ys, VIA_R, 3)
            merges[len(verticals)] = [(nearest_rooftop(space, 1, xs, ys), 1.0)]
            verticals.extend(sc)
    block = assemble_block(space, verticals, green, freq,
                           layer_z_m={1: Z_ANN}, merges=merges,
                           n_z=n_z, order=order)
    b = block.rhs(vertical={len(chain) - 1: 1.0})
    return block, b


def port(block, b, max_condition=1e14):
    x, rep = checked_solve(block.z, b, max_condition=max_condition)
    return 1.0 / (b @ x), rep


def bisection(freq):
    print(f"\n1. Bisection at {freq/1e9:g} GHz -- which component carries the fault?")
    print(f"   {'variant':<46}{'Z_in / ohm':>22}{'C_eff':>12}{'n':>5}{'cond':>10}")
    for label, kw in (
        ("via alone, tip 0.25 mm up, no annulus",
         dict(annulus=False, stitch=False)),
        ("via + annulus, floating", dict(annulus=True, stitch=False)),
        ("via + annulus, stitched", dict(annulus=True, stitch=True)),
        ("via alone, tip on the plane", dict(annulus=False, stitch=False,
                                             gap=0.0)),
    ):
        block, b = build(freq, **kw)
        z, rep = port(block, b)
        c = 1.0 / (2.0 * np.pi * freq * abs(z.imag))
        unit = f"{c*1e15:8.1f} fF" if c < 1e-9 else f"{c*1e9:7.2f} nF"
        print(f"   {label:<46}{z.real:+.4f} {z.imag:+.4f}j{unit:>12}"
              f"{block.size:>5}{rep.condition:10.1e}")


def sweep(freqs, h, label, z_top=0.512e-3):
    print(f"\n2. {label} -- cond against 1/(k0 l)^2, and where the reactance turns")
    print(f"   {'f/GHz':>7}{'k0*l':>10}{'cond':>11}{'1/(k0*l)^2':>12}"
          f"{'residual':>10}{'Z_in / ohm':>22}")
    for f in freqs:
        block, b = build(f, annulus=False, stitch=False, h=h, z_top=z_top,
                         n_z=41)
        k0 = 2.0 * np.pi * f / 299792458.0
        k0l = k0 * h
        try:
            z, rep = port(block, b, max_condition=1e16)
            print(f"   {f/1e9:7.3f}{k0l:10.2e}{rep.condition:11.1e}"
                  f"{1.0/k0l**2:12.1e}{rep.residual:10.1e}"
                  f"{z.real:+11.3e}{z.imag:+11.3e}j")
        except SolveFailed as exc:
            print(f"   {f/1e9:7.3f}{k0l:10.2e}  REFUSED: {exc}")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--freq", type=float, default=0.1e9)
    ap.add_argument("--freqs", type=float, nargs="+",
                    default=[0.01e9, 0.1e9, 0.3e9, 1e9, 3e9, 10e9])
    args = ap.parse_args(argv)
    print(f"via r {VIA_R*1e3:.3f} mm, cell {CELL*1e3:.3f} mm, "
          f"annulus at {Z_ANN*1e3:.3f} mm, bottom PEC at {H*1e3:.3f} mm, "
          f"eps_r {EPS}")
    bisection(args.freq)
    sweep(args.freqs, H, "via on the bottom PEC, thin layer")
    sweep(args.freqs, 10e-3, "same via, PEC 10 mm away")
    return 0


if __name__ == "__main__":
    sys.exit(main())
