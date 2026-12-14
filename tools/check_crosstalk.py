"""Two traces on two layers, 10 mm apart: the crosstalk the solver can do.

The requested board (50 mm lines, 10 mm apart, 4 ports) is ~20 000 unknowns and
needs multi-port support; this runs the same *topology* at a size the dense
assembly can afford, so the coupling physics is exercised end to end:

    L1  trace at z = 0          (one row of cells)
    L2  trace at z = h/2        (one row of cells, 2 mm to the side)
    L3  ground at z = h

Port 1 drives L1's near end; ports 2, 3 and 4 are 50 ohm loads at L2-near,
L1-far and L2-far, exactly as the 2-D reference `tools/coupled_line.py` assumes,
so the two numbers are comparable.

    $env:PYTHONPATH='src'
    python tools/check_crosstalk.py
    python tools/check_crosstalk.py --ncell 12 --sep 4 --freqs 1e9
"""

from __future__ import annotations

import argparse
import os
import sys

import numpy as np

from mom2d.basis import RooftopSpace, X
from mom2d.geometry import BBox, CellSet, GridSpec
from mom2d.greens.layered import LayeredGreen
from mom2d.mode_port import mode_amplitudes, reflection
from mom2d.stackup import Layer, Stackup
from mom2d.via_assembly import assemble_block
from mom2d.vertical import ZSegment

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from coupled_line import capacitance_matrix, s_parameters   # noqa: E402

C0 = 299792458.0


def chain(z0, z1, x, y, r, nseg):
    nodes = np.linspace(z0, z1, nseg + 1)
    return [ZSegment(nodes[max(k - 1, 0)], nodes[min(k + 1, nseg)], z,
                     x_m=x, y_m=y, radius_m=r) for k, z in enumerate(nodes)]


def run(ncell, rows, cell, b, h2, sep_rows, eps_r, radius, nseg, freq, r_load):
    length = ncell * cell
    width = rows * cell
    w = cell                       # the trace is one cell wide
    grid = GridSpec(cell, BBox(0.0, 0.0, length, width))
    m0 = np.zeros((rows, ncell), dtype=bool)
    m1 = np.zeros((rows, ncell), dtype=bool)
    m0[0, :] = True
    m1[sep_rows, :] = True
    occ = {0: m0, 1: m1}
    # only the rows that carry metal can have terminals
    terms = ((0, X, 0, 0), (0, X, ncell, 0),
             (1, X, 0, sep_rows), (1, X, ncell, sep_rows))
    space = RooftopSpace(CellSet(grid=grid, occupancy=occ), terminals=terms)

    green = LayeredGreen(Stackup((Layer("d", b, eps_r=eps_r, tan_delta=0.0),)),
                         top="open", bottom="pec")

    per = nseg + 1
    chains = [
        chain(0.0, b, length, 0.5 * cell, radius, nseg),          # L1 far
        chain(h2, b, length, (sep_rows + 0.5) * cell, radius, nseg),  # L2 far
        chain(h2, b, 0.0, (sep_rows + 0.5) * cell, radius, nseg),     # L2 near
    ]
    verticals = [e for c in chains for e in c]

    def right(layer, iy):
        hits = [k for k, u in enumerate(space.unknowns)
                if u.layer == layer and u.terminal and u.axis == X
                and u.ix == ncell - 1 and u.iy == iy]
        return hits[0]

    def left(layer, iy):
        hits = [k for k, u in enumerate(space.unknowns)
                if u.layer == layer and u.terminal and u.axis == X
                and u.ix == -1 and u.iy == iy]
        return hits[0]

    merges = {0: right(0, 0), per: right(1, sep_rows),
              2 * per: left(1, sep_rows)}
    block = assemble_block(space, verticals, green, freq, layer_z_m={0: 0.0, 1: h2},
                           merges=merges, n_z=11, order=2)

    z = block.z.copy()
    cols = [block.index(block.n_horizontal + i * per) for i in (0, 1, 2)]
    for c in cols:
        z[c, c] += r_load
    b_vec = block.rhs(horizontal={left(0, 0): 1.0})
    x = np.linalg.solve(z, b_vec)

    from mom2d.line import hammerstad_microstrip
    _, _, ee = hammerstad_microstrip(w, b, eps_r)
    gamma = 1j * 2 * np.pi * freq * np.sqrt(ee) / C0
    cur = block.currents(x)
    prof = {}
    for k, u in enumerate(space.unknowns):
        if u.layer != 0 or u.axis != X:
            continue
        prof[u.ix + 1] = prof.get(u.ix + 1, 0.0) + cur[k]
    ka, kb = max(2, 2), ncell - 3
    a, bb = mode_amplitudes(prof[ka], prof[kb], ka * cell, kb * cell, gamma)
    s11 = reflection(a, bb, 0.0, gamma)
    # the solver's port is an ideal 1 V gap, so the transfer ratios are V/V1
    # with V1 = 1 (the same convention as mom2d.two_port; *not* power waves)
    s21 = x[cols[2]] * r_load
    s31 = x[cols[0]] * r_load
    s41 = x[cols[1]] * r_load
    return s11, s21, s31, s41


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ncell", type=int, default=20)
    ap.add_argument("--rows", type=int, default=5)
    ap.add_argument("--sep-rows", type=int, default=4)
    ap.add_argument("--cell", type=float, default=0.5e-3)
    ap.add_argument("--b", type=float, default=0.508e-3)
    ap.add_argument("--h2", type=float, default=0.254e-3)
    ap.add_argument("--eps-r", type=float, default=3.66)
    ap.add_argument("--radius", type=float, default=0.05e-3)
    ap.add_argument("--nseg", type=int, default=2)
    ap.add_argument("--z0", type=float, default=50.0)
    ap.add_argument("--freqs", type=float, nargs="+", default=[1e9, 2e9, 3e9])
    args = ap.parse_args(argv)

    sep = args.sep_rows * args.cell
    w = args.cell
    print(f"L1 z=0, L2 z={args.h2*1e3:.3f} mm, L3 z={args.b*1e3:.3f} mm; "
          f"traces {args.ncell*args.cell*1e3:.1f} mm x {w*1e3:.2f} mm, "
          f"{sep*1e3:.1f} mm apart, eps_r {args.eps_r}")
    c, vac = capacitance_matrix(w, args.b, args.h2, sep, args.eps_r, n=32)
    ref = {f: v for f, *v in s_parameters(c, vac, args.ncell * args.cell,
                                          args.freqs, z0=args.z0)}

    hdr = (f"{'f/GHz':>6}{'port':>6}{'MoM |S|':>10}{'2-D |S|':>10}{'diff':>9}"
           f"{'MoM/dB':>9}{'2-D/dB':>9}")
    print("\n" + hdr)
    for f in args.freqs:
        s11, s21, s31, s41 = run(args.ncell, args.rows, args.cell, args.b,
                                 args.h2, args.sep_rows, args.eps_r, args.radius,
                                 args.nseg, f, args.z0)
        r11, r21, r31, r41 = ref[f]
        for name, a_, b_ in (("S11", s11, r11), ("S21", s21, r21),
                             ("S31", s31, r31), ("S41", s41, r41)):
            da = 20 * np.log10(max(abs(a_), 1e-12))
            db = 20 * np.log10(max(abs(b_), 1e-12))
            print(f"{f/1e9:6.2f}{name:>6}{abs(a_):10.4f}{abs(b_):10.4f}"
                  f"{da-db:9.2f}{da:9.1f}{db:9.1f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
