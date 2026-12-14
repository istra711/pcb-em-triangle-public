"""Multi-plane offset tables and the multi-plane matvec.

`build_tables` fills one offset table per ordered plane pair, because the
layered kernel depends on both heights and not only on their difference.  The
operator sums one convolution per pair over per-plane grids.

The gate is the same 1e-12 G1 test as the single-plane case, now across four
blocks: the FFT matvec must equal the dense two-plane product.
"""

import unittest

import numpy as np

from mom2d.assembly import assemble_dense
from mom2d.basis import RooftopSpace
from mom2d.fft import FFTOperator, build_tables, toeplitz_matrix
from mom2d.geometry import BBox, CellSet, GridSpec, rasterize, rect
from mom2d.greens.layered import LayeredGreen
from mom2d.stackup import Layer, Stackup

F = 1.0e9
CELL = 1.0e-3
H = 2.0e-3          # layer thickness; the second plane sits at H/2
Z2 = 0.5 * H


def green():
    return LayeredGreen(Stackup((Layer("d", H, eps_r=3.66),)),
                        top="open", bottom="pec")


def space_two_planes(nx=3, ny=3):
    grid = GridSpec(CELL, BBox(0.0, 0.0, nx * CELL, ny * CELL))
    one = rasterize([rect(0, 0, nx * CELL, ny * CELL)], grid)
    occ = {0: one.occupancy[0], 1: one.occupancy[0].copy()}
    return grid, CellSet(grid=grid, occupancy=occ), RooftopSpace(
        CellSet(grid=grid, occupancy=occ))


class SinglePlaneToeplitzTest(unittest.TestCase):
    def test_dense_toeplitz_fill_matches_the_fft_matvec(self):
        grid = GridSpec(CELL, BBox(0.0, 0.0, 3 * CELL, 2 * CELL))
        cells = rasterize([rect(0, 0, 3 * CELL, 2 * CELL)], grid)
        space = RooftopSpace(cells)
        tables = build_tables(grid, green(), F, z_m=0.0)
        op = FFTOperator(tables, space, F)
        z = toeplitz_matrix(op)
        rng = np.random.default_rng(17)
        x = rng.normal(size=space.n_unknowns) + 1j * rng.normal(
            size=space.n_unknowns)
        np.testing.assert_allclose(z @ x, op.matvec(x), rtol=0, atol=1e-12)

    def test_multiplane_is_refused_with_a_clear_error(self):
        grid = GridSpec(CELL, BBox(0.0, 0.0, 3 * CELL, 2 * CELL))
        cells = rasterize([rect(0, 0, 3 * CELL, 2 * CELL)], grid)
        space = RooftopSpace(cells)
        tables = build_tables(grid, green(), F, planes=(0.0, Z2))
        op = FFTOperator(tables, space, F, layer_z_m={0: 0.0, 1: Z2})
        with self.assertRaises(NotImplementedError):
            toeplitz_matrix(op)


class MultiPlaneTableTest(unittest.TestCase):
    def test_one_plane_still_fills_the_single_plane_fields(self):
        grid = GridSpec(CELL, BBox(0.0, 0.0, 3 * CELL, 2 * CELL))
        t = build_tables(grid, green(), F, z_m=0.0)
        self.assertFalse(t.is_multiplane)
        self.assertEqual(t.planes, (0.0,))
        self.assertEqual(len(t.kv_pairs), 1)
        self.assertIs(t.kq, t.kq_pairs[(0.0, 0.0)])

    def test_two_planes_fill_every_ordered_pair(self):
        grid = GridSpec(CELL, BBox(0.0, 0.0, 3 * CELL, 2 * CELL))
        t = build_tables(grid, green(), F, planes=(0.0, Z2))
        self.assertTrue(t.is_multiplane)
        self.assertEqual(set(t.kq_pairs), {(0.0, 0.0), (0.0, Z2),
                                           (Z2, 0.0), (Z2, Z2)})

    def test_pairs_are_reciprocal(self):
        grid = GridSpec(CELL, BBox(0.0, 0.0, 3 * CELL, 2 * CELL))
        t = build_tables(grid, green(), F, planes=(0.0, Z2))
        a = t.kq_pairs[(0.0, Z2)]
        b = t.kq_pairs[(Z2, 0.0)]
        # k(za, zb, d) = k(zb, za, -d)
        self.assertLess(np.abs(a - b[::-1, ::-1]).max() / np.abs(a).max(), 1e-12)


class MultiPlaneMatvecTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.grid, cls.cells, cls.space = space_two_planes()
        cls.green = green()
        cls.layer_z = {0: 0.0, 1: Z2}
        cls.dense = assemble_dense(cls.space, cls.green, F,
                                   layer_z_m=cls.layer_z).z
        cls.tables = build_tables(cls.grid, cls.green, F, planes=(0.0, Z2))
        cls.op = FFTOperator(cls.tables, cls.space, F, layer_z_m=cls.layer_z)
        rng = np.random.default_rng(11)
        cls.x = (rng.normal(size=cls.space.n_unknowns)
                 + 1j * rng.normal(size=cls.space.n_unknowns))

    def test_two_planes_are_actually_present(self):
        self.assertEqual(self.op.planes, (0.0, Z2))
        self.assertEqual(len(set(self.op._plane.tolist())), 2)

    def test_matvec_matches_the_dense_two_plane_product(self):
        a = self.dense @ self.x
        b = self.op.matvec(self.x)
        self.assertLess(np.abs(a - b).max() / np.abs(a).max(), 1e-12)

    def test_diagonal_matches_the_dense_two_plane_diagonal(self):
        d = self.op.diagonal()
        ref = np.diag(self.dense)
        self.assertLess(np.abs(d - ref).max() / np.abs(ref).max(), 1e-12)


if __name__ == "__main__":
    unittest.main()
