"""Gate 6: dielectric loss across frequency and tan delta, without a port.

The old two-length check (`tools/check_loss_gate.py`) normalises |S21| by
sqrt(1 - |S11|^2) of a via/frill launch.  That cancellation assumes all
accepted power enters one line mode; at 2-10 GHz the launch radiates / excites
other modes and the ratio fails (1.97 at 2 GHz, 3.81 at 5 GHz, negative at
10 GHz).  The kernel itself is fine.

This tool measures the complex propagation constant directly from the current
profile of a homogeneous stripline between two analytic PEC planes (the same
exact-answer geometry as `tools/check_stripline_pec.py`):

    gamma = gamma_from_profile(I(x)) = alpha + j beta

For a TEM line filled with one dielectric (eps_r, tan_d) the attenuation is

    alpha_d = (k0 / 2) * sqrt(eps_r) * tan_d   [nepers/m]

(exact for a homogeneous dielectric: eps = eps_r (1 - j tan_d)).  No port
normalisation, no radiation, no fitted quantity: the line sits between two
analytic PEC planes and the current profile is read on the strip layer.

    $env:PYTHONPATH='src'
    python tools/check_loss_band.py
    python tools/check_loss_band.py --freqs 1e9 2e9 5e9 10e9 --tands 0.01 0.02 0.04
"""

from __future__ import annotations

import argparse
import math
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tools"))

from check_stripline_pec import CELL, EPS_R, build  # noqa: E402
from mom2d.mode_port import current_profile, gamma_from_profile  # noqa: E402

C0 = 299792458.0


def alpha_want(f_hz: float, tand: float) -> float:
    k0 = 2.0 * math.pi * f_hz / C0
    return 0.5 * k0 * math.sqrt(EPS_R) * tand


def measure(f_hz: float, tand: float, ncell: int, order: int):
    space, block, pm = build(f_hz, ncell=ncell, order=order, tan_delta=tand)
    cur = block.currents(pm.x[0])
    prof = current_profile(space, cur, CELL, layer=2)
    lo, hi = max(6, ncell // 10), ncell // 2 - max(6, ncell // 10)
    gamma = gamma_from_profile(prof, CELL, lo, hi)
    return gamma.real, abs(gamma.imag), lo, hi


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--freqs", type=float, nargs="+",
                    default=[1e9, 2e9, 5e9, 10e9])
    ap.add_argument("--tands", type=float, nargs="+",
                    default=[0.0, 0.01, 0.02, 0.04])
    ap.add_argument("--ncell", type=int, default=80)
    ap.add_argument("--order", type=int, default=5)
    ap.add_argument("--tol", type=float, default=0.10)
    ap.add_argument("--lossless-tol", type=float, default=0.005,
                    help="absolute alpha ceiling in Np/m for tan_d = 0")
    args = ap.parse_args(argv)

    print(f"homogeneous stripline eps_r={EPS_R}, cell={CELL*1e3:.2f} mm, "
          f"ncell={args.ncell}, order={args.order}")
    print(f"{'f/GHz':>6} {'tan_d':>6} {'alpha num':>10} {'alpha exact':>11} "
          f"{'ratio':>7} {'beta':>10} {'result':>7}")
    ok = True
    for tand in args.tands:
        for f in args.freqs:
            alpha, beta, lo, hi = measure(f, tand, args.ncell, args.order)
            want = alpha_want(f, tand)
            if tand == 0.0:
                good = abs(alpha) <= args.lossless_tol
                ratio = float("nan")
                result = "PASS" if good else "FAIL"
                print(f"{f/1e9:6.2f} {tand:6.3f} {alpha:10.4f} {want:11.4f} "
                      f"{ratio:7.3f} {beta:10.3f} {result:>7}")
            else:
                ratio = alpha / want
                good = abs(ratio - 1.0) <= args.tol
                print(f"{f/1e9:6.2f} {tand:6.3f} {alpha:10.4f} {want:11.4f} "
                      f"{ratio:7.3f} {beta:10.3f} "
                      f"{'PASS' if good else 'FAIL':>7}")
            ok &= good
    print(f"\ngate: alpha within {args.tol*100:.0f} % of the exact TEM value "
          f"at every f and tan_d -> {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
