"""The aperture record: the port arithmetic, without an assembly."""

from __future__ import annotations

import pathlib
import sys
import unittest

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))

from mom2d.aperture import Aperture
from mom2d.basis import RooftopSpace
from mom2d.geometry import BBox, CellSet, GridSpec

CELL = 1e-3


def tiny(nx=3):
    grid = GridSpec(CELL, BBox(0.0, 0.0, nx * CELL, CELL))
    cells = CellSet(grid=grid, occupancy={0: np.ones((1, nx), dtype=bool)})
    return RooftopSpace(cells)


class TestAperture(unittest.TestCase):
    def make(self, z=None):
        space = tiny()
        if z is None:
            z = np.eye(space.n_unknowns, dtype=complex)
        return Aperture(space=space, z=z, feed_index=0, cell_m=CELL)

    def test_delta_is_half_a_cell_on_the_feed_edge(self):
        # the rooftop peaks on the edge, so its area over the adjacent cell is
        # cell/2; this is what makes the slot reproduce Babinet exactly
        a = self.make()
        c = a.delta()
        self.assertEqual(np.count_nonzero(c), 1)
        self.assertAlmostEqual(abs(c[0]), 0.5 * CELL)

    def test_impedance_is_the_voltage_for_unit_current(self):
        space = tiny()
        z = np.array([[2.0 + 1j, 0.5], [0.5, 3.0 - 1j]], dtype=complex)
        a = Aperture(space=space, z=z, feed_index=0, cell_m=CELL)
        c = a.delta()
        want = c @ np.linalg.solve(z, c)
        self.assertAlmostEqual(abs(a.impedance() - want), 0.0, places=15)

    def test_two_identical_sides_halve_the_impedance(self):
        space = tiny()
        z = np.array([[2.0, 0.5], [0.5, 3.0]], dtype=complex)
        one = Aperture(space=space, z=z, feed_index=0, cell_m=CELL).impedance()
        two = Aperture(space=space, z=2 * z, feed_index=0, cell_m=CELL).impedance()
        self.assertAlmostEqual(abs(two - 0.5 * one), 0.0, places=15)

    def test_n_unknowns(self):
        self.assertEqual(self.make().n_unknowns, 2)


if __name__ == "__main__":
    unittest.main()
