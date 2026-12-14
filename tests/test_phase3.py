"""Gate 3 tests: layered-media Green's function."""

from __future__ import annotations

import math
import pathlib
import sys
import unittest

import numpy as np
from scipy.optimize import minimize_scalar

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))

from mom2d.greens.free_space import FreeSpaceGreen
from mom2d.greens.layered import LayeredGreen
from mom2d.greens.pec_ground import PecGroundGreen
from mom2d.stackup import Layer, Stackup
from mom2d.units import EPS0, MU0

F = 10e9
K0 = 2 * math.pi * F * math.sqrt(MU0 * EPS0)


def matched_stack(eps_r, n=3, tan_delta=0.02):
    return Stackup(tuple(Layer(f"L{i}", 100e-6, eps_r=eps_r, tan_delta=tan_delta)
                         for i in range(n)))


class TestSpectralLimits(unittest.TestCase):
    def test_matched_stack_equals_free_space(self):
        stack = matched_stack(4.3, 3, tan_delta=0.0)
        layered = LayeredGreen(stack, top="open", bottom="open",
                               top_eps_r=4.3, bottom_eps_r=4.3)
        free = FreeSpaceGreen(eps_r=4.3, tan_delta=0.0)
        for k_rho in (1.0, 50.0, 500.0 + 10j):
            a = layered.spectral(k_rho, 0.0, 0.0, F)
            b = free.spectral(k_rho, 0.0, 0.0, F)
            self.assertLess(abs(a.GAxx - b.GAxx) / abs(b.GAxx), 1e-12)
            self.assertLess(abs(a.Gq - b.Gq) / abs(b.Gq), 1e-12)

    def test_single_air_layer_equals_free_space(self):
        layered = LayeredGreen(Stackup((Layer("air", 1e-3, eps_r=1.0),)),
                               top="open", bottom="open")
        free = FreeSpaceGreen(eps_r=1.0)
        for k_rho in (5.0, 200.0, 900.0 + 5j):
            a = layered.spectral(k_rho, 0.0, 0.0, F)
            b = free.spectral(k_rho, 0.0, 0.0, F)
            self.assertLess(abs(a.GAxx - b.GAxx) / abs(b.GAxx), 1e-12)

    def test_air_over_pec_equals_image_formula(self):
        h = 2e-3
        layered = LayeredGreen(Stackup((Layer("air", h, eps_r=1.0),)),
                               top="open", bottom="pec")
        for k_rho in (10.0, 200.0, 800.0 + 20j):
            got = layered.spectral(k_rho, 0.0, 0.0, F).GAxx / MU0
            kz = np.sqrt(K0 ** 2 - k_rho ** 2)
            if kz.imag > 0:
                kz = -kz
            want = (1.0 - np.exp(-2j * kz * h)) / (2j * kz)
            self.assertLess(abs(got - want) / abs(want), 1e-12)

    def test_layer_split_does_not_change_the_kernel(self):
        a = LayeredGreen(Stackup((Layer("one", 400e-6, eps_r=4.3, tan_delta=0.02),)), bottom="pec")
        b = LayeredGreen(Stackup((Layer("a", 150e-6, eps_r=4.3, tan_delta=0.02),
                                  Layer("b", 250e-6, eps_r=4.3, tan_delta=0.02))), bottom="pec")
        for k_rho in (20.0, 300.0, 700.0 + 15j):
            ga = a.spectral(k_rho, 0.0, 0.0, F).GAxx
            gb = b.spectral(k_rho, 0.0, 0.0, F).GAxx
            self.assertLess(abs(ga - gb) / abs(ga), 1e-10)


class TestSpatial(unittest.TestCase):
    def test_matches_analytic_image_kernel(self):
        h = 2e-3
        layered = LayeredGreen(Stackup((Layer("air", h, eps_r=1.0),)),
                               top="open", bottom="pec")
        image = PecGroundGreen(height_m=h)
        for rho in (1e-3, 5e-3, 2e-2):
            ga_l, gq_l = layered.spatial(np.array([rho]), 0.0, 0.0, F)
            ga_i, gq_i = image.spatial(np.array([rho]), h, h, F)
            self.assertLess(abs(ga_l[0] - ga_i[0]) / abs(ga_i[0]), 1e-5)
            self.assertLess(abs(gq_l[0] - gq_i[0]) / abs(gq_i[0]), 1e-5)

    def test_matches_free_space_when_matched(self):
        layered = LayeredGreen(matched_stack(1.0, 2, tan_delta=0.0), top="open", bottom="open")
        free = FreeSpaceGreen(eps_r=1.0)
        rho = np.array([1e-3, 5e-3, 2e-2])
        np.testing.assert_allclose(layered.spatial(rho, 0.0, 0.0, F)[0],
                                   free.spatial(rho, 0.0, 0.0, F)[0], rtol=1e-9)

    def test_thin_layer_is_stable(self):
        layered = LayeredGreen(Stackup((Layer("solder", 25e-6, eps_r=3.5, tan_delta=0.02),
                                        Layer("core", 500e-6, eps_r=4.3, tan_delta=0.02))),
                               top="open", bottom="pec")
        ga, gq = layered.spatial(np.array([1e-3, 5e-3]), 0.0, 0.0, F)
        self.assertTrue(np.all(np.isfinite(ga)))
        self.assertTrue(np.all(np.isfinite(gq)))
        self.assertTrue(np.all(np.abs(ga) > 0.0))


class TestSurfaceWave(unittest.TestCase):
    EPS_R = 4.0
    H = 1e-3

    @classmethod
    def setUpClass(cls):
        cls.layered = LayeredGreen(Stackup((Layer("slab", cls.H, eps_r=cls.EPS_R, tan_delta=0.0),)),
                                   top="open", bottom="pec")

    def _transcendental(self, beta):
        u2 = self.EPS_R * K0 ** 2 - beta ** 2
        if u2 <= 0.0:
            return np.nan
        u = math.sqrt(u2)
        w = math.sqrt(max(beta ** 2 - K0 ** 2, 0.0))
        return u * math.tan(u * self.H) - self.EPS_R * w

    def _analytic_root(self):
        from scipy.optimize import brentq

        xs = np.linspace(K0 * 1.0001, math.sqrt(self.EPS_R) * K0 * 0.9999, 2001)
        ys = np.array([self._transcendental(x) for x in xs])
        for i in range(len(xs) - 1):
            if np.isfinite(ys[i]) and np.isfinite(ys[i + 1]) and ys[i] * ys[i + 1] < 0.0:
                return brentq(self._transcendental, xs[i], xs[i + 1])
        self.fail("TM0 root not bracketed")

    def _numeric_pole(self):
        lo, hi = K0 * 1.0001, math.sqrt(self.EPS_R) * K0 * 0.9999
        ks = np.linspace(lo, hi, 4001)

        def residual(beta):
            r = self.layered._reflections(np.array([beta]), F)["tm"]
            return abs(1.0 - r[0][0] * r[1][0])

        i = int(np.argmin([residual(k) for k in ks]))
        out = minimize_scalar(residual, bracket=(ks[max(i - 2, 0)], ks[i], ks[min(i + 2, len(ks) - 1)]),
                              method="brent", options={"xtol": 1e-12})
        return float(out.x)

    def test_tm0_pole_matches_transcendental_root(self):
        beta_a = self._analytic_root()
        beta_n = self._numeric_pole()
        self.assertLess(abs(beta_a - beta_n) / beta_a, 1e-6)

    def test_pole_is_above_the_light_line(self):
        beta_n = self._numeric_pole()
        self.assertGreater(beta_n / K0, 1.0)
        self.assertLess(beta_n / K0, math.sqrt(self.EPS_R))


if __name__ == "__main__":
    unittest.main(verbosity=2)
