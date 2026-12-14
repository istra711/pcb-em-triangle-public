"""RWG and half-RWG invariants on a structured rectangle mesh.

The assembly is only meaningful if the basis is divergence-conforming and its
normal component across an interior edge is continuous.  These checks are
purely geometric, so they do not depend on the Green's function or quadrature.
"""

from __future__ import annotations

import pathlib
import sys
import unittest

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from mom2d.rwg import RWGSpace                       # noqa: E402
from mom2d.tri_meshgen import rectangle_mesh          # noqa: E402


def _problem():
    mesh = rectangle_mesh(0.0, 0.0, 2e-3, 1e-3, 0.5e-3)
    left = mesh.boundary_chain_at_x(0.0, 0.5e-3)
    right = mesh.boundary_chain_at_x(2e-3, 0.5e-3)
    terminals = [(0, int(e)) for e in left] + [(0, int(e)) for e in right]
    return mesh, RWGSpace([mesh], terminals), left, right


def _directed_edge(mesh, tri: int, edge: int):
    triangle = mesh.triangles[tri]
    k = int(np.nonzero(mesh.tri_edges[tri] == edge)[0][0])
    return (mesh.vertices[triangle[(k + 1) % 3]],
            mesh.vertices[triangle[(k + 2) % 3]])


class RWGInvariants(unittest.TestCase):
    def setUp(self):
        self.mesh, self.space, self.left, self.right = _problem()

    def test_counts_and_order(self):
        m, space = self.mesh, self.space
        interior = int(np.count_nonzero(m.edge_triangles[:, 1] >= 0))
        terminals = len(self.left) + len(self.right)
        self.assertEqual(interior, 18)
        self.assertEqual(terminals, 4)
        self.assertEqual(space.n_unknowns, interior + terminals)
        self.assertEqual(space.terminal_count(), terminals)
        for k in range(interior):
            self.assertFalse(space.basis(k).boundary)
        for k in range(interior, space.n_unknowns):
            self.assertTrue(space.basis(k).boundary)

    def test_scale_is_the_edge_length_and_indices_are_stable(self):
        m, space = self.mesh, self.space
        self.assertEqual(space.scale.shape, (space.n_unknowns,))
        for k, basis in enumerate(space.unknowns):
            self.assertAlmostEqual(space.scale[k],
                                   m.edge_lengths[basis.edge], places=15)
            self.assertEqual(space.edge_index(basis.mesh, basis.edge), k)
        open_edges = [e for e in m.boundary_edges
                      if e not in set(int(x) for x in np.concatenate(
                          (self.left, self.right)))]
        self.assertTrue(open_edges)
        self.assertIsNone(space.edge_index(0, int(open_edges[0])))

    def test_interior_normal_component_is_continuous_and_unity(self):
        m = self.mesh
        for basis in self.space.unknowns:
            if basis.boundary:
                continue
            p0, p1 = m.vertices[m.edges[basis.edge]]
            mid = 0.5 * (p0 + p1)
            d = p1 - p0
            n = np.array([d[1], -d[0]]) / np.hypot(*d)
            values = [coeff * float(np.dot(mid - m.vertices[opp], n))
                      for opp, coeff in zip(basis.opposite, basis.coeffs)]
            self.assertAlmostEqual(values[0], values[1], places=12)
            self.assertAlmostEqual(abs(values[0]), 1.0, places=12)

    def test_terminal_points_into_the_conductor(self):
        m = self.mesh
        for basis in self.space.unknowns:
            if not basis.boundary:
                continue
            p0, p1 = _directed_edge(m, basis.triangles[0], basis.edge)
            mid = 0.5 * (p0 + p1)
            d = p1 - p0
            # For a CCW triangle the interior is left of the directed edge,
            # so the right normal points out of the conductor.
            n_out = np.array([d[1], -d[0]]) / np.hypot(*d)
            value = basis.coeffs[0] * float(
                np.dot(mid - m.vertices[basis.opposite[0]], n_out))
            self.assertAlmostEqual(value, -1.0, places=12)

    def test_divergence_integrates_to_the_boundary_flux(self):
        m = self.mesh
        for basis in self.space.unknowns:
            total = 0.0
            for tri, div in zip(basis.triangles, basis.divs):
                total += div * float(m.triangle_areas[tri])
            if basis.boundary:
                self.assertAlmostEqual(total, -float(m.edge_lengths[basis.edge]),
                                        places=12)
            else:
                self.assertAlmostEqual(total, 0.0, places=12)

    def test_terminal_must_be_a_boundary_edge(self):
        interior = int(np.nonzero(self.mesh.edge_triangles[:, 1] >= 0)[0][0])
        with self.assertRaises(ValueError):
            RWGSpace([self.mesh], [(0, interior)])
        with self.assertRaises(ValueError):
            RWGSpace([self.mesh], [(1, 0)])
        with self.assertRaises(ValueError):
            RWGSpace([self.mesh], [(0, 10 ** 9)])

    def test_basis_shape_and_coefficients(self):
        m = self.mesh
        for basis in self.space.unknowns:
            if basis.boundary:
                self.assertEqual(len(basis.triangles), 1)
                self.assertEqual(len(basis.opposite), 1)
                self.assertEqual(len(basis.coeffs), 1)
                self.assertEqual(len(basis.divs), 1)
                area = m.triangle_areas[basis.triangles[0]]
                self.assertAlmostEqual(
                    basis.coeffs[0], -m.edge_lengths[basis.edge] / (2 * area),
                    places=12)
            else:
                self.assertEqual(len(basis.triangles), 2)
                self.assertEqual(len(basis.opposite), 2)
                self.assertEqual(len(basis.coeffs), 2)
                self.assertEqual(len(basis.divs), 2)


if __name__ == "__main__":
    unittest.main()
