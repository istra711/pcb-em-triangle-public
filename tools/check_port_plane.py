"""Where does the port reactance live? Move the plane the current is read on.

The frill's port current is the via current at the aperture (node 0 of the
chain). If the 14.3 ohm excess is an artefact of *where* that current is read --
a reference plane that is not where the wave is clean -- then reading it one,
two or three segments higher must move `Z_in` by `j omega L` for the piece of
via in between, and the size of that movement says whether a plausible plane can
account for 14.3 ohm.

Physical reactance does not move when the plane does; a reference-plane artefact
does.

    $env:PYTHONPATH='src'
    python tools/check_port_plane.py                 # planes 0..4, nseg = 8
    python tools/check_port_plane.py --planes 0 2 4 6

The via is 0.8 mm in 8 segments, so one plane is 0.1 mm of via, whose series
inductance is about `mu0 * 0.1 mm / (2 pi) [ln(2*0.1/0.1) - 1]` = 0.01 nH = 0.07 ohm
at 1 GHz. If a plane shift of a few tenths of a millimetre moves `Z_in` by
ohms, the port is reading a standing wave, not a current.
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
FREQ = 1.0e9
EXCESS = 14.3


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--planes", type=int, nargs="+", default=[0, 1, 2, 3, 4])
    ap.add_argument("--freq", type=float, default=FREQ)
    ap.add_argument("--nz", type=int, default=41)
    ap.add_argument("--nseg", type=int, default=8)
    ap.add_argument("--ncell", type=int, default=10)
    args = ap.parse_args(argv)

    _, z0, _ = hammerstad_microstrip(CELL, T, EPS_R)
    green = LayeredGreen(Stackup((Layer("fr4", T, eps_r=EPS_R, tan_delta=0.0),)),
                         top="open", bottom="pec", top_eps_r=1.0)
    seg = T / args.nseg

    print(f"frill, ncell = {args.ncell}, nseg = {args.nseg} ({seg*1e3:.3f} mm per "
          f"segment), n_z = {args.nz}, f = {args.freq/1e9:.2f} GHz")
    print(f"{'plane':>5} {'z/mm':>7} {'|S11|':>8} {'Re Zin':>9} {'Im Zin':>9} "
          f"{'dIm vs p0':>10} {'time/s':>7}")

    base = None
    rows = []
    for k in args.planes:
        t0 = time.time()
        tp = via_line_two_port(green, args.ncell, CELL, T, RADIUS, args.freq, z_ref=z0,
                               nseg=args.nseg, frill_b=ANTIPAD, eps_r=EPS_R,
                               n_z=args.nz, port_plane=k)
        s11 = tp.s[0, 0]
        z_in = z0 * (1.0 + s11) / (1.0 - s11)
        if base is None:
            base = z_in.imag
        rows.append((k, z_in))
        print(f"{k:5d} {k*seg*1e3:7.3f} {abs(s11):8.4f} {z_in.real:9.2f} "
              f"{z_in.imag:9.2f} {z_in.imag-base:10.2f} {time.time()-t0:7.1f}")

    im = np.array([z.imag for _, z in rows])
    re = np.array([z.real for _, z in rows])
    span = max(im.max() - im.min(), re.max() - re.min())
    print(f"\nmovement across the planes: Re {re.max()-re.min():.2f} ohm, "
          f"Im {im.max()-im.min():.2f} ohm")
    print(f"excess to be explained: {EXCESS} ohm")
    if span > 0.2 * EXCESS:
        print("\nThe plane matters. The 'reactance' is partly where the current is read,")
        print("i.e. a port-definition artefact -- the fix is a calibration, not a model.")
        return 1
    print("\nThe plane does not matter: the reactance is not a reference-plane artefact.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
