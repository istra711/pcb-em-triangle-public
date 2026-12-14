"""The 2-D coupled-line reference: open lid, calibrated self-capacitance.

The reference had a grounded lid at 6b, which turns the cross-section into a
parallel-plate guide: the static field then decays exponentially along x and
the far-field coupling was 50 dB below the truth.  These tests pin the two
things that catch that class of error again:

* the self-capacitance against the analytic Hammerstad value -- an absolute
  calibration, independent of the lid;
* the mutual capacitance at 10 mm and 20 mm -- it must follow the algebraic
  (1/s^2) decay of a grounded-plane dipole, not an exponential.

Measured with the old lid: Cm/C(10 mm) = 1.9e-5 and a 6800x drop from 10 to
20 mm.  With the stretched lid: 1.49e-3 and a factor 4 per doubling.  The
``face()`` permittivity fix of 2026-11-04 (see docs/adr/0012-cg-fft.md) then
removed a 4x over-count of the air-side interface flux: Cm/C(10 mm) is
3.85e-4 now, still 20x above the lid's 1.9e-5, and the fall is 4.96.
"""

from __future__ import annotations

import math
import os
import sys
import unittest

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))), "tools"))

from coupled_line import (capacitance_matrix, line_state, s_connected_2port,
                          s_feed_hairpin, s_matrix_4port, s_open_2port,
                          MU0, EPS0)  # noqa: E402

W, B, H2, EPS = 0.5e-3, 0.508e-3, 0.254e-3, 3.66
C0 = 299792458.0


def _hammerstad_c11(w, b):
    """Zero-thickness microstrip Z0 (Hammerstad), then C = 1/(c Z0) in vacuum."""
    z0 = 60.0 * math.log(8.0 * b / w + 0.25 * w / b)
    return 1.0 / (C0 * z0)


class ReferenceCalibration(unittest.TestCase):
    def test_self_capacitance_matches_hammerstad(self):
        c, vac = capacitance_matrix(W, B, H2, 2e-3, 1.0, n=24)
        want = _hammerstad_c11(W, B)
        rel = abs(c[0, 0] - want) / want
        self.assertLess(rel, 0.02, f"C11 {c[0,0]*1e12:.3f} vs {want*1e12:.3f} pF/m")

    def test_mutual_capacitance_is_algebraic_not_exponential(self):
        c10, _ = capacitance_matrix(W, B, H2, 10e-3, EPS, n=24)
        c20, _ = capacitance_matrix(W, B, H2, 20e-3, EPS, n=24)
        r10 = abs(c10[0, 1] / c10[0, 0])
        r20 = abs(c20[0, 1] / c20[0, 0])
        # a grounded lid read 1.9e-5 here; the corrected interface reads 3.85e-4
        self.assertGreater(r10, 1e-4, f"Cm/C(10 mm) = {r10:.2e}")
        # 1/s^2 is a factor 4 per doubling; the old lid gave 6800
        self.assertGreater(r10 / r20, 2.5, f"fall 10->20 mm = {r10/r20:.1f}")
        self.assertLess(r10 / r20, 8.0, f"fall 10->20 mm = {r10/r20:.1f}")

    def test_vacuum_matrix_does_not_depend_on_eps_r(self):
        # C_vac feeds L = mu0 eps0 inv(C_vac), so a dielectric leak into the
        # "vacuum" pass silently corrupts the inductance and therefore the
        # phase velocity.  The interface fix of 2026-11-04 did exactly that
        # for one commit; this gate is what catches it.
        c1, v1 = capacitance_matrix(W, B, H2, 2e-3, 1.0, n=24)
        c2, v2 = capacitance_matrix(W, B, H2, 2e-3, 4.4, n=24)
        np.testing.assert_allclose(v2, v1, rtol=1e-12,
                                   err_msg="C_vac moved with eps_r")
        np.testing.assert_allclose(c1, v1, rtol=1e-12,
                                   err_msg="eps_r=1 is not vacuum")
        self.assertGreater(abs(c2[0, 0] / v2[0, 0] - 1.0), 0.1)

    def test_coplanar_traces_are_two_conductors(self):
        # with h2 = 0 both traces sit on one row; the reference used to key a
        # conductor by its row, so they collapsed into one (2026-11-05)
        c, vac = capacitance_matrix(W, B, 0.0, 2e-3, EPS, n=24)
        self.assertLess(c[0, 1], 0.0, "mutual capacitance must be negative")
        self.assertAlmostEqual(c[0, 0], c[1, 1], delta=0.02 * c[0, 0])
        self.assertGreater(abs(c[0, 1] / c[0, 0]), 1e-3)

    def test_line_state_matches_the_drive_boundary_conditions(self):
        # the de-embedding probe reads the 2-D at arbitrary planes, so the
        # state it returns has to obey the same source/termination as S.
        c, vac = capacitance_matrix(W, B, H2, 2e-3, EPS, n=24)
        V0, _ = line_state(c, vac, 6e-3, 1e9, 0.0)
        self.assertAlmostEqual(abs(V0[0] - 1.0), 0.0, places=9)
        VL, IL = line_state(c, vac, 6e-3, 1e9, 6e-3)
        np.testing.assert_allclose(VL - 50.0 * IL, np.zeros(2), atol=1e-9)

    def test_s_matrix_4port_is_reciprocal_and_unitary(self):
        # the lossless 4-port: S = 2V - 1 at every port, so S is symmetric and
        # every column is a unit vector.  This is the property that separates
        # it from the ideal-source "transfer" matrix, which is neither.
        c, vac = capacitance_matrix(W, B, H2, 2e-3, EPS, n=24)
        S = s_matrix_4port(c, vac, 6e-3, 1e9)
        self.assertLess(float(np.abs(S - S.T).max()), 1e-12)
        for k in range(4):
            self.assertAlmostEqual(float(np.sum(np.abs(S[:, k]) ** 2)),
                                   1.0, places=10)


class ConnectedPair(unittest.TestCase):
    def test_decoupled_pair_even_open_odd_short(self):
        # No coupling: the floating joint is an open for the even mode and a
        # short for the odd mode.  The pair is a symmetric two-port, so
        # S11 = (Ge + Go)/2 and S21 = (Ge - Go)/2, with the input reflections
        # of the mismatched (Zc != 50 ohm) open and short stubs.
        c = np.diag([3.0e-10, 3.0e-10])
        vac = np.diag([1.0e-10, 1.0e-10])
        length, freq, z0 = 15e-3, 1e9, 50.0
        L = MU0 * EPS0 * np.linalg.inv(vac)
        zc = np.sqrt(L[0, 0] / c[0, 0])
        theta = 2.0 * np.pi * freq * np.sqrt(L[0, 0] * c[0, 0]) * length
        zin_e = -1j * zc / np.tan(theta)
        zin_o = 1j * zc * np.tan(theta)
        ge = (zin_e - z0) / (zin_e + z0)
        go = (zin_o - z0) / (zin_o + z0)
        expected = np.array([[(ge + go) / 2.0, (ge - go) / 2.0],
                             [(ge - go) / 2.0, (ge + go) / 2.0]])
        S = s_connected_2port(c, vac, length, freq, z0)
        np.testing.assert_allclose(S, expected, atol=1e-12)
        np.testing.assert_allclose(S.conj().T @ S, np.eye(2), atol=1e-12)


class FeedHairpin(unittest.TestCase):
    def test_matched_decoupled_feed_is_a_through(self):
        # The feed is decoupled from the arms and matched: S11 = 0 and
        # S21 = exp(-j beta L), independent of what the arms do.
        c = np.diag([3.0e-10] * 3)
        vac = np.diag([MU0 * EPS0 / (3.0e-10 * 50.0 ** 2)] * 3)
        length, freq = 15e-3, 1e9
        L = MU0 * EPS0 / vac[0, 0]
        beta = 2.0 * np.pi * freq * np.sqrt(L * c[0, 0])
        S = s_feed_hairpin(c, vac, length, freq)
        self.assertAlmostEqual(abs(S[0, 0]), 0.0, places=12)
        self.assertAlmostEqual(abs(S[1, 0] - np.exp(-1j * beta * length)),
                               0.0, places=12)
        np.testing.assert_allclose(S.conj().T @ S, np.eye(2), atol=1e-12)

    def test_three_conductor_matrix_is_reciprocal_and_unitary(self):
        c, vac = capacitance_matrix(
            W, B, 0.0, 1e-3, EPS, n=24,
            positions=[(0.0, 0.0), (1e-3, 0.0), (2e-3, 0.0)])
        self.assertLess(float(np.abs(c - c.T).max()), 1e-15)
        S = s_feed_hairpin(c, vac, 6e-3, 1e9)
        self.assertLess(float(np.abs(S - S.T).max()), 1e-12)
        np.testing.assert_allclose(S.conj().T @ S, np.eye(2), atol=1e-12)


class OpenEndedPair(unittest.TestCase):
    def test_decoupled_pair_reduces_to_one_open_stub(self):
        # With no coupling the open-ended 2-port is two independent open
        # stubs: zero transmission and the single-line reflection.  This is
        # the analytic anchor for the open-ended reference used by the
        # hairpin first step.
        c = np.diag([3.0e-10, 3.0e-10])
        vac = np.diag([1.0e-10, 1.0e-10])
        length, freq, z0 = 15e-3, 1e9, 50.0
        L = MU0 * EPS0 * np.linalg.inv(vac)
        beta = 2.0 * np.pi * freq * np.sqrt(L[0, 0] * c[0, 0])
        zc = np.sqrt(L[0, 0] / c[0, 0])
        y = 1j * np.tan(beta * length) / zc
        s11 = (1.0 - z0 * y) / (1.0 + z0 * y)
        S = s_open_2port(c, vac, length, freq, z0)
        self.assertAlmostEqual(abs(S[0, 1]), 0.0, places=14)
        self.assertAlmostEqual(S[0, 0].real, s11.real, places=12)
        self.assertAlmostEqual(S[0, 0].imag, s11.imag, places=12)
        np.testing.assert_allclose(S.conj().T @ S, np.eye(2), atol=1e-12)
        self.assertAlmostEqual(abs(S[0, 0]), 1.0, places=12)


if __name__ == "__main__":
    unittest.main()
