"""G1/G2 for the FFT path, on the layered kernel and at a usable size.

`tests/test_phase4.py` proves `FFTOperator.matvec` equals the dense product to
1e-12, but only on `FreeSpaceGreen` and a 6x5 board.  This runs the same
comparison on the **layered** microstrip kernel and adds the timing, which is
what ADR 0012's gates ask for.

    $env:PYTHONPATH='src'
    python tools/check_cgfft.py
    python tools/check_cgfft.py --n 12 --m 8 --eps-r 3.66
"""

from __future__ import annotations

import argparse
import sys
import time

import numpy as np

from mom2d.assembly import assemble_dense
from mom2d.basis import RooftopSpace
from mom2d.fft import FFTOperator, build_tables
from mom2d.geometry import BBox, GridSpec, rasterize, rect
from mom2d.greens.free_space import FreeSpaceGreen
from mom2d.greens.layered import LayeredGreen
from mom2d.stackup import Layer, Stackup

CELL = 1.0e-3
F = 1.0e9


def board(nx, ny, cell=CELL):
    grid = GridSpec(cell, BBox(0.0, 0.0, nx * cell, ny * cell))
    cells = rasterize([rect(0, 0, nx * cell, ny * cell)], grid)
    return grid, cells, RooftopSpace(cells)


def run(nx, ny, green, label, rng):
    grid, cells, space = board(nx, ny)
    n = space.n_unknowns
    t = time.perf_counter()
    dense = assemble_dense(space, green, F, layer_z_m={0: 0.0}).z
    t_dense = time.perf_counter() - t

    t = time.perf_counter()
    tables = build_tables(grid, green, F)
    t_tab = time.perf_counter() - t

    op = FFTOperator(tables, space, F)
    x = rng.normal(size=n) + 1j * rng.normal(size=n)

    t = time.perf_counter()
    a = dense @ x
    t_mv_dense = time.perf_counter() - t
    t = time.perf_counter()
    b = op.matvec(x)
    t_mv_fft = time.perf_counter() - t

    rel = np.abs(a - b).max() / np.abs(a).max()
    print(f"{label:10s} {nx:3d}x{ny:<3d} unknowns {n:4d}  "
          f"dense {t_dense:7.1f} s  tables {t_tab:6.1f} s  "
          f"matvec {t_mv_dense*1e3:7.2f} / {t_mv_fft*1e3:6.2f} ms (dense/fft)  "
          f"rel {rel:.2e}")
    return rel, t_dense, t_tab, t_mv_dense, t_mv_fft


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--n", type=int, default=12)
    ap.add_argument("--m", type=int, default=8)
    ap.add_argument("--eps-r", type=float, default=3.66)
    ap.add_argument("--height", type=float, default=0.8e-3)
    ap.add_argument("--tol", type=float, default=1e-10)
    args = ap.parse_args(argv)

    rng = np.random.default_rng(7)
    print(f"cell {CELL*1e3:.1f} mm, f {F/1e9:.1f} GHz, layered h = "
          f"{args.height*1e3:.2f} mm, eps_r {args.eps_r}\n")
    print(f"{'kernel':10s} {'grid':>10s} {'':10s}")

    ok = True
    rel, *_ = run(6, 5, FreeSpaceGreen(), "free", rng)
    ok &= rel < args.tol

    layered = LayeredGreen(Stackup((Layer("d", args.height, eps_r=args.eps_r),)),
                           top="open", bottom="pec")
    rel, t_dense, t_tab, t_md, t_mf = run(args.n, args.m, layered, "layered", rng)
    ok &= rel < args.tol

    speed_mv = t_md / t_mf
    print(f"\nmatvec speed-up {speed_mv:.1f}x   table build {t_tab:.1f} s "
          f"vs dense assembly {t_dense:.1f} s")
    print(f"\n{'PASS' if ok else 'FAIL'}  (matvec vs dense < {args.tol:g})")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
