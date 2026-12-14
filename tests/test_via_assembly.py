"""Gate for the multi-element vertical assembly.

Three tents on two columns (0, 0) and (0.6 mm, 0), which exercises the self
term, same-column coupling and cross-column coupling through the rho axis.

The oracle is an independent assembly with the closed-form static kernel. It
shares no code with ``assemble_vertical`` except the quadrature nodes, so an
error in the coupling, the rho lookup or the sign convention shows up as a
matrix-element difference.
"""

from __future__ import annotations

import pathlib
import sys
import unittest

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))

from mom2d.greens.layered import LayeredGreen, MU0  # noqa: E402
from mom2d.stackup import Layer, Stackup  # noqa: E402
from mom2d.units import EPS0  # noqa: E402
from mom2d.vertical import ZRooftop, _panel_quad  # noqa: E402
from mom2d.via_assembly import assemble_vertical  # noqa: E402

T = 4e-3
A = 1e-4
F = 1e8
MM = 1e-3


def static_kernel_at(rho):
    def kernel(z1, z2):
        d = np.abs(z1 - z2)
        ri = 2.0 * T - z1 - z2
        ga = MU0 / (4 * np.pi) * (1 / np.hypot(rho, d) + 1 / np.hypot(rho, ri))
        gq = (1 / (4 * np.pi * EPS0)) * (1 / np.hypot(rho, d) - 1 / np.hypot(rho, ri))
        return ga, gq
    return kernel


def static_matrix(elements):
    omega = 2 * np.pi * F
    n = len(elements)
    zmat = np.zeros((n, n), dtype=complex)
    for i, ei in enumerate(elements):
        m1 = int(max(4, np.ceil(ei.height_m / ei.radius_m)))
        for j, ej in enumerate(elements):
            m2 = int(max(4, np.ceil(ej.height_m / ej.radius_m)))
            if i == j:
                iv, iq = ei.self_terms(kernel=static_kernel_at(A), n_panels=m1)
            else:
                rho = max(np.hypot(ei.x_m - ej.x_m, ei.y_m - ej.y_m), A)
                z1, w1 = _panel_quad(ei.z_bottom_m, ei.z_top_m, m1)
                z2, w2 = _panel_quad(ej.z_bottom_m, ej.z_top_m, m2)
                ga, gq = static_kernel_at(rho)(z1[:, None], z2[None, :])
                weight = w1[:, None] * w2[None, :]
                j1, j2 = ei.shape(z1), ej.shape(z2)
                q1, q2 = ei.divergence(z1), ej.divergence(z2)
                iv = np.sum(weight * ga * (j1[:, None] * j2[None, :]))
                iq = np.sum(weight * gq * (q1[:, None] * q2[None, :]))
            zmat[i, j] = 1j * omega * iv + iq / (1j * omega)
    return zmat


def elements():
    return [
        ZRooftop(1 * MM, 2 * MM, 0.0, 0.0, A),
        ZRooftop(2 * MM, 3 * MM, 0.0, 0.0, A),
        ZRooftop(1 * MM, 2 * MM, 0.6 * MM, 0.0, A),
    ]


class TestViaAssembly(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.green = LayeredGreen(
            Stackup((Layer("air", T, eps_r=1.0, tan_delta=0.0),)),
            top="open", bottom="pec", top_eps_r=1.0)
        cls.elems = elements()
        cls.zm = assemble_vertical(cls.elems, cls.green, F, n_z=13)
        cls.ref = static_matrix(cls.elems)

    def test_matches_static_kernel(self):
        for i in range(len(self.elems)):
            for j in range(len(self.elems)):
                got, want = self.zm[i, j], self.ref[i, j]
                scale = max(abs(got), abs(want))
                self.assertLess(abs(got - want) / scale, 2e-2,
                                f"Z[{i},{j}] layered {got:.6e} vs static {want:.6e}")

    def test_cross_column_coupling_is_not_zero(self):
        """A silent zero here would mean the rho path was never used."""
        self.assertGreater(abs(self.zm[0, 2]), 0.05 * abs(self.zm[0, 0]))

    def test_reciprocal(self):
        np.testing.assert_allclose(self.zm, self.zm.T, rtol=0.0, atol=0.0)

    def test_coincident_columns_couple_like_self(self):
        pair = [ZRooftop(1 * MM, 2 * MM, 0.0, 0.0, A),
                ZRooftop(1 * MM, 2 * MM, 0.0, 0.0, A)]
        zm = assemble_vertical(pair, self.green, F, n_z=13)
        self.assertLess(abs(zm[0, 1] / zm[0, 0] - 1), 1e-12)

    def test_mixed_radii_rejected(self):
        bad = [ZRooftop(1 * MM, 2 * MM, 0.0, 0.0, A),
               ZRooftop(1 * MM, 2 * MM, 1 * MM, 0.0, 2 * A)]
        with self.assertRaises(ValueError):
            assemble_vertical(bad, self.green, F, n_z=13)


if __name__ == "__main__":
    unittest.main()
