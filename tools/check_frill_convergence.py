"""The frill convergence table: |S11|, Z_in and passivity against nseg.

The report quotes this table as the evidence that the port converges (4 % over a
4x refinement against 39 % for the electric gap). It is regenerated here so the
numbers can be re-quoted whenever the spectral table or the port changes -- which
is exactly what happened when `n_z` moved from 9 to 41.

    $env:PYTHONPATH='src'
    python tools/check_frill_convergence.py            # nseg 8/16/32, ~3 min
    python tools/check_frill_convergence.py --nseg 4 8 16 32
"""

from __future__ import annotations

import argparse
import sys
import time

from mom2d.greens.layered import LayeredGreen
from mom2d.line import hammerstad_microstrip
from mom2d.stackup import Layer, Stackup
from mom2d.via_sparams import via_line_two_port

T = 0.8e-3
CELL = 0.4e-3
RADIUS = 0.1e-3
ANTIPAD = 0.3e-3
EPS_R = 4.4
FREQ = 1.0e9


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--nseg", type=int, nargs="+", default=[8, 16, 32])
    ap.add_argument("--ncell", type=int, default=10)
    ap.add_argument("--nz", type=int, default=41)
    ap.add_argument("--freq", type=float, default=FREQ)
    args = ap.parse_args(argv)

    _, z0, _ = hammerstad_microstrip(CELL, T, EPS_R)
    green = LayeredGreen(Stackup((Layer("fr4", T, eps_r=EPS_R, tan_delta=0.0),)),
                         top="open", bottom="pec", top_eps_r=1.0)

    print(f"frill port, a = {RADIUS*1e3:.2f} mm, b = {ANTIPAD*1e3:.2f} mm, "
          f"ncell = {args.ncell}, n_z = {args.nz}, f = {args.freq/1e9:.2f} GHz")
    print(f"{'nseg':>5} {'|S11|':>8} {'|S21|':>8} {'Re Zin':>9} {'Im Zin':>9} "
          f"{'pass':>8} {'time/s':>7}")

    first = None
    for nseg in args.nseg:
        t0 = time.time()
        tp = via_line_two_port(green, args.ncell, CELL, T, RADIUS, args.freq, z_ref=z0,
                               nseg=nseg, frill_b=ANTIPAD, eps_r=EPS_R, n_z=args.nz)
        dt = time.time() - t0
        s = tp.s
        z_in = tp.z_ref * (1.0 + s[0, 0]) / (1.0 - s[0, 0])
        if first is None:
            first = abs(s[0, 0])
        print(f"{nseg:5d} {abs(s[0, 0]):8.4f} {abs(s[1, 0]):8.4f} {z_in.real:9.2f} "
              f"{z_in.imag:9.2f} {tp.passivity:8.4f} {dt:7.1f}")

    print("\nDrift over the refinement is what makes the port quotable; the delta and")
    print("electric gaps drift by 30-39 % on the same sweep.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
