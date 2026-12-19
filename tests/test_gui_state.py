"""GUI project model: job conversion, Gerber import and round trips."""

from __future__ import annotations

import json
import pathlib
import sys
import tempfile
import unittest

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from mom2d.cli import build_parser  # noqa: E402
from mom2d.gui.state import (FAST_SOLVER_TOL, LayerSpec, PortSpec,  # noqa: E402
                             Project, ProjectError, RectSpec, ViaSpec,
                             VIA_WELD_CHOICES, far_field_gui_settings,
                             far_field_log_text, gui_preconditioner_value,
                             gui_via_weld_value)
from mom2d.job import build, load_job  # noqa: E402
from mom2d.step_outline import read_step_outline  # noqa: E402


class GuiState(unittest.TestCase):
    def test_gui_command_is_registered(self):
        args = build_parser().parse_args(["gui", "job.json"])
        self.assertEqual(args.command, "gui")
        self.assertEqual(args.job, "job.json")

    def test_rect_project_roundtrip(self):
        p = Project()
        p.cell_mm = 0.5
        p.rects = [RectSpec(0, 0.0, 0.0, 3.0, 1.5)]
        p.ports = [PortSpec("P1", "line", 0, 0.0, 0.75),
                   PortSpec("P2", "line", 0, 3.0, 0.75)]
        p.vias = [ViaSpec(0, 1.5, 0.75, 0.05)]
        p.freqs_hz = [1e9, 2e9]
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / "job.json"
            p.save_job(path)
            raw = json.loads(path.read_text())
            self.assertEqual(raw["grid"]["extent_mm"], [0.0, 0.0, 3.0, 1.5])
            self.assertEqual(raw["copper"]["0"][0]["x1_mm"], 3.0)
            q = Project.load_job(path)
            job = load_job(path)
            model = build(job, freq_hz=1e9)
        self.assertEqual(q.rects[0].x1_mm, 3.0)
        self.assertEqual(q.freqs_hz, [1e9, 2e9])
        self.assertEqual(len(q.vias), 1)
        self.assertAlmostEqual(q.vias[0].x_mm, 1.5)
        self.assertEqual(model.report["ports"], ["P1", "P2"])
        self.assertEqual(model.report["cells"], [6, 3])

    def test_fast_toeplitz_defaults(self):
        p = Project()
        self.assertEqual(p.solver["toeplitz_direct"], "auto")
        self.assertEqual(p.solver["toeplitz_max_unknowns"], 20000)
        self.assertEqual(p.solver["terminal_workers"], 8)

    def test_toeplitz_solver_options_roundtrip(self):
        p = Project()
        p.cell_mm = 0.1
        p.rects = [RectSpec(0, 0.0, 0.0, 3.0, 1.5)]
        p.ports = [PortSpec("P1", "line", 0, 0.0, 0.75),
                   PortSpec("P2", "line", 0, 3.0, 0.75)]
        p.solver["toeplitz_direct"] = "on"
        p.solver["toeplitz_max_unknowns"] = 20000
        p.solver["terminal_workers"] = 8
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / "job.json"
            p.save_job(path)
            raw = json.loads(path.read_text())
            q = Project.load_job(path)
            job = load_job(path)
        self.assertEqual(raw["solver"]["toeplitz_direct"], "on")
        self.assertEqual(raw["solver"]["toeplitz_max_unknowns"], 20000)
        self.assertEqual(raw["solver"]["terminal_workers"], 8)
        self.assertEqual(q.solver["toeplitz_direct"], "on")
        self.assertEqual(q.solver["toeplitz_max_unknowns"], 20000)
        self.assertEqual(q.solver["terminal_workers"], 8)
        self.assertEqual(job.solver["toeplitz_direct"], "on")
        self.assertEqual(job.solver["toeplitz_max_unknowns"], 20000)
        self.assertEqual(job.solver["terminal_workers"], 8)

    def test_fast_tol_and_preconditioner_defaults_roundtrip(self):
        p = Project()
        self.assertEqual(p.solver["tol"], 1e-9)
        self.assertEqual(p.solver["preconditioner"], "off")
        self.assertEqual(FAST_SOLVER_TOL, 1e-6)
        self.assertEqual(gui_preconditioner_value("off"), "off")
        self.assertEqual(gui_preconditioner_value(""), "off")
        self.assertEqual(gui_preconditioner_value("schwarz"), "schwarz")
        self.assertEqual(gui_preconditioner_value("ras"), "schwarz")
        self.assertEqual(gui_preconditioner_value("schwarz-ras"), "schwarz")
        p.cell_mm = 0.5
        p.rects = [RectSpec(0, 0.0, 0.0, 3.0, 1.5)]
        p.ports = [PortSpec("P1", "line", 0, 0.0, 0.75)]
        p.solver["tol"] = FAST_SOLVER_TOL
        p.solver["preconditioner"] = "schwarz"
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / "job.json"
            p.save_job(path)
            raw = json.loads(path.read_text())
            q = Project.load_job(path)
            job = load_job(path)
        self.assertEqual(raw["solver"]["tol"], 1e-6)
        self.assertEqual(raw["solver"]["preconditioner"], "schwarz")
        self.assertEqual(q.solver["tol"], 1e-6)
        self.assertEqual(q.solver["preconditioner"], "schwarz")
        self.assertEqual(job.solver["tol"], 1e-6)
        self.assertEqual(job.solver["preconditioner"], "schwarz")

    def test_results_are_saved_with_the_project(self):
        p = Project()
        p.cell_mm = 0.5
        p.rects = [RectSpec(0, 0.0, 0.0, 3.0, 1.5)]
        p.ports = [PortSpec("P1", "line", 0, 0.0, 0.75),
                   PortSpec("P2", "line", 0, 3.0, 0.75)]
        p.results = {
            "source": "run.s2p",
            "freq_hz": [1e9],
            "s_real": [[[0.1, 0.9], [0.9, 0.1]]],
            "s_imag": [[[0.0, 0.0], [0.0, 0.0]]],
            "z0": [50.0, 50.0],
        }
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / "job.json"
            p.save_job(path)
            raw = json.loads(path.read_text())
            q = Project.load_job(path)
        self.assertIn("results", raw)
        self.assertNotIn("results", p.job_text())
        self.assertEqual(q.results["source"], "run.s2p")
        self.assertEqual(q.results["freq_hz"], [1e9])
        self.assertEqual(q.results["s_real"][0][0][1], 0.9)

    def test_sweep_range_roundtrip(self):
        for spacing, start, stop, points, want in (
            ("linear", 1e9, 2e9, 3, [1e9, 1.5e9, 2e9]),
            ("log", 1e9, 4e9, 3, [1e9, 2e9, 4e9]),
        ):
            with self.subTest(spacing=spacing):
                p = Project()
                p.cell_mm = 0.5
                p.rects = [RectSpec(0, 0.0, 0.0, 3.0, 1.5)]
                p.ports = [PortSpec("P1", "line", 0, 0.0, 0.75),
                           PortSpec("P2", "line", 0, 3.0, 0.75)]
                p.sweep_mode = "range"
                p.sweep_start_hz = start
                p.sweep_stop_hz = stop
                p.sweep_points = points
                p.sweep_spacing = spacing
                with tempfile.TemporaryDirectory() as tmp:
                    path = pathlib.Path(tmp) / "job.json"
                    p.save_job(path)
                    raw = json.loads(path.read_text())
                    q = Project.load_job(path)
                    job = load_job(path)
                self.assertNotIn("f_hz", raw["sweep"])
                self.assertEqual(raw["sweep"]["start_hz"], start)
                self.assertEqual(raw["sweep"]["stop_hz"], stop)
                self.assertEqual(raw["sweep"]["points"], points)
                self.assertEqual(raw["sweep"]["spacing"], spacing)
                self.assertEqual(q.sweep_mode, "range")
                self.assertEqual(q.sweep_start_hz, start)
                self.assertEqual(q.sweep_stop_hz, stop)
                self.assertEqual(q.sweep_points, points)
                self.assertEqual(q.sweep_spacing, spacing)
                np.testing.assert_allclose(q.freqs_hz, want, rtol=1e-12)
                np.testing.assert_allclose(job.freqs, want, rtol=1e-12)

    def test_fit_cell_resolves_small_copper(self):
        p = Project()
        p.cell_mm = 0.5
        p.rects = [RectSpec(0, 0.0, 0.0, 0.3, 0.3)]
        self.assertAlmostEqual(p.suggested_cell(), 0.02, places=6)
        self.assertEqual(p.suggested_cell(current=0.01), 0.01)
        p.cell_mm = 1.0
        p.rects = [RectSpec(0, 0.0, 0.0, 30.0, 40.0)]
        self.assertEqual(p.suggested_cell(), 1.0)
        p.rects = []
        self.assertIsNone(p.suggested_cell())

    def test_fit_cell_handles_a_narrow_trace(self):
        p = Project()
        p.cell_mm = 0.5
        p.rects = [RectSpec(0, 0.0, 0.0, 50.0, 0.25)]
        self.assertAlmostEqual(p.suggested_cell(), 0.0625, places=6)

    def test_small_rectangle_error_suggests_a_cell(self):
        p = Project()
        p.cell_mm = 0.5
        p.rects = [RectSpec(0, 0.0, 0.0, 0.2, 1.0)]
        p.ports = [PortSpec("P1", "line", 0, 0.0, 0.5)]
        with self.assertRaises(ProjectError) as ctx:
            p.validate()
        text = str(ctx.exception)
        self.assertIn("use cell <=", text)
        self.assertIn("patch", text)

    def test_explicit_extent_needs_two_cells(self):
        p = Project()
        p.cell_mm = 0.5
        p.extent_mm = (0.0, 0.0, 0.5, 0.5)
        p.rects = [RectSpec(0, 0.0, 0.0, 0.5, 0.5)]
        p.ports = [PortSpec("P1", "line", 0, 0.0, 0.25)]
        with self.assertRaises(ProjectError) as ctx:
            p.validate()
        self.assertIn("at least two cells", str(ctx.exception))

    def test_copper_z_mm_and_ground_survive_gui_roundtrip(self):
        raw = {
            "version": 1,
            "stackup": {
                "layers": [{"h_mm": 1.6, "eps_r": 4.4, "tan_d": 0.02}],
                "top": "open", "bottom": "pec",
            },
            "grid": {"cell_mm": 0.5, "margin_mm": 2.0,
                     "extent_mm": [0.0, 0.0, 8.0, 8.0]},
            "copper": {
                "0": [{"x0_mm": 0.0, "y0_mm": 3.0,
                       "x1_mm": 8.0, "y1_mm": 5.0}],
                "1": [{"x0_mm": 0.0, "y0_mm": 0.0,
                       "x1_mm": 8.0, "y1_mm": 8.0}],
            },
            "copper_z_mm": {"1": 1.6},
            "ground": {"mode": "bottom_pec", "layer": 1,
                       "z_mm": 1.6, "reference": "pec"},
            "ports": [{"name": "IN", "type": "line", "layer": 0,
                       "x_mm": 0.0, "y_mm": 4.0}],
            "sweep": {"f_hz": [2.45e9]},
            "solver": {"mesh": "auto"},
        }
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / "meander.mom.json"
            path.write_text(json.dumps(raw), encoding="utf-8")
            project = Project.load_job(path)
            self.assertEqual(project.copper_z_mm, {1: 1.6})
            self.assertEqual(project.ground["mode"], "bottom_pec")

            job_dict = project.to_job(path)
            self.assertEqual(job_dict["copper_z_mm"], {"1": 1.6})
            self.assertEqual(job_dict["ground"]["mode"], "bottom_pec")
            path.write_text(json.dumps(job_dict), encoding="utf-8")

            job = load_job(path)
        self.assertAlmostEqual(job.copper_z[1], 0.0016, places=12)

    def test_triangle_and_vector_jobs_load(self):
        raw = {
            "version": 1,
            "stackup": {"layers": [{"h_mm": 0.5, "eps_r": 3.66}]},
            "grid": {"cell_mm": 0.5, "margin_mm": 0.5},
            "copper": {"0": [{"x0_mm": 0.0, "y0_mm": 0.0,
                              "x1_mm": 3.0, "y1_mm": 1.0}]},
            "ports": [{"name": "P1", "type": "line", "layer": 0,
                       "x_mm": 0.0, "y_mm": 0.5}],
            "sweep": {"f_hz": [1e9]},
            "solver": {"mesh": "triangle", "triangle_max_edge_mm": 0.5},
        }
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / "tri.json"
            path.write_text(json.dumps(raw), encoding="utf-8")
            p = Project.load_job(path)
            self.assertTrue(p.is_triangle())
            p.validate()
            job = p.to_job(path)
            self.assertEqual(job["solver"]["mesh"], "triangle")
            self.assertEqual(job["solver"]["triangle_max_edge_mm"], 0.5)

            raw["copper"] = {}
            raw["ports"] = [
                {"name": "P1", "type": "line", "layer": 0,
                 "x_mm": 0.0, "y_mm": 2.0},
                {"name": "P2", "type": "line", "layer": 0,
                 "x_mm": 3.0, "y_mm": 2.0},
            ]
            raw["copper_polygons"] = {"0": [{
                "points_mm": [[0.0, 0.0], [3.0, 0.0], [3.0, 3.0],
                              [2.0, 3.0], [2.0, 1.0], [1.0, 1.0],
                              [1.0, 3.0], [0.0, 3.0]],
                "holes_mm": []}]}
            path.write_text(json.dumps(raw), encoding="utf-8")
            q = Project.load_job(path)
            self.assertTrue(q.is_triangle())
            self.assertEqual(len(q.copper_polygons[0]), 1)
            q.validate()
            job2 = q.to_job(path)
            self.assertIn("copper_polygons", job2)
            model = build(load_job(path), freq_hz=1e9)
        self.assertEqual(model.report["mesher"], "auto")
        self.assertGreater(model.report["triangles"], 0)

    def test_estimate_mesh_matches_build(self):
        p = Project()
        p.cell_mm = 0.5
        p.rects = [RectSpec(0, 0.0, 0.0, 3.0, 1.5)]
        p.ports = [PortSpec("P1", "line", 0, 0.0, 0.75),
                   PortSpec("P2", "line", 0, 3.0, 0.75)]
        p.freqs_hz = [1e9]
        estimate = p.estimate_mesh()
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / "job.json"
            p.save_job(path)
            model = build(load_job(path), freq_hz=1e9)
        self.assertEqual(estimate["cells"], tuple(model.report["cells"]))
        self.assertEqual(estimate["unknowns"], model.report["unknowns"])

        p.solver["subgrid"] = {"factor": 2}
        estimate = p.estimate_mesh()
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / "job.json"
            p.save_job(path)
            model = build(load_job(path), freq_hz=1e9)
        self.assertEqual(estimate["unknowns"], model.report["unknowns"])
        self.assertEqual(estimate["subgrid"].unknowns_after,
                         model.report["unknowns"])

    def test_automatic_patches_are_inside_the_extent(self):
        p = Project()
        p.cell_mm = 0.5
        p.rects = [RectSpec(0, 0.0, 0.0, 10.0, 3.0)]
        p.ports = [PortSpec("P1", "line", 0, 0.0, 1.5),
                   PortSpec("P2", "line", 0, 10.0, 1.5)]
        patches = p.automatic_patches()
        self.assertTrue(patches)
        x0, y0, x1, y1 = p.target_extent()
        for px0, py0, px1, py1 in patches:
            self.assertGreaterEqual(px0, x0 - 1e-9)
            self.assertGreaterEqual(py0, y0 - 1e-9)
            self.assertLessEqual(px1, x1 + 1e-9)
            self.assertLessEqual(py1, y1 + 1e-9)

    def test_mesh_advice_flags_narrow_features(self):
        p = Project()
        p.cell_mm = 1.0
        p.rects = [RectSpec(0, 0.0, 0.0, 5.0, 1.0)]
        p.ports = [PortSpec("P1", "line", 0, 0.0, 0.5),
                   PortSpec("P2", "line", 0, 5.0, 0.5)]
        advice = p.mesh_advice()
        self.assertIn("narrowest copper run", advice)

    def test_mesh_advice_marks_subgrid_experimental(self):
        p = Project()
        p.cell_mm = 0.5
        p.rects = [RectSpec(0, 0.0, 0.0, 5.0, 2.0)]
        p.ports = [PortSpec("P1", "line", 0, 0.0, 1.0),
                   PortSpec("P2", "line", 0, 5.0, 1.0)]
        p.solver["subgrid"] = {"factor": 2}
        advice = p.mesh_advice()
        self.assertIn("experimental", advice)
        self.assertIn("local patch", advice)

    def test_gui_settings_and_paths_roundtrip(self):
        p = Project()
        p.cell_mm = 0.5
        p.rects = [RectSpec(0, 0.0, 0.0, 3.0, 1.5)]
        p.ports = [PortSpec("P1", "line", 0, 0.0, 0.75),
                   PortSpec("P2", "line", 0, 3.0, 0.75)]
        with tempfile.TemporaryDirectory() as tmp:
            tmp = pathlib.Path(tmp)
            p.gui = {
                "show_grid": False,
                "log_level": "normal",
                "heartbeat_s": "10",
                "touchstone": str(tmp / "out.s2p"),
                "report": str(tmp / "report.json"),
            }
            path = tmp / "job.json"
            p.save_job(path)
            raw = json.loads(path.read_text())
            self.assertEqual(raw["gui"]["touchstone"], "out.s2p")
            self.assertEqual(raw["gui"]["report"], "report.json")
            self.assertEqual(raw["gui"]["log_level"], "normal")
            q = Project.load_job(path)
            self.assertEqual(q.gui["touchstone"], "out.s2p")
            self.assertEqual(q.gui["heartbeat_s"], "10")

    def test_rectangle_may_overhang_the_last_cell(self):
        p = Project()
        p.cell_mm = 0.5
        p.rects = [RectSpec(0, 0.0, 0.0, 10.2, 1.0)]
        p.ports = [PortSpec("P1", "line", 0, 0.0, 0.5),
                   PortSpec("P2", "line", 0, 10.0, 0.5)]
        self.assertEqual(p.target_extent(), (0.0, 0.0, 10.0, 1.0))
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / "job.json"
            p.save_job(path)
            model = build(load_job(path), freq_hz=1e9)
        self.assertEqual(model.report["cells"], [20, 2])
        self.assertEqual(model.report["ports"], ["P1", "P2"])

    def test_gerber_import_and_auto_ports(self):
        text = """%FSLAX46Y46*%
%MOMM*%
%ADD10C,0.500000*%
D10*
X0Y0D02*
X10000000Y0D01*
M02*
"""
        with tempfile.TemporaryDirectory() as tmp:
            tmp = pathlib.Path(tmp)
            gbr = tmp / "top.gbr"
            gbr.write_text(text)
            p = Project()
            p.cell_mm = 0.5
            p.import_gerber(gbr, 0)
            self.assertEqual(p.target_extent(), (-0.25, -0.25, 10.25, 0.25))
            runs = p.edge_runs(0, "left")
            self.assertEqual(len(runs), 1)
            added = p.auto_ports(0)
            self.assertEqual(len(added), 2)
            path = tmp / "job.json"
            p.save_job(path)
            raw = json.loads(path.read_text())
            self.assertEqual(pathlib.Path(
                raw["copper_masks"]["0"]["gerber"]).name, "top.gbr")
            job = load_job(path)
            model = build(job, freq_hz=1e9)
            self.assertEqual(model.report["cells"], [21, 1])
            self.assertEqual(model.report["ports"], ["P1", "P2"])
            q = Project.load_job(path)
            self.assertIn(0, q.gerber)
            self.assertEqual(q.masks[0].mask.shape, (1, 21))
            self.assertTrue(q.masks[0].mask.all())

    def test_port_at_snaps_to_edge_run(self):
        p = Project()
        p.cell_mm = 0.5
        p.rects = [RectSpec(0, 0.0, 0.0, 5.0, 1.0)]
        p.target_extent()
        port = p.port_at(0, 0.01, 0.7)
        self.assertEqual(port.x_mm, 0.0)
        self.assertAlmostEqual(port.y_mm, 0.5)

    def test_via_weld_option_round_trips_through_the_job(self):
        self.assertEqual(VIA_WELD_CHOICES, ("auto", "neutral", "legacy"))
        self.assertEqual(Project().solver["via_weld"], "auto")
        for raw, want in ((None, "auto"), ("", "auto"), ("NEUTRAL", "neutral"),
                          ("legacy", "legacy"), ("bogus", "auto")):
            self.assertEqual(gui_via_weld_value(raw), want)
        p = Project()
        p.cell_mm = 0.5
        p.rects = [RectSpec(0, 0.0, 0.0, 3.0, 1.5)]
        p.ports = [PortSpec("P1", "line", 0, 0.0, 0.75),
                   PortSpec("P2", "line", 0, 3.0, 0.75)]
        p.vias = [ViaSpec(0, 1.5, 0.75, 0.1)]
        p.solver["via_weld"] = "neutral"
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / "j.json"
            job = p.to_job(path)
            self.assertEqual(job["solver"]["via_weld"], "neutral")
            path.write_text(json.dumps(job), encoding="utf-8")
            back = Project.load_job(path)
        self.assertEqual(back.solver["via_weld"], "neutral")

    def test_via_notes_warn_on_deprecated_and_legacy_weld(self):
        p = Project()
        p.rects = [RectSpec(0, 0.0, 0.0, 3.0, 1.5)]
        self.assertEqual(p.via_notes(), [])
        p.vias = [ViaSpec(0, 1.5, 0.75, 0.1)]
        self.assertTrue(any("via_positions_mm" in n for n in p.via_notes()))
        p.solver["via_weld"] = "legacy"
        notes = p.via_notes()
        self.assertTrue(any("ADR 0016" in n for n in notes))
        p.solver["via_surface"] = {"excess": "axis"}
        self.assertTrue(any("via_surface" in n and "deprecated" in n
                            for n in p.via_notes()))
        p.solver["via_weld"] = "neutral"
        self.assertTrue(any("via_surface" in n and "deprecated" in n
                            for n in p.via_notes()))

    def test_far_field_preflight_lists_the_solvers_refusals(self):
        p = Project()
        p.layers = [LayerSpec("air", 1.0, 1.0, 0.0)]
        p.rects = [RectSpec(0, 0.0, 0.0, 8.0, 3.0)]
        p.vias = [ViaSpec(0, 0.0, 1.5, 0.2)]
        p.ports = [PortSpec("P1", "via", 0, 0.0, 1.5, 0)]
        p.freqs_hz = [3e9]
        self.assertEqual(p.far_field_preflight(), [])
        p.adaptive = True
        self.assertTrue(any("adaptive" in w
                            for w in p.far_field_preflight()))
        p.adaptive = False
        p.ports = [PortSpec("P1", "line", 0, 0.0, 1.5),
                   PortSpec("P2", "line", 0, 8.0, 1.5)]
        self.assertTrue(any("line ports" in w and "P1" in w
                            for w in p.far_field_preflight()))
        p.ports = [PortSpec("P1", "via", 0, 0.0, 1.5, 0)]
        p.top = "pec"
        self.assertTrue(any("open top" in w for w in p.far_field_preflight()))
        p.top = "open"
        p.solver["via_weld"] = "legacy"
        self.assertTrue(any("legacy" in w for w in p.far_field_preflight()))
        p.solver["mesh"] = "triangle"
        self.assertTrue(any("raster" in w for w in p.far_field_preflight()))

    def test_far_field_gui_settings_and_log_text(self):
        self.assertEqual(
            far_field_gui_settings(None),
            {"enabled": False, "theta_step_deg": 5.0, "phi_step_deg": 5.0})
        self.assertEqual(
            far_field_gui_settings(
                {"far_field": {"enabled": True, "theta_step_deg": 15,
                               "phi_step_deg": "30"}}),
            {"enabled": True, "theta_step_deg": 15.0, "phi_step_deg": 30.0})
        self.assertEqual(
            far_field_gui_settings({"far_field": {"theta_step_deg": "x"}}),
            {"enabled": False, "theta_step_deg": 5.0, "phi_step_deg": 5.0})
        p = Project()
        p.rects = [RectSpec(0, 0.0, 0.0, 3.0, 1.5)]
        p.ports = [PortSpec("P1", "line", 0, 0.0, 0.75),
                   PortSpec("P2", "line", 0, 3.0, 0.75)]
        p.gui = {"far_field": {"enabled": True, "theta_step_deg": 15.0,
                               "phi_step_deg": 30.0}}
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / "j.json"
            path.write_text(json.dumps(p.to_job(path)), encoding="utf-8")
            back = Project.load_job(path)
        self.assertTrue(back.gui["far_field"]["enabled"])
        self.assertIn("no summary", far_field_log_text(None))
        self.assertIn("NOT AVAILABLE",
                      far_field_log_text({"available": False, "reason": "x"}))
        summary = {"available": True, "file": "a.farfield.npz",
                   "balance_check_kind": "exact", "weld_neutral": True,
                   "balance_validated": True,
                   "results": [{"freq_hz": 4e9, "port": "P1",
                                "p_rad_w": 1.0e-4, "p_accepted_w": 1.0e-4,
                                "balance": 0.999, "balance_check": "pass",
                                "e_max_v_per_m_at_1m": 0.2, "d_max_dbi": 5.1,
                                "d_max_theta_deg": 30.0,
                                "d_max_phi_deg": 180.0}]}
        text = far_field_log_text(summary)
        self.assertIn("4 GHz P1", text)
        self.assertIn("balance 0.9990 (pass)", text)
        self.assertIn("VALIDATED", text)
        self.assertNotIn("WARNING", text)
        summary["balance_validated"] = False
        text = far_field_log_text(summary)
        self.assertIn("WARNING", text)
        self.assertNotIn("VALIDATED by", text)

    def test_step_outline(self):
        text = """ISO-10303-21;
HEADER;
FILE_DESCRIPTION((''),'2;1');
ENDSEC;
DATA;
#1=SI_UNIT(.MILLI.,.METRE.);
#2=CARTESIAN_POINT('',(0.,0.,0.));
#3=CARTESIAN_POINT('',(10.,5.,1.6));
#4=ADVANCED_FACE('',(),#1,.T.);
ENDSEC;
END-ISO-10303-21;
"""
        with tempfile.TemporaryDirectory() as tmp:
            p = pathlib.Path(tmp) / "board.step"
            p.write_text(text)
            outline = read_step_outline(p)
        self.assertEqual(outline.bbox_mm, (0.0, 0.0, 10.0, 5.0))
        self.assertEqual(outline.z_range_mm, (0.0, 1.6))
        self.assertEqual(outline.n_faces, 1)


if __name__ == "__main__":
    unittest.main()
