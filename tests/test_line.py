"""Gate 5, first number: microstrip Z0 from the model alone.

``mom2d.line.line_parameters`` takes two strip lengths, reads the magnetic
energy of the uniform-current mode and the electrostatic energy of the
uniform-charge mode on each, and forms the interior slopes.  Nothing
hand-written enters the measurement; Hammerstad's fit is only the thing it is
compared *with*.

Both biases are predictable from the constraints and are asserted as such:
holding the current uniform across the width makes ``L'`` read high, holding
the charge uniform makes ``C'`` read low, so ``Z0`` reads high.  At one cell
across the width the measured ``Z0`` is 3.4 % above Hammerstad.  Gate 5 asks
for 2 %; this test pins the first honest number at 5 % so the direction and
the size stay on record, and it will have to be tightened, not loosened.

The layered kernel is needed for ``C'`` (the air/dielectric interface); the
closed-form image kernel fills space with ``eps_r`` and reads
``eps_eff ~= eps_r``, which is asserted below as the contrast.  This file takes
about 90 s because of that.
"""

from __future__ import annotations

import unittest

import numpy as np

from mom2d.greens.layered import LayeredGreen
from mom2d.greens.static import StaticImageGreen
from mom2d.line import _variational_min, hammerstad_microstrip, line_parameters
from mom2d.stackup import Layer, Stackup

H = 0.8e-3
EPS_R = 4.4
CELL = 0.4e-3
FREQ = 1.0e8
C0 = 299792458.0


class TestMicrostripZ0(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        green = LayeredGreen(Stackup((Layer("fr4", H, eps_r=EPS_R, tan_delta=0.0),)),
                             top="open", bottom="pec", top_eps_r=1.0)
        cls.l_line, cls.c_line, cls.z0, cls.eps_eff = line_parameters(
            green, CELL, 1, FREQ)
        cls.l_ham, cls.z0_ham, cls.ee_ham = hammerstad_microstrip(CELL, H, EPS_R)
        cls.c_ham = np.sqrt(cls.ee_ham) / (cls.z0_ham * C0)

    def test_z0_within_five_percent_of_hammerstad(self):
        ratio = self.z0 / self.z0_ham
        self.assertLess(abs(ratio - 1.0), 0.05,
                        f"Z0 = {self.z0:.1f} vs Hammerstad {self.z0_ham:.1f} "
                        f"(ratio {ratio:.3f}); Gate 5 wants 2 %")

    def test_biases_have_the_predicted_sign(self):
        # uniform current across the width -> L' high; uniform charge -> C' low
        self.assertGreater(self.l_line / self.l_ham, 0.99)
        self.assertLess(self.l_line / self.l_ham, 1.06)
        self.assertLess(self.c_line / self.c_ham, 1.01)
        self.assertGreater(self.c_line / self.c_ham, 0.90)
        self.assertGreater(self.z0 / self.z0_ham, 0.99)

    def test_eps_eff_between_one_and_eps_r(self):
        self.assertGreater(self.eps_eff, 1.0)
        self.assertLess(self.eps_eff, EPS_R)
        self.assertLess(abs(self.eps_eff / self.ee_ham - 1.0), 0.08)

    def test_image_kernel_reads_a_full_dielectric_fill(self):
        # The contrast that proves the layered C' sees the interface: fill all
        # space with eps_r and eps_eff must come back as ~eps_r.
        _, _, _, eps_eff = line_parameters(StaticImageGreen(H, EPS_R), CELL, 1, FREQ)
        self.assertLess(abs(eps_eff / EPS_R - 1.0), 0.05)

    def test_variational_minimum_of_a_symmetric_form_is_uniform(self):
        """The negative result behind the transverse refinement.

        The refinement was added to test "the uniform profile causes the 3.4 %".
        For a symmetric strip the minimiser *is* the uniform profile, because
        ``M . 1`` is proportional to ``1`` whenever the rows are equivalent --
        so the coarse-mesh bias was discretisation, not the constraint.  This
        pins the identity the argument rests on, and the diagonal case pins the
        normalisation ``1 / sum(1/a_i)``.
        """
        for beta in (0.0, 0.3, 0.9):
            m = np.array([[1.0, beta], [beta, 1.0]])
            amps = np.linalg.solve(m, np.ones(2))
            amps /= amps.sum()
            np.testing.assert_allclose(amps, [0.5, 0.5], atol=1e-12)
            self.assertAlmostEqual(_variational_min(m), 0.5 * (1.0 + beta),
                                   delta=1e-12)
        diag = np.diag([2.0, 4.0])
        self.assertAlmostEqual(_variational_min(diag), 1.0 / (0.5 + 0.25),
                               delta=1e-12)


if __name__ == "__main__":
    unittest.main()
