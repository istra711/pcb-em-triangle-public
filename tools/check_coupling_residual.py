"""Is the coupled residual a fixed port term or proportional to the line?

At 6 mm the solve's mutual term is 1.75x below the 2-D reference; at 45 mm the
even/odd split agrees to 0.05 %.  Two readings:

* a fixed, port-local coupling between the two 50 ohm terminations, which the
  transmission-line model has no place for -- then the complex residual
  ``S_2d - S_mom`` is the same at every length;
* a coupling coefficient that is wrong -- then the residual scales with L.

This prints the complex residual of the near-end coupling for a length series.

    $env:PYTHONPATH='src'
    python tools/check_coupling_residual.py
"""

from __future__ import annotations

import argparse
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from check_multiport import build_model                      # noqa: E402
from coupled_line import capacitance_matrix, s_matrix_4port  # noqa: E402
from mom2d.fft_ports import fft_solver                       # noqa: E402
from mom2d.multiport import s_matrix                         # noqa: E402

db = lambda v: 20.0 * np.log10(max(abs(v), 1e-30))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--lengths", type=float, nargs="+",
                    default=[6e-3, 12e-3, 24e-3])
    ap.add_argument("--width", type=float, default=3e-3)
    ap.add_argument("--sep", type=float, default=5e-3)
    ap.add_argument("--cell", type=float, default=0.5e-3)
    ap.add_argument("--b", type=float, default=0.508e-3)
    ap.add_argument("--h2", type=float, default=0.254e-3)
    ap.add_argument("--freq", type=float, default=1e9)
    ap.add_argument("--eps", type=float, default=3.66)
    ap.add_argument("--z0", type=float, default=50.0)
    args = ap.parse_args(argv)

    rows = max(1, int(round(args.width / args.cell)))
    width = rows * args.cell
    gap = int(round((args.sep - width) / args.cell))
    print(f"coplanar {width*1e3:.1f} mm strips, {args.sep*1e3:.1f} mm centres, "
          f"{args.freq/1e9:.2f} GHz")
    print(f"{'L/mm':>6}{'2-D S21':>10}{'2.5D S21':>10}{'residual':>10}"
          f"{'arg res':>9}{'res*L/m':>10}")
    for L in args.lengths:
        ncell = int(round(L / args.cell))
        c, vac = capacitance_matrix(width, args.b, 0.0, args.sep, args.eps, n=24)
        S2 = s_matrix_4port(c, vac, L, args.freq, args.z0)
        m = build_model(ncell, rows, args.cell, args.b, args.h2, gap, args.eps,
                        0.05e-3, 2, args.freq, horizontal="fft", ports="line",
                        coplanar=True)
        solver = fft_solver(m.block, m.space, m.green, args.freq,
                            layer_z_m=m.layer_z_m)
        S5 = s_matrix(m.block, m.ports, z0=args.z0, freq_hz=args.freq,
                      solver=solver).s
        r = S2[1, 0] - S5[1, 0]
        print(f"{L*1e3:6.0f}{db(S2[1, 0]):10.2f}{db(S5[1, 0]):10.2f}"
              f"{db(r):10.2f}{np.degrees(np.angle(r)):9.1f}{abs(r)*L*1e3:10.2e}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
