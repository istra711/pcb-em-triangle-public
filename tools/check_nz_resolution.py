"""Step 4 of the accuracy plan: does the via result depend on the spectral table?

The vertical kernel is tabulated on ``n_z`` spectral planes.  Nine is the
default in ``via_sparams``; 41 is the default in the assembly layer.  The report
claims 4.5 % agreement with the analytic via inductance and attributes the rest
to model error -- but if the number moves when ``n_z`` changes, part of it is
table resolution, and the statement is wrong.

This runs the same via-launched line at several ``n_z`` and reports how much the
answer actually moves.

    $env:PYTHONPATH='src'
    python tools/check_nz_resolution.py                # 9 / 13 / 21 / 41
    python tools/check_nz_resolution.py --nz 9 21 41

Gate (Section 13.6): the result is stable to 1 % across ``n_z``.  If it is not,
the table -- not the physics -- was being measured.
"""

from __future__ import annotations

import argparse
import sys
import time

import numpy as np

from mom2d.greens.layered import LayeredGreen
from mom2d.line import hammerstad_microstrip
from mom2d.stackup import Layer, Stackup
from mom2d.via_sparams import via_line_two_port

T = 0.8e-3
CELL = 0.4e-3
RADIUS = 0.1e-3
FREQ = 1.0e9
EPS_R = 4.4


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--nz", type=int, nargs="+", default=[9, 13, 21, 41])
    ap.add_argument("--ncell", type=int, default=10)
    ap.add_argument("--freq", type=float, default=FREQ)
    ap.add_argument("--frill-b", type=float, default=0.3e-3,
                    help="antipad radius; the frill port, as the report quotes it")
    ap.add_argument("--tol", type=float, default=0.01,
                    help="gate on the spread of Z_in across n_z (default 1 %%)")
    args = ap.parse_args(argv)

    _, z0, _ = hammerstad_microstrip(CELL, T, EPS_R)
    green = LayeredGreen(Stackup((Layer("fr4", T, eps_r=EPS_R, tan_delta=0.0),)),
                         top="open", bottom="pec", top_eps_r=1.0)

    print(f"via-launched line with the frill port (a = {RADIUS * 1e3:.2f} mm, "
          f"b = {args.frill_b * 1e3:.2f} mm), ncell = {args.ncell}, nseg = 8, "
          f"f = {args.freq / 1e9:.2f} GHz, Z0 ref {z0:.2f} ohm")
    print(f"{'n_z':>5} {'|S11|':>8} {'|S21|':>8} {'Re Zin':>9} {'Im Zin':>9} "
          f"{'pass':>8} {'time/s':>7}")

    rows = []
    for n_z in args.nz:
        t0 = time.time()
        tp = via_line_two_port(green, args.ncell, CELL, T, RADIUS, args.freq,
                               z_ref=z0, n_z=n_z, frill_b=args.frill_b, eps_r=EPS_R)
        dt = time.time() - t0
        s = tp.s
        # A series DUT has no Z-matrix (``tp.z`` is a pinv for reporting only);
        # the input impedance with port 2 matched is the standard bilinear form.
        z_in = tp.z_ref * (1.0 + s[0, 0]) / (1.0 - s[0, 0])
        rows.append((n_z, abs(s[0, 0]), abs(s[1, 0]), z_in.real, z_in.imag,
                     tp.passivity, dt))
        print(f"{n_z:5d} {abs(s[0, 0]):8.4f} {abs(s[1, 0]):8.4f} {z_in.real:9.2f} "
              f"{z_in.imag:9.2f} {tp.passivity:8.4f} {dt:7.1f}")

    im = np.array([r[4] for r in rows])
    re = np.array([r[3] for r in rows])
    spread_im = (im.max() - im.min()) / abs(im.mean())
    spread_re = (re.max() - re.min()) / abs(re.mean())
    spread = max(spread_im, spread_re)

    print(f"\nspread over n_z: Re {100 * spread_re:.2f} %, Im {100 * spread_im:.2f} %")
    print(f"gate: <= {100 * args.tol:.1f} %  -> {'PASS' if spread <= args.tol else 'FAIL'}")
    if spread <= args.tol:
        print("\nThe result does not depend on the spectral table.  The 4.5 % is physics\n"
              "(and the remaining model error), not resolution.")
        return 0
    print("\nThe table is part of the answer.  Fix the table before quoting the number.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
