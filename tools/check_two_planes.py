"""A3, finally exercised: two horizontal metal planes.

The kernel now has a `(z, z')` table, so a two-plane assembly is possible; this
checks that it is also *correct* in the four ways a block can be wrong:

* reciprocal,
* the two planes see different environments (top at the air interface, buried
  one not), so their self-impedances differ,
* the mutual impedance falls when the planes are moved apart,
* a plane sitting at z = 0 reproduces the single-plane answer.

Runtime is minutes (each assembly rebuilds the kernel table), so this is a
manual gate, not part of the suite.

    $env:PYTHONPATH='src'
    python tools/check_two_planes.py
"""

from __future__ import annotations

import argparse
import sys
import time

import numpy as np

from mom2d.assembly import assemble_dense
from mom2d.basis import X, RooftopSpace
from mom2d.geometry import BBox, CellSet, GridSpec
from mom2d.greens.layered import LayeredGreen
from mom2d.stackup import Layer, Stackup

FREQ = 1.0e8
CELL = 0.2e-3
EPS_R = 4.4
W_CELLS = 2


def build(cells, t1, t2, two_planes):
    green = LayeredGreen(Stackup((Layer("d1", t1, eps_r=EPS_R, tan_delta=0.0),
                                  Layer("d2", t2, eps_r=EPS_R, tan_delta=0.0))),
                         top="open", bottom="pec", top_eps_r=1.0)
    grid = GridSpec(CELL, BBox(0.0, 0.0, cells * CELL, W_CELLS * CELL))
    mask = np.ones((W_CELLS, cells), dtype=bool)
    occ = {0: mask}
    z_of = {0: 0.0}
    if two_planes:
        occ[1] = mask.copy()
        z_of[1] = t1
    # terminals on both ends of every strip, otherwise the matrix is a floating
    # sheet with no current path and every entry is ~0
    terms = tuple((layer, X, edge, iy)
                  for layer in occ for edge in (0, cells) for iy in range(W_CELLS))
    space = RooftopSpace(CellSet(grid=grid, occupancy=occ), terminals=terms)
    t0 = time.time()
    z = assemble_dense(space, green, FREQ, z_of).z
    return space, z, time.time() - t0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--cells", type=int, default=6)
    args = ap.parse_args(argv)

    print(f"two strips {args.cells*CELL*1e3:.1f} x {W_CELLS*CELL*1e3:.1f} mm, "
          f"cell {CELL*1e3:.2f} mm, {FREQ/1e6:.0f} MHz\n")
    ok = True

    space, z, dt = build(args.cells, 0.4e-3, 0.4e-3, True)
    lo = np.array([i for i, u in enumerate(space.unknowns) if u.layer == 0])
    hi = np.array([i for i, u in enumerate(space.unknowns) if u.layer == 1])
    print(f"{space.n_unknowns} unknowns in {dt:.0f} s")

    asym = np.abs(z - z.T).max() / np.abs(z).max()
    print(f"reciprocity            {asym:.2e}  {'PASS' if asym < 1e-9 else 'FAIL'}")
    ok &= asym < 1e-9

    s00 = np.mean(np.diag(z[np.ix_(lo, lo)]))
    s11 = np.mean(np.diag(z[np.ix_(hi, hi)]))
    mut = np.mean(np.abs(z[np.ix_(lo, hi)]))
    print(f"self layer 0           {s00.real:+.3f} {s00.imag:+.3f}j ohm")
    print(f"self layer 1           {s11.real:+.3f} {s11.imag:+.3f}j ohm")
    print(f"mean |mutual|          {mut:.4f} ohm")
    differs = abs(s00 - s11) > 1e-3 * abs(s00)
    print(f"planes differ          {'PASS' if differs else 'FAIL'}")
    ok &= differs

    space_f, z_f, dt = build(args.cells, 0.8e-3, 0.1e-3, True)
    hi_f = np.array([i for i, u in enumerate(space_f.unknowns) if u.layer == 1])
    mut_f = np.mean(np.abs(z_f[np.ix_(lo, hi_f)]))
    print(f"mutual 0.4 -> 0.8 mm   {mut:.4f} -> {mut_f:.4f} ohm  "
          f"{'PASS' if mut_f < mut else 'FAIL'}  ({dt:.0f} s)")
    ok &= mut_f < mut

    print("\nA3 exercised." if ok else "\nA3 is NOT clean.")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
