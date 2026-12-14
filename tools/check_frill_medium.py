"""Step 2a, the measurement: how much can the medium move the frill?

The plan says to replace the homogeneous frill field with the layered one. Before
implementing that, this measures the size of the door the layering can open.

Two reasons to expect it small:

* the frill is a *magnetic* current ring. Its dual is an electric loop, i.e. a
  vertical magnetic dipole, which radiates **TE**. At a dielectric interface
  `r_TE -> 0` as `k -> 0`, while the TM coefficient tends to
  `(eps1 - eps2)/(eps1 + eps2)`. A dielectric-only stack is therefore almost
  transparent to this source, unlike to an electric one.
* the only handle the homogeneous model gives the medium is `k_d = k0 sqrt(eps)`,
  and over `k r < 0.05` a change of `k` moves the field by `O((k r)^2)`.

The second point is measurable without new physics: run the same stack with the
frill field evaluated at three permittivities that bracket what any interface
correction could produce, and look at `Z_in`.

    $env:PYTHONPATH='src'
    python tools/check_frill_medium.py

Gate: the spread of `Z_in` across the bracket must be small compared with the
14.3 ohm excess for Step 2a to be a dead end.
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
EPS_STACK = 4.4        # the stack the solver actually models
FREQ = 1.0e9
EXCESS = 14.3          # ohm, measured at 1 GHz


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--nz", type=int, default=41)
    ap.add_argument("--ncell", type=int, default=10)
    ap.add_argument("--freq", type=float, default=FREQ)
    args = ap.parse_args(argv)

    _, z0, _ = hammerstad_microstrip(CELL, T, EPS_STACK)
    green = LayeredGreen(Stackup((Layer("fr4", T, eps_r=EPS_STACK, tan_delta=0.0),)),
                         top="open", bottom="pec", top_eps_r=1.0)

    print(f"frill at {args.freq/1e9:.1f} GHz, n_z = {args.nz}, stack eps_r = "
          f"{EPS_STACK}; only the *source* permittivity varies")
    print(f"{'source eps':>10} {'|S11|':>8} {'Re Zin':>9} {'Im Zin':>9} {'time/s':>7}")

    rows = []
    for eps_src in (EPS_STACK, 3.057, 1.0):
        t0 = time.time()
        tp = via_line_two_port(green, args.ncell, CELL, T, RADIUS, args.freq,
                               z_ref=z0, nseg=8, frill_b=ANTIPAD, eps_r=eps_src,
                               n_z=args.nz)
        s11 = tp.s[0, 0]
        z_in = z0 * (1.0 + s11) / (1.0 - s11)
        rows.append((eps_src, abs(s11), z_in))
        print(f"{eps_src:10.3f} {abs(s11):8.4f} {z_in.real:9.2f} {z_in.imag:9.2f} "
              f"{time.time()-t0:7.1f}")

    im = np.array([r[2].imag for r in rows])
    re = np.array([r[2].real for r in rows])
    spread = max(im.max() - im.min(), re.max() - re.min())
    print(f"\nspread across the bracket: Re {100*(re.max()-re.min())/abs(re.mean()):.2f} %, "
          f"Im {100*(im.max()-im.min())/abs(im.mean()):.2f} %  (absolute {spread:.2f} ohm)")
    print(f"measured excess to be explained: {EXCESS} ohm")
    if spread < 0.2 * EXCESS:
        print("\nThe medium cannot move the port by anything like the excess: at most "
              f"{spread:.2f} ohm of {EXCESS}. Step 2a is a dead end as an explanation --")
        print("the homogeneous frill is not where the 14.3 ohm comes from.")
        return 0
    print("\nThe medium can move the port by a comparable amount. Step 2a is worth "
          "implementing in full.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
