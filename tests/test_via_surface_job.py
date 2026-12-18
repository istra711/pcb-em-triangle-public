"""The job-level surface via: passive and transmitting at 1 GHz.

The kernel/self tests live in ``test_via_surface.py``; this one pins the
``solver.via_surface`` integration on the 6 mm series link (dense path).
Thin wire reads 0.105; the surface-averaged junction reads ~0.55 and is
passive.
"""
from __future__ import annotations

import json
import pathlib
import sys
import tempfile
import unittest

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))

from mom2d.job import run_job  # noqa: E402
from mom2d.touchstone import read_touchstone_file  # noqa: E402

H = 0.766e-3
CELL = 0.5


def _mask():
    nx, ny = 12, 8
    m = np.ones((ny, nx), dtype=bool)
    for iy in range(ny):
        y = 1.0 + (iy + 0.5) * CELL
        for ix in range(nx):
            x = (ix + 0.5) * CELL
            if (x - 4.75) ** 2 + (y - 2.75) ** 2 < 0.4 ** 2:
                m[iy, ix] = False
    return m


def _job(surface, f_hz=1e9, excess_f_hz=None):
    job = {
        "version": 1,
        "stackup": {"layers": [{"h_mm": H * 1e3, "eps_r": 3.66,
                                "tan_d": 0.0}],
                    "top": "open", "bottom": "pec"},
        "copper_z_mm": {"1": H * 1e3 / 3.0, "2": 2.0 * H * 1e3 / 3.0},
        "grid": {"cell_mm": CELL, "extent_mm": [0.0, 1.0, 6.0, 5.0]},
        "copper": {
            "0": [{"x0_mm": 0.0, "y0_mm": 2.5, "x1_mm": 6.0,
                   "y1_mm": 3.0}],
            "2": [{"x0_mm": 0.0, "y0_mm": 2.5, "x1_mm": 6.0,
                   "y1_mm": 3.0}],
        },
        "copper_masks": {"1": {"file": "g.npy", "cell_mm": CELL,
                               "extent_mm": [0.0, 1.0, 6.0, 5.0]}},
        "vias": [
            {"layer": 1, "x_mm": x, "y_mm": y, "r_mm": 0.25}
            for x in (0.75, 5.25) for y in (2.25, 3.75)
        ] + [{"layer": 0, "to_layer": 2, "x_mm": 4.75, "y_mm": 2.75,
              "r_mm": 0.25}],
        "ports": [{"name": "P1", "type": "line", "layer": 0, "x_mm": 0.0,
                   "y_mm": 2.75},
                  {"name": "P2", "type": "line", "layer": 2, "x_mm": 6.0,
                   "y_mm": 2.75}],
        "sweep": {"f_hz": [f_hz]},
        "solver": {"z0": 50.0, "horizontal": "dense", "n_z": 11,
                   "nseg": 2},
    }
    if surface:
        option = {"excess": "axis", "dynamic": False}
        if excess_f_hz is not None:
            option["excess_f_hz"] = excess_f_hz
        job["solver"]["via_surface"] = option
    return job


class SurfaceViaJob(unittest.TestCase):
    # solver.via_surface is deprecated (2026-12-18): it compensated the legacy
    # full-rooftop via weld and only runs with via_weld = "legacy", which
    # these regression tests set to reproduce the historical numbers.
    def _run(self, surface, f_hz=1e9, excess_f_hz=None):
        with tempfile.TemporaryDirectory() as tmp:
            d = pathlib.Path(tmp)
            np.save(d / "g.npy", _mask())
            p = d / "link.json"
            job = _job(surface, f_hz, excess_f_hz)
            if surface:
                job["solver"]["via_weld"] = "legacy"
            p.write_text(json.dumps(job), encoding="utf-8")
            out = d / "link.s2p"
            rep = run_job(p, out=out)
            _, s, _ = read_touchstone_file(str(out))
        return rep, s[0]

    def test_surface_via_is_passive_and_transmits(self):
        rep, s = self._run(True)
        self.assertEqual(rep["via_surface"]["vias"], 1)
        self.assertGreater(abs(s[1, 0]), 0.4)
        self.assertLess(abs(s[0, 0]) ** 2 + abs(s[1, 0]) ** 2, 1.001)
        self.assertLess(abs(s[0, 1] - s[1, 0]), 1e-9)

    def test_thin_wire_is_the_low_transmission_reference(self):
        # The legacy full-rooftop weld is what via_surface was calibrated
        # against: thin wire 0.105.  With the default charge-neutral weld
        # (ADR 0016 follow-up) the same thin-wire link transmits 0.989.
        with tempfile.TemporaryDirectory() as tmp:
            d = pathlib.Path(tmp)
            np.save(d / "g.npy", _mask())
            for weld, check in (("legacy", lambda v: v < 0.2),
                                ("auto", lambda v: v > 0.95)):
                job = _job(False)
                job["solver"]["via_weld"] = weld
                p = d / f"{weld}.json"
                p.write_text(json.dumps(job), encoding="utf-8")
                out = d / f"{weld}.s2p"
                rep = run_job(p, out=out)
                _, s, _ = read_touchstone_file(str(out))
                self.assertTrue(check(abs(s[0, 1, 0])), (weld, abs(s[0, 1, 0])))
                self.assertEqual(rep["weld_charge_max"],
                                 1.0 if weld == "legacy" else 0.0)

    def test_surface_via_is_deprecated_outside_the_legacy_weld(self):
        from mom2d.job import JobError
        rep, _ = self._run(True)
        self.assertEqual(rep["via_weld"], "legacy")
        self.assertEqual(rep["weld_charge_max"], 1.0)
        with tempfile.TemporaryDirectory() as tmp:
            d = pathlib.Path(tmp)
            np.save(d / "g.npy", _mask())
            for weld in ("auto", "neutral"):
                job = _job(True)
                job["solver"]["via_weld"] = weld
                p = d / f"{weld}.json"
                p.write_text(json.dumps(job), encoding="utf-8")
                with self.assertRaises(JobError):
                    run_job(p, out=d / f"{weld}.s2p")

    def test_neutral_thin_wire_matches_transmission_line_model(self):
        # tools/check_via_link_tl.py: independent ABCD model (Hammerstad
        # microstrip, Cohn stripline, open stubs, 0.3 nH via) at 1 GHz:
        # 0.9884 / -23.14 deg; job 0.9890 / -22.61 deg.
        sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]
                               / "tools"))
        import check_via_link_tl as tl
        ref, _ = tl.tl_model(1e9, 0.3)
        rep, s = tl.run_link(1e9)
        s21 = complex(s[1, 0])
        self.assertEqual(rep["weld_charge_max"], 0.0)
        self.assertLess(abs(abs(s21) - abs(ref)), 0.02)
        self.assertLess(abs(np.degrees(np.angle(s21 / ref))), 6.0)

    def test_static_excess_transmits_at_3ghz(self):
        rep, s = self._run(True, f_hz=3e9, excess_f_hz=1e6)
        self.assertEqual(rep["via_surface"]["excess_f_hz"], 1e6)
        self.assertGreater(abs(s[1, 0]), 0.9)
        self.assertLess(abs(s[0, 0]) ** 2 + abs(s[1, 0]) ** 2, 1.001)


if __name__ == "__main__":
    unittest.main()
