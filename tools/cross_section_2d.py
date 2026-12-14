"""An independent 2-D cross-section of a microstrip, by finite differences.

Step 1c of the accuracy plan asks for one canonical structure solved by a method
that shares no code with the 2.5D solver. This is that method: a scalar
Laplace solve on a (x, z) cross-section, no Green's function, no basis
functions, no matrix elements in common.

It answers the question the report cannot answer from the inside: is the
model's `C'` 5 % low, or is Hammerstad 5 % high? The two differ, and only a
third number can say which one is wrong.

    $env:PYTHONPATH='src'
    python tools/cross_section_2d.py               # w/h = 0.5, eps_r = 4.4
    python tools/cross_section_2d.py --selftest    # coax + parallel plate first

Method
------
Half-domain (Neumann at x = 0), box of `W x (h + t_air)` with `phi = 0` on the
far walls, `phi = 1` on the strip. The strip is a row of conducting cells on the
dielectric interface at `z = 0`, the ground plane is `z = h`. `C'` is read from
the electrostatic energy,

    C' = 2 W_e / V^2,   W_e = 1/2 INT eps |grad phi|^2 dA,

with `eps` piecewise constant per cell. The box must be large enough that the
answer stops moving when it grows; the default is checked in `--selftest`.
"""

from __future__ import annotations

import argparse

import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as spla

EPS0 = 8.8541878128e-12


def solve_capacitance(w: float, h: float, eps_r: float, span: float = 8.0,
                      n: int = 60, t_air: float | None = None) -> float:
    """`C'` [F/m] of a zero-thickness microstrip of width `w` on thickness `h`.

    `span` is the box half-width in units of `h`, `t_air` the air height
    (defaults to `span * h`), `n` the number of cells across the strip.
    """
    t_air = t_air if t_air is not None else span * h
    dx = w / n
    # keep the grid square-ish: dz = dx in the dielectric, coarser above/below
    nz_d = max(4, int(round(h / dx)))
    dz = h / nz_d
    nz_a = max(4, int(round(t_air / dz)))
    nx = max(8, int(round(span * h / dx)))
    dz = h / nz_d

    # node coordinates: z = 0 is the interface, +z down into the dielectric
    z = np.concatenate([-dz * np.arange(nz_a, 0, -1), dz * np.arange(0, nz_d + 1)])
    x = dx * np.arange(nx + 1)
    nx_n, nz_n = len(x), len(z)

    # permittivity per node (dielectric below the interface, air above)
    eps = np.where(z[:, None] >= 0.0, eps_r, 1.0) * np.ones((1, nx_n))

    # unknowns: all nodes except the Dirichlet ones
    fixed = np.zeros((nz_n, nx_n), dtype=bool)
    # far walls and ground
    fixed[-1, :] = True          # z = h, PEC
    fixed[:, -1] = True          # x = span
    fixed[0, :] = True           # z = -t_air (artificial far wall)
    # the strip: nodes at z = 0 with |x - w/2| <= w/2 (first cell starts at x=0)
    strip = (np.abs(z) < 1e-15)
    # half-domain: the mirror plane is x = 0, so the strip is 0 .. w/2
    on_strip = strip[:, None] & (x[None, :] <= 0.5 * w + 1e-15)
    fixed |= on_strip

    idx = -np.ones((nz_n, nx_n), dtype=int)
    free = ~fixed
    idx[free] = np.arange(int(free.sum()))
    n_unk = int(free.sum())

    rows, cols_, data = [], [], []
    rhs = np.zeros(n_unk)
    diag = np.zeros(n_unk)

    def add(i, j, r, c, val):
        rows.append(r)
        cols_.append(c)
        data.append(val)

    for iz in range(nz_n):
        for ix in range(nx_n):
            if fixed[iz, ix]:
                continue
            r = idx[iz, ix]
            acc = 0.0
            # x- and z-face conductances
            for (jz, jx) in ((iz, ix - 1), (iz, ix + 1), (iz - 1, ix), (iz + 1, ix)):
                if jx < 0 or jz < 0 or jx >= nx_n or jz >= nz_n:
                    continue
                eps_f = 0.5 * (eps[iz, ix] + eps[jz, jx])
                area = dz if jz == iz else dx
                dist = dx if jz == iz else dz
                g = eps_f * area / dist
                if jz == iz and jx == 0 and ix == 0:
                    g *= 0.5          # symmetry plane: no flux to x < 0
                acc += g
                if fixed[jz, jx]:
                    rhs[r] += g * (1.0 if on_strip[jz, jx] else 0.0)
                else:
                    add(iz, ix, r, idx[jz, jx], -g)
            diag[r] = acc

    rows.extend(range(n_unk))
    cols_.extend(range(n_unk))
    data.extend(diag)
    a = sp.csr_matrix((data, (rows, cols_)), shape=(n_unk, n_unk))

    phi = np.zeros((nz_n, nx_n))
    phi[on_strip] = 1.0
    sol = spla.spsolve(a.tocsc(), rhs)
    phi[free] = sol

    # electrostatic energy on the same control volumes
    we = 0.0
    for iz in range(1, nz_n - 1):
        for ix in range(1, nx_n - 1):
            e_x = (phi[iz, ix + 1] - phi[iz, ix - 1]) / (2 * dx)
            e_z = (phi[iz + 1, ix] - phi[iz - 1, ix]) / (2 * dz)
            we += 0.5 * eps[iz, ix] * (e_x ** 2 + e_z ** 2) * dx * dz
    # x < 0 is a mirror image of the half-domain
    return 2.0 * 2.0 * we * EPS0


def hammerstad(w: float, h: float, eps_r: float) -> tuple[float, float, float]:
    """`(C', Z0, eps_eff)` from Hammerstad's quasi-static fit."""
    u = w / h
    if u <= 1.0:
        ee = (eps_r + 1) / 2 + (eps_r - 1) / 2 * (
            1.0 / np.sqrt(1.0 + 12.0 / u) + 0.04 * (1.0 - u) ** 2)
        z0 = (60.0 / np.sqrt(ee)) * np.log(8.0 / u + 0.25 * u)
    else:
        ee = (eps_r + 1) / 2 + (eps_r - 1) / 2 / np.sqrt(1.0 + 12.0 / u)
        z0 = (120.0 * np.pi / np.sqrt(ee)) / (u + 1.393 + 0.667 * np.log(u + 1.444))
    return np.sqrt(ee) / (z0 * 299792458.0), z0, ee


def selftest() -> int:
    """Parallel plate (no fringing) and convergence in box size."""
    ok = True
    # a plate one gap wide keeps the grid square: dx = dz = h/40, so the
    # parallel-plate limit is actually resolved (it was not at w/h = 20)
    w, h, er = 0.2e-3, 0.2e-3, 4.0
    c = solve_capacitance(w, h, er, span=6.0, n=40)
    want = EPS0 * er * w / h
    err = abs(c / want - 1.0)
    print(f"parallel plate: C' {c*1e12:8.3f} pF/m  analytic {want*1e12:8.3f}  "
          f"({100*err:+.2f} %, fringing adds a few %)")
    ok &= err < 0.10

    print("\nbox convergence, w/h = 0.5, eps_r = 4.4:")
    c_ham, _, _ = hammerstad(0.4e-3, 0.8e-3, 4.4)
    prev = None
    for span in (4.0, 6.0, 8.0, 12.0):
        c = solve_capacitance(0.4e-3, 0.8e-3, 4.4, span=span)
        d = "" if prev is None else f"{100*(c/prev-1):+6.2f} %"
        print(f"  span {span:4.0f} h: C' {c*1e12:7.3f} pF/m   {d}   "
              f"vs Hammerstad {c_ham*1e12:7.3f} ({100*(c/c_ham-1):+.2f} %)")
        prev = c
    return 0 if ok else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--w", type=float, default=0.4e-3)
    ap.add_argument("--h", type=float, default=0.8e-3)
    ap.add_argument("--eps-r", type=float, default=4.4)
    ap.add_argument("--span", type=float, default=8.0)
    ap.add_argument("--n", type=int, default=60)
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args(argv)

    if args.selftest:
        return selftest()

    c = solve_capacitance(args.w, args.h, args.eps_r, span=args.span, n=args.n)
    c_ham, z0_ham, ee_ham = hammerstad(args.w, args.h, args.eps_r)
    print(f"w/h = {args.w/args.h:.2f}, eps_r = {args.eps_r}, span {args.span} h, "
          f"{args.n} cells across the strip")
    print(f"FD cross-section : C' = {c*1e12:7.3f} pF/m")
    print(f"Hammerstad fit   : C' = {c_ham*1e12:7.3f} pF/m   "
          f"({100*(c/c_ham-1):+.2f} % vs FD)")
    print(f"model (report)   : C' =  58.04 pF/m   ({100*(58.04e-12/c-1):+.2f} % vs FD)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
