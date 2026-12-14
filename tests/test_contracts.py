"""Phase-0 contract tests: implemented pieces behave, deferred stubs fail loudly."""

from __future__ import annotations

import math
import pathlib
import sys
import unittest

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))

from mom2d.basis import RooftopSpace
from mom2d.geometry import BBox, CellSet, GridSpec
from mom2d.greens.free_space import FreeSpaceGreen
from mom2d.sparams import s_to_z, z_to_s
from mom2d.stackup import Layer, Stackup
from mom2d.units import EPS0, MU0


class TestSparams(unittest.TestCase):
    def test_matched_load_gives_zero_reflection(self):
        self.assertAlmostEqual(abs(z_to_s(np.array([[50.0 + 0j]]), 50.0)[0, 0]), 0.0, places=12)

    def test_short_gives_minus_one(self):
        self.assertAlmostEqual(z_to_s(np.array([[0.0 + 0j]]), 50.0)[0, 0].real, -1.0, places=12)

    def test_open_gives_plus_one(self):
        self.assertAlmostEqual(z_to_s(np.array([[1e12 + 0j]]), 50.0)[0, 0].real, 1.0, places=9)

    def test_round_trip(self):
        rng = np.random.default_rng(7)
        z = rng.normal(size=(4, 4)) + 1j * rng.normal(size=(4, 4))
        z = z + z.T + np.diag(np.full(4, 100.0))
        np.testing.assert_allclose(s_to_z(z_to_s(z, 50.0), 50.0), z, rtol=1e-11, atol=1e-9)

    def test_reciprocity_is_preserved(self):
        s = z_to_s(np.array([[60 + 5j, 20 - 3j], [20 - 3j, 45 + 1j]]), 50.0)
        self.assertAlmostEqual(s[0, 1], s[1, 0], places=12)

    def test_per_port_reference_impedance(self):
        s = z_to_s(np.diag([50.0 + 0j, 75.0 + 0j]), np.array([50.0, 75.0]))
        self.assertAlmostEqual(abs(s[0, 0]), 0.0, places=12)
        self.assertAlmostEqual(abs(s[1, 1]), 0.0, places=12)

    def test_bad_shapes_and_z0(self):
        with self.assertRaises(ValueError):
            z_to_s(np.zeros((2, 3)))
        with self.assertRaises(ValueError):
            z_to_s(np.eye(2), np.array([50.0, 50.0, 50.0]))
        with self.assertRaises(ValueError):
            z_to_s(np.eye(2), 0.0)


class TestStackup(unittest.TestCase):
    def setUp(self):
        self.stack = Stackup((
            Layer("soldermask", 25e-6, eps_r=3.5, tan_delta=0.02),
            Layer("fr4", 200e-6, eps_r=4.3, tan_delta=0.02),
            Layer("core", 800e-6, eps_r=4.3, tan_delta=0.02)))

    def test_interfaces(self):
        np.testing.assert_allclose(self.stack.interfaces_m,
                                   np.array([0.0, 25e-6, 225e-6, 1025e-6]))

    def test_layer_at_boundaries(self):
        self.assertEqual(self.stack.layer_at(0.0), 0)
        self.assertEqual(self.stack.layer_at(10e-6), 0)
        self.assertEqual(self.stack.layer_at(25e-6), 1)
        self.assertEqual(self.stack.layer_at(225e-6), 2)
        self.assertEqual(self.stack.layer_at(250e-6), 2)
        self.assertEqual(self.stack.layer_at(1025e-6), 2)
        self.assertEqual(self.stack.layer_at(25e-6), self.stack.layer_at(0.0 + 25e-6))

    def test_layer_at_rejects_outside(self):
        with self.assertRaises(ValueError):
            self.stack.layer_at(-1e-6)

    def test_loss_is_passive(self):
        eps = self.stack.layers[1].eps_complex(10e9)
        self.assertLess(eps.imag, 0.0)
        self.assertAlmostEqual(eps.real, EPS0 * 4.3, places=20)

    def test_lossless_layer_is_real(self):
        self.assertAlmostEqual(Layer("air", 1e-3, eps_r=1.0).eps_complex(1e9).imag, 0.0, places=25)

    def test_wavenumber_branch(self):
        for f in (1e6, 1e9, 40e9):
            k = self.stack.layers[2].wavenumber(f)
            self.assertLessEqual(k.imag, 0.0)
            self.assertGreater(k.real, 0.0)

    def test_invalid_layers_rejected(self):
        with self.assertRaises(ValueError):
            Layer("bad", 0.0)
        with self.assertRaises(ValueError):
            Layer("bad", 1e-3, eps_r=0.0)
        with self.assertRaises(ValueError):
            Layer("bad", 1e-3, tan_delta=-0.1)
        with self.assertRaises(ValueError):
            Stackup(())


class TestFreeSpaceGreen(unittest.TestCase):
    def test_static_limit_matches_analytic(self):
        gf = FreeSpaceGreen(eps_r=1.0)
        rho = np.array([1e-3, 1e-2, 1e-1])
        dz = 2e-3
        ga, gq = gf.spatial(rho, 0.0, -dz, 0.0)
        r = np.sqrt(rho ** 2 + dz ** 2)
        np.testing.assert_allclose(ga, MU0 / (4 * math.pi * r), rtol=1e-12)
        np.testing.assert_allclose(gq, 1.0 / (4 * math.pi * EPS0 * r), rtol=1e-12)

    def test_singularity_is_one_over_r(self):
        gf = FreeSpaceGreen()
        small = gf.spatial(np.array([1e-6]), 0.0, 0.0, 1e9)[0][0]
        large = gf.spatial(np.array([1e-4]), 0.0, 0.0, 1e9)[0][0]
        self.assertAlmostEqual(abs(large / small), 1e-2, delta=2e-4)

    def test_reciprocity(self):
        gf = FreeSpaceGreen(eps_r=4.3, tan_delta=0.02)
        self.assertLess(gf.check_reciprocity(10e9), 1e-10)

    def test_homogeneous_wavenumber(self):
        k = FreeSpaceGreen(eps_r=4.3). _k(10e9)
        expected = 2 * math.pi * 10e9 * math.sqrt(MU0 * EPS0 * 4.3)
        self.assertAlmostEqual(k.real, expected, delta=expected * 1e-9)

    def test_spectral_is_now_implemented(self):
        s = FreeSpaceGreen().spectral(100.0 + 0.0j, 0.0, 1e-3, 1e9)
        self.assertAlmostEqual(s.GAxx, s.GAzz, places=20)
        self.assertEqual(s.GAzx, 0.0 + 0.0j)
        self.assertNotEqual(s.Gq, 0.0 + 0.0j)


class TestBasis(unittest.TestCase):
    def test_rooftop_enumeration(self):
        grid = GridSpec(cell_m=1e-3, bbox=BBox(0, 0, 2e-3, 1e-3))
        space = RooftopSpace(CellSet(grid=grid, occupancy={0: np.ones((1, 2), dtype=bool)}))
        self.assertEqual(space.n_unknowns, 1)
        self.assertEqual(space.unknowns[0].axis, 0)
        self.assertEqual(space.index_of(space.unknowns[0]), 0)

    def test_divergence_samples(self):
        grid = GridSpec(cell_m=1e-3, bbox=BBox(0, 0, 2e-3, 1e-3))
        space = RooftopSpace(CellSet(grid=grid, occupancy={0: np.ones((1, 2), dtype=bool)}))
        div = space.divergence(0)
        self.assertEqual(len(div), 2)
        self.assertAlmostEqual(abs(div[0][1]), 1e3)
        self.assertAlmostEqual(div[0][1], -div[1][1])


class TestDeferredStubs(unittest.TestCase):
    def test_complex_images_are_deferred(self):
        from mom2d.greens.complex_image import ComplexImageGreen

        stack = Stackup((Layer("fr4", 200e-6, eps_r=4.3, tan_delta=0.02),))
        with self.assertRaises(NotImplementedError) as ctx:
            ComplexImageGreen(stack).fit(1e9)
        self.assertIn("phase 3", str(ctx.exception))

    def test_grid_spec_geometry(self):
        grid = GridSpec(cell_m=2.5e-4, bbox=BBox(0, 0, 1e-2, 4e-3))
        self.assertEqual(grid.nx, 40)
        self.assertEqual(grid.ny, 16)
        self.assertEqual(grid.n_cells, 640)


if __name__ == "__main__":
    unittest.main(verbosity=2)
