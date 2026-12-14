"""FEXT vs length, and the eps_r = 1 control: what the far-end bias is not.

Two measured questions, both on the 6-row / 3 mm / 5 mm-centre via-fed 4-port:

* does the excess over the 2-D reference shrink with length?  A
  length-independent via path would; it grows instead.
* is the residual the slab's TM0 surface wave?  At ``eps_r = 1`` that mode does
  not exist; the excess stays.

    $env:PYTHONPATH='src'
    python tools/check_fext_length.py
    python tools/check_fext_length.py --lengths 6e-3 24e-3 --eps 3.66 1.0
    python tools/check_fext_length.py --cell 0.25e-3 --ports line
    python tools/check_fext_length.py --load diagonal
"""

from __future__ import annotations

import argparse
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from check_multiport import build_model                     # noqa: E402
from coupled_line import capacitance_matrix, s_parameters   # noqa: E402

from mom2d.fft_ports import fft_solver                   # noqa: E402
from mom2d.multiport import transfer_matrix             # noqa: E402

B, H2, RADIUS, NSEG = 0.508e-3, 0.254e-3, 0.05e-3, 2
CELL, ROWS, SEP = 0.5e-3, 6, 5e-3
db = lambda v: 20 * np.log10(max(abs(v), 1e-30))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--lengths", type=float, nargs="+",
                    default=[6e-3, 12e-3, 24e-3])
    ap.add_argument("--eps", type=float, nargs="+", default=[3.66, 1.0])
    ap.add_argument("--width", type=float, default=3e-3)
    ap.add_argument("--sep", type=float, default=SEP)
    ap.add_argument("--cell", type=float, default=CELL,
                    help="lateral cell; rows are recomputed to keep 3 mm width "
                         "and 5 mm centres")
    ap.add_argument("--load", choices=("rank1", "diagonal"), default="rank1",
                    help="rank1 = one Z0 across the port (physical); diagonal "
                         "= the superseded per-row n*Z0 model")
    ap.add_argument("--via-stride", type=int, default=1,
                    help="one via every N rows: refine the strip without "
                         "densifying the via fence")
    ap.add_argument("--ports", choices=("via", "line"), default="via",
                    help="via = the board's port (strip to ground); line = the "
                         "strip's own end ramps, no via")
    ap.add_argument("--via-rows", choices=("all", "centre", "node"), default="all",
                    help="one via per port at the strip centre, welded to the "
                         "whole end (node), or a fence")
    ap.add_argument("--freq", type=float, default=1e9)
    ap.add_argument("--z0", type=float, default=50.0)
    args = ap.parse_args(argv)
    cell = float(args.cell)
    rows = max(1, int(round(float(args.width) / cell)))
    width = rows * cell
    sep = float(args.sep)

    print(f"{rows} rows, {width * 1e3:.1f} mm wide, "
          f"{sep * 1e3:.1f} mm centres, cell {cell * 1e3:.3f} mm, "
          f"{args.ports} ports, {args.load} load")
    print(f"{'L/mm':>6}{'eps':>6}{'unknowns':>9}{'NEXT':>9}{'FEXT':>9}"
          f"{'thru':>8}{'2-D NEXT':>10}{'2-D FEXT':>10}{'dNEXT':>7}{'dFEXT':>7}")
    for length in args.lengths:
        for eps in args.eps:
            ncell = int(round(length / cell))
            gap_cells = int(round((sep - width) / cell))
            t0 = time.perf_counter()
            m = build_model(ncell, rows, cell, B, H2, gap_cells, eps, RADIUS,
                            NSEG, args.freq, horizontal="fft", load=args.load,
                            via_stride=args.via_stride, ports=args.ports,
                            via_rows=args.via_rows)
            solver = fft_solver(m.block, m.space, m.green, args.freq,
                                layer_z_m=m.layer_z_m)
            pm = transfer_matrix(m.block, m.ports, z0=args.z0,
                                 freq_hz=args.freq, solver=solver)
            c, vac = capacitance_matrix(width, B, H2, sep, eps, n=24)
            r = s_parameters(c, vac, length, [args.freq], z0=args.z0)[0]
            nex, fex = abs(pm.s[1, 0]), abs(pm.s[3, 0])
            res = max(solver.residuals) if solver.residuals else float("nan")
            print(f"{length*1e3:6.0f}{eps:6.2f}{m.block.size:9d}"
                  f"{db(nex):9.2f}{db(fex):9.2f}{abs(pm.s[2, 0]):8.4f}"
                  f"{db(r[2]):10.2f}{db(r[4]):10.2f}"
                  f"{db(nex)-db(r[2]):+7.2f}{db(fex)-db(r[4]):+7.2f}"
                  f"   ({time.perf_counter()-t0:.0f} s, res {res:.1e})",
                  flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
