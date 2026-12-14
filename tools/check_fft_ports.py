"""Ports on the FFT path: the block matvec must equal the dense one.

The FFT operator covers the horizontal block only.  A solvable structure also
needs the via blocks and the weld, so the full matvec is

    y   = T x                       (unweld)
    u   = y[:n_h] / cell            (surface density -> coefficient)
    h   = (H_fft u + C v) / cell
    g   = C^T u + V v
    out = T^T [h; g]

with `H_fft` the FFT operator, `C` the cross block, `V` the vertical block and
`T` the weld transform from `assemble_block`.  This checks that against the
dense `block.z` and then solves one system both ways.

    $env:PYTHONPATH='src'
    python tools/check_fft_ports.py
"""

from __future__ import annotations

import argparse
import sys
import time

import numpy as np

from mom2d.basis import RooftopSpace
from mom2d.fft import FFTOperator, bicgstab, build_tables
from mom2d.fft_ports import FFTPortSolver
from mom2d.geometry import BBox, CellSet, GridSpec, rasterize, rect
from mom2d.greens.layered import LayeredGreen
from mom2d.stackup import Layer, Stackup
from mom2d.via_assembly import assemble_block
from mom2d.vertical import ZSegment

F = 1.0e9


def chain(z0, z1, x, y, r, nseg):
    nodes = np.linspace(z0, z1, nseg + 1)
    return [ZSegment(nodes[max(k - 1, 0)], nodes[min(k + 1, nseg)], z,
                     x_m=x, y_m=y, radius_m=r) for k, z in enumerate(nodes)]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--n", type=int, default=5)
    ap.add_argument("--m", type=int, default=4)
    ap.add_argument("--cell", type=float, default=1.0e-3)
    ap.add_argument("--height", type=float, default=2.0e-3)
    ap.add_argument("--eps-r", type=float, default=3.66)
    ap.add_argument("--tol", type=float, default=1e-12)
    args = ap.parse_args(argv)

    cell = args.cell
    h = args.height
    z2 = 0.5 * h
    grid = GridSpec(cell, BBox(0.0, 0.0, args.n * cell, args.m * cell))
    patch = rasterize([rect(0, 0, args.n * cell, args.m * cell)], grid)
    occ = {0: patch.occupancy[0], 1: patch.occupancy[0].copy()}
    cells = CellSet(grid=grid, occupancy=occ)
    space = RooftopSpace(cells)

    green = LayeredGreen(Stackup((Layer("d", h, eps_r=args.eps_r),)),
                         top="open", bottom="pec")
    z_of = {0: 0.0, 1: z2}

    nseg = 2
    per = nseg + 1
    vias = (chain(z2, h, 2.5 * cell, 2.5 * cell, 0.05e-3, nseg)
            + chain(z2, h, 1.5 * cell, 1.5 * cell, 0.05e-3, nseg))

    t0 = time.perf_counter()
    block = assemble_block(space, vias, green, F, layer_z_m=z_of, n_z=11,
                           order=2)
    t_dense = time.perf_counter() - t0

    t0 = time.perf_counter()
    tables = build_tables(grid, green, F, planes=(0.0, z2))
    op = FFTOperator(tables, space, F, layer_z_m=z_of)
    t_tab = time.perf_counter() - t0

    n_h = block.n_horizontal
    raw = block.raw
    hh = raw[:n_h, :n_h]

    solver = FFTPortSolver(block, op, cell)

    def matvec_fft(x):
        return solver.matvec(x)

    rng = np.random.default_rng(5)
    n = block.size
    x = rng.normal(size=n) + 1j * rng.normal(size=n)
    a = block.z @ x
    b = matvec_fft(x)
    rel_mv = np.abs(a - b).max() / np.abs(a).max()
    rel_hh = (np.abs(hh @ (x[:n_h] / cell) - op.matvec(x[:n_h] / cell)).max()
              / np.abs(hh).max())

    print(f"{args.n}x{args.m} x 2 planes, {space.n_unknowns} horizontal unknowns, "
          f"{len(vias)} via elements")
    print(f"dense block {t_dense:.1f} s, two-plane tables {t_tab:.1f} s")
    print(f"horizontal block  rel {rel_hh:.2e}")
    print(f"full block matvec rel {rel_mv:.2e}")

    # one solve each way, same rhs
    rhs = a
    x_direct = np.linalg.solve(block.z, rhs)
    x_iter, iters, resid = bicgstab(matvec_fft, rhs, tol=1e-11, maxiter=4000)
    rel_sol = np.linalg.norm(x_iter - x_direct) / np.linalg.norm(x_direct)
    cond = np.linalg.cond(block.z)
    print(f"solve: BiCGStab {iters} iterations, residual {resid:.1e}, "
          f"solution rel {rel_sol:.2e}  (cond {cond:.1e})")

    # loaded solve, which is what a port actually is
    loads = np.zeros(n, dtype=complex)
    for old in (0, per):
        loads[block.index(block.n_horizontal + old)] = 50.0
    x_dense_l = np.linalg.solve(block.z + np.diag(loads), rhs)
    x_fft_l, info_l, res_l = solver.solve(rhs, loads=loads, tol=1e-11, maxiter=4000)
    rel_loaded = np.linalg.norm(x_fft_l - x_dense_l) / np.linalg.norm(x_dense_l)
    print(f"loaded solve (2 x 50 ohm), GMRES info {info_l}: residual {res_l:.1e}, "
          f"solution rel {rel_loaded:.2e}")

    # The matvec is the thing under test; the solution error is bounded by the
    # conditioning, so it is gated on the residual and reported, not tuned.
    ok = rel_mv < args.tol and resid < 1e-8 and rel_loaded < 1e-5

    # And the same operator against a block that never formed the dense
    # horizontal matrix.
    t0 = time.perf_counter()
    fast = assemble_block(space, vias, green, F, layer_z_m=z_of, n_z=11,
                          order=2, horizontal="fft")
    t_fast = time.perf_counter() - t0
    solver_fast = FFTPortSolver(fast, op, cell)
    b_fast = solver_fast.matvec(x)
    rel_fast = np.abs(a - b_fast).max() / np.abs(a).max()
    print(f"horizontal='fft' assembly {t_fast:.1f} s (z is None: {fast.z is None}), "
          f"matvec rel {rel_fast:.2e}")
    ok = ok and rel_fast < args.tol

    print(f"\n{'PASS' if ok else 'FAIL'}  (matvec < {args.tol:g}, residuals < 1e-8, "
          f"solution < 1e-5)")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
