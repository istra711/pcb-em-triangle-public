"""The FFT-path block: no dense horizontal matrix, same matvec.

`assemble_block(horizontal="fft")` must produce a block whose horizontal part is
the FFT operator's job (``z is None``, ``blocks`` holds the cross and vertical
pieces) and whose full matvec equals the dense one.  The operator must also
**refuse** a terminal: a terminal is a half-rooftop and the convolution is built
from full two-cell rooftops, where a via welded at the tent's centre is a
measured open (ADR 0012).

A block with terminals keeps their rows and columns densely beside the operator
(``hft``/``htf``/``htt`` with ``n_full``), so the working terminal port reaches
the FFT path too.  Both the matvec and the 4-port S-matrix are checked against
the dense assembly here.
"""

from __future__ import annotations

import unittest
from dataclasses import replace

import numpy as np

from mom2d.basis import RooftopSpace, X
from mom2d.fft import FFTOperator, build_tables
from mom2d.fft_ports import FFTPortSolver, fft_solver
from mom2d.geometry import BBox, CellSet, GridSpec, rasterize, rect
from mom2d.greens.layered import LayeredGreen
from mom2d.multiport import Port, transfer_matrix
from mom2d.stackup import Layer, Stackup
from mom2d.via_assembly import assemble_block
from mom2d.vertical import ZSegment

F = 1.0e9


def _chain(z0, z1, x, y, r, nseg):
    nodes = np.linspace(z0, z1, nseg + 1)
    return [ZSegment(nodes[max(k - 1, 0)], nodes[min(k + 1, nseg)], z,
                     x_m=x, y_m=y, radius_m=r) for k, z in enumerate(nodes)]


def _build(terminals=()):
    cell, h, z2 = 1.0e-3, 2.0e-3, 1.0e-3
    grid = GridSpec(cell, BBox(0.0, 0.0, 3 * cell, 3 * cell))
    patch = rasterize([rect(0, 0, 3 * cell, 3 * cell)], grid)
    occ = {0: patch.occupancy[0], 1: patch.occupancy[0].copy()}
    space = RooftopSpace(CellSet(grid=grid, occupancy=occ), terminals=terminals)
    green = LayeredGreen(Stackup((Layer("d", h, eps_r=3.66),)),
                         top="open", bottom="pec")
    z_of = {0: 0.0, 1: z2}
    vias = (_chain(z2, h, 1.5 * cell, 1.5 * cell, 0.05e-3, 2)
            + _chain(z2, h, 0.5 * cell, 0.5 * cell, 0.05e-3, 2))
    return grid, space, green, z_of, vias


def _strip_model(rows=2, ncell=4, sep=2):
    """Two rows wide on two layers, terminals at both ends, four welded vias."""
    cell, b, h2 = 1.0e-3, 2.0e-3, 1.0e-3
    n_rows = 2 * rows + sep
    grid = GridSpec(cell, BBox(0.0, 0.0, ncell * cell, n_rows * cell))
    m0 = np.zeros((n_rows, ncell), dtype=bool)
    m0[:rows, :] = True
    space = RooftopSpace(CellSet(grid=grid, occupancy={0: m0, 1: m0.copy()}),
                         terminals=tuple((lay, X, e, iy)
                                         for lay in (0, 1)
                                         for e in (0, ncell)
                                         for iy in range(rows)))
    green = LayeredGreen(Stackup((Layer("d", b, eps_r=3.66),)),
                         top="open", bottom="pec")
    z_of = {0: 0.0, 1: h2}

    def terminal_index(lay, iy, edge):
        ix = -1 if edge == 0 else ncell - 1
        hits = [k for k, u in enumerate(space.unknowns)
                if u.layer == lay and u.terminal and u.axis == X
                and u.ix == ix and u.iy == iy]
        assert len(hits) == 1, (lay, iy, edge, hits)
        return hits[0]

    vias, merges, ends = [], {}, {}
    for lay, zlo in ((0, 0.0), (1, h2)):
        for iy in range(rows):
            base = len(vias)
            vias += _chain(zlo, b, 0.0, (iy + 0.5) * cell, 0.05e-3, 2)
            ends[(lay, iy)] = base
            merges[base] = terminal_index(lay, iy, 0)
    ports = [Port(f"P{lay + 1}_{iy}", ends[(lay, iy)])
             for lay in (0, 1) for iy in range(rows)]
    return grid, space, green, z_of, vias, merges, ports


class FFTPathBlock(unittest.TestCase):
    def test_no_dense_horizontal_block_and_same_matvec(self):
        grid, space, green, z_of, vias = _build()
        dense = assemble_block(space, vias, green, F, layer_z_m=z_of,
                               n_z=11, order=2)
        fast = assemble_block(space, vias, green, F, layer_z_m=z_of,
                              n_z=11, order=2, horizontal="fft")
        self.assertIsNone(fast.z)
        self.assertIsNone(fast.raw)
        self.assertEqual(sorted(fast.blocks), ["cross", "vv"])
        self.assertEqual(fast.size, dense.size)

        tables = build_tables(grid, green, F, planes=(0.0, z_of[1]))
        op = FFTOperator(tables, space, F, layer_z_m=z_of)
        solver = FFTPortSolver(fast, op, grid.cell_m)

        rng = np.random.default_rng(7)
        x = rng.normal(size=dense.size) + 1j * rng.normal(size=dense.size)
        want = dense.z @ x
        got = solver.matvec(x)
        rel = np.abs(got - want).max() / np.abs(want).max()
        self.assertLess(rel, 1e-10)

    def test_operator_refuses_a_terminal(self):
        grid, space, green, z_of, vias = _build(
            terminals=((0, X, 0, 1),))
        tables = build_tables(grid, green, F, planes=(0.0, z_of[1]))
        with self.assertRaises(ValueError) as ctx:
            FFTOperator(tables, space, F, layer_z_m=z_of)
        self.assertIn("terminal", str(ctx.exception))


class FFPTerminalStrip(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        (cls.grid, cls.space, cls.green, cls.z_of, cls.vias, cls.merges,
         cls.ports) = _strip_model()
        cls.dense = assemble_block(cls.space, cls.vias, cls.green, F,
                                   layer_z_m=cls.z_of, merges=cls.merges,
                                   n_z=11, order=2)
        cls.fast = assemble_block(cls.space, cls.vias, cls.green, F,
                                  layer_z_m=cls.z_of, merges=cls.merges,
                                  n_z=11, order=2, horizontal="fft")
        cls.solver = fft_solver(cls.fast, cls.space, cls.green, F,
                                layer_z_m=cls.z_of)

    def test_terminal_strip_matches_dense(self):
        fast, dense = self.fast, self.dense
        self.assertIsNone(fast.z)
        self.assertEqual(sorted(fast.blocks),
                         ["cross", "hft", "htf", "htt", "n_full", "vv"])

        n_full = fast.blocks["n_full"]
        self.assertEqual(n_full,
                         sum(1 for u in self.space.unknowns if not u.terminal))
        self.assertEqual(n_full, RooftopSpace(self.space.cells).n_unknowns)
        self.assertEqual(fast.size, dense.size)

        rng = np.random.default_rng(11)
        x = rng.normal(size=dense.size) + 1j * rng.normal(size=dense.size)
        solver = self.solver
        self.assertEqual(solver.n_terminal, self.space.n_unknowns - n_full)
        want = dense.z @ x
        got = solver.matvec(x)
        rel = np.abs(got - want).max() / np.abs(want).max()
        self.assertLess(rel, 1e-10)
        # The terminal strip is assembled once and transposed, and the dense
        # block uses the same upper-triangle reciprocal convention.  These must
        # therefore be the same matrix, not merely close.
        np.testing.assert_array_equal(fast.blocks["htf"],
                                      fast.blocks["hft"].T)
        scale = float(np.abs(dense.z).max())
        self.assertLess(float(np.abs(dense.z - dense.z.T).max()),
                        1e-12 * scale)

        # And the 4-port itself: the terminal port has to reach the FFT path.
        pm_d = transfer_matrix(dense, self.ports, z0=50.0, freq_hz=F)
        pm_f = transfer_matrix(fast, self.ports, z0=50.0, freq_hz=F, solver=solver)
        self.assertLess(float(np.abs(pm_d.s - pm_f.s).max()), 1e-6)
        self.assertLess(max(solver.residuals), 1e-8)

    def test_maxiter_is_an_inner_iteration_budget(self):
        # This class shares one solver; do not let the deliberately
        # unconverged probe pollute residuals checked by the other tests.
        residuals = list(self.solver.residuals)
        iterations = list(self.solver.iterations)
        try:
            rhs = np.ones(self.solver.size, dtype=complex)
            x, info, res = self.solver.solve(
                rhs, maxiter=1, tol=1e-30)
            probe_iterations = self.solver.last_iterations
        finally:
            self.solver.residuals[:] = residuals
            self.solver.iterations[:] = iterations
        self.assertLessEqual(probe_iterations, 1)
        self.assertGreater(res, 1e-6)

    def test_solver_refuses_a_missing_strip(self):
        fast = self.fast
        broken = dict(fast.blocks)
        del broken["hft"]
        op = FFTOperator(build_tables(self.grid, self.green, F,
                                      planes=(0.0, self.z_of[1])),
                         RooftopSpace(self.space.cells), F,
                         layer_z_m=self.z_of)
        with self.assertRaises(ValueError) as ctx:
            FFTPortSolver(replace(fast, blocks=broken), op, self.grid.cell_m)
        self.assertIn("terminal strip", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
