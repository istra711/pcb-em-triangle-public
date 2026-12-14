"""All sixteen S-parameters of the 50 mm / 10 mm board, in dB.

Two things are printed for each launch: the **true scattering matrix** (1 V
behind 50 ohm at every port, ``S = 2V - 1`` on the diagonal) from the 2-D
reference and from the 2.5D solve.  This is the matrix an engineer means by
"the S-parameters", so it is reciprocal and, because the model is lossless,
unitary: each column's ``sum |S|^2`` is 1.0000.

Do not confuse it with the "through 0.646" in the earlier tables: those used the
ideal-source convention (1 V with no source impedance, 50 ohm on the others),
where the through is a *voltage* ratio V(L)/V(0) and the input mismatch is not
divided out.  Here S31 = -0.81 dB and S11 = -7.71 dB, and 10^(-0.81/10) +
10^(-7.71/10) = 1.

    $env:PYTHONPATH='src'
    python tools/board_sparams.py --launch lumped
    python tools/board_sparams.py --launch via
"""

from __future__ import annotations

import argparse
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from check_multiport import build_model                     # noqa: E402
from coupled_line import capacitance_matrix, s_matrix_4port  # noqa: E402
from mom2d.fft_ports import fft_solver                      # noqa: E402
from mom2d.multiport import s_matrix                        # noqa: E402

db = lambda v: 20.0 * np.log10(max(abs(v), 1e-30))
NAMES = ("P1 L1-near", "P2 L2-near", "P3 L1-far", "P4 L2-far")


def show(title, S, z0=50.0):
    print(f"\n{title}")
    print(f"{'':>12}" + "".join(f"{n:>12}" for n in NAMES))
    for i, name in enumerate(NAMES):
        print(f"{name:>12}" + "".join(f"{db(S[i, j]):12.2f}" for j in range(4)))
    print(f"  reciprocity {np.abs(S - S.T).max():.1e}   "
          f"sum|S|^2 per column "
          + " ".join(f"{np.sum(np.abs(S[:, k]) ** 2):.4f}" for k in range(4)))
    # even / odd drive of the near pair: a1 = +/- a2, so Gamma = S11 +/- S12.
    # At 50 mm / 1 GHz the line is near quarter wave, so Zin ~ Z0^2 / ZL and
    # the even/odd ratio is a clean comparison of the two modal impedances.
    ge = S[0, 0] + S[0, 1]
    go = S[0, 0] - S[0, 1]
    ze = z0 * (1 + ge) / (1 - ge)
    zo = z0 * (1 + go) / (1 - go)
    print(f"  even Z {abs(ze):8.2f} ohm  arg {np.degrees(np.angle(ze)):7.1f} deg"
          f"   odd Z {abs(zo):8.2f} ohm  arg {np.degrees(np.angle(zo)):7.1f} deg"
          f"   |odd/even| {abs(zo) / abs(ze):.5f}")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--length", type=float, default=50e-3)
    ap.add_argument("--width", type=float, default=0.5e-3)
    ap.add_argument("--sep", type=float, default=10e-3)
    ap.add_argument("--cell", type=float, default=0.5e-3)
    ap.add_argument("--freq", type=float, default=1e9)
    ap.add_argument("--eps", type=float, default=3.66)
    ap.add_argument("--z0", type=float, default=50.0)
    ap.add_argument("--launch", choices=("lumped", "via", "both"), default="both")
    args = ap.parse_args(argv)

    b, h2 = 0.508e-3, 0.254e-3
    ncell = int(round(args.length / args.cell))
    rows = max(1, int(round(args.width / args.cell)))
    width = rows * args.cell
    gap = int(round((args.sep - width) / args.cell))

    print(f"{args.length*1e3:.0f} mm, {width*1e3:.2f} mm wide, "
          f"{args.sep*1e3:.1f} mm centres, b {b*1e3:.3f} mm, h2 {h2*1e3:.3f} mm, "
          f"eps {args.eps}, tan_d 0, {args.freq/1e9:.2f} GHz")

    c, vac = capacitance_matrix(width, b, h2, args.sep, args.eps, n=24)
    show("2-D reference (transmission line, no launch)",
         s_matrix_4port(c, vac, args.length, args.freq, args.z0), args.z0)

    launches = ("lumped", "via") if args.launch == "both" else (args.launch,)
    for launch in launches:
        m = build_model(ncell, rows, args.cell, b, h2, gap, args.eps,
                        0.05e-3, 2, args.freq, horizontal="fft",
                        ports="line" if launch == "lumped" else "via",
                        via_rows="all")
        solver = fft_solver(m.block, m.space, m.green, args.freq,
                            layer_z_m=m.layer_z_m)
        pm = s_matrix(m.block, m.ports, z0=args.z0, freq_hz=args.freq,
                      solver=solver)
        show(f"2.5D solve, {launch} launch ({m.block.size} unknowns)", pm.s,
             args.z0)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
