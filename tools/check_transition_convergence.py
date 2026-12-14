"""Convergence of the transition model in the two things that were assumed.

The `|S21| = 0.9954` result rested on two unmeasured assumptions:

* **`margin`** -- the ground plane is truncated a few rows either side of the
  strips, and the return current spreads over a few substrate heights;
* **stitching** -- the discretised middle plane has no connection to ground
  unless stitching vias are added, and the stub gate showed that an unstitched
  plane is nearly transparent (0.11 ohm of antipad effect floating vs 1.01
  ohm stitched).

This runs the grid and reports `S11`, `S21` and the successive differences.
If the margin does not converge, the transition number is not quotable and that
is the finding; if it does, the plane is certified and Gate 7 can proceed.

    $env:PYTHONPATH='src'
    python tools/check_transition_convergence.py
    python tools/check_transition_convergence.py --margins 2 3 4 --stitch
"""

from __future__ import annotations

import argparse
import sys
import time

import numpy as np

from mom2d.ground_transition import transition_ground_plane


def db(x: complex) -> float:
    return 20.0 * np.log10(max(abs(x), 1e-30))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--freq", type=float, default=1e9)
    ap.add_argument("--ncell", type=int, default=5)
    ap.add_argument("--margins", type=int, nargs="+", default=[2, 3])
    ap.add_argument("--stitch", dest="stitch", action="store_true", default=True,
                    help="stitch the middle plane to ground (default on)")
    ap.add_argument("--no-stitch", dest="stitch", action="store_false")
    ap.add_argument("--ap-r", type=float, default=0.625e-3)
    ap.add_argument("--d11", type=float, default=0.05,
                    help="gate on the change in S11 between margins")
    ap.add_argument("--d21db", type=float, default=0.5,
                    help="gate on the change in S21 between margins, dB")
    args = ap.parse_args(argv)

    mode = "stitched" if args.stitch else "floating"
    print(f"transition, {mode} middle plane, f = {args.freq/1e9:.3f} GHz, "
          f"{args.ncell}+{args.ncell} cells")
    print(f"{'margin':>7} {'unknowns':>9} {'S11':>22} {'|S11|':>7} "
          f"{'|S21| dB':>9} {'time':>6}")

    rows = []
    for m in args.margins:
        nrow = 2 + 2 * m
        nx = 2 * args.ncell
        stitch = ((0, 0), (nx - 1, nrow - 1)) if args.stitch else ()
        t0 = time.time()
        res = transition_ground_plane(
            args.freq, ncell_msl=args.ncell, ncell_sl=args.ncell, margin=m,
            ap_r=args.ap_r, stitch=stitch)
        dt = time.time() - t0
        rows.append((m, res))
        print(f"{m:>7} {res.n_unknowns:>9} {str(f'{res.s11:.4f}'):>22} "
              f"{abs(res.s11):>7.4f} {db(res.s21):>9.4f} {dt:>5.0f}s")

    print()
    ok = True
    for (m0, r0), (m1, r1) in zip(rows, rows[1:]):
        d11 = abs(r1.s11 - r0.s11)
        d21 = abs(db(r1.s21) - db(r0.s21))
        print(f"margin {m0} -> {m1}:  |dS11| = {d11:.4f}  "
              f"|dS21| = {d21:.4f} dB")
        if d11 > args.d11:
            ok = False
            print(f"   FAIL |dS11| > {args.d11}")
        if d21 > args.d21db:
            ok = False
            print(f"   FAIL |dS21| > {args.d21db} dB")

    if len(rows) < 2:
        print("only one margin: nothing to compare")
        return 0
    print("PASS: the ground truncation has converged at this tolerance."
          if ok else "FAIL: the answer still moves with the ground truncation; "
                     "the transition number is not quotable yet.")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
