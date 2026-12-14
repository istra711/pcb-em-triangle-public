"""Step 1 of ADR 0002: plane-referred admittances inside the substrate.

Scope, stated honestly: the two-point transfer (z != z') is **not** implemented
and is not tested here. What is implemented is the recursion it needs — the
one-sided admittances seen looking up and down from an arbitrary plane inside
layer 0 — plus the hard regression the ADR requires: at z = 0 it must reproduce
the existing interface kernel exactly.
"""

from __future__ import annotations

import math
import pathlib
import sys
import unittest

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))

from mom2d.greens.layered import LayeredGreen
from mom2d.stackup import Layer, Stackup
from mom2d.units import EPS0, MU0

F_HZ = 5e9


def single(eps_r: float = 4.3, t_m: float = 500e-6, bottom: str = "pec") -> LayeredGreen:
    return LayeredGreen(Stackup((Layer("s", t_m, eps_r=eps_r, tan_delta=0.0),)),
                        top="open", bottom=bottom, bottom_eps_r=1.0)


def two_layer() -> LayeredGreen:
    return LayeredGreen(Stackup((Layer("a", 150e-6, eps_r=4.3, tan_delta=0.0),
                                 Layer("b", 350e-6, eps_r=4.3, tan_delta=0.0))),
                        top="open", bottom="pec")


def k_values(eps_r: float) -> np.ndarray:
    k0 = 2.0 * math.pi * F_HZ * math.sqrt(MU0 * EPS0 * eps_r)
    return np.array([0.3 * k0, 0.9 * k0, 1.2 * k0, 2.5 * k0])


class TestReductionAtZero(unittest.TestCase):
    """The gate from the ADR: z = 0 must match the interface kernel exactly."""

    def _check(self, green: LayeredGreen, eps_r: float) -> None:
        kr = k_values(eps_r)
        old = green._reflections(kr, F_HZ)
        for kind in ("tm", "te"):
            r_up_old, r_dn_old = old[kind]
            r_up_new, r_dn_new = green.plane_reflections(kind, kr, F_HZ, 0.0)
            np.testing.assert_allclose(r_up_new, r_up_old, rtol=1e-12, atol=1e-12,
                                       err_msg=f"{kind} up")
            np.testing.assert_allclose(r_dn_new, r_dn_old, rtol=1e-12, atol=1e-12,
                                       err_msg=f"{kind} down")

    def test_single_layer_pec(self):
        self._check(single(), 4.3)

    def test_two_layers_pec(self):
        self._check(two_layer(), 4.3)

    def test_single_layer_open_bottom(self):
        self._check(single(bottom="open"), 4.3)

    def test_air_slab(self):
        self._check(single(eps_r=1.0), 1.0)


class TestPlaneBehaviour(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.green = two_layer()
        cls.kr = k_values(4.3)
        cls.t0 = 150e-6

    def test_up_is_independent_of_lower_layers(self):
        """Changing the stack below layer 0 must not move Y_up."""
        a = LayeredGreen(Stackup((Layer("a", self.t0, eps_r=4.3, tan_delta=0.0),
                                  Layer("b", 350e-6, eps_r=9.0, tan_delta=0.0))),
                         top="open", bottom="pec")
        b = LayeredGreen(Stackup((Layer("a", self.t0, eps_r=4.3, tan_delta=0.0),
                                  Layer("b", 350e-6, eps_r=2.0, tan_delta=0.0))),
                         top="open", bottom="pec")
        for kind in ("tm", "te"):
            up_a, _ = a.plane_admittances(kind, self.kr, F_HZ, 80e-6)
            up_b, _ = b.plane_admittances(kind, self.kr, F_HZ, 80e-6)
            np.testing.assert_allclose(up_a, up_b, rtol=1e-12, atol=1e-12)

    def test_down_transforms_consistently(self):
        """Y_dn(z1) must equal Y_dn(z2) transported back by (z2 - z1)."""
        eps_r = 4.3
        eps = EPS0 * eps_r
        k0 = 2.0 * math.pi * F_HZ * math.sqrt(MU0 * eps)
        self.green._omega = 2.0 * math.pi * F_HZ
        kz0 = self.green._kz(k0, self.kr)
        z1, z2 = 40e-6, 110e-6
        for kind in ("tm", "te"):
            y0 = self.green._admittance(kind, kz0, eps)
            _, dn1 = self.green.plane_admittances(kind, self.kr, F_HZ, z1)
            _, dn2 = self.green.plane_admittances(kind, self.kr, F_HZ, z2)
            t = np.tan(kz0 * (z2 - z1))
            back = y0 * (dn2 + 1j * y0 * t) / (y0 + 1j * dn2 * t)
            np.testing.assert_allclose(back, dn1, rtol=1e-10, atol=1e-10,
                                       err_msg=kind)

    def test_pec_bottom_gives_unit_reflection(self):
        green = single(t_m=500e-6, bottom="pec")
        kr = k_values(4.3)
        for kind in ("tm", "te"):
            _, r_dn = green.plane_reflections(kind, kr, F_HZ, 500e-6 * (1 - 1e-9))
            np.testing.assert_allclose(np.abs(r_dn), np.ones_like(kr), rtol=1e-6)

    def test_rejects_plane_outside_layer(self):
        with self.assertRaises(ValueError):
            self.green.plane_admittances("tm", self.kr, F_HZ, -1e-6)
        with self.assertRaises(ValueError):
            self.green.plane_admittances("tm", self.kr, F_HZ, 1e-3)

    def test_unknown_polarisation_rejected(self):
        with self.assertRaises(ValueError):
            self.green.plane_admittances("xx", self.kr, F_HZ, 10e-6)


class TestTwoPointTransfer(unittest.TestCase):
    """Step 1's three gates, with the outcome measured rather than assumed."""

    @classmethod
    def setUpClass(cls):
        cls.green = two_layer()
        cls.kr = k_values(4.3)

    def test_reduction_to_interface_kernel(self):
        """Gate 1: at z = z' the kernel is the validated interface form."""
        for k in self.kr:
            kr = np.array([complex(k)])
            kz = self.green._kz(self.green._k0(F_HZ), kr)[0]
            for z in (0.0, 40e-6, 90e-6):
                for kind, field in (("te", "GAxx"), ("tm", "Gq")):
                    got = getattr(self.green.spectral(k, z, z, F_HZ), field)
                    # Gq continues the scalar potential (phi, eps dphi/dz);
                    # GAxx is TE and keeps the field's variable.  ADR 0008.
                    r1, rd = self.green.plane_reflections(
                        kind, kr, F_HZ, z, scalar=(field == "Gq"))
                    want = (1 + r1[0]) * (1 + rd[0]) / (2j * kz * (1 - r1[0] * rd[0]))
                    want *= MU0 if field == "GAxx" else 1.0 / self.green._eps(F_HZ)[0]
                    np.testing.assert_allclose(got, want, rtol=1e-12, atol=1e-12)

    def test_reciprocity(self):
        """Gate 2: G(z,z') == G(z',z) for interior planes."""
        for k in self.kr:
            for z1, z2 in ((60e-6, 110e-6), (20e-6, 140e-6), (0.0, 50e-6)):
                a = self.green.spectral(k, z1, z2, F_HZ)
                b = self.green.spectral(k, z2, z1, F_HZ)
                np.testing.assert_allclose(a.GAxx, b.GAxx, rtol=1e-12, atol=1e-12)
                np.testing.assert_allclose(a.Gq, b.Gq, rtol=1e-12, atol=1e-12)

    def test_image_theory_homogeneous_slab(self):
        """Gate 3: eps_r = 1 over PEC is free space plus one image."""
        t = 500e-6
        air = LayeredGreen(Stackup((Layer("air", t, eps_r=1.0, tan_delta=0.0),)),
                           top="open", bottom="pec", top_eps_r=1.0)
        for k in self.kr:
            kr = np.array([complex(k)])
            kz = air._kz(air._k0(F_HZ), kr)[0]
            for z, zp in ((120e-6, 80e-6), (200e-6, 50e-6)):
                got = air.spectral(k, z, zp, F_HZ)
                want = ((np.exp(-1j * kz * abs(z - zp))
                         - np.exp(-1j * kz * (2 * t - z - zp))) / (2j * kz))
                np.testing.assert_allclose(got.GAxx, MU0 * want, rtol=1e-12, atol=1e-12)
                np.testing.assert_allclose(got.Gq, want / EPS0, rtol=1e-12, atol=1e-12)

    def test_vertical_kernel(self):
        """GAzz is the vertical-current kernel: in-phase image at a PEC."""
        t = 500e-6
        air = LayeredGreen(Stackup((Layer("air", t, eps_r=1.0, tan_delta=0.0),)),
                           top="open", bottom="pec", top_eps_r=1.0)
        for k in self.kr:
            kr = np.array([complex(k)])
            kz = air._kz(air._k0(F_HZ), kr)[0]
            for z, zp in ((120e-6, 80e-6), (200e-6, 50e-6)):
                got = air.spectral(k, z, zp, F_HZ).GAzz
                want = MU0 * (np.exp(-1j * kz * abs(z - zp))
                              + np.exp(-1j * kz * (2 * t - z - zp))) / (2j * kz)
                np.testing.assert_allclose(got, want, rtol=1e-12, atol=1e-12)

    def test_gazx_still_unimplemented(self):
        g = self.green.spectral(self.kr[0], 10e-6, 20e-6, F_HZ)
        self.assertTrue(np.isnan(g.GAzx.real))


class TestBatchedSpatial(unittest.TestCase):
    """The assembly entry point must agree with the reference path it replaced."""

    def test_matches_reference_path(self):
        green = LayeredGreen(
            Stackup((Layer("fr4", 200e-6, eps_r=4.3, tan_delta=0.02),)),
            top="open", bottom="pec", top_eps_r=1.0)
        rho = np.array([1e-5, 3e-5, 1e-4, 3e-4, 1e-3, 3e-3])
        ref_a, ref_q = green.spatial(rho, 0.0, 0.0, F_HZ)
        bat_a, bat_q = green.spatial_assembly(rho, 0.0, 0.0, F_HZ)
        np.testing.assert_allclose(bat_a, ref_a, rtol=1e-6, atol=0.0)
        # Gq keeps ~0.4% because the batched path rounds s_max up to a bucket.
        np.testing.assert_allclose(bat_q, ref_q, rtol=1e-2, atol=0.0)

    def test_j0_cumulative_matches_quadrature(self):
        """The analytic tail uses the Struve identity; check it against quad."""
        from scipy.integrate import quad
        from scipy.special import j0 as bessel_j0
        green = LayeredGreen(
            Stackup((Layer("air", 200e-6, eps_r=1.0, tan_delta=0.0),)),
            top="open", bottom="pec", top_eps_r=1.0)
        for K in (1.0, 10.0, 40.0, 360.0):
            exact, _ = quad(bessel_j0, 0.0, K, limit=2000)
            got = float(green._j0_cumulative(K)[0])
            np.testing.assert_allclose(got, exact, rtol=1e-9)

    def test_f_inf_limits(self):
        """TE must go to free space; TM to the interface reflection."""
        green = LayeredGreen(
            Stackup((Layer("fr4", 200e-6, eps_r=4.3, tan_delta=0.02),)),
            top="open", bottom="pec", top_eps_r=1.0)
        finf = green._f_inf(F_HZ)
        self.assertAlmostEqual(finf["te"].real, 1.0, places=6)
        expected = 1.0 + (4.3 - 1.0) / (4.3 + 1.0)
        self.assertAlmostEqual(finf["tm"].real, expected, places=2)

    def test_is_order_independent(self):
        """Batching buckets by range, so the result must not depend on order."""
        green = LayeredGreen(
            Stackup((Layer("fr4", 200e-6, eps_r=4.3, tan_delta=0.02),)),
            top="open", bottom="pec", top_eps_r=1.0)
        rho = np.array([3e-3, 1e-5, 1e-4, 3e-5])
        a, q = green.spatial_assembly(rho, 0.0, 0.0, F_HZ)
        b, qb = green.spatial_assembly(rho[::-1], 0.0, 0.0, F_HZ)
        np.testing.assert_allclose(a, b[::-1], rtol=1e-12, atol=0.0)
        np.testing.assert_allclose(q, qb[::-1], rtol=1e-12, atol=0.0)


class TestNestedInterfaceTable(unittest.TestCase):
    """The nested table used by `prepare` against the per-radius reference."""

    def test_nested_matches_per_radius_loop(self):
        green = LayeredGreen(
            Stackup((Layer("fr4", 254e-6, eps_r=3.66, tan_delta=0.0),)),
            top="open", bottom="pec", top_eps_r=1.0)
        rho = np.geomspace(25e-3 / 4000, 25e-3, 120)
        ref_a, ref_q = green.spatial(rho, 0.0, 0.0, 1e9)
        got_a, got_q = green._spatial_interface_nested(rho, 1e9)
        # Both kernels have interference nulls, so a pointwise rtol is not a
        # gate: normalise the largest absolute error by the kernel's own scale.
        self.assertLess(np.max(np.abs(got_a - ref_a)) / np.max(np.abs(ref_a)),
                        1e-9)
        # The nested grid changes the evanescent step from s_max/n_s to the
        # fixed _FAST_DS; measured 1.3e-4 of the kernel scale on Gq.
        self.assertLess(np.max(np.abs(got_q - ref_q)) / np.max(np.abs(ref_q)),
                        5e-4)


class TestInteriorSpatial(unittest.TestCase):
    """Spatial kernel for source and observer at interior planes (ADR 0004)."""

    def test_free_space_oracle(self):
        h = LayeredGreen(
            Stackup((Layer("air", 400e-6, eps_r=1.0, tan_delta=0.0),)),
            top="open", bottom="open", top_eps_r=1.0, bottom_eps_r=1.0)
        rho = np.array([1e-5, 1e-4, 1e-3])
        k0 = h._k0(F_HZ)
        for z, zp in ((100e-6, 300e-6), (50e-6, 50e-6), (10e-6, 380e-6)):
            R = np.hypot(rho, z - zp)
            ex = np.exp(-1j * k0 * R) / (4 * np.pi * R)
            ga, gq = h.spatial(rho, z, zp, F_HZ)
            np.testing.assert_allclose(ga, MU0 * ex, rtol=1e-12, atol=0.0)
            np.testing.assert_allclose(gq, ex / EPS0, rtol=1e-12, atol=0.0)

    def test_interior_reciprocity(self):
        green = LayeredGreen(
            Stackup((Layer("fr4", 200e-6, eps_r=4.3, tan_delta=0.02),)),
            top="open", bottom="pec", top_eps_r=1.0)
        rho = np.array([1e-4, 1e-3])
        for z1, z2 in ((40e-6, 150e-6), (10e-6, 190e-6)):
            a, _ = green.spatial(rho, z1, z2, F_HZ)
            b, _ = green.spatial(rho, z2, z1, F_HZ)
            np.testing.assert_allclose(a, b, rtol=1e-10, atol=0.0)

    def test_transfer_stable_at_large_kz(self):
        """The gate that was missing: double precision at kz*t ~ 40."""
        try:
            import mpmath as mp
        except ImportError:
            self.skipTest("mpmath not installed")
        mp.mp.dps = 60
        kz = -1j * 2.0e5
        t, z, zp = 2e-4, 6e-5, 1.4e-4
        got = LayeredGreen._transfer(0.3 + 0.1j, -1.0, kz, t, z, zp)

        kzm, tm = mp.mpc(0, -2.0e5), mp.mpf("2e-4")
        zm, zpm = mp.mpf("6e-5"), mp.mpf("1.4e-4")
        r1m, r2m = mp.mpc("0.3", "0.1"), mp.mpf(-1)
        d = abs(zm - zpm)
        rd0 = r2m * mp.e ** (-2j * kzm * tm)
        num = (mp.e ** (-1j * kzm * d)
               + r1m * mp.e ** (-1j * kzm * (zm + zpm))
               + r2m * mp.e ** (-1j * kzm * (2 * tm - zm - zpm))
               + r1m * r2m * mp.e ** (-1j * kzm * (2 * tm - d)))
        want = num / (2j * kzm * (1 - r1m * rd0))
        got_c, want_c = complex(got), complex(want)
        self.assertLess(abs(got_c - want_c) / abs(want_c), 1e-12)


class TestVerticalKernel(unittest.TestCase):
    """``GAzz`` / ``Gq`` against static image theory for a PEC at z = t."""

    def test_static_image_theory(self):
        """The image sits at ``2t - z - z'``, not ``z + z'``.

        An earlier scratch check used ``z + z'`` and reported a false 7%
        failure; the kernel was right. This is the permanent version.
        """
        h = 2e-3
        green = LayeredGreen(
            Stackup((Layer("air", h, eps_r=1.0, tan_delta=0.0),)),
            top="open", bottom="pec", top_eps_r=1.0)
        rho = np.array([1e-9])
        for z, zp in ((1.0e-3, 0.6e-3), (1.5e-3, 0.5e-3), (0.3e-3, 1.7e-3)):
            dz = abs(z - zp)
            im = 2.0 * h - z - zp
            want_a = MU0 / (4 * np.pi) * (1.0 / dz + 1.0 / im)
            want_q = (1.0 / (4 * np.pi * EPS0)) * (1.0 / dz - 1.0 / im)
            got_a = green.spatial_zz(rho, z, zp, 1e6)[0]
            _, got_q = green.spatial(rho, z, zp, 1e6)
            np.testing.assert_allclose(got_a, want_a, rtol=1e-4, atol=0.0)
            np.testing.assert_allclose(got_q[0], want_q, rtol=1e-8, atol=0.0)

    def test_vertical_image_is_in_phase(self):
        """At a PEC the vertical image adds while the charge image subtracts."""
        h = 2e-3
        green = LayeredGreen(
            Stackup((Layer("air", h, eps_r=1.0, tan_delta=0.0),)),
            top="open", bottom="pec", top_eps_r=1.0)
        z, zp = 1.0e-3, 0.6e-3
        free_a = MU0 / (4 * np.pi * abs(z - zp))
        got_a = float(green.spatial_zz(np.array([1e-9]), z, zp, 1e6)[0].real)
        self.assertGreater(got_a, free_a)


if __name__ == "__main__":
    unittest.main(verbosity=2)
