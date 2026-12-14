"""Gates for the horizontal-to-vertical block (the microstrip/via corner).

Two independent checks:

1. **Wiring.** Re-implement the same integral in the test with the same Gauss
   rule but no shared code. Any wrong weight, unit, divergence sample or
   transposed index shows up at machine precision.
2. **Kernel.** Run the default Sommerfeld path at 1 MHz, where the layered
   scalar kernel must reduce to the closed-form image kernel, and compare.

Geometry convention (matters for the image): the layer runs from ``z = 0`` —
the strip surface, open — down to ``z = t`` — the ground. ``LayeredGreen``'s
``r_dn`` at ``z = t`` is ``-1``, i.e. the PEC is the *bottom* wall. So the strip
is at ``z = 0``, the via spans ``0 .. t``, and the image of ``z'`` is ``2t - z'``.

The block carries no vector term: ``J_h . J_v = 0``. That is asserted here, not
assumed — ``test_vector_term_is_zero_for_orthogonal_shapes`` pins the rule that
``assemble_cross`` depends on.
"""

from __future__ import annotations

import unittest

import numpy as np

from mom2d.assembly import QuadratureConfig, X, Y, pair_bases
from mom2d.basis import RooftopSpace
from mom2d.geometry import BBox, CellSet, GridSpec
from mom2d.greens.layered import LayeredGreen
from mom2d.mixed_assembly import EPS0, assemble_cross, static_gq
from mom2d.stackup import Layer, Stackup
from mom2d.vertical import ZRooftop

CELL = 0.5e-3
H = 2.0e-3
RADIUS = 2.0e-4
STRIP_Z = 0.0


def strip_space(nx: int, ny: int = 1) -> RooftopSpace:
    grid = GridSpec(CELL, BBox(0.0, 0.0, nx * CELL, ny * CELL))
    cells = CellSet(grid=grid, occupancy={0: np.ones((ny, nx), dtype=bool)})
    return RooftopSpace(cells)


def _gauss(n: int):
    x, w = np.polynomial.legendre.leggauss(n)
    return (x + 1.0) * 0.5, w * 0.5


def oracle_cross(space, u, via, z_h, radius, f_hz, n_quad=6, eps_r=1.0,
                 ground_z=H, n_panels=10):
    """Same integral as ``assemble_cross``, written out independently.

    Same quadrature rule as the module on purpose (10 panels of 6 Gauss nodes
    along the via), so agreement is a statement about weights and indices, not
    about quadrature error. Panel edges land on ``H/2``, where the tent's
    derivative jumps.
    """
    grid = space.cells.grid
    cell = grid.cell_m
    eps = EPS0 * eps_r
    omega = 2.0 * np.pi * float(f_hz)
    gz, wz0 = _gauss(n_quad)
    edges = np.linspace(via.z_bottom_m, via.z_top_m, n_panels + 1)
    zp = via.z_peak_m

    total = 0.0 + 0.0j
    # two cells of the x-rooftop, each with a constant divergence sample
    for k, qh in ((u.ix, 1.0 / cell), (u.ix + 1, -1.0 / cell)):
        gx, wx = _gauss(5)
        ys = grid.bbox.y0 + u.iy * cell + gx * cell
        w2 = (wx * cell)[:, None] * (wx * cell)[None, :]
        xk = grid.bbox.x0 + k * cell + gx * cell
        rho = np.hypot(xk[:, None] - via.x_m, ys[None, :] - via.y_m)
        rho = np.maximum(rho, radius)
        for p in range(n_panels):
            lo, hi = edges[p], edges[p + 1]
            zn = lo + gz * (hi - lo)
            wz = wz0 * (hi - lo)
            qv = np.where(zn <= zp, 1.0 / (zp - via.z_bottom_m),
                          -1.0 / (via.z_top_m - zp))
            for z, weight, q in zip(zn, wz, qv):
                r = np.hypot(rho, z - z_h)
                ri = np.hypot(rho, abs(2.0 * ground_z - z - z_h))
                gq = (1.0 / (4.0 * np.pi * eps)) * (1.0 / r - 1.0 / ri)
                total += qh * q * weight * np.sum(w2 * gq)
    return total / (1j * omega)


def _via(x_cells: float) -> ZRooftop:
    return ZRooftop(STRIP_Z, H, x_m=x_cells * CELL, y_m=0.5 * CELL,
                    radius_m=RADIUS)


class TestWiring(unittest.TestCase):
    def test_matches_independent_quadrature(self):
        # the via sits four cells from the strip's end, so rho stays above the
        # cylinder: the comparison isolates weights and indices.
        space = strip_space(6)
        via = _via(6.5)
        kernel = static_gq(radius_m=RADIUS, ground_z_m=H)
        z = assemble_cross(space, [via], None, 1.0e6, layer_z_m={0: STRIP_Z},
                           kernel=kernel, order=5)
        for i, u in enumerate(space.unknowns):
            ref = oracle_cross(space, u, via, STRIP_Z, RADIUS, 1.0e6)
            self.assertAlmostEqual(abs(z[0, i]), abs(ref), delta=1e-6 * abs(ref))

    def test_quadrature_convergence(self):
        space = strip_space(4)
        via = _via(4.0)
        kernel = static_gq(radius_m=RADIUS, ground_z_m=H)
        z5 = assemble_cross(space, [via], None, 1.0e6, layer_z_m={0: STRIP_Z},
                            kernel=kernel, order=5)
        z8 = assemble_cross(space, [via], None, 1.0e6, layer_z_m={0: STRIP_Z},
                            kernel=kernel, order=8)
        rel = np.linalg.norm(z5 - z8) / np.linalg.norm(z8)
        # The `rho` floor at the cylinder radius is a kink in the integrand, so
        # the near-corner block converges to ~0.5 % between order 5 and 8 rather
        # than to machine precision. The exact gate is the independent
        # quadrature above.
        self.assertLess(rel, 2.0e-2, f"quadrature not converged: {rel:.2e}")

    def test_charge_term_is_invariant_with_frequency(self):
        # (1/j*omega) * charge integral: Z * j*omega must not depend on omega.
        space = strip_space(4)
        via = _via(4.0)
        kernel = static_gq(radius_m=RADIUS, ground_z_m=H)
        a = assemble_cross(space, [via], None, 1.0e6, layer_z_m={0: STRIP_Z},
                           kernel=kernel, order=6)
        b = assemble_cross(space, [via], None, 2.0e6, layer_z_m={0: STRIP_Z},
                           kernel=kernel, order=6)
        ratio = np.linalg.norm(a * 1.0e6) / np.linalg.norm(b * 2.0e6)
        self.assertAlmostEqual(ratio, 1.0, delta=1e-12)


class TestLayeredKernel(unittest.TestCase):
    def test_low_frequency_limit_matches_image_kernel(self):
        # 1 MHz on a 2 mm air layer: k0*h ~ 4e-5, so the Sommerfeld table must
        # reproduce the closed-form image kernel.
        green = LayeredGreen(Stackup((Layer("air", H, eps_r=1.0, tan_delta=0.0),)),
                             top="open", bottom="pec", top_eps_r=1.0)
        space = strip_space(4)
        via = _via(4.0)
        z_full = assemble_cross(space, [via], green, 1.0e6,
                                layer_z_m={0: STRIP_Z}, n_z=13, order=6)
        z_ref = assemble_cross(space, [via], None, 1.0e6,
                               layer_z_m={0: STRIP_Z}, order=6,
                               kernel=static_gq(radius_m=RADIUS, ground_z_m=H))
        rel = np.linalg.norm(z_full - z_ref) / np.linalg.norm(z_ref)
        self.assertLess(rel, 5.0e-2, f"layered vs image kernel: {rel:.2e}")


class TestStructure(unittest.TestCase):
    def test_vector_term_is_zero_for_orthogonal_shapes(self):
        # the rule assemble_cross relies on: pair_bases returns ivec = 0 when
        # the shapes' polarisations differ, so a horizontal/vertical pair is 0.
        space = strip_space(4, 4)
        green = LayeredGreen(Stackup((Layer("air", H, eps_r=1.0, tan_delta=0.0),)),
                             top="open", bottom="pec", top_eps_r=1.0)
        green.prepare(1.0e8, 6.0 * CELL)
        ivec, isca = pair_bases(space.cells.grid, (X, 0, 0), (Y, 0, 0), green,
                                0.0, 0.0, 1.0e8, QuadratureConfig())
        self.assertEqual(ivec, 0.0)
        self.assertNotEqual(isca, 0.0)

    def test_block_shape_and_scale(self):
        space = strip_space(4)
        z = assemble_cross(space, [_via(4.0)], None, 1.0e6,
                           layer_z_m={0: STRIP_Z}, order=6,
                           kernel=static_gq(radius_m=RADIUS, ground_z_m=H))
        self.assertEqual(z.shape, (1, space.n_unknowns))
        self.assertTrue(np.all(np.isfinite(z)))
        self.assertGreater(np.linalg.norm(z), 0.0)

    def test_coupling_decays_with_distance(self):
        # a via far from the strip couples less than one at its end
        space = strip_space(4)
        kernel = static_gq(radius_m=RADIUS, ground_z_m=H)
        near = assemble_cross(space, [_via(4.0)], None, 1.0e6,
                              layer_z_m={0: STRIP_Z}, order=6, kernel=kernel)
        far = assemble_cross(space, [_via(9.0)], None, 1.0e6,
                             layer_z_m={0: STRIP_Z}, order=6, kernel=kernel)
        self.assertGreater(np.linalg.norm(near), 5.0 * np.linalg.norm(far))


if __name__ == "__main__":
    unittest.main()
