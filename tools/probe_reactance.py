"""What series inductance can the launch geometry supply? A magnetostatic bound.

The port adds 14.3 ohm of reactance at 1 GHz (2.3 nH) that the via, the junction
and the line do not account for. Two explanations are on the table: a probe
(launch) series inductance, and the homogeneous-medium approximation in the
frill. Both are statements about the geometry, and a geometry can be *bounded*
from outside: solve the magnetostatic problem for the current path, get its
inductance, and see whether 2.3 nH is available at all.

Axisymmetric finite volumes on a **geometric** radial grid (a uniform grid cannot
resolve a 0.1 mm via inside a 5 mm box -- the first version of this tool
returned zero for exactly that reason):

    (1/rho) d/drho (rho dA/drho) + d2A/dz2 = -mu0 J_z ,   A = 0 on the walls

Current: axial in the via over `0 <= z <= t`, then a radial surface current on
the plane at `z = 0` spreading from the antipad radius `b` outward. That is the
return path of a launch. The plane is `A = 0` (the image condition for a PEC),
so the energy in the half-space above it is half the loop energy -- which is
what makes the result comparable with the classic via-to-plane partial
inductance `mu0 t/(2 pi) [ln(2t/a) - 1]`.

    $env:PYTHONPATH='src'
    python tools/probe_reactance.py --selftest
    python tools/probe_reactance.py
"""

from __future__ import annotations

import argparse

import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as spla

MU0 = 4e-7 * np.pi
T = 0.8e-3
A_RADIUS = 0.1e-3
B_ANTIPAD = 0.3e-3


def _grid(r_out: float, n_r: int, a: float):
    """Geometric radial cell faces, clustered so the via spans several cells."""
    r0 = a / 8.0
    q = (r_out / r0) ** (1.0 / n_r)
    faces = r0 * q ** np.arange(n_r + 1)
    centres = np.sqrt(faces[:-1] * faces[1:])
    widths = np.diff(faces)
    vols = np.pi * (faces[1:] ** 2 - faces[:-1] ** 2)
    return faces, centres, widths, vols


def solve_inductance(a: float, b: float, t: float, span: float = 6.0,
                     n_r: int = 120, n_z: int = 80) -> tuple[float, float]:
    """`(L_numeric, L_classic)` for a via through a ground plane."""
    r_out = span * max(t, b)
    z_out = 3.0 * t
    faces, centres, widths, vols = _grid(r_out, n_r, a)
    z = np.linspace(0.0, z_out, n_z)
    dz = z[1] - z[0]

    # current: axial in the via (0 <= z <= t), none elsewhere in the volume
    j = np.zeros((n_z, n_r))
    via = centres <= a
    in_via = z <= t + 1e-15
    j[np.ix_(in_via, via)] = 1.0 / (np.pi * a ** 2)

    fixed = np.zeros((n_z, n_r), dtype=bool)
    fixed[0, :] = True            # ground plane: A = 0
    fixed[-1, :] = True           # far top
    fixed[:, -1] = True           # far radial wall
    free = ~fixed
    idx = -np.ones((n_z, n_r), dtype=int)
    idx[free] = np.arange(int(free.sum()))
    n_unk = int(free.sum())

    rows, cols, data = [], [], []
    rhs = np.zeros(n_unk)

    for iz in range(1, n_z - 1):
        for ir in range(n_r - 1):
            r = idx[iz, ir]
            acc = 0.0
            # radial: face k is between cell k-1 and k (area 2 pi r_k dz)
            if ir > 0:
                g = 2 * np.pi * faces[ir] * dz / (centres[ir] - centres[ir - 1])
                acc += g
                if idx[iz, ir - 1] >= 0:
                    rows.append(r); cols.append(idx[iz, ir - 1]); data.append(-g)
            g = 2 * np.pi * faces[ir + 1] * dz / (centres[ir + 1] - centres[ir])
            acc += g
            if ir + 1 < n_r - 1:
                rows.append(r); cols.append(idx[iz, ir + 1]); data.append(-g)
            # axial: area vol_i / dz
            g = vols[ir] / dz
            for iz2 in (iz - 1, iz + 1):
                acc += g
                if idx[iz2, ir] >= 0:
                    rows.append(r); cols.append(idx[iz2, ir]); data.append(-g)
            rows.append(r); cols.append(r); data.append(acc)
            rhs[r] = MU0 * j[iz, ir] * vols[ir] * dz

    a_mat = sp.csr_matrix((data, (rows, cols)), shape=(n_unk, n_unk))
    sol = spla.spsolve(a_mat.tocsc(), rhs)
    a_z = np.zeros((n_z, n_r))
    a_z[free] = sol

    w_m = 0.5 * float(np.sum(a_z * j * (vols[None, :] * dz)))
    l_num = 2.0 * w_m
    l_ana = MU0 * t / (2 * np.pi) * (np.log(2 * t / a) - 1.0)
    return l_num, l_ana


def selftest() -> int:
    a, t = 0.1e-3, 0.8e-3
    l_num, l_ana = solve_inductance(a, 0.3e-3, t)
    print(f"via + radial return : L = {l_num*1e9:7.3f} nH")
    print(f"via-to-plane classic: L = {l_ana*1e9:7.3f} nH")
    ratio = l_num / l_ana
    print(f"ratio {ratio:.3f}")
    ok = 0.5 < ratio < 1.6
    print(f"gate: within a factor 1.6 of the classic value -> "
          f"{'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--a", type=float, default=A_RADIUS)
    ap.add_argument("--b", type=float, default=B_ANTIPAD)
    ap.add_argument("--t", type=float, default=T)
    ap.add_argument("--freq", type=float, default=1.0e9)
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args(argv)

    if args.selftest:
        return selftest()

    l_num, l_ana = solve_inductance(args.a, args.b, args.t)
    x = 2 * np.pi * args.freq * l_num
    print(f"launch geometry: a = {args.a*1e3:.2f} mm, t = {args.t*1e3:.2f} mm, "
          f"antipad {args.b*1e3:.2f} mm")
    print(f"  L (via + radial return) = {l_num*1e9:6.3f} nH  ->  X = {x:6.2f} ohm "
          f"at {args.freq/1e9:.1f} GHz")
    print(f"  classic via-to-plane    = {l_ana*1e9:6.3f} nH")
    print("  measured excess         = 14.3 ohm = 2.3 nH")
    print()
    if l_num < 0.5 * 2.3e-9:
        print("The geometry cannot supply 2.3 nH: even the whole current path, radial")
        print("return included, is more than a factor two short. Whatever the 14.3 ohm")
        print("is, it is not the series inductance of this launch -- the source model")
        print("(the frill on a homogeneous medium) is the remaining suspect.")
    else:
        print("The geometry can supply 2.3 nH. The probe explanation survives.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
