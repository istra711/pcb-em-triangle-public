"""The sign of the mutual coupling, without a standing wave.

The even/odd split disagreed in sign between the 2-D and the solve, but a
standing wave can flip the sign of |Z_even|/|Z_odd| through the phase of S12.
This reads the quantity that carries the sign directly: the **open-circuit
transfer impedance**

    Z = z0 (I + S) (I - S)^-1 ,      Z21 = V2 / I1 with port 2 open,

i.e. "drive line 1, read the voltage on line 2".  For a capacitive pair at low
frequency Z21 = 1/(j w C) off the diagonal, so Im(Z21) > 0 goes with C12 < 0.

    $env:PYTHONPATH='src'
    python tools/check_mutual_sign.py
    python tools/check_mutual_sign.py --length 45e-3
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


def z_from_s(S, z0):
    """Open-circuit impedance matrix for equal real reference impedances."""
    I = np.eye(S.shape[0])
    return z0 * (I + S) @ np.linalg.inv(I - S)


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
    ap.add_argument("--buried", action="store_true",
                    help="two-layer pair instead of coplanar")
    args = ap.parse_args(argv)

    ncell = int(round(args.length / args.cell))
    rows = max(1, int(round(args.width / args.cell)))
    width = rows * args.cell
    gap = int(round((args.sep - width) / args.cell))
    coplanar = not args.buried

    print(f"{'coplanar' if coplanar else 'L1/L2 pair'}: {width*1e3:.1f} mm strips, "
          f"{args.sep*1e3:.1f} mm centres, {args.length*1e3:.0f} mm, "
          f"{args.freq/1e9:.2f} GHz")

    h2 = 0.0 if coplanar else args.h2
    c, vac = capacitance_matrix(width, args.b, h2, args.sep, args.eps, n=24)
    S2 = s_matrix_4port(c, vac, args.length, args.freq, args.z0)

    m = build_model(ncell, rows, args.cell, args.b, args.h2, gap, args.eps,
                    0.05e-3, 2, args.freq, horizontal="fft", ports="line",
                    coplanar=coplanar)
    solver = fft_solver(m.block, m.space, m.green, args.freq,
                        layer_z_m=m.layer_z_m)
    S5 = s_matrix(m.block, m.ports, z0=args.z0, freq_hz=args.freq,
                  solver=solver).s

    print(f"{'':>6}{'cond(I-S)':>11}{'|S^H S - I|':>13}{'Z11':>22}{'Z21':>22}"
          f"{'arg Z21':>9}{'|Z21/Z11|':>11}")
    for name, S in (("2-D", S2), ("2.5D", S5)):
        cond = np.linalg.cond(np.eye(4) - S)
        unit = np.abs(S.conj().T @ S - np.eye(4)).max()
        Z = z_from_s(S, args.z0)
        z11, z21 = Z[0, 0], Z[1, 0]
        print(f"{name:>6}{cond:11.1f}{unit:13.1e}{z11.real:+10.2f}{z11.imag:+11.2f}"
              f"{z21.real:+10.3f}{z21.imag:+11.3f}"
              f"{np.degrees(np.angle(z21)):9.1f}{abs(z21 / z11):11.3e}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
