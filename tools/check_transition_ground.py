"""The transition gate that the two-region model could not even pose.

The antipad's physical job is to interrupt the ground return current under the
strip, so this model has to respond to the *size of the hole*.  Two runs of the
same structure:

* the tutorial antipad, radius 0.625 mm;
* a hole barely larger than the via, 0.30 mm.

Two expectations, and one that was wrong and is corrected here.

**Right:** the through-connection must stay good in both cases.  A small hole
does *not* short the via to the ground -- a 50 um annular gap is a small
capacitance, so its impedance is high.  The earlier version of this tool
asserted ``|S21| <= 0.7`` for the tight hole and failed at 0.9943; the failure
was the expectation, not the model.

**Right:** shrinking the hole must *raise* the reflection, because the via's
shunt capacitance to the ground grows.  Measured at 1 GHz: ``|S11|`` 0.0956 ->
0.1067 (+12 %), ``|S21|`` 0.9954 -> 0.9943.

**Right:** reciprocity and passivity.

The effect is weak at 1 GHz because the hole is electrically tiny there; a
frequency sweep is the obvious extension and is not claimed here.

    $env:PYTHONPATH='src'
    python tools/check_transition_ground.py
    python tools/check_transition_ground.py --margin 3
"""

from __future__ import annotations

import argparse
import sys
import time

import numpy as np

from mom2d.ground_transition import transition_ground_plane


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--freq", type=float, default=1e9)
    ap.add_argument("--ncell", type=int, default=5)
    ap.add_argument("--margin", type=int, default=2)
    ap.add_argument("--nseg", type=int, default=6)
    ap.add_argument("--open-r", type=float, default=0.625e-3)
    ap.add_argument("--tight-r", type=float, default=0.30e-3)
    args = ap.parse_args(argv)

    ok = True
    rows = []
    for name, r in (("antipad", args.open_r), ("tight", args.tight_r)):
        t0 = time.time()
        res = transition_ground_plane(
            args.freq, ncell_msl=args.ncell, ncell_sl=args.ncell,
            margin=args.margin, ap_r=r, nseg=args.nseg)
        rows.append((name, res))
        print(f"{name:8s} ap_r={r*1e3:.3f} mm  {res.summary()}  "
              f"({time.time()-t0:.0f} s)")
        recip = abs(res.y[0, 1] - res.y[1, 0]) / max(abs(res.y).max(), 1e-30)
        print(f"         reciprocity |Y01-Y10|/|Y| = {recip:.2e}   "
              f"power-1 = {res.power - 1.0:+.3e}")
        if not np.isfinite(res.s).all():
            ok = False
            print("         FAIL: non-finite S")
        if res.power > 1.0 + 1e-6:
            ok = False
            print("         FAIL: |S11|^2+|S21|^2 > 1 (non-passive)")
        if recip > 1e-8:
            ok = False
            print("         FAIL: reciprocity")
        if abs(res.s21) < 0.95:
            ok = False
            print("         FAIL: the through-connection should be good "
                  "(|S21| >= 0.95)")

    open_res = rows[0][1]
    tight_res = rows[1][1]
    d11 = abs(tight_res.s11) - abs(open_res.s11)
    print()
    print(f"|S11| antipad {abs(open_res.s11):.4f}   "
          f"tight {abs(tight_res.s11):.4f}   change {d11:+.4f}")
    print(f"|S21| antipad {abs(open_res.s21):.4f}   "
          f"tight {abs(tight_res.s21):.4f}")
    if d11 <= 0.0:
        ok = False
        print("FAIL: closing the hole did not raise the reflection; the via's "
              "shunt capacitance to the ground should grow")
    print("PASS: the hole size changes the transition." if ok
          else "FAIL: the model does not respond to the antipad as a hole.")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
