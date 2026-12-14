"""Even/odd on a **symmetric coplanar pair**: the modal arbitration.

The board's pair is asymmetric (78 ohm surface line against a 50 ohm buried
one), so ``S11 +/- S12`` mixes both eigenmodes and its sign has no meaning
(measured 2026-11-05).  Put both traces on the same plane and the combination
*is* the eigenmode drive, so the split becomes a physical quantity and the two
formulations can be compared on it.

Geometry: two 3 mm coplanar strips, 2 mm gap (5 mm centres), 6 mm long,
0.508 mm of eps_r 3.66, 1 GHz, 50 ohm ports.

    $env:PYTHONPATH='src'
    python tools/check_even_odd.py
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


def modal(S, z0):
    """(Z_even, Z_odd) from the two near ports driven in phase / antiphase."""
    ge = S[0, 0] + S[0, 1]
    go = S[0, 0] - S[0, 1]
    return (z0 * (1 + ge) / (1 - ge), z0 * (1 + go) / (1 - go))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--length", type=float, default=6e-3)
    ap.add_argument("--width", type=float, default=3e-3)
    ap.add_argument("--sep", type=float, default=5e-3)
    ap.add_argument("--cell", type=float, default=0.5e-3)
    ap.add_argument("--b", type=float, default=0.508e-3)
    ap.add_argument("--h2", type=float, default=0.254e-3)
    ap.add_argument("--freq", type=float, default=1e9)
    ap.add_argument("--eps", type=float, default=3.66)
    ap.add_argument("--z0", type=float, default=50.0)
    args = ap.parse_args(argv)

    ncell = int(round(args.length / args.cell))
    rows = max(1, int(round(args.width / args.cell)))
    width = rows * args.cell
    gap = int(round((args.sep - width) / args.cell))

    print(f"coplanar: {width*1e3:.1f} mm strips, {args.sep*1e3:.1f} mm centres, "
          f"{args.length*1e3:.0f} mm, b {args.b*1e3:.3f} mm, eps {args.eps}, "
          f"{args.freq/1e9:.2f} GHz, z0 {args.z0:.0f}")

    c, vac = capacitance_matrix(width, args.b, 0.0, args.sep, args.eps, n=24)
    S2 = s_matrix_4port(c, vac, args.length, args.freq, args.z0)

    m = build_model(ncell, rows, args.cell, args.b, args.h2, gap, args.eps,
                    0.05e-3, 2, args.freq, horizontal="fft", ports="line",
                    coplanar=True)
    solver = fft_solver(m.block, m.space, m.green, args.freq,
                        layer_z_m=m.layer_z_m)
    pm = s_matrix(m.block, m.ports, z0=args.z0, freq_hz=args.freq, solver=solver)

    print(f"{'':>8}{'Z_even':>10}{'Z_odd':>10}{'|odd/even|':>12}"
          f"{'split %':>10}")
    for name, S in (("2-D", S2), ("2.5D", pm.s)):
        ze, zo = modal(S, args.z0)
        r = abs(zo) / abs(ze)
        print(f"{name:>8}{abs(ze):10.2f}{abs(zo):10.2f}{r:12.5f}"
              f"{100 * (r - 1):10.2f}")
    ze2, zo2 = modal(S2, args.z0)
    ze5, zo5 = modal(pm.s, args.z0)
    print(f"  reciprocity 2-D {np.abs(S2 - S2.T).max():.1e}  "
          f"2.5D {np.abs(pm.s - pm.s.T).max():.1e}")
    print(f"  even d {100 * (abs(ze5) / abs(ze2) - 1):+.2f} %   "
          f"odd d {100 * (abs(zo5) / abs(zo2) - 1):+.2f} %")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
