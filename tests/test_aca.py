"""ACA compression and the block H-matrix algebra.

These tests do not touch the triangle assembly.  They pin the two properties
the assembly will rely on: ACA reproduces a low-rank or smooth block from rows
and columns alone, and the block matrix's matvec/solve agree with the dense
matrix it represents.
"""

from __future__ import annotations

import pathlib
import sys
import unittest

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from mom2d.aca import (                              # noqa: E402
    ACAApproximation, ClusterNode, HMatrix, HMatrixSolver, aca, admissible,
    build_cluster_tree, cluster_partition,
)
from mom2d.greens.free_space import FreeSpaceGreen    # noqa: E402
from mom2d.rwg import RWGSpace                        # noqa: E402
from mom2d.tri_assembly import assemble_triangle      # noqa: E402
from mom2d.tri_meshgen import rectangle_mesh          # noqa: E402


def _accessors(a):
    a = np.asarray(a, dtype=complex)
    return (lambda i: a[i, :].copy()), (lambda j: a[:, j].copy())


class ACATests(unittest.TestCase):
    def test_recovers_a_low_rank_matrix(self):
        rng = np.random.default_rng(4)
        u0 = rng.normal(size=(60, 3)) + 1j * rng.normal(size=(60, 3))
        v0 = rng.normal(size=(50, 3)) + 1j * rng.normal(size=(50, 3))
        a = u0 @ v0.T
        row, col = _accessors(a)
        approx = aca(row, col, 60, 50, tol=1e-12, max_rank=10)
        self.assertLessEqual(approx.rank, 3)
        rel = np.linalg.norm(a - approx.reconstruct()) / np.linalg.norm(a)
        self.assertLess(rel, 1e-10)

    def test_smooth_kernel_is_compressed(self):
        # A far block: the two point sets are separated, so 1/(1+r) is smooth
        # across the whole block.  This is the case ACA will be used for.
        x = np.linspace(0.0, 1.0, 120)
        y = np.linspace(2.0, 3.0, 120)
        a = 1.0 / (1.0 + np.abs(x[:, None] - y[None, :]))
        row, col = _accessors(a)
        approx = aca(row, col, 120, 120, tol=1e-8, max_rank=40)
        rel = np.linalg.norm(a - approx.reconstruct()) / np.linalg.norm(a)
        self.assertLess(rel, 1e-6)
        self.assertLess(approx.rank, 40)
        self.assertLess(approx.rank * 2 * 120, 120 * 120)

    def test_gaussian_block_is_compressed(self):
        x = np.linspace(-1.0, 1.0, 100)
        a = np.exp(-(x[:, None] - x[None, :]) ** 2)
        row, col = _accessors(a)
        approx = aca(row, col, 100, 100, tol=1e-8, max_rank=30)
        rel = np.linalg.norm(a - approx.reconstruct()) / np.linalg.norm(a)
        self.assertLess(rel, 1e-6)
        self.assertLess(approx.rank, 30)

    def test_zero_block_has_rank_zero(self):
        row, col = _accessors(np.zeros((7, 5), dtype=complex))
        approx = aca(row, col, 7, 5, tol=1e-8)
        self.assertEqual(approx.rank, 0)
        self.assertEqual(approx.reconstruct().shape, (7, 5))
        self.assertFalse(np.any(approx.reconstruct()))

    def test_matvec_uses_the_transpose_not_the_conjugate(self):
        u = np.array([[1.0 + 1j], [2.0 - 1j]])
        v = np.array([[3.0 + 2j], [4.0 - 1j]])
        approx = ACAApproximation(u=u, v=v, rows=np.array([0]),
                                  cols=np.array([0]))
        x = np.array([5.0 + 1j, 6.0 - 2j])
        expected = (u @ v.T) @ x
        np.testing.assert_allclose(approx.matvec(x), expected, atol=1e-14)


class HMatrixTests(unittest.TestCase):
    def _partitioned_matrix(self, n=24, rank=2):
        rng = np.random.default_rng(7)
        parts = [slice(0, 8), slice(8, 16), slice(16, 24)]
        a = np.zeros((n, n), dtype=complex)
        h = HMatrix(n)
        for p in parts:
            block = (4.0 * np.eye(8)
                     + 0.5 * (rng.normal(size=(8, 8))
                              + 1j * rng.normal(size=(8, 8))))
            a[p, p] = block
            h.add_dense(p, p, block)
        for ri, rows in enumerate(parts):
            for cj, cols in enumerate(parts):
                if ri == cj:
                    continue
                u = (rng.normal(size=(8, rank))
                     + 1j * rng.normal(size=(8, rank)))
                v = (rng.normal(size=(8, rank))
                     + 1j * rng.normal(size=(8, rank)))
                a[rows, cols] = 0.1 * (u @ v.T)
                h.add_low_rank(rows, cols,
                               ACAApproximation(u=0.1 * u, v=v,
                                                rows=np.arange(rank),
                                                cols=np.arange(rank)))
        return a, h

    def test_to_dense_and_matvec(self):
        a, h = self._partitioned_matrix()
        np.testing.assert_allclose(h.to_dense(), a, atol=1e-14)
        x = np.arange(1, 25, dtype=float) + 0.5j
        np.testing.assert_allclose(h.matvec(x), a @ x, atol=1e-12)
        self.assertLess(h.storage, a.size)

    def test_solve_matches_dense(self):
        a, h = self._partitioned_matrix()
        b = np.arange(1, 25, dtype=float) - 0.25j
        x = h.solve(b, tol=1e-10)
        np.testing.assert_allclose(a @ x, b, atol=1e-8)

    def test_block_shape_is_checked(self):
        h = HMatrix(10)
        with self.assertRaises(ValueError):
            h.add_dense(slice(0, 4), slice(0, 4), np.zeros((3, 4)))

    def test_ilu_preconditioner_inverts_the_matrix(self):
        a, h = self._partitioned_matrix()
        preconditioner = h.preconditioner("ilu")
        self.assertIsNotNone(preconditioner)
        x = np.arange(1, 25, dtype=float) + 0.5j
        np.testing.assert_allclose(preconditioner.matvec(a @ x), x,
                                   atol=1e-10)

    def test_ilu_reduces_gmres_iterations(self):
        _, h = self._partitioned_matrix()
        b = np.arange(1, 25, dtype=float) - 0.25j
        block = HMatrixSolver(h, tol=1e-10, maxiter=100, restart=24,
                              preconditioner="block_jacobi")
        ilu = HMatrixSolver(h, tol=1e-10, maxiter=100, restart=24,
                            preconditioner="ilu")
        block.solve(b)
        ilu.solve(b)
        self.assertLess(ilu.last_iterations, block.last_iterations)
        self.assertLessEqual(ilu.last_iterations, 2)

    def test_ilu_without_blocks_returns_none(self):
        self.assertIsNone(HMatrix(4).preconditioner("ilu"))


class ClusterTests(unittest.TestCase):
    def test_partition_covers_every_index_once(self):
        rng = np.random.default_rng(11)
        points = rng.normal(size=(100, 2))
        leaves = cluster_partition(points, leaf_size=8)
        seen = np.concatenate(leaves)
        self.assertEqual(len(seen), 100)
        self.assertEqual(sorted(seen.tolist()), list(range(100)))
        self.assertTrue(all(len(leaf) <= 8 for leaf in leaves))
        self.assertGreater(len(leaves), 1)

    def test_empty_input(self):
        self.assertEqual(cluster_partition(np.empty((0, 2)), leaf_size=4), [])

    def test_tree_is_contiguous_balanced_and_spatially_consistent(self):
        rng = np.random.default_rng(13)
        points = rng.normal(size=(203, 2))
        root, order = build_cluster_tree(points, leaf_size=8)
        self.assertEqual(sorted(order.tolist()), list(range(203)))
        self.assertEqual((root.start, root.stop), (0, 203))
        leaves = []

        def walk(node):
            if node.is_leaf:
                leaves.append(node)
                return 1
            self.assertEqual(node.left.start, node.start)
            self.assertEqual(node.left.stop, node.right.start)
            self.assertEqual(node.right.stop, node.stop)
            left_depth = walk(node.left)
            right_depth = walk(node.right)
            self.assertLessEqual(abs(left_depth - right_depth), 1)
            return 1 + max(left_depth, right_depth)

        self.assertGreater(walk(root), 1)
        self.assertTrue(all(node.size <= 8 for node in leaves))
        for node in leaves:
            local = points[order[node.start:node.stop]]
            np.testing.assert_allclose(node.center, local.mean(axis=0))
            self.assertAlmostEqual(
                node.radius,
                float(np.max(np.linalg.norm(local - node.center, axis=1))))

    def test_strong_admissibility(self):
        a = ClusterNode(0, 2, np.array([0.0, 0.0]), 0.5)
        far = ClusterNode(2, 4, np.array([10.0, 0.0]), 0.5)
        touching = ClusterNode(4, 6, np.array([0.9, 0.0]), 0.5)
        self.assertTrue(admissible(a, far))
        self.assertFalse(admissible(a, touching))
        self.assertFalse(admissible(a, a))
        with self.assertRaises(ValueError):
            admissible(a, far, eta=-0.1)


class TriangleKernelTests(unittest.TestCase):
    def test_far_cross_block_is_low_rank(self):
        left_mesh = rectangle_mesh(0.0, 0.0, 5e-3, 1e-3, 0.5e-3)
        right_mesh = rectangle_mesh(10e-3, 0.0, 15e-3, 1e-3, 0.5e-3)
        space = RWGSpace([left_mesh, right_mesh], terminals=())
        result = assemble_triangle(space, FreeSpaceGreen(), 1e9,
                                   layer_z_m={0: 0.0})
        left = np.array([k for k, b in enumerate(space.unknowns)
                         if b.mesh == 0])
        right = np.array([k for k, b in enumerate(space.unknowns)
                          if b.mesh == 1])
        block = result.block.z[np.ix_(left, right)]
        approx = aca(lambda i: block[i, :], lambda j: block[:, j],
                     block.shape[0], block.shape[1], tol=1e-8,
                     max_rank=40)
        rel = (np.linalg.norm(block - approx.reconstruct())
               / np.linalg.norm(block))
        self.assertLess(rel, 1e-6)
        self.assertLess(approx.rank, 40)
        self.assertLess(approx.rank * (left.size + right.size),
                        block.size)


if __name__ == "__main__":
    unittest.main()
