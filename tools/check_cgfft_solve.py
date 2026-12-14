"""Gate 4's open half: does any preconditioner reduce the iteration count?

The existing test records that a 3x3 near-field band makes BiCGStab *worse*
(116 -> 236 iterations): the EFIE's 1/R coupling is not local, so inverting only
the near band over-corrects.  This sweeps the band width and compares BiCGStab
with restarted GMRES, on the layered kernel, at two sizes.

    $env:PYTHONPATH='src'
    python tools/check_cgfft_solve.py --n 10 --m 6
"""

from __future__ import annotations

import argparse
import sys
import time

import numpy as np
from scipy.sparse.linalg import splu

from mom2d.basis import RooftopSpace
from mom2d.fft import FFTOperator, bicgstab, build_tables, near_field_matrix
from mom2d.geometry import BBox, GridSpec, rasterize, rect
from mom2d.greens.layered import LayeredGreen
from mom2d.stackup import Layer, Stackup

CELL = 1.0e-3
F = 1.0e9


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--n", type=int, default=10)
    ap.add_argument("--m", type=int, default=6)
    ap.add_argument("--eps-r", type=float, default=3.66)
    ap.add_argument("--height", type=float, default=0.8e-3)
    ap.add_argument("--tol", type=float, default=1e-8)
    ap.add_argument("--maxiter", type=int, default=2000)
    args = ap.parse_args(argv)

    grid = GridSpec(CELL, BBox(0.0, 0.0, args.n * CELL, args.m * CELL))
    cells = rasterize([rect(0, 0, args.n * CELL, args.m * CELL)], grid)
    space = RooftopSpace(cells)
    green = LayeredGreen(Stackup((Layer("d", args.height, eps_r=args.eps_r),)),
                         top="open", bottom="pec")

    t = time.perf_counter()
    tables = build_tables(grid, green, F)
    t_tab = time.perf_counter() - t
    op = FFTOperator(tables, space, F)
    n = space.n_unknowns

    rng = np.random.default_rng(3)
    x_true = rng.normal(size=n) + 1j * rng.normal(size=n)
    rhs = op.matvec(x_true)

    print(f"{args.n}x{args.m}, {n} unknowns, 1 GHz, layered h={args.height*1e3:.2f} mm")
    print(f"tables {t_tab:.1f} s\n")
    print(f"{'preconditioner':22s}{'method':10s}{'iters':>7}{'time/s':>9}"
          f"{'rel err':>10}{'residual':>11}")

    def report(label, method, fn, precond=None):
        t = time.perf_counter()
        x, it, res = fn(rhs, args.tol, args.maxiter, precond)
        dt = time.perf_counter() - t
        err = np.linalg.norm(x - x_true) / np.linalg.norm(x_true)
        print(f"{label:22s}{method:10s}{it:7d}{dt:9.2f}{err:10.2e}{res:11.2e}")
        return it, dt

    def bic(r, tol, mi, pre):
        return bicgstab(op.matvec, r, tol=tol, maxiter=mi, precond=pre)

    def gmres(r, tol, mi, pre):
        from scipy.sparse.linalg import LinearOperator, gmres as sp_gmres
        a = LinearOperator((n, n), matvec=op.matvec, dtype=complex)
        m = LinearOperator((n, n), matvec=pre, dtype=complex) if pre else None
        x, info = sp_gmres(a, r, rtol=tol, maxiter=mi, M=m, restart=min(200, n))
        res = np.linalg.norm(op.matvec(x) - r) / np.linalg.norm(r)
        return x, 0, res

    report("none", "BiCGStab", bic)
    report("none", "GMRES", gmres)
    for bw in (1, 2, 3):
        a = near_field_matrix(tables, space, F, bandwidth=bw)
        lu = splu(a.tocsc())
        pre = lambda v, lu=lu: lu.solve(v)
        report(f"near band {2*bw+1}x{2*bw+1}", "BiCGStab", bic, pre)
        report(f"near band {2*bw+1}x{2*bw+1}", "GMRES", gmres, pre)
    return 0


if __name__ == "__main__":
    sys.exit(main())
