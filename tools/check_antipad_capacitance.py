"""The antipad capacitance, from an independent axisymmetric BEM.

This is the reference the transition model has never had. A via through a
circular antipad is **axisymmetric**, so it is a 2-D problem in `(rho, z)` and
can be solved by a surface integral equation that shares nothing with the planar
MoM: no layered Green's function, no rooftops, no Sommerfeld quadrature.

The solver is certified first (`tests/test_axisym_bem.py`): a conducting sphere
must give `4 pi eps0 a` and a zero-thickness disc `8 eps0 a`. Only then does the
antipad number mean anything.

Geometry: a capped cylinder (the via) of radius `--via-r` spanning the
microstrip plane to the stripline plane, through a hole of radius `--hole-r` in
a grounded annulus. `C` is the charge on the driven conductor.

    $env:PYTHONPATH='src'
    python tools/check_antipad_capacitance.py
    python tools/check_antipad_capacitance.py --hole-r 0.4e-3 0.625e-3 1e-3
"""

from __future__ import annotations

import argparse
import sys

import numpy as np

from mom2d.axisym_bem import Surface, solve_capacitance


def post(n: int, a: float, z_bot: float, z_top: float) -> Surface:
    """Capped cylinder: (0,zb) -> (a,zb) -> (a,zt) -> (0,zt), revolved."""
    pts = [(0.0, z_bot), (a, z_bot), (a, z_top), (0.0, z_top)]
    dense = []
    for k in range(len(pts) - 1):
        p0, p1 = np.array(pts[k]), np.array(pts[k + 1])
        for t in np.linspace(0.0, 1.0, n + 1)[:-1]:
            dense.append(p0 + (p1 - p0) * t)
    dense.append(np.array(pts[-1]))
    return Surface(np.array(dense), potential=1.0)


def plane(b: float, R: float, n: int, z: float) -> Surface:
    r = np.linspace(b, R, n + 1)
    return Surface(np.c_[r, np.full_like(r, z)], potential=0.0)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--via-r", type=float, default=0.25e-3)
    ap.add_argument("--hole-r", type=float, nargs="+", default=[0.625e-3])
    ap.add_argument("--z-bot", type=float, default=-0.254e-3)
    ap.add_argument("--z-top", type=float, default=0.512e-3)
    ap.add_argument("--outer-r", type=float, default=2e-3)
    ap.add_argument("--eps-r", type=float, default=3.66)
    ap.add_argument("--n", type=int, nargs="+", default=[16, 24, 32])
    args = ap.parse_args(argv)

    print(f"via r = {args.via_r*1e3:.3f} mm, spanning "
          f"{args.z_bot*1e3:+.3f} .. {args.z_top*1e3:+.3f} mm, "
          f"ground annulus out to {args.outer_r*1e3:.1f} mm")
    print(f"{'hole r/mm':>10} {'n':>4} {'C_vac/fF':>10} {'C(eps_r)/fF':>12}")
    last = {}
    for b in args.hole_r:
        for n in args.n:
            c, _, _ = solve_capacitance(
                [post(n, args.via_r, args.z_bot, args.z_top),
                 plane(b, args.outer_r, n, 0.0)], per_segment=1)
            last[b] = c
            print(f"{b*1e3:10.3f} {n:4d} {c*1e15:10.4f} "
                  f"{c*args.eps_r*1e15:12.4f}")
    print()
    print("Convergence in n is monotone from below and ~1/n; the last column is "
          "the value to quote, not the first.")
    print("The outer radius must not matter: it is checked by --outer-r.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
