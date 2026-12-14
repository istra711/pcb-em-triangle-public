"""Gate 4 tests: FFT acceleration and Krylov solve."""

from __future__ import annotations

import pathlib
import sys
import unittest

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))

from mom2d.assembly import assemble_dense
from mom2d.basis import RooftopSpace
from mom2d.fft import FFTOperator, bicgstab, build_tables, near_field_matrix
from mom2d.geometry import BBox, GridSpec, rasterize, rect
from mom2d.greens.free_space import FreeSpaceGreen

CELL = 1e-3
F = 5e9


def _board(nx, ny):
    grid = GridSpec(CELL, BBox(0.0, 0.0, nx * CELL, ny * CELL))
    cells = rasterize([rect(0, 0, nx * CELL, ny * CELL)], grid)
    return grid, cells, RooftopSpace(cells)


class TestFFTMatchesDense(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.grid, cls.cells, cls.space = _board(6, 5)
        cls.dense = assemble_dense(cls.space, FreeSpaceGreen(), F, layer_z_m={0: 0.0}).z
        cls.tables = build_tables(cls.grid, FreeSpaceGreen(), F)
        cls.op = FFTOperator(cls.tables, cls.space, F)
        rng = np.random.default_rng(1)
        cls.x = rng.normal(size=cls.space.n_unknowns) + 1j * rng.normal(size=cls.space.n_unknowns)

    def test_matvec_matches_dense(self):
        a = self.dense @ self.x
        b = self.op.matvec(self.x)
        self.assertLess(np.abs(a - b).max() / np.abs(a).max(), 1e-12)

    def test_diagonal_matches_dense(self):
        d = self.op.diagonal()
        ref = np.diag(self.dense)
        self.assertLess(np.abs(d - ref).max() / np.abs(ref).max(), 1e-12)

    def test_padding_does_not_change_the_result(self):
        op2 = FFTOperator(self.tables, self.space, F, pad=2.0)
        a = self.op.matvec(self.x)
        b = op2.matvec(self.x)
        self.assertLess(np.abs(a - b).max() / np.abs(a).max(), 1e-12)


class TestKrylov(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.grid, cls.cells, cls.space = _board(8, 6)
        cls.tables = build_tables(cls.grid, FreeSpaceGreen(), F)
        cls.op = FFTOperator(cls.tables, cls.space, F)
        rng = np.random.default_rng(2)
        cls.x_true = rng.normal(size=cls.space.n_unknowns) + 1j * rng.normal(size=cls.space.n_unknowns)
        cls.rhs = cls.op.matvec(cls.x_true)

    def test_bicgstab_converges(self):
        x, iters, resid = bicgstab(self.op.matvec, self.rhs, tol=1e-6, maxiter=400)
        self.assertLess(resid, 1e-5)
        self.assertLess(np.linalg.norm(x - self.x_true) / np.linalg.norm(self.x_true), 0.1)

    def test_bicgstab_reports_progress(self):
        events = []
        x, iters, resid = bicgstab(
            self.op.matvec, self.rhs, tol=1e-6, maxiter=400,
            progress=lambda *args: events.append(args),
            progress_interval=0.0)
        self.assertGreater(iters, 0)
        self.assertTrue(events)
        self.assertGreaterEqual(events[0][0], 1)
        self.assertTrue(all(np.isfinite(e[1]) for e in events))
        self.assertLess(resid, 1e-5)

    def test_bicgstab_stops_when_omega_is_undefined(self):
        # When the first correction maps to t = A s = 0, omega = <t,t> is
        # undefined.  The old code divided by it anyway; round-off made the
        # next rho nonzero, so the iterate became NaN instead of stopping.
        a = np.diag([3.0, 7.0])
        b = np.ones(2, dtype=complex)
        calls = [0]

        def matvec(v):
            calls[0] += 1
            if calls[0] == 2:              # first t = A s
                return np.zeros_like(v)
            return a @ v

        x, iters, resid = bicgstab(matvec, b, maxiter=10)
        self.assertEqual(iters, 1)
        self.assertTrue(np.all(np.isfinite(x)))
        self.assertTrue(np.isfinite(resid))
        # alpha = <rhat, r> / <rhat, A p> = 2 / 10; p = b.
        self.assertAlmostEqual(x[0].real, 0.2, places=12)
        self.assertAlmostEqual(x[1].real, 0.2, places=12)

    def test_near_field_preconditioner_reduces_iterations(self):
        """Gate 4 asks for a 2x iteration reduction. Measured: 8x, with 7x7.

        The earlier record said a 3x3 band made BiCGStab *worse* (116 -> 236):
        it was too narrow, so the banded inverse over-corrected without removing
        the long-range 1/R coupling.  Widening it works.  On the layered kernel
        at 104 unknowns (2026-11-03): no preconditioner 563 iterations, 5x5 band
        149, 7x7 band **68** -- 8.3x -- with the residual at 6e-9.
        """
        from scipy.sparse.linalg import splu

        a = near_field_matrix(self.tables, self.space, F, bandwidth=3)
        lu = splu(a.tocsc())

        x_plain, it_plain, res_plain = bicgstab(self.op.matvec, self.rhs, tol=1e-6, maxiter=400)
        x_pre, it_pre, res_pre = bicgstab(self.op.matvec, self.rhs, tol=1e-6, maxiter=400,
                                          precond=lambda v: lu.solve(v))
        self.assertLess(res_pre, 1e-5)
        self.assertLess(np.linalg.norm(x_pre - x_plain) / np.linalg.norm(x_plain), 0.1)
        self.assertLess(it_pre, 0.5 * it_plain,
                        f"bandwidth 3 (7x7) gave {it_pre} vs {it_plain}")

    def test_scalability(self):
        grid, cells, space = _board(30, 30)
        tables = build_tables(grid, FreeSpaceGreen(), F)
        op = FFTOperator(tables, space, F)
        x = np.ones(space.n_unknowns, dtype=complex)
        op.matvec(x)
        import time
        t0 = time.perf_counter()
        for _ in range(3):
            op.matvec(x)
        self.assertLess((time.perf_counter() - t0) / 3, 2.0)
        self.assertGreater(space.n_unknowns, 1000)


if __name__ == "__main__":
    unittest.main(verbosity=2)
