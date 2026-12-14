"""Microstrip Z0 from the model alone, compared with Hammerstad.

This is the Gate 5 number.  Nothing hand-written enters the measurement:

* ``L'`` is the interior slope of the uniform-current mode's magnetic energy
  (ramps on both end edges make that mode divergence-free, so there is no
  charge term to cancel against -- see ``tools/check_line_inductance.py``).
* ``C'`` is the interior slope of the uniform-charge mode: the linear current
  ramp ``x/length`` has divergence ``1/length`` on every cell, and
  ``C = w^2 / (u^T P u)`` with ``P = -omega * Im(u^T Z u)``.
* ``Z0 = sqrt(L'/C')``, ``eps_eff = c^2 L' C'``.

Both slopes use the same two strips (2 and 4 mm), so the end effects -- missing
far mutual inductance, fringing charge at the ends -- drop out to first order.

The layered kernel is required for ``C'``: the closed-form image kernel fills all
space with ``eps_r`` and gives ``eps_eff ~= eps_r`` (4.30 measured), which is the
contrast that shows the air/dielectric interface is being modelled.  ``L'`` is
magnetic and the two kernels agree on it to 4 digits.

Measured 2026-11-02, ``w/h = 0.5`` (0.4 mm on 0.8 mm FR-4), 100 MHz, with the
**variational transverse profile** (the default since 2026-10-30):

    cells/height  cells across   C'/Ham   Z0/Ham   Z0 (ohm)   time
    2             1              0.948    1.034    98.64       95 s
    4             2              0.949    1.034    98.61      161 s
    8             4              0.971    1.012    96.54      620 s

The transverse profile is the lever, and an **even** number of rows cannot test
it: for a symmetric strip an even profile is constrained to ``[a, a]``, which is
the uniform one, so the 2-row point moves nothing (0.07 %).  The first genuine
freedom is 4 rows (``[a, b, b, a]``); it takes ``C'`` from 0.948 to 0.971 of
Hammerstad and ``Z0`` from +3.4 % to **+1.2 %**.

So the 96.54 ohm row of 2026-10-28 **is** reproducible, and the retraction that
followed it was wrong: it had been checked against ``--uniform``, the default
before 2026-10-30, which cannot concentrate charge at the strip edges and reads
~2 % high at every mesh.  The earlier claim that "more cells are not the answer"
was measured with 1-5 cells *across the strip*, which cannot resolve a
``1/sqrt(r)`` edge singularity at all.

Independent cross-check (2026-11-02): the 2-D finite-difference cross-section
(``tools/cross_section_2d.py``, 60 cells across) gives ``C' = 60.88 pF/m``
against Hammerstad's 61.13 (-0.40 %) and the model's 59.32 at 4 rows (-2.9 %),
so the residual is transverse resolution, not a measurement artefact.

How far it has to go is a cost question, not a question of principle: the FD
needs ~60 cells across for 0.4 %, which is 15x the unknowns of the 4-row point
(620 s).  The gate is therefore quoted at the 4-row mesh, +1.2 %, with the
residual stated.

Run from the project root with ``PYTHONPATH=src``. The default is 95 s;
``--cell 0.1 --ny 4`` reproduces the +1.2 % row (620 s).
"""

from __future__ import annotations

import argparse
import sys
import time

import numpy as np

from mom2d.greens.layered import LayeredGreen
from mom2d.line import hammerstad_microstrip, line_parameters
from mom2d.stackup import Layer, Stackup

T = 0.8e-3
EPS_R = 4.4
C0 = 299792458.0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cell", type=float, default=0.4e-3)
    parser.add_argument("--ny", type=int, default=1, help="cells across the width")
    parser.add_argument("--freq", type=float, default=1.0e8)
    parser.add_argument("--uniform", action="store_true",
                        help="hold the transverse profile uniform. This was the default "
                             "until 2026-10-30 and it measures a different model: it "
                             "reads Z0 ~2 % high because the charge cannot concentrate "
                             "at the strip edges")
    parser.add_argument("--tol", type=float, default=0.05,
                        help="exit 1 if |Z0/Hammerstad - 1| exceeds this")
    args = parser.parse_args(argv)

    width = args.ny * args.cell
    l_ham, z0_ham, ee_ham = hammerstad_microstrip(width, T, EPS_R)
    c_ham = np.sqrt(ee_ham) / (z0_ham * C0)

    green = LayeredGreen(Stackup((Layer("fr4", T, eps_r=EPS_R, tan_delta=0.0),)),
                         top="open", bottom="pec", top_eps_r=1.0)
    t0 = time.time()
    l_line, c_line, z0, ee = line_parameters(
        green, args.cell, args.ny, args.freq, variational=not args.uniform)
    dt = time.time() - t0

    print(f"w/h = {width / T:.2f}, {args.ny} cell(s) across, cell {args.cell * 1e3:.2f} mm, "
          f"{args.freq / 1e6:.0f} MHz   [{dt:.0f} s]")
    print(f"{'':10}{'model':>12}{'Hammerstad':>12}{'ratio':>8}")
    for name, got, want, scale, unit in (
            ("L'", l_line, l_ham, 1e6, "uH/m"),
            ("C'", c_line, c_ham, 1e12, "pF/m"),
            ("Z0", z0, z0_ham, 1.0, "ohm"),
            ("eps_eff", ee, ee_ham, 1.0, "")):
        print(f"{name:10}{got * scale:12.4f}{want * scale:12.4f}{got / want:8.3f}  {unit}")

    print("\nThe model alone: uniform-current mode for L', uniform-charge mode for C',")
    print("both as interior slopes between 2 and 4 mm.  The residual is transverse")
    print("resolution: an even row count cannot move the profile ([a, a]), and four")
    print("rows take Z0 from +3.4 % to +1.2 % (see the docstring table).")
    return 0 if abs(z0 / z0_ham - 1.0) <= args.tol else 1


if __name__ == "__main__":
    sys.exit(main())
