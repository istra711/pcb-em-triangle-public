"""Two-terminal capacitance between the two halves of a via, by axisymmetric BEM.

The MoM drives a via with a *series* source, so the right electrostatic
comparison is not "the via at one volt against ground" but "the potential
difference between the two pieces the source separates".  With the source in the
middle of the via, the port current leaves one half and enters the other, and
the ground (annulus + bottom plane) is an isolated passive electrode, so its net
charge is zero:

    Q_A + Q_B = 0,   V_g = 0,   V_A - V_B = 1,   C = Q_A.

That is a three-terminal problem, so it needs the capacitance matrix rather than
one driven solve.  Two unit-potential solves give the columns; the constraint
above then fixes the ratio V_A : V_B.

Geometry (identical to tools/check_antipad_capacitance_mom.py):

    z = 0          free top of the via
    z = split      the series source
    z = 0.254 mm   annulus with a hole of radius b
    z = 0.512 mm   bottom plane (PEC in the MoM)
    via tip        z = 0.512 mm - gap, so the tip does not touch the plane
"""

from __future__ import annotations

import argparse
import sys

import numpy as np

try:
    from mom2d.axisym_bem import Surface, solve_capacitance
except ImportError:  # running from the project root with PYTHONPATH=src
    sys.path.insert(0, "src")
    from mom2d.axisym_bem import Surface, solve_capacitance

A = 0.25e-3          # via radius
Z_ANN = 0.254e-3     # middle ground plane
Z_BOT = 0.512e-3     # bottom PEC


def _post(z0, z1, n, potential):
    pts = [(0.0, z0), (A, z0), (A, z1), (0.0, z1)]
    dense = []
    for k in range(len(pts) - 1):
        p0, p1 = np.array(pts[k], dtype=float), np.array(pts[k + 1], dtype=float)
        for t in np.linspace(0.0, 1.0, n + 1)[:-1]:
            dense.append(p0 + (p1 - p0) * t)
    dense.append(np.array(pts[-1], dtype=float))
    return Surface(np.array(dense), potential=potential)


def _disc(r_in, r_out, z, n, potential):
    r = np.linspace(r_in, r_out, n + 1)
    return Surface(np.c_[r, np.full_like(r, z)], potential=potential)


def _charges(surfaces, per_segment):
    """Charge on each conductor, in the order given."""
    _, sigma, (mids, lens, owner) = solve_capacitance(
        surfaces, per_segment=per_segment)
    return np.bincount(owner, weights=sigma * 2.0 * np.pi * mids[:, 0] * lens)


def capacitance(z_split, gap, hole_r, r_out=1.0e-3, n=20, per_segment=1):
    """Vacuum C between the two halves of the via, with the grounds isolated.

    Vacuum only, deliberately.  The annulus is a conductor *between* two
    dielectric regions, so a single ``eps_r`` factor would be wrong for this
    geometry, and the layered version of this solve does not exist.  What the
    function is for is the refinement trend of a zero-width gap, which is a
    statement about geometry and needs no dielectric.
    """
    z_tip = Z_BOT - gap

    def geometry(v_lower, v_upper):
        return [_post(0.0, z_split, n, v_lower),
                _post(z_split, z_tip, n, v_upper),
                _disc(hole_r, r_out, Z_ANN, n, 0.0),
                _disc(0.0, r_out, Z_BOT, n, 0.0)]

    qa = _charges(geometry(1.0, 0.0), per_segment)
    qb = _charges(geometry(0.0, 1.0), per_segment)

    # C[i, j] = charge on i when V_j = 1 (others zero); rows A, B, annulus, bottom
    c = np.array([qa, qb]).T
    caa, cba = c[0, 0], c[1, 0]
    cab, cbb = c[0, 1], c[1, 1]

    # V_A = x, V_B = x - 1, and Q_A + Q_B = 0
    x = (cab + cbb) / (caa + 2.0 * cab + cbb)
    c_eff = caa * x + cab * (x - 1.0)
    return c_eff, (caa, cba, cab, cbb, x)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--hole-r", type=float, nargs="+", default=[0.625e-3])
    ap.add_argument("--gap", type=float, default=0.250e-3)
    ap.add_argument("--split", type=float, default=0.131e-3)
    ap.add_argument("--r-out", type=float, nargs="+", default=[1.0e-3])
    ap.add_argument("--n", type=int, default=20)
    args = ap.parse_args(argv)

    print(f"BEM two-terminal, via r {A*1e3:.3f} mm, tip {args.gap*1e3:.3f} mm "
          f"above the plane, source at z = {args.split*1e3:.3f} mm")
    print("hole/mm  r_out/mm   C_vac/fF    x=V_A")
    for b in args.hole_r:
        for ro in args.r_out:
            cv, (caa, cba, cab, cbb, x) = capacitance(
                args.split, args.gap, b, r_out=ro, n=args.n)
            print(f"{b*1e3:8.3f} {ro*1e3:9.3f} {cv*1e15:10.3f} {x:+9.5f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
