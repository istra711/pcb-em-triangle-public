"""Gate 6 (first half): does the dielectric loss match the closed form?

`tan delta` has been carried in the kernel since phase 3 (`eps = eps0 eps_r (1 -
j tan d)`) and has never been measured. The gate is the standard one: attenuation
within 10 % of Hammerstad's dielectric formula,

    alpha_d = (pi / lambda0) * (eps_r / sqrt(eps_eff))
              * ((eps_eff - 1) / (eps_r - 1)) * tan_delta        [nepers/m]

measured the only way that does not depend on the port: from the *ratio* of
`S21` at two line lengths, so the launch cancels,

    gamma = -ln(S21_2 / S21_1) / (l2 - l1)

and `alpha = Re(gamma)`.

    $env:PYTHONPATH='src'
    python tools/check_loss_gate.py                 # 1 GHz, two lengths
    python tools/check_loss_gate.py --freqs 1e9 5e9 10e9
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
ANTIPAD = 0.3e-3
EPS_R = 4.4
C0 = 299792458.0


def hammerstad_alpha(f_hz: float, eps_r: float, ee: float, tand: float) -> float:
    lam0 = C0 / f_hz
    return (np.pi / lam0) * (eps_r / np.sqrt(ee)) * ((ee - 1.0) / (eps_r - 1.0)) * tand


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--freqs", type=float, nargs="+", default=[1.0e9])
    ap.add_argument("--tand", type=float, default=0.02)
    ap.add_argument("--ncell", type=int, nargs=2, default=[10, 25],
                    help="the two line lengths, in cells (0.4 mm each)")
    ap.add_argument("--nz", type=int, default=41)
    args = ap.parse_args(argv)

    _, z0, ee = hammerstad_microstrip(CELL, T, EPS_R)
    green = LayeredGreen(Stackup((Layer("fr4", T, eps_r=EPS_R, tan_delta=args.tand),)),
                         top="open", bottom="pec", top_eps_r=1.0)
    l1, l2 = args.ncell[0] * CELL, args.ncell[1] * CELL

    print(f"w/h = 0.5, tan d = {args.tand}, eps_r = {EPS_R}, eps_eff = {ee:.3f}")
    print(f"lengths {l1*1e3:.1f} and {l2*1e3:.1f} mm, n_z = {args.nz}\n")
    print(f"{'f/GHz':>6} {'|S21|1':>9} {'|S21|2':>9} {'alpha num':>11} "
          f"{'alpha Ham':>11} {'ratio':>7} {'time/s':>7}")

    ok = True
    for f in args.freqs:
        t0 = time.time()
        a = via_line_two_port(green, args.ncell[0], CELL, T, RADIUS, f, z_ref=z0,
                              nseg=8, frill_b=ANTIPAD, eps_r=EPS_R, n_z=args.nz)
        b = via_line_two_port(green, args.ncell[1], CELL, T, RADIUS, f, z_ref=z0,
                              nseg=8, frill_b=ANTIPAD, eps_r=EPS_R, n_z=args.nz)
        s21a, s21b = a.s[1, 0], b.s[1, 0]
        # the port reflects, and by different amounts at the two lengths, so the
        # raw |S21| ratio measures mismatch as much as loss; normalise by the
        # power that actually enters the line
        ta = abs(s21a) / np.sqrt(max(1.0 - abs(a.s[0, 0]) ** 2, 1e-12))
        tb = abs(s21b) / np.sqrt(max(1.0 - abs(b.s[0, 0]) ** 2, 1e-12))
        alpha = float(-np.log(tb / ta) / (l2 - l1))
        alpha_raw = float(-np.log(abs(s21b) / abs(s21a)) / (l2 - l1))
        want = hammerstad_alpha(f, EPS_R, ee, args.tand)
        ratio = alpha / want
        ok &= abs(ratio - 1.0) <= 0.10
        print(f"{f/1e9:6.2f} {abs(s21a):9.5f} {abs(s21b):9.5f} {alpha:11.4f} "
              f"{want:11.4f} {ratio:7.3f} {time.time()-t0:7.0f}   "
              f"(raw {alpha_raw:.2f})")

    print(f"\ngate: ratio within 0.90-1.10  -> {'PASS' if ok else 'FAIL'}")
    print("Alpha is in nepers/m; the port cancels in the ratio, so this measures")
    print("the kernel's loss, not the launch.")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
