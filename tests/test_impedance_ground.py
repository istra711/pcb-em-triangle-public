"""The impedance ground: Fresnel at normal incidence, and the two limits."""

from __future__ import annotations

import pathlib
import sys
import unittest

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))

from mom2d.greens.layered import LayeredGreen
from mom2d.stackup import Layer, Stackup
from mom2d.units import EPS0, MU0

EPS_R = 3.66
H = 0.254e-3


def green(bottom, z_s=None):
    return LayeredGreen(Stackup((Layer("d", H, eps_r=EPS_R),)), top="open",
                        bottom=bottom, top_eps_r=1.0, bottom_z_s=z_s)


class TestImpedanceGround(unittest.TestCase):
    def test_fresnel_at_normal_incidence(self):
        z_s = complex(0.5, 0.5)
        g = green("impedance", z_s)
        # at the bottom face (z_local = H) the plane reflection is the wall's
        _, r_dn = g.plane_reflections("tm", np.array([0.0]), 1e9, H)
        eta = np.sqrt(MU0 / (EPS0 * EPS_R))
        want = (z_s - eta) / (z_s + eta)
        self.assertAlmostEqual(abs(r_dn[0] - want), 0.0, places=12)

    def test_pec_limit(self):
        g = green("impedance", 1e-12 + 0j)
        _, r_dn = g.plane_reflections("tm", np.array([0.0]), 1e9, H)
        self.assertAlmostEqual(r_dn[0].real, -1.0, places=9)
        self.assertAlmostEqual(r_dn[0].imag, 0.0, places=9)

    def test_pmc_limit(self):
        # Z_s -> infinity is a magnetic wall, r = +1. It is *not* the radiating
        # open, which is a radiation condition, not a surface impedance.
        g = green("impedance", 1e12 + 0j)
        _, r_dn = g.plane_reflections("tm", np.array([0.0]), 1e9, H)
        self.assertAlmostEqual(r_dn[0].real, 1.0, places=9)
        self.assertAlmostEqual(r_dn[0].imag, 0.0, places=9)

    def test_needs_a_value(self):
        with self.assertRaises(ValueError):
            LayeredGreen(Stackup((Layer("d", H, eps_r=EPS_R),)), bottom="impedance")
        with self.assertRaises(ValueError):
            LayeredGreen(Stackup((Layer("d", H, eps_r=EPS_R),)), bottom="impedance",
                         bottom_z_s=0j)

    def test_small_loss_is_a_small_perturbation(self):
        # a tiny surface resistance must move the PEC reflection slightly, and
        # in the resistive direction (|r| < 1)
        g_pec = green("pec")
        g_loss = green("impedance", 1e-4 + 0j)
        _, r0 = g_pec.plane_reflections("tm", np.array([0.0]), 1e9, H)
        _, r1 = g_loss.plane_reflections("tm", np.array([0.0]), 1e9, H)
        self.assertLess(abs(r1[0]), abs(r0[0]) + 1e-12)
        self.assertGreater(abs(r1[0] - r0[0]), 1e-6)


if __name__ == "__main__":
    unittest.main()
