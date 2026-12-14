"""The 2-D stripline reference solver, on its own.

`tools/stripline_cross_section.py` is the independent reference for the offset
stripline gate, so its own correctness matters.  These tests are the cheap ones:
the centred geometry against Cohn, the ``h1 <-> b - h1`` symmetry, monotonic
behaviour towards a plane, and independence from the far wall.  The expensive
MoM comparison lives in `tools/check_offset_stripline.py`.
"""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))), "tools"))

from stripline_cross_section import (capacitance, cohn_stripline_z0,  # noqa: E402
                                     reference, reference_pair,
                                     sheet_charges)

W = 0.5e-3
B = 1.024e-3
ER = 3.66


class StriplineCrossSectionTest(unittest.TestCase):
    def test_centred_matches_cohn(self):
        # n = 10 -> 20 is the cheap pair; the Richardson value is quoted
        r = reference(W, B, 0.5 * B, ER, span=3.0, n=10)
        want = cohn_stripline_z0(W, B, ER)
        self.assertLess(abs(r["z0_richardson"] / want - 1.0), 0.01)

    def test_convergence_is_first_order(self):
        z1 = reference(W, B, 0.5 * B, ER, span=3.0, n=10)["z0"]
        z2 = reference(W, B, 0.5 * B, ER, span=3.0, n=20)["z0"]
        z3 = reference(W, B, 0.5 * B, ER, span=3.0, n=40)["z0"]
        ratio = (z2 - z1) / (z3 - z2)
        self.assertGreater(ratio, 1.5)
        self.assertLess(ratio, 2.6)

    def test_offset_symmetry(self):
        # n = 10 is too coarse here: the z-grid splits h1 and h2 into a
        # different number of cells on the two sides, and the rounding of
        # n1/n2 differs enough to give 0.26 %.  At n = 20 the pair is 0.05 %.
        a = reference(W, B, 0.25 * B, ER, span=3.0, n=20)["z0_richardson"]
        c = reference(W, B, 0.75 * B, ER, span=3.0, n=20)["z0_richardson"]
        self.assertLess(abs(c / a - 1.0), 0.002)

    def test_moving_towards_a_plane_lowers_z0(self):
        values = [reference(W, B, f * B, ER, span=3.0, n=10)["z0_richardson"]
                  for f in (0.5, 0.4, 0.3, 0.2)]
        for a, b in zip(values, values[1:]):
            self.assertGreater(a, b)

    def test_far_wall_does_not_set_the_answer(self):
        near = reference(W, B, 0.3 * B, ER, span=2.0, n=10)["z0_richardson"]
        far = reference(W, B, 0.3 * B, ER, span=4.0, n=10)["z0_richardson"]
        self.assertLess(abs(far / near - 1.0), 0.002)

    def test_capacitance_is_proportional_to_permittivity(self):
        # the Laplace operator is linear in eps, so this must hold to round-off
        c1, _ = capacitance(W, B, 0.3 * B, 1.0, span=3.0, n=10)
        c4, _ = capacitance(W, B, 0.3 * B, 4.0, span=3.0, n=10)
        self.assertAlmostEqual(c4 / c1, 4.0, places=9)


class BroadsidePairTest(unittest.TestCase):
    """The even/odd modes of two sheets, which the MoM broadside gate quotes."""

    ZLO = 0.5 * B - 0.128e-3
    ZHI = 0.5 * B + 0.128e-3

    def test_odd_is_below_even(self):
        ev = reference_pair(W, B, self.ZLO, self.ZHI, "even", ER,
                            span=3.0, n=10)["z0_richardson"]
        od = reference_pair(W, B, self.ZLO, self.ZHI, "odd", ER,
                            span=3.0, n=10)["z0_richardson"]
        self.assertLess(od, ev)
        self.assertLess(od / ev, 0.98)

    def test_odd_does_not_collapse(self):
        ev = reference_pair(W, B, self.ZLO, self.ZHI, "even", ER,
                            span=3.0, n=10)["z0_richardson"]
        od = reference_pair(W, B, self.ZLO, self.ZHI, "odd", ER,
                            span=3.0, n=10)["z0_richardson"]
        self.assertGreater(od / ev, 0.6)

    def test_even_lies_between_the_parallel_pair_and_one_sheet(self):
        # each sheet is at h1, so *independent* strips in parallel would be
        # Z0(h1)/2; the sheets shield each other, so the even mode is above that
        # but below a single strip at h1.
        one = reference(W, B, self.ZLO, ER, span=3.0, n=10)["z0_richardson"]
        ev = reference_pair(W, B, self.ZLO, self.ZHI, "even", ER,
                            span=3.0, n=10)["z0_richardson"]
        self.assertGreater(ev, 0.5 * one)
        self.assertLess(ev, one)

    def test_zero_separation_approaches_the_single_sheet(self):
        # n = 20 keeps two cells across the 20 um gap; at n = 10 the gap is
        # narrower than a cell and the limit is not resolved (7.7 % off)
        single = reference(W, B, 0.5 * B, ER, span=3.0, n=20)["z0_richardson"]
        ev = reference_pair(W, B, 0.5 * B - 0.01e-3, 0.5 * B + 0.01e-3,
                            "even", ER, span=3.0, n=20)["z0_richardson"]
        self.assertLess(abs(ev / single - 1.0), 0.06)

    def test_sheets_must_be_ordered_and_inside(self):
        with self.assertRaises(ValueError):
            sheet_charges(W, B, (0.6e-3, 0.4e-3), (1.0, 1.0), ER, n=5)
        with self.assertRaises(ValueError):
            sheet_charges(W, B, (0.0,), (1.0,), ER, n=5)
        with self.assertRaises(ValueError):
            sheet_charges(W, B, (1.2e-3,), (1.0,), ER, n=5)  # beyond z = b
        with self.assertRaises(ValueError):
            sheet_charges(W, B, (0.4e-3,), (1.0, 2.0), ER, n=5)
        with self.assertRaises(ValueError):
            sheet_charges(W, B, (0.4e-3, 0.4e-3), (1.0, 0.0), ER, n=5)  # repeated


if __name__ == "__main__":
    unittest.main()
