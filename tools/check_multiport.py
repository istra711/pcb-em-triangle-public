"""The 4-port at an arbitrary number of rows per trace.

With one row per trace the strip is one cell wide, so the current is uniform
across it and the odd-mode edge concentration is absent -- the suspected reason
the solver's FEXT comes out equal to NEXT while the 2-D reference puts it 12 dB
lower.  An even row count cannot help (a symmetric strip forces ``[a, a]``); the
first genuine freedom is 4 rows, ``[a, b, b, a]``.

A full-width port on ``r`` rows is **one resistor** across them, not ``r`` of
them: the rows share a voltage and the current splits by the mode (see
`mom2d.multiport`).  The superseded per-row ``Z0/r`` and ``n * Z0`` loads are
still selectable with ``--load diagonal`` for the A/B measurement.

    $env:PYTHONPATH='src'
    python tools/check_multiport.py --rows 4 --cell 0.5e-3 --sep 20 --freqs 1e9
"""

from __future__ import annotations

import argparse
import os
import sys

from dataclasses import dataclass, field

import numpy as np

from mom2d.basis import RooftopSpace, X
from mom2d.geometry import BBox, CellSet, GridSpec
from mom2d.greens.layered import LayeredGreen
from mom2d.multiport import Port, s_matrix, transfer_matrix
from mom2d.stackup import Layer, Stackup
from mom2d.via_assembly import assemble_block
from mom2d.vertical import ZSegment

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from coupled_line import capacitance_matrix, s_parameters   # noqa: E402


def chain(z0, z1, x, y, r, nseg):
    nodes = np.linspace(z0, z1, nseg + 1)
    return [ZSegment(nodes[max(k - 1, 0)], nodes[min(k + 1, nseg)], z,
                     x_m=x, y_m=y, radius_m=r) for k, z in enumerate(nodes)]


@dataclass
class Model:
    """Everything a caller needs to (re)build the operator around the block."""

    block: object
    ports: list
    space: RooftopSpace
    grid: GridSpec
    green: LayeredGreen
    layer_z_m: dict = field(default_factory=dict)


def build_model(ncell, rows, cell, b, h2, sep, eps_r, radius, nseg, freq,
                horizontal="dense", ports="via", load="rank1",
                via_stride=1, via_rows="all", coplanar=False) -> Model:
    """``sep`` is the gap in cells between the two traces' nearest edges.

    ``ports="via"`` (the default) is the board's port: a via welds the strip end
    to the ground and the source/load sit on the merged unknown.  ``ports="line"``
    puts them on the strip's own end ramps, with no via at all, which is the
    diagnostic that separates line coupling from port coupling.

    ``load="rank1"`` is one ``Z0`` across the whole port (the physical lumped
    port); ``"diagonal"`` is the superseded per-row model, kept for the A/B
    measurement in ``tools/check_fext_length.py``.

    ``via_stride`` decouples the via count from the transverse mesh: at stride
    2 and 12 rows the strip is refined to half a cell while the port keeps six
    vias at the original 0.5 mm spacing.  Without it, a refinement changes the
    via fence as well, and the two effects cannot be separated.

    ``via_rows="centre"`` puts *one* via per port, at the middle of the strip:
    that is the board's port (the requirement is one connection from the strip
    to the ground plane), and unlike a fence it does not change when the strip
    is refined.

    ``via_rows="node"`` is the same single via but *welded to every row of the
    strip end* (a Kirchhoff node, ``I_via = sum_k I_k``), i.e. the end is a pad
    and the via lands on the pad.  Without the node the rows beside the via are
    open at the edge and the line is nearly choked (through 0.01); with it the
    lateral current has somewhere to go and the geometry no longer changes when
    the strip is refined.
    """
    if ports not in ("via", "line"):
        raise ValueError(f"ports must be 'via' or 'line', got {ports!r}")
    length = ncell * cell
    n_rows = 2 * rows + sep
    grid = GridSpec(cell, BBox(0.0, 0.0, length, n_rows * cell))
    m0 = np.zeros((n_rows, ncell), dtype=bool)
    m1 = np.zeros((n_rows, ncell), dtype=bool)
    m0[:rows, :] = True
    if coplanar:
        # both traces on the same plane: the symmetric pair the even/odd
        # decomposition needs, and the case the 2-D reference reads at h2 = 0
        m0[rows + sep:, :] = True
        occupancy = {0: m0}
        terms = tuple((0, X, e, iy) for e in (0, ncell)
                      for iy in list(range(rows))
                      + list(range(rows + sep, n_rows)))
        zmap = {0: 0.0}
        lay2 = 0
    else:
        m1[rows + sep:, :] = True
        occupancy = {0: m0, 1: m1}
        terms = tuple((lay, X, e, iy)
                      for lay in (0, 1)
                      for e in (0, ncell)
                      for iy in (range(rows) if lay == 0
                                 else range(rows + sep, n_rows)))
        zmap = {0: 0.0, 1: h2}
        lay2 = 1
    space = RooftopSpace(CellSet(grid=grid, occupancy=occupancy),
                         terminals=terms)
    green = LayeredGreen(Stackup((Layer("d", b, eps_r=eps_r, tan_delta=0.0),)),
                         top="open", bottom="pec")
    verticals, merges, ends = [], {}, {}
    node = via_rows == "node"
    if node or via_rows == "centre":
        offsets = [rows // 2]
    elif via_rows in (None, "all"):
        offsets = list(range(0, rows, via_stride))
    else:
        offsets = [int(o) for o in via_rows]
    if ports == "via":
        for lay, zlo, iy0 in ((0, 0.0, 0), (lay2, 0.0 if coplanar else h2, rows + sep)):
            for off in offsets:
                iy = iy0 + off
                for edge in (0, ncell):
                    base = len(verticals)
                    verticals += chain(zlo, b, edge * cell, (iy + 0.5) * cell,
                                       radius, nseg)
                    ends[(lay, iy, edge)] = base

    def term(lay, iy, edge):
        ix = -1 if edge == 0 else ncell - 1
        hits = [k for k, u in enumerate(space.unknowns)
                if u.layer == lay and u.terminal and u.axis == X
                and u.ix == ix and u.iy == iy]
        if len(hits) != 1:
            raise RuntimeError(f"{lay},{iy},{edge}: {len(hits)} terminals")
        return hits[0]

    if ports == "via":
        for (lay, iy, edge), base in ends.items():
            if node:
                ix = -1 if edge == 0 else ncell - 1
                iys = sorted({u.iy for u in space.unknowns
                              if u.layer == lay and u.terminal and u.axis == X
                              and u.ix == ix})
                merges[base] = [(term(lay, k, edge), 1.0) for k in iys]
            else:
                merges[base] = term(lay, iy, edge)

    block = assemble_block(space, verticals, green, freq,
                           layer_z_m=zmap, merges=merges,
                           n_z=11, order=2, horizontal=horizontal)

    if ports == "via":
        def bundle(lay, edge, iy0):
            return tuple(ends[(lay, iy0 + off, edge)] for off in offsets)
        ports_ = [Port("P1_L1_left", bundle(0, 0, 0), load=load),
                  Port("P2_L2_left", bundle(lay2, 0, rows + sep), load=load),
                  Port("P3_L1_right", bundle(0, ncell, 0), load=load),
                  Port("P4_L2_right", bundle(lay2, ncell, rows + sep), load=load)]
    else:
        def line_bundle(lay, edge, iy0):
            return tuple(term(lay, iy, edge) for iy in range(iy0, iy0 + rows))
        ports_ = [Port("P1_L1_left", line_bundle(0, 0, 0), horizontal=True,
                       load=load),
                  Port("P2_L2_left", line_bundle(lay2, 0, rows + sep),
                       horizontal=True, load=load),
                  Port("P3_L1_right", line_bundle(0, ncell, 0),
                       horizontal=True, load=load),
                  Port("P4_L2_right", line_bundle(lay2, ncell, rows + sep),
                       horizontal=True, load=load)]
    return Model(block=block, ports=ports_, space=space, grid=grid, green=green,
                 layer_z_m=zmap)


def build(ncell, rows, cell, b, h2, sep, eps_r, radius, nseg, freq,
          horizontal="dense", ports="via", load="rank1", via_stride=1,
          via_rows="all"):
    model = build_model(ncell, rows, cell, b, h2, sep, eps_r, radius, nseg,
                        freq, horizontal=horizontal, ports=ports, load=load,
                        via_stride=via_stride, via_rows=via_rows)
    return model.block, model.ports


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--ncell", type=int, default=20)
    ap.add_argument("--rows", type=int, default=1, help="rows per trace")
    ap.add_argument("--sep", type=int, default=20, help="gap in cells")
    ap.add_argument("--cell", type=float, default=0.5e-3)
    ap.add_argument("--b", type=float, default=0.508e-3)
    ap.add_argument("--h2", type=float, default=0.254e-3)
    ap.add_argument("--eps-r", type=float, default=3.66)
    ap.add_argument("--radius", type=float, default=0.05e-3)
    ap.add_argument("--nseg", type=int, default=2)
    ap.add_argument("--z0", type=float, default=50.0)
    ap.add_argument("--freqs", type=float, nargs="+", default=[1e9, 2e9, 3e9])
    ap.add_argument("--no-ref", action="store_true")
    ap.add_argument("--kind", choices=("transfer", "thevenin"), default="transfer",
                    help="transfer = ideal 1 V + one Z0 across every other port "
                         "(bundles; the stripline convention); thevenin = a "
                         "50 ohm source behind every port")
    ap.add_argument("--ports", choices=("via", "line"), default="via")
    ap.add_argument("--load", choices=("rank1", "diagonal"), default="rank1")
    ap.add_argument("--via-rows", choices=("all", "centre", "node"), default="all")
    args = ap.parse_args(argv)

    width = args.rows * args.cell
    sep_m = args.sep * args.cell
    print(f"L1 z=0, L2 z={args.h2*1e3:.3f}, L3 z={args.b*1e3:.3f} mm; "
          f"{args.ncell*args.cell*1e3:.1f} mm long, {args.rows} rows/trace "
          f"({width*1e3:.2f} mm wide), centres {sep_m*1e3 + width*1e3:.1f} mm apart")

    c, vac = (None, None)
    if not args.no_ref:
        c, vac = capacitance_matrix(width, args.b, args.h2, sep_m + width,
                                    args.eps_r, n=24, span=4.0)

    ok = True
    for f in args.freqs:
        block, ports = build(args.ncell, args.rows, args.cell, args.b, args.h2,
                             args.sep, args.eps_r, args.radius, args.nseg, f,
                             ports=args.ports, load=args.load,
                             via_rows=args.via_rows)
        pm = (transfer_matrix if args.kind == "transfer" else s_matrix)(
            block, ports, z0=args.z0, freq_hz=f)
        print(f"\nf = {f/1e9:.2f} GHz   {block.size} unknowns   "
              f"{ports[0].rows} rows/port")
        print("        " + "".join(f"{p.name[:2]:>12}" for p in ports))
        for i, p in enumerate(ports):
            print(f"{p.name:>10}" +
                  "".join(f"{20*np.log10(max(abs(pm.s[i, j]), 1e-12)):12.1f}"
                          for j in range(4)))
        print(f"  reciprocity {pm.reciprocity():.2e}   "
              f"passivity {pm.passivity():.2e}   "
              f"unitarity {pm.unitarity():.2e}"
              f"{'  (not applicable: ideal-source convention)' if args.kind == 'transfer' else ''}")
        if args.kind == "thevenin":
            ok &= (pm.reciprocity() < 1e-9 and pm.passivity() < 1e-12
                   and pm.unitarity() < 2e-3)
        else:
            # a transfer matrix with ideal sources is not required to be
            # symmetric or unitary; the through must still be ~1
            ok &= abs(abs(pm.s[2, 0]) - 1.0) < 0.05
        if c is not None:
            r = {ff: v for ff, *v in s_parameters(c, vac, args.ncell * args.cell,
                                                  [f], z0=args.z0)}
            r11, r21, r31, r41 = r[f]
            nex, fex = abs(pm.s[1, 0]), abs(pm.s[3, 0])
            print(f"  NEXT  MoM {20*np.log10(max(nex,1e-12)):7.2f} dB   "
                  f"2-D {20*np.log10(max(abs(r21),1e-12)):7.2f}   "
                  f"ratio-of-ratios {abs(r41)/abs(r21) / (fex/nex):.3f}")
    print(f"\n{'PASS' if ok else 'FAIL'}  (reciprocity < 1e-9, unitarity < 2e-3)")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
