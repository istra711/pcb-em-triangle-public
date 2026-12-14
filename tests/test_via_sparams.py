"""Two-port S-parameters of a via-launched microstrip line (Gate 5).

The structure is a 1-cell-wide line with a via at each end; each port is the
delta gap at a via's foot, so the current crossing it is the current through the
substrate.  Driving both ports with ``V = (1,0)`` and ``V = (0,1)`` (a 0 V gap is
the shorted contact) and reading both port currents gives the admittance matrix
from two *different* solves -- so ``Y12 == Y21`` is a real reciprocity test.

Two conventions had to be settled, both recorded in ``via_sparams``:

* ``z_to_s(inv(Y))`` is invalid here.  The ports are in series through the strip,
  so ``Y`` is singular and the DUT has no Z-matrix.  The identity used instead,
  ``(I - Z0 Y)(I + Z0 Y)^-1``, reproduces ``Zs/(2 Z0 + Zs)`` and
  ``2 Z0/(2 Z0 + Zs)`` exactly for a series element.
* Port polarity.  The raw ``Y`` has ``Y11 == Y12`` where a series DUT requires
  ``Y11 == -Y12``; the only diagonal similarity that fixes the structure without
  breaking reciprocity is ``diag(1, -1)``, and the through limit pins it (one
  cell must read ``S21 ~ +1``, not ``-1``).

Gates: passivity, reciprocity, and the delay slope ``d(arg S21)/dL = -beta``
between two lengths.  The slope is the right test rather than the absolute phase:
the reference plane sits at the via feet, so a *constant* phase offset remains
(measured -0.23 rad at 1 GHz, 1 mm cell) and cancels in the difference.  The two
lengths also keep the fixed via reactance from masquerading as dispersion.
"""

from __future__ import annotations

import unittest

import numpy as np

from mom2d.greens.layered import LayeredGreen
from mom2d.line import hammerstad_microstrip
from mom2d.stackup import Layer, Stackup
from mom2d.via_sparams import via_line_two_port

H = 0.8e-3
EPS_R = 4.4
CELL = 0.4e-3
RADIUS = 1e-4
FREQ = 1.0e9
C0 = 299792458.0


def green():
    return LayeredGreen(Stackup((Layer("fr4", H, eps_r=EPS_R, tan_delta=0.0),)),
                        top="open", bottom="pec", top_eps_r=1.0)


class TestViaLineTwoPort(unittest.TestCase):
    def test_delta_gap_is_the_zero_gap_limit(self):
        """``gap_m = 0`` must reproduce the delta-gap result bit for bit.

        The finite gap generalises the old excitation rather than forking it, so
        this is a regression on the numbers this module produced before
        ``gap_m`` existed.  The reference is the *documented* delta-gap value in
        `validation/acceptance.md`; if a change moves it, that is a change to the
        port model and has to be argued, not absorbed.
        """
        # Pinned to n_z = 9, the table these numbers were recorded at.  The
        # production default moved to 41 on 2026-10-30 (the answer moves 3.5 %
        # in the reactance between the two), and that default is covered by
        # test_frill and tools/check_nz_resolution.py.  This test guards the
        # port model at a fixed configuration, not the default.
        delta = via_line_two_port(green(), 10, CELL, H, RADIUS, FREQ,
                                  z_ref=self.z0, gap_m=0.0, n_z=9)
        self.assertAlmostEqual(delta.s[0, 0].real, -0.045041, delta=1e-4)
        self.assertAlmostEqual(delta.s[0, 0].imag, -0.149500, delta=1e-4)
        self.assertAlmostEqual(delta.s[1, 0].real, 0.933131, delta=1e-4)
        self.assertAlmostEqual(delta.s[1, 0].imag, -0.323616, delta=1e-4)

    def test_finite_gap_halves_the_excess(self):
        """The finite gap is an improvement, not the fix (ADR 0002).

        Spreading the drive over the last 0.2 mm of the via halves the port's
        shunt capacitance (0.53 -> 0.26 pF at `nseg = 8`), which shows up as
        `|S11|` dropping from 0.156 to 0.076.  It does *not* converge under
        refinement and it still depends on the gap height, so this pins the
        improvement while leaving the defect visible in
        `tools/check_port_reflection.py` (which fails on purpose).
        """
        delta = via_line_two_port(green(), 10, CELL, H, RADIUS, FREQ,
                                  z_ref=self.z0, gap_m=0.0, n_z=9)
        gap = via_line_two_port(green(), 10, CELL, H, RADIUS, FREQ,
                                z_ref=self.z0, gap_m=0.2e-3, n_z=9)
        self.assertLess(abs(gap.s[0, 0]), 0.6 * abs(delta.s[0, 0]),
                        f"|S11| {abs(gap.s[0, 0]):.4f} vs delta "
                        f"{abs(delta.s[0, 0]):.4f}")
        self.assertLessEqual(gap.passivity, 1.0 + 1e-6)

    def test_gap_must_be_resolved(self):
        # fewer than two segments in the gap would make the excitation meaningless
        with self.assertRaises(ValueError):
            via_line_two_port(green(), 10, CELL, H, RADIUS, FREQ,
                              z_ref=50.0, nseg=8, gap_m=0.05e-3)

    @classmethod
    def setUpClass(cls):
        _, z0, eps_eff = hammerstad_microstrip(CELL, H, EPS_R)
        cls.z0 = z0
        cls.beta = 2 * np.pi * FREQ * np.sqrt(eps_eff) / C0
        cls.short = via_line_two_port(green(), 5, CELL, H, RADIUS, FREQ, z_ref=z0)
        cls.long = via_line_two_port(green(), 10, CELL, H, RADIUS, FREQ, z_ref=z0)
        cls.tiny = via_line_two_port(green(), 1, CELL, H, RADIUS, FREQ, z_ref=z0)

    def test_reciprocity(self):
        # the two columns come from different solves, so this is not a symmetry
        # of the assembled matrix
        for port in (self.short, self.long):
            self.assertLess(abs(port.y[0, 1] / port.y[1, 0] - 1.0), 1e-6)

    def test_passivity(self):
        for port in (self.short, self.long, self.tiny):
            self.assertLessEqual(port.passivity, 1.0 + 1e-6,
                                 f"|S11|^2+|S21|^2 = {port.passivity:.6f}")

    def test_through_limit_is_a_forward_through(self):
        # one cell: the DUT is almost a wire between the ports, so S21 must be
        # ~+1 (not -1) and the return loss small.  This is what pins the port-2
        # polarity, the last convention that was wrong.
        self.assertGreater(self.tiny.s[1, 0].real, 0.9)
        self.assertLess(abs(self.tiny.s[0, 0]), 0.25)

    def test_line_transmits(self):
        self.assertGreater(abs(self.short.s[1, 0]), 0.9)
        self.assertLess(abs(self.short.s[0, 0]), 0.25)

    def test_delay_slope_is_beta(self):
        # arg(S21) ~ -beta*L + constant; the constant is the reference plane at
        # the via feet and cancels here.
        dphi = np.angle(self.long.s[1, 0]) - np.angle(self.short.s[1, 0])
        dL = self.long.length_m - self.short.length_m
        ratio = (dphi / dL) / -self.beta
        self.assertGreater(ratio, 0.85, f"delay slope {ratio:.3f} of -beta")
        self.assertLess(ratio, 1.10, f"delay slope {ratio:.3f} of -beta")

    def test_return_loss_does_not_grow_with_length(self):
        # a matched line's discontinuity is per-port, not per-length
        self.assertLess(abs(self.long.s[0, 0]) - abs(self.short.s[0, 0]), 0.02)


if __name__ == "__main__":
    unittest.main()
