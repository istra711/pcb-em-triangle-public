"""Block-Toeplitz direct solve: synthetic matrix, layout and bordered solve."""

import os
import unittest
from unittest import mock

import numpy as np

from mom2d.basis import Rooftop
from mom2d.bttb import (BTTBBlocks, BTTBLayout, block_matvec, block_solve,
                        enabled, layout, solve, solve_blocks)


def _blocks(N, d, rng):
    blocks = []
    for k in range(N):
        T = rng.standard_normal((d, d)) + 1j * rng.standard_normal((d, d))
        if k == 0:
            T = T + T.T + 5.0 * np.eye(d)
        blocks.append(T)
    return blocks


def _matrix(blocks, N, d):
    out = np.zeros((N * d, N * d), dtype=complex)
    for i in range(N):
        for j in range(N):
            k = i - j
            out[i*d:(i+1)*d, j*d:(j+1)*d] = (
                blocks[k] if k >= 0 else blocks[-k].T)
    return out


class BlockSolveTest(unittest.TestCase):
    def test_matches_dense_on_a_symmetric_block_toeplitz(self):
        rng = np.random.default_rng(0)
        N, d = 5, 3
        blocks = _blocks(N, d, rng)
        T = _matrix(blocks, N, d)
        L = np.concatenate(blocks, axis=0)
        Y = (rng.standard_normal((N * d, 2))
             + 1j * rng.standard_normal((N * d, 2)))
        X = block_solve(L, Y)
        self.assertLess(np.linalg.norm(T @ X - Y) / np.linalg.norm(Y), 1e-11)
        self.assertLess(np.max(np.abs(X - np.linalg.solve(T, Y))), 1e-9)

    def test_matvec_matches_dense(self):
        rng = np.random.default_rng(2)
        N, d = 6, 3
        blocks = _blocks(N, d, rng)
        T = _matrix(blocks, N, d)
        L = np.concatenate(blocks, axis=0)
        x = (rng.standard_normal(N * d)
             + 1j * rng.standard_normal(N * d))
        self.assertLess(np.max(np.abs(block_matvec(L, x) - T @ x)), 1e-10)
        X = (rng.standard_normal((N * d, 2))
             + 1j * rng.standard_normal((N * d, 2)))
        self.assertLess(np.max(np.abs(block_matvec(L, X) - T @ X)), 1e-10)


class EnabledTest(unittest.TestCase):
    def test_threshold_and_overrides(self):
        env = {k: v for k, v in os.environ.items() if k != "MOM2D_BTTB"}
        with mock.patch.dict(os.environ, env, clear=True):
            self.assertTrue(enabled(3000))
            self.assertFalse(enabled(2999))
        with mock.patch.dict(os.environ, {"MOM2D_BTTB": "1"}):
            self.assertTrue(enabled(100))
        with mock.patch.dict(os.environ, {"MOM2D_BTTB": "0"}):
            self.assertFalse(enabled(20000))


class LayoutTest(unittest.TestCase):
    def _space(self):
        unks = []
        for ix in range(7):
            rows = 2 if ix < 6 else 1
            for iy in range(rows):
                unks.append(Rooftop(0, ix, iy, 0))
            for iy in range(rows):
                unks.append(Rooftop(0, ix, iy, 1))
        n_f = len(unks)
        unks.append(Rooftop(0, 5, 0, 0, terminal=1))
        unks.append(Rooftop(0, 5, 0, 0, terminal=-1))
        return unks, n_f

    def test_uniform_columns_become_the_toeplitz_part(self):
        unks, n_f = self._space()
        lay = layout(unks, n_f, len(unks))
        self.assertIsNotNone(lay)
        self.assertEqual(lay.d, 4)
        self.assertEqual(lay.N, 6)
        self.assertEqual(lay.n_interior, 24)
        self.assertEqual(lay.border.size, 4)  # partial column + 2 terminals
        self.assertTrue(lay.only_border(np.array([0.0] * 24 + [1.0] * 4)))
        self.assertFalse(lay.only_border(np.array([1.0] * 28)))

    def test_a_short_column_is_border_not_a_block(self):
        unks, n_f = self._space()
        lay = layout(unks, n_f, len(unks))
        self.assertEqual(sorted(lay.border.tolist()), [24, 25, 26, 27])

    def test_irregular_pattern_is_refused(self):
        unks, n_f = self._space()
        # move one interior unknown to a different iy -> no uniform pattern
        unks[1] = Rooftop(0, 0, 9, 0)
        self.assertIsNone(layout(unks, n_f, len(unks)))


class BorderedSolveTest(unittest.TestCase):
    def test_bordered_system_matches_dense(self):
        rng = np.random.default_rng(1)
        N, d, nb = 4, 2, 3
        blocks = _blocks(N, d, rng)
        T = _matrix(blocks, N, d)
        L = np.concatenate(blocks, axis=0)
        n_int = N * d
        C = (rng.standard_normal((n_int, nb))
             + 1j * rng.standard_normal((n_int, nb)))
        D = (rng.standard_normal((nb, nb))
             + 1j * rng.standard_normal((nb, nb)) + 5.0 * np.eye(nb))
        z = np.block([[T, C], [C.T, D]])
        n = z.shape[0]
        inside = np.zeros(n, dtype=bool)
        inside[:n_int] = True
        lay = BTTBLayout(
            columns=tuple(np.arange(k*d, (k+1)*d) for k in range(N)),
            interior=np.arange(n_int),
            border=np.arange(n_int, n),
            border_mask=~inside,
            interior_mask=inside,
            d=d,
            n=n,
        )
        b = (rng.standard_normal((n, 2))
             + 1j * rng.standard_normal((n, 2)))
        x = solve(z, b, lay, refine=1, tol=1e-8)
        res = np.linalg.norm(z @ x - b) / np.linalg.norm(b)
        self.assertLess(res, 1e-9)
        self.assertLess(np.max(np.abs(x - np.linalg.solve(z, b))), 1e-8)

    def test_solve_blocks_matches_dense(self):
        rng = np.random.default_rng(3)
        N, d, nb = 4, 2, 3
        blocks = _blocks(N, d, rng)
        T = _matrix(blocks, N, d)
        L = np.concatenate(blocks, axis=0)
        n_int = N * d
        C = (rng.standard_normal((n_int, nb))
             + 1j * rng.standard_normal((n_int, nb)))
        D = (rng.standard_normal((nb, nb))
             + 1j * rng.standard_normal((nb, nb)) + 5.0 * np.eye(nb))
        z = np.block([[T, C], [C.T, D]])
        n = z.shape[0]
        inside = np.zeros(n, dtype=bool)
        inside[:n_int] = True
        lay = BTTBLayout(
            columns=tuple(np.arange(k*d, (k+1)*d) for k in range(N)),
            interior=np.arange(n_int),
            border=np.arange(n_int, n),
            border_mask=~inside,
            interior_mask=inside,
            d=d,
            n=n,
        )
        b = (rng.standard_normal((n, 2))
             + 1j * rng.standard_normal((n, 2)))
        x = solve_blocks(BTTBBlocks(layout=lay, L=L, C=C, D=D), b,
                         refine=1, tol=1e-8)
        res = np.linalg.norm(z @ x - b) / np.linalg.norm(b)
        self.assertLess(res, 1e-9)


if __name__ == "__main__":
    unittest.main()
