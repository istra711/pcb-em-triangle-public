"""Touchstone-file reading, S/Y conversion and interpolation."""

from __future__ import annotations

import pathlib
import sys
import tempfile
import unittest

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))

from mom2d.sparams import s_to_z, z_to_s
from mom2d.touchstone import (interpolate_s, is_passive,
                              read_touchstone_file, s_to_y)


def _write(tmp, name, text):
    p = pathlib.Path(tmp) / name
    p.write_text(text, encoding="ascii")
    return str(p)


class TestTouchstoneReader(unittest.TestCase):
    def test_s1p_ri_reference(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = _write(tmp, "a.s1p",
                       "# HZ S RI R 75\n1e9 0.2 0.3\n2e9 0.4 -0.1\n")
            f, s, z0 = read_touchstone_file(p)
        np.testing.assert_allclose(f, [1e9, 2e9])
        np.testing.assert_allclose(s[:, 0, 0], [0.2 + 0.3j, 0.4 - 0.1j])
        np.testing.assert_allclose(z0, [75.0])

    def test_s2p_order_21_and_12(self):
        # 21: S11 S21 S12 S22; 12: S11 S12 S21 S22
        with tempfile.TemporaryDirectory() as tmp:
            p21 = _write(tmp, "a.s2p",
                         "# HZ S RI R 50\n1e9 1 0 2 0 3 0 4 0\n")
            p12 = _write(tmp, "b.s2p",
                         "[Version] 2.0\n[Number of Ports] 2\n"
                         "[Two-Port Data Order] 12\n"
                         "# HZ S RI R 50\n1e9 1 0 2 0 3 0 4 0\n")
            _, s21, _ = read_touchstone_file(p21)
            _, s12, _ = read_touchstone_file(p12)
        self.assertEqual(s21[0, 0, 0], 1.0 + 0j)
        self.assertEqual(s21[0, 1, 0], 2.0 + 0j)
        self.assertEqual(s21[0, 0, 1], 3.0 + 0j)
        self.assertEqual(s21[0, 1, 1], 4.0 + 0j)
        self.assertEqual(s12[0, 1, 0], 3.0 + 0j)
        self.assertEqual(s12[0, 0, 1], 2.0 + 0j)

    def test_units_ma_db_and_y_parameter(self):
        with tempfile.TemporaryDirectory() as tmp:
            p_ma = _write(tmp, "a.s1p",
                          "# MHZ S MA R 50\n1000 0.5 90\n")
            p_db = _write(tmp, "b.s1p",
                          "# GHZ S DB R 50\n1 0 180\n")
            p_y = _write(tmp, "c.s1p",
                         "# HZ Y RI R 50\n1e9 0.02 0\n")
            f_ma, s_ma, _ = read_touchstone_file(p_ma)
            f_db, s_db, _ = read_touchstone_file(p_db)
            _, s_y, _ = read_touchstone_file(p_y)
        self.assertAlmostEqual(f_ma[0], 1e9)
        self.assertAlmostEqual(f_db[0], 1e9)
        self.assertAlmostEqual(s_ma[0, 0, 0], 0.5j)
        self.assertAlmostEqual(s_db[0, 0, 0], -1.0)
        self.assertAlmostEqual(s_y[0, 0, 0], 0.0, places=12)

    def test_per_port_reference(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = _write(tmp, "a.s2p",
                       "[Version] 2.0\n[Number of Ports] 2\n"
                       "[Reference] 50 100\n"
                       "# HZ S RI\n1e9 0 0 0 0 0 0 0 0\n")
            _, _, z0 = read_touchstone_file(p)
        np.testing.assert_allclose(z0, [50.0, 100.0])

    def test_interpolation_and_range(self):
        f = np.array([1e9, 2e9])
        s = np.array([[[0.0 + 0j]], [[1.0 + 1j]]])
        mid = interpolate_s(f, s, 1.5e9)
        self.assertAlmostEqual(mid[0, 0], 0.5 + 0.5j)
        with self.assertRaises(ValueError):
            interpolate_s(f, s, 3e9)

    def test_passivity_and_s_to_y(self):
        self.assertTrue(is_passive(np.array([[0.5 + 0j]])))
        self.assertFalse(is_passive(np.array([[2.0 + 0j]])))
        y = s_to_y(np.array([[0.0 + 0j]]), [50.0])
        self.assertAlmostEqual(y[0, 0], 1.0 / 50.0)
        s_series = np.array([[1.0 / 3.0 + 0j, 2.0 / 3.0 + 0j],
                             [2.0 / 3.0 + 0j, 1.0 / 3.0 + 0j]])
        y_series = s_to_y(s_series, [50.0, 50.0])
        expected = np.array([[0.02, -0.02], [-0.02, 0.02]])
        np.testing.assert_allclose(y_series, expected, atol=1e-12)
        # The series Z is singular (the common mode is open); the direct Y
        # above is the only well-defined form.
        z = s_to_z(s_series, [50.0, 50.0])
        self.assertLess(abs(np.linalg.det(z)), 1e-9)
        np.testing.assert_allclose(
            z_to_s(s_to_z(np.eye(2, dtype=complex) * 0.2, [50, 50]),
                   [50, 50]),
            np.eye(2) * 0.2, atol=1e-12)


if __name__ == "__main__":
    unittest.main()
