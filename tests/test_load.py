"""The load helpers: the minimum finder and the rank-1 term."""

from __future__ import annotations

import pathlib
import sys
import unittest

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))

from mom2d.load import (component_impedance, parabolic_minimum,
                        shunt_load_term)


class TestParabolicMinimum(unittest.TestCase):
    def test_recovers_a_known_vertex(self):
        x = np.array([80.0, 95.0, 100.0, 105.0, 110.0, 120.0])
        y = (x - 106.5) ** 2 + 3.0
        self.assertAlmostEqual(parabolic_minimum(x, y), 106.5, places=6)

    def test_non_uniform_grid(self):
        x = np.array([0.0, 1.0, 4.0, 9.0])
        y = (x - 2.5) ** 2
        # the minimum sits between 1 and 4; the three points are 1, 4, 9
        self.assertAlmostEqual(parabolic_minimum(x, y), 2.5, places=6)

    def test_boundary_returns_sample(self):
        x = np.array([0.0, 1.0, 2.0])
        y = np.array([1.0, 2.0, 3.0])
        self.assertEqual(parabolic_minimum(x, y), 0.0)

    def test_plateau_returns_sample(self):
        x = np.array([0.0, 1.0, 2.0])
        y = np.array([2.0, 1.0, 2.0])
        self.assertEqual(parabolic_minimum(x, y), 1.0)

    def test_shape_mismatch_raises(self):
        with self.assertRaises(ValueError):
            parabolic_minimum([0.0, 1.0], [1.0])


class TestShuntLoadTerm(unittest.TestCase):
    def test_diagonal_only(self):
        term = shunt_load_term(53.6, 2, 4)
        self.assertAlmostEqual(term[2, 2], 53.6)
        self.assertEqual(np.count_nonzero(term), 1)

    def test_symmetric(self):
        term = shunt_load_term(10.0, 0, 3)
        np.testing.assert_allclose(term, term.T)


class TestComponentImpedance(unittest.TestCase):
    def test_rlc_series_formula(self):
        f = 1e9
        w = 2 * np.pi * f
        z = component_impedance(50.0, 1e-9, 1e-12, f)
        self.assertAlmostEqual(z.real, 50.0)
        self.assertAlmostEqual(z.imag, w * 1e-9 - 1.0 / (w * 1e-12))

    def test_pure_inductor(self):
        z = component_impedance(0.0, 2e-9, 0.0, 0.5e9)
        self.assertEqual(z.real, 0.0)
        self.assertGreater(z.imag, 0.0)

    def test_pure_capacitor(self):
        z = component_impedance(0.0, 0.0, 1e-12, 0.5e9)
        self.assertEqual(z.real, 0.0)
        self.assertLess(z.imag, 0.0)

    def test_invalid_zero_or_negative(self):
        with self.assertRaises(ValueError):
            component_impedance(0.0, 0.0, 0.0, 1e9)
        with self.assertRaises(ValueError):
            component_impedance(0.0, 0.0, 1e-12, 0.0)
        with self.assertRaises(ValueError):
            component_impedance(-1.0, 0.0, 0.0, 1e9)


if __name__ == "__main__":
    unittest.main()
