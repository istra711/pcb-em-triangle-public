"""Reproducible check: emulate the monopole with the *layered* kernel.

The unit test uses the closed-form static kernel so it can run in a fraction of
a second.  This tool does the same solve through the tabulated Sommerfeld kernel
and compares the two, which is what validates the tabulation against an
independent oracle at the structure level rather than point by point.

Run from the project root::

    python tools/check_monopole.py
"""

from __future__ import annotations

import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))

from mom2d.greens.layered import LayeredGreen  # noqa: E402
from mom2d.monopole import (  # noqa: E402
    ThinWireMonopole,
    pec_static_kernel,
    short_monopole_capacitance,
)
from mom2d.stackup import Layer, Stackup  # noqa: E402

GROUND = 25e-3
LENGTH = 20e-3
RADIUS = 1e-4
FREQ = 1e8


def main() -> int:
    green = LayeredGreen(
        Stackup((Layer("air", GROUND, eps_r=1.0, tan_delta=0.0),)),
        top="open", bottom="pec", top_eps_r=1.0,
    )
    t0 = time.perf_counter()
    green.prepare_vertical(FREQ, n_z=41, radius_m=RADIUS)
    print(f"vertical table built in {time.perf_counter() - t0:.0f} s")

    def layered(z1, z2):
        return green.vertical_kernel(z1, z2, FREQ, radius_m=RADIUS)

    wire = ThinWireMonopole(GROUND, LENGTH, RADIUS, n_seg=10, n_panels=10)
    z_layered = abs(wire.input_impedance(layered, FREQ))
    z_static = abs(wire.input_impedance(pec_static_kernel(GROUND, RADIUS), FREQ))
    cap = short_monopole_capacitance(LENGTH, RADIUS)
    analytic = 1.0 / (2.0 * 3.141592653589793 * FREQ * cap)

    print(f"layered  |Zin| = {z_layered:8.1f} ohm")
    print(f"static   |Zin| = {z_static:8.1f} ohm   (layered/static "
          f"{z_layered / z_static:.3f})")
    print(f"analytic |Zin| = {analytic:8.1f} ohm   (layered/analytic "
          f"{z_layered / analytic:.3f})")

    ok = abs(z_layered / z_static - 1.0) < 0.03 and abs(z_layered / analytic - 1.0) < 0.05
    print("RESULT:", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
