"""The literal board: 50 mm, 10 mm apart, 0.5 mm wide, four via-fed ports.

This is the geometry the project was asked for: two microstrips, one on L1 and
one on L2, a dedicated ground on L3, a port at each end of each trace.  A port
is the terminal ramp welded to a via that reaches the ground (ADR 0007/0012),
which is why the driven port here is a via and not the one-cell ideal gap that
`check_crosstalk.py` uses.

The 2-D reference `tools/coupled_line.py` uses the same convention: an ideal
1 V source at port 1 and `Z0` at the other three, so the two numbers are
comparable.  Its air box is now open (see that module's docstring), which is
what makes it usable at 10 mm at all.

    $env:PYTHONPATH='src'
    python tools/check_board.py                      # 0.5 mm cells, dense
    python tools/check_board.py --cell 0.25e-3       # rows follow the width
    python tools/check_board.py --horizontal fft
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

B, H2, EPS, RADIUS = 0.508e-3, 0.254e-3, 3.66, 0.05e-3


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--length", type=float, default=50e-3)
    ap.add_argument("--width", type=float, default=0.5e-3)
    ap.add_argument("--sep", type=float, default=10e-3,
                    help="centre-to-centre separation")
    ap.add_argument("--cell", type=float, default=0.5e-3)
    ap.add_argument("--b", type=float, default=B)
    ap.add_argument("--h2", type=float, default=H2)
    ap.add_argument("--eps-r", type=float, default=EPS)
    ap.add_argument("--radius", type=float, default=RADIUS)
    ap.add_argument("--nseg", type=int, default=2)
    ap.add_argument("--z0", type=float, default=50.0)
    ap.add_argument("--freqs", type=float, nargs="+", default=[1e9])
    ap.add_argument("--horizontal", choices=("dense", "fft"), default="dense")
    ap.add_argument("--ports", choices=("via", "line"), default="via",
                    help="via = the board's port (strip end welded to a via); "
                         "line = source and load on the strip's own end ramp, "
                         "no via, which isolates the line coupling")
    args = ap.parse_args(argv)

    rows = max(1, int(round(args.width / args.cell)))
    ncell = max(2, int(round(args.length / args.cell)))
    gap_cells = int(round((args.sep - rows * args.cell) / args.cell))
    if gap_cells < 1:
        raise SystemExit("separation must be at least one cell wider than the trace")
    width = rows * args.cell
    length = ncell * args.cell
    centres = (rows + gap_cells) * args.cell

    c, vac = capacitance_matrix(width, args.b, args.h2, centres, args.eps_r, n=24)

    db = lambda v: 20 * np.log10(max(abs(v), 1e-30))
    print(f"board: {length*1e3:.1f} x {width*1e3:.2f} mm, centres {centres*1e3:.2f} mm, "
          f"gap {(centres - width)*1e3:.2f} mm, b {args.b*1e3:.3f} mm, "
          f"h2 {args.h2*1e3:.3f} mm, eps_r {args.eps_r}")
    print(f"  cell {args.cell*1e3:.3f} mm, {rows} row(s)/trace, "
          f"{gap_cells} cells between the traces, {args.horizontal} path, "
          f"{args.ports} ports")
    print("  C' / pF/m =", np.array2string(c * 1e12, precision=3))

    ok = True
    for f in args.freqs:
        t0 = time.perf_counter()
        model = build_model(ncell, rows, args.cell, args.b, args.h2, gap_cells,
                            args.eps_r, args.radius, args.nseg, f,
                            horizontal=args.horizontal, ports=args.ports)
        t_block = time.perf_counter() - t0
        solver = None
        t_tab = 0.0
        if args.horizontal == "fft":
            t0 = time.perf_counter()
            solver = fft_solver(model.block, model.space, model.green, f,
                                layer_z_m=model.layer_z_m, tol=1e-12)
            t_tab = time.perf_counter() - t0
        t0 = time.perf_counter()
        pm = transfer_matrix(model.block, model.ports, z0=args.z0, freq_hz=f,
                             solver=solver)
        t_solve = time.perf_counter() - t0

        r = s_parameters(c, vac, length, [f], z0=args.z0)[0]
        nex, fex, thru = abs(pm.s[1, 0]), abs(pm.s[3, 0]), abs(pm.s[2, 0])
        rat = (abs(r[4]) / abs(r[2])) / (fex / nex)

        print(f"\nf = {f/1e9:.2f} GHz   {model.block.size} unknowns   "
              f"assemble {t_block:.1f} s"
              + (f" + tables {t_tab:.1f} s" if solver else "")
              + f", 4 solves {t_solve:.1f} s")
        if solver is not None:
            worst = max(solver.residuals) if solver.residuals else 0.0
            print(f"  GMRES worst residual {worst:.1e}   "
                  f"[{solver.n_full}+{solver.n_terminal} horizontal]")
            ok &= worst < 1e-9
        print(f"  NEXT   MoM {db(nex):8.2f} dB    2-D {db(r[2]):8.2f} dB")
        print(f"  FEXT   MoM {db(fex):8.2f} dB    2-D {db(r[4]):8.2f} dB")
        print(f"  thru   MoM {thru:8.4f}         2-D {abs(r[3]):8.4f}")
        print(f"  FEXT/NEXT  MoM {db(fex/nex):6.2f} dB   2-D {db(abs(r[4])/abs(r[2])):6.2f} dB")
        print(f"  ratio-of-ratios {rat:.3f} ({abs(db(rat)):.2f} dB)")
        print(f"  reciprocity {pm.reciprocity():.1e}   passivity {pm.passivity():.1e}"
              f"   unitarity {pm.unitarity():.1e}"
              "   (transfer convention: informational)")

    if solver is not None:
        print(f"\nGATE {'PASS' if ok else 'FAIL'}  (GMRES residual < 1e-9)")
    else:
        print("\nno gate on the dense path; the 2-D comparison is port-limited "
              "(the via pair alone couples harder, ADR 0012)")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
