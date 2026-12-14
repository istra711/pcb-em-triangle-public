"""Dense RWG assembly: BlockSystem contract, reciprocity, quadrature.

The physics comparison against the raster backend lives in
``tests/test_tri_job.py``.  Here the checks are structural and numerical: the
matrix is reciprocal when both halves are filled independently, the mirrored
path agrees with it, and the near/self quadrature has converged.
"""

from __future__ import annotations

import pathlib
import sys
import unittest

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from mom2d.greens.free_space import FreeSpaceGreen          # noqa: E402
from mom2d.greens.layered import LayeredGreen                # noqa: E402
from mom2d.multiport import Port, s_matrix                   # noqa: E402
from mom2d.rwg import RWGSpace                               # noqa: E402
from mom2d.stackup import Layer, Stackup                     # noqa: E402
from mom2d.trimesh import TriMesh                            # noqa: E402
from mom2d.tri_assembly import (TriQuadratureConfig,         # noqa: E402
                                _is_near,
                                _scatter_add,
                                _triangle_static_moments,
                                assemble_triangle,
                                assemble_triangle_block)
from mom2d.tri_meshgen import rectangle_mesh                 # noqa: E402

F = 1.0e9


def _problem():
    mesh = rectangle_mesh(0.0, 0.0, 2e-3, 0.5e-3, 0.5e-3)
    left = mesh.boundary_chain_at_x(0.0, 0.25e-3)
    right = mesh.boundary_chain_at_x(2e-3, 0.25e-3)
    terminals = [(0, int(e)) for e in left] + [(0, int(e)) for e in right]
    return mesh, RWGSpace([mesh], terminals), left, right


class TriangleAssembly(unittest.TestCase):
    def setUp(self):
        self.mesh, self.space, self.left, self.right = _problem()
        self.green = FreeSpaceGreen()

    def test_scatter_add_sums_duplicate_entries(self):
        rng = np.random.default_rng(3)
        rows = rng.integers(0, 6, size=200)
        cols = rng.integers(0, 7, size=200)
        vals = rng.standard_normal(200) + 1j * rng.standard_normal(200)
        want = np.zeros((6, 7), dtype=complex)
        np.add.at(want, (rows, cols), vals)
        got = np.zeros((6, 7), dtype=complex)
        _scatter_add(got, rows, cols, vals)
        np.testing.assert_allclose(got, want, rtol=0, atol=1e-14)

    def test_block_system_contract(self):
        res = assemble_triangle(self.space, self.green, F,
                                layer_z_m={0: 0.0})
        block = res.block
        n = self.space.n_unknowns
        self.assertEqual(block.size, n)
        self.assertEqual(block.z.shape, (n, n))
        self.assertEqual(block.n_horizontal, n)
        self.assertEqual(block.n_vertical, 0)
        self.assertTrue(block.transform_is_identity)
        self.assertIsNone(block.transform)
        np.testing.assert_allclose(block.scale, self.space.scale)
        self.assertEqual(res.triangle_pairs, 8 * 9 // 2)
        self.assertGreater(res.near_pairs, 0)
        self.assertGreater(res.seconds, 0.0)
        self.assertLess(np.diag(block.z).imag.max(), 0.0)

    def test_local_near_criterion_uses_triangle_edges(self):
        vertices = np.array([
            [0.0, 0.0], [0.1e-3, 0.0], [0.0, 0.1e-3],
            [0.6e-3, 0.0], [0.7e-3, 0.0], [0.6e-3, 0.1e-3],
            [0.1, 0.0], [0.11, 0.0], [0.1, 0.01],
        ])
        mesh = TriMesh(vertices, np.array([[0, 1, 2], [3, 4, 5], [6, 7, 8]]))
        small = float(np.hypot(0.1e-3, 0.1e-3))
        self.assertAlmostEqual(float(mesh.tri_max_edge[0]), small)
        self.assertAlmostEqual(float(mesh.tri_max_edge[1]), small)
        self.assertGreater(float(mesh.max_edge_length), 1.0e-2)
        distance = float(np.hypot(*(mesh.tri_centroids[0]
                                    - mesh.tri_centroids[1])))
        global_cut = (mesh.tri_radii[0] + mesh.tri_radii[1]
                      + mesh.max_edge_length)
        local_cut = (mesh.tri_radii[0] + mesh.tri_radii[1]
                     + max(mesh.tri_max_edge[0], mesh.tri_max_edge[1]))
        self.assertLess(distance, global_cut)
        self.assertGreater(distance, local_cut)
        self.assertFalse(_is_near(mesh, 0, mesh, 1, 1.0))

    def test_triangle_static_potential_at_vertex(self):
        i0, _, _ = _triangle_static_moments(
            np.array([[0.0, 0.0]]),
            np.array([[0.0, 0.0], [1.0, 0.0], [0.0, 1.0]]))
        self.assertAlmostEqual(float(i0[0]), 1.246450480280461, places=12)

    def test_static_self_extraction_matches_converged_quadrature(self):
        green = LayeredGreen(
            Stackup((Layer("d", 0.508e-3, eps_r=3.66),)),
            top="open", bottom="pec")
        ports = [
            Port("P1", tuple(int(self.space.edge_index(0, e))
                             for e in self.left), horizontal=True),
            Port("P2", tuple(int(self.space.edge_index(0, e))
                             for e in self.right), horizontal=True),
        ]
        ref = assemble_triangle(
            self.space, green, F, layer_z_m={0: 0.0},
            cfg=TriQuadratureConfig(static_extraction=False,
                                    self_duffy_order=48)).block
        got = assemble_triangle(
            self.space, green, F, layer_z_m={0: 0.0},
            cfg=TriQuadratureConfig(static_extraction=True,
                                    static_self_duffy_order=16)).block
        ref_s = s_matrix(ref, ports, z0=50.0, freq_hz=F).s
        got_s = s_matrix(got, ports, z0=50.0, freq_hz=F).s
        self.assertLess(float(np.abs(got_s - ref_s).max()), 5e-5)

    def test_near_batching_matches_per_pair(self):
        off = assemble_triangle(
            self.space, self.green, F, layer_z_m={0: 0.0},
            cfg=TriQuadratureConfig(near_batching=False,
                                    adaptive_near_order=False)).block.z
        on = assemble_triangle(
            self.space, self.green, F, layer_z_m={0: 0.0},
            cfg=TriQuadratureConfig(near_batching=True,
                                    adaptive_near_order=False)).block.z
        np.testing.assert_allclose(on, off, atol=1e-14,
                                   rtol=1e-14)

    def test_adaptive_near_order_stays_close_to_order_six(self):
        fixed = assemble_triangle(
            self.space, self.green, F, layer_z_m={0: 0.0},
            cfg=TriQuadratureConfig(adaptive_near_order=False,
                                    duffy_order=6)).block.z
        adaptive = assemble_triangle(
            self.space, self.green, F, layer_z_m={0: 0.0},
            cfg=TriQuadratureConfig(adaptive_near_order=True)).block.z
        relative = (np.abs(adaptive - fixed).max()
                    / np.abs(fixed).max())
        self.assertLess(relative, 5e-4)

    def test_independent_assembly_is_reciprocal(self):
        cfg = TriQuadratureConfig(symmetric=False)
        res = assemble_triangle(self.space, self.green, F,
                                layer_z_m={0: 0.0}, cfg=cfg)
        self.assertEqual(res.triangle_pairs, 8 * 8)
        self.assertLess(res.max_reciprocity, 1e-3)
        sym = assemble_triangle(self.space, self.green, F,
                                layer_z_m={0: 0.0}).block.z
        scale = float(np.abs(sym).max())
        self.assertLess(float(np.abs(sym - res.block.z).max()) / scale, 5e-3)

    def test_duffy_quadrature_converges(self):
        coarse = assemble_triangle(
            self.space, self.green, F, layer_z_m={0: 0.0},
            cfg=TriQuadratureConfig(duffy_order=6)).block.z
        fine = assemble_triangle(
            self.space, self.green, F, layer_z_m={0: 0.0},
            cfg=TriQuadratureConfig(duffy_order=10)).block.z
        rel = float(np.abs(fine - coarse).max() / np.abs(fine).max())
        self.assertLess(rel, 5e-3)

    def test_s_matrix_is_reciprocal_and_passive(self):
        block = assemble_triangle_block(self.space, self.green, F,
                                        layer_z_m={0: 0.0})
        ports = [
            Port("P1", tuple(int(self.space.edge_index(0, e))
                             for e in self.left), horizontal=True),
            Port("P2", tuple(int(self.space.edge_index(0, e))
                             for e in self.right), horizontal=True),
        ]
        pm = s_matrix(block, ports, z0=50.0, freq_hz=F)
        self.assertLess(pm.reciprocity(), 1e-9)
        self.assertLess(pm.passivity(), 1e-2)
        self.assertLess(pm.unitarity(), 2e-2)
        self.assertGreater(abs(pm.s[1, 0]), 0.5)
        self.assertAlmostEqual(abs(pm.s[0, 0]), abs(pm.s[1, 1]), places=9)

    def test_disjoint_meshes_assemble(self):
        a = rectangle_mesh(0.0, 0.0, 1e-3, 0.5e-3, 0.5e-3)
        b = rectangle_mesh(2e-3, 0.0, 3e-3, 0.5e-3, 0.5e-3)
        space = RWGSpace([a, b])
        res = assemble_triangle(space, self.green, F,
                                layer_z_m={0: 0.0},
                                cfg=TriQuadratureConfig(symmetric=False))
        self.assertEqual(res.block.size, space.n_unknowns)
        self.assertLess(res.max_reciprocity, 1e-3)

    def test_empty_space_and_bad_frequency_are_refused(self):
        single = TriMesh(np.array([[0.0, 0.0], [1.0, 0.0], [0.0, 1.0]]),
                         np.array([[0, 1, 2]]))
        empty = RWGSpace([single])
        self.assertEqual(empty.n_unknowns, 0)
        with self.assertRaises(ValueError):
            assemble_triangle(empty, self.green, F)
        with self.assertRaises(ValueError):
            assemble_triangle(self.space, self.green, 0.0)


if __name__ == "__main__":
    unittest.main()
