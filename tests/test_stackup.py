"""The stackup calculator: the 2-D FD path and the refusals.

The calculator is a tool, not part of the 2.5D solver, so this pins only that it
reaches the validated 2-D capacitance engine and that the unsupported stackups
are refused.  The physics gate is `tools/stackup.py --selftest` at n = 40; here
n = 20 keeps the suite fast, with a wider band.
"""

from __future__ import annotations

import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "src"))

from mom2d.line import hammerstad_microstrip          # noqa: E402
from stackup import _layers_from_json, losses, solve_microstrip   # noqa: E402


class StackupCalculator(unittest.TestCase):
    def test_single_layer_against_hammerstad(self):
        z0, ee, c_sub, c_air = solve_microstrip([(0.8e-3, 4.4)], 0.4e-3, n=20)
        _, z0_h, ee_h = hammerstad_microstrip(0.4e-3, 0.8e-3, 4.4)
        self.assertLess(abs(z0 / z0_h - 1.0), 0.04)
        self.assertLess(abs(ee / ee_h - 1.0), 0.02)
        self.assertGreater(c_sub, c_air)

    def test_loss_table_single_and_multilayer(self):
        z0, ee, _, _ = solve_microstrip([(0.8e-3, 4.4)], 0.4e-3, n=20)
        single = [{"h_mm": 0.8, "eps_r": 4.4, "tan_d": 0.02}]
        out = losses(z0, ee, single, 0.4e-3, [1e9])[0]
        self.assertIsNotNone(out["alpha_d_np_per_m"])
        self.assertGreater(out["alpha_c_np_per_m"], 0.0)
        self.assertAlmostEqual(out["alpha_total_np_per_m"],
                               out["alpha_d_np_per_m"] + out["alpha_c_np_per_m"])
        multi = losses(z0, ee, single + [{"h_mm": 0.25, "eps_r": 2.2,
                                          "tan_d": 0.02}], 0.4e-3, [1e9])[0]
        self.assertIsNone(multi["alpha_d_np_per_m"])
        self.assertIn("not gated", multi["note"])

    def test_stripline_is_refused(self):
        with self.assertRaises(ValueError):
            _layers_from_json({"layers": [{"h_mm": 0.8, "eps_r": 4.4}],
                               "trace": {"w_mm": 0.4, "layer": 1}})


if __name__ == "__main__":
    unittest.main()
