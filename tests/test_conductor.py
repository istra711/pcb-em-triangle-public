"""The conductor helpers: the surface impedance and the local overlap."""

from __future__ import annotations

import pathlib
import sys
import unittest

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))

from mom2d.basis import RooftopSpace
from mom2d.conductor import MU0, SIGMA_CU, sheet_matrix, surface_impedance
from mom2d.geometry import BBox, CellSet, GridSpec


class TestSurfaceImpedance(unittest.TestCase):
    def test_copper_at_1ghz(self):
        z = surface_impedance(1e9)
        rs = np.sqrt(np.pi * 1e9 * MU0 / SIGMA_CU)
        self.assertAlmostEqual(z.real, rs, places=15)
        self.assertAlmostEqual(z.imag, rs, places=15)
        self.assertAlmostEqual(rs, 8.25e-3, places=5)

    def test_scales_as_sqrt_frequency(self):
        z1 = surface_impedance(1e9).real
        z4 = surface_impedance(4e9).real
        self.assertAlmostEqual(z4 / z1, 2.0, places=10)

    def test_rejects_bad_input(self):
        with self.assertRaises(ValueError):
            surface_impedance(0.0)
        with self.assertRaises(ValueError):
            surface_impedance(1e9, sigma=0.0)


class TestSheetMatrix(unittest.TestCase):
    def space(self, nx):
        cell = 0.125e-3
        grid = GridSpec(cell, BBox(0.0, 0.0, nx * cell, cell))
        cells = CellSet(grid=grid, occupancy={0: np.ones((1, nx), dtype=bool)})
        return RooftopSpace(cells), cell

    def test_one_rooftop_is_two_thirds_of_a_square(self):
        space, cell = self.space(2)
        z = sheet_matrix(space, complex(1.0, 0.0))
        self.assertEqual(space.n_unknowns, 1)
        self.assertAlmostEqual(z[0, 0].real, (2.0 / 3.0) * cell * cell, places=20)

    def test_two_rooftops_overlap_by_one_sixth(self):
        space, cell = self.space(3)
        z = sheet_matrix(space, complex(1.0, 0.0))
        self.assertEqual(space.n_unknowns, 2)
        self.assertAlmostEqual(z[0, 0].real, (2.0 / 3.0) * cell * cell, places=20)
        self.assertAlmostEqual(z[0, 1].real, (1.0 / 6.0) * cell * cell, places=20)
        self.assertAlmostEqual(z[1, 0].real, z[0, 1].real, places=20)

    def test_uniform_current_overlap(self):
        # x^T Z x with x = 1 is INT (sum phi)^2: four full cells plus the two
        # half-covered end cells (each 1/3), i.e. n_roof - 1/3 squares. This is
        # the reason the diagonal alone (2/3 per rooftop) is not enough.
        space, cell = self.space(6)
        z = sheet_matrix(space, complex(1.0, 0.0))
        x = np.ones(space.n_unknowns)
        energy = float((x @ z @ x).real)
        self.assertAlmostEqual(energy / (cell * cell),
                               space.n_unknowns - 1.0 / 3.0, places=15)

    def test_complex_and_symmetric(self):
        space, _ = self.space(4)
        zs = 1.0 + 2.0j
        z = sheet_matrix(space, zs)
        np.testing.assert_allclose(z, z.T)
        self.assertAlmostEqual((z[0, 0] / zs).imag, 0.0, places=15)


if __name__ == "__main__":
    unittest.main()
