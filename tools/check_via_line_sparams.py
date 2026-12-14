"""Two-port S-parameters of a via-launched microstrip line.

The DUT is a 1-cell-wide line with a via at each end.  Each port is the delta gap
at a via's foot, so the port current is the current that crosses the substrate --
the port ADR 0002 specifies, measured at the point where it actually flows.

What it prints, and what each column means:

* ``pass`` = ``|S11|^2 + |S21|^2``.  Must not exceed 1 (passive); a lossless
  structure sits just under it.
* ``arg S21`` and the ``slope`` column.  The absolute phase carries a *constant*
  offset from the reference plane at the via feet, plus the fixed via reactance,
  so the delay is read as ``d(arg S21)/dL`` between consecutive lengths and
  compared with ``-beta`` from ``line_parameters``' own ``eps_eff``.  For long
  enough lines it converges: 0.97 at 10 cells, 0.99 at 25.
* ``|S11|``.  A matched line's return loss is a per-port discontinuity, so it
  must *not* grow with length.

Measured 2026-10-28, ``w/h = 0.5`` (0.4 mm on 0.8 mm FR-4), 1 GHz, ``Z0``
reference = Hammerstad:

    ncell  L (mm)   |S11|    |S21|   pass    slope/-beta
    1       0.4     0.169    0.986   0.9998  --
    5       2.0     0.159    0.987   0.9998  0.53
    10      4.0     0.156    0.988   0.9998  0.97
    25     10.0     0.138    0.990   0.9998  0.99

The 1-cell row is the through limit that pins the port-2 polarity: ``S21`` must
be ``~+1``, and it is ``+0.959 - 0.226j``.  Short lines are dominated by the fixed
via reactance, which is why the slope is only meaningful from ~10 cells.

Two conventions were wrong on the way (``z_to_s(inv(Y))`` and a pi on ``S21``);
both are documented in ``mom2d.via_sparams``.

Run from the project root with ``PYTHONPATH=src``.  About 3 minutes.
"""

from __future__ import annotations

import argparse
import sys

import numpy as np

from mom2d.greens.layered import LayeredGreen
from mom2d.line import hammerstad_microstrip
from mom2d.stackup import Layer, Stackup
from mom2d.via_sparams import via_line_two_port

T = 0.8e-3
EPS_R = 4.4
CELL = 0.4e-3
RADIUS = 1e-4
FREQ = 1.0e9
C0 = 299792458.0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--freq", type=float, default=FREQ)
    parser.add_argument("--slope-low", type=float, default=0.90)
    parser.add_argument("--slope-high", type=float, default=1.05)
    args = parser.parse_args(argv)

    _, z0, eps_eff = hammerstad_microstrip(CELL, T, EPS_R)
    beta = 2 * np.pi * args.freq * np.sqrt(eps_eff) / C0
    green = LayeredGreen(Stackup((Layer("fr4", T, eps_r=EPS_R, tan_delta=0.0),)),
                         top="open", bottom="pec", top_eps_r=1.0)

    print(f"Z0 reference {z0:.2f} ohm (Hammerstad), beta {beta:.2f} rad/m, "
          f"f = {args.freq / 1e9:.2f} GHz")
    print(f"{'ncell':>5} {'L/mm':>6} {'|S11|':>7} {'|S21|':>7} {'argS21':>8} "
          f"{'pass':>8} {'slope/-beta':>12}")
    ok = True
    prev = None
    for ncell in (1, 2, 5, 10, 25):
        tp = via_line_two_port(green, ncell, CELL, T, RADIUS, args.freq, z_ref=z0)
        s = tp.s
        row = (f"{ncell:5d} {tp.length_m * 1e3:6.1f} {abs(s[0, 0]):7.4f} "
               f"{abs(s[1, 0]):7.4f} {np.angle(s[1, 0]):+8.4f} {tp.passivity:8.4f}")
        posterior = ""
        if prev is not None:
            dphi = np.angle(s[1, 0]) - np.angle(prev.s[1, 0])
            dL = tp.length_m - prev.length_m
            ratio = (dphi / dL) / -beta
            posterior = f"{ratio:12.3f}"
            if ncell >= 10:
                ok = ok and args.slope_low <= ratio <= args.slope_high
        print(row + posterior)
        ok = ok and tp.passivity <= 1.0 + 1e-6
        prev = tp

    print("\npass = |S11|^2+|S21|^2 (<= 1).  slope is d(arg S21)/dL over -beta;")
    print("gated from 10 cells, where the fixed via reactance no longer dominates.")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
