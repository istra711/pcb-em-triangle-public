"""What multi-plane would cost: measure the kernel rate, extrapolate the assembly.

A3 was "implemented but untested". It turned out to be worse: `pair_bases`
passed one `z` for source and observer (now fixed), and once a second plane is
wired through, the assembly does not finish at all -- an 80-unknown structure
and then a 20-unknown one both exceeded their limits (30 and 40 minutes).

This probe measures *why* in seconds instead of running the assembly again: it
times the two kernel entry points on the same batch of radii.

    spatial_assembly   tabulated, `z = z' = 0` only      -> microseconds/radius
    spatial            any two planes (ADR 0004)          -> milliseconds/radius

and multiplies by the number of pairs a structure of a given size needs.

    $env:PYTHONPATH='src'
    python tools/check_multiplane_cost.py
    python tools/check_multiplane_cost.py --pairs 400 6400
"""

from __future__ import annotations

import argparse
import sys
import time

import numpy as np

from mom2d.greens.layered import LayeredGreen
from mom2d.stackup import Layer, Stackup

FREQ = 1.0e8
T1, T2 = 0.4e-3, 0.4e-3


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--radii", type=int, default=50)
    ap.add_argument("--pairs", type=int, nargs="+", default=[400, 6400, 64000],
                    help="pair counts to extrapolate to")
    args = ap.parse_args(argv)

    green = LayeredGreen(Stackup((Layer("d1", T1, eps_r=4.4, tan_delta=0.0),
                                  Layer("d2", T2, eps_r=4.4, tan_delta=0.0))),
                         top="open", bottom="pec", top_eps_r=1.0)
    green.prepare(FREQ, 8.0 * (T1 + T2))
    rho = np.linspace(1e-6, 3e-3, args.radii)

    print(f"{args.radii} radii, f = {FREQ/1e6:.0f} MHz, stack {T1*1e3:.1f}+{T2*1e3:.1f} mm")
    print(f"{'entry point':>18} {'planes':>14} {'time/s':>9} {'us/radius':>11}")

    t0 = time.time()
    green.spatial_assembly(rho, 0.0, 0.0, FREQ)
    t_tab = time.time() - t0

    t0 = time.time()
    green.spatial(rho, 0.0, 0.0, FREQ)
    t_interface = time.time() - t0

    t0 = time.time()
    green.spatial(rho, T1, T1, FREQ)
    t_buried = time.time() - t0

    for name, planes, t in (("spatial_assembly", "z = z' = 0", t_tab),
                            ("spatial", "z = z' = 0", t_interface),
                            ("spatial", "z = z' = 0.4 mm", t_buried)):
        print(f"{name:>18} {planes:>14} {t:9.3f} {1e6*t/args.radii:11.1f}")

    per_pair = 2.0 * t_buried / args.radii      # GA and Gq, two radii per pair
    print(f"\nimplied cost per pair on a buried plane: {1e3*per_pair:.2f} ms")
    print(f"{'pairs':>8} {'implied time':>16}")
    for n in args.pairs:
        s = n * per_pair
        unit = "s" if s < 120 else ("min" if s < 7200 else "h")
        v = s if s < 120 else (s / 60 if s < 7200 else s / 3600)
        print(f"{n:8d} {v:13.1f} {unit}")

    print("\nA 15 mm two-plane transition is a few thousand pairs, so it is hours")
    print("to days on this path. A `(rho, z, z')` table is the only way to make")
    print("multi-plane usable; until then Gate 7 cannot use a via transition.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
