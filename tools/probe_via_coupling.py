"""Via-to-via coupling alone: two ports, 10 mm apart, no traces.

The board's four ports are vias.  If two isolated vias 10 mm apart already
transfer ~-50 dB, then the board's NEXT is dominated by the port structure, not
by the line coupling, and the 2-D reference (which has no vias) cannot be
expected to match it.

    $env:PYTHONPATH='src'
    python tools/probe_via_coupling.py
    python tools/probe_via_coupling.py --sep 2e-3 --freqs 1e9
"""

from __future__ import annotations

import argparse
import sys

import numpy as np

from mom2d.basis import RooftopSpace
from mom2d.geometry import BBox, CellSet, GridSpec
from mom2d.greens.layered import LayeredGreen
from mom2d.stackup import Layer, Stackup
from mom2d.via_assembly import assemble_block
from mom2d.vertical import ZSegment


def chain(z0, z1, x, y, r, nseg):
    nodes = np.linspace(z0, z1, nseg + 1)
    return [ZSegment(nodes[max(k - 1, 0)], nodes[min(k + 1, nseg)], z,
                     x_m=x, y_m=y, radius_m=r) for k, z in enumerate(nodes)]


def run(sep, b, h2, eps_r, radius, nseg, freq, z0):
    cell = 0.5e-3
    ny = int(np.ceil((sep + 2 * cell) / cell)) + 1
    grid = GridSpec(cell, BBox(0.0, 0.0, cell, ny * cell))
    empty = {0: np.zeros((ny, 1), dtype=bool), 1: np.zeros((ny, 1), dtype=bool)}
    space = RooftopSpace(CellSet(grid=grid, occupancy=empty))
    green = LayeredGreen(Stackup((Layer("d", b, eps_r=eps_r),)),
                         top="open", bottom="pec")
    per = nseg + 1
    iy = int(round(sep / cell))
    vias = (chain(0.0, b, 0.5 * cell, 0.5 * cell, radius, nseg)
            + chain(h2, b, 0.5 * cell, (iy + 0.5) * cell, radius, nseg))
    block = assemble_block(space, vias, green, freq,
                           layer_z_m={0: 0.0, 1: h2}, n_z=11, order=2)
    z = block.z.copy()
    rx = block.index(block.n_horizontal + per)      # receiver via base
    z[rx, rx] += z0
    bvec = block.rhs(vertical={0: 1.0})              # drive the other via
    x = np.linalg.solve(z, bvec)
    return abs(x[rx] * z0), block.size


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--sep", type=float, default=10e-3)
    ap.add_argument("--b", type=float, default=0.508e-3)
    ap.add_argument("--h2", type=float, default=0.254e-3)
    ap.add_argument("--eps-r", type=float, default=3.66)
    ap.add_argument("--radius", type=float, default=0.05e-3)
    ap.add_argument("--nseg", type=int, default=2)
    ap.add_argument("--z0", type=float, default=50.0)
    ap.add_argument("--freqs", type=float, nargs="+", default=[1e9])
    args = ap.parse_args(argv)
    print(f"two vias, no traces: radius {args.radius*1e3:.3f} mm, "
          f"heights 0 -> {args.b*1e3:.3f} and {args.h2*1e3:.3f} -> {args.b*1e3:.3f} mm")
    for f in args.freqs:
        v, n = run(args.sep, args.b, args.h2, args.eps_r, args.radius,
                   args.nseg, f, args.z0)
        print(f"  sep {args.sep*1e3:5.2f} mm   f {f/1e9:.2f} GHz   "
              f"|V_rx| {v:.3e}  = {20*np.log10(max(v, 1e-30)):7.2f} dB   "
              f"({n} unknowns)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
