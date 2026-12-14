"""The lumped port is one resistor across the strip, not one per row.

``Z0 * u u^T`` and the superseded diagonal ``n * Z0`` agree exactly when the
port current is uniform -- which is why a one-row port cannot tell them apart --
and differ once the mode is edge-peaked.  Measured on the 6-row 4-port, the
rank-one load leaves the row currents free (max/min 4.5) where the diagonal
forces them equal (1.03), and leaves the S-matrix unchanged to four digits.
That is the point of the test: the load must be rank one, and the readout must
not depend on the split.
"""

from __future__ import annotations

import pathlib
import sys

import numpy as np
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))

from mom2d.multiport import (Port, _add_load, _drive, _port_vectors,  # noqa: E402
                             s_matrix)
from mom2d.via_assembly import BlockSystem              # noqa: E402


def _block(diag):
    n = len(diag)
    return BlockSystem(z=np.diag(np.asarray(diag, dtype=complex)),
                       transform=np.eye(n), scale=np.ones(n),
                       n_horizontal=n, n_vertical=0)


class DifferentialPort(unittest.TestCase):
    def test_negative_olds_make_a_difference_vector_and_drive(self):
        """A local-ground port is one port between strip and ground pad."""
        b = BlockSystem(z=None, transform=np.eye(4), scale=np.ones(4),
                        n_horizontal=4, n_vertical=0,
                        transform_is_identity=True)
        p = Port("g", (0,), horizontal=True, negative_olds=(1,))
        u = _port_vectors(b, [p])[0]
        np.testing.assert_allclose(u, [1.0, -1.0, 0.0, 0.0])
        drive = _drive(b, p.olds, p.horizontal, p.negative_olds)
        np.testing.assert_allclose(drive, [1.0, -1.0, 0.0, 0.0])


class RankOneLoad(unittest.TestCase):
    def test_agrees_with_the_diagonal_on_a_uniform_current(self):
        u = np.array([1.0, 1.0, 0.0, 0.0], dtype=complex)
        rank1 = _add_load(np.zeros((4, 4), dtype=complex), u,
                          Port("A", (0, 1), horizontal=True), 50.0)
        diag = _add_load(np.zeros((4, 4), dtype=complex), u,
                         Port("A", (0, 1), horizontal=True, load="diagonal"),
                         50.0)
        x = np.array([0.3, 0.3, 0.0, 0.0], dtype=complex)
        np.testing.assert_allclose(rank1 @ x, diag @ x)

    def test_differ_on_a_non_uniform_current_and_keep_the_voltage_common(self):
        u = np.array([1.0, 1.0, 0.0, 0.0], dtype=complex)
        rank1 = _add_load(np.zeros((4, 4), dtype=complex), u,
                          Port("A", (0, 1), horizontal=True), 50.0)
        diag = _add_load(np.zeros((4, 4), dtype=complex), u,
                         Port("A", (0, 1), horizontal=True, load="diagonal"),
                         50.0)
        x = np.array([0.5, 0.1, 0.0, 0.0], dtype=complex)
        self.assertGreater(abs((rank1 @ x)[0] - (diag @ x)[0]), 1.0)
        v = rank1 @ x
        self.assertAlmostEqual(v[0], v[1])      # one common port voltage
        self.assertNotAlmostEqual((diag @ x)[0], (diag @ x)[1])

    def test_one_row_port_is_unchanged(self):
        b = _block([2.0, 5.0])
        a = s_matrix(b, [Port("A", (0,), horizontal=True),
                         Port("B", (1,), horizontal=True)], z0=50.0)
        d = s_matrix(b, [Port("A", (0,), horizontal=True, load="diagonal"),
                         Port("B", (1,), horizontal=True, load="diagonal")],
                     z0=50.0)
        self.assertLess(float(np.abs(a.s - d.s).max()), 1e-12)

    def test_unknown_load_is_rejected(self):
        with self.assertRaises(ValueError):
            Port("A", (0,), load="floating")

    def test_node_merged_via_acts_on_the_sum_of_the_rows(self):
        # One vertical welded to four strip rows: the Kirchhoff node
        # I_v = sum_k I_hk, one new unknown per row (see _merge_transform).
        n_h, n_v = 4, 1
        t = np.zeros((n_h + n_v, n_h))
        for k in range(n_h):
            t[k, k] = 1.0
            t[n_h, k] = 1.0
        b = BlockSystem(z=None, transform=t, scale=np.ones(n_h + n_v),
                        n_horizontal=n_h, n_vertical=n_v,
                        merges={0: [(k, 1.0) for k in range(n_h)]})
        u = _port_vectors(b, [Port("P", (0,))])[0]
        self.assertEqual(u.size, n_h)
        np.testing.assert_allclose(u, np.ones(n_h))
        # the rank-one load gives every row the same voltage, and the port
        # current is the sum -- not one row's current
        load = _add_load(np.zeros((n_h, n_h), dtype=complex), u,
                         Port("P", (0,)), 50.0)
        x = np.array([0.1, 0.2, 0.3, 0.4], dtype=complex)
        v = load @ x
        np.testing.assert_allclose(v, np.full(n_h, 50.0 * x.sum()))

    def test_multi_row_port_is_reciprocal_and_passive(self):
        # Two coupled rows per port, purely reactive so the Thevenin S-matrix
        # must be symmetric and unitary.
        z = 1j * np.array([[2.0, 0.5, 0.0, 0.0],
                           [0.5, 2.0, 0.0, 0.0],
                           [0.0, 0.0, 2.0, 0.5],
                           [0.0, 0.0, 0.5, 2.0]], dtype=complex)
        b = BlockSystem(z=z, transform=np.eye(4), scale=np.ones(4),
                        n_horizontal=4, n_vertical=0)
        pm = s_matrix(b, [Port("A", (0, 1), horizontal=True),
                          Port("B", (2, 3), horizontal=True)], z0=50.0)
        self.assertLess(pm.reciprocity(), 1e-12)
        self.assertLess(pm.passivity(), 1e-12)
        self.assertLess(pm.unitarity(), 1e-12)


if __name__ == "__main__":
    unittest.main()
