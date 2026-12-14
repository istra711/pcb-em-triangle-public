"""Step 1b (second half): the length pair, 2/4, 4/8 and 8/16 mm at one mesh.

The interior slope removes the ends to first order. The first two pairs already
disagree by 0.5 % (98.61 vs 99.13 ohm), so the point of this run is to see
whether the sequence settles or keeps walking. A third pair is the only way to
tell a converged slope from a one-parameter fit.

    $env:PYTHONPATH='src'
    python tools/check_z0_lengths.py                 # 4 cells/height, ~20 min

The 8/16 mm assembly is 16x the 2/4 mm one (the dense fill scales with N^2), so
this is the expensive measurement of the set and is not part of the test suite.
"""

from __future__ import annotations

import argparse
import sys
import time

import numpy as np

from mom2d.greens.layered import LayeredGreen
from mom2d.line import hammerstad_microstrip, line_parameters
from mom2d.stackup import Layer, Stackup

T = 0.8e-3
EPS_R = 4.4
FREQ = 1.0e8
PAIRS = ((2e-3, 4e-3), (4e-3, 8e-3), (8e-3, 16e-3))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--cells", type=int, default=4)
    ap.add_argument("--pairs", type=float, nargs="+", default=None,
                    help="length pairs in mm, e.g. 2 4 8 for (2,4) and (4,8)")
    ap.add_argument("--tol", type=float, default=0.003,
                    help="gate on the agreement of the last two pairs (default 0.3 %%)")
    args = ap.parse_args(argv)

    cell = T / args.cells
    ny = max(1, int(round(0.4e-3 / cell)))   # w = 0.4 mm, w/h = 0.5
    w = ny * cell
    green = LayeredGreen(Stackup((Layer("fr4", T, eps_r=EPS_R, tan_delta=0.0),)),
                         top="open", bottom="pec", top_eps_r=1.0)
    l_ham, z0_ham, ee_ham = hammerstad_microstrip(w, T, EPS_R)
    c_ham = np.sqrt(ee_ham) / (z0_ham * 299792458.0)

    print(f"w/h = {w / T:.2f}, cell = h/{args.cells} = {cell * 1e3:.3f} mm, "
          f"{args.cells} cells across, {FREQ / 1e6:.0f} MHz")
    hdr = f"{'lengths/mm':>12} " + f"{chr(76)+chr(39)+'/Ham':>8}" + " " \
          + f"{chr(67)+chr(39)+'/Ham':>8} {'Z0/ohm':>8} {'dev/%':>7} {'time/s':>7}"
    print(hdr)

    pairs = PAIRS
    if args.pairs:
        mm = sorted(float(v) for v in args.pairs)
        pairs = tuple((a * 1e-3, b * 1e-3) for a, b in zip(mm, mm[1:]))

    rows = []
    for lo, hi in pairs:
        t0 = time.time()
        lt, ct, z0, ee = line_parameters(green, cell, ny, FREQ, lengths_m=(lo, hi))
        dt = time.time() - t0
        rows.append((lo * 1e3, hi * 1e3, lt / l_ham, ct / c_ham, z0,
                     100 * (z0 / z0_ham - 1), dt))
        print(f"{lo*1e3:5.0f}/{hi*1e3:<6.0f} {lt/l_ham:8.3f} {ct/c_ham:8.3f} "
              f"{z0:8.2f} {100 * (z0 / z0_ham - 1):7.2f} {dt:7.0f}")

    if len(rows) >= 3:
        a = rows[-1][4] / rows[-2][4] - 1.0
        print(f"\nlast two pairs agree to {100 * abs(a):.2f} % "
              f"({rows[-2][4]:.2f} -> {rows[-1][4]:.2f} ohm)")
        ok = abs(a) <= args.tol
        print(f"gate: <= {100 * args.tol:.1f} %  -> {'PASS' if ok else 'FAIL'}")
        print("\nIf it passes, the slope is converged and the +4 % is the model's answer.\n"
              "If it keeps walking, the interior slope needs a longer pair still, and\n"
              "no Z0 from this method can be quoted until the series settles.")
        return 0 if ok else 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
