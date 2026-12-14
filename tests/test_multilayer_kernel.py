"""The two-point kernel in any layer: the ADR 0008 gates, stages 1-3.

The four-image transfer is exact inside one homogeneous section, so making it
work in *any* layer costs nothing but the right reflections: at that layer's two
faces, computed from the full stack, instead of at ``z = 0``.  ``spectral`` is
the ``layer = 0`` case and now delegates to the general routine, so the whole
existing suite exercises the new path.

What this used to **not** do: source in one layer and observer in another.  That
is now implemented with the ADR 0008 u/v construction and gated on reciprocity
across the interface and on a homogeneous stack split into three layers.  The
scalar kernel continues `(phi, eps dphi/dz)`; GAzz across layers is a tripwire.
"""

from __future__ import annotations

import pathlib
import sys
import unittest

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))

from mom2d.greens.layered import LayeredGreen   # noqa: E402
from mom2d.stackup import Layer, Stackup        # noqa: E402

F = 1e9


def _rel(a, b):
    return abs(a - b) / max(abs(b), 1e-300)


class KernelGates(unittest.TestCase):
    def test_single_layer_is_the_old_kernel_exactly(self):
        # gate 1: the general routine must reproduce the layer-0 one bit for bit
        # at every regime -- propagating, evanescent, and deep evanescent
        g = LayeredGreen(Stackup((Layer("d", 0.508e-3, eps_r=3.66),)),
                         top="open", bottom="pec")
        worst = 0.0
        for z, zp in ((0.0, 0.0), (0.05e-3, 0.41e-3),
                      (0.25e-3, 0.25e-3), (0.508e-3, 0.0)):
            for kr in (0.7, 12.0, 400.0, 4000.0):
                a = g.spectral(kr, z, zp, F)
                b = g._spectral_layer0(kr, z, zp, F)
                for name in ("GAxx", "GAzz", "Gq"):
                    worst = max(worst, _rel(getattr(a, name), getattr(b, name)))
        self.assertEqual(worst, 0.0)

    def test_down_admittance_reduces_to_the_layer0_helper(self):
        g = LayeredGreen(Stackup((Layer("a", 0.2e-3, eps_r=4.4),
                                  Layer("b", 0.3e-3, eps_r=2.2))),
                         top="open", bottom="pec")
        kr = np.array([0.7, 40.0, 900.0], dtype=complex)
        eps, thick, kz, y = g._stack_terms("tm", kr, F)
        want = g._bottom_face_admittance("tm", kr, F, eps, thick, kz, y)
        got = g._down_admittance("tm", kr, F, 0)
        np.testing.assert_allclose(got, want, rtol=1e-14)

    def test_reciprocity_through_a_two_material_stack(self):
        # gate 2, with the source and observer buried in the lower layer
        g = LayeredGreen(Stackup((Layer("top", 0.2e-3, eps_r=4.4),
                                  Layer("bot", 0.3e-3, eps_r=2.2))),
                         top="open", bottom="pec")
        self.assertEqual(g._layer_of(0.21e-3), 1)
        self.assertEqual(g._layer_of(0.49e-3), 1)
        for z, zp in ((0.21e-3, 0.49e-3), (0.25e-3, 0.45e-3)):
            for kr in (0.7, 50.0, 900.0):
                a = g.two_point_spectral(kr, z, zp, F)
                b = g.two_point_spectral(kr, zp, z, F)
                for name in ("GAxx", "GAzz", "Gq"):
                    self.assertEqual(_rel(getattr(a, name), getattr(b, name)),
                                     0.0)

    def test_homogeneous_stack_reduces_to_one_slab(self):
        # gate 3: three layers of one material are one slab, so the kernel in
        # the top layer must not notice the bookkeeping interfaces
        h = 0.12e-3
        three = LayeredGreen(Stackup(tuple(Layer(f"d{i}", h, eps_r=3.66)
                                           for i in range(3))),
                             top="open", bottom="pec")
        one = LayeredGreen(Stackup((Layer("d", 3 * h, eps_r=3.66),)),
                           top="open", bottom="pec")
        worst = 0.0
        for z, zp in ((0.01e-3, 0.11e-3), (0.02e-3, 0.09e-3),
                      (0.05e-3, 0.05e-3)):
            for kr in (0.7, 12.0, 400.0):
                a = three.two_point_spectral(kr, z, zp, F)
                b = one.two_point_spectral(kr, z, zp, F)
                for name in ("GAxx", "GAzz", "Gq"):
                    worst = max(worst, _rel(getattr(a, name),
                                            getattr(b, name)))
        self.assertLess(worst, 1e-12)

    def test_cross_layer_reciprocity(self):
        # gate 2 across the interface: source in one layer, observer in the
        # other.  The scalar kernel continues (phi, eps dphi/dz); the TE one
        # continues (V, V') and carries mu.  Both measured ~1e-15.
        g = LayeredGreen(Stackup((Layer("top", 0.2e-3, eps_r=4.4),
                                  Layer("bot", 0.3e-3, eps_r=2.2))),
                         top="open", bottom="pec")
        for z, zp in ((0.1e-3, 0.4e-3), (0.19e-3, 0.21e-3)):
            for kr in (0.7, 50.0, 900.0):
                a = g.two_point_spectral(kr, z, zp, F)
                b = g.two_point_spectral(kr, zp, z, F)
                for name in ("GAxx", "Gq"):
                    self.assertLess(_rel(getattr(a, name), getattr(b, name)),
                                    1e-13, f"{name} at kr={kr}")
                # GAzz across layers is a tripwire, not a number
                self.assertTrue(np.isnan(a.GAzz))

    def test_cross_layer_homogeneous_reduces_to_one_slab(self):
        h = 0.12e-3
        three = LayeredGreen(Stackup(tuple(Layer(f"d{i}", h, eps_r=3.66)
                                           for i in range(3))),
                             top="open", bottom="pec")
        one = LayeredGreen(Stackup((Layer("d", 3 * h, eps_r=3.66),)),
                           top="open", bottom="pec")
        worst = 0.0
        for z, zp in ((0.01e-3, 0.30e-3), (0.05e-3, 0.20e-3)):
            for kr in (0.7, 12.0, 400.0):
                a = three.two_point_spectral(kr, z, zp, F)
                b = one.two_point_spectral(kr, z, zp, F)
                for name in ("GAxx", "Gq"):
                    worst = max(worst, _rel(getattr(a, name),
                                            getattr(b, name)))
        self.assertLess(worst, 1e-12)



class SpatialAcrossLayers(unittest.TestCase):
    """The Sommerfeld transform across a dielectric interface (ADR 0008).

    The spectral kernel is exact and reciprocal at 1e-15 (above).  What this
    class pins is the *spatial* transform built on it: it must reproduce the
    validated paths inside one material, be blind to bookkeeping interfaces, and
    stay finite at the near-field radii where a layer-0-normalised u/v
    construction overflows.
    """

    F = 1e9
    RHO = np.array([0.05e-3, 0.5e-3, 5e-3])

    def test_one_layer_matches_the_validated_paths(self):
        g = LayeredGreen(Stackup((Layer("d", 0.508e-3, eps_r=3.66),)),
                         top="open", bottom="pec")
        for z, zp in ((0.1e-3, 0.3e-3), (0.0, 0.25e-3), (0.25e-3, 0.25e-3)):
            ga, gq = g.spatial(self.RHO, z, zp, self.F)
            ba, bq = g._spatial_any(self.RHO, z, zp, self.F)
            np.testing.assert_allclose(ba, ga, rtol=1e-6, atol=1e-18)
            np.testing.assert_allclose(bq, gq, rtol=1e-6, atol=1e-18)

    def test_split_material_is_one_slab(self):
        h = 0.25e-3
        two = LayeredGreen(Stackup((Layer("a", h, eps_r=3.66),
                                    Layer("b", h, eps_r=3.66))),
                           top="open", bottom="pec")
        one = LayeredGreen(Stackup((Layer("d", 2 * h, eps_r=3.66),)),
                           top="open", bottom="pec")
        for z, zp in ((0.1e-3, 0.4e-3), (0.3e-3, 0.2e-3)):
            ga, gq = two._spatial_any(self.RHO, z, zp, self.F)
            ba, bq = one.spatial(self.RHO, z, zp, self.F)
            np.testing.assert_allclose(ga, ba, rtol=1e-6, atol=1e-18)
            np.testing.assert_allclose(gq, bq, rtol=1e-6, atol=1e-18)

    def test_cross_layer_reciprocity_and_finiteness(self):
        g = LayeredGreen(Stackup((Layer("a", 0.3e-3, eps_r=3.66),
                                  Layer("b", 0.4e-3, eps_r=9.8))),
                         top="open", bottom="pec")
        for z, zp in ((0.1e-3, 0.5e-3), (0.5e-3, 0.1e-3)):
            ga, gq = g._spatial_any(self.RHO, z, zp, self.F)
            ba, bq = g._spatial_any(self.RHO, zp, z, self.F)
            self.assertTrue(np.all(np.isfinite(ga)))
            self.assertTrue(np.all(np.isfinite(gq)))
            # the quadrature is a per-radius loop with the source medium's
            # grid, so the two directions agree to ~1e-6, not to round-off.
            np.testing.assert_allclose(ga, ba, rtol=1e-5, atol=1e-18)
            np.testing.assert_allclose(gq, bq, rtol=1e-5, atol=1e-18)

    def test_near_field_tail_does_not_overflow(self):
        # the layer-0 normalisation overflowed here: |kz| t reached thousands.
        g = LayeredGreen(Stackup((Layer("a", 0.3e-3, eps_r=3.66),
                                  Layer("b", 0.4e-3, eps_r=9.8))),
                         top="open", bottom="pec")
        rho = np.array([2.5e-6, 1e-5])
        ga, gq = g._spatial_any(rho, 0.0, 0.3e-3, self.F)
        self.assertTrue(np.all(np.isfinite(ga)))
        self.assertTrue(np.all(np.isfinite(gq)))


if __name__ == "__main__":
    unittest.main()
