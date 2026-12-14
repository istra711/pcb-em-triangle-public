"""Step 1b of the accuracy plan: is the residual Z0 error mesh, and how fast does it fall?

The Gate 5 measurement reads 98.6 / 98.6 / 96.5 ohm at 2 / 4 / 8 cells per
substrate height.  A number that moves is not yet an error estimate; this script
fits

    Z0(h) = Z0(0) + c * h**p        h = T / cells

and reports the extrapolated value, the observed order ``p``, and whether the
extrapolation lands inside 0.5 % of Hammerstad.  That is the gate from Section
13.3 of the report: it decides whether the remaining 1.2 % is the last of the
mesh error or the first of a model error.

The fit is deliberately dumb: for each candidate order p on a fine grid, a
linear least-squares fit in (Z0(0), c) is exact, so the best p is the one with
the smallest residual.  No scipy, no nonlinear solver, nothing that can hide a
bad fit.

    $env:PYTHONPATH='src'
    python tools/check_z0_richardson.py                # 2/4/6/8, ~13 minutes
    python tools/check_z0_richardson.py --cells 4 6 8  # ~12 minutes

Cost is dominated by the 8-cell run (485 s); the 6-cell run is new here and is
what turns three points into a fit with a residual.
"""

from __future__ import annotations

import argparse
import sys
import time

import numpy as np

from mom2d.greens.layered import LayeredGreen
from mom2d.line import hammerstad_microstrip, line_parameters
from mom2d.stackup import Layer, Stackup

T = 0.8e-3          # substrate height
W = 0.4e-3          # strip width, w/h = 0.5
EPS_R = 4.4
FREQ = 1.0e8


def measure(green, cells: int, freq: float) -> tuple[float, float, float, float, float]:
    cell = T / cells
    ny = max(1, int(round(W / cell)))
    t0 = time.time()
    lt, ct, z0, ee = line_parameters(green, cell, ny, freq)
    return z0, lt, ct, ee, time.time() - t0


def fit_order(h: np.ndarray, y: np.ndarray) -> tuple[float, float, float, float]:
    """Best (p, y0, c, rms) for y = y0 + c h^p, p in [0.25, 4]."""
    best = None
    for p in np.linspace(0.25, 4.0, 1501):
        a = np.column_stack([np.ones_like(h), h ** p])
        coef, *_ = np.linalg.lstsq(a, y, rcond=None)
        resid = y - a @ coef
        rms = float(np.sqrt(np.mean(resid ** 2)))
        if best is None or rms < best[3]:
            best = (float(p), float(coef[0]), float(coef[1]), rms)
    return best


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--cells", type=int, nargs="+", default=[2, 4, 6, 8])
    ap.add_argument("--freq", type=float, default=FREQ)
    ap.add_argument("--tol", type=float, default=0.005,
                    help="gate on |Z0(0)/Hammerstad - 1| (default 0.5 %)")
    args = ap.parse_args(argv)

    green = LayeredGreen(Stackup((Layer("fr4", T, eps_r=EPS_R, tan_delta=0.0),)),
                         top="open", bottom="pec", top_eps_r=1.0)

    l_ham, z0_ham, ee_ham = hammerstad_microstrip(W, T, EPS_R)
    print(f"w/h = {W / T:.2f}, cell = h/{args.cells[0]} .. h/{args.cells[-1]}, "
          f"{args.freq / 1e6:.0f} MHz, Hammerstad Z0 = {z0_ham:.2f} ohm\n")
    print(f"{'cells/h':>7} {'cell/mm':>8} {'Z0/ohm':>9} {'dev/%':>7} "
          f"{'L/Ham':>7} {'C/Ham':>7} {'time/s':>7}")

    cells, z0s = [], []
    for n in args.cells:
        z0, lt, ct, ee, dt = measure(green, n, args.freq)
        cells.append(n)
        z0s.append(z0)
        lt_ham = l_ham
        c_ham = np.sqrt(ee_ham) / (z0_ham * 299792458.0)
        print(f"{n:7d} {T / n * 1e3:8.3f} {z0:9.2f} {100 * (z0 / z0_ham - 1):7.2f} "
              f"{lt / lt_ham:7.3f} {ct / c_ham:7.3f} {dt:7.1f}")

    if len(cells) < 3:
        print("\nneed at least three mesh sizes for an order estimate")
        return 1

    h = np.array([1.0 / n for n in cells])
    y = np.array(z0s)

    d = np.diff(y)
    monotone = bool(np.all(d < 0) or np.all(d > 0)) and len(d) > 0
    if not monotone:
        print("\nwarning: the sequence is not monotone in the mesh size.")
        print("A Richardson fit assumes one smooth error term; a step in the middle")
        print("means two regimes (or one bad point), and the extrapolation below is")
        print("reported for completeness, not as a verdict.")
        for n, dy in zip(cells[1:], d):
            print(f"  step to {n:2d} cells/height: {dy:+.3f} ohm")

    p, y0, c, rms = fit_order(h, y)

    dev = y0 / z0_ham - 1.0
    print("\nZ0(h) = Z0(0) + c h^p with")
    print(f"  Z0(0) = {y0:.3f} ohm   ({100 * dev:+.2f} % vs Hammerstad {z0_ham:.2f})")
    print(f"  p     = {p:.2f}         (second order would read 2.0)")
    print(f"  rms   = {rms:.3f} ohm  over {len(cells)} points")

    ok_order = p > 1.0 and monotone
    ok_gate = abs(dev) <= args.tol
    print(f"\ngate: |dev| <= {100 * args.tol:.1f} %  -> {'PASS' if ok_gate else 'FAIL'}")
    print(f"gate: p > 1 (the refinement converges) -> "
          f"{'PASS' if ok_order else 'FAIL'}")

    if ok_gate and ok_order:
        print("\nThe residual is discretisation and it extrapolates away.  Z0, L' and C'\n"
              "are certified at the mesh used for the gate; the port excess cannot be\n"
              "blamed on the mesh.  Step 2 of the plan follows.")
        return 0
    print("\nThe residual does not extrapolate cleanly.  Do not buy 20 cells/height yet:\n"
          "a model error would converge just as smoothly to the wrong limit.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
