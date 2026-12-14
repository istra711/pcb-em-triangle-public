"""The multi-port port model: bundles, and the two conventions' contracts.

Only the parts that do not need an assembled block are checked here; the
physics gates live in `tools/check_multiport.py` (they need minutes of assembly).
"""

import os
import sys
import types
import unittest
from unittest import mock

import numpy as np

from mom2d.multiport import Port, PortMatrix


class PortTest(unittest.TestCase):
    def test_a_single_index_is_a_one_row_bundle(self):
        p = Port("P1", 7)
        self.assertEqual(p.olds, (7,))
        self.assertEqual(p.rows, 1)

    def test_a_bundle_keeps_its_rows(self):
        p = Port("P1", (3, 4, 5, 6))
        self.assertEqual(p.rows, 4)

    def test_an_empty_bundle_is_refused(self):
        with self.assertRaises(ValueError):
            Port("P1", ())

    def test_names_are_carried(self):
        self.assertEqual(Port("P2", (1,)).name, "P2")


class PortMatrixMetrics(unittest.TestCase):
    def _matrix(self, s):
        s = np.asarray(s, dtype=complex)
        return PortMatrix(1e9, 50.0, tuple(f"P{k + 1}" for k in range(len(s))),
                          s, np.zeros((1, s.shape[0]), dtype=complex),
                          np.zeros((1, s.shape[0]), dtype=complex))

    def test_passivity_uses_singular_values(self):
        # Column power is 0.81 in both columns, but the two columns are
        # correlated and sigma_max = 1.27: the network has gain.
        pm = self._matrix([[0.9, 0.9], [0.0, 0.0]])
        self.assertGreater(pm.passivity(), 0.2)
        self.assertLess(pm.passivity(), 0.3)

    def test_passive_lossy_network(self):
        pm = self._matrix([[0.5, 0.0], [0.0, 0.5]])
        self.assertEqual(pm.passivity(), 0.0)
        self.assertAlmostEqual(pm.unitarity(), 0.75)

    def test_lossless_network_is_unitary(self):
        pm = self._matrix([[0.0, 1.0], [1.0, 0.0]])
        self.assertEqual(pm.passivity(), 0.0)
        self.assertLess(pm.unitarity(), 1e-15)
        self.assertLess(pm.reciprocity(), 1e-15)

    def test_unitarity_sees_off_diagonal_power(self):
        # A non-reciprocal unitary matrix (circulator-like): columns have
        # unit power, but the full S^H S check is what proves unitarity.
        pm = self._matrix([[0.0, 0.0, 1.0],
                           [1.0, 0.0, 0.0],
                           [0.0, 1.0, 0.0]])
        self.assertEqual(pm.passivity(), 0.0)
        self.assertLess(pm.unitarity(), 1e-15)


class LuThreadsTest(unittest.TestCase):
    def test_explicit_thread_pin_wins(self):
        from mom2d import multiport

        with mock.patch.dict(os.environ, {"OPENBLAS_NUM_THREADS": "1"}):
            self.assertIsNone(multiport._lu_threads())

    def test_physical_cores_are_used(self):
        from mom2d import multiport

        fake = types.SimpleNamespace(
            cpu_count=lambda logical=True: 16 if logical else 8)
        env = {k: v for k, v in os.environ.items()
               if k != "OPENBLAS_NUM_THREADS"}
        with mock.patch.dict(os.environ, env, clear=True):
            with mock.patch.dict(sys.modules, {"psutil": fake}):
                self.assertEqual(multiport._lu_threads(), 8)

    def test_missing_psutil_is_a_no_op(self):
        from mom2d import multiport

        env = {k: v for k, v in os.environ.items()
               if k != "OPENBLAS_NUM_THREADS"}
        with mock.patch.dict(os.environ, env, clear=True):
            with mock.patch.dict(sys.modules, {"psutil": None}):
                self.assertIsNone(multiport._lu_threads())


if __name__ == "__main__":
    unittest.main()
