"""Planes or vertical nodes outside layer 0.

The horizontal kernel spans the stack since ADR 0008.  The vertical table used
to be single-layer only; ADR 0014 now builds per-layer tables for multi-layer
stacks (same-layer and cross-layer `-r_tm` for ``GAzz``, scaled by
``eps_src/eps_top`` across layers, and the scalar ``u/v`` continuation for
``Gq``).  Nodes outside the whole stack are still
refused; the old clipped regime remains gone.
"""

from __future__ import annotations

import pathlib
import sys
import unittest

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))

from mom2d.greens.layered import LayeredGreen  # noqa: E402
from mom2d.stackup import Layer, Stackup  # noqa: E402

F = 1e9
H1 = 0.512e-3
RHO = np.array([1e-3, 3e-3])


def two_layer() -> LayeredGreen:
    return LayeredGreen(Stackup((Layer("upper", H1, eps_r=3.66),
                                 Layer("lower", H1, eps_r=3.66))),
                        top="pec", bottom="pec")


class HorizontalRange(unittest.TestCase):
    def test_spatial_handles_a_plane_below_layer_0(self):
        """Since ADR 0008 the horizontal kernel spans the whole stack."""
        g = two_layer()
        ga, gq = g.spatial(RHO, 1.2 * H1, 0.1 * H1, F)
        self.assertTrue(np.all(np.isfinite(ga)))
        self.assertTrue(np.all(np.isfinite(gq)))
        ga2, gq2 = g.spatial(RHO, 0.1 * H1, 1.2 * H1, F)
        np.testing.assert_allclose(ga, ga2, rtol=1e-6, atol=1e-18)
        np.testing.assert_allclose(gq, gq2, rtol=1e-6, atol=1e-18)

    def test_spatial_rejects_negative(self):
        g = two_layer()
        with self.assertRaises(NotImplementedError):
            g.spatial(RHO, -1e-6, 0.0, F)


class VerticalRange(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.g = two_layer()
        cls.g.prepare_vertical(F, n_z=5, radius_m=0.04e-3)

    def test_kernel_accepts_nodes_below_layer_0(self):
        ga, gq = self.g.vertical_kernel(1.2 * H1, H1, F, radius_m=0.04e-3)
        self.assertTrue(np.isfinite(ga))
        self.assertTrue(np.isfinite(gq))

    def test_kernel_rho_accepts_nodes_below_layer_0(self):
        ga, gq = self.g.vertical_kernel_rho(
            np.array([1e-4]), np.array([1.2 * H1]), np.array([H1]), F)
        self.assertTrue(np.all(np.isfinite(ga)))
        self.assertTrue(np.all(np.isfinite(gq)))

    def test_kernel_and_kernel_rho_agree_for_any_layer(self):
        for z1, z2 in ((0.2 * H1, 0.3 * H1),
                       (0.2 * H1, 0.9 * H1),
                       (1.2 * H1, 1.3 * H1)):
            a1, q1 = self.g.vertical_kernel(z1, z2, F, radius_m=0.04e-3)
            a2, q2 = self.g.vertical_kernel_rho(
                np.array([[0.04e-3]]), np.array([[z1]]),
                np.array([[z2]]), F)
            self.assertAlmostEqual(abs(a1 - a2[0, 0]) / abs(a1), 0.0,
                                   places=10)
            self.assertAlmostEqual(abs(q1 - q2[0, 0]) / abs(q1), 0.0,
                                   places=10)

    def test_cross_layer_kernel_is_symmetric(self):
        z1, z2 = 0.2 * H1, 0.9 * H1
        a12, q12 = self.g.vertical_kernel(z1, z2, F, radius_m=0.04e-3)
        a21, q21 = self.g.vertical_kernel(z2, z1, F, radius_m=0.04e-3)
        self.assertLess(abs(a12 - a21) / abs(a12), 1e-9)
        self.assertLess(abs(q12 - q21) / abs(q12), 1e-9)

    def test_nodes_outside_the_stack_are_still_refused(self):
        for z in (-1e-6, 2.1 * H1, 3.0 * H1):
            with self.assertRaises(NotImplementedError):
                self.g.vertical_kernel(z, H1, F, radius_m=0.04e-3)


if __name__ == "__main__":
    unittest.main()
