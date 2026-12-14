"""Phase 3: S/ABCD round-trip, renormalisation, and the two-line extraction.

The synthetic line has a known `gamma` and `zc`, so the extraction is gated on
the exact answer, not on a solver run.
"""

from __future__ import annotations

import pathlib
import sys
import unittest

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from mom2d.deembed import (abcd_to_s, cascade_2port, deembed_2port_fixture,  # noqa: E402
                           deembed_line, deembed_series_ports,
                           deembed_shunt_ports, ideal_line_s, line_line,
                           renormalize, s_to_abcd, shift_reference_planes)
from mom2d.sparams import s_to_z, z_to_s  # noqa: E402

C0 = 299792458.0
Z0 = 50.0
ZC = 50.0
GAMMA = 0.1 + 1j * 200.0
L1 = 0.010
L2 = 0.020
F = 1.0e9


class Deembed(unittest.TestCase):
    def test_s_abcd_roundtrip(self):
        s = ideal_line_s(ZC, GAMMA, L2, Z0)
        back = abcd_to_s(s_to_abcd(s, Z0), Z0)
        self.assertLess(np.max(np.abs(back - s)), 1e-13)

    def test_renormalize_one_port(self):
        # a 75 ohm resistor at 50 ohm reads 0.2; at 75 ohm it reads 0.
        s = np.array([[0.2 + 0.0j]])
        self.assertAlmostEqual(abs(renormalize(s, Z0, 75.0)[0, 0]), 0.0,
                               delta=1e-15)
        # a 50 ohm resistor (S = 0 at 50) read at 75 is (50-75)/(50+75)
        s2 = renormalize(np.array([[0.0 + 0.0j]]), Z0, 75.0)
        self.assertAlmostEqual(s2[0, 0].real, (Z0 - 75.0) / (Z0 + 75.0),
                               places=14)

    def test_line_line_recovers_the_line(self):
        s1 = ideal_line_s(ZC, GAMMA, L1, Z0)
        s2 = ideal_line_s(ZC, GAMMA, L2, Z0)
        g, zc, alpha, beta = line_line(s1, s2, L1, L2, Z0)
        self.assertAlmostEqual(g.real, GAMMA.real, places=10)
        self.assertAlmostEqual(g.imag, GAMMA.imag, places=6)
        self.assertAlmostEqual(alpha, GAMMA.real, places=10)
        self.assertAlmostEqual(beta, GAMMA.imag, places=6)
        self.assertAlmostEqual(zc.real, ZC, places=8)
        self.assertAlmostEqual(zc.imag, 0.0, places=8)

    def test_deembed_returns_the_ideal_line(self):
        s1 = ideal_line_s(ZC, GAMMA, L1, Z0)
        s2 = ideal_line_s(ZC, GAMMA, L2, Z0)
        sd, info = deembed_line(s1, s2, L1, L2, Z0, F)
        self.assertLess(np.max(np.abs(sd - s2)), 1e-13)
        self.assertAlmostEqual(info["eps_eff"],
                               (GAMMA.imag * C0 / (2 * np.pi * F)) ** 2,
                               places=8)
        self.assertAlmostEqual(info["delay_s"],
                               L2 * GAMMA.imag / (2 * np.pi * F), places=15)

    def test_reference_plane_shift_rotates_every_port_pair(self):
        s = np.array([[0.2 + 0.1j, 0.7 - 0.2j],
                      [0.7 - 0.2j, -0.1 + 0.3j]])
        d = np.array([0.1e-12, 0.2e-12])
        out = shift_reference_planes(s, d, F)
        omega = 2.0 * np.pi * F
        expect = np.empty_like(s)
        for i in range(2):
            for j in range(2):
                expect[i, j] = s[i, j] * np.exp(1j * omega * (d[i] + d[j]))
        self.assertLess(np.max(np.abs(out - expect)), 1e-14)
        # a scalar is one delay on every port
        out1 = shift_reference_planes(s, 0.15e-12, F)
        expect1 = s * np.exp(1j * omega * 2.0 * 0.15e-12)
        self.assertLess(np.max(np.abs(out1 - expect1)), 1e-14)

    def test_reference_plane_shift_rejects_bad_input(self):
        with self.assertRaises(ValueError):
            shift_reference_planes(np.zeros((2, 3)), 0.1e-12, F)
        with self.assertRaises(ValueError):
            shift_reference_planes(np.eye(2, dtype=complex), [0.1e-12], F)
        with self.assertRaises(ValueError):
            shift_reference_planes(np.eye(2, dtype=complex), 0.1e-12, 0.0)

    def test_deembed_renormalizes(self):
        s1 = ideal_line_s(ZC, GAMMA, L1, Z0)
        s2 = ideal_line_s(ZC, GAMMA, L2, Z0)
        sd, _ = deembed_line(s1, s2, L1, L2, Z0, F, z_new=75.0)
        # the ABCD is a property of the physical 2-port, not of the reference;
        # renormalisation must leave it invariant.
        t_old = s_to_abcd(s2, Z0)
        t_new = s_to_abcd(sd, 75.0)
        self.assertLess(np.max(np.abs(t_new - t_old)), 1e-12)

    def test_series_port_fixture_roundtrip(self):
        s = ideal_line_s(ZC, GAMMA, L2, Z0)
        zs = np.array([3.0 + 2.0j, 3.0 + 2.0j])
        z = s_to_z(s, Z0).copy()
        z[np.diag_indices(2)] += zs
        external = z_to_s(z, Z0)
        back = deembed_series_ports(external, zs, Z0)
        self.assertLess(np.max(np.abs(back - s)), 1e-12)

    def test_shunt_port_fixture_roundtrip(self):
        s = ideal_line_s(ZC, GAMMA, L2, Z0)
        ys = np.array([0.004 - 0.002j, 0.004 - 0.002j])
        y = np.linalg.inv(s_to_z(s, Z0))
        y[np.diag_indices(2)] += ys
        external = z_to_s(np.linalg.inv(y), Z0)
        back = deembed_shunt_ports(external, ys, Z0)
        self.assertLess(np.max(np.abs(back - s)), 1e-12)

    def test_2port_fixture_roundtrip(self):
        # fixture is a 2 mm line, DUT is a 10 mm line; the measured cascade
        # must de-embed back to the DUT exactly.
        fixture = ideal_line_s(ZC, GAMMA, 0.002, Z0)
        dut = ideal_line_s(ZC, GAMMA, 0.010, Z0)
        measured = cascade_2port(fixture, dut, Z0)
        measured = cascade_2port(measured, fixture, Z0)
        back = deembed_2port_fixture(measured, fixture, Z0)
        self.assertLess(np.max(np.abs(back - dut)), 1e-12)

    def test_four_port_series_fixture_roundtrip(self):
        s = np.array([
            [0.10 + 0.02j, 0.60 - 0.20j, 0.03 + 0.01j, 0.01 - 0.02j],
            [0.60 - 0.20j, 0.08 - 0.01j, 0.02 + 0.03j, 0.01 + 0.01j],
            [0.03 + 0.01j, 0.02 + 0.03j, 0.11 + 0.01j, 0.55 - 0.25j],
            [0.01 - 0.02j, 0.01 + 0.01j, 0.55 - 0.25j, 0.09 - 0.02j],
        ])
        zs = np.array([1.0 + 0.5j, 2.0 - 0.5j, 1.5 + 0.2j, 0.5 + 0.1j])
        z = s_to_z(s, Z0).copy()
        z[np.diag_indices(4)] += zs
        external = z_to_s(z, Z0)
        back = deembed_series_ports(external, zs, Z0)
        self.assertLess(np.max(np.abs(back - s)), 1e-12)


if __name__ == "__main__":
    unittest.main()
