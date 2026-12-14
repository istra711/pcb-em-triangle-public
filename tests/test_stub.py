"""Gate 4: the shorted stripline stub is a shorted transmission line.

This is the structure the multilayer kernel exists for: a strip on L2 between
two ground planes, shorted at the far end through a via, fed at the near end by
a lumped port.  ``Z_in`` must be ``j Z0 tan(beta l)`` -- the analytic shorted
line -- with ``Z0`` the zero-thickness stripline formula, not a fit.

Measured: +j15.16 / +j37.42 / +j93.74 ohm against +j14.65 / +j35.73 / +j89.67 at
l = 10 / 20 / 30 mm, 1 GHz -- 3.5, 4.8, 4.5 %.  The residue is the one-cell
strip's edge profile and the short via's inductance, both of which the closed
form does not contain.
"""

from __future__ import annotations

import pathlib
import sys
import unittest

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tools"))

from check_stub import solve, stripline_z0          # noqa: E402

C0 = 299792458.0
CELL = 0.5e-3
B = 0.508e-3
H2 = 0.254e-3
EPS_R = 3.66
F = 1e9


class ShortedStub(unittest.TestCase):
    def _check(self, length):
        s11, z_in, size = solve(length, CELL, 1, B, H2, EPS_R, 0.05e-3, 2, F)
        z0 = stripline_z0(EPS_R, CELL, B)
        z_ref = 1j * z0 * np.tan(2.0 * np.pi * F * np.sqrt(EPS_R) / C0 * length)
        self.assertLess(abs(z_in.real), 1e-4,
                        "a lossless stub must be purely reactive")
        self.assertLess(abs(z_in - z_ref) / abs(z_ref), 0.07,
                        f"l = {length * 1e3:.1f} mm: {z_in} vs {z_ref}")
        self.assertEqual(np.sign(z_in.imag), np.sign(z_ref.imag))
        return size

    def test_ten_mm(self):
        self.assertGreater(self._check(10e-3), 10)

    def test_twenty_mm(self):
        self.assertGreater(self._check(20e-3), 30)


if __name__ == "__main__":
    unittest.main()
