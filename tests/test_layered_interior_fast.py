"""The vectorised interior kernel must equal the per-radius loop.

`_spatial_interior` hoists the k-grid, the weights and the four plane
reflections out of the radius loop (they do not depend on the radius) and
evaluates `J0(k r)` as an outer product.  `_spatial_interior_loop` is the
original implementation, kept as the oracle: the quadrature is identical, so the
only difference must be floating-point summation order.
"""

import unittest

import numpy as np

from mom2d.greens.layered import LayeredGreen, _interp_uniform
from mom2d.stackup import Layer, Stackup


def green(h=0.508e-3, eps_r=3.66):
    return LayeredGreen(Stackup((Layer("d", h, eps_r=eps_r),)),
                        top="open", bottom="pec")


RHO = np.concatenate([np.linspace(1e-5, 1e-3, 12),
                      np.linspace(1.5e-3, 1e-2, 8)])


class InteriorVectorisedTest(unittest.TestCase):
    def test_uniform_table_interpolation_matches_np_interp(self):
        rng = np.random.default_rng(21)
        grid = np.linspace(1.0e-5, 1.0e-2, 4000)
        table = (rng.normal(size=grid.size)
                 + 1j * rng.normal(size=grid.size))
        x = np.concatenate(([-1.0, 0.0, grid[0], grid[-1], 2.0 * grid[-1]],
                            np.linspace(grid[0], grid[-1], 257)))
        got = _interp_uniform(x, grid, table)
        want = (np.interp(x, grid, table.real)
                + 1j * np.interp(x, grid, table.imag))
        np.testing.assert_allclose(got, want, atol=1e-10, rtol=1e-10)

    def test_matches_the_loop_to_round_off(self):
        g = green()
        f = 1.0e9
        for z, zp in ((0.0, 0.0), (0.254e-3, 0.254e-3), (0.254e-3, 0.0),
                      (0.4e-3, 0.1e-3), (0.508e-3, 0.508e-3)):
            a = g._spatial_interior(RHO, z, zp, f)
            b = g._spatial_interior_loop(RHO, z, zp, f)
            for got, want in zip(a, b):
                rel = np.abs(got - want).max() / np.abs(want).max()
                self.assertLess(rel, 1e-12, f"z={z}, z'={zp}: {rel:.2e}")

    def test_order_of_radii_does_not_change_the_answer(self):
        # The reversed radius vector reaches BLAS as a reversed panel, so the
        # summation order inside the matmul differs.  That is round-off, not a
        # model change: compare against the scale of the array (an element that
        # happens to be near zero must not set the tolerance) -- this is the
        # same measure the loop-oracle test uses.
        g = green()
        f = 2.0e9
        a = g._spatial_interior(RHO, 0.254e-3, 0.0, f)
        b = g._spatial_interior(RHO[::-1], 0.254e-3, 0.0, f)
        for got, want in ((a[0], b[0][::-1]), (a[1], b[1][::-1])):
            rel = np.abs(got - want).max() / np.abs(want).max()
            self.assertLess(rel, 1e-12, f"reversed radii differ by {rel:.2e}")

    def test_out_of_range_plane_still_raises(self):
        g = green()
        with self.assertRaises(NotImplementedError):
            g._spatial_interior(RHO, -1e-3, 0.0, 1e9)
        with self.assertRaises(NotImplementedError):
            g._spatial_interior(RHO, 0.0, 2e-3, 1e9)

    def test_empty_radius_returns_empty(self):
        g = green()
        ga, gq = g._spatial_interior(np.array([]), 0.254e-3, 0.0, 1e9)
        self.assertEqual(ga.size, 0)
        self.assertEqual(gq.size, 0)
