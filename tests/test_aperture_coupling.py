"""The H of a vertical element against the closed-form free-space field.

A sign or a 1/mu error in `h_phi` would silently scale the whole transition
coupling, so it is checked against the analytic field of a short vertical
current in a homogeneous medium:

    A_z(rho) = INT GAzz(rho, 0, z') shape(z') dz'
    H_phi    = -(1/mu0) dA_z/drho
             = INT e^{-jkR} (jk/R + 1/R^2) rho / (4 pi R) shape(z') dz'
    R = hypot(rho, z')
"""

from __future__ import annotations

import pathlib
import sys
import unittest

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))

from mom2d.aperture_coupling import h_phi
from mom2d.greens.layered import LayeredGreen
from mom2d.stackup import Layer, Stackup
from mom2d.vertical import ZSegment

C0 = 299792458.0
F = 5e9
H = 1.0e-3
A = 1e-4


class TestVerticalH(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.green = LayeredGreen(
            Stackup((Layer("air", 5e-3, eps_r=1.0),)), top="open", bottom="open",
            top_eps_r=1.0, bottom_eps_r=1.0)
        cls.green.prepare_vertical(F, n_z=41, radius_m=A)
        cls.element = ZSegment(0.0, H, H, radius_m=A)

    def analytic(self, rho):
        k = 2 * np.pi * F / C0
        z, w = np.polynomial.legendre.leggauss(200)
        z = 0.5 * H * (z + 1.0)
        w = 0.5 * H * w
        shape = z / H
        R = np.hypot(rho, z)
        integ = np.exp(-1j * k * R) * (1j * k / R + 1.0 / R**2) * rho / (4 * np.pi * R)
        return np.sum(w * integ * shape)

    def test_matches_the_closed_form(self):
        for rho in (2e-3, 5e-3, 1e-2):
            got = h_phi(rho, self.element, self.green, F)[0]
            want = self.analytic(rho)
            rel = abs(got - want) / abs(want)
            self.assertLess(rel, 0.02, msg=f"rho={rho}: {got} vs {want}")

    def test_coupling_block_off_centre(self):
        from mom2d.aperture_coupling import coupling_block
        from mom2d.basis import RooftopSpace
        from mom2d.geometry import BBox, CellSet, GridSpec

        cell, nx = 0.5e-3, 6
        grid = GridSpec(cell, BBox(0.0, 0.0, nx * cell, cell))
        cells = CellSet(grid=grid, occupancy={0: np.ones((1, nx), dtype=bool)})
        space = RooftopSpace(cells)
        x_v = 3 * cell
        el = ZSegment(0.0, 0.5e-3, 0.5e-3, x_m=x_v, y_m=0.125e-3, radius_m=A)
        c = coupling_block(space, (x_v, 0.125e-3), [el], self.var_green(), F, order=3)
        self.assertTrue(np.all(np.isfinite(c)))
        self.assertGreater(abs(c[2, 0]), 1e-7)

    def test_coupling_vanishes_on_the_centre_line(self):
        # a centred via sits on the aperture's symmetry axis; the x-directed
        # basis gives an odd -dy/r, so the integral cancels. This is physics,
        # and it is why the antipad cannot be fed through an x-only basis.
        from mom2d.aperture_coupling import coupling_block
        from mom2d.basis import RooftopSpace
        from mom2d.geometry import BBox, CellSet, GridSpec

        cell, nx = 0.5e-3, 6
        grid = GridSpec(cell, BBox(0.0, 0.0, nx * cell, cell))
        cells = CellSet(grid=grid, occupancy={0: np.ones((1, nx), dtype=bool)})
        space = RooftopSpace(cells)
        x_v = 3 * cell
        el = ZSegment(0.0, 0.5e-3, 0.5e-3, x_m=x_v, y_m=0.5 * cell, radius_m=A)
        c = coupling_block(space, (x_v, 0.5 * cell), [el], self.var_green(), F, order=3)
        self.assertLess(abs(c[2, 0]), 1e-18)

    def var_green(self):
        return self.green

    def test_reciprocity_reverse_reaction(self):
        """The reverse reaction must equal ``-C`` (Lorentz, mixed sources).

        Measured convergence in the quadrature order, near rooftop:
        -0.684 (3), -0.877 (5), -0.997 (7). So the check is done at order 7.
        """
        from mom2d.aperture_coupling import coupling_block, reverse_reaction
        from mom2d.basis import RooftopSpace
        from mom2d.geometry import BBox, CellSet, GridSpec
        from mom2d.greens.magnetic import MagneticGreen

        cell, nx = 0.5e-3, 6
        grid = GridSpec(cell, BBox(0.0, 0.0, nx * cell, cell))
        cells = CellSet(grid=grid, occupancy={0: np.ones((1, nx), dtype=bool)})
        space = RooftopSpace(cells)
        x_v, y_v = 3 * cell, 0.125e-3
        el = ZSegment(0.0, 0.5e-3, 0.5e-3, x_m=x_v, y_m=y_v, radius_m=A)
        c = coupling_block(space, (x_v, y_v), [el], self.green, F, order=7)
        rev = reverse_reaction(space, 2, el, MagneticGreen(self.green), F,
                               order=7, dr=1e-7)
        self.assertLess(abs(rev / c[2, 0] + 1.0), 0.01)


class TestCoupledSystem(unittest.TestCase):
    """The block plumbing, on synthetic matrices (the physics gate is separate)."""

    def make(self, n_m=3, n_v=2):
        rng = np.random.default_rng(7)
        a = rng.normal(size=(n_m, n_m)) + 1j * rng.normal(size=(n_m, n_m))
        z_m = a + a.T + 5.0 * np.eye(n_m)          # symmetric, radiating
        b = rng.normal(size=(n_v, n_v)) + 1j * rng.normal(size=(n_v, n_v))
        z_v = b + b.T + 5.0 * np.eye(n_v)
        c = rng.normal(size=(n_m, n_v)) + 1j * rng.normal(size=(n_m, n_v))
        return z_m, c, z_v

    def test_matrix_is_symmetric(self):
        from mom2d.aperture_coupling import coupled_matrix
        z_m, c, z_v = self.make()
        z = coupled_matrix(z_m, c, z_v)
        np.testing.assert_allclose(z, z.T)

    def test_solve_satisfies_both_rows(self):
        from mom2d.aperture_coupling import coupled_matrix, coupled_solve
        z_m, c, z_v = self.make()
        b_v = np.array([1.0, 0.0], dtype=complex)
        m, j = coupled_solve(z_m, c, z_v, b_v)
        z = coupled_matrix(z_m, c, z_v)
        x = np.concatenate([m, j])
        rhs = np.concatenate([np.zeros(3, dtype=complex), b_v])
        np.testing.assert_allclose(z @ x, rhs, atol=1e-12)

    def test_shape_mismatch_raises(self):
        from mom2d.aperture_coupling import coupled_matrix
        z_m, c, z_v = self.make()
        with self.assertRaises(ValueError):
            coupled_matrix(z_m, c[:, :1], z_v)

    def test_equilibration_preserves_the_solution(self):
        from mom2d.aperture_coupling import coupled_matrix, equilibrate
        z_m, c, z_v = self.make()
        z = coupled_matrix(z_m, c, z_v)
        b = np.arange(z.shape[0], dtype=complex) + 1.0
        x = np.linalg.solve(z, b)
        z_eq, b_eq, d = equilibrate(z, b)
        x_eq = d * np.linalg.solve(z_eq, b_eq)
        np.testing.assert_allclose(x_eq, x, rtol=1e-9, atol=1e-12)

    def test_equilibration_improves_a_badly_scaled_matrix(self):
        from mom2d.aperture_coupling import equilibrate
        # the aperture/via scale gap that made cond ~ 2e15 at the antipad
        z = np.array([[1e-15, 1e-9], [1e-9, 1e3]], dtype=complex)
        z_eq, _, _ = equilibrate(z, np.zeros(2, dtype=complex))
        self.assertLess(np.linalg.cond(z_eq), np.linalg.cond(z) * 1e-6)


if __name__ == "__main__":
    unittest.main()
