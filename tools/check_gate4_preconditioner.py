"""Gate 4: preconditioner benefit on a large irregular layout.

Benchmark geometry: a 40 mm x 0.4 mm microstrip with a 10 mm open stub attached
at x = 15 mm (two rectangles: a non-rectangular / irregular metal mask), 0.1 mm
cells, 0.8 mm substrate, eps_r = 4.4, 1 GHz.  The grid is 440 x 201 cells and
the masked FFT operator has 3496 unknowns.  A deterministic complex random RHS
is used so the test measures the iterative solver, not a port model.

Compared:
  * restarted GMRES (restart 200) without a preconditioner;
  * the same GMRES with the mask-aware overlapping Schwarz preconditioner
    (``mom2d.schwarz.SchwarzPreconditioner``, 48-cell tiles, 10-cell overlap,
    RAS weights, local dense LU per tile from the offset kernels).

Gate: the preconditioned solve converges to 1e-6 in at least 2x fewer
iterations than the unpreconditioned solve (or, if the plain solve does not
converge within ``--maxiter``, in at most half the capped iteration budget).

    $env:PYTHONPATH='src'
    python tools/check_gate4_preconditioner.py
    python tools/check_gate4_preconditioner.py --out validation/gate4/schwarz_benchmark.json
"""

from __future__ import annotations

import argparse
import datetime as _dt
import json
import pathlib
import platform
import sys
import time

import numpy as np
from scipy.sparse.linalg import LinearOperator, gmres

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from mom2d.basis import RooftopSpace  # noqa: E402
from mom2d.fft import FFTOperator, build_tables  # noqa: E402
from mom2d.geometry import BBox, GridSpec, rasterize, rect  # noqa: E402
from mom2d.greens.layered import LayeredGreen  # noqa: E402
from mom2d.schwarz import SchwarzPreconditioner  # noqa: E402
from mom2d.stackup import Layer, Stackup  # noqa: E402


def make_benchmark(cell_mm: float, length_mm: float, width_mm: float,
                   stub_mm: float, stub_x_mm: float, margin_mm: float,
                   height_mm: float, eps_r: float):
    cell = cell_mm * 1e-3
    grid = GridSpec(
        cell,
        BBox(-margin_mm * 1e-3, -margin_mm * 1e-3,
             (length_mm + margin_mm) * 1e-3,
             (16.0 + margin_mm) * 1e-3))
    y0 = 2.0e-3
    rects = [
        rect(0.0, y0, length_mm * 1e-3, y0 + width_mm * 1e-3),
        rect(stub_x_mm * 1e-3, y0 + width_mm * 1e-3,
             (stub_x_mm + width_mm) * 1e-3,
             y0 + width_mm * 1e-3 + stub_mm * 1e-3),
    ]
    cells = rasterize(rects, grid)
    space = RooftopSpace(cells)
    green = LayeredGreen(
        Stackup((Layer("d", height_mm * 1e-3, eps_r=eps_r),)),
        top="open", bottom="pec")
    return grid, space, green


def run_gmres(matvec, rhs, tol, maxiter, restart, precond=None):
    n = rhs.size
    a = LinearOperator((n, n), matvec=matvec, dtype=complex)
    m = (None if precond is None
         else LinearOperator((n, n), matvec=precond.solve, dtype=complex))
    count = [0]

    def callback(_):
        count[0] += 1

    t0 = time.perf_counter()
    x, info = gmres(a, rhs, rtol=tol, atol=0.0, restart=restart,
                    maxiter=max(1, (int(maxiter) + restart - 1) // restart),
                    M=m, callback=callback, callback_type="pr_norm")
    elapsed = time.perf_counter() - t0
    residual = float(np.linalg.norm(matvec(x) - rhs) / np.linalg.norm(rhs))
    return {
        "iterations": int(count[0]),
        "time_s": float(elapsed),
        "info": int(info),
        "residual": residual,
        "converged": bool(residual <= tol),
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--cell-mm", type=float, default=0.1)
    ap.add_argument("--length-mm", type=float, default=40.0)
    ap.add_argument("--width-mm", type=float, default=0.4)
    ap.add_argument("--stub-mm", type=float, default=10.0)
    ap.add_argument("--stub-x-mm", type=float, default=15.0)
    ap.add_argument("--margin-mm", type=float, default=2.0)
    ap.add_argument("--height-mm", type=float, default=0.8)
    ap.add_argument("--eps-r", type=float, default=4.4)
    ap.add_argument("--freq", type=float, default=1e9)
    ap.add_argument("--tol", type=float, default=1e-6)
    ap.add_argument("--maxiter", type=int, default=600)
    ap.add_argument("--restart", type=int, default=200)
    ap.add_argument("--tile", type=int, default=48)
    ap.add_argument("--overlap", type=int, default=10)
    ap.add_argument("--max-patch", type=int, default=1200)
    ap.add_argument("--seed", type=int, default=3)
    ap.add_argument("--out", type=pathlib.Path, default=None)
    args = ap.parse_args(argv)

    grid, space, green = make_benchmark(
        args.cell_mm, args.length_mm, args.width_mm, args.stub_mm,
        args.stub_x_mm, args.margin_mm, args.height_mm, args.eps_r)
    print(f"irregular stub-notch layout: cell={args.cell_mm} mm, "
          f"grid={grid.nx}x{grid.ny}, unknowns={space.n_unknowns}, "
          f"f={args.freq/1e9:g} GHz")
    t0 = time.perf_counter()
    tables = build_tables(grid, green, args.freq)
    table_s = time.perf_counter() - t0
    op = FFTOperator(tables, space, args.freq)
    n = space.n_unknowns
    rng = np.random.default_rng(args.seed)
    rhs = (rng.standard_normal(n) + 1j * rng.standard_normal(n))
    t0 = time.perf_counter()
    for _ in range(3):
        op.matvec(rhs)
    matvec_s = (time.perf_counter() - t0) / 3.0
    print(f"tables {table_s:.2f} s, matvec {matvec_s*1e3:.1f} ms")

    plain = run_gmres(op.matvec, rhs, args.tol, args.maxiter, args.restart)
    pre = SchwarzPreconditioner.from_operator(
        op, tile_cells=args.tile, overlap_cells=args.overlap,
        max_patch_unknowns=args.max_patch)
    pre_run = run_gmres(op.matvec, rhs, args.tol, args.maxiter, args.restart,
                        precond=pre)
    stats = pre.stats()

    if plain["converged"]:
        reduction = plain["iterations"] / max(pre_run["iterations"], 1)
        reduction_text = f"{reduction:.1f}x"
        sufficient = (pre_run["converged"]
                      and 2 * pre_run["iterations"] <= plain["iterations"])
    else:
        reduction = args.maxiter / max(pre_run["iterations"], 1)
        reduction_text = f">={reduction:.1f}x (plain capped at {args.maxiter})"
        sufficient = (pre_run["converged"]
                      and 2 * pre_run["iterations"] <= args.maxiter)

    print(f"\n{'variant':24s} {'iterations':>10} {'time/s':>9} "
          f"{'residual':>10}  converged")
    print(f"{'none':24s} {plain['iterations']:10d} {plain['time_s']:9.2f} "
          f"{plain['residual']:10.2e}  {plain['converged']}")
    print(f"{'Schwarz RAS':24s} {pre_run['iterations']:10d} "
          f"{pre_run['time_s']:9.2f} {pre_run['residual']:10.2e}  "
          f"{pre_run['converged']}")
    print(f"\npatches: {stats['n_patches']} (sizes {stats['min_patch']}.."
          f"{stats['max_patch']}), build {stats['build_seconds']:.2f} s")
    print(f"iteration reduction: {reduction_text}")
    ok = bool(pre_run["converged"] and sufficient)
    print(f"\ngate >= 2x fewer iterations -> {'PASS' if ok else 'FAIL'}")

    if args.out is not None:
        payload = {
            "generated": _dt.datetime.now().isoformat(timespec="seconds"),
            "host": {
                "platform": platform.platform(),
                "python": platform.python_version(),
                "numpy": np.__version__,
            },
            "benchmark": {
                "description": "40 mm x 0.4 mm microstrip with 10 mm open "
                               "stub at x=15 mm (irregular mask)",
                "cell_mm": args.cell_mm,
                "grid": [grid.nx, grid.ny],
                "unknowns": n,
                "frequency_hz": args.freq,
                "height_mm": args.height_mm,
                "eps_r": args.eps_r,
                "seed": args.seed,
                "tol": args.tol,
                "maxiter": args.maxiter,
                "restart": args.restart,
                "table_seconds": table_s,
                "matvec_seconds": matvec_s,
            },
            "preconditioner": {
                "method": "overlapping Schwarz RAS",
                "tile_cells": args.tile,
                "overlap_cells": args.overlap,
                "max_patch_unknowns": args.max_patch,
                **stats,
            },
            "none": plain,
            "schwarz_ras": pre_run,
            "iteration_reduction": reduction,
            "plain_converged": plain["converged"],
            "pass": ok,
        }
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        print(f"wrote {args.out}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
