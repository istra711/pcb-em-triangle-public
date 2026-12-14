"""De-embed the 4-port to inboard planes: I2(x) / I1(x) against the 2-D.

The hypothesis was that the port planes carry a coupling term the
transmission-line model has no place for (the 2-D minus the MoM is 1.11e-3 at
6 mm and 1.10e-3 at 12 mm in linear terms, i.e. what looks like a fixed
additive path of about -59 dB).  If that term were generated *at the ports*, the
current a few cells inside the line would not contain it and the two models
would agree there even where their port S-parameters do not.

That hypothesis is **refuted** by the measurement below: the difference does not
recover inboard.

The observable is the ratio of the victim current to the driven current at the
same plane, ``I2(x)/I1(x)``.  It needs no wave decomposition and no impedance
normalisation: the drive is 1 V on port 1 with 50 ohm loads elsewhere in both
models, so both sides are the same physical quantity.

Measured 2026-11-04, 6 mm / 3 mm wide / 5 mm centres / 1 GHz (12 cells):

    x/mm   MoM I1   2-D I1    MoM I2    2-D I2    dI1    dI2
    1.00   -33.34   -33.40   -92.02   -87.47   +0.06   -4.55
    3.00   -33.62   -33.66   -99.07   -93.86   +0.04   -5.20
    5.00   -33.78   -33.80  -100.21   -96.97   +0.02   -3.25

The driven current agrees to 0.06 dB at every plane, so the line itself (Z0,
beta, loss) is right.  The coupled current is low by 3.3-5.5 dB and it does
**not** recover inboard, so the residual is not a port-local term: it sits in
the mutual coupling.  (The spread with x is the standing wave -- the victim
current passes through a null near x = 4 mm, where a small complex error reads
large.  In linear terms the ratio is a near-uniform 0.57-0.60.)

    $env:PYTHONPATH='src'
    python tools/deembed_4port.py
    python tools/deembed_4port.py --length 24e-3
"""

from __future__ import annotations

import argparse
import sys

import numpy as np

sys.path.insert(0, __import__("os").path.dirname(__file__))

from check_multiport import build_model                     # noqa: E402
from coupled_line import capacitance_matrix, line_state, s_parameters  # noqa: E402
from mom2d.basis import X                                   # noqa: E402
from mom2d.multiport import _add_load, _drive, _port_vectors  # noqa: E402

db = lambda v: 20.0 * np.log10(max(abs(v), 1e-30))


def _profile(space, x, cell, layer):
    """Total current per plane index for one layer (ix -> x = (ix+1)*cell).

    No ``cell`` factor: the x-directed rooftop coefficients are already total
    currents.  ``mode_port.current_profile`` multiplies by the cell width and is
    2000x low here (it was written for the per-unit-width convention); the
    ratio used below is immune to it, and the absolute check is the one that
    exposed it -- the driven current then matches the 2-D to 0.06 dB.
    """
    out = {}
    for i, u in enumerate(space.unknowns):
        if u.layer != layer or u.axis != X:
            continue
        out[u.ix] = out.get(u.ix, 0.0) + x[i]
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--length", type=float, default=6e-3)
    ap.add_argument("--cell", type=float, default=0.5e-3)
    ap.add_argument("--rows", type=int, default=6)
    ap.add_argument("--sep", type=float, default=5e-3)
    ap.add_argument("--freq", type=float, default=1e9)
    ap.add_argument("--eps", type=float, default=3.66)
    ap.add_argument("--z0", type=float, default=50.0)
    args = ap.parse_args(argv)

    ncell = int(round(args.length / args.cell))
    width = args.rows * args.cell
    gap_cells = int(round((args.sep - width) / args.cell))
    m = build_model(ncell, args.rows, args.cell, 0.508e-3, 0.254e-3,
                    gap_cells, args.eps, 0.05e-3, 2, args.freq,
                    horizontal="dense", ports="line")

    us = _port_vectors(m.block, m.ports)
    z = m.block.z.copy()
    for j, q in enumerate(m.ports):
        if j != 0:
            _add_load(z, us[j], q, args.z0)
    x = np.linalg.solve(z, _drive(m.block, m.ports[0].olds, True))

    c, vac = capacitance_matrix(width, 0.508e-3, 0.254e-3, args.sep,
                                args.eps, n=24)
    f_, s11, s21, s31, s41 = s_parameters(c, vac, args.length, [args.freq])[0]

    p1 = _profile(m.space, x, args.cell, 0)
    p2 = _profile(m.space, x, args.cell, 1)

    print(f"{ncell} cells, {width*1e3:.1f} mm wide, {args.sep*1e3:.1f} mm centres, "
          f"{args.length*1e3:.0f} mm, {args.freq/1e9:.2f} GHz")
    print(f"port S:  NEXT {db(s21):7.2f}   FEXT {db(s41):7.2f}   thru {db(s31):7.3f} dB")
    print(f"{'x/mm':>6}{'MoM I1':>10}{'2-D I1':>10}{'MoM I2':>10}{'2-D I2':>10}"
          f"{'dI2':>7}{'ratio d':>8}")
    for ix in range(1, ncell - 1):
        xm = (ix + 1) * args.cell
        i1m, i2m = p1.get(ix, 0.0), p2.get(ix, 0.0)
        _, I = line_state(c, vac, args.length, args.freq, xm)
        i1t, i2t = I[0], I[1]
        im, it = i2m / i1m, i2t / i1t
        print(f"{xm*1e3:6.2f}{db(i1m):10.2f}{db(i1t):10.2f}"
              f"{db(i2m):10.2f}{db(i2t):10.2f}"
              f"{db(i2m)-db(i2t):7.2f}{db(im)-db(it):8.2f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
