"""Experimental subgrid basis: CLI switch, reduction and dense fallback."""

from __future__ import annotations

import copy
import io
import json
import pathlib
import sys
import tempfile
import unittest
from contextlib import redirect_stdout

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from mom2d.cli import main                       # noqa: E402
from mom2d.job import JobError, build, load_job, run_job  # noqa: E402
from mom2d.sparams import read_touchstone        # noqa: E402

BASE = {
    "version": 1,
    "stackup": {"layers": [{"h_mm": 0.508, "eps_r": 3.66, "tan_d": 0.0}],
                "top": "open", "bottom": "pec"},
    "grid": {"cell_mm": 0.5, "margin_mm": 1.0},
    "copper": {"0": [{"x0_mm": 0.0, "y0_mm": 0.75,
                      "x1_mm": 6.0, "y1_mm": 2.25}]},
    "ports": [
        {"name": "P1", "type": "line", "layer": 0, "x_mm": 0.0, "y_mm": 1.5},
        {"name": "P2", "type": "line", "layer": 0, "x_mm": 6.0, "y_mm": 1.5},
    ],
    "sweep": {"f_hz": [1e9]},
    "solver": {"z0": 50.0, "horizontal": "dense"},
}


# A tiny line keeps the factor-4 uniform-fine reference cheap.
SMALL = {
    "version": 1,
    "stackup": {"layers": [{"h_mm": 0.508, "eps_r": 3.66, "tan_d": 0.0}],
                "top": "open", "bottom": "pec"},
    "grid": {"cell_mm": 0.5, "margin_mm": 1.0},
    "copper": {"0": [{"x0_mm": 0.0, "y0_mm": 0.75,
                      "x1_mm": 2.0, "y1_mm": 1.25}]},
    "ports": [
        {"name": "P1", "type": "line", "layer": 0, "x_mm": 0.0, "y_mm": 1.0},
        {"name": "P2", "type": "line", "layer": 0, "x_mm": 2.0, "y_mm": 1.0},
    ],
    "sweep": {"f_hz": [1e9]},
    "solver": {"z0": 50.0, "horizontal": "fft"},
}


def _write(tmp, spec, name="job.json"):
    path = pathlib.Path(tmp) / name
    path.write_text(json.dumps(spec), encoding="utf-8")
    return path


def _run(tmp, spec, name="job", **kwargs):
    path = _write(tmp, spec, name + ".json")
    out = pathlib.Path(tmp) / (name + ".s2p")
    report = run_job(path, out=out, **kwargs)
    _, s, _ = read_touchstone(str(out))
    return report, s


class SubgridBasis(unittest.TestCase):
    def test_subgrid_reduces_unknowns_and_keeps_s_close(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = _write(tmp, BASE)
            uniform_out = pathlib.Path(tmp) / "uniform.s2p"
            uniform = run_job(path, out=uniform_out)
            out = pathlib.Path(tmp) / "sub.s2p"
            reduced = run_job(path, out=out, mesh="subgrid",
                              subgrid_factor=2)
            _, s, _ = read_touchstone(str(out))
            _, s0, _ = read_touchstone(str(uniform_out))
        self.assertLess(reduced["unknowns"], uniform["unknowns"])
        self.assertLess(np.abs(s - s0).max(), 0.1)
        self.assertEqual(reduced["subgrid"]["factor"], 2)
        self.assertEqual(reduced["subgrid"]["unknowns_before"],
                         uniform["unknowns"])
        self.assertLess(reduced["residual"][0], 1e-6)
        self.assertLess(reduced["reciprocity"], 1e-8)
        # The prototype is a coarsening: it is allowed to differ, but must not
        # silently turn the line into a short or an open.
        self.assertGreater(abs(s[0, 1, 0]), 0.8)
        self.assertLess(abs(s[0, 1, 0]), 1.05)

    def test_cli_check_accepts_subgrid(self):
        with tempfile.TemporaryDirectory() as tmp:
            spec = dict(BASE)
            spec["solver"] = {"z0": 50.0}          # default is FFT
            path = _write(tmp, spec)
            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = main(["run", str(path), "--check", "--summary",
                           "--mesh", "subgrid", "--subgrid-factor", "2"])
        self.assertEqual(rc, 0)
        self.assertIn("ports", buf.getvalue())
        self.assertIn("max residual", buf.getvalue())

    def test_explicit_local_patch_keeps_fine_unknowns(self):
        with tempfile.TemporaryDirectory() as tmp:
            plain = copy.deepcopy(BASE)
            plain["solver"] = {"z0": 50.0, "horizontal": "dense",
                               "subgrid": {"factor": 2}}
            plain_path = pathlib.Path(tmp) / "plain.json"
            plain_path.write_text(json.dumps(plain), encoding="utf-8")
            plain_out = pathlib.Path(tmp) / "plain.s2p"
            plain_report = run_job(plain_path, out=plain_out)

            patched = copy.deepcopy(plain)
            patched["solver"]["subgrid"]["patches"] = [
                [2.0, 0.5, 4.0, 2.5]]
            patched_path = pathlib.Path(tmp) / "patched.json"
            patched_path.write_text(json.dumps(patched), encoding="utf-8")
            patched_out = pathlib.Path(tmp) / "patched.s2p"
            report = run_job(patched_path, out=patched_out)

        self.assertEqual(report["subgrid"]["patches"],
                         [[2.0, 0.5, 4.0, 2.5]])
        self.assertGreater(report["subgrid"]["fine_unknowns"],
                           plain_report["subgrid"]["fine_unknowns"])
        self.assertGreater(report["subgrid"]["unknowns_after"],
                           plain_report["subgrid"]["unknowns_after"])
        self.assertLess(report["residual"][0], 1e-6)

    def test_fft_reduced_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            spec = dict(BASE)
            spec["solver"] = {"z0": 50.0}       # default FFT
            path = _write(tmp, spec)
            out = pathlib.Path(tmp) / "fft_sub.s2p"
            report = run_job(path, out=out, mesh="subgrid",
                             subgrid_factor=2)
            _, s, _ = read_touchstone(str(out))
        self.assertEqual(report["horizontal"], "fft")
        self.assertLess(report["unknowns"],
                        report["subgrid"]["unknowns_before"])
        self.assertLess(report["residual"][0], 1e-6)
        self.assertGreater(abs(s[0, 1, 0]), 0.8)


class LocalRefinement(unittest.TestCase):
    def test_full_patch_matches_a_uniform_fine_solve(self):
        refined = copy.deepcopy(BASE)
        refined["solver"]["subgrid"] = {
            "factor": 2, "patches": [[0.0, -0.25, 6.0, 3.25]]}
        fine = copy.deepcopy(BASE)
        fine["grid"]["cell_mm"] = 0.25
        with tempfile.TemporaryDirectory() as tmp:
            report_r, s_r = _run(tmp, refined, "refined")
            report_f, s_f = _run(tmp, fine, "fine")
        self.assertTrue(report_r["subgrid"]["refined"])
        self.assertEqual(report_r["unknowns"], report_f["unknowns"])
        self.assertEqual(report_r["subgrid"]["unknowns_before"],
                         report_r["subgrid"]["unknowns_after"])
        self.assertEqual(report_r["base_cell_mm"], 0.5)
        self.assertEqual(report_r["fine_cell_mm"], 0.25)
        self.assertEqual(report_r["base_cells"], [12, 7])
        self.assertEqual(report_r["cells"], [24, 14])
        self.assertLess(float(np.abs(s_r - s_f).max()), 1e-8)

    def test_factor_four_splits_each_normal_cell_into_16_cells(self):
        refined = copy.deepcopy(SMALL)
        refined["solver"]["subgrid"] = {
            "factor": 4, "patches": [[0.0, -0.25, 2.0, 2.25]]}
        fine = copy.deepcopy(SMALL)
        fine["grid"]["cell_mm"] = 0.125
        with tempfile.TemporaryDirectory() as tmp:
            report_r, s_r = _run(tmp, refined, "refined4")
            report_f, s_f = _run(tmp, fine, "fine4")
        self.assertEqual(report_r["fine_cell_mm"], 0.125)
        self.assertEqual(report_r["unknowns"], report_f["unknowns"])
        self.assertEqual(report_r["base_cells"], [4, 5])
        self.assertEqual(report_r["cells"], [16, 20])
        self.assertLess(float(np.abs(s_r - s_f).max()), 1e-8)

    def test_partial_patch_refines_locally_and_stays_passive(self):
        patched = copy.deepcopy(SMALL)
        patched["solver"]["horizontal"] = "dense"
        patched["solver"]["subgrid"] = {
            "factor": 2, "patches": [[1.0, 0.0, 2.0, 1.25]]}
        with tempfile.TemporaryDirectory() as tmp:
            report, s = _run(tmp, patched, "partial")
        sub = report["subgrid"]
        self.assertTrue(sub["refined"])
        self.assertEqual(sub["patches"], [[1.0, 0.0, 2.0, 1.25]])
        self.assertEqual(sub["base_cell_mm"], 0.5)
        self.assertEqual(sub["fine_cell_mm"], 0.25)
        self.assertEqual(sub["base_cells"], [4, 5])
        self.assertEqual(sub["raster_cells"], [8, 10])
        self.assertGreater(sub["unknowns_before"], report["unknowns"])
        self.assertGreater(sub["unknowns_after"], 0)
        self.assertGreater(sub["aggregated_groups"], 0)
        self.assertLess(report["residual"][0], 1e-6)
        self.assertLess(report["reciprocity"], 1e-8)
        self.assertGreater(abs(s[0, 1, 0]), 0.8)
        self.assertLess(abs(s[0, 1, 0]), 1.05)

    def test_fft_reduced_path_with_a_patch(self):
        spec = copy.deepcopy(BASE)
        spec["solver"] = {
            "z0": 50.0,
            "horizontal": "fft",
            "subgrid": {"factor": 2,
                        "patches": [[2.0, 0.75, 4.0, 2.25]]},
        }
        with tempfile.TemporaryDirectory() as tmp:
            report, s = _run(tmp, spec, "fft")
        self.assertEqual(report["horizontal"], "fft")
        self.assertLess(report["unknowns"],
                        report["subgrid"]["unknowns_before"])
        self.assertLess(report["residual"][0], 1e-6)
        self.assertGreater(abs(s[0, 1, 0]), 0.8)

    def test_cli_check_accepts_a_patch(self):
        spec = copy.deepcopy(BASE)
        spec["solver"] = {
            "z0": 50.0,
            "subgrid": {"factor": 2,
                        "patches": [[2.0, 0.75, 4.0, 2.25]]},
        }
        with tempfile.TemporaryDirectory() as tmp:
            path = _write(tmp, spec)
            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = main(["run", str(path), "--check", "--summary",
                           "--mesh", "subgrid", "--subgrid-factor", "2"])
        self.assertEqual(rc, 0)
        self.assertIn("ports", buf.getvalue())
        self.assertIn("max residual", buf.getvalue())

    def test_factor_must_be_two_four_or_eight(self):
        for factor in (3, 16):
            spec = copy.deepcopy(BASE)
            spec["solver"]["subgrid"] = {"factor": factor}
            with tempfile.TemporaryDirectory() as tmp:
                path = _write(tmp, spec)
                with self.assertRaises(JobError):
                    build(load_job(path))

    def test_patches_with_vias_are_refused(self):
        spec = copy.deepcopy(BASE)
        spec["vias"] = [{"layer": 0, "x_mm": 3.0, "y_mm": 1.5,
                         "r_mm": 0.2}]
        spec["solver"]["subgrid"] = {
            "factor": 2, "patches": [[2.0, 0.75, 4.0, 2.25]]}
        with tempfile.TemporaryDirectory() as tmp:
            path = _write(tmp, spec)
            with self.assertRaises(JobError):
                build(load_job(path))


if __name__ == "__main__":
    unittest.main()
