"""Solver-core features shared with the pixel-filter branch.

The pixel-filter optimizer rebuilds the operator for every candidate, so its
branch added a set of engine features that are independent of the optimizer and
belong in the solver itself:

* cached basis arrays and a position map (``unknowns`` copied the whole list on
  every access, which is O(N) per call in every operator loop);
* ``KernelFFT`` -- the mask-independent circulant spectra of ``FFTOperator``;
* warm starts for BiCGStab and GMRES;
* per-unknown ``extra_loads`` and the local ``SheetOperator`` mass matrix;
* ``BlockSystem.transform_is_identity`` for an already-welded block;
* the mirror-symmetric two-port shortcut in ``multiport.s_matrix``.

Every fast path is compared with the dense reference: a speed-up that changes
the answer is not a speed-up.
"""

from __future__ import annotations

import pathlib
import sys
import unittest

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from mom2d.basis import RooftopSpace, X                     # noqa: E402
from mom2d.fft import (FFTOperator, bicgstab, build_kernel_fft,   # noqa: E402
                       build_tables)
from mom2d.fft_ports import FFTPortSolver                   # noqa: E402
from mom2d.geometry import BBox, CellSet, GridSpec          # noqa: E402
from mom2d.greens.layered import LayeredGreen               # noqa: E402
from mom2d.multiport import Port, s_matrix                  # noqa: E402
from mom2d.sheet import SheetOperator                       # noqa: E402
from mom2d.stackup import Layer, Stackup                    # noqa: E402
from mom2d.via_assembly import BlockSystem, assemble_block  # noqa: E402

F = 1.0e9
CELL = 1.0e-3
H = 2.0e-3
Z2 = 0.5 * H
NX, NY = 4, 2


def _space(nx=NX, ny=NY, terminals=True):
    grid = GridSpec(CELL, BBox(0.0, 0.0, nx * CELL, ny * CELL))
    mask = np.ones((ny, nx), dtype=bool)
    terms = ()
    if terminals:
        terms = tuple((0, X, edge, iy)
                      for edge in (0, nx) for iy in range(ny))
    return RooftopSpace(CellSet(grid=grid, occupancy={0: mask}),
                        terminals=terms)


def _green():
    return LayeredGreen(Stackup((Layer("d", H, eps_r=3.66),)),
                        top="open", bottom="pec")


def _ports(space):
    """Horizontal ports on the two end ramps, one sign per edge."""
    names = ("P1", "P2")
    edges = (-1, NX - 1)
    signs = (1.0, -1.0)
    out = []
    for name, ix, sign in zip(names, edges, signs):
        olds = tuple(k for k, u in enumerate(space.unknowns)
                     if u.terminal and u.axis == X and u.ix == ix)
        out.append(Port(name, olds, horizontal=True, sign=sign))
    return out


def _blocks(space):
    green = _green()
    dense = assemble_block(space, [], green, F, layer_z_m={0: 0.0},
                           n_z=11, order=2)
    fast = assemble_block(space, [], green, F, layer_z_m={0: 0.0},
                          n_z=11, order=2, horizontal="fft")
    return dense, fast


def _operator(space):
    tables = build_tables(space.cells.grid, _green(), F, planes=(0.0,))
    return tables, FFTOperator(tables, RooftopSpace(space.cells), F)


class TestBasisCaches(unittest.TestCase):
    def test_arrays_match_the_unknowns(self):
        space = _space()
        arr = space.arrays()
        self.assertEqual(arr["ix"].size, space.n_unknowns)
        for k, u in enumerate(space.unknowns):
            self.assertEqual(int(arr["layer"][k]), u.layer)
            self.assertEqual(int(arr["ix"][k]), u.ix)
            self.assertEqual(int(arr["iy"][k]), u.iy)
            self.assertEqual(int(arr["axis"][k]), u.axis)
            self.assertEqual(int(arr["terminal"][k]), u.terminal)

    def test_position_map_roundtrip(self):
        space = _space()
        pm = space.position_map()
        for k, u in enumerate(space.unknowns):
            self.assertEqual(pm[(u.layer, u.ix, u.iy, u.axis, u.terminal)], k)

    def test_unknowns_tuple_is_cached(self):
        space = _space()
        self.assertIs(space.unknowns, space.unknowns)


class TestKernelFFT(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.space = RooftopSpace(_space().cells)
        cls.tables = build_tables(cls.space.cells.grid, _green(), F,
                                  planes=(0.0,))
        rng = np.random.default_rng(17)
        cls.x = (rng.normal(size=cls.space.n_unknowns)
                 + 1j * rng.normal(size=cls.space.n_unknowns))

    def test_injection_is_bit_identical(self):
        a = FFTOperator(self.tables, self.space, F)
        kernels = build_kernel_fft(self.tables)
        b = FFTOperator(self.tables, self.space, F, kernels=kernels)
        np.testing.assert_array_equal(a.matvec(self.x), b.matvec(self.x))
        np.testing.assert_array_equal(a.diagonal(), b.diagonal())
        self.assertEqual(kernels.px, a.px)
        self.assertEqual(kernels.py, a.py)
        self.assertEqual(kernels.planes, self.tables.planes)

    def test_plane_mismatch_is_refused(self):
        kernels = build_kernel_fft(self.tables)
        two = build_tables(self.space.cells.grid, _green(), F,
                           planes=(0.0, Z2))
        with self.assertRaises(ValueError) as ctx:
            FFTOperator(two, self.space, F, kernels=kernels)
        self.assertIn("planes", str(ctx.exception))


class TestWarmStart(unittest.TestCase):
    def test_bicgstab_with_the_exact_start_is_done_immediately(self):
        rng = np.random.default_rng(23)
        n = 24
        a = np.diag(np.linspace(2.0, 5.0, n)).astype(complex)
        a += 0.05 * (rng.normal(size=(n, n))
                     + 1j * rng.normal(size=(n, n)))
        b = rng.normal(size=n) + 1j * rng.normal(size=n)
        exact = np.linalg.solve(a, b)
        x, it, res = bicgstab(lambda v: a @ v, b, tol=1e-12, maxiter=100,
                              x0=exact)
        self.assertLessEqual(it, 1)
        self.assertLess(res, 1e-10)
        np.testing.assert_allclose(x, exact, rtol=0, atol=1e-10)

    def test_repeated_solver_call_keeps_the_answer(self):
        space = _space()
        _, fast = _blocks(space)
        _, op = _operator(space)
        solver = FFTPortSolver(fast, op, CELL, method="gmres", tol=1e-10,
                               maxiter=500, restart=200)
        rng = np.random.default_rng(29)
        rhs = rng.normal(size=solver.size) + 1j * rng.normal(size=solver.size)
        x1, info1, res1 = solver.solve(rhs)
        it1 = solver.last_iterations
        x2, info2, res2 = solver.solve(rhs)
        it2 = solver.last_iterations
        self.assertEqual(info1, 0)
        self.assertEqual(info2, 0)
        np.testing.assert_allclose(x2, x1, rtol=0, atol=1e-7)
        self.assertLessEqual(it2, it1)
        self.assertLessEqual(res2, max(res1, 1e-10))


class TestLoadsAndSheet(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.space = _space()
        cls.ports = _ports(cls.space)
        cls.dense, cls.fast = _blocks(cls.space)
        _, cls.op = _operator(cls.space)

    def _solver(self):
        return FFTPortSolver(self.fast, self.op, CELL, method="gmres",
                             tol=1e-10, maxiter=1000, restart=200)

    def test_extra_loads_match_the_dense_path(self):
        load = 3.0 + np.linspace(0.0, 2.0, self.fast.size)
        ref = s_matrix(self.dense, self.ports, freq_hz=F, extra_loads=load)
        got = s_matrix(self.fast, self.ports, freq_hz=F, solver=self._solver(),
                       extra_loads=load)
        self.assertLess(float(np.abs(ref.s - got.s).max()), 1e-8)

    def test_sheet_matches_the_dense_path(self):
        rho = np.linspace(0.2, 1.0, NX * NY).reshape(NY, NX)
        z_cells = 100.0 * (1.0 - rho) / (rho + 0.05)
        sheet = SheetOperator(self.space, z_cells)
        ref = s_matrix(self.dense, self.ports, freq_hz=F, sheet=sheet)
        got = s_matrix(self.fast, self.ports, freq_hz=F, solver=self._solver(),
                       sheet=sheet)
        self.assertLess(float(np.abs(ref.s - got.s).max()), 1e-8)

    def test_sheet_operator_is_the_mass_matrix(self):
        rng = np.random.default_rng(31)
        z_cells = 1.0 + rng.random((NY, NX))
        sheet = SheetOperator(self.space, z_cells)
        x = rng.normal(size=sheet.n) + 1j * rng.normal(size=sheet.n)
        m = sheet.dense()
        np.testing.assert_allclose(sheet.matvec(x), m @ x, rtol=0, atol=1e-12)
        np.testing.assert_allclose(m, m.T, rtol=0, atol=1e-12)

        # ``cell_quadratic`` is the derivative w.r.t. one cell's Z_s, i.e.
        # Re(lambda^T M_c x) with the unit weights (1/3 self, 1/6 pair), not
        # the quadratic form itself.  Check it against a central difference.
        # The terminal's Rooftop index is the end edge; its support is the
        # single occupied neighbour.  A raw -1 used to index the last cell.
        left = next(k for k, u in enumerate(self.space.unknowns)
                    if u.terminal and u.axis == X and u.ix == -1 and u.iy == 0)
        right = next(k for k, u in enumerate(self.space.unknowns)
                     if u.terminal and u.axis == X and u.ix == NX - 1
                     and u.iy == 0)
        self.assertAlmostEqual(sheet.diag[left].real, z_cells[0, 0] / 3.0)
        self.assertAlmostEqual(sheet.diag[right].real,
                               z_cells[0, NX - 1] / 3.0)

        lam = rng.normal(size=sheet.n) + 1j * rng.normal(size=sheet.n)

        def form(zmap):
            return float(np.real(np.sum(
                lam * (SheetOperator(self.space, zmap).dense() @ x))))

        per_cell = sheet.cell_quadratic(lam, x)
        eps = 1e-6
        for j, i in ((0, 0), (0, 2), (1, 3)):
            plus = z_cells.copy()
            minus = z_cells.copy()
            plus[j, i] += eps
            minus[j, i] -= eps
            fd = (form(plus) - form(minus)) / (2.0 * eps)
            self.assertAlmostEqual(float(per_cell[j * NX + i]), fd, places=6)

    def test_sheet_rejects_a_non_2d_map(self):
        with self.assertRaises(ValueError):
            SheetOperator(self.space, np.ones(NX * NY))


class TestIdentityTransform(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.space = _space()
        cls.dense, cls.fast = _blocks(cls.space)
        _, cls.op = _operator(cls.space)
        cls.block = BlockSystem(z=None, transform=None,
                                scale=np.full(cls.space.n_unknowns, CELL),
                                n_horizontal=cls.space.n_unknowns,
                                n_vertical=0, blocks=cls.fast.blocks,
                                transform_is_identity=True)

    def test_size_index_rhs_and_currents(self):
        b = self.block
        n = self.space.n_unknowns
        self.assertEqual(b.size, n)
        for k in range(n):
            self.assertEqual(b.index(k), k)
        with self.assertRaises(IndexError):
            b.index(n)
        rhs = b.rhs(horizontal={1: 2.0})
        want = np.zeros(n, dtype=complex)
        want[1] = 2.0
        np.testing.assert_array_equal(rhs, want)
        x = np.arange(n) + 1j * np.arange(n)
        np.testing.assert_array_equal(b.currents(x), x)

    def test_solver_matvec_matches_the_dense_block(self):
        solver = FFTPortSolver(self.block, self.op, CELL)
        rng = np.random.default_rng(37)
        n = self.dense.size
        x = rng.normal(size=n) + 1j * rng.normal(size=n)
        want = self.dense.z @ x
        got = solver.matvec(x)
        self.assertLess(np.abs(got - want).max() / np.abs(want).max(), 1e-12)


class TestPermutationTransform(unittest.TestCase):
    def test_size_index_rhs_and_currents(self):
        n = 5
        perm = np.array([3, 0, 4, 1, 2])  # new index -> old index
        inv = np.empty(n, dtype=int)
        inv[perm] = np.arange(n)
        block = BlockSystem(
            z=None, transform=None, scale=np.ones(n),
            n_horizontal=n, n_vertical=0, permutation=perm)
        self.assertEqual(block.size, n)
        for old in range(n):
            self.assertEqual(block.index(old), int(inv[old]))
        rhs = block.rhs(horizontal={1: 2.0})
        want = np.zeros(n, dtype=complex)
        want[inv[1]] = 2.0
        np.testing.assert_array_equal(rhs, want)
        x = np.arange(n) + 1j * np.arange(n)
        out = np.zeros(n, dtype=complex)
        out[perm] = x
        np.testing.assert_array_equal(block.currents(x), out)
        with self.assertRaises(ValueError):
            BlockSystem(z=None, transform=None, scale=np.ones(3),
                        n_horizontal=3, n_vertical=0,
                        permutation=np.array([0, 0, 1]))


class TestSymmetricTwoPort(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.space = _space()
        cls.ports = _ports(cls.space)
        _, cls.fast = _blocks(cls.space)
        _, cls.op = _operator(cls.space)

    def _solver(self):
        return FFTPortSolver(self.fast, self.op, CELL, method="gmres",
                             tol=1e-10, maxiter=1000, restart=200)

    def test_symmetric_matches_the_full_solve(self):
        ref = s_matrix(self.fast, self.ports, freq_hz=F, solver=self._solver())
        sym = s_matrix(self.fast, self.ports, freq_hz=F, solver=self._solver(),
                       symmetric=True)
        self.assertLess(float(np.abs(ref.s - sym.s).max()), 1e-8)
        self.assertEqual(sym.x.shape, (2, self.fast.size))
        np.testing.assert_array_equal(sym.x[0], sym.x[1])
        self.assertLess(float(np.abs(sym.s - sym.s.T).max()), 1e-12)

    def test_symmetric_needs_exactly_two_ports(self):
        ports = self.ports + [Port("P3", self.ports[0].olds,
                                   horizontal=True)]
        with self.assertRaises(ValueError):
            s_matrix(self.fast, ports, solver=self._solver(), symmetric=True)

    def test_dense_path_refuses_symmetric(self):
        with self.assertRaises(ValueError):
            s_matrix(None, [], symmetric=True)


if __name__ == "__main__":
    unittest.main()
