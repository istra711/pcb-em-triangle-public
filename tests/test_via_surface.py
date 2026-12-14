"""The surface-via kernel: static ring average and its two limits.

The kernel is the only piece implemented so far (the sleeve matrix and the
layered excess are the next step), so the tests pin exactly what exists:
the elliptic-integral average agrees with a direct azimuthal quadrature, and
it tends to the thin-wire ``1/(4 pi d)`` as the radius shrinks.
"""
from __future__ import annotations

import pathlib
import sys
import unittest

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))

from mom2d.transition import _chain  # noqa: E402
from mom2d.units import EPS0, MU0  # noqa: E402
from mom2d.vertical import ZSegment  # noqa: E402
from mom2d.via_assembly import assemble_vertical  # noqa: E402
from mom2d.via_surface import (  # noqa: E402
    ring_average_dynamic, ring_average_dynamic_general,
    ring_average_numeric, ring_average_static, sleeve_free_space_matrix,
    sleeve_self_static, surface_gq_kernel, thin_wire_limit)


class _MockGreen:
    """Free-space vertical kernel: the excess in ``surface_gq_kernel`` is 0."""

    def __init__(self, eps):
        self.eps = eps

    def vertical_kernel_rho(self, rho, z1, z2, f):
        rho = np.asarray(rho, dtype=float).reshape(-1, 1)
        r = np.sqrt(rho ** 2 + (z1 - z2) ** 2)
        g = 1.0 / (4.0 * np.pi * r * self.eps)
        return np.zeros_like(g), g


def _thin_self(element, radius, derivative=False, n=64):
    lo, hi = element.z_bottom_m, element.z_top_m
    x, w = np.polynomial.legendre.leggauss(n)
    z = 0.5 * (hi - lo) * x + 0.5 * (hi + lo)
    wz = 0.5 * (hi - lo) * w
    z1, z2 = np.meshgrid(z, z, indexing="ij")
    d = np.abs(z1 - z2)
    k = 1.0 / (4.0 * np.pi * np.hypot(radius, d))
    if derivative:
        j1 = element.divergence(z1)
        j2 = element.divergence(z2)
    else:
        j1 = element.shape(z1)
        j2 = element.shape(z2)
    return float(np.sum(np.outer(wz, wz) * j1 * j2 * k))


class RingAverage(unittest.TestCase):
    def test_static_matches_numeric(self):
        a = 0.25e-3
        for d in (0.05e-3, 0.1e-3, 0.25e-3, 0.5e-3, 1.0e-3):
            got = float(ring_average_static(d, a))
            want = ring_average_numeric(d, a, n_quad=600)
            self.assertLess(abs(got - want) / abs(want), 2e-8, (d, got, want))

    def test_thin_wire_limit(self):
        d = 1.0e-4
        for a, tol in ((1.0e-5, 2.0e-2), (1.0e-6, 2.0e-4),
                       (1.0e-7, 2.0e-6)):
            got = float(ring_average_static(d, a))
            want = float(thin_wire_limit(d, a))
            self.assertLess(abs(got / want - 1.0), tol, (a, got, want))

    def test_ring_self_potential_is_logarithmic(self):
        a = 0.25e-3
        s1 = float(ring_average_static(1.0e-9, a))
        s2 = float(ring_average_static(1.0e-8, a))
        # halving the cutoff adds (1/(4 pi^2 a)) ln 2, not a finite jump
        want = np.log(10.0) / (4.0 * np.pi ** 2 * a)
        self.assertAlmostEqual((s1 - s2) / want, 1.0, places=5)

    def test_sleeve_self_reduces_to_thin_wire(self):
        # a ramp avoids the tent's derivative sign change in this first test
        ramp = ZSegment(0.0, 0.5e-3, 0.0, radius_m=1.0e-5)
        for derivative in (False, True):
            got = sleeve_self_static(ramp, derivative=derivative,
                                     n_v=48, n_u=64, n_t=48)
            want = _thin_self(ramp, 1.0e-5, derivative=derivative)
            self.assertLess(abs(got / want - 1.0), 2e-2,
                            (derivative, got, want))

    def test_sleeve_self_finite_for_tent(self):
        # a tent has a derivative sign change; the integral must still be
        # finite and positive, and close to the thin-wire value at small a
        tent = ZSegment(0.0, 0.5e-3, 0.25e-3, radius_m=1.0e-5)
        got = sleeve_self_static(tent, derivative=True, n_v=64, n_u=96,
                                 n_t=48)
        want = _thin_self(tent, 1.0e-5, derivative=True)
        self.assertGreater(got, 0.0)
        self.assertLess(abs(got / want - 1.0), 5e-2, (got, want))

    def test_dynamic_correction_matches_direct_integral(self):
        a = 0.25e-3
        k0 = 2.0 * np.pi * 1.0e9 / 299792458.0
        for d in (0.1e-3, 0.5e-3, 1.0e-3):
            x, w = np.polynomial.legendre.leggauss(800)
            phi = 0.5 * np.pi * (x + 1.0)
            r = np.sqrt(4.0 * a * a * np.sin(0.5 * phi) ** 2 + d * d)
            direct = 0.5 * np.sum(w * np.exp(-1j * k0 * r)
                                  / (4.0 * np.pi * r))
            got = (ring_average_static(d, a)
                   + ring_average_dynamic(d, a, k0))
            self.assertLess(abs(got / direct - 1.0), 1e-10, (d, got, direct))

    def test_general_dynamic_reduces_to_coaxial(self):
        a = 0.25e-3
        k0 = 2.0 * np.pi * 3.0e9 / 299792458.0
        for d in (0.05e-3, 0.5e-3):
            got = ring_average_dynamic_general(a, d, a, k0)
            want = ring_average_dynamic(d, a, k0)
            self.assertLess(abs(got - want), 1e-12, (d, got, want))

    def test_surface_gq_kernel_free_space_limit(self):
        a = 1.0e-6
        dz = 0.5e-3
        eps = EPS0
        kernel = surface_gq_kernel(_MockGreen(eps), 1.0e9, a, eps,
                                   excess="surface", k0=0.0)
        got = complex(kernel(np.array([0.0]), np.array([dz]), 0.0)[0, 0])
        want = 1.0 / (4.0 * np.pi * eps * np.hypot(a, dz))
        self.assertLess(abs(got / want - 1.0), 1e-12, (got, want))

    def test_chain_matrix_matches_thin_wire_free_space(self):
        a = 1.0e-5
        elements = _chain(0.0, 0.51e-3, 4.75e-3, 2.75e-3, a, 2)
        f = 1.0e6
        omega = 2.0 * np.pi * f

        def kernel_a(rho, z1, z2):
            r = np.sqrt(a * a + (z1 - z2) ** 2)
            return MU0 / (4.0 * np.pi * r), np.zeros_like(r)

        def kernel_q(rho, z1, z2):
            r = np.sqrt(a * a + (z1 - z2) ** 2)
            return np.zeros_like(r), 1.0 / (EPS0 * 4.0 * np.pi * r)

        ivec = assemble_vertical(elements, None, f, kernel=kernel_a) / (
            1j * omega)
        isca = assemble_vertical(elements, None, f, kernel=kernel_q) * (
            1j * omega)
        surf = sleeve_free_space_matrix(elements, radius=a,
                                        derivative=False, n_self=32,
                                        n_mutual=64)
        surf_q = sleeve_free_space_matrix(elements, radius=a,
                                          derivative=True, n_self=32,
                                          n_mutual=64)
        for got, want in ((MU0 * surf, ivec), (surf_q / EPS0, isca)):
            scale = np.max(np.abs(want))
            self.assertLess(np.max(np.abs(got - want)) / scale, 5e-2,
                            (np.round(got, 6), np.round(want, 6)))


if __name__ == "__main__":
    unittest.main()
