"""The job-level triangle backend: report, raster agreement, refusals, CLI."""

from __future__ import annotations

import copy
import json
import pathlib
import sys
import tempfile
import unittest

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from mom2d.cli import main                                  # noqa: E402
from mom2d.gmsh_mesh import gmsh_available                   # noqa: E402
from mom2d.job import (JobError, _apply_overrides, _cache_key,  # noqa: E402
                       _TRIANGLE_MESH_CACHE, build, load_job, run_job)
from mom2d.sparams import read_touchstone                   # noqa: E402

HAVE_GMSH = gmsh_available()

BASE = {
    "version": 1,
    "stackup": {"layers": [{"h_mm": 0.508, "eps_r": 3.66, "tan_d": 0.0}],
                "top": "open", "bottom": "pec"},
    "grid": {"cell_mm": 0.5, "margin_mm": 0.5},
    "copper": {"0": [{"x0_mm": 0.0, "y0_mm": 0.25, "x1_mm": 6.0,
                      "y1_mm": 0.75}]},
    "ports": [{"name": "P1", "type": "line", "layer": 0,
               "x_mm": 0.0, "y_mm": 0.5},
              {"name": "P2", "type": "line", "layer": 0,
               "x_mm": 6.0, "y_mm": 0.5}],
    "sweep": {"f_hz": [1e9, 3e9]},
    "solver": {"z0": 50.0, "mesh": "triangle",
               "triangle_max_edge_mm": 0.5,
               "triangle_min_angle_deg": 5.0},
}


def _write(tmp, spec, name="job.json"):
    p = pathlib.Path(tmp) / name
    p.write_text(json.dumps(spec), encoding="utf-8")
    return p


def _raster_spec():
    spec = copy.deepcopy(BASE)
    spec["solver"] = {"z0": 50.0, "horizontal": "dense", "order": 4,
                      "n_z": 11}
    return spec


def _u_spec():
    """A 4 x 4 mm U with 1 mm arms and ports on the two arm ends."""
    spec = copy.deepcopy(BASE)
    spec["copper"] = {}
    spec["copper_polygons"] = {"0": [{
        "points_mm": [[0.0, 0.0], [4.0, 0.0], [4.0, 4.0], [3.0, 4.0],
                      [3.0, 1.0], [1.0, 1.0], [1.0, 4.0], [0.0, 4.0]],
        "holes_mm": []}]}
    spec["grid"] = {"cell_mm": 0.5, "margin_mm": 0.5}
    spec["ports"] = [
        {"name": "P1", "type": "line", "layer": 0, "x_mm": 0.0,
         "y_mm": 2.5},
        {"name": "P2", "type": "line", "layer": 0, "x_mm": 4.0,
         "y_mm": 2.5},
    ]
    spec["sweep"] = {"f_hz": [1e9]}
    spec["solver"] = {"z0": 50.0, "mesh": "triangle",
                      "triangle_mesher": "gmsh",
                      "triangle_max_edge_mm": 0.5,
                      "triangle_min_angle_deg": 5.0}
    return spec


def _graded_filter_spec():
    """A small three-line filter with graded edge bands and shortened open ends."""
    spec = copy.deepcopy(BASE)
    spec["copper"] = {"0": [
        {"x0_mm": 0.0, "y0_mm": 0.0, "x1_mm": 4.0, "y1_mm": 1.0},
        {"x0_mm": 0.0, "y0_mm": 1.4, "x1_mm": 4.0, "y1_mm": 2.4},
        {"x0_mm": 0.0, "y0_mm": 2.8, "x1_mm": 4.0, "y1_mm": 3.8},
    ]}
    spec["grid"] = {"cell_mm": 0.5, "margin_mm": 0.5}
    spec["ports"] = [
        {"name": "P1", "type": "line", "layer": 0, "x_mm": 0.0,
         "y_mm": 0.5},
        {"name": "P2", "type": "line", "layer": 0, "x_mm": 4.0,
         "y_mm": 3.3},
    ]
    spec["sweep"] = {"f_hz": [1e9]}
    spec["solver"] = {
        "z0": 50.0, "mesh": "triangle", "triangle_mesher": "graded",
        "triangle_max_edge_mm": 0.4, "triangle_min_angle_deg": 5.0,
        "triangle_edge_fine_mm": 0.12, "triangle_edge_width_mm": 0.3,
        "triangle_open_end_shorten_mm": 0.05,
    }
    return spec


class TriangleJob(unittest.TestCase):
    def test_mesh_cache_reuses_the_mesh_across_frequencies(self):
        _TRIANGLE_MESH_CACHE.clear()
        with tempfile.TemporaryDirectory() as tmp:
            job = load_job(_write(tmp, BASE))
            first = build(job, freq_hz=1e9)
            second = build(job, freq_hz=2e9)
        self.assertFalse(first.report["mesh_cached"])
        self.assertTrue(second.report["mesh_cached"])
        self.assertEqual(first.report["unknowns"], second.report["unknowns"])
        self.assertEqual(second.report["mesh_seconds"], 0.0)

    def test_build_report(self):
        with tempfile.TemporaryDirectory() as tmp:
            job = load_job(_write(tmp, BASE))
            model = build(job, freq_hz=1e9)
        rep = model.report
        self.assertEqual(rep["mesh"], "triangle")
        self.assertEqual(rep["mesher"], "auto")
        self.assertEqual(rep["refine_boxes"], [])
        self.assertIsNone(rep["gmsh_version"])
        self.assertEqual(rep["horizontal"], "triangle")
        self.assertEqual(rep["cells"], [12, 3])
        self.assertEqual(rep["unknowns"], 25)
        self.assertEqual(rep["interior_unknowns"], 23)
        self.assertEqual(rep["terminals"], 2)
        self.assertEqual(rep["triangles"], 24)
        self.assertEqual(rep["vertices"], 26)
        self.assertEqual(rep["edges"], 49)
        self.assertEqual(rep["boundary_edges"], 26)
        self.assertEqual(rep["vias"], 0)
        self.assertEqual(rep["ports"], ["P1", "P2"])
        self.assertAlmostEqual(rep["min_angle_deg"], 45.0, places=6)
        self.assertAlmostEqual(rep["max_aspect"], 2.0, places=6)
        self.assertAlmostEqual(rep["max_edge_mm"], 0.5)
        self.assertAlmostEqual(rep["longest_edge_mm"], 0.5 * np.sqrt(2.0),
                               places=6)
        self.assertEqual(rep["quadrature"]["self_duffy_order"], 24)
        self.assertEqual(rep["quadrature"]["duffy_order"], 6)
        self.assertIsNone(rep["subgrid"])
        self.assertEqual(len(model.ports), 2)
        for port in model.ports:
            self.assertTrue(port.horizontal)
            self.assertEqual(port.sign, 1.0)

    def test_job_matches_the_raster_backend(self):
        with tempfile.TemporaryDirectory() as tmp:
            tri_job = _write(tmp, BASE, "tri.json")
            raster_job = _write(tmp, _raster_spec(), "raster.json")
            tri_out = pathlib.Path(tmp) / "tri.s2p"
            raster_out = pathlib.Path(tmp) / "raster.s2p"
            rep_tri = run_job(tri_job, out=tri_out)
            rep_raster = run_job(raster_job, out=raster_out)
            _, s_tri, _ = read_touchstone(str(tri_out))
            _, s_raster, _ = read_touchstone(str(raster_out))
        self.assertEqual(rep_tri["mesh"], "triangle")
        self.assertEqual(rep_raster["unknowns"], 13)
        np.testing.assert_allclose(s_tri, s_raster, atol=2e-3)
        for k in range(s_tri.shape[0]):
            power = abs(s_tri[k, 0, 0]) ** 2 + abs(s_tri[k, 1, 0]) ** 2
            self.assertLess(abs(power - 1.0), 2e-3)

    def test_port_reference_delay_is_applied(self):
        delay_ps = 0.362
        delayed = copy.deepcopy(BASE)
        delayed["solver"]["triangle_port_delay_ps"] = delay_ps
        with tempfile.TemporaryDirectory() as tmp:
            base_job = _write(tmp, BASE, "base.json")
            delay_job = _write(tmp, delayed, "delayed.json")
            base_out = pathlib.Path(tmp) / "base.s2p"
            delay_out = pathlib.Path(tmp) / "delayed.s2p"
            rep = run_job(delay_job, out=delay_out)
            run_job(base_job, out=base_out)
            _, s0, _ = read_touchstone(str(base_out))
            _, sd, _ = read_touchstone(str(delay_out))
        self.assertEqual(len(rep["port_delay_ps"]), 2)
        for value in rep["port_delay_ps"]:
            self.assertAlmostEqual(value, delay_ps, places=9)
        for k, freq in enumerate((1e9, 3e9)):
            factor = np.exp(1j * 2.0 * np.pi * freq * 2.0 * delay_ps * 1e-12)
            np.testing.assert_allclose(sd[k], s0[k] * factor, atol=1e-12)

    def test_port_delay_list_must_match_the_port_count(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = _write(tmp, BASE)
            job = load_job(path)
            job.solver["triangle_port_delay_ps"] = [0.1, 0.2, 0.3]
            with self.assertRaisesRegex(JobError, "model has 2 ports"):
                build(job)

    def test_copper_polygons_and_gerber_inputs(self):
        polygon_job = copy.deepcopy(BASE)
        polygon_job["copper"] = {}
        polygon_job["copper_polygons"] = {"0": [{
            "points_mm": [[0.0, 0.25], [1.0, 0.25], [1.5, 0.5],
                          [1.5, 0.75], [0.0, 0.75]],
        }]}
        polygon_job["grid"]["margin_mm"] = 0.5
        polygon_job["ports"] = [
            {"name": "P1", "type": "line", "layer": 0, "x_mm": 0.0,
             "y_mm": 0.5},
            {"name": "P2", "type": "line", "layer": 0, "x_mm": 1.5,
             "y_mm": 0.5},
        ]
        polygon_job["sweep"]["f_hz"] = [1e9]
        polygon_job["solver"] = {
            "mesh": "triangle", "triangle_max_edge_mm": 0.5, "z0": 50.0}

        gerber_job = copy.deepcopy(polygon_job)
        gerber_job["copper_polygons"] = {}
        gerber_job["copper_gerber"] = {"0": ["trace.gbr"]}

        gerber_text = """%FSLAX46Y46*%
%MOMM*%
%ADD10C,0.100000*%
D10*
G36*
X0Y250000D02*
X1500000Y250000D01*
X1500000Y750000D01*
X0Y750000D01*
X0Y250000D01*
G37*
M02*
"""
        with tempfile.TemporaryDirectory() as tmp:
            tmp = pathlib.Path(tmp)
            (tmp / "trace.gbr").write_text(gerber_text, encoding="latin-1")
            for name, spec in (("poly", polygon_job), ("gerber", gerber_job)):
                job_path = _write(tmp, spec, f"{name}.json")
                out = tmp / f"{name}.s2p"
                rep = run_job(job_path, out=out)
                _, s, _ = read_touchstone(str(out))
                self.assertEqual(rep["mesh"], "triangle")
                self.assertGreater(rep["unknowns"], 0)
                self.assertLess(abs(s - np.swapaxes(s, 1, 2)).max(), 1e-9)
                self.assertLess(abs(s[0]).max(), 2.0)

            # The raster editor does not consume vector polygons silently.
            raster = copy.deepcopy(polygon_job)
            raster["solver"]["mesh"] = "raster"
            with self.assertRaisesRegex(JobError, "triangle-only"):
                build(load_job(_write(tmp, raster, "raster.json")))

    def test_unsupported_features_are_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = _write(tmp, BASE)

            job = load_job(path)
            job.vias.append({"layer": 0, "x_mm": 3.0, "y_mm": 0.5,
                             "r_mm": 0.05})
            with self.assertRaisesRegex(JobError, "vias"):
                build(job)

            job = load_job(path)
            job.lumped.append({"name": "R1"})
            with self.assertRaisesRegex(JobError, "lumped"):
                build(job)

            job = load_job(path)
            job.copper_masks = {0: {"mask": np.ones((1, 1), dtype=bool)}}
            with self.assertRaisesRegex(JobError, "copper_masks"):
                build(job)

            job = load_job(path)
            job.solver["subgrid"] = {"factor": 2}
            with self.assertRaisesRegex(JobError, "subgrid"):
                build(job)

            job = load_job(path)
            job.solver["horizontal"] = "fft"
            with self.assertRaisesRegex(JobError, "FFT"):
                build(job)

            job = load_job(path)
            job.solver["triangle_self_duffy_order"] = 1
            with self.assertRaisesRegex(JobError, "between 2 and 64"):
                build(job)

            job = load_job(path)
            job.solver["mesh"] = "nonsense"
            with self.assertRaisesRegex(JobError, "not supported"):
                build(job)

    def test_port_must_sit_on_a_vertical_copper_boundary(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = _write(tmp, BASE)

            job = load_job(path)
            job.ports[0]["y_mm"] = 1.0
            with self.assertRaisesRegex(JobError, "no copper boundary"):
                build(job)

            job = load_job(path)
            job.ports[0]["x_mm"] = 1.0
            with self.assertRaisesRegex(JobError, "not at the board edge"):
                build(job)

            job = load_job(path)
            job.ports[0]["type"] = "via"
            with self.assertRaisesRegex(JobError, "line ports only"):
                build(job)

    def test_graded_mesher_and_open_end_shortening(self):
        with tempfile.TemporaryDirectory() as tmp:
            job = load_job(_write(tmp, _graded_filter_spec()))
            model = build(job, freq_hz=1e9)
        rep = model.report
        self.assertEqual(rep["mesher"], "graded")
        self.assertAlmostEqual(rep["open_end_shorten_mm"], 0.05, places=9)
        self.assertAlmostEqual(rep["area_mm2"], 11.8, places=6)
        self.assertAlmostEqual(rep["graded"]["x_fine_mm"], 0.12, places=9)
        self.assertGreater(rep["triangles"], 0)
        self.assertGreater(rep["unknowns"], 0)

    def test_graded_mesher_refuses_a_u_shape(self):
        spec = _u_spec()
        spec["solver"]["triangle_mesher"] = "graded"
        spec["solver"].pop("triangle_refine", None)
        with tempfile.TemporaryDirectory() as tmp:
            job = load_job(_write(tmp, spec))
            with self.assertRaisesRegex(JobError, "graded mesher"):
                build(job)

    def test_triangle_refine_requires_gmsh(self):
        spec = copy.deepcopy(BASE)
        spec["solver"]["triangle_refine"] = [
            {"x0_mm": 0.5, "y0_mm": 0.25, "x1_mm": 1.0, "y1_mm": 0.75,
             "edge_mm": 0.2}]
        with tempfile.TemporaryDirectory() as tmp:
            job = load_job(_write(tmp, spec))
            with self.assertRaisesRegex(JobError, "triangle_refine"):
                build(job)

    def test_unknown_triangle_mesher_is_refused(self):
        spec = copy.deepcopy(BASE)
        spec["solver"]["triangle_mesher"] = "magic"
        with tempfile.TemporaryDirectory() as tmp:
            job = load_job(_write(tmp, spec))
            with self.assertRaisesRegex(JobError, "triangle_mesher"):
                build(job)

    def test_check_writes_triangle_mesh_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = _write(tmp, BASE)
            mesh = pathlib.Path(tmp) / "mesh.json"
            self.assertEqual(
                main(["run", str(path), "--check", "--quiet",
                      "--mesh-json", str(mesh)]), 0)
            data = json.loads(mesh.read_text(encoding="utf-8"))
        self.assertEqual(data["mesh"], "triangle")
        self.assertTrue(data["meshes"])
        first = data["meshes"][0]
        self.assertGreater(len(first["triangles"]), 0)
        self.assertGreater(len(first["vertices_mm"]), 0)
        self.assertEqual(first["units"] if "units" in first else data["units"],
                         "mm")

    def test_cli_mesh_override_and_bad_edge(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = _write(tmp, _raster_spec())
            self.assertEqual(
                main(["run", str(path), "--check", "--mesh", "triangle",
                      "--triangle-max-edge-mm", "0.5", "--quiet"]), 0)
            self.assertEqual(
                main(["run", str(path), "--check", "--mesh", "triangle",
                      "--triangle-max-edge-mm", "0.5",
                      "--triangle-port-delay-ps", "0.362", "--quiet"]), 0)
            self.assertEqual(
                main(["run", str(path), "--check", "--mesh", "triangle",
                      "--triangle-port-delay-ps", "0.1", "0.2", "0.3",
                      "--quiet"]), 2)
            self.assertEqual(
                main(["run", str(path), "--check", "--mesh", "triangle",
                      "--triangle-max-edge-mm", "-1", "--quiet"]), 2)

    def test_cache_key_includes_the_mesh_override(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = _write(tmp, {**BASE, "solver": {"z0": 50.0}})
            raster_job = load_job(path)
            triangle_job = load_job(path)
            _apply_overrides(triangle_job, None, None, None, mesh="triangle",
                             triangle_max_edge_mm=0.5)
            self.assertNotEqual(_cache_key(path, raster_job),
                                _cache_key(path, triangle_job))


@unittest.skipUnless(HAVE_GMSH, "optional gmsh package is not installed")
class GmshTriangleJob(unittest.TestCase):
    def test_u_shape_build_report(self):
        with tempfile.TemporaryDirectory() as tmp:
            job = load_job(_write(tmp, _u_spec()))
            model = build(job, freq_hz=1e9)
        rep = model.report
        self.assertEqual(rep["mesh"], "triangle")
        self.assertEqual(rep["mesher"], "gmsh")
        self.assertIsNotNone(rep["gmsh_version"])
        self.assertEqual(rep["refine_boxes"], [])
        self.assertAlmostEqual(rep["area_mm2"], 10.0, places=6)
        self.assertEqual(rep["ports"], ["P1", "P2"])
        self.assertGreater(rep["triangles"], 0)
        self.assertGreater(rep["unknowns"], 0)
        self.assertEqual(len(model.ports), 2)

    def test_refine_box_reaches_the_report(self):
        spec = _u_spec()
        spec["solver"]["triangle_refine"] = [
            {"x0_mm": 0.5, "y0_mm": 1.5, "x1_mm": 1.5, "y1_mm": 3.5,
             "edge_mm": 0.2, "transition_mm": 0.2}]
        with tempfile.TemporaryDirectory() as tmp:
            job = load_job(_write(tmp, spec))
            model = build(job, freq_hz=1e9)
        boxes = model.report["refine_boxes"]
        self.assertEqual(len(boxes), 1)
        self.assertAlmostEqual(boxes[0]["edge_mm"], 0.2, places=9)
        self.assertGreater(model.report["triangles"], 0)

    def test_gmsh_run_job_s_matrix(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = _write(tmp, _u_spec())
            out = pathlib.Path(tmp) / "u.s2p"
            run_job(path, out=out)
            _, s, _ = read_touchstone(str(out))
        self.assertEqual(s.shape, (1, 2, 2))
        self.assertTrue(np.all(np.isfinite(s)))
        np.testing.assert_allclose(s[0], s[0].T, atol=1e-9)


if __name__ == "__main__":
    unittest.main()
