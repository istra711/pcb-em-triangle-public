"""The magnetic Green's function: the dual stack scaled by eps0/mu0 (ADR 0008, 2'a).

Two properties, one exact and one that must not be trivially exact:

* free space is self-dual, so `Z_M = Z_E/eta0^2` to round-off;
* a dielectric half-space is not, and its reflection is the original's negated.
"""

from __future__ import annotations

import pathlib
import sys
import unittest

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))

from mom2d.assembly import assemble_dense
from mom2d.basis import RooftopSpace
from mom2d.geometry import BBox, CellSet, GridSpec
from mom2d.greens.layered import LayeredGreen
from mom2d.greens.magnetic import MagneticGreen
from mom2d.stackup import Layer, Stackup
from mom2d.units import EPS0, MU0

ETA0 = np.sqrt(MU0 / EPS0)


def stack(eps_r: float, bottom: str = "open", h: float = 0.8e-3):
    return LayeredGreen(Stackup((Layer("d", h, eps_r=eps_r),)), top="open",
                        bottom=bottom)


def space(nx=4, ny=1, cell=0.5e-3):
    grid = GridSpec(cell, BBox(0.0, 0.0, nx * cell, ny * cell))
    cells = CellSet(grid=grid, occupancy={0: np.ones((ny, nx), dtype=bool)})
    return RooftopSpace(cells)


class TestMagneticGreen(unittest.TestCase):
    def test_free_space_is_the_scaled_identity(self):
        g = stack(1.0)
        sp = space()
        z_e = assemble_dense(sp, g, 1e9, {0: 0.0}).z
        z_m = assemble_dense(sp, MagneticGreen(g), 1e9, {0: 0.0}).z
        self.assertAlmostEqual(
            float(np.linalg.norm(z_m - z_e / ETA0 ** 2) / np.linalg.norm(z_e)),
            0.0, places=12)

    def test_dual_reflection_is_negated(self):
        g = stack(4.4)
        _, r_o = g.plane_reflections("tm", np.array([0.0]), 1e9, 0.0)
        _, r_d = g.dual().plane_reflections("tm", np.array([0.0]), 1e9, 0.0)
        self.assertAlmostEqual(r_o[0].real, -r_d[0].real, places=9)
        self.assertGreater(abs(r_o[0] - r_d[0]), 0.5)

    def test_a_dielectric_matrix_differs_from_the_scaled_electric(self):
        g = stack(4.4)
        sp = space()
        z_e = assemble_dense(sp, g, 1e9, {0: 0.0}).z
        z_m = assemble_dense(sp, MagneticGreen(g), 1e9, {0: 0.0}).z
        dev = np.linalg.norm(z_m - z_e / ETA0 ** 2) / np.linalg.norm(z_e)
        self.assertGreater(float(dev), 1e-8)

    def test_scale_is_one_over_eta0_squared(self):
        m = MagneticGreen(stack(1.0))
        self.assertAlmostEqual(m.scale, 1.0 / ETA0 ** 2, places=20)

    def test_vertical_is_refused(self):
        m = MagneticGreen(stack(1.0))
        with self.assertRaises(NotImplementedError):
            m.prepare_vertical(1e9, n_z=9, radius_m=1e-4)

    def test_needs_a_layered_green(self):
        with self.assertRaises(TypeError):
            MagneticGreen(object())


if __name__ == "__main__":
    unittest.main()
