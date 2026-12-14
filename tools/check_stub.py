"""Gate 4: a shorted stripline stub against ``j Z0 tan(beta l)``.

The structure the multilayer kernel was for.  L1 and L3 are PEC (top and bottom
boundaries), the strip sits on L2 at ``z = h2`` inside the single dielectric
layer, the far end is shorted to L3 by a via welded to all rows of the strip
end (a Kirchhoff node), and the near end is a lumped port.  The input impedance
must be the shorted line's.

    $env:PYTHONPATH='src'
    python tools/check_stub.py --lengths 10 20 30 --freq 1e9

The analytic reference is the zero-thickness stripline

    Z0 = 30 pi / sqrt(er) / (w/b + 0.441)

with ``b`` the ground-to-ground spacing and ``beta = 2 pi f sqrt(er) / c``.
Both are the usual engineering closed forms, not a fit to this solver.
"""

from __future__ import annotations

import argparse
import sys

import numpy as np

from mom2d.basis import RooftopSpace, X
from mom2d.geometry import BBox, CellSet, GridSpec
from mom2d.greens.layered import LayeredGreen
from mom2d.multiport import Port, s_matrix
from mom2d.stackup import Layer, Stackup
from mom2d.via_assembly import assemble_block
from mom2d.vertical import ZSegment

C0 = 299792458.0


def chain(z0, z1, x, y, r, nseg):
    nodes = np.linspace(z0, z1, nseg + 1)
    return [ZSegment(nodes[max(k - 1, 0)], nodes[min(k + 1, nseg)], z,
                     x_m=x, y_m=y, radius_m=r) for k, z in enumerate(nodes)]


def stripline_z0(eps_r, w, b):
    return 30.0 * np.pi / np.sqrt(eps_r) / (w / b + 0.441)


def solve(length, cell, rows, b, h2, eps_r, radius, nseg, freq, z0=50.0):
    ncell = int(round(length / cell))
    if abs(ncell * cell - length) > 1e-12:
        raise SystemExit(f"length {length} is not a whole number of {cell} cells")
    ny = rows
    grid = GridSpec(cell, BBox(0.0, 0.0, ncell * cell, ny * cell))
    mask = np.ones((ny, ncell), dtype=bool)
    terms = tuple((1, X, e, iy) for e in (0, ncell) for iy in range(ny))
    space = RooftopSpace(CellSet(grid=grid, occupancy={1: mask}),
                         terminals=terms)

    def term(iy, edge):
        ix = -1 if edge == 0 else ncell - 1
        hits = [k for k, u in enumerate(space.unknowns)
                if u.layer == 1 and u.terminal and u.axis == X
                and u.ix == ix and u.iy == iy]
        if len(hits) != 1:
            raise RuntimeError(f"row {iy}, edge {edge}: {len(hits)} terminals")
        return hits[0]

    green = LayeredGreen(Stackup((Layer("d", b, eps_r=eps_r, tan_delta=0.0),)),
                         top="pec", bottom="pec")
    verticals = chain(h2, b, ncell * cell, 0.5 * ny * cell, radius, nseg)
    merges = {0: [(term(iy, 1), 1.0) for iy in range(ny)]}
    block = assemble_block(space, verticals, green, freq, layer_z_m={1: h2},
                           merges=merges, n_z=11, order=2,
                           horizontal="dense")
    ports = [Port("P1", tuple(term(iy, 0) for iy in range(ny)),
                  horizontal=True)]
    pm = s_matrix(block, ports, z0=z0, freq_hz=freq)
    s11 = pm.s[0, 0]
    return s11, z0 * (1.0 + s11) / (1.0 - s11), block.size


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--lengths", type=float, nargs="+",
                    default=[10e-3, 20e-3, 30e-3], help="stub lengths, m")
    ap.add_argument("--freq", type=float, default=1e9)
    ap.add_argument("--cell", type=float, default=0.5e-3)
    ap.add_argument("--rows", type=int, default=1)
    ap.add_argument("--b", type=float, default=0.508e-3)
    ap.add_argument("--h2", type=float, default=0.254e-3)
    ap.add_argument("--eps-r", type=float, default=3.66)
    ap.add_argument("--radius", type=float, default=0.05e-3)
    ap.add_argument("--nseg", type=int, default=2)
    ap.add_argument("--tol", type=float, default=0.10,
                    help="relative error gate on |Z_in|")
    args = ap.parse_args(argv)

    w = args.rows * args.cell
    z0_line = stripline_z0(args.eps_r, w, args.b)
    beta = 2.0 * np.pi * args.freq * np.sqrt(args.eps_r) / C0
    print(f"stripline w={w * 1e3:.2f} mm, b={args.b * 1e3:.3f} mm, "
          f"eps_r={args.eps_r}: Z0 = {z0_line:.2f} ohm, "
          f"beta = {beta:.3f} rad/m, f = {args.freq / 1e9:.2f} GHz")
    ok = True
    for length in args.lengths:
        s11, z_in, size = solve(length, args.cell, args.rows, args.b, args.h2,
                                args.eps_r, args.radius, args.nseg, args.freq)
        z_ref = 1j * z0_line * np.tan(beta * length)
        err = abs(z_in - z_ref) / abs(z_ref) if abs(z_ref) > 0 else abs(z_in)
        ok &= err < args.tol
        print(f"l = {length * 1e3:6.2f} mm  beta l = {beta * length:6.3f}  "
              f"({size} unknowns)  Z_in = {z_in.real:+8.3f}{z_in.imag:+9.3f}j  "
              f"ref {z_ref.real:+8.3f}{z_ref.imag:+9.3f}j  "
              f"|err| {err * 100:5.2f} %")
    print(f"\n{'PASS' if ok else 'FAIL'}  (|Z_in - j Z0 tan(beta l)| < "
          f"{args.tol * 100:.0f} %)")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
