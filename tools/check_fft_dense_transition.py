"""FFT against dense on the actual transition, scaled down.

The 20 % of ADR 0015 was measured at job level between `horizontal="fft"` and
`horizontal="dense"`.  Dense is O(N^3), so the full 5 mm model is out of reach.
This runs the *same* model - antipad, signal via, stitching vias, both strips -
at a few cells per side, where dense is affordable, and prints the difference.
Both port kinds are tested, because the ADR numbers were taken with the local
pads while the operators were blamed.

    $env:PYTHONPATH='src'
    python tools/check_fft_dense_transition.py
"""

from __future__ import annotations

import pathlib
import sys
import time

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from mom2d.ground_transition import transition_ground_plane  # noqa: E402


def run(f, ncell, margin, horizontal, local):
    t0 = time.perf_counter()
    r = transition_ground_plane(
        f, cell=0.25e-3, ncell_msl=ncell, ncell_sl=ncell, ny=2,
        margin=margin, nseg=2, horizontal=horizontal,
        local_msl_port=local, local_sl_port=local,
        fft_direct=(horizontal == "fft"),
        stitch=[(ix, 0) for ix in range(2, 2 * ncell, 4)]
        + [(ix, 2 + 2 * margin - 1) for ix in range(2, 2 * ncell, 4)])
    return r, time.perf_counter() - t0


def main() -> int:
    f = 5e9
    print(f"{'ports':>6} {'ncell':>5} {'unk':>6} {'|S11| fft':>10} "
          f"{'dense':>10} {'|S21| fft':>10} {'dense':>10} "
          f"{'|dS|max':>10} {'dAng/deg':>9} {'s fft':>7} {'s dense':>8}")
    for local in (False, True):
        for ncell, margin in ((4, 4), (6, 4), (8, 4)):
            a, ta = run(f, ncell, margin, "fft", local)
            b, tb = run(f, ncell, margin, "dense", local)
            sa = np.asarray(a.s, dtype=complex)
            sb = np.asarray(b.s, dtype=complex)
            d = np.abs(sa - sb).max()
            ang = np.degrees(np.angle(sa[1, 0]) - np.angle(sb[1, 0]))
            print(f"{'local' if local else 'full':>6} {ncell:5d} "
                  f"{a.n_unknowns:6d} "
                  f"{abs(sa[0,0]):10.5f} {abs(sb[0,0]):10.5f} "
                  f"{abs(sa[1,0]):10.5f} {abs(sb[1,0]):10.5f} "
                  f"{d:10.3e} {ang:9.4f} {ta:7.1f} {tb:8.1f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
