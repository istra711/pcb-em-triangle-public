"""The node merge: one via feeding a strip that is several rows wide.

A via in the middle of a 2-row strip cannot weld to *one* row, and it is not
"the via carries ``I``, each row carries ``I/ny``" either -- that imposes the
split instead of deriving it.  Kirchhoff at the junction says only

    I_v = w_0 I_row0 + w_1 I_row1 ,

so the transform needs one column per row (coefficient 1 on the row) with the
via row accumulating the weight.  The split then comes out of the solve.

The gate is an *independent* computation: solve the unconstrained 4-unknown
problem subject to the same constraint with a Lagrange multiplier and require
the merged answer to agree.  A fixed 1/n split, a wrong column ordering or a
dropped weight all fail.
"""

from __future__ import annotations

import pathlib
import sys
import unittest

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))

from mom2d.via_assembly import _merge_transform  # noqa: E402


class NodeMerge(unittest.TestCase):
    def setUp(self):
        # unknowns: 0, 1 = the two strip rows; 2 = an unrelated strip row;
        #           3 = the via.  Rows 0 and 1 are interchangeable.
        self.zh, self.zc = 10.0 + 1.0j, 2.0
        self.zv, self.zvv = 1.5, 40.0 - 5.0j
        self.z = np.array([
            [self.zh, self.zc, 0.0, self.zv],
            [self.zc, self.zh, 0.0, self.zv],
            [0.0, 0.0, 7.0, 0.0],
            [self.zv, self.zv, 0.0, self.zvv],
        ], dtype=complex)
        self.b = np.zeros(4, dtype=complex)
        self.b[3] = 1.0                      # 1 V at the via

    def _solved(self, weights=(1.0, 1.0)):
        t = _merge_transform(3, 1, {0: [(0, weights[0]), (1, weights[1])]})
        x = np.linalg.solve(t.conj().T @ self.z @ t, t.conj().T @ self.b)
        return t, t @ x

    def _lagrange(self, weights=(1.0, 1.0)):
        """The same constraint, solved independently with a multiplier."""
        # x_3 - w0 x_0 - w1 x_1 = 0
        c = np.array([-weights[0], -weights[1], 0.0, 1.0])
        a = np.zeros((5, 5), dtype=complex)
        a[:4, :4] = self.z
        a[:4, 4] = c
        a[4, :4] = c
        rhs = np.zeros(5, dtype=complex)
        rhs[:4] = self.b
        return np.linalg.solve(a, rhs)[:4]

    def test_transform_shape(self):
        t = _merge_transform(3, 1, {0: [(0, 1.0), (1, 1.0)]})
        # 4 unknowns, one constraint -> 3
        self.assertEqual(t.shape, (4, 3))
        dense = t.toarray() if hasattr(t, "toarray") else t
        cols = {tuple(np.nonzero(dense[:, c])[0]) for c in range(3)}
        self.assertIn((0, 3), cols)
        self.assertIn((1, 3), cols)
        self.assertIn((2,), cols)

    def test_matches_the_lagrange_multiplier_solution(self):
        _, x = self._solved()
        ref = self._lagrange()
        self.assertLess(abs(x - ref).max(), 1e-12)

    def test_symmetric_rows_split_equally_and_kirchhoff_holds(self):
        _, x = self._solved()
        self.assertAlmostEqual(abs(x[0] - x[1]), 0.0, places=12)
        self.assertAlmostEqual(abs(x[3] - (x[0] + x[1])), 0.0, places=12)

    def test_a_fixed_half_split_would_be_a_different_answer(self):
        """Why this is not the 1/n split: the rows are NOT interchangeable here."""
        self.z[0, 0] = 30.0 + 1.0j        # one row much stiffer
        _, x = self._solved()
        self.assertGreater(abs(x[0] - x[1]), 1e-3)
        self.assertLess(abs(x - self._lagrange()).max(), 1e-12)

    def test_plain_weld_still_accepted(self):
        t = _merge_transform(3, 1, {0: 2})
        self.assertEqual(t.shape, (4, 3))
        self.assertAlmostEqual(t[2, 2], 1.0)
        self.assertAlmostEqual(t[3, 2], 1.0)

    def test_two_verticals_on_one_row_is_rejected(self):
        with self.assertRaises(ValueError):
            _merge_transform(3, 2, {0: 2, 1: 2})

    def test_a_multi_filament_via_may_share_the_node(self):
        """A via body: each filament keeps its column; the node is their sum."""
        t = _merge_transform(2, 2, {0: [(0, 1.0)], 1: [(0, 1.0)]},
                             allow_shared_h=True)
        self.assertEqual(t.shape, (4, 3))
        d = t.toarray()
        # columns: unmerged horizontal 1, filament 0, filament 1
        np.testing.assert_allclose(d[0], [0.0, 1.0, 1.0])
        np.testing.assert_allclose(d[1], [1.0, 0.0, 0.0])
        np.testing.assert_allclose(d[2], [0.0, 1.0, 0.0])
        np.testing.assert_allclose(d[3], [0.0, 0.0, 1.0])


if __name__ == "__main__":
    unittest.main()
