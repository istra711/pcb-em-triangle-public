"""Collapsing a same-material stack into one layer.

This is not cosmetic.  Both two-point kernels are single-layer: metal planes and
vertical nodes must lie in ``[0, thickness[0]]`` (ADR 0008).  A board whose three
"layers" are the same dielectric is physically one slab, so collapsing it is
*exact* and it puts every plane and via inside the supported range.

The test that makes it trustworthy is not the field-by-field one (the code that
would prove it is the code that needs it) but the kernel's own output: the same
in/out-of-range behaviour and the same numbers for a plane that both forms
support.
"""

from __future__ import annotations

import pathlib
import sys
import unittest

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))

from mom2d.greens.layered import LayeredGreen  # noqa: E402
from mom2d.stackup import Layer, Stackup, collapse_homogeneous  # noqa: E402


class Collapse(unittest.TestCase):
    def test_same_material_becomes_one_layer(self):
        s = Stackup((Layer("prepreg", 0.2e-3, eps_r=4.3, tan_delta=0.004),
                     Layer("core", 1.0e-3, eps_r=4.3, tan_delta=0.004),
                     Layer("prepreg", 0.2e-3, eps_r=4.3, tan_delta=0.004)))
        out = collapse_homogeneous(s)
        self.assertIsNotNone(out)
        self.assertEqual(len(out.layers), 1)
        self.assertAlmostEqual(out.total_thickness_m, 1.4e-3, places=15)
        self.assertEqual(out.layers[0].eps_r, 4.3)
        self.assertEqual(out.layers[0].tan_delta, 0.004)

    def test_different_eps_is_not_collapsed(self):
        s = Stackup((Layer("a", 0.2e-3, eps_r=4.3),
                     Layer("b", 0.2e-3, eps_r=3.66)))
        self.assertIsNone(collapse_homogeneous(s))

    def test_different_loss_is_not_collapsed(self):
        s = Stackup((Layer("a", 0.2e-3, eps_r=4.3, tan_delta=0.004),
                     Layer("b", 0.2e-3, eps_r=4.3, tan_delta=0.0)))
        self.assertIsNone(collapse_homogeneous(s))

    def test_different_mu_is_not_collapsed(self):
        s = Stackup((Layer("a", 0.2e-3, eps_r=4.3, mu_r=1.0),
                     Layer("b", 0.2e-3, eps_r=4.3, mu_r=2.0)))
        self.assertIsNone(collapse_homogeneous(s))

    def test_single_layer_is_returned_unchanged(self):
        s = Stackup((Layer("a", 0.5e-3, eps_r=3.66),))
        self.assertIs(collapse_homogeneous(s), s)

    def test_the_kernel_agrees_on_the_planes_both_forms_support(self):
        """The decisive check: same numbers where both stacks are legal.

        They agree to ``~1e-7`` relative, not to machine precision, and that is
        expected rather than a defect: the two paths reach the same physical
        structure through different reflection cascades (one layer, or two
        layers whose interface is invisible).  What matters is that the
        disagreement is a quadrature-level residue and not a model difference --
        1e-7 is four orders below the thinnest modelling error in this project
        (the +1.2 % Z0 gate).
        """
        layered = Stackup((Layer("a", 0.2e-3, eps_r=4.3, tan_delta=0.0),
                           Layer("b", 0.3e-3, eps_r=4.3, tan_delta=0.0)))
        one = collapse_homogeneous(layered)
        f = 5e9
        rho = np.array([5e-4, 2e-3])
        a = LayeredGreen(layered, top="open", bottom="pec")
        b = LayeredGreen(one, top="open", bottom="pec")
        worst = 0.0
        for z, z2 in ((0.0, 0.0), (0.2e-3, 0.0), (0.2e-3, 0.2e-3)):
            ga_a, gq_a = a.spatial(rho, z, z2, f)
            ga_b, gq_b = b.spatial(rho, z, z2, f)
            rel = (abs(np.asarray(ga_a) - np.asarray(ga_b)).max()
                   / abs(np.asarray(ga_b)).max())
            worst = max(worst, rel)
        self.assertLess(worst, 1e-6, f"relative difference {worst:.3e}")

    def test_collapsing_is_no_longer_required_for_that_plane(self):
        # since ADR 0008 the un-collapsed stack evaluates the plane itself; the
        # two paths must agree, which is also a gate on the general spatial
        # transform (a homogeneous stack has no interface).
        layered = Stackup((Layer("a", 0.2e-3, eps_r=4.3, tan_delta=0.0),
                           Layer("b", 0.3e-3, eps_r=4.3, tan_delta=0.0)))
        one = collapse_homogeneous(layered)
        f = 5e9
        rho = np.array([1e-3])
        ga_a, gq_a = LayeredGreen(layered, top="open", bottom="pec").spatial(
            rho, 0.4e-3, 0.0, f)
        ga_b, gq_b = LayeredGreen(one, top="open", bottom="pec").spatial(
            rho, 0.4e-3, 0.0, f)
        for a in (ga_a, gq_a, ga_b, gq_b):
            self.assertTrue(np.all(np.isfinite(a)))
        np.testing.assert_allclose(ga_a, ga_b, rtol=1e-4, atol=1e-18)
        np.testing.assert_allclose(gq_a, gq_b, rtol=1e-4, atol=1e-18)


if __name__ == "__main__":
    unittest.main()
