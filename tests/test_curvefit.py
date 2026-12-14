"""Complex S-parameter curve fit used by the GUI Results tab."""

from __future__ import annotations

import pathlib
import sys
import unittest

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))

from mom2d.gui.curvefit import fit_s_parameters  # noqa: E402


def _circle_data(n=9):
    freqs = np.linspace(1e9, 2e9, n)
    x = np.linspace(-1.0, 1.0, n)
    s = np.empty((n, 2, 2), dtype=complex)
    # Smooth, clearly non-real loci; S21 uses a different arc.
    s[:, 0, 0] = np.exp(1j * (np.pi * 0.8 * x + 0.2))
    s[:, 1, 1] = np.exp(-1j * (np.pi * 0.6 * x + 0.4))
    s[:, 1, 0] = 0.45 * np.exp(1j * (np.pi * 0.3 * x - 0.7))
    s[:, 0, 1] = s[:, 1, 0]
    return freqs, s


class CurveFit(unittest.TestCase):
    def test_fit_returns_a_dense_complex_grid(self):
        freqs, s = _circle_data()
        fit = fit_s_parameters(freqs, s, points=101)
        self.assertEqual(fit.s.shape, (101, 2, 2))
        self.assertEqual(fit.freqs_hz.size, 101)
        self.assertAlmostEqual(fit.freqs_hz[0], freqs[0])
        self.assertAlmostEqual(fit.freqs_hz[-1], freqs[-1])
        self.assertEqual(fit.method, "pchip")
        self.assertLess(fit.rms, 1e-9)
        self.assertLess(fit.max_error, 1e-9)
        # The exact spline reproduces the endpoints.
        np.testing.assert_allclose(fit.s[0], s[0], atol=1e-9)
        np.testing.assert_allclose(fit.s[-1], s[-1], atol=1e-9)

    def test_smoothing_allows_a_residual(self):
        freqs, s = _circle_data()
        fit = fit_s_parameters(freqs, s, points=101, smoothing=0.05,
                               method="smooth")
        self.assertGreater(fit.rms, 0.0)
        self.assertGreater(fit.max_error, 0.0)
        self.assertLess(fit.max_error, 0.2)

    def test_vector_fit_recovers_a_rational_model(self):
        freqs = np.linspace(1e9, 2e9, 21)
        x = np.linspace(-1.0, 1.0, 21)
        s = 1j * x
        y = (0.1 + 0.5 / (s - (-0.2 + 0.4j))
             + 0.3 / (s - (-0.5 - 0.1j)))
        values = np.empty((21, 2, 2), dtype=complex)
        values[:, 0, 0] = y
        values[:, 1, 1] = 0.5 * y
        values[:, 1, 0] = 0.2 * y
        values[:, 0, 1] = 0.2 * y
        fit = fit_s_parameters(freqs, values, points=101, method="vector",
                               poles=2)
        self.assertEqual(fit.method, "vector")
        self.assertEqual(fit.poles, 2)
        self.assertLess(fit.rms, 1e-9)
        self.assertLess(fit.max_error, 1e-9)

    def test_arc_fit_wraps_a_single_smith_circle(self):
        angles = np.linspace(-0.3, -5.6, 9)   # more than a half turn
        center = 0.1 + 0.2j
        radius = 0.5
        freqs = np.linspace(1e9, 2e9, 9)
        points = center + radius * np.exp(1j * angles)
        values = np.empty((9, 2, 2), dtype=complex)
        values[:, 0, 0] = points
        values[:, 1, 1] = 0.5 * points
        values[:, 1, 0] = 0.2 * points
        values[:, 0, 1] = 0.2 * points
        fit = fit_s_parameters(freqs, values, points=101, method="arc")
        self.assertEqual(fit.method, "arc")
        self.assertLess(fit.rms, 1e-9)
        self.assertLess(fit.max_error, 1e-9)
        radial = np.abs(fit.s[:, 0, 0] - center)
        self.assertLess(np.max(np.abs(radial - radius)), 1e-6)

    def test_arc_excludes_the_third_point(self):
        # Three points on the unit circle.  The third point lies on the
        # short 0..60 degree arc, so the ordered 0..60 segment must take the
        # complementary arc through 180 degrees.
        angles = np.array([0.0, 1.0471975512, 0.5235987756])
        freqs = np.array([1e9, 2e9, 3e9])
        points = np.exp(1j * angles)
        values = np.empty((3, 2, 2), dtype=complex)
        values[:, 0, 0] = points
        values[:, 1, 1] = points
        values[:, 1, 0] = 0.2 * points
        values[:, 0, 1] = 0.2 * points
        fit = fit_s_parameters(freqs, values, points=101, method="arc")
        middle = fit.s[25, 0, 0]
        self.assertGreater(abs(np.angle(middle)), 2.0)
        self.assertLess(abs(np.angle(middle)), 4.5)

    def test_arc_fit_handles_a_short_span(self):
        freqs = np.linspace(1e9, 2e9, 5)
        points = np.array([0.0, 0.1 + 0.02j, 0.18 + 0.08j,
                           0.22 + 0.18j, 0.2 + 0.3j])
        values = np.empty((5, 2, 2), dtype=complex)
        values[:, 0, 0] = points
        values[:, 1, 1] = points
        values[:, 1, 0] = 0.2 * points
        values[:, 0, 1] = 0.2 * points
        fit = fit_s_parameters(freqs, values, points=51, method="arc")
        self.assertEqual(fit.method, "arc")
        self.assertLess(fit.rms, 1e-3)
        self.assertLess(fit.max_error, 2e-3)

    def test_vector_auto_order_and_pole_parameter(self):
        freqs, s = _circle_data()
        fit = fit_s_parameters(freqs, s, points=51, method="vector")
        self.assertEqual(fit.method, "vector")
        self.assertGreaterEqual(fit.poles, 2)
        explicit = fit_s_parameters(freqs, s, points=51, method="vector",
                                    poles="3")
        self.assertEqual(explicit.poles, 3)

    def test_extrapolation_extends_both_sides(self):
        freqs, s = _circle_data()
        fit = fit_s_parameters(freqs, s, points=101, extend=0.1)
        self.assertLess(fit.freqs_hz[0], freqs[0])
        self.assertGreater(fit.freqs_hz[-1], freqs[-1])
        self.assertAlmostEqual(fit.freqs_hz[0],
                               freqs[0] - 0.1 * (freqs[-1] - freqs[0]))
        self.assertEqual(fit.s.shape, (101, 2, 2))

    def test_single_point_is_constant(self):
        freqs = np.array([1e9])
        s = np.array([[[0.1 + 0.2j, 0.3 - 0.1j],
                       [0.3 - 0.1j, -0.2 + 0.4j]]])
        fit = fit_s_parameters(freqs, s, points=11)
        self.assertEqual(fit.s.shape, (11, 2, 2))
        np.testing.assert_allclose(fit.s,
                                   np.broadcast_to(s[0], fit.s.shape))

    def test_bad_arguments_are_refused(self):
        freqs, s = _circle_data()
        with self.assertRaises(ValueError):
            fit_s_parameters(freqs, s, points=1)
        with self.assertRaises(ValueError):
            fit_s_parameters(freqs, s, smoothing=-0.1)
        with self.assertRaises(ValueError):
            fit_s_parameters(freqs, s, extend=0.6)
        with self.assertRaises(ValueError):
            fit_s_parameters(freqs, s[:3], points=10)
        bad = s.copy()
        bad[0, 0, 0] = np.nan
        with self.assertRaises(ValueError):
            fit_s_parameters(freqs, bad, points=10)
        with self.assertRaises(ValueError):
            fit_s_parameters(freqs, s, method="unknown")
        with self.assertRaises(ValueError):
            fit_s_parameters(freqs, s, method="vector", poles="many")


if __name__ == "__main__":
    unittest.main()
