"""The modal decomposition: algebra, and the open stub it must reproduce.

These are fast checks on the decomposition itself. The end-to-end gate (a solved
strip at 1, 2 and 4 mm) lives in ``tools/check_mode_port.py`` because it needs a
full assembly; measured there on 2026-10-30: ``|Gamma| = 1.0000`` at all three
lengths, phase within 0.2 deg of ``-2 beta L``, ``|Z_in|`` falling as ``1/L``
(log-log slope -1.032).
"""

from __future__ import annotations

import pathlib
import sys
import unittest

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))

from mom2d.basis import RooftopSpace
from mom2d.geometry import BBox, CellSet, GridSpec
from mom2d.mode_port import current_profile, impedance, mode_amplitudes, reflection


class TestAmplitudes(unittest.TestCase):
    def test_recovers_forward_and_backward(self):
        gamma = 1j * 40.0
        a, b = 1.3 - 0.4j, -0.7 + 0.2j
        xa, xb = 0.002, 0.011
        ia = a * np.exp(-gamma * xa) + b * np.exp(gamma * xa)
        ib = a * np.exp(-gamma * xb) + b * np.exp(gamma * xb)
        a2, b2 = mode_amplitudes(ia, ib, xa, xb, gamma)
        self.assertAlmostEqual(abs(a2 - a), 0.0, places=12)
        self.assertAlmostEqual(abs(b2 - b), 0.0, places=12)

    def test_single_forward_wave(self):
        gamma = 1j * 40.0
        a = 2.0 + 0.5j
        xa, xb = 0.001, 0.004
        a2, b2 = mode_amplitudes(a * np.exp(-gamma * xa), a * np.exp(-gamma * xb),
                                 xa, xb, gamma)
        self.assertAlmostEqual(abs(a2 - a), 0.0, places=12)
        self.assertAlmostEqual(abs(b2), 0.0, places=12)

    def test_degenerate_planes_raise(self):
        with self.assertRaises(ValueError):
            mode_amplitudes(1.0, 1.0, 0.001, 0.001, 1j * 40.0)


class TestOpenStub(unittest.TestCase):
    """An open stub: ``B = -A e^{-2 gamma L}``, so ``Gamma(0) = e^{-2 gamma L}``."""

    def setUp(self):
        self.gamma = 1j * 35.25
        self.z0 = 53.62
        self.length = 4.0e-3
        self.a = 1.0 - 0.2j
        self.b = -self.a * np.exp(-2 * self.gamma * self.length)

    def test_reflection_magnitude_and_phase(self):
        gam = reflection(self.a, self.b, 0.0, self.gamma)
        self.assertAlmostEqual(abs(gam), 1.0, places=12)
        self.assertAlmostEqual(np.angle(gam), np.angle(np.exp(-2 * self.gamma * self.length)),
                               places=12)

    def test_impedance_is_cot(self):
        z = impedance(self.a, self.b, 0.0, self.z0, self.gamma)
        want = -1j * self.z0 / np.tan(self.gamma.imag * self.length)
        self.assertAlmostEqual(abs(z - want) / abs(want), 0.0, places=12)

    def test_impedance_referred_to_another_plane(self):
        # moving the plane by d rotates Gamma by e^{2 gamma d} and must leave the
        # line's own Z0 and beta unchanged: Z(x) of an open stub is -j Z0 cot(b (L-x))
        x = 0.0015
        z = impedance(self.a, self.b, x, self.z0, self.gamma)
        want = -1j * self.z0 / np.tan(self.gamma.imag * (self.length - x))
        self.assertAlmostEqual(abs(z - want) / abs(want), 0.0, places=12)


class TestCurrentProfile(unittest.TestCase):
    def test_sums_rows_per_plane(self):
        cell = 0.125e-3
        nx, ny = 5, 3
        grid = GridSpec(cell, BBox(0.0, 0.0, nx * cell, ny * cell))
        cells = CellSet(grid=grid, occupancy={0: np.ones((ny, nx), dtype=bool)})
        space = RooftopSpace(cells)
        currents = np.arange(space.n_unknowns, dtype=complex)
        prof = current_profile(space, currents, cell)
        # every plane gets the sum of its column, times the cell width
        for k in range(nx - 1):
            idx = [i for i, u in enumerate(space.unknowns) if u.axis == 0 and u.ix == k]
            self.assertAlmostEqual(abs(prof[k] - cell * sum(currents[i] for i in idx)),
                                   0.0, places=12)


if __name__ == "__main__":
    unittest.main()
