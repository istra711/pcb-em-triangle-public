"""A plane or a vertical node outside layer 0: the horizontal path now spans the
stack, the vertical table is still single-layer.

The horizontal kernel used to be single-layer too, and these tests pinned its
refusal.  Since ADR 0008 it is evaluated across interfaces, so the pair below is
checked against its reverse instead.  The vertical table (``vertical_kernel`` /
``vertical_kernel_rho``) is still built over ``[0, t0]`` and *clipped* ``z`` into
the staggered grid, which froze the layered part of the kernel while the
free-space term kept varying -- a plausible number with the physics missing
(measured: the excess was -1.122e-3 at z = 0.7, 0.9 and 1.0 mm in a
0.512/0.512 mm stack).  Those guards stay.

The one case that must stay legal: a node exactly on ``z = t0``, which is where
a via touches the ground.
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
        """Since ADR 0008 the horizontal kernel spans the whole stack.

        The vertical table is still single-layer; its guards are below.  This
        pair checks the reverse direction too, which shares the source medium
        here (both 3.66), so it must agree to quadrature accuracy.
        """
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

    def test_kernel_rejects_below_layer_0(self):
        with self.assertRaises(NotImplementedError):
            self.g.vertical_kernel(1.2 * H1, H1, F, radius_m=0.04e-3)

    def test_kernel_rho_rejects_below_layer_0(self):
        with self.assertRaises(NotImplementedError):
            self.g.vertical_kernel_rho(np.array([1e-4]), 1.2 * H1, H1, F)

    def test_kernel_accepts_exactly_t0(self):
        """The via touching the ground is the common case; it must not raise."""
        ga, gq = self.g.vertical_kernel(H1, H1, F, radius_m=0.04e-3)
        self.assertTrue(np.isfinite(ga))

    def test_kernel_rho_accepts_exactly_t0(self):
        ga, gq = self.g.vertical_kernel_rho(np.array([1e-4]), H1, H1, F)
        self.assertTrue(np.all(np.isfinite(ga)))

    def test_the_clipped_regime_is_gone(self):
        """Before the guard these all returned a finite, plausible-looking number."""
        for z in (0.7e-3, 0.9e-3, 1.0e-3):
            with self.assertRaises(NotImplementedError):
                self.g.vertical_kernel(z, H1, F, radius_m=0.04e-3)


if __name__ == "__main__":
    unittest.main()
