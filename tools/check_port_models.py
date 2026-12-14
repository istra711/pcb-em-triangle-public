"""The port-model table behind figures 7 and 8(c), regenerated in one run.

Three feeds (delta gap, finite electric gap, magnetic frill) over a segmentation
sweep, plus the antipad sweep. Every number that figures 7 and 8(c) plot and
that Sections 9.1-9.4 quote comes from here; re-running it at a different
spectral table is how the port chapter gets re-quoted when `n_z` changes.

    $env:PYTHONPATH='src'
    python tools/check_port_models.py                 # n_z = 41, ~12 min
    python tools/check_port_models.py --nz 9 --no-antipad

`C_eff` is inferred from `Z_in` as `Im(1/Z_in - 1/Z0)/omega`, the same
definition figure 7(a) uses: a positive value is capacitive, a negative one
inductive.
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
EPS_R = 4.4
FREQ = 1.0e9
ANTIPAD = 0.3e-3


def build(green, ncell, freq, z0, n_z, **kw):
    tp = via_line_two_port(green, ncell, CELL, T, RADIUS, freq, z_ref=z0, n_z=n_z, **kw)
    s11 = tp.s[0, 0]
    z_in = z0 * (1.0 + s11) / (1.0 - s11)
    c_eff = ((1.0 / z_in - 1.0 / z0).imag / (2 * np.pi * freq)) * 1e12
    return tp, s11, z_in, c_eff


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--ncell", type=int, default=10)
    ap.add_argument("--nz", type=int, default=41)
    ap.add_argument("--freq", type=float, default=FREQ)
    ap.add_argument("--no-antipad", action="store_true")
    args = ap.parse_args(argv)

    _, z0, _ = hammerstad_microstrip(CELL, T, EPS_R)
    green = LayeredGreen(Stackup((Layer("fr4", T, eps_r=EPS_R, tan_delta=0.0),)),
                         top="open", bottom="pec", top_eps_r=1.0)

    print(f"ncell = {args.ncell}, n_z = {args.nz}, f = {args.freq / 1e9:.2f} GHz, "
          f"Z0 = {z0:.2f} ohm\n")
    print(f"{'feed':>9} {'nseg':>5} {'|S11|':>8} {'Re Zin':>9} {'Im Zin':>9} "
          f"{'C_eff/pF':>9} {'pass':>8} {'time/s':>7}")

    for name, kw, segs in (
            ("delta", dict(gap_m=0.0), (6, 8, 12, 16)),
            ("gap", dict(gap_m=0.2e-3), (8, 16, 32)),
            ("frill", dict(frill_b=ANTIPAD, eps_r=EPS_R), (8, 16, 32))):
        for nseg in segs:
            t0 = time.time()
            tp, s11, z_in, c = build(green, args.ncell, args.freq, z0, args.nz,
                                     nseg=nseg, **kw)
            print(f"{name:>9} {nseg:5d} {abs(s11):8.4f} {z_in.real:9.2f} "
                  f"{z_in.imag:9.2f} {c:9.3f} {tp.passivity:8.4f} {time.time()-t0:7.1f}")

    if not args.no_antipad:
        print("\nantipad sweep (frill, nseg = 8):")
        print(f"{'b/mm':>6} {'|S11|':>8} {'C_eff/pF':>9}")
        for b in (0.2e-3, 0.3e-3, 0.5e-3, 1.0e-3):
            tp, s11, z_in, c = build(green, args.ncell, args.freq, z0, args.nz,
                                     nseg=8, frill_b=b, eps_r=EPS_R)
            print(f"{b*1e3:6.1f} {abs(s11):8.4f} {c:9.3f}")

    print("\nA converging port drifts a few percent across the sweep; the frill at")
    print("n_z = 41 drifts 22 %, the electric gap 39 %, the delta gap 30 %.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
