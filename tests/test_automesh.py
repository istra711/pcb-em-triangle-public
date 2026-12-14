"""Automatic boundary-cell refinement from vector copper coverage."""

from __future__ import annotations

import copy
import io
import json
import pathlib
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout

import numpy as np

from mom2d.automesh import (coverage_fraction, plan_partial_cells,
                            select_auto_factor, snap_fine_mask)
from mom2d.cli import main
from mom2d.gui.state import PortSpec, Project, RectSpec
from mom2d.job import JobError, _apply_overrides, build, load_job
from mom2d.layout import save_mask


AUTO = {
    "version": 1,
    "stackup": {"layers": [{"h_mm": 0.508, "eps_r": 3.66, "tan_d": 0.0}],
                "top": "open", "bottom": "pec"},
    "grid": {"cell_mm": 0.5, "extent_mm": [0.0, 0.0, 2.0, 1.5]},
    "copper": {"0": [{"x0_mm": 0.0, "y0_mm": 0.6,
                      "x1_mm": 2.0, "y1_mm": 1.15}]},
    "ports": [
        {"name": "P1", "type": "line", "layer": 0, "x_mm": 0.0, "y_mm": 1.0},
        {"name": "P2", "type": "line", "layer": 0, "x_mm": 2.0, "y_mm": 1.0},
    ],
    "sweep": {"f_hz": [1e9]},
    "solver": {"z0": 50.0, "horizontal": "dense",
               "subgrid": {"factor": 2, "auto": True}},
}


def _write(tmp, spec, name="job.json"):
    path = pathlib.Path(tmp) / name
    path.write_text(json.dumps(spec), encoding="utf-8")
    return path


class CoverageHelpers(unittest.TestCase):
    def test_union_area_does_not_double_count_overlap(self):
        box = (0.0, 0.0, 2.0, 1.0)
        rects = [(0.0, 0.0, 1.5, 1.0), (0.5, 0.0, 2.0, 1.0)]
        self.assertAlmostEqual(coverage_fraction(rects, *box), 1.0)

    def test_coverage_fraction_half_cell(self):
        self.assertAlmostEqual(
            coverage_fraction([(0.0, 0.0, 0.5, 1.0)], 0.0, 0.0, 1.0, 1.0),
            0.5)

    def test_auto_factor_chooses_smallest_within_tolerance(self):
        rects = {0: [(0.0, 0.0, 0.4, 1.0)]}
        extent = (0.0, 0.0, 1.0, 1.0)
        plan = plan_partial_cells(rects, extent, 1.0, factor=2)
        choice = select_auto_factor(
            rects, extent, 1.0, plan.patch_cells, tolerance=0.30)
        self.assertEqual(choice.factor, 2)
        self.assertAlmostEqual(choice.relative_area_error, 0.25)
        self.assertEqual([f for f, _e in choice.tested], [2])

        choice = select_auto_factor(
            rects, extent, 1.0, plan.patch_cells, tolerance=0.10)
        self.assertEqual(choice.factor, 8)
        self.assertFalse(choice.fallback)
        self.assertAlmostEqual(choice.relative_area_error, 0.0625)
        self.assertEqual([f for f, _e in choice.tested], [2, 4, 8])

        choice = select_auto_factor(
            rects, extent, 1.0, plan.patch_cells, tolerance=0.05)
        self.assertEqual(choice.factor, 8)
        self.assertTrue(choice.fallback)

    def test_auto_factor_tolerance_is_validated(self):
        rects = {0: [(0.0, 0.0, 0.4, 1.0)]}
        extent = (0.0, 0.0, 1.0, 1.0)
        plan = plan_partial_cells(rects, extent, 1.0, factor=2)
        with self.assertRaises(ValueError):
            select_auto_factor(rects, extent, 1.0, plan.patch_cells,
                               tolerance=1.1)

    def test_plan_finds_only_partial_cells_and_merges_runs(self):
        plan = plan_partial_cells(
            {0: [(0.25, 0.25, 2.75, 1.25)]},
            (0.0, 0.0, 3.0, 1.5), 0.5, factor=2)
        self.assertEqual(plan.partial_cells, 14)
        self.assertEqual(plan.patch_cells, (
            (0, 0, 6, 1), (0, 1, 1, 2), (5, 1, 6, 2), (0, 2, 6, 3)))
        self.assertEqual(len(plan.patches), 4)
        self.assertTrue(plan.active)

    def test_no_partial_cells_is_uniform(self):
        plan = plan_partial_cells(
            {0: [(0.0, 0.0, 3.0, 1.5)]}, (0.0, 0.0, 3.0, 1.5), 0.5)
        self.assertEqual(plan.partial_cells, 0)
        self.assertFalse(plan.active)
        self.assertIn("uniform", plan.note)

    def test_snap_thresholds_and_middle_band(self):
        fine = np.zeros((2, 2), dtype=bool)
        out, stats = snap_fine_mask(
            [(0.0, 0.0, 0.3, 1.0)], (0.0, 0.0, 1.0, 1.0), 1.0, 2,
            ((0, 0, 1, 1),), fine, 0.75, 1.0 / 3.0)
        # The 0.3-wide strip covers 60 % of the first fine column and 0 % of
        # the second: the middle band keeps the old (False) sample.
        self.assertEqual(stats.filled, 0)
        self.assertEqual(stats.removed, 2)
        self.assertEqual(stats.middle, 2)
        self.assertFalse(out.any())

        out2, stats2 = snap_fine_mask(
            [(0.0, 0.0, 0.4, 1.0)], (0.0, 0.0, 1.0, 1.0), 1.0, 2,
            ((0, 0, 1, 1),), np.ones((2, 2), dtype=bool), 0.75, 1.0 / 3.0)
        self.assertEqual(stats2.filled, 2)
        self.assertEqual(stats2.removed, 2)
        self.assertTrue(out2[:, 0].all())
        self.assertFalse(out2[:, 1].any())


class BuildAuto(unittest.TestCase):
    def test_partial_auto_build_and_gui_estimate_agree(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = _write(tmp, AUTO)
            model = build(load_job(path))
        sub = model.report["subgrid"]
        self.assertTrue(sub["refined"])
        self.assertTrue(sub["auto"])
        self.assertGreater(sub["partial_cells"], 0)
        self.assertGreater(sub["snapped"]["middle"], 0)
        self.assertEqual(sub["fine_cell_mm"], 0.25)

        project = Project()
        project.cell_mm = 0.5
        project.extent_mm = (0.0, 0.0, 2.0, 1.5)
        project.rects = [RectSpec(0, 0.0, 0.6, 2.0, 1.15)]
        project.ports = [
            PortSpec("P1", "line", 0, 0.0, 1.0),
            PortSpec("P2", "line", 0, 2.0, 1.0),
        ]
        project.solver["horizontal"] = "dense"
        project.solver["subgrid"] = {"factor": 2, "auto": True}
        estimate = project.estimate_mesh()
        self.assertEqual(estimate["cells"], tuple(model.report["cells"]))
        self.assertEqual(estimate["unknowns"], model.report["unknowns"])

    def test_auto_factor_build_and_gui_estimate_agree(self):
        spec = copy.deepcopy(AUTO)
        spec["solver"]["subgrid"] = {
            "factor": "auto", "auto": True,
            "auto_factor_tolerance": 0.10}
        with tempfile.TemporaryDirectory() as tmp:
            model = build(load_job(_write(tmp, spec)))
        sub = model.report["subgrid"]
        self.assertEqual(sub["factor"], 4)
        self.assertEqual(sub["fine_cell_mm"], 0.125)
        self.assertEqual(sub["factor_auto"]["selected"], 4)
        self.assertFalse(sub["factor_auto"]["fallback"])
        self.assertAlmostEqual(
            sub["factor_auto"]["relative_area_error"], 0.0909090909,
            places=8)
        self.assertEqual(
            [entry["factor"] for entry in sub["factor_auto"]["tested"]],
            [2, 4])

        project = Project()
        project.cell_mm = 0.5
        project.extent_mm = (0.0, 0.0, 2.0, 1.5)
        project.rects = [RectSpec(0, 0.0, 0.6, 2.0, 1.15)]
        project.ports = [
            PortSpec("P1", "line", 0, 0.0, 1.0),
            PortSpec("P2", "line", 0, 2.0, 1.0),
        ]
        project.solver["horizontal"] = "dense"
        project.solver["subgrid"] = {
            "factor": "auto", "auto": True,
            "auto_factor_tolerance": 0.10}
        estimate = project.estimate_mesh()
        self.assertEqual(estimate["cells"], tuple(model.report["cells"]))
        self.assertEqual(estimate["unknowns"], model.report["unknowns"])
        self.assertEqual(estimate["subgrid"].factor, 4)
        self.assertEqual(estimate["cell_mm"], 0.125)

    def test_auto_factor_project_roundtrip(self):
        project = Project()
        project.cell_mm = 0.5
        project.extent_mm = (0.0, 0.0, 2.0, 1.5)
        project.rects = [RectSpec(0, 0.0, 0.6, 2.0, 1.15)]
        project.ports = [
            PortSpec("P1", "line", 0, 0.0, 1.0),
            PortSpec("P2", "line", 0, 2.0, 1.0),
        ]
        project.solver["subgrid"] = {
            "factor": "auto", "auto": True,
            "auto_factor_tolerance": 0.07,
            "fill_threshold": 0.8, "remove_threshold": 0.4}
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / "auto_factor.json"
            project.save_job(path)
            loaded = Project.load_job(path)
        self.assertEqual(loaded.solver["subgrid"], {
            "factor": "auto", "auto": True,
            "auto_factor_tolerance": 0.07,
            "fill_threshold": 0.8, "remove_threshold": 0.4})

    def test_auto_factor_needs_auto_mode_and_valid_tolerance(self):
        spec = copy.deepcopy(AUTO)
        spec["solver"]["subgrid"] = {"factor": "auto"}
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(JobError):
                build(load_job(_write(tmp, spec, "no_auto.json")))
        spec["solver"]["subgrid"] = {
            "factor": "auto", "auto": True,
            "auto_factor_tolerance": 1.5}
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(JobError):
                build(load_job(_write(tmp, spec, "bad_tol.json")))

    def test_no_partial_auto_is_the_uniform_mesh(self):
        aligned = copy.deepcopy(AUTO)
        aligned["copper"]["0"][0]["y0_mm"] = 0.5
        aligned["copper"]["0"][0]["y1_mm"] = 1.0
        aligned["ports"][0]["y_mm"] = 0.75
        aligned["ports"][1]["y_mm"] = 0.75
        plain = copy.deepcopy(aligned)
        plain["solver"].pop("subgrid")
        with tempfile.TemporaryDirectory() as tmp:
            r_auto = build(load_job(_write(tmp, aligned, "auto.json"))).report
            r_plain = build(load_job(_write(tmp, plain, "plain.json"))).report
        self.assertFalse(r_auto["subgrid"]["refined"])
        self.assertEqual(r_auto["subgrid"]["patches"], [])
        self.assertEqual(r_auto["cells"], r_plain["cells"])
        self.assertEqual(r_auto["unknowns"], r_plain["unknowns"])

    def test_auto_refuses_vias_when_patches_would_exist(self):
        spec = copy.deepcopy(AUTO)
        spec["vias"] = [{"layer": 0, "x_mm": 1.0, "y_mm": 1.0,
                         "r_mm": 0.05}]
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(JobError):
                build(load_job(_write(tmp, spec)))

    def test_auto_refuses_raster_only_copper(self):
        spec = copy.deepcopy(AUTO)
        spec.pop("copper")
        spec["copper_masks"] = {
            "0": {"file": "mask.npz", "cell_mm": 0.5,
                  "extent_mm": [0.0, 0.0, 2.0, 1.5]}}
        spec["ports"][0].update({"y_mm": 0.75})
        spec["ports"][1].update({"y_mm": 0.75})
        with tempfile.TemporaryDirectory() as tmp:
            mask = np.zeros((3, 4), dtype=bool)
            mask[1, :] = True
            save_mask(pathlib.Path(tmp) / "mask.npz", mask,
                      (0.0, 0.0, 2.0, 1.5), 0.5)
            with self.assertRaises(JobError):
                build(load_job(_write(tmp, spec)))

    def test_invalid_auto_thresholds_are_refused(self):
        spec = copy.deepcopy(AUTO)
        spec["solver"]["subgrid"] = {
            "factor": 2, "auto": True,
            "remove_threshold": 0.9, "fill_threshold": 0.5}
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(JobError):
                build(load_job(_write(tmp, spec)))

    def test_cli_and_run_overrides_select_auto(self):
        spec = copy.deepcopy(AUTO)
        spec["solver"].pop("subgrid")
        with tempfile.TemporaryDirectory() as tmp:
            path = _write(tmp, spec)
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                self.assertEqual(
                    main(["run", str(path), "--check", "--mesh", "auto",
                          "--subgrid-factor", "4"]), 0)
            job = load_job(path)
            _apply_overrides(job, None, None, None, mesh="auto",
                             subgrid_factor=4)
            self.assertEqual(job.solver["subgrid"], {
                "factor": 4, "auto": True})
            _apply_overrides(job, None, None, None, mesh="subgrid")
            self.assertNotIn("auto", job.solver["subgrid"])
            self.assertEqual(job.solver["subgrid"]["factor"], 4)
            _apply_overrides(job, None, None, None, mesh="uniform")
            self.assertNotIn("subgrid", job.solver)
            _apply_overrides(job, None, None, None, mesh="auto",
                             subgrid_factor="auto",
                             subgrid_factor_tol=0.2)
            self.assertEqual(job.solver["subgrid"], {
                "factor": "auto", "auto": True,
                "auto_factor_tolerance": 0.2})
            _apply_overrides(job, None, None, None, mesh="subgrid")
            self.assertNotIn("auto", job.solver["subgrid"])
            self.assertEqual(job.solver["subgrid"]["factor"], 2)
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                self.assertEqual(
                    main(["run", str(path), "--check", "--mesh", "auto",
                          "--subgrid-factor", "auto",
                          "--subgrid-factor-tol", "0.2"]), 0)


if __name__ == "__main__":
    unittest.main()
