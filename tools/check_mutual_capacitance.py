"""A third static solver: the mutual capacitance, from the field energy.

`tools/coupled_line.py` reads C from the charge that lands on each conductor
(the flux through a surface around it).  This reads the same matrix from the
energy,

    W = 1/2 V^T C V,

with a different grid, a different outer boundary (a closed box instead of an
open, stretched air column) and no shared code.  Three solves give the 2x2
matrix:

    C11 = 2 W(1,0)
    C22 = 2 W(0,1)
    C12 = W(1,1) - W(1,0) - W(0,1)

which follows from W(1,1) = 1/2 (C11 + 2 C12 + C22).  A second pass with
eps = 1 everywhere gives C_vac, hence the coupling coefficient

    k = C12 / sqrt(C11 C22)

The point is the disagreement it has to arbitrate: the charge-integration
reference gives k = -0.023 for two 3 mm strips, 2 mm apart, over a 0.508 mm
substrate, and the 2.5D solver's converged line port implies about -0.003, a
factor of eight.  Two converged codes cannot both be right.

Measured 2026-11-04.  It **did** arbitrate, and the answer was that the charge
reference was wrong:

    w 3.00 mm, gap 2.00 mm, b 0.508 mm, h2 0.254 mm, eps 3.66
      dx/um  dz/um       C11       C22       C12        k   C12_vac    k_vac
      125.0   63.5    243.11    463.43    -2.193 -0.00653    -2.338 -0.02274
       62.5   31.8    240.96    458.54    -2.121 -0.00638    -2.280 -0.02236

Converged, one strip is 238.4 pF/m against Hammerstad's 236.2 (0.9 %), and C12
is -2.10 against -2.11 from the charge integral *once that integral is fixed*:
`coupled_line.face()` read the permittivity at the interface node instead of at
the face and over-counted C12 by 4x.  See docs/adr/0012-cg-fft.md.

The 2026-11-04 morning run of this file compared against `tools/cross_section_2d.py`
at its default `n = 60`, which is itself 6.5 % low for a strip this wide
(w/h = 5.9; n = 120 gives 229.2, n = 240 converges to 236).  The selftest now
gates on Hammerstad, which is the analytic value both codes should meet.

    $env:PYTHONPATH='src'
    python tools/check_mutual_capacitance.py
    python tools/check_mutual_capacitance.py --dx 0.0625e-3
    python tools/check_mutual_capacitance.py --selftest
"""

from __future__ import annotations

import argparse

import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as spla

EPS0 = 8.8541878128e-12


def _grid(w, gap, b, dx, dz_sub, h_air, x_margin):
    """Ascending node coordinates: air column, then the substrate."""
    n_sub = int(round(b / dz_sub))
    z_sub = np.linspace(0.0, b, n_sub + 1)
    dz_air = dx
    fine = np.arange(1, int(round(2.0 * b / dz_air)) + 2) * dz_air
    fine = fine[fine <= 2.0 * b + 1e-12]
    step = 2.0 * b
    coarse = 2.0 * b + np.arange(1, 200) * step
    coarse = coarse[coarse < h_air - 1e-12]
    z_air = np.concatenate([-coarse[::-1], -fine[::-1]])   # -h_air .. -dx
    z = np.concatenate([z_air, [0.0], z_sub[1:]])
    half = 0.5 * (2 * w + gap) + x_margin
    nx = int(round(2 * half / dx)) + 1
    x = np.linspace(-half, half, nx)
    return x, z


def _solve(x, z, b, h2, w, gap, eps_r, v1, v2):
    """Node potentials and the stiffness matrix.

    Returns ``(phi, S)`` with ``phi`` the full solution and ``S`` the finite
    volume stiffness (``S phi`` is minus the flux out of each node).  The
    energy is then ``-(1/2) eps0 phi^T S phi`` exactly, not an integral over
    cell corners: at the solution the free rows of ``S`` vanish, so the sum
    collapses to ``sum(phi_k q_k)`` over the Dirichlet nodes.
    """
    nx, nz = len(x), len(z)
    n = nx * nz
    idx = lambda i, j: j * nx + i
    phi = np.zeros(n)
    fixed = np.zeros(n, dtype=bool)

    x1, x2 = -0.5 * gap - 0.5 * w, 0.5 * gap + 0.5 * w
    j0 = int(np.argmin(np.abs(z)))
    j2 = int(np.argmin(np.abs(z - h2)))
    for i, xi in enumerate(x):
        if abs(xi - x1) <= 0.5 * w + 1e-12:
            phi[idx(i, j0)] = v1
            fixed[idx(i, j0)] = True
        if abs(xi - x2) <= 0.5 * w + 1e-12:
            phi[idx(i, j2)] = v2
            fixed[idx(i, j2)] = True
    for i in range(nx):
        phi[idx(i, nz - 1)] = 0.0
        fixed[idx(i, nz - 1)] = True
        phi[idx(i, 0)] = 0.0
        fixed[idx(i, 0)] = True
    for j in range(nz):
        for i in (0, nx - 1):
            phi[idx(i, j)] = 0.0
            fixed[idx(i, j)] = True

    s_r, s_c, s_v = [], [], []       # stiffness, every interior node
    a_r, a_c, a_v = [], [], []       # solve matrix, Dirichlet rows replaced
    rhs = np.zeros(n)
    for k in np.nonzero(fixed)[0]:
        a_r.append(int(k)); a_c.append(int(k)); a_v.append(1.0)
        rhs[k] = phi[k]
    for j in range(1, nz - 1):
        for i in range(1, nx - 1):
            k = idx(i, j)
            dxc = 0.5 * (x[i + 1] - x[i - 1])
            def eps_at(zz):
                return eps_r if 0.0 < zz < b else 1.0
            # horizontal conduction runs through both halves of the control
            # volume, air above the interface and dielectric below, in
            # parallel.  Using the node's own region here puts a one-cell
            # dielectric film in the air and inflated C by 12 %.
            g_h = (eps_at(0.5 * (z[j] + z[j + 1])) * 0.5 * (z[j + 1] - z[j])
                   + eps_at(0.5 * (z[j - 1] + z[j])) * 0.5 * (z[j] - z[j - 1]))
            a_e = g_h / (x[i + 1] - x[i])
            a_w = g_h / (x[i] - x[i - 1])
            a_n = eps_at(0.5 * (z[j] + z[j + 1])) * dxc / (z[j + 1] - z[j])
            a_s = eps_at(0.5 * (z[j - 1] + z[j])) * dxc / (z[j] - z[j - 1])
            cols = [k, idx(i + 1, j), idx(i - 1, j),
                    idx(i, j + 1), idx(i, j - 1)]
            vals = [-(a_e + a_w + a_n + a_s), a_e, a_w, a_n, a_s]
            s_r.extend([k] * 5); s_c.extend(cols); s_v.extend(vals)
            if not fixed[k]:
                a_r.extend([k] * 5); a_c.extend(cols); a_v.extend(vals)
    S = sp.csr_matrix((s_v, (s_r, s_c)), shape=(n, n))
    A = sp.csr_matrix((a_v, (a_r, a_c)), shape=(n, n))
    return spla.spsolve(A.tocsc(), rhs), S


def _energy(phi, S):
    """(1/2) eps0 INT eps |grad phi|^2 dA, from the discrete stiffness."""
    return -0.5 * EPS0 * float(phi @ (S @ phi))


def capacitance_matrix(w, b, h2, sep, eps_r, *, dx=0.125e-3, dz_sub=None,
                       h_air=12e-3, x_margin=12e-3):
    gap = sep - w
    dz_sub = dz_sub if dz_sub is not None else b / 8.0
    x, z = _grid(w, gap, b, dx, dz_sub, h_air, x_margin)

    def pair(er):
        w10 = _energy(*_solve(x, z, b, h2, w, gap, er, 1.0, 0.0))
        w01 = _energy(*_solve(x, z, b, h2, w, gap, er, 0.0, 1.0))
        w11 = _energy(*_solve(x, z, b, h2, w, gap, er, 1.0, 1.0))
        c = np.array([[2.0 * w10, w11 - w10 - w01],
                      [w11 - w10 - w01, 2.0 * w01]])
        return c

    return pair(eps_r), pair(1.0)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--w", type=float, default=3e-3)
    ap.add_argument("--sep", type=float, default=5e-3, help="centre to centre")
    ap.add_argument("--b", type=float, default=0.508e-3)
    ap.add_argument("--h2", type=float, default=0.254e-3)
    ap.add_argument("--eps", type=float, default=3.66)
    ap.add_argument("--dx", type=float, default=0.125e-3)
    ap.add_argument("--dz", type=float, default=None)
    ap.add_argument("--selftest", action="store_true",
                    help="compare a single strip with tools/cross_section_2d.py")
    args = ap.parse_args(argv)

    if args.selftest:
        import os
        import sys
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        from cross_section_2d import solve_capacitance, hammerstad
        want, z0, ee = hammerstad(args.w, args.b, args.eps)
        c, _ = capacitance_matrix(args.w, args.b, args.h2, 40e-3, args.eps,
                                  dx=args.dx / 4, dz_sub=args.b / 32)
        got = c[0, 0]
        err = abs(got - want) / want
        ref = solve_capacitance(args.w, args.b, args.eps)   # its default n = 60
        print(f"single strip: energy {got*1e12:.2f} pF/m, "
              f"Hammerstad {want*1e12:.2f} pF/m, error {err*100:.1f} %")
        print(f"  cross_section_2d at its default n=60: {ref*1e12:.2f} pF/m "
              f"({(ref/want-1)*100:+.1f} % vs Hammerstad; it needs n>=240 here)")
        print("PASS: within 2 % of Hammerstad" if err <= 0.02 else "FAIL")
        return 0 if err <= 0.02 else 1

    print(f"w {args.w*1e3:.2f} mm, gap {(args.sep-args.w)*1e3:.2f} mm, "
          f"b {args.b*1e3:.3f} mm, h2 {args.h2*1e3:.3f} mm, eps {args.eps}")
    print(f"{'dx/um':>7}{'dz/um':>7}{'C11':>10}{'C22':>10}{'C12':>10}{'k':>9}"
          f"{'C12_vac':>10}{'k_vac':>9}")
    for scale in (1.0, 0.5):
        dx = args.dx * scale
        dz = (args.dz or args.b / 8.0) * scale
        c, vac = capacitance_matrix(args.w, args.b, args.h2, args.sep,
                                    args.eps, dx=dx, dz_sub=dz)
        k = c[0, 1] / np.sqrt(c[0, 0] * c[1, 1])
        kv = vac[0, 1] / np.sqrt(vac[0, 0] * vac[1, 1])
        print(f"{dx*1e6:7.1f}{dz*1e6:7.1f}{c[0,0]*1e12:10.2f}{c[1,1]*1e12:10.2f}"
              f"{c[0,1]*1e12:10.3f}{k:9.5f}{vac[0,1]*1e12:10.3f}{kv:9.5f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
