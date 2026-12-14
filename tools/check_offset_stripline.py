"""The offset (asymmetric) stripline: does the interior-plane kernel care where
the strip sits?

`check_stripline.py` puts the strip half-way between the two planes, where the
problem is symmetric and Cohn's formula applies.  Move it to ``h1`` above one
plane and ``h2 = b - h1`` below the other and the two image series have
different lengths: that is the case the symmetric test cannot see.

The reference is `tools/stripline_cross_section.py`, a finite-difference Laplace
solve on the cross-section with no code in common with the MoM.  It is tied to
Cohn at the centred geometry (+0.34 % after Richardson) before being used here.

Two numbers are reported per offset:

    Z0            absolute, against the FD reference -- carries whatever
                  systematic offset the harness has (the centred case is
                  reported first so that offset is visible, not hidden);
    dZ0           the *change* from the centred case, against the FD change.
                  This is the primary gate: a systematic offset in the harness
                  cancels, and what remains is the asymmetry itself.

    $env:PYTHONPATH='src'
    python tools/check_offset_stripline.py                     # 0.5, 0.3, 0.2
    python tools/check_offset_stripline.py --fracs 0.5 0.35 0.25 --ncell 24
"""

from __future__ import annotations

import argparse
import os
import sys

import numpy as np

from mom2d.basis import RooftopSpace, X
from mom2d.geometry import BBox, CellSet, GridSpec
from mom2d.greens.layered import LayeredGreen
from mom2d.load import parabolic_minimum
from mom2d.mode_port import mode_amplitudes, reflection
from mom2d.stackup import Layer, Stackup
from mom2d.via_assembly import assemble_block
from mom2d.vertical import ZSegment

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from stripline_cross_section import reference as fd_reference   # noqa: E402

C0 = 299792458.0


def chain_between(z0_m: float, z1_m: float, x_m: float, y_m: float,
                  radius_m: float, nseg: int):
    nodes = np.linspace(z0_m, z1_m, nseg + 1)
    return [ZSegment(nodes[max(k - 1, 0)], nodes[min(k + 1, nseg)], z,
                     x_m=x_m, y_m=y_m, radius_m=radius_m)
            for k, z in enumerate(nodes)]


def measure_z0(h1: float, b: float, *, ncell: int, nrows: int, cell: float,
               eps_r: float, radius: float, nseg: int, freq: float,
               n_z: int, order: int, verbose: bool = True):
    """``Z0`` from the reflection minimum of a lumped-terminated stripline."""
    length = ncell * cell
    width = nrows * cell
    green = LayeredGreen(Stackup((Layer("substrate", b, eps_r=eps_r,
                                        tan_delta=0.0),)),
                         top="pec", bottom="pec")
    beta = 2 * np.pi * freq * np.sqrt(eps_r) / C0
    gamma = 1j * beta

    grid = GridSpec(cell, BBox(0.0, 0.0, length, width))
    cells = CellSet(grid=grid, occupancy={0: np.ones((nrows, ncell), dtype=bool)})
    space = RooftopSpace(cells, terminals=tuple((0, X, e, iy)
                                                for e in (0, ncell)
                                                for iy in range(nrows)))
    left = [k for k, u in enumerate(space.unknowns)
            if u.terminal and u.ix == -1]
    right = [k for k, u in enumerate(space.unknowns)
             if u.terminal and u.ix == ncell - 1]
    left.sort(key=lambda k: space.unknowns[k].iy)
    right.sort(key=lambda k: space.unknowns[k].iy)

    per_chain = nseg + 1
    chains = [chain_between(h1, b, length, (iy + 0.5) * cell, radius, nseg)
              for iy in range(nrows)]
    verticals = [e for c in chains for e in c]
    merges = {i * per_chain: right[i] for i in range(nrows)}
    block = assemble_block(space, verticals, green, freq, layer_z_m={0: h1},
                           merges=merges, n_z=n_z, order=order)
    z_base = block.z.copy()
    load_cols = [block.index(block.n_horizontal + i * per_chain)
                 for i in range(nrows)]
    drive = block.rhs(horizontal={k: 1.0 for k in left})

    def measure(r):
        z = z_base.copy()
        for col in load_cols:
            z[col, col] += r
        x = np.linalg.solve(z, drive)
        cur = block.currents(x)
        prof = {}
        for k, u in enumerate(space.unknowns):
            if u.axis != X:
                continue
            prof[u.ix + 1] = prof.get(u.ix + 1, 0.0) + cur[k]
        ka, kb = 3, ncell - 4
        a, bb = mode_amplitudes(prof[ka], prof[kb], ka * cell, kb * cell, gamma)
        gam = reflection(a, bb, 0.0, gamma)
        return gam, np.mean([x[c] for c in load_cols]) * r

    # a rough Z0 for the initial guess: the FD reference, one solve
    guess = fd_reference(width, b, h1, eps_r, span=3.0, n=20)['z0_richardson']
    guesses = np.array([0.6, 0.8, 1.0, 1.25, 1.6]) * guess * nrows
    mags, s21s = [], []
    for r in guesses:
        gam, s21 = measure(float(r))
        mags.append(abs(gam))
        s21s.append(abs(s21))
    mags = np.array(mags)
    r_opt = parabolic_minimum(guesses, mags)
    gam, s21 = measure(r_opt)
    z0 = r_opt / nrows
    if verbose:
        print(f"    guess {guess:7.2f}  |Gamma| min {mags.min():.4f} at "
              f"R = {r_opt:7.2f}  ->  Z0 {z0:7.3f}  |S21| {abs(s21):.4f}")
    return z0, float(abs(s21)), float(mags.min())


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--fracs", type=float, nargs="+", default=[0.5, 0.3, 0.2],
                    help="h1/b for each run; 0.5 is the centred link case")
    ap.add_argument("--b", type=float, default=1.024e-3)
    ap.add_argument("--ncell", type=int, default=32)
    ap.add_argument("--nrows", type=int, default=4)
    ap.add_argument("--cell", type=float, default=0.125e-3)
    ap.add_argument("--eps-r", type=float, default=3.66)
    ap.add_argument("--radius", type=float, default=0.04e-3)
    ap.add_argument("--nseg", type=int, default=2)
    ap.add_argument("--freq", type=float, default=1.0e9)
    ap.add_argument("--n-z", type=int, default=11)
    ap.add_argument("--order", type=int, default=2)
    ap.add_argument("--tolerance", type=float, default=0.02,
                    help="gate on |MoM - FD| for the change dZ0, as a fraction")
    args = ap.parse_args(argv)

    width = args.nrows * args.cell
    print(f"offset stripline: b = {args.b*1e3:.3f} mm, w = {width*1e3:.3f} mm, "
          f"w/b = {width/args.b:.3f}, eps_r = {args.eps_r}, f = {args.freq/1e9:g} GHz")
    print(f"grid {args.ncell} x {args.nrows} cells of {args.cell*1e3:.3f} mm, "
          f"n_z = {args.n_z}, order = {args.order}\n")

    rows = []
    for frac in args.fracs:
        h1 = frac * args.b
        fd = fd_reference(width, args.b, h1, args.eps_r, span=3.0, n=20)
        print(f"  h1/b = {frac:.2f}  (h1 = {h1*1e3:.4f} mm, "
              f"h2 = {(args.b - h1)*1e3:.4f} mm)   FD {fd['z0_richardson']:.3f} ohm")
        z0, s21, gmin = measure_z0(h1, args.b, ncell=args.ncell, nrows=args.nrows,
                                   cell=args.cell, eps_r=args.eps_r,
                                   radius=args.radius, nseg=args.nseg,
                                   freq=args.freq, n_z=args.n_z,
                                   order=args.order)
        rows.append(dict(frac=frac, z0=z0, fd=fd['z0_richardson'],
                         s21=s21, gmin=gmin))

    print(f"\n{'h1/b':>6}{'MoM Z0':>10}{'FD Z0':>10}{'diff':>9}"
          f"{'|S21|':>9}{'|G|min':>9}")
    for r in rows:
        print(f"{r['frac']:6.2f}{r['z0']:10.3f}{r['fd']:10.3f}"
              f"{100*(r['z0']/r['fd'] - 1):+8.2f}%{r['s21']:9.4f}{r['gmin']:9.4f}")

    if len(rows) > 1:
        base = rows[0]
        print("\nchange from the centred case (the asymmetry itself):")
        print(f"{'h1/b':>6}{'dMoM':>10}{'dFD':>10}{'error':>10}")
        ok = True
        for r in rows[1:]:
            dm = r['z0'] - base['z0']
            df = r['fd'] - base['fd']
            err = dm - df
            ok &= abs(err) <= args.tolerance * base['z0']
            print(f"{r['frac']:6.2f}{dm:10.3f}{df:10.3f}{err:10.3f}"
                  f"   {'ok' if abs(err) <= args.tolerance*base['z0'] else 'FAIL'}")
        print(f"\nsystematic offset at the centred case: "
              f"{100*(base['z0']/base['fd'] - 1):+.2f} % "
              f"(reported, not corrected)")
        print(f"\n{'PASS' if ok else 'FAIL'}  "
              f"(gate {100*args.tolerance:.0f} % of {base['z0']:.1f} ohm on dZ0)")
        return 0 if ok else 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
