"""A 2-D coupled-line reference: capacitance matrix, then S-parameters.

This shares no code with the 2.5D solver: a finite-difference Laplace solve on
the cross-section gives the capacitance matrix of two traces over a ground
plane, and the transmission-line equations give the 4-port S-matrix.  It is the
reference for the small run the solver *can* do, and the only way to answer the
50 mm / 10 mm design question without a board-sized MoM.

Method
------
Cross-section in (x, z): z = 0 is the top copper, the ground is at z = b, air
above up to z = -t_air * b, grounded walls at x = +/-X.  One FD solve per
conductor (that conductor at 1 V, the other at 0 V) gives C[i][j] from the
charge; a second set with eps = 1 everywhere gives C_vac.  With mu = mu_0
everywhere the inductance matrix is exact from the vacuum problem,

    L = mu0 * eps0 * inv(C_vac).

The multiconductor line is then integrated exactly over the length: the state
[V; I] obeys d/dx [V; I] = [[0, -jwL], [-jwC, 0]] [V; I], so one matrix
exponential per frequency.  Boundary conditions are 50 ohm at every port.

The air box must be OPEN, not a grounded lid
--------------------------------------------
The first version of this file capped the air at 6b with a grounded wall.  A
grounded lid above a grounded floor makes the box a parallel-plate guide, and
the static field then decays *exponentially* along x, not algebraically.  That
silently destroyed the far-field coupling: measured, the mutual capacitance
fell by 85x from 5 mm to 10 mm and 6800x from 10 mm to 20 mm, with a decay
rate of 0.885 /mm against pi/(b + t_air) = 0.883 /mm for that box.  At 10 mm
the phenomenon under study was 50 dB below the truth.

The air nodes are therefore geometrically stretched (ratio ``air_ratio``) so
the lid sits far away for ~40 rows instead of millions of cells, and the x-face
conductance uses the control-volume height so a non-uniform z grid is still
conservative.  With t_air = 80 (40 mm for b = 0.5 mm) the 10 mm mutual
capacitance has converged to 0.2 % against t_air = 160.  The side walls are
also given real room: X = max(span*b, sep + margin*b), and at 10 mm the
coupling stops moving once the wall is 5 mm beyond the far trace.
The capacitance still matches the analytic value where one exists: with
eps_r = 1, w = b = 0.5 mm it gives 26.07 pF/m against Hammerstad's 26.2 pF/m.

    $env:PYTHONPATH='src'
    python tools/coupled_line.py --length 10e-3 --sep 2e-3
    python tools/coupled_line.py --length 50e-3 --sep 10e-3 --freqs 1e9 5e9
"""

from __future__ import annotations

import argparse

import numpy as np
import scipy.linalg as sla
import scipy.sparse as sp
import scipy.sparse.linalg as spla

EPS0 = 8.8541878128e-12
MU0 = 4.0e-7 * np.pi
C0 = 299792458.0


def capacitance_matrix(w, b, h2, sep, eps_r, *, span=20.0, t_air=80.0, n=40,
                       air_ratio=1.2, margin=20.0, eps_layers=None,
                       positions=None):
    """NxN capacitance matrix [F/m] of traces over one ground plane.

    ``w`` width, ``b`` ground depth, ``h2`` depth of the inner trace, ``sep``
    centre-to-centre separation.  The default is two traces: trace 1 on the top
    surface (z = 0) at x = 0, trace 2 at z = h2 and x = sep.  ``positions``
    replaces that default with a list of ``(x, z)`` centres; the three-trace
    hairpin feed uses three coplanar traces.

    The FD assembly is the same for any number of traces: one mask per
    conductor, one voltage solve per column, and the charge on each mask.

    ``eps_layers`` replaces the single ``eps_r`` with a stackup: a list of
    ``(thickness, eps_r)`` from the top, whose thicknesses must sum to ``b``.
    The FD assembly already samples permittivity on cell *faces*, so the map is
    the only change; the vacuum pass stays vacuum.

    ``t_air`` is the height of the air box in units of ``b``, reached by
    geometric stretching (``air_ratio``): a *grounded* lid close to the traces
    turns the box into a waveguide and makes the far field decay exponentially.

    ``margin`` is the side-wall clearance beyond the far trace, again in units
    of ``b``.  With an open lid the side walls are the remaining sink for the
    far field: at 10 mm, 2 mm of clearance reads 8.2e-4 of C, 5 mm reads
    1.4e-3 and 10 mm does not move further.  See the module docstring.
    """
    if positions is None:
        positions = [(0.0, 0.0), (float(sep), float(h2))]
    positions = [(float(px), float(pz)) for px, pz in positions]
    if len(positions) < 2:
        raise ValueError("need at least two conductors")
    if eps_layers is None:
        bounds = [0.0, float(b)]
        perm = [float(eps_r), float(eps_r)]
    else:
        edges = np.cumsum([0.0] + [float(h) for h, _ in eps_layers])
        if abs(float(edges[-1]) - float(b)) > 1e-12:
            raise ValueError(
                f"eps_layers thicknesses sum to {edges[-1]}, not b = {b}")
        bounds = [float(e) for e in edges]
        perm = [float(e) for _, e in eps_layers]
    dx = w / n
    nz_d = max(4, int(round(b / dx)))
    dz = b / nz_d
    # air nodes: first cell dz, then geometric growth up to z = -t_air * b
    air = [0.0]
    step = dz
    top = -t_air * b
    while air[-1] > top:
        step *= air_ratio
        air.append(air[-1] - step)
    air = np.array(air[:0:-1])
    # the domain must contain every trace, and leave room for the side walls
    X = max(span * b, max(abs(px) for px, _ in positions) + margin * b)
    nx = max(16, int(round(2 * X / dx)))

    z = np.concatenate([air, dz * np.arange(0, nz_d + 1)])
    x = -X + 2 * X * np.arange(nx + 1) / nx
    nz_n, nx_n = len(z), len(x)

    def cv_height(iz):
        """Control-volume height of node ``iz`` on the (non-uniform) z grid."""
        lo = z[iz] - z[iz - 1] if iz > 0 else z[iz + 1] - z[iz]
        hi = z[iz + 1] - z[iz] if iz < nz_n - 1 else lo
        return 0.5 * (lo + hi)

    def solve(volts, vacuum):
        fixed = np.zeros((nz_n, nx_n), dtype=bool)
        fixed[-1, :] = True              # ground at z = b
        fixed[0, :] = True               # far wall above the air box
        fixed[:, 0] = True               # side walls
        fixed[:, -1] = True
        # one mask per *conductor*, not one per row: traces on the same plane
        # share a row, and a row mask would make them one conductor.
        masks = []
        for px, pz in positions:
            zi = int(np.argmin(np.abs(z - pz)))
            on = np.zeros((nz_n, nx_n), dtype=bool)
            on[zi, np.abs(x - px) <= 0.5 * w + 1e-15] = True
            masks.append(on)
        for a in range(len(masks)):
            for b in range(a + 1, len(masks)):
                if (masks[a] & masks[b]).any():
                    raise ValueError("two conductors overlap; widen the gaps")
        fixed |= np.logical_or.reduce(masks)

        idx = -np.ones((nz_n, nx_n), dtype=int)
        free = ~fixed
        idx[free] = np.arange(int(free.sum()))
        n_unk = int(free.sum())
        rows, cols, data = [], [], []
        rhs = np.zeros(n_unk)
        diag = np.zeros(n_unk)
        phi_fixed = np.zeros((nz_n, nx_n))
        if len(volts) != len(masks):
            raise ValueError("volts must have one entry per conductor")
        for mask, value in zip(masks, volts):
            phi_fixed[mask] = value

        def eps_at(zz):
            # ``vacuum`` is the pass that builds C_vac (and through it the
            # inductance matrix), so it must ignore the stackup entirely.
            # Hard-coding the permittivity here -- as the first version of this
            # fix did -- made the "vacuum" matrix dielectric, so
            # L = mu0 eps0 inv(C_vac) came out ~3x too small.
            if vacuum or zz <= 0.0 or zz >= b:
                return 1.0
            k = int(np.searchsorted(bounds, zz, side="right") - 1)
            return perm[min(max(k, 0), len(perm) - 1)]

        def face(iz, ix, jz, jx):
            # Permittivity at the *face*, not at the source node.  The old
            # ``eps[iz, ix]`` read the interface node's value (eps_r) and so
            # counted the air-side half of every interface face as dielectric;
            # that inflated C11 by 18 % and C12 by 4x against Hammerstad and
            # the energy solver (see docs/adr/0012-cg-fft.md).
            if jz != iz:
                return eps_at(0.5 * (z[iz] + z[jz])) * EPS0 * dx / abs(z[jz] - z[iz])
            up = 0.5 * (z[iz + 1] - z[iz]) if iz < nz_n - 1 else 0.0
            dn = 0.5 * (z[iz] - z[iz - 1]) if iz > 0 else 0.0
            e_up = eps_at(0.5 * (z[iz] + z[iz + 1]))
            e_dn = eps_at(0.5 * (z[iz - 1] + z[iz]))
            return (e_up * up + e_dn * dn) * EPS0 / abs(x[jx] - x[ix])

        for iz in range(nz_n):
            for ix in range(nx_n):
                if fixed[iz, ix]:
                    continue
                r = idx[iz, ix]
                acc = 0.0
                for (jz, jx) in ((iz, ix - 1), (iz, ix + 1),
                                 (iz - 1, ix), (iz + 1, ix)):
                    if jx < 0 or jz < 0 or jx >= nx_n or jz >= nz_n:
                        continue
                    g = face(iz, ix, jz, jx)
                    acc += g
                    if fixed[jz, jx]:
                        rhs[r] += g * phi_fixed[jz, jx]
                    else:
                        rows.append(r)
                        cols.append(idx[jz, jx])
                        data.append(-g)
                diag[r] = acc
        rows.extend(range(n_unk))
        cols.extend(range(n_unk))
        data.extend(diag)
        A = sp.csr_matrix((data, (rows, cols)), shape=(n_unk, n_unk))
        phi = phi_fixed.copy()
        phi[free] = spla.spsolve(A.tocsc(), rhs)

        q = []
        for mask in masks:
            tot = 0.0
            for iz, ix in np.argwhere(mask):
                for (jz, jx) in ((iz, ix - 1), (iz, ix + 1),
                                 (iz - 1, ix), (iz + 1, ix)):
                    if jx < 0 or jz < 0 or jx >= nx_n or jz >= nz_n:
                        continue
                    tot += face(iz, ix, jz, jx) * (phi[iz, ix] - phi[jz, jx])
            q.append(tot)
        return np.array(q)

    n_cond = len(positions)
    cmat = np.zeros((n_cond, n_cond))
    vac = np.zeros((n_cond, n_cond))
    for k in range(n_cond):
        volts = np.zeros(n_cond)
        volts[k] = 1.0
        cmat[:, k] = solve(volts, False)
        vac[:, k] = solve(volts, True)
    cmat = 0.5 * (cmat + cmat.T)
    vac = 0.5 * (vac + vac.T)
    return cmat, vac


def _drive_state(cmat, vac, length, freq, z0=50.0, port=0):
    """``(sol, M)``: the state ``[V(0); I(0)]`` for the 4-port drive.

    ``port`` selects the driven port: 0 = L1 near, 1 = L2 near, 2 = L1 far,
    3 = L2 far.  The drive is an ideal 1 V source on that port and ``z0`` on the
    other three.  ``M`` is the 4x4 generator, so ``expm(M x) sol`` is the state
    at any plane ``x``.
    """
    L = MU0 * EPS0 * np.linalg.inv(vac)
    w = 2.0 * np.pi * freq
    M = np.block([[np.zeros((2, 2)), -1j * w * L],
                  [-1j * w * cmat, np.zeros((2, 2))]])
    T = sla.expm(M * length)            # [V(L); I(L)] = T [V(0); I(0)]
    A = np.zeros((4, 4), dtype=complex)
    b = np.zeros(4, dtype=complex)
    for c in (0, 1):
        if port == c:                  # ideal 1 V source at x = 0
            A[c, c] = 1.0
            b[c] = 1.0
        else:                          # 50 ohm: a wave leaving x=0 has V + z0 I = 0
            A[c, c] = 1.0
            A[c, 2 + c] = z0
    for c in (0, 1):
        row = 2 + c
        if port == 2 + c:              # ideal 1 V source at x = L
            A[row, :] = T[c, :]
            b[row] = 1.0
        else:                          # 50 ohm: a wave leaving x=L has V - z0 I = 0
            A[row, :] = T[c, :] - z0 * T[2 + c, :]
    return np.linalg.solve(A, b), M


def s_matrix_4port(cmat, vac, length, freq, z0=50.0):
    """The full 4x4 **scattering** matrix: 1 V behind ``z0`` at every port.

    Ports 0..3 are L1-near, L2-near, L1-far, L2-far.  The driven port is
    replaced by ``1 V`` behind ``z0`` and the others by ``z0`` alone, so
    ``S = 2V - 1`` on the diagonal and ``S = 2V`` off it.  This is the matrix
    an engineer means by "the S-parameters": reciprocal and, for this lossless
    model, unitary.  (``s_parameters`` uses the ideal-source convention, which
    is *not* symmetric -- that is why the table's NEXT/FEXT differ from these.)
    """
    L = MU0 * EPS0 * np.linalg.inv(vac)
    w = 2.0 * np.pi * freq
    M = np.block([[np.zeros((2, 2)), -1j * w * L],
                  [-1j * w * cmat, np.zeros((2, 2))]])
    T = sla.expm(M * length)
    S = np.zeros((4, 4), dtype=complex)
    for k in range(4):
        A = np.zeros((4, 4), dtype=complex)
        b = np.zeros(4, dtype=complex)
        for c in (0, 1):                       # x = 0: V + z0 I = source
            A[c, c] = 1.0
            A[c, 2 + c] = z0
            b[c] = 1.0 if k == c else 0.0
        for c in (0, 1):                       # x = L: V - z0 I = source
            row = 2 + c
            A[row, :] = T[c, :] - z0 * T[2 + c, :]
            b[row] = 1.0 if k == 2 + c else 0.0
        sol = np.linalg.solve(A, b)
        st = T @ sol
        S[:, k] = 2.0 * np.array([sol[0], sol[1], st[0], st[1]])
        S[k, k] -= 1.0
    return S



def s_open_2port(cmat, vac, length, freq, z0=50.0):
    """2x2 **scattering** matrix of the coupled pair with both far ends open.

    Ports 0 and 1 are the near ends at ``x = 0``; the far ends at ``x = L``
    are open, so the only boundary condition there is ``I(L) = 0`` for both
    traces.  The near-end drive is the same Thevenin convention as
    `s_matrix_4port` and the solver's line port: 1 V behind ``z0``, and
    ``S = 2V - 1`` on the driven port.
    """
    L = MU0 * EPS0 * np.linalg.inv(vac)
    w = 2.0 * np.pi * freq
    M = np.block([[np.zeros((2, 2)), -1j * w * L],
                  [-1j * w * cmat, np.zeros((2, 2))]])
    T = sla.expm(M * length)
    S = np.zeros((2, 2), dtype=complex)
    for k in range(2):
        A = np.zeros((4, 4), dtype=complex)
        b = np.zeros(4, dtype=complex)
        for c in (0, 1):                       # near end: V + z0 I = source
            A[c, c] = 1.0
            A[c, 2 + c] = z0
            b[c] = 1.0 if k == c else 0.0
        for c in (0, 1):                       # far end open: I(L) = 0
            A[2 + c, :] = T[2 + c, :]
        sol = np.linalg.solve(A, b)
        S[:, k] = 2.0 * sol[:2]
        S[k, k] -= 1.0
    return S


def s_connected_2port(cmat, vac, length, freq, z0=50.0):
    """2x2 **scattering** matrix of the pair with the far ends joined.

    This is the zero-length U-bend reference: the joint is floating, so
    ``V1(L) = V2(L)`` and ``I1(L) + I2(L) = 0``.  It is a differential short
    of the connection, not a short of either trace to ground.  The near-end
    drive is the same Thevenin convention as `s_open_2port`.
    """
    L = MU0 * EPS0 * np.linalg.inv(vac)
    w = 2.0 * np.pi * freq
    M = np.block([[np.zeros((2, 2)), -1j * w * L],
                  [-1j * w * cmat, np.zeros((2, 2))]])
    T = sla.expm(M * length)
    S = np.zeros((2, 2), dtype=complex)
    for k in range(2):
        A = np.zeros((4, 4), dtype=complex)
        b = np.zeros(4, dtype=complex)
        for c in (0, 1):                       # near end: V + z0 I = source
            A[c, c] = 1.0
            A[c, 2 + c] = z0
            b[c] = 1.0 if k == c else 0.0
        A[2, :] = T[0, :] - T[1, :]            # V1(L) - V2(L) = 0
        A[3, :] = T[2, :] + T[3, :]            # I1(L) + I2(L) = 0
        sol = np.linalg.solve(A, b)
        S[:, k] = 2.0 * sol[:2]
        S[k, k] -= 1.0
    return S


def s_feed_hairpin(cmat, vac, length, freq, z0=50.0):
    """2x2 **scattering** matrix of a feed line coupled to a U-shaped hairpin.

    Conductor 0 is the feed; conductors 1 and 2 are the hairpin arms.  At
    ``x = 0`` the feed is a port and the arms are open; at ``x = L`` the feed is
    the second port and the arms are joined by a floating node
    (``V1 = V2``, ``I1 + I2 = 0``).  The feed never touches the arms; the
    coupling is through the capacitance matrix.
    """
    n = cmat.shape[0]
    if n != 3:
        raise ValueError("s_feed_hairpin needs three conductors")
    L = MU0 * EPS0 * np.linalg.inv(vac)
    w = 2.0 * np.pi * freq
    M = np.block([[np.zeros((n, n)), -1j * w * L],
                  [-1j * w * cmat, np.zeros((n, n))]])
    T = sla.expm(M * length)
    S = np.zeros((2, 2), dtype=complex)
    for k in range(2):
        A = np.zeros((6, 6), dtype=complex)
        b = np.zeros(6, dtype=complex)
        # near: feed port (V + z0 I = source), arms open (I = 0)
        A[0, 0] = 1.0
        A[0, n] = z0
        b[0] = 1.0 if k == 0 else 0.0
        A[1, n + 1] = 1.0
        A[2, n + 2] = 1.0
        # far: feed port (V - z0 I = source), arms joined
        A[3, :] = T[0, :] - z0 * T[n, :]
        b[3] = 1.0 if k == 1 else 0.0
        A[4, :] = T[1, :] - T[2, :]
        A[5, :] = T[n + 1, :] + T[n + 2, :]
        sol = np.linalg.solve(A, b)
        st = T @ sol
        S[0, k] = 2.0 * sol[0] - (1.0 if k == 0 else 0.0)
        S[1, k] = 2.0 * st[0] - (1.0 if k == 1 else 0.0)
    return S


def line_state(cmat, vac, length, freq, x_m, z0=50.0):
    """``(V(x), I(x))`` for the 4-port drive, at the plane ``x_m``.

    Same source and terminations as `s_parameters`, so the two can be compared
    at any plane -- the port is at ``x = 0``, an inboard plane at ``x > 0``.
    """
    sol, M = _drive_state(cmat, vac, length, freq, z0)
    st = sla.expm(M * x_m) @ sol
    return st[:2], st[2:]


def s_parameters(cmat, vac, length, freqs, z0=50.0):
    """Voltage-transfer S-like parameters, matching the solver's port.

    The solver drives an ideal 1 V gap, so ``S21`` here is ``V2/V1`` with
    ``V1 = 1`` (as in ``mom2d.two_port``), and ``S11`` is the reflection
    coefficient at the input plane.  These are *not* power waves: ``|S31|`` can
    exceed one, and ``sum |S|^2 = 1`` does not apply.
    """
    out = []
    for f in freqs:
        sol, M = _drive_state(cmat, vac, length, f, z0)
        T = sla.expm(M * length)
        stateL = T @ sol
        zin = 1.0 / sol[2]
        s11 = (zin - z0) / (zin + z0)
        s21 = sol[1]
        s31 = stateL[0]
        s41 = stateL[1]
        out.append((f, s11, s21, s31, s41))
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--w", type=float, default=0.5e-3)
    ap.add_argument("--b", type=float, default=0.508e-3)
    ap.add_argument("--h2", type=float, default=0.254e-3)
    ap.add_argument("--sep", type=float, default=2.0e-3)
    ap.add_argument("--eps-r", type=float, default=3.66)
    ap.add_argument("--length", type=float, default=10e-3)
    ap.add_argument("--freqs", type=float, nargs="+", default=[1e9])
    ap.add_argument("--n", type=int, default=40)
    ap.add_argument("--span", type=float, default=20.0)
    ap.add_argument("--t-air", type=float, default=80.0,
                    help="air box height in units of b; reached by geometric "
                         "stretching so the lid does not act as a waveguide")
    ap.add_argument("--air-ratio", type=float, default=1.2)
    args = ap.parse_args(argv)

    c, vac = capacitance_matrix(args.w, args.b, args.h2, args.sep,
                                args.eps_r, n=args.n, span=args.span,
                                t_air=args.t_air, air_ratio=args.air_ratio)
    l = MU0 * EPS0 * np.linalg.inv(vac)
    print(f"w {args.w*1e3:.2f} mm, b {args.b*1e3:.3f} mm, h2 {args.h2*1e3:.3f} mm, "
          f"sep {args.sep*1e3:.2f} mm, eps_r {args.eps_r}, L {args.length*1e3:.1f} mm")
    print("C' / pF/m =", np.array2string(c * 1e12, precision=3))
    print("L' / nH/m =", np.array2string(l * 1e9, precision=3))
    print(f"\n{'f/GHz':>6}{'|S11|':>9}{'|S31|':>9}{'NEXT/dB':>10}{'FEXT/dB':>10}"
          f"{'argS21':>9}{'argS41':>9}")
    for f, s11, s21, s31, s41 in s_parameters(c, vac, args.length, args.freqs):
        db = lambda v: 20 * np.log10(max(abs(v), 1e-300))
        print(f"{f/1e9:6.2f}{abs(s11):9.4f}{abs(s31):9.4f}{db(s21):10.1f}"
              f"{db(s41):10.1f}{np.degrees(np.angle(s21)):9.2f}"
              f"{np.degrees(np.angle(s41)):9.2f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
