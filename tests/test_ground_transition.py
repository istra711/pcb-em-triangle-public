"""The antipad rasterisation: which ground cells are removed.

The hole is the object the transition gate is about, so its geometry is worth a
cheap regression that does not need an assembly (one assembly is ~340 s).

`ground_mask` removes a cell when its **centre** lies inside the radius, which is
the same convention `geometry.CellSet` uses for metal occupancy -- so the hole
and the strips are rasterised consistently instead of by two different rules.
"""

from __future__ import annotations

import pathlib
import sys
import unittest

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))

from mom2d.geometry import BBox, GridSpec  # noqa: E402
from mom2d.ground_transition import (ground_mask,  # noqa: E402
                                     transition_ground_plane)


class GroundMask(unittest.TestCase):
    def setUp(self):
        self.cell = 0.25e-3
        self.grid = GridSpec(
            self.cell, BBox(0.0, -3 * self.cell, 10 * self.cell, 5 * self.cell))
        # a via on the boundary between four cells
        self.centre = (5 * self.cell, 1 * self.cell)

    def _brute(self, r):
        out = np.ones((self.grid.ny, self.grid.nx), dtype=bool)
        for iy in range(self.grid.ny):
            for ix in range(self.grid.nx):
                x, y = self.grid.cell_centre(ix, iy)
                if np.hypot(x - self.centre[0], y - self.centre[1]) < r:
                    out[iy, ix] = False
        return out

    def test_matches_the_centre_in_circle_rule(self):
        for r in (0.1e-3, 0.30e-3, 0.625e-3, 1.2e-3):
            got = ground_mask(self.grid, self.centre, r)
            self.assertTrue(np.array_equal(got, self._brute(r)), f"r={r}")

    def test_hole_is_empty_and_the_rest_is_full(self):
        r = 0.625e-3
        mask = ground_mask(self.grid, self.centre, r)
        self.assertLess(mask.sum(), mask.size)
        for iy in range(self.grid.ny):
            for ix in range(self.grid.nx):
                x, y = self.grid.cell_centre(ix, iy)
                inside = np.hypot(x - self.centre[0], y - self.centre[1]) < r
                self.assertEqual(bool(mask[iy, ix]), not inside)

    def test_a_tiny_radius_removes_nothing(self):
        """r below the nearest cell centre: no cell is inside, so no short."""
        mask = ground_mask(self.grid, self.centre, 1e-6)
        self.assertTrue(mask.all())

    def test_monotone_in_radius(self):
        counts = [ground_mask(self.grid, self.centre, r).sum()
                  for r in (0.3e-3, 0.625e-3, 1.0e-3)]
        self.assertEqual(counts, sorted(counts, reverse=True))


class GroundTransitionLocalPort(unittest.TestCase):
    def test_local_msl_port_is_passive(self):
        """The differential microstrip pad port assembles and is passive."""
        r = transition_ground_plane(
            1e9, cell=0.25e-3, ncell_msl=4, ncell_sl=4, ny=2, margin=3,
            nseg=2, horizontal="fft", local_msl_port=True)
        self.assertTrue(np.isfinite(r.s).all())
        self.assertLess(abs(r.s11) ** 2 + abs(r.s21) ** 2, 1.01)

    def test_local_sl_port_is_passive(self):
        """The stripline pad via (upwards to the middle plane) is valid."""
        r = transition_ground_plane(
            1e9, cell=0.25e-3, ncell_msl=4, ncell_sl=4, ny=2, margin=3,
            nseg=2, horizontal="fft", local_sl_port=True)
        self.assertTrue(np.isfinite(r.s).all())
        self.assertLess(abs(r.s11) ** 2 + abs(r.s21) ** 2, 1.01)


class GroundTransitionFFT(unittest.TestCase):
    def test_fft_matches_dense(self):
        """The matrix-free middle-ground solve is the same 2x2 port S."""
        kw = dict(cell=0.25e-3, ncell_msl=3, ncell_sl=3, ny=1, margin=2,
                  nseg=2, z0_ref=50.0)
        dense = transition_ground_plane(1e9, horizontal="dense", **kw)
        fast = transition_ground_plane(1e9, horizontal="fft", **kw)
        self.assertLess(abs(dense.s - fast.s).max(), 1e-8)


if __name__ == "__main__":
    unittest.main()
