"""An independent 2-D cross-section of a stripline, centred, offset, or broadside.

The 2.5D solver's interior-plane kernel is exercised by a strip at an interior
``z``; when the strip is centred between the two ground planes the result can be
checked against Cohn's formula (`tools/check_stripline.py`).  Two cases a
centred strip cannot see:

* **offset** - the strip at ``h1`` above one plane and ``h2 = b - h1`` below the
  other, so the two image series have different lengths;
* **broadside** - two sheets at ``z1`` and ``z2``, driven in phase (even mode) or
  in antiphase (odd mode).  The odd mode is dominated by the field *between* the
  sheets, so it is the case that tests the coupling between planes.

No closed form is quoted for either.  This is a finite-difference Laplace solve
on the cross-section: no Green's function, no basis functions, no matrix element
in common with the MoM.  It is tied to a known answer at the *centred* geometry
(Cohn), and then used as the reference.

Method
------
Half-domain, Neumann at ``x = 0``, a grounded wall at ``x = span * b``, both
plates at ``phi = 0``, each sheet (one row of nodes at its ``z``, ``|x| <= w/2``)
at its own potential.  The capacitance is the finite-volume flux into a sheet,

    Q = SUM_faces g (phi_sheet - phi_neighbour),   g = eps * area / distance,

with ``area`` = ``dx`` for z-faces and ``dz`` for x-faces (per unit length in
``y``).  ``C' = 2 Q`` for the mirrored half, and for two sheets the charge is
returned **per sheet** -- summing them is the even mode, and the odd mode is the
charge on the ``+1 V`` sheet alone.

The convergence is **first order**, not second: the field is singular at the
strip edge, and the flux is summed over cells whose size sets the effective edge
radius.  Halving the cell halves the error, so the reference is the Richardson
value ``2 Z0(2n) - Z0(n)``.  The selftest checks that the observed order really
is one (the ratio of successive differences must be close to 2) before trusting
the extrapolation.

    $env:PYTHONPATH='src'
    python tools/stripline_cross_section.py                # selftest, then a table
    python tools/stripline_cross_section.py --b 1.024e-3 --w 0.5e-3
"""

from __future__ import annotations

import argparse

import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as spla

EPS0 = 8.8541878128e-12
C0 = 299792458.0


def cohn_stripline_z0(w_m: float, b_m: float, eps_r: float) -> float:
    """Cohn's centred-stripline ``Z0``; the same fit the MoM gate uses."""
    u = w_m / b_m
    if u <= 0.35:
        return (60.0 / np.sqrt(eps_r)) * np.log(4.0 * b_m / (np.pi * w_m))
    return (94.15 / np.sqrt(eps_r)) / (u + 0.441)


def _z_nodes(b: float, breaks, dx: float) -> np.ndarray:
    """A z-grid that contains every break point exactly, ~``dx`` apart."""
    nodes = [0.0]
    for lo, hi in zip(breaks, breaks[1:]):
        m = max(2, int(round((hi - lo) / dx)))
        nodes.extend(np.linspace(lo, hi, m + 1)[1:])
    return np.asarray(nodes)


def sheet_charges(w: float, b: float, zs, volts, eps_r: float,
                  span: float = 4.0, n: int = 40):
    """Per-sheet charge per unit length, for sheets at ``zs`` held at ``volts``."""
    zs = tuple(float(z) for z in zs)
    volts = tuple(float(v) for v in volts)
    if len(zs) != len(volts):
        raise ValueError("zs and volts must be the same length")
    if any(not (0.0 < z < b) for z in zs):
        raise ValueError(f"every sheet must lie inside (0, {b}), got {zs}")
    if list(zs) != sorted(zs) or len(set(zs)) != len(zs):
        raise ValueError(f"sheets must be distinct and ascending, got {zs}")

    dx = w / n
    z = _z_nodes(b, [0.0, *zs, b], dx)
    dz = np.diff(z)
    nx = max(8, int(round(span * b / dx)))
    x = dx * np.arange(nx + 1)
    nz_n, nx_n = len(z), len(x)

    rows_of = []
    for zz in zs:
        k = int(np.argmin(np.abs(z - zz)))
        if abs(z[k] - zz) > 1e-15:
            raise RuntimeError(f"sheet at {zz} is not a grid node ({z[k]})")
        rows_of.append(k)
    if len(set(rows_of)) != len(rows_of):
        raise RuntimeError("two sheets share a grid row")

    fixed = np.zeros((nz_n, nx_n), dtype=bool)
    fixed[0, :] = True              # plate at z = 0
    fixed[-1, :] = True             # plate at z = b
    fixed[:, -1] = True             # far grounded wall at x = span * b
    on = np.zeros((nz_n, nx_n), dtype=bool)
    phi_fixed = np.zeros((nz_n, nx_n))
    for k, v in zip(rows_of, volts):
        on[k, :] = x <= 0.5 * w + 1e-15
        phi_fixed[k, on[k]] = v
    fixed |= on

    idx = -np.ones((nz_n, nx_n), dtype=int)
    free = ~fixed
    idx[free] = np.arange(int(free.sum()))
    n_unk = int(free.sum())

    rows, cols, data = [], [], []
    rhs = np.zeros(n_unk)
    diag = np.zeros(n_unk)

    def face(iz, ix, jz, jx):
        if jz != iz:
            return eps_r * EPS0 * dx / abs(z[jz] - z[iz])
        return eps_r * EPS0 * dz[min(iz, jz)] / abs(x[jx] - x[ix])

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
    a = sp.csr_matrix((data, (rows, cols)), shape=(n_unk, n_unk))

    phi = phi_fixed.copy()
    phi[free] = spla.spsolve(a.tocsc(), rhs)

    charges = []
    for k in rows_of:
        q = 0.0
        for ix in np.nonzero(on[k])[0]:
            for (jz, jx) in ((k, ix - 1), (k, ix + 1),
                             (k - 1, ix), (k + 1, ix)):
                if jx < 0 or jz < 0 or jx >= nx_n or jz >= nz_n:
                    continue
                q += face(k, ix, jz, jx) * (phi[k, ix] - phi[jz, jx])
        charges.append(2.0 * q)
    return np.asarray(charges), np.asarray(zs)


def capacitance(w: float, b: float, h1: float, eps_r: float,
                span: float = 4.0, n: int = 40) -> tuple[float, float]:
    """``(C' [F/m], h1_used [m])`` for a single zero-thickness strip at ``h1``."""
    q, zs = sheet_charges(w, b, (h1,), (1.0,), eps_r, span=span, n=n)
    return float(q[0]), float(zs[0])


def z0_of(c_vac: float, eps_r: float) -> float:
    """Homogeneous dielectric: ``C' = eps_r C'_vac``, so ``Z0 = sqrt(eps_r)/(c C')``."""
    return 1.0 / (C0 * c_vac * np.sqrt(eps_r))


def _z0_pair(w, b, zs, mode, eps_r, span, n):
    """``(Z0, per-sheet charge)`` for the even or the odd mode of a pair.

    Even: both sheets at +1 V and the line sees them in parallel, so
    ``C = Q1 + Q2``.  Odd: sheets at +1 and -1, and ``Z0`` is *per strip*, so
    ``C = Q`` of the +1 sheet alone -- summing would give the loop capacitance,
    which is twice that and would halve the reported impedance.
    """
    if mode == "even":
        volts = (1.0, 1.0)
    elif mode == "odd":
        volts = (1.0, -1.0)
    else:
        raise ValueError(f"mode must be 'even' or 'odd', got {mode!r}")
    q, _ = sheet_charges(w, b, zs, volts, eps_r, span=span, n=n)
    c = float(np.sum(q)) if mode == "even" else float(q[0])
    return z0_of(c / eps_r, eps_r), q


def reference(w, b, h1, eps_r, span=4.0, n=40):
    """``Z0`` of a single strip at ``n`` and the Richardson value from ``n``, ``2n``."""
    c1, h1u = capacitance(w, b, h1, eps_r, span=span, n=n)
    c2, _ = capacitance(w, b, h1, eps_r, span=span, n=2 * n)
    z1 = z0_of(c1 / eps_r, eps_r)
    z2 = z0_of(c2 / eps_r, eps_r)
    return dict(h1=h1u, z0=z2, z0_richardson=2.0 * z2 - z1,
                z0_n1=z1, c=c2)


def reference_pair(w, b, z_lo, z_hi, mode, eps_r, span=4.0, n=40):
    """Even/odd ``Z0`` of a broadside pair, with the same Richardson treatment.

    Even: both sheets at +1 V, ``C = Q1 + Q2``, one line sees both sheets in
    parallel.  Odd: ``+1`` and ``-1``, ``C = Q1`` (the ``+1`` sheet alone), and
    ``Z0`` is per strip.
    """
    z1, q1 = _z0_pair(w, b, (z_lo, z_hi), mode, eps_r, span, n)
    z2v, q2 = _z0_pair(w, b, (z_lo, z_hi), mode, eps_r, span, 2 * n)
    return dict(mode=mode, z0=z2v, z0_richardson=2.0 * z2v - z1,
                z0_n1=z1, q=q2)


def selftest() -> int:
    ok = True
    w, b, er = 0.5e-3, 1.024e-3, 3.66

    print("a. centred geometry against Cohn (the MoM gate's reference)")
    r = reference(w, b, 0.5 * b, er, span=4.0, n=20)
    want = cohn_stripline_z0(w, b, er)
    print(f"   Z0(n=40)       = {r['z0']:7.3f} ohm   Cohn {want:7.3f}   "
          f"({100*(r['z0']/want - 1):+.2f} %)")
    print(f"   Richardson     = {r['z0_richardson']:7.3f} ohm   "
          f"({100*(r['z0_richardson']/want - 1):+.2f} %)")
    ok &= abs(r['z0_richardson'] / want - 1.0) < 0.01

    print("\nb. observed order: halving the cell must halve the error")
    print(f"   {'n':>5}{'Z0/ohm':>10}{'diff/%':>9}")
    zs = []
    for n in (20, 40, 80):
        zs.append(reference(w, b, 0.5 * b, er, span=4.0, n=n)['z0'])
        d = "" if len(zs) < 2 else f"{100*(zs[-1]/zs[-2] - 1):+8.3f}"
        print(f"   {2*n:5d}{zs[-1]:10.3f}{d:>9}")
    ratio = (zs[1] - zs[0]) / (zs[2] - zs[1])
    print(f"   ratio of successive differences = {ratio:.2f} (2.0 = first order)")
    ok &= 1.5 < ratio < 2.6

    print("\nc. far-wall convergence (span in units of b)")
    prev = None
    for span in (2.0, 3.0, 4.0, 6.0):
        z = reference(w, b, 0.5 * b, er, span=span, n=20)['z0_richardson']
        d = "" if prev is None else f"{100*(z/prev - 1):+6.3f} %"
        print(f"   span {span:4.1f}: Z0 = {z:7.3f} ohm   {d}")
        prev = z
    ok &= abs(prev / reference(w, b, 0.5 * b, er, span=4.0,
                               n=20)['z0_richardson'] - 1.0) < 0.002

    print("\nd. offset symmetry: h1 -> b - h1 must be the same line")
    a = reference(w, b, 0.25 * b, er, span=4.0, n=20)
    c = reference(w, b, 0.75 * b, er, span=4.0, n=20)
    print(f"   h1/b 0.25: {a['z0_richardson']:7.3f} ohm    "
          f"h1/b 0.75: {c['z0_richardson']:7.3f}   "
          f"({100*(c['z0_richardson']/a['z0_richardson'] - 1):+.3f} %)")
    ok &= abs(c['z0_richardson'] / a['z0_richardson'] - 1.0) < 0.002

    print("\ne. moving the strip towards a plane must lower Z0")
    vals = []
    for frac in (0.5, 0.4, 0.3, 0.2, 0.1):
        z = reference(w, b, frac * b, er, span=4.0, n=20)['z0_richardson']
        vals.append(z)
        print(f"   h1/b {frac:4.2f}: Z0 = {z:7.3f} ohm")
    ok &= all(vals[i] > vals[i + 1] for i in range(len(vals) - 1))

    print("\nf. two sheets: separation -> 0 must approach the single sheet")
    zc = 0.5 * b
    single = reference(w, b, zc, er, span=4.0, n=20)['z0_richardson']
    ev = None
    for s in (0.25 * w, 0.1 * w, 0.04 * w):
        ev = reference_pair(w, b, zc - 0.5 * s, zc + 0.5 * s, "even", er,
                            span=4.0, n=20)['z0_richardson']
        print(f"   s = {s*1e6:5.1f} um: even Z0 = {ev:7.3f} ohm "
              f"({100*(ev/single - 1):+.3f} % vs single {single:.3f})")
    # The limit is exact but not resolved: at s ~ dx the two rows are one or two
    # cells apart, so the z-refinement is out of balance with dx.  6 % is enough
    # to catch a wrong limit (0 or 2x), which is what the test is for.
    ok &= abs(ev / single - 1.0) < 0.06

    print("\ng. odd mode must be the low-impedance one, and below even")
    zlo, zhi = zc - 0.128e-3, zc + 0.128e-3
    ev = reference_pair(w, b, zlo, zhi, "even", er, span=4.0, n=20)['z0_richardson']
    od = reference_pair(w, b, zlo, zhi, "odd", er, span=4.0, n=20)['z0_richardson']
    print(f"   even {ev:7.3f} ohm   odd {od:7.3f} ohm   "
          f"(odd/even {od/ev:.3f})")
    ok &= od < ev
    ok &= od > 0.3 * ev          # not a collapse

    print("\nh. even mode lies between the parallel pair and one sheet at h1")
    # Each sheet sits at h1 = b/2 - s/2, so two *independent* strips in parallel
    # would be Z0(h1)/2, and the sheets shield each other, so the even mode is
    # above that but below a single strip at h1.  (It is therefore *below* the
    # centred single strip, which is the opposite of the first guess here.)
    h1 = 0.5 * b - 0.128e-3
    one = reference(w, b, h1, er, span=4.0, n=20)['z0_richardson']
    print(f"   one sheet at h1 {one:7.3f}   even {ev:7.3f}   "
          f"parallel pair {0.5*one:7.3f}")
    ok &= 0.5 * one < ev < one
    return 0 if ok else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--w", type=float, default=0.5e-3)
    ap.add_argument("--b", type=float, default=1.024e-3)
    ap.add_argument("--eps-r", type=float, default=3.66)
    ap.add_argument("--span", type=float, default=4.0)
    ap.add_argument("--n", type=int, default=40)
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args(argv)
    if args.selftest:
        return selftest()

    want = cohn_stripline_z0(args.w, args.b, args.eps_r)
    print(f"stripline w = {args.w*1e3:.3f} mm, b = {args.b*1e3:.3f} mm, "
          f"w/b = {args.w/args.b:.3f}, eps_r = {args.eps_r}")
    print(f"centred Cohn reference: {want:.3f} ohm")
    print(f"{'h1/b':>6}{'h1/mm':>10}{'Z0(n)':>10}{'Richardson':>12}{'vs Cohn':>10}")
    for frac in (0.5, 0.4, 0.3, 0.25, 0.2, 0.15, 0.1):
        r = reference(args.w, args.b, frac * args.b, args.eps_r,
                      span=args.span, n=args.n)
        diff = 100 * (r['z0_richardson'] / want - 1) if frac == 0.5 else float('nan')
        print(f"{frac:6.2f}{r['h1']*1e3:10.4f}{r['z0']:10.3f}"
              f"{r['z0_richardson']:12.3f}{diff:9.2f}%")

    print("\nbroadside pair, sheets at b/2 -/+ s/2:")
    print(f"{'s/mm':>7}{'even Z0':>11}{'odd Z0':>10}")
    for s in (0.512e-3, 0.256e-3, 0.128e-3, 0.064e-3):
        ev = reference_pair(args.w, args.b, 0.5 * args.b - 0.5 * s,
                            0.5 * args.b + 0.5 * s, "even", args.eps_r,
                            span=args.span, n=args.n)['z0_richardson']
        od = reference_pair(args.w, args.b, 0.5 * args.b - 0.5 * s,
                            0.5 * args.b + 0.5 * s, "odd", args.eps_r,
                            span=args.span, n=args.n)['z0_richardson']
        print(f"{s*1e3:7.4f}{ev:11.3f}{od:10.3f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
