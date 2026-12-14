"""Schur-complement algebra used by the local-patch prototype."""

from __future__ import annotations

import pathlib
import sys
import unittest

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))

from mom2d.schur import schur_complement, schur_solve  # noqa: E402


class SchurComplement(unittest.TestCase):
    def test_complement_matches_block_elimination(self):
        rng = np.random.default_rng(12)
        n = 9
        a = rng.normal(size=(n, n)) + 1j * rng.normal(size=(n, n))
        a = a + 4.0 * np.eye(n)
        keep = np.array([0, 2, 5, 8])
        result = schur_complement(a, keep)
        drop = result.drop
        a_kk = a[np.ix_(keep, keep)]
        a_kr = a[np.ix_(keep, drop)]
        a_rk = a[np.ix_(drop, keep)]
        a_rr = a[np.ix_(drop, drop)]
        expected = a_kk - a_kr @ np.linalg.solve(a_rr, a_rk)
        self.assertLess(float(np.abs(result.matrix - expected).max()), 1e-11)

    def test_schur_solve_matches_direct_solve(self):
        rng = np.random.default_rng(13)
        n = 11
        a = rng.normal(size=(n, n)) + 1j * rng.normal(size=(n, n))
        a = a + 5.0 * np.eye(n)
        b = rng.normal(size=n) + 1j * rng.normal(size=n)
        keep = np.array([1, 3, 4, 9])
        x = schur_solve(a, b, keep)
        direct = np.linalg.solve(a, b)
        self.assertLess(float(np.abs(x - direct).max()), 1e-10)

    def test_reduced_rhs(self):
        rng = np.random.default_rng(14)
        n = 7
        a = rng.normal(size=(n, n)) + 1j * rng.normal(size=(n, n))
        a = a + 5.0 * np.eye(n)
        b = rng.normal(size=(n, 2)) + 1j * rng.normal(size=(n, 2))
        keep = np.array([0, 4, 6])
        result = schur_complement(a, keep, b)
        x = np.linalg.solve(result.matrix, result.rhs)
        direct = np.linalg.solve(a, b)[keep]
        self.assertLess(float(np.abs(x - direct).max()), 1e-10)


if __name__ == "__main__":
    unittest.main()
