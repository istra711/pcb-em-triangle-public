"""`mu_r` in the layered kernel — the prerequisite for the dual Green's function.

Before ADR 0008 the kernel ignored `Layer.mu_r` and built every admittance with
`MU0`. For PCBs that is invisible (`mu_r = 1`), but duality maps
`(eps_r, mu_r) -> (mu_r, eps_r)`, so the magnetic-current Green's function needs
it. These tests pin the two ways `mu_r` enters: the wavenumber and the
impedance (hence the reflection).
"""

from __future__ import annotations

import pathlib
import sys
import unittest

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))

from mom2d.greens.layered import LayeredGreen
from mom2d.stackup import Layer, Stackup


def half_space(eps_r: float, mu_r: float):
    return LayeredGreen(Stackup((Layer("d", 1e-3, eps_r=eps_r, mu_r=mu_r),)),
                        top="open", bottom="open", top_eps_r=1.0,
                        bottom_eps_r=1.0, top_mu_r=1.0, bottom_mu_r=1.0)


class TestMuR(unittest.TestCase):
    def test_wavenumber_uses_mu(self):
        # k = omega sqrt(mu eps): (4,1) and (1,4) have the same k
        k_a = half_space(4.0, 1.0)._k0(1e9)
        k_b = half_space(1.0, 4.0)._k0(1e9)
        self.assertAlmostEqual(abs(k_a - k_b), 0.0, places=9)
        self.assertAlmostEqual(k_a.real / (2 * np.pi * 1e9 / 299792458.0), 2.0, places=12)

    def test_reflection_flips_with_mu(self):
        # normal incidence: r = (eta2 - eta1)/(eta2 + eta1), eta = eta0 sqrt(mu/eps)
        _, r_e = half_space(4.0, 1.0).plane_reflections("tm", np.array([0.0]), 1e9, 1e-3)
        _, r_m = half_space(1.0, 4.0).plane_reflections("tm", np.array([0.0]), 1e9, 1e-3)
        # layer -> air: r = (eta_air - eta_layer)/(eta_air + eta_layer)
        self.assertAlmostEqual(r_e[0].real, +1.0 / 3.0, places=10)   # eta_layer = eta0/2
        self.assertAlmostEqual(r_m[0].real, -1.0 / 3.0, places=10)   # eta_layer = 2 eta0

    def test_te_uses_the_same_impedance(self):
        # at normal incidence TE and TM share (eta2 - eta1)/(eta2 + eta1)
        _, r_te = half_space(1.0, 4.0).plane_reflections("te", np.array([0.0]), 1e9, 1e-3)
        self.assertAlmostEqual(r_te[0].real, -1.0 / 3.0, places=10)

    def test_rejects_bad_mu(self):
        with self.assertRaises(ValueError):
            LayeredGreen(Stackup((Layer("d", 1e-3),)), top_mu_r=0.0)


class TestDual(unittest.TestCase):
    """The dual stack: the magnetic-current Green's function (ADR 0008)."""

    def stack(self, eps_r=3.66, mu_r=1.0):
        return LayeredGreen(Stackup((Layer("d", 0.254e-3, eps_r=eps_r, mu_r=mu_r),)),
                            top="open", bottom="pec")

    def test_swaps_eps_and_mu(self):
        d = self.stack(3.66, 1.0).dual()
        layer = d.stackup.layers[0]
        self.assertAlmostEqual(layer.eps_r, 1.0)
        self.assertAlmostEqual(layer.mu_r, 3.66)

    def test_involution(self):
        g = self.stack(3.66, 2.5)
        back = g.dual().dual()
        layer = back.stackup.layers[0]
        self.assertAlmostEqual(layer.eps_r, 3.66)
        self.assertAlmostEqual(layer.mu_r, 2.5)

    def test_wavenumber_unchanged(self):
        # k = omega sqrt(mu eps) is symmetric under the swap
        g = self.stack(3.66, 1.0)
        self.assertAlmostEqual(abs(g._k0(1e9) - g.dual()._k0(1e9)), 0.0, places=9)

    def test_boundaries_are_preserved(self):
        g = self.stack()
        d = g.dual()
        self.assertEqual(d.top, g.top)
        self.assertEqual(d.bottom, g.bottom)

    def test_lossy_stack_refuses(self):
        g = LayeredGreen(Stackup((Layer("d", 1e-3, eps_r=4.0, tan_delta=0.02),)),
                         top="open", bottom="pec")
        with self.assertRaises(ValueError):
            g.dual()


if __name__ == "__main__":
    unittest.main()
