"""Is `Z_V`'s negative Hermitian part the slender-wire limit, or a defect?

`tools/check_annulus.py` found `Z_V` with a Hermitian eigenvalue of -60 at a
0.5 mm via in 3 segments with radius 0.1 mm -- segment length 0.167 mm against a
0.1 mm radius, outside the regime ADR 0005 assumes. This sweeps `nseg` and
`radius` and watches the Hermitian minimum.

A lossless vertical block must satisfy ``min eig(Z_V + Z_V^H) >= 0``.

    $env:PYTHONPATH='src'
    python tools/check_via_passivity.py
"""

from __future__ import annotations

import argparse
import sys

import numpy as np

from mom2d.greens.layered import LayeredGreen
from mom2d.stackup import Layer, Stackup
from mom2d.via_assembly import assemble_vertical
from mom2d.vertical import ZSegment


def chain(height, radius, nseg):
    nodes = np.linspace(0.0, height, nseg + 1)
    return [ZSegment(nodes[max(k - 1, 0)], nodes[min(k + 1, nseg)], z,
                     radius_m=radius) for k, z in enumerate(nodes)]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--height", type=float, default=0.512e-3)
    ap.add_argument("--eps-r", type=float, default=3.66)
    ap.add_argument("--freq", type=float, default=1.0e9)
    ap.add_argument("--radii", type=float, nargs="+",
                    default=[0.05e-3, 0.10e-3, 0.25e-3])
    ap.add_argument("--nsegs", type=int, nargs="+", default=[2, 4, 8])
    ap.add_argument("--nz", type=int, default=21)
    args = ap.parse_args(argv)

    green = LayeredGreen(Stackup((Layer("d", args.height, eps_r=args.eps_r),)),
                         top="open", bottom="pec", top_eps_r=1.0)
    print(f"via h = {args.height*1e3:.3f} mm, eps_r = {args.eps_r}, "
          f"f = {args.freq/1e9:.2f} GHz")
    print(f"{'radius/mm':>10} {'nseg':>5} {'seg/mm':>7} {'seg/radius':>11} "
          f"{'min eig(Z_V+Z_V^H)':>20} {'max':>10}")

    ok = True
    for radius in args.radii:
        for nseg in args.nsegs:
            seg = args.height / nseg
            z = assemble_vertical(chain(args.height, radius, nseg), green,
                                  args.freq, n_z=args.nz)
            w = np.linalg.eigvalsh(0.5 * (z + z.conj().T))
            good = w.min() >= -1e-9
            ok &= good
            print(f"{radius*1e3:10.3f} {nseg:5d} {seg*1e3:7.3f} "
                  f"{seg/radius:11.2f} {w.min():+20.3e} {w.max():+10.3e}  "
                  f"{'PASS' if good else 'FAIL'}")

    print(f"\nall configurations passive: {'PASS' if ok else 'FAIL'}")
    print("seg/radius below ~1 is outside the slender-wire regime; a negative")
    print("minimum that persists for seg << radius is a kernel defect.")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
