"""Guards for :mod:`mom2d.solve_check`."""

import unittest

import numpy as np

from mom2d.solve_check import SolveFailed, SolveReport, checked_solve


class WellPosedTest(unittest.TestCase):
    def test_diagonal_system_is_exact(self):
        z = np.diag([2.0, -1j, 1e-15 + 0j])
        b = np.array([4.0, 3.0, 1e-15], dtype=complex)
        x, rep = checked_solve(z, b)
        np.testing.assert_allclose(x, [2.0, 3.0j, 1.0])
        self.assertLess(rep.residual, 1e-14)
        self.assertAlmostEqual(rep.condition, 1.0, places=6)
        self.assertIsInstance(rep, SolveReport)

    def test_eighteen_order_scaling_is_harmless(self):
        # the real case: aperture block ~1e-15 next to a via block ~1e3
        z = np.diag([1e-15, 1.0, 1e3]) + np.array(
            [[0, 1e-15, 0], [1e-15, 0, 1e-3], [0, 1e-3, 0]])
        b = np.array([1e-13, 1.0, 2.0], dtype=complex)
        x, rep = checked_solve(z, b)
        np.testing.assert_allclose(z @ x, b, rtol=1e-10, atol=1e-24)
        self.assertLess(rep.residual, 1e-12)

    def test_similarity_scaling_leaves_the_answer_alone(self):
        rng = np.random.default_rng(7)
        n = 6
        a = rng.normal(size=(n, n)) + 1j * rng.normal(size=(n, n))
        z = a + n * np.eye(n)          # well conditioned
        b = rng.normal(size=n) + 1j * rng.normal(size=n)
        x0, _ = checked_solve(z, b)
        s = np.array([1e-6, 1.0, 1e4, 2.0, 0.5, 3.0])
        x1, _ = checked_solve(s[:, None] * z * s[None, :], s * b)
        np.testing.assert_allclose(x1, x0 / s, rtol=1e-8)


class RefusalTest(unittest.TestCase):
    def test_singular_system_is_refused(self):
        z = np.array([[1.0, 2.0], [2.0, 4.0]], dtype=complex)
        with self.assertRaises(SolveFailed) as ctx:
            checked_solve(z, np.array([1.0, 2.0], dtype=complex))
        self.assertIn("condition", str(ctx.exception))

    def test_zero_row_is_zero_diagonal_not_inf(self):
        z = np.array([[0.0, 0.0], [0.0, 1.0]], dtype=complex)
        with self.assertRaises(SolveFailed):
            checked_solve(z, np.array([1.0, 1.0], dtype=complex))

    def test_non_finite_matrix_names_the_cause(self):
        z = np.eye(3, dtype=complex)
        z[1, 1] = np.nan
        with self.assertRaises(SolveFailed) as ctx:
            checked_solve(z, np.ones(3, dtype=complex))
        self.assertIn("non-finite", str(ctx.exception))

    def test_non_finite_rhs_is_refused(self):
        with self.assertRaises(SolveFailed):
            checked_solve(np.eye(2, dtype=complex),
                          np.array([1.0, np.inf], dtype=complex))

    def test_bad_condition_is_refused_even_with_a_good_residual(self):
        # Hilbert-like: cond grows fast, residual stays tiny
        n = 12
        z = 1.0 / (np.arange(n)[:, None] + np.arange(n)[None, :] + 1.0)
        with self.assertRaises(SolveFailed) as ctx:
            checked_solve(z, np.ones(n), max_condition=1e8)
        self.assertIn("condition", str(ctx.exception))

    def test_zero_rhs_is_allowed_and_reports_zero_residual(self):
        x, rep = checked_solve(np.eye(2, dtype=complex), np.zeros(2, complex))
        np.testing.assert_allclose(x, [0.0, 0.0])
        self.assertEqual(rep.residual, 0.0)


class ShapeTest(unittest.TestCase):
    def test_non_square_is_rejected(self):
        with self.assertRaises(ValueError):
            checked_solve(np.zeros((2, 3)), np.zeros(2))

    def test_rhs_length_must_match(self):
        with self.assertRaises(ValueError):
            checked_solve(np.eye(2), np.zeros(3))


if __name__ == "__main__":
    unittest.main()
