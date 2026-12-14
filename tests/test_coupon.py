"""The coupon front-end: a valid coupon becomes a job that builds; the envelope
is refused before the job is written."""

from __future__ import annotations

import json
import pathlib
import sys
import tempfile
import unittest

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "src"))

from coupon import build_job                          # noqa: E402
from mom2d.greens.layered import LayeredGreen         # noqa: E402
from mom2d.job import build, load_job, run_job        # noqa: E402
from mom2d.sparams import read_touchstone             # noqa: E402

SPEC = {
    "version": 1,
    "stackup": {"layers": [{"h_mm": 0.508, "eps_r": 3.66, "tan_d": 0.0}],
                "top": "open", "bottom": "pec"},
    "grid": {"cell_mm": 0.2, "margin_mm": 1.0},
    "coupon": {"length_mm": 6.0, "layer": 0,
               "traces": [{"w_mm": 0.4, "y_mm": 1.5},
                          {"w_mm": 0.4, "y_mm": 2.5}]},
    "sweep_hz": [1e9],
    "solver": {"z0": 50.0},
}


def _write(tmp, job):
    p = pathlib.Path(tmp) / "job.json"
    p.write_text(json.dumps(job), encoding="utf-8")
    return p


class CouponFrontEnd(unittest.TestCase):
    def test_two_traces_become_a_four_port_job(self):
        job = build_job(SPEC)
        self.assertEqual(len(job["copper"]["0"]), 2)
        self.assertEqual([p["name"] for p in job["ports"]],
                         ["P1", "P2", "P3", "P4"])
        with tempfile.TemporaryDirectory() as tmp:
            model = build(load_job(_write(tmp, job)))
            self.assertEqual(model.report["ports"], ["P1", "P2", "P3", "P4"])
            self.assertGreater(model.report["unknowns"], 50)

    def test_nested_table_changes_s_within_gate(self):
        # The nested table is a quadrature change, not an identity: the 15 mm
        # coupon at 1 GHz moved 2.2e-5.  Pin the 6 mm coupon at 5e-5 and keep
        # the per-radius loop as the reference used for this comparison.
        job = build_job(SPEC)
        with tempfile.TemporaryDirectory() as tmp:
            p = _write(tmp, job)
            ref = pathlib.Path(tmp) / "ref.s2p"
            fast = pathlib.Path(tmp) / "fast.s2p"
            orig = LayeredGreen._spatial_interface_nested
            LayeredGreen._spatial_interface_nested = (
                lambda self, rho, f: self._spatial_interface_loop(
                    rho, 0.0, 0.0, f))
            try:
                run_job(p, out=ref)
            finally:
                LayeredGreen._spatial_interface_nested = orig
            run_job(p, out=fast)
            _, a, _ = read_touchstone(str(ref))
            _, b, _ = read_touchstone(str(fast))
            self.assertLess(np.max(np.abs(b - a)), 5e-5)

    def test_bad_coupons_are_refused(self):
        for change, want in (
            ({"coupon": {"length_mm": 6.1,
                         "traces": [{"w_mm": 0.4, "y_mm": 1.5}]}},
             "whole number"),
            ({"coupon": {"length_mm": 6.0,
                         "traces": [{"w_mm": 0.1, "y_mm": 1.5}]}},
             "under one cell"),
            ({"coupon": {"length_mm": 6.0, "layer": 1,
                         "traces": [{"w_mm": 0.4, "y_mm": 1.5}]}},
             "top signal layer"),
            ({"coupon": {"length_mm": 6.0, "vias": [0],
                         "traces": [{"w_mm": 0.4, "y_mm": 1.5}]}},
             "planar"),
        ):
            bad = json.loads(json.dumps(SPEC))
            bad.update(change)
            with self.assertRaises(ValueError) as ctx:
                build_job(bad)
            self.assertIn(want, str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
