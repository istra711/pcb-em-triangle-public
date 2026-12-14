"""Gate for the vertical tent self-term quadrature.

Runs against the closed-form static kernel, so no Sommerfeld table is built and
the test is fast.  The table is checked separately by
``tools/check_vertical_selftest.py``.

The point of this file is the failure mode it pins: the self-term integrand has
a ridge of width ``a`` along ``z = z'``, and a global Gauss rule over the whole
tent does *not* converge — it creeps as nodes are added.  A "converged" check
that compares the table against the analytic kernel at the same nodes cannot see
that, which is how the defect survived.
"""

from __future__ import annotations

import pathlib
import sys
import unittest

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))

from mom2d.greens.layered import MU0  # noqa: E402
from mom2d.units import EPS0  # noqa: E402
from mom2d.vertical import ZRooftop  # noqa: E402

H = 2e-3
A = 1e-4


def static_kernel(z1, z2):
    u = np.abs(z1 - z2)
    im = 2.0 * H - z1 - z2
    return (MU0 / (4 * np.pi) * (1 / np.hypot(A, u) + 1 / np.hypot(A, im)),
            1 / (4 * np.pi * EPS0) * (1 / np.hypot(A, u) - 1 / np.hypot(A, im)))


class TestVerticalSelfTerm(unittest.TestCase):
    def setUp(self):
        self.roof = ZRooftop(0.0, H, radius_m=A)
        self.ref_c, self.ref_s = self.roof.self_terms(kernel=static_kernel,
                                                      n_panels=32)

    def test_panels_converge(self):
        c, s = self.roof.self_terms(kernel=static_kernel, n_panels=16)
        self.assertLess(abs(c / self.ref_c - 1), 1e-6)
        self.assertLess(abs(s / self.ref_s - 1), 1e-6)

    def test_default_panels_are_converged(self):
        c, s = self.roof.self_terms(kernel=static_kernel)
        self.assertLess(abs(c / self.ref_c - 1), 1e-4,
                        f"default n_panels gave {c:.6e} vs {self.ref_c:.6e}")
        self.assertLess(abs(s / self.ref_s - 1), 1e-4,
                        f"default n_panels gave {s:.6e} vs {self.ref_s:.6e}")

    def test_single_panel_is_unresolved(self):
        """One panel misses the ridge by a large margin, not a small one."""
        c, s = self.roof.self_terms(kernel=static_kernel, n_panels=1)
        self.assertGreater(abs(c / self.ref_c - 1), 0.05)
        self.assertGreater(abs(s / self.ref_s - 1), 0.05)

    def test_radius_is_required(self):
        with self.assertRaises(ValueError):
            ZRooftop(0.0, H, radius_m=0.0)


if __name__ == "__main__":
    unittest.main()
