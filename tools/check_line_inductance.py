"""Measure the strip's series inductance on a uniform current.

Why this exists
---------------
`Z0` needs the *vector* term, and on a microstrip the vector term is tiny next to
the charge term: at `beta*cell = 0.036` the ratio is `(beta*cell)^2 ~ 1e-3`. That
looked like a low-frequency breakdown, and the first reading of the shorted line
(-425 ohm instead of +17) was blamed on it. It is not a breakdown, and this tool
is how that was settled.

The trick is not to drive the line. Feed the *uniform* current mode directly and
look at the quadratic form `u^T Z u`. With terminal ramps at both ends that mode
has **zero divergence everywhere** (each ramp's `+1/cell` is cancelled by the
neighbouring rooftop's `-1/cell`), so the scalar term vanishes identically and
what is left is the magnetic energy alone:

    u^T Z u = j*omega*L        (no cancellation, no conditioning, any frequency)

Two references were wrong before the right one was found, and the tool prints
all three columns so the traps stay visible:

* ``mu0*h/w`` is the *wide-strip* limit and overstates `L'` by 5x at `w/h = 0.5`.
* A **short strip's** total inductance over its length is *not* the line's
  `L'`: segments further apart than ~`h` contribute mutual inductance that a
  2 mm strip over 0.8 mm simply does not have.  It reads 0.83 of Hammerstad and
  that deficit was briefly recorded as "a 15-25 % bias in the horizontal vector
  block".  It is not.  The 16 mm strip reads 1.007.
* The **interior slope** `(L(2l) - L(l)) / l` cancels the ends and is the
  transmission-line `L'`.  Against Hammerstad, 2 -> 4 mm:

      w/h    0.25   0.50   1.00   2.00
      ratio  1.011  1.014  1.015  1.008        (4 -> 8 mm: 1.03 .. 1.04)

  Above one is the right side of the variational bound (a current held uniform
  across the width can only read *high*), and within Hammerstad's own accuracy.

The closed-form image kernel and the Sommerfeld table agree on these numbers to
4 digits, so the default run uses the fast one; ``--layered`` adds the table and
its charge residue (the static kernel has no loss, so its `Z` is purely imaginary
and a residue there would prove nothing).

Run from the project root with ``PYTHONPATH=src``.
"""

from __future__ import annotations

import argparse
import sys

import numpy as np

from mom2d.greens.layered import LayeredGreen
from mom2d.greens.static import StaticImageGreen
from mom2d.line import (hammerstad_microstrip, interior_inductance,
                        uniform_mode_inductance)
from mom2d.stackup import Layer, Stackup

T = 0.8e-3          # substrate height
EPS_R = 4.4
FREQ = 1.0e9
MU0 = 4.0e-7 * np.pi
SHORT = 2.0e-3      # the strip length that reads low
SLOPE = (2.0e-3, 4.0e-3)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--freq", type=float, default=FREQ)
    parser.add_argument("--low", type=float, default=0.95,
                        help="fail if slope/Hammerstad drops below this")
    parser.add_argument("--high", type=float, default=1.10,
                        help="fail above this: a uniform mode cannot read far high")
    parser.add_argument("--layered", action="store_true",
                        help="also run the Sommerfeld table on the short strip (slow)")
    args = parser.parse_args(argv)

    green = StaticImageGreen(T, EPS_R)
    layered = (LayeredGreen(Stackup((Layer("fr4", T, eps_r=EPS_R, tan_delta=0.0),)),
                            top="open", bottom="pec", top_eps_r=1.0)
               if args.layered else None)

    widths = ((0.25, 0.2e-3, 1), (0.5, 0.4e-3, 1), (1.0, 0.4e-3, 2),
              (2.0, 0.4e-3, 4))
    head = (f"{'w/h':>4} {'LHam':>7} {'mu0h/w':>7} {'2mm/len':>8} {'slope':>7} "
            f"{'ratio':>6}")
    if layered:
        head += f" {'|Re/Im|':>9} {'layered':>8}"
    print(head + "   (uH/m)")
    ok = True
    for w_over_h, cell, n_y in widths:
        want, _, _ = hammerstad_microstrip(n_y * cell, T, EPS_R)
        wide = MU0 * T / (n_y * cell)
        short, _, _ = uniform_mode_inductance(green, cell, n_y, SHORT, args.freq)
        slope = interior_inductance(green, cell, n_y, args.freq, SLOPE)
        ratio = slope / want
        row = (f"{w_over_h:4.2f} {want * 1e6:7.4f} {wide * 1e6:7.4f} "
               f"{short * 1e6:8.4f} {slope * 1e6:7.4f} {ratio:6.3f}")
        if layered is not None:
            l_line, l_energy, _ = uniform_mode_inductance(
                layered, cell, n_y, SHORT, args.freq)
            purity = abs(l_energy.real / l_energy.imag)
            row += f" {purity:9.1e} {l_line * 1e6:8.4f}"
            ok = ok and purity < 1e-3
        print(row)
        ok = ok and args.low <= ratio <= args.high

    print("\nratio = interior slope / Hammerstad.  '2mm/len' is the trap: a strip")
    print("2.5 h long has no far mutual inductance and reads ~0.83 of the line value.")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
