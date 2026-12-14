"""The two-port record: the arithmetic that does not need an assembly."""

from __future__ import annotations

import pathlib
import sys
import unittest

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))

from mom2d.greens.layered import LayeredGreen
from mom2d.stackup import Layer, Stackup
from mom2d.two_port import LineTwoPort, matched_line_two_port


class TestLineTwoPort(unittest.TestCase):
    def make(self, s11, s21):
        return LineTwoPort(freq_hz=1e9, s11=complex(s11), s21=complex(s21),
                           r_load_ohm=50.0, length_m=4e-3, ncell=32, n_rows=1,
                           z0_ref=50.0, load_currents=np.array([0.01]))

    def test_passivity_is_the_power_sum(self):
        tp = self.make(0.1, 0.9)
        self.assertAlmostEqual(tp.passivity, 0.01 + 0.81)

    def test_passive_at_one(self):
        tp = self.make(0.0, 1.0)
        self.assertAlmostEqual(tp.passivity, 1.0)

    def test_summary_mentions_the_three_numbers(self):
        text = self.make(0.01, 1.0).summary()
        self.assertIn("S11", text)
        self.assertIn("S21", text)
        self.assertIn("passivity", text.replace("|S11|^2+|S21|^2", "passivity"))


class MatchedLineFFT(unittest.TestCase):
    def test_fft_matches_dense(self):
        """The matrix-free solve is the same port, load and solution."""
        green = LayeredGreen(
            Stackup((Layer("r", 0.254e-3, eps_r=3.66, tan_delta=0.0),)),
            top="open", bottom="pec")
        kw = dict(n_rows=1, nseg=2, z0_ref=50.0, eps_r=3.66)
        dense = matched_line_two_port(
            green, 8, 0.5e-3, 0.254e-3, 0.05e-3, 1e9, 57.0,
            horizontal="dense", **kw)
        fast = matched_line_two_port(
            green, 8, 0.5e-3, 0.254e-3, 0.05e-3, 1e9, 57.0,
            horizontal="fft", **kw)
        self.assertLess(abs(dense.s11 - fast.s11), 1e-8)
        self.assertLess(abs(dense.s21 - fast.s21), 1e-8)


if __name__ == "__main__":
    unittest.main()
