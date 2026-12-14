"""Gate for the 1D thin-wire assembly (vertical monopole over the PEC).

Uses the closed-form static kernel, so no Sommerfeld table is built and the
test runs in well under a second.  The layered kernel is checked separately by
``tools/check_monopole.py``; it agrees with this oracle to 0.1-0.3 %, so an
error caught here is an error in the assembly.
"""

from __future__ import annotations

import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))

from mom2d.monopole import (  # noqa: E402
    ThinWireMonopole,
    pec_static_kernel,
    short_monopole_capacitance,
)

LI = 1e-3
FREQ = 1e8
GROUND = 25.0 * LI
LENGTH = 20.0 * LI
RADIUS = 1e-4


def zin(n_panels: int) -> float:
    wire = ThinWireMonopole(GROUND, LENGTH, RADIUS, n_seg=10, n_panels=n_panels)
    return abs(wire.input_impedance(pec_static_kernel(GROUND, RADIUS), FREQ))


def analytic() -> float:
    cap = short_monopole_capacitance(LENGTH, RADIUS)
    return 1.0 / (2.0 * 3.141592653589793 * FREQ * cap)


class TestThinWireMonopole(unittest.TestCase):
    def test_matches_short_monopole_capacitance(self):
        got, want = zin(10), analytic()
        self.assertLess(abs(got / want - 1.0), 0.05,
                        f"|Zin|={got:.1f} vs analytic {want:.1f} "
                        f"(ratio {got / want:.3f})")

    def test_quadrature_converges(self):
        coarse, fine = zin(6), zin(16)
        self.assertLess(abs(fine / coarse - 1.0), 0.03,
                        f"panels 6 -> {coarse:.1f}, 16 -> {fine:.1f}")

    def test_single_panel_is_unresolved(self):
        """One Gauss rule per segment cannot see the 0.1 mm ridge.

        This guards the defect that produced a false 3x discrepancy: the error
        is not a constant factor, it *grows* as the rule is refined, so a
        converged-looking coincidence is not enough.
        """
        naive, converged = zin(1), zin(16)
        self.assertGreater(abs(naive / converged - 1.0), 0.2,
                           f"1 panel gave {naive:.1f}, 16 gave {converged:.1f}")

    def test_radius_must_be_positive(self):
        with self.assertRaises(ValueError):
            ThinWireMonopole(GROUND, LENGTH, 0.0)


if __name__ == "__main__":
    unittest.main()
