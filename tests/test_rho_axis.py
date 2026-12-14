"""Gate for the vertical table's horizontal-separation (rho) axis.

Two vertical elements at different ``(x, y)`` need ``GAzz`` and ``Gq`` at
``rho != a``.  The table stores the smooth excess over the free-space term, so
the radial axis is interpolated and the singular part is added exactly.

The oracle is the closed-form static kernel.  It is exact (no quadrature), and
at 100 MHz on a millimetre structure the full-wave correction is ~1e-3, so it
can be used directly.

The regression this file guards: an earlier lookup computed the radius index as
``(rho - rho0) / dr``, which assumes a uniform grid.  With log-spaced radii every
point past the second landed on the wrong plane and the error looked like a
kernel defect (values up to 60 % low).  Midpoints between non-uniform nodes are
therefore tested explicitly.

``Gq`` is measured against the *direct* term rather than against itself: at
large rho, ``1/R - 1/R_i`` is a small difference of large numbers, so its
relative error grows while its absolute contribution does not.
"""

from __future__ import annotations

import pathlib
import sys
import unittest

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))

from mom2d.greens.layered import LayeredGreen, MU0  # noqa: E402
from mom2d.stackup import Layer, Stackup  # noqa: E402
from mom2d.units import EPS0  # noqa: E402

T = 4e-3
A = 1e-4
F = 1e8
RHO = np.geomspace(A, 3e-3, 9)


def static(rho, z1, z2):
    d = abs(z1 - z2)
    ri = 2.0 * T - z1 - z2
    ga = MU0 / (4 * np.pi) * (1 / np.hypot(rho, d) + 1 / np.hypot(rho, ri))
    gq = 1 / (4 * np.pi * EPS0) * (1 / np.hypot(rho, d) - 1 / np.hypot(rho, ri))
    return ga, gq


class TestRhoAxis(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.green = LayeredGreen(
            Stackup((Layer("air", T, eps_r=1.0, tan_delta=0.0),)),
            top="open", bottom="pec", top_eps_r=1.0)
        cls.green.prepare_vertical(F, n_z=13, radius_m=A, rho_m=RHO)

    def _pairs(self):
        return [(T - 1e-3, T - 1e-3), (T - 0.5e-3, T - 1.5e-3),
                (T - 2e-3, T - 2e-3)]

    def test_nodes_match_static_kernel(self):
        for rho in RHO:
            for z1, z2 in self._pairs():
                ga, gq = self.green.vertical_kernel_rho(np.array([rho]), z1, z2, F)
                ga_s, gq_s = static(rho, z1, z2)
                self.assertLess(abs(ga[0].real / ga_s - 1), 1e-2,
                                f"GA at rho={rho:.4e}")
                # gq measured against the direct-term scale
                direct = 1 / (4 * np.pi * EPS0 * np.hypot(rho, abs(z1 - z2)))
                self.assertLess(abs(gq[0].real - gq_s) / direct, 1e-2,
                                f"Gq at rho={rho:.4e}")

    def test_midpoints_match_static_kernel(self):
        """Non-uniform nodes: the interval must be searched, not divided into."""
        mids = np.sqrt(RHO[:-1] * RHO[1:])
        for rho in mids:
            for z1, z2 in self._pairs():
                ga, gq = self.green.vertical_kernel_rho(np.array([rho]), z1, z2, F)
                ga_s, gq_s = static(rho, z1, z2)
                self.assertLess(abs(ga[0].real / ga_s - 1), 2e-2,
                                f"GA at midpoint rho={rho:.4e}")
                direct = 1 / (4 * np.pi * EPS0 * np.hypot(rho, abs(z1 - z2)))
                self.assertLess(abs(gq[0].real - gq_s) / direct, 2e-2,
                                f"Gq at midpoint rho={rho:.4e}")

    def test_self_radius_slice_matches_vertical_kernel(self):
        for z1, z2 in self._pairs():
            a1, q1 = self.green.vertical_kernel(np.array([z1]), np.array([z2]),
                                                F, radius_m=A)
            a2, q2 = self.green.vertical_kernel_rho(np.array([A]), z1, z2, F)
            self.assertLess(abs(a2[0] / a1[0] - 1), 1e-12)
            self.assertLess(abs(q2[0] / q1[0] - 1), 1e-12)

    def test_below_radius_clamps_to_radius(self):
        a1, q1 = self.green.vertical_kernel_rho(np.array([0.0]), T - 1e-3,
                                                T - 1e-3, F)
        a2, q2 = self.green.vertical_kernel_rho(np.array([A]), T - 1e-3,
                                                T - 1e-3, F)
        self.assertLess(abs(a1[0] / a2[0] - 1), 1e-12)
        self.assertLess(abs(q1[0] / q2[0] - 1), 1e-12)


if __name__ == "__main__":
    unittest.main()
