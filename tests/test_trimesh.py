"""Topology and boundary queries of the unstructured triangle mesh.

These tests pin the invariants the RWG basis relies on: a consistent
orientation, an edge shared by at most two triangles, and exact vertical
boundary chains at a line-port plane.
"""

from __future__ import annotations

import pathlib
import sys
import unittest

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from mom2d.trimesh import TriMesh                     # noqa: E402
from mom2d.tri_meshgen import rectangle_mesh          # noqa: E402


class TriMeshTopology(unittest.TestCase):
    def setUp(self):
        self.mesh = rectangle_mesh(0.0, 0.0, 2e-3, 1e-3, 0.5e-3)

    def test_counts_and_euler_characteristic(self):
        m = self.mesh
        # 4 x 2 cells, two right triangles per cell.
        self.assertEqual(m.n_vertices, 15)
        self.assertEqual(m.n_triangles, 16)
        self.assertEqual(m.n_edges, 30)
        self.assertEqual(m.n_boundary_edges, 12)
        self.assertEqual(m.n_vertices - m.n_edges + m.n_triangles, 1)
        self.assertAlmostEqual(m.area_m2, 2e-6, places=15)
        self.assertEqual(m.bbox, (0.0, 0.0, 2e-3, 1e-3))

    def test_quality(self):
        q = self.mesh.quality()
        self.assertAlmostEqual(q.min_angle_deg, 45.0, places=9)
        self.assertAlmostEqual(q.max_aspect, 2.0, places=9)
        self.assertEqual(q.inverted, 0)
        self.assertEqual(q.degenerate, 0)
        self.assertAlmostEqual(q.min_area_m2, 0.125e-6, places=15)
        self.assertAlmostEqual(q.max_area_m2, 0.125e-6, places=15)

    def test_boundary_is_one_loop_and_port_chains_are_vertical(self):
        m = self.mesh
        chains = m.boundary_chains()
        self.assertEqual(len(chains), 1)
        self.assertEqual(len(chains[0]), 12)

        left = m.boundary_chain_at_x(0.0, 0.5e-3)
        right = m.boundary_chain_at_x(2e-3, 0.5e-3)
        self.assertEqual(len(left), 2)
        self.assertEqual(len(right), 2)
        for chain, x in ((left, 0.0), (right, 2e-3)):
            pts = m.vertices[m.edges[chain]]
            np.testing.assert_allclose(pts[:, :, 0], x, atol=0.0)
        self.assertEqual(m.boundary_chain_at_x(1e-3, 0.5e-3).size, 0)

    def test_locate_finds_inside_and_rejects_outside(self):
        m = self.mesh
        self.assertGreaterEqual(m.locate(1e-3, 0.5e-3), 0)
        self.assertGreaterEqual(m.locate(0.01e-3, 0.01e-3), 0)
        self.assertEqual(m.locate(-1.0, -1.0), -1)
        self.assertEqual(m.locate(3e-3, 0.5e-3), -1)

    def test_clockwise_triangle_is_flipped(self):
        m = TriMesh(np.array([[0.0, 0.0], [1.0, 0.0], [0.0, 1.0]]),
                    np.array([[0, 2, 1]]))
        self.assertGreater(m.triangle_areas[0], 0.0)
        np.testing.assert_array_equal(m.triangles[0], (0, 1, 2))

    def test_degenerate_inputs_are_refused(self):
        with self.assertRaises(ValueError):
            TriMesh(np.array([[0.0, 0.0], [1.0, 0.0], [2.0, 0.0]]),
                    np.array([[0, 1, 2]]))
        with self.assertRaises(ValueError):
            TriMesh(np.array([[0.0, 0.0], [1.0, 0.0], [0.0, 1.0]]),
                    np.array([[0, 0, 1]]))
        with self.assertRaises(ValueError):
            TriMesh(np.array([[0.0, 0.0], [1.0, 0.0], [0.0, 1.0]]),
                    np.array([[0, 1, 3]]))

    def test_non_manifold_edge_is_refused(self):
        vertices = np.array([[0.0, 0.0], [1.0, 0.0], [0.5, 1.0],
                             [0.5, -1.0], [0.5, 2.0]])
        triangles = np.array([[0, 1, 2], [1, 0, 3], [0, 1, 4]])
        with self.assertRaises(ValueError) as ctx:
            TriMesh(vertices, triangles)
        self.assertIn("more than two", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
