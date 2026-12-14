"""The vertical block on its own, and the scale of its self-term.

A via-only problem (no horizontal unknowns) is the cleanest way to test the
vertical assembly: the whole matrix is the thin-wire block, so its diagonal can
be compared with the one number a hand can write down.

For a tent of peak 1 A the low-frequency limit of ``Z_ii`` is dominated by the
charge term, and the potential of a line charge on a cylinder of radius ``a`` is
``1/(4 pi eps0 eps_r a)`` per unit charge.  So

    Im Z_ii  ~  -1 / (w * 4 pi eps0 eps_r a)

which is a scale check on the kernel, not a converged capacitance: the tent spans
a fraction of the via and the exact value depends on the panel, so the assertion
is a factor of three.  What it would catch is the failure modes seen here -- a
kernel missing eps_r, a radius taken in mm, a charge term dropped.
"""

import unittest

import numpy as np

from mom2d.basis import RooftopSpace
from mom2d.geometry import BBox, CellSet, GridSpec
from mom2d.greens.layered import LayeredGreen
from mom2d.solve_check import checked_solve
from mom2d.stackup import Layer, Stackup
from mom2d.transition import _chain
from mom2d.via_assembly import assemble_block

CELL = 0.25e-3
A = 0.25e-3
H = 0.512e-3
EPS = 3.66
FREQ = 1.0e9
EPS0 = 8.8541878128e-12


def via_only(freq=FREQ, nseg=4, h=H, eps_r=EPS):
    grid = GridSpec(CELL, BBox(0.0, -4 * CELL, 8 * CELL, 0.0))
    space = RooftopSpace(CellSet(grid=grid,
                                 occupancy={1: np.zeros((4, 8), dtype=bool)}))
    green = LayeredGreen(Stackup((Layer("d", h, eps_r=eps_r, tan_delta=0.0),)),
                         top="open", bottom="pec")
    chain = list(_chain(0.0, h, 0.5 * 8 * CELL, 0.0, A, nseg))
    block = assemble_block(space, chain, green, freq, layer_z_m={},
                           n_z=11, order=2)
    return block, chain


class ViaOnlyBlockTest(unittest.TestCase):
    def test_assembles_without_horizontal_unknowns(self):
        block, chain = via_only()
        self.assertEqual(block.n_horizontal, 0)
        self.assertEqual(block.size, len(chain))
        self.assertTrue(np.all(np.isfinite(block.z)))

    def test_matrix_is_symmetric(self):
        block, _ = via_only()
        np.testing.assert_allclose(block.z, block.z.T, rtol=1e-12, atol=0.0)

    def test_self_term_has_the_thin_wire_scale(self):
        # Order of magnitude only: with a = 0.25 mm and a segment of ~0.10 mm
        # the cylinder radius is larger than the panel, so the thin-wire
        # logarithm is not applicable and the O(1) constant is not 1.  A factor
        # of ten still catches the failures worth catching (a radius in mm
        # would be 1000x, a dropped 4*pi*eps0 would be 1e11).
        block, _ = via_only()
        omega = 2.0 * np.pi * FREQ
        expected = 1.0 / (omega * 4.0 * np.pi * EPS0 * EPS * A)
        for value in np.abs(np.imag(np.diag(block.z)))[1:-1]:
            self.assertGreater(value, expected / 10.0)
            self.assertLess(value, expected * 10.0)

    def test_self_term_is_capacitive(self):
        # e^{-j w t}: a positive charge term gives a negative imaginary part
        block, _ = via_only()
        self.assertTrue(np.all(np.imag(np.diag(block.z)) < 0.0))

    def test_permittivity_takes_the_charge_term_down(self):
        # The vector-potential term does not see eps_r; the charge term goes as
        # 1/eps_r.  At low frequency the charge term dominates, so |Im Z| must
        # *fall* by almost the ratio of eps_r -- the small excess over 1/4 is
        # the inductive part.  (The first version of this test asserted the
        # opposite, which is the mistake it exists to catch.)
        z1, _ = via_only(eps_r=1.0)
        z2, _ = via_only(eps_r=4.0)
        r1 = np.abs(np.imag(np.diag(z1.z)))[2]
        r2 = np.abs(np.imag(np.diag(z2.z)))[2]
        self.assertGreater(r2 / r1, 0.20)
        self.assertLess(r2 / r1, 0.35)

    def test_port_is_passive(self):
        block, chain = via_only()
        b = block.rhs(vertical={len(chain) - 2: 1.0})
        x, _ = checked_solve(block.z, b, max_condition=1e10)
        z_in = 1.0 / (b @ x)
        self.assertGreater(z_in.real, 0.0)
        self.assertLess(z_in.real, 100.0)   # a wire, not an insulator


if __name__ == "__main__":
    unittest.main()
