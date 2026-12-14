"""The GUI result label -> S-matrix index mapping."""

from __future__ import annotations

import math
import pathlib
import sys
import unittest

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))

from mom2d.gui.results import (default_labels,  # noqa: E402
                               nearest_frequency_index, reflection_metrics,
                               reflection_traces, smith_reactance_circle,
                               smith_resistance_circle, trace_index,
                               trace_labels)


class ResultTraces(unittest.TestCase):
    def test_two_port_keeps_direction(self):
        # A non-reciprocal device: S12 and S21 are different numbers.  The
        # old listbox parsing read S12 as row 2 / column 1, transposing both.
        s = np.zeros((1, 2, 2), dtype=complex)
        s[0, 0, 0] = 0.1
        s[0, 1, 0] = 0.7          # S21: output 2, input 1
        s[0, 0, 1] = 0.2          # S12: output 1, input 2
        s[0, 1, 1] = 0.3
        labels = {t.label: t for t in trace_labels(2)}
        self.assertEqual((labels["S21"].row, labels["S21"].col), (1, 0))
        self.assertEqual((labels["S12"].row, labels["S12"].col), (0, 1))
        self.assertAlmostEqual(abs(s[0, labels["S21"].row, labels["S21"].col]),
                               0.7)
        self.assertAlmostEqual(abs(s[0, labels["S12"].row, labels["S12"].col]),
                               0.2)

    def test_two_port_defaults_include_reverse_transmission(self):
        labels = default_labels(2)
        self.assertIn("S11", labels)
        self.assertIn("S21", labels)
        self.assertIn("S12", labels)
        self.assertIn("S22", labels)

    def test_ten_or_more_ports_use_unambiguous_labels(self):
        traces = trace_labels(12)
        self.assertEqual(len(traces), 144)
        self.assertEqual(len({t.label for t in traces}), 144)
        self.assertEqual(next(t for t in traces
                              if t.label == "S1_10").row, 0)
        self.assertEqual(next(t for t in traces
                              if t.label == "S1_10").col, 9)
        self.assertEqual(next(t for t in traces
                              if t.label == "S10_1").row, 9)
        self.assertEqual(next(t for t in traces
                              if t.label == "S10_12").col, 11)
        for t in traces:
            self.assertEqual(trace_index(t.label, 12), (t.row, t.col))

    def test_wrong_label_convention_is_refused(self):
        with self.assertRaises(ValueError):
            trace_index("S110", 12)
        with self.assertRaises(ValueError):
            trace_index("S1_2", 2)
        with self.assertRaises(ValueError):
            trace_index("S13", 2)


class SmithChart(unittest.TestCase):
    def test_only_reflections_are_offered(self):
        reflections = reflection_traces(trace_labels(3))
        self.assertEqual([t.label for t in reflections],
                         ["S11", "S22", "S33"])

    def test_nearest_frequency_snaps_to_a_point(self):
        freqs = [1e9, 2e9, 3e9]
        self.assertEqual(nearest_frequency_index(freqs, 1.2e9), 0)
        self.assertEqual(nearest_frequency_index(freqs, 1.7e9), 1)
        self.assertEqual(nearest_frequency_index(freqs, 2.6e9), 2)
        with self.assertRaises(ValueError):
            nearest_frequency_index([], 1e9)

    def test_resistance_circles(self):
        self.assertEqual(smith_resistance_circle(0.0), ((0.0, 0.0), 1.0))
        self.assertEqual(smith_resistance_circle(1.0), ((0.5, 0.0), 0.5))
        center, radius = smith_resistance_circle(3.0)
        self.assertAlmostEqual(center[0], 0.75)
        self.assertAlmostEqual(radius, 0.25)
        with self.assertRaises(ValueError):
            smith_resistance_circle(-0.1)

    def test_reactance_circles(self):
        self.assertEqual(smith_reactance_circle(1.0), ((1.0, 1.0), 1.0))
        self.assertEqual(smith_reactance_circle(-2.0), ((1.0, -0.5), 0.5))
        with self.assertRaises(ValueError):
            smith_reactance_circle(0.0)

    def test_reflection_metrics(self):
        matched = reflection_metrics(0.0)
        self.assertAlmostEqual(matched["mag"], 0.0)
        self.assertAlmostEqual(matched["phase_deg"], 0.0)
        self.assertAlmostEqual(matched["vswr"], 1.0)
        self.assertAlmostEqual(matched["z_real"], 50.0)
        self.assertAlmostEqual(matched["z_imag"], 0.0)

        half = reflection_metrics(0.5)
        self.assertAlmostEqual(half["vswr"], 3.0)
        self.assertAlmostEqual(half["z_real"], 150.0)
        self.assertAlmostEqual(half["z_imag"], 0.0)

        negative = reflection_metrics(-0.5)
        self.assertAlmostEqual(negative["vswr"], 3.0)
        self.assertAlmostEqual(negative["z_real"], 50.0 / 3.0)
        self.assertAlmostEqual(negative["z_imag"], 0.0)

        inductive = reflection_metrics(1j)
        self.assertAlmostEqual(inductive["phase_deg"], 90.0)
        self.assertTrue(math.isinf(inductive["vswr"]))
        self.assertAlmostEqual(inductive["z_real"], 0.0)
        self.assertAlmostEqual(inductive["z_imag"], 50.0)

        opened = reflection_metrics(1.0)
        self.assertTrue(math.isinf(opened["vswr"]))
        self.assertTrue(math.isinf(opened["z_real"]))


if __name__ == "__main__":
    unittest.main()
