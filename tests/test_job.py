"""The job interface: a JSON file in, Touchstone and a report out.

What this pins is not the physics -- the physics is pinned elsewhere -- but the
contract: the geometry that a caller writes down is the geometry that is built,
the Touchstone is readable, and anything the model cannot represent is refused
with a reason instead of approximated.
"""

from __future__ import annotations

import json
import pathlib
import sys
import tempfile
import unittest
from types import SimpleNamespace

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from mom2d.cli import main                       # noqa: E402
from mom2d.job import (JobError, _apply_overrides, _parallel_worker_job,
                       build, load_job, run_adaptive_job, run_job)   # noqa: E402
from mom2d.sparams import read_touchstone        # noqa: E402

BASE = {
    "version": 1,
    "stackup": {"layers": [{"h_mm": 0.508, "eps_r": 3.66, "tan_d": 0.0}],
                "top": "open", "bottom": "pec"},
    "grid": {"cell_mm": 0.5, "margin_mm": 1.0},
    "copper": {"0": [{"x0_mm": 0, "y0_mm": 0, "x1_mm": 6, "y1_mm": 3}]},
    "ports": [{"name": "P1", "type": "line", "layer": 0, "x_mm": 0, "y_mm": 1.5},
              {"name": "P2", "type": "line", "layer": 0, "x_mm": 6, "y_mm": 1.5}],
    "sweep": {"f_hz": [1e9]},
    "solver": {"z0": 50.0},
}


def _write(tmp, spec):
    p = pathlib.Path(tmp) / "job.json"
    p.write_text(json.dumps(spec), encoding="utf-8")
    return p


class JobRun(unittest.TestCase):
    def test_line_solves_and_writes_touchstone(self):
        with tempfile.TemporaryDirectory() as tmp:
            job = _write(tmp, BASE)
            out = pathlib.Path(tmp) / "out.s2p"
            rep = run_job(job, out=out, report_path=pathlib.Path(tmp) / "r.json")
            self.assertEqual(rep["ports"], ["P1", "P2"])
            self.assertGreater(rep["unknowns"], 50)
            self.assertLess(rep["residual"][0], 1e-6)
            self.assertLess(rep["reciprocity"], 1e-9)
            f, s, z0 = read_touchstone(str(out))
            self.assertEqual(s.shape[-1], 2)
            self.assertAlmostEqual(z0, 50.0)
            # a lossless 3 mm wide line on 0.508 mm is ~30 ohm: through high,
            # reflection modest, and the column carries no more than unit power
            self.assertGreater(abs(s[0][1, 0]), 0.8)
            self.assertLess(abs(s[0][0, 0]), 0.6)
            self.assertLessEqual(rep["column_power"][0], 1.0 + 1e-4)

    def test_cli_exit_codes(self):
        with tempfile.TemporaryDirectory() as tmp:
            job = _write(tmp, BASE)
            out = pathlib.Path(tmp) / "o.s2p"
            self.assertEqual(main(["run", str(job), "-o", str(out)]), 0)
            bad = dict(BASE)
            bad["stackup"] = {"layers": [
                {"h_mm": 0.2, "eps_r": 0.0, "tan_d": 0.0}]}
            p = _write(tmp, bad)
            self.assertEqual(main(["run", str(p), "-o", str(out)]), 2)

    def test_sweep_range_expands_on_load(self):
        job = dict(BASE)
        job["sweep"] = {"start_hz": 1e9, "stop_hz": 2e9, "points": 3}
        with tempfile.TemporaryDirectory() as tmp:
            path = _write(tmp, job)
            loaded = load_job(path)
        self.assertEqual(loaded.freqs, [1e9, 1.5e9, 2e9])

    def test_sweep_matches_a_single_frequency(self):
        # The terminal strip is frequency-dependent.  Before the fix a sweep
        # reused the block assembled at freqs[0], so 2 GHz in [1, 2] read
        # |S11| ~ 1 against a sane single-frequency 2 GHz.
        with tempfile.TemporaryDirectory() as tmp:
            tmp = pathlib.Path(tmp)
            single = dict(BASE)
            single["sweep"] = {"f_hz": [2e9]}
            sweep = dict(BASE)
            sweep["sweep"] = {"f_hz": [1e9, 2e9]}
            out = {}
            for name, spec in (("single", single), ("sweep", sweep)):
                p = tmp / f"{name}.json"
                p.write_text(json.dumps(spec), encoding="utf-8")
                out[name] = tmp / f"{name}.s2p"
                run_job(p, out=out[name])
            f1, s1, _ = read_touchstone(str(out["single"]))
            f2, s2, _ = read_touchstone(str(out["sweep"]))
            self.assertAlmostEqual(float(f1[0]), 2e9)
            self.assertEqual([float(f) for f in f2], [1e9, 2e9])
            self.assertLess(
                np.max(np.abs(s2[1] - s1[0])), 1e-7,
                "the 2 GHz point of a sweep must match a single 2 GHz solve")

    def test_two_dielectrics_solve_and_are_reciprocal(self):
        # one trace on each material: the assembly planes are in two different
        # layers, so the cross-layer spatial transform runs for real.
        two = dict(BASE)
        two["stackup"] = {"layers": [
            {"h_mm": 0.25, "eps_r": 3.66, "tan_d": 0.0},
            {"h_mm": 0.25, "eps_r": 9.80, "tan_d": 0.0}],
            "top": "open", "bottom": "pec"}
        two["copper"] = {"0": [{"x0_mm": 0, "y0_mm": 0,
                                "x1_mm": 6, "y1_mm": 1.5}],
                         "1": [{"x0_mm": 0, "y0_mm": 2,
                                "x1_mm": 6, "y1_mm": 3.5}]}
        two["ports"] = [
            {"name": "P1", "type": "line", "layer": 0, "x_mm": 0, "y_mm": 0.75},
            {"name": "P2", "type": "line", "layer": 0, "x_mm": 6, "y_mm": 0.75},
            {"name": "P3", "type": "line", "layer": 1, "x_mm": 0, "y_mm": 2.75},
            {"name": "P4", "type": "line", "layer": 1, "x_mm": 6, "y_mm": 2.75}]
        with tempfile.TemporaryDirectory() as tmp:
            rep = run_job(_write(tmp, two))
            self.assertEqual(rep["layers"], 2)
            self.assertEqual(len(rep["ports"]), 4)
            self.assertLess(rep["residual"][0], 1e-6)
            # The tabulated kernel is symmetrised at its nodes (1e-13), but the
            # two directions store the excess against their own direct term;
            # interpolating two different arrays leaves ~4e-8 in Z and
            # ~1e-6 in S.  The one-layer path stays at 1e-12 because its kernel
            # is bitwise identical in both directions.
            self.assertLess(rep["reciprocity"], 1e-6)
            self.assertLess(rep["column_power"][0], 1.0 + 1e-3)

    def test_interior_copper_is_allowed(self):
        # A floating strip (a hairpin arm, a resonator, an open stub) does not
        # reach the edge; it has no terminal, so its far end stays open.  Only
        # the port bands at the edges are terminals.
        job = dict(BASE)
        job["copper"] = {"0": [{"x0_mm": 0, "y0_mm": 0, "x1_mm": 6, "y1_mm": 3},
                               {"x0_mm": 2, "y0_mm": 4, "x1_mm": 4, "y1_mm": 5}]}
        with tempfile.TemporaryDirectory() as tmp:
            m = build(load_job(_write(tmp, job)))
            self.assertEqual(m.report["cells"], [12, 14])
            self.assertEqual(m.report["ports"], ["P1", "P2"])
            self.assertEqual(len(m.bands[0]), 2)

    def test_port_without_an_edge_band_is_refused(self):
        # Interior copper is fine, but a port still needs a band that reaches
        # the domain edge; there is no interior terminal.
        bad = dict(BASE)
        bad["copper"] = {"0": [{"x0_mm": 0, "y0_mm": 0, "x1_mm": 6, "y1_mm": 3},
                               {"x0_mm": 2, "y0_mm": 4, "x1_mm": 4, "y1_mm": 5}]}
        bad["ports"] = [{"name": "P1", "type": "line", "layer": 0,
                         "x_mm": 0, "y_mm": 4.5}]
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(JobError) as ctx:
                build(load_job(_write(tmp, bad)))
            self.assertIn("does not reach the domain edge",
                          str(ctx.exception))

    def test_port_x_not_at_the_copper_edge_is_refused(self):
        # The grid x extent is the copper's actual extent.  With interior-only
        # copper a port at x=0 would otherwise move to the island's edge.
        bad = dict(BASE)
        bad["copper"] = {"0": [{"x0_mm": 2, "y0_mm": 4,
                                "x1_mm": 4, "y1_mm": 5}]}
        bad["ports"] = [{"name": "P1", "type": "line", "layer": 0,
                         "x_mm": 0, "y_mm": 4.5}]
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(JobError) as ctx:
                build(load_job(_write(tmp, bad)))
            self.assertIn("is not at the domain edge", str(ctx.exception))

    def test_sub_cell_feature_is_refused(self):
        bad = dict(BASE)
        bad["copper"] = {"0": [{"x0_mm": 0, "y0_mm": 0,
                                "x1_mm": 6, "y1_mm": 0.2}]}
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(JobError) as ctx:
                build(load_job(_write(tmp, bad)))
            self.assertIn("under one cell", str(ctx.exception))
            self.assertIn("reduce grid.cell_mm", str(ctx.exception))

    def test_too_fine_a_via_is_refused(self):
        # solver.nseg=32 on a 0.508 mm via of radius 0.1 mm is h/R = 0.159,
        # outside the tent basis.  The job contract says this must be a
        # JobError before assembly, not a raw ValueError from ZSegment.
        bad = dict(BASE)
        bad["vias"] = [{"layer": 0, "x_mm": 0.0, "y_mm": 1.5, "r_mm": 0.1}]
        bad["ports"] = [{"name": "P1", "type": "via", "via": 0}]
        bad["solver"] = {"z0": 50.0, "nseg": 32}
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(JobError) as ctx:
                build(load_job(_write(tmp, bad)))
            self.assertIn("h/R", str(ctx.exception))

    def test_direct_solve_matches_gmres(self):
        # The small-N LU must produce the same S as the iterative path.  It is
        # the near-resonance escape hatch (open stubs, hairpin resonators).
        direct = dict(BASE)
        direct["solver"] = {"z0": 50.0, "direct_max": 1000}
        iterative = dict(BASE)
        iterative["solver"] = {"z0": 50.0, "tol": 1e-10, "maxiter": 4000,
                               "direct_max": 0}
        with tempfile.TemporaryDirectory() as tmp:
            out = {}
            for name, spec in (("direct", direct), ("iterative", iterative)):
                p = pathlib.Path(tmp) / f"{name}.json"
                p.write_text(json.dumps(spec), encoding="utf-8")
                out[name] = pathlib.Path(tmp) / f"{name}.s2p"
                run_job(p, out=out[name])
            _, sd, _ = read_touchstone(str(out["direct"]))
            _, si, _ = read_touchstone(str(out["iterative"]))
            self.assertLess(np.max(np.abs(sd - si)), 1e-9,
                            "direct LU must match the GMRES S-matrix")

    def test_parallel_worker_caps_terminal_threads(self):
        job = SimpleNamespace(solver={"terminal_workers": 8, "tol": 1e-9})
        self.assertIs(_parallel_worker_job(job, 1), job)
        self.assertIs(_parallel_worker_job(job, 0), job)
        capped = _parallel_worker_job(job, 2)
        self.assertIsNot(capped, job)
        self.assertEqual(capped.solver["terminal_workers"], 1)
        self.assertEqual(job.solver["terminal_workers"], 8)
        capped.solver["terminal_workers"] = 4
        self.assertEqual(job.solver["terminal_workers"], 8)
        already_one = SimpleNamespace(solver={"terminal_workers": 1})
        self.assertIs(_parallel_worker_job(already_one, 4), already_one)

    def test_parallel_sweep_matches_sequential(self):
        # The frequencies are independent; a process pool must return the same
        # S-matrix in the same order as the sequential loop.
        job = dict(BASE)
        job["solver"] = {"z0": 50.0, "terminal_workers": 8}
        job["sweep"] = {"f_hz": [1e9, 2e9]}
        with tempfile.TemporaryDirectory() as tmp:
            p = pathlib.Path(tmp) / "sweep.json"
            p.write_text(json.dumps(job), encoding="utf-8")
            seq = pathlib.Path(tmp) / "seq.s2p"
            par = pathlib.Path(tmp) / "par.s2p"
            auto = pathlib.Path(tmp) / "auto.s2p"
            rep_seq = run_job(p, out=seq, workers=1)
            rep_par = run_job(p, out=par, workers=2)
            rep_auto = run_job(p, out=auto, workers="auto")
            self.assertEqual(rep_seq["terminal_workers"], 8)
            self.assertEqual(rep_par["terminal_workers"], 1)
            self.assertEqual(rep_auto["terminal_workers"], 1)
            _, a, _ = read_touchstone(str(seq))
            _, b, _ = read_touchstone(str(par))
            _, c, _ = read_touchstone(str(auto))
            np.testing.assert_allclose(b, a, atol=1e-12,
                                       err_msg="parallel sweep moved the S-matrix")
            np.testing.assert_allclose(c, a, atol=1e-12,
                                       err_msg="auto worker sweep moved the S-matrix")

    def test_solver_tol_override(self):
        with tempfile.TemporaryDirectory() as tmp:
            job = load_job(_write(tmp, BASE))
            _apply_overrides(job, None, None, None, solver_tol=1e-6)
            self.assertEqual(job.solver["tol"], 1e-6)
            with self.assertRaises(JobError):
                _apply_overrides(job, None, None, None, solver_tol=0.0)

    def test_adaptive_job_is_opt_in(self):
        # The explicit run_job path is unchanged; the adaptive path uses the
        # job's sweep.f_hz as the seed and writes the refined Touchstone.
        job = dict(BASE)
        job["sweep"] = {"f_hz": [1e9, 2e9]}
        with tempfile.TemporaryDirectory() as tmp:
            p = pathlib.Path(tmp) / "adaptive.json"
            p.write_text(json.dumps(job), encoding="utf-8")
            out = pathlib.Path(tmp) / "adaptive.s2p"
            rep = run_adaptive_job(p, out=out, workers=2, tol=0.01)
            f, _, _ = read_touchstone(str(out))
            self.assertGreaterEqual(len(f), 3)
            self.assertIn("adaptive", rep)
            self.assertTrue(rep["adaptive"]["converged"])
            self.assertGreaterEqual(rep["adaptive"]["n_solves"], 3)

    def test_cli_adaptive_flag_and_sweep(self):
        job = dict(BASE)
        job["sweep"] = {"f_hz": [1e9, 2e9]}
        with tempfile.TemporaryDirectory() as tmp:
            p = pathlib.Path(tmp) / "adaptive.json"
            p.write_text(json.dumps(job), encoding="utf-8")
            out = pathlib.Path(tmp) / "flag.s2p"
            rc = main(["run", str(p), "-o", str(out), "--adaptive",
                       "--tol", "0.01"])
            self.assertEqual(rc, 0)
            f, _, _ = read_touchstone(str(out))
            self.assertGreaterEqual(len(f), 3)
            out2 = pathlib.Path(tmp) / "sweep.s2p"
            rc = main(["sweep", str(p), "-o", str(out2), "--tol", "0.01"])
            self.assertEqual(rc, 0)
            f2, _, _ = read_touchstone(str(out2))
            self.assertGreaterEqual(len(f2), 3)

    def test_far_line_port_uses_standard_s21_sign(self):
        # A straight 15 mm line at 1 GHz has S21 phase about -30 deg.  Before
        # the right-edge polarity fix the raw S21 read +150 deg: the magnitude
        # and the de-embedded line parameters hid the 180 deg sign error.
        line = {
            "version": 1,
            "stackup": {"layers": [{"h_mm": 0.254, "eps_r": 3.66, "tan_d": 0.0}],
                        "top": "open", "bottom": "pec"},
            "grid": {"cell_mm": 0.25, "margin_mm": 1.0},
            "copper": {"0": [{"x0_mm": 0.0, "y0_mm": 0.25, "x1_mm": 15.0,
                              "y1_mm": 0.75}]},
            "ports": [{"name": "P1", "type": "line", "layer": 0,
                       "x_mm": 0.0, "y_mm": 0.5},
                      {"name": "P2", "type": "line", "layer": 0,
                       "x_mm": 15.0, "y_mm": 0.5}],
            "sweep": {"f_hz": [1e9]},
            "solver": {"z0": 50.0, "tol": 1e-9, "maxiter": 2000, "n_z": 11},
        }
        with tempfile.TemporaryDirectory() as tmp:
            p = pathlib.Path(tmp) / "line.json"
            p.write_text(json.dumps(line), encoding="utf-8")
            out = pathlib.Path(tmp) / "line.s2p"
            run_job(p, out=out)
            _, s, _ = read_touchstone(str(out))
        phase = float(np.degrees(np.angle(s[0, 1, 0])))
        self.assertLess(phase, 0.0)
        self.assertGreater(phase, -90.0)

    def test_grounded_via_on_patch_builds(self):
        # A PIFA needs two connections the line-port contract did not cover:
        # an interior feed via welded to the patch cell, and a non-port
        # shorting via welded to the edge half-rooftop.  Both must build.
        pifa = {
            "version": 1,
            "stackup": {"layers": [{"h_mm": 2.0, "eps_r": 1.0, "tan_d": 0.0}],
                        "top": "open", "bottom": "pec"},
            "grid": {"cell_mm": 0.5, "margin_mm": 0.0},
            "copper": {"0": [{"x0_mm": 0.0, "y0_mm": 0.0,
                              "x1_mm": 6.0, "y1_mm": 3.0}]},
            "vias": [{"layer": 0, "x_mm": 3.25, "y_mm": 1.25, "r_mm": 0.25}]
                    + [{"layer": 0, "x_mm": 0.0, "y_mm": y, "r_mm": 0.25}
                       for y in (0.5, 1.5, 2.5)],
            "ports": [{"name": "P1", "type": "via", "via": 0}],
            "sweep": {"f_hz": [2.4e9]},
            "solver": {"z0": 50.0, "nseg": 2},
        }
        with tempfile.TemporaryDirectory() as tmp:
            m = build(load_job(_write(tmp, pifa)))
        self.assertGreater(m.report["unknowns"], 0)
        self.assertEqual(m.report["ports"], ["P1"])

    def test_buried_stripline_dense(self):
        # Multi-plane dense path: top ground on layer 0, stripline on layer 1,
        # bottom PEC at 0.5 mm.  The lossless thru must be passive and its
        # phase must follow the homogeneous stripline beta L.
        job = {
            "version": 1,
            "stackup": {"layers": [
                {"h_mm": 0.25, "eps_r": 3.66, "tan_d": 0.0},
                {"h_mm": 0.25, "eps_r": 3.66, "tan_d": 0.0}],
                "top": "open", "bottom": "pec"},
            "grid": {"cell_mm": 0.5, "margin_mm": 1.0},
            "copper": {"0": [{"x0_mm": 0.0, "y0_mm": 0.0, "x1_mm": 6.0,
                              "y1_mm": 3.0}],
                       "1": [{"x0_mm": 0.0, "y0_mm": 1.25, "x1_mm": 6.0,
                              "y1_mm": 1.75}]},
            "ports": [{"name": "P1", "type": "line", "layer": 1,
                       "x_mm": 0.0, "y_mm": 1.5},
                      {"name": "P2", "type": "line", "layer": 1,
                       "x_mm": 6.0, "y_mm": 1.5}],
            "sweep": {"f_hz": [1e9]},
            "solver": {"z0": 50.0, "horizontal": "dense", "n_z": 11},
        }
        with tempfile.TemporaryDirectory() as tmp:
            p = pathlib.Path(tmp) / "strip.json"
            p.write_text(json.dumps(job), encoding="utf-8")
            out = pathlib.Path(tmp) / "strip.s2p"
            rep = run_job(p, out=out)
            _, s, _ = read_touchstone(str(out))
        self.assertEqual(rep["horizontal"], "dense")
        self.assertGreater(rep["unknowns"], 100)
        s11, s21 = s[0, 0, 0], s[0, 1, 0]
        self.assertGreater(abs(s21), 0.95)
        self.assertLess(abs(abs(s11) ** 2 + abs(s21) ** 2 - 1.0), 1e-3)
        beta = 2.0 * np.pi * 1e9 * np.sqrt(3.66) / 299792458.0
        self.assertLess(abs(np.degrees(np.angle(s21)) + np.degrees(beta * 6e-3)),
                        5.0)

    def test_single_layer_stripline_multiplane_fft(self):
        # Same stripline as the dense test, but as one equivalent dielectric
        # layer with copper on an interior plane (copper_z_mm) and the
        # multi-plane FFT path.  It must reproduce the dense S21.
        job = {
            "version": 1,
            "stackup": {"layers": [{"h_mm": 0.5, "eps_r": 3.66,
                                    "tan_d": 0.0}],
                        "top": "open", "bottom": "pec"},
            "copper_z_mm": {"1": 0.25},
            "grid": {"cell_mm": 0.5, "margin_mm": 1.0},
            "copper": {"0": [{"x0_mm": 0.0, "y0_mm": 0.0, "x1_mm": 6.0,
                              "y1_mm": 3.0}],
                       "1": [{"x0_mm": 0.0, "y0_mm": 1.25, "x1_mm": 6.0,
                              "y1_mm": 1.75}]},
            "ports": [{"name": "P1", "type": "line", "layer": 1,
                       "x_mm": 0.0, "y_mm": 1.5},
                      {"name": "P2", "type": "line", "layer": 1,
                       "x_mm": 6.0, "y_mm": 1.5}],
            "sweep": {"f_hz": [1e9]},
            "solver": {"z0": 50.0, "horizontal": "fft", "n_z": 11},
        }
        with tempfile.TemporaryDirectory() as tmp:
            p = pathlib.Path(tmp) / "strip_fft.json"
            p.write_text(json.dumps(job), encoding="utf-8")
            out = pathlib.Path(tmp) / "strip_fft.s2p"
            rep = run_job(p, out=out)
            _, s, _ = read_touchstone(str(out))
        self.assertEqual(rep["horizontal"], "fft")
        self.assertGreater(rep["unknowns"], 100)
        s21 = s[0, 1, 0]
        # Dense reference: 0.948139 - 0.277089j (phase -16.3 deg).
        self.assertLess(abs(abs(s21) - 0.9878), 1e-3)
        self.assertLess(abs(np.degrees(np.angle(s21)) + 16.3), 0.5)

    def test_single_layer_copper_z_inner_via(self):
        # The same via as test_signal_via_to_inner_layer, but in one
        # equivalent dielectric with the inner strip on copper_z_mm.  The
        # single-layer Green must reproduce the two-layer dense result.
        job = {
            "version": 1,
            "stackup": {"layers": [{"h_mm": 0.5, "eps_r": 3.66,
                                    "tan_d": 0.0}],
                        "top": "open", "bottom": "pec"},
            "copper_z_mm": {"1": 0.25},
            "grid": {"cell_mm": 0.5, "margin_mm": 1.0},
            "copper": {
                "0": [{"x0_mm": 0.0, "y0_mm": 1.25, "x1_mm": 6.0,
                       "y1_mm": 1.75}],
                "1": [{"x0_mm": 0.0, "y0_mm": 1.25, "x1_mm": 6.0,
                       "y1_mm": 1.75}],
            },
            "vias": [{"layer": 0, "to_layer": 1, "x_mm": 4.75,
                      "y_mm": 1.5, "r_mm": 0.1}],
            "ports": [{"name": "P1", "type": "line", "layer": 0,
                       "x_mm": 0.0, "y_mm": 1.5},
                      {"name": "P2", "type": "line", "layer": 1,
                       "x_mm": 0.0, "y_mm": 1.5}],
            "sweep": {"f_hz": [1e9]},
            "solver": {"z0": 50.0, "horizontal": "dense", "n_z": 11,
                       "nseg": 2},
        }
        with tempfile.TemporaryDirectory() as tmp:
            p = _write(tmp, job)
            out = pathlib.Path(tmp) / "single.s2p"
            rep = run_job(p, out=out)
            _, s, _ = read_touchstone(str(out))
        self.assertEqual(rep["layers"], 1)
        self.assertEqual(rep["vias"], 3)
        s21 = s[0, 1, 0]
        # Two-layer dense reference for the same via (0.25 mm each layer,
        # test_signal_via_to_inner_layer) with the charge-neutral split-edge
        # weld (ADR 0016): 0.97167934512 - 0.23526210184j; this single-layer
        # run reads 0.97175158999 - 0.23489465214j (|dS21| = 3.7e-4).  The
        # legacy full-rooftop weld agreed to 1e-5 on a wrong value
        # (0.0863 + 0.1688j: a 0.2 mm signal via reflecting 98 % at 1 GHz).
        self.assertEqual(rep["weld_charge_max"], 0.0)
        self.assertLess(abs(s21 - (0.97167934512 - 0.23526210184j)), 1e-3)

    def test_grv_midplane_weld_matters(self):
        # A GRV from the top to the bottom passes through an inner ground.
        # With copper at the via cell it must weld to the plane; with a
        # clearance cell it passes through.  The two input impedances differ.
        def spec(clearance):
            layer1 = [{"x0_mm": 1.0, "y0_mm": 1.0, "x1_mm": 3.0,
                       "y1_mm": 3.0}]
            if clearance:
                layer1 = [
                    {"x0_mm": 1.0, "y0_mm": 1.0, "x1_mm": 3.0, "y1_mm": 2.0},
                    {"x0_mm": 1.0, "y0_mm": 2.5, "x1_mm": 3.0, "y1_mm": 3.0},
                    {"x0_mm": 1.0, "y0_mm": 2.0, "x1_mm": 2.0, "y1_mm": 2.5},
                    {"x0_mm": 2.5, "y0_mm": 2.0, "x1_mm": 3.0, "y1_mm": 2.5},
                ]
            return {
                "version": 1,
                "stackup": {"layers": [{"h_mm": 0.5, "eps_r": 3.66,
                                        "tan_d": 0.0}],
                            "top": "open", "bottom": "pec"},
                "copper_z_mm": {"1": 0.25},
                "grid": {"cell_mm": 0.5, "margin_mm": 1.0},
                "copper": {
                    "0": [{"x0_mm": 1.0, "y0_mm": 1.0, "x1_mm": 3.0,
                           "y1_mm": 3.0}],
                    "1": layer1,
                },
                "vias": [{"layer": 0, "x_mm": 2.0, "y_mm": 2.0,
                          "r_mm": 0.1}],
                "ports": [{"name": "P1", "type": "via", "via": 0}],
                "sweep": {"f_hz": [1e9]},
                "solver": {"z0": 50.0, "horizontal": "dense", "n_z": 11,
                           "nseg": 2},
            }

        out = {}
        for name, clearance in (("full", False), ("clearance", True)):
            with tempfile.TemporaryDirectory() as tmp:
                p = _write(tmp, spec(clearance))
                target = pathlib.Path(tmp) / "grv.s2p"
                run_job(p, out=target)
                _, s, _ = read_touchstone(str(target))
            out[name] = s[0, 0, 0]
        self.assertGreater(abs(out["full"] - out["clearance"]), 1e-3)

    def test_copper_z_validation(self):
        bad = dict(BASE)
        bad["copper_z_mm"] = {"1": 0.25}          # no layer-1 copper
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(JobError):
                load_job(_write(tmp, bad))
        bad = dict(BASE)
        bad["copper_z_mm"] = {"0": 1.0}           # outside the 0.508 stack
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(JobError):
                load_job(_write(tmp, bad))

    def test_copper_layer_without_a_z_position_is_refused(self):
        # The 1-layer stack ends at the bottom PEC.  A rectangle on layer 1
        # has no dielectric interface; the assemblers used to default it to
        # z = 0, stacking it on top of layer 0.
        bad = dict(BASE)
        bad["copper"] = {"0": [{"x0_mm": 0, "y0_mm": 0,
                                "x1_mm": 6, "y1_mm": 3}],
                         "1": [{"x0_mm": 1, "y0_mm": 1,
                                "x1_mm": 3, "y1_mm": 2}]}
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(JobError) as ctx:
                load_job(_write(tmp, bad))
        self.assertIn("no dielectric interface", str(ctx.exception))

    def test_via_required_fields_and_layer_are_checked(self):
        bad = dict(BASE)
        bad["vias"] = [{"layer": 0, "x_mm": 1.0}]
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(JobError) as ctx:
                load_job(_write(tmp, bad))
        self.assertIn("y_mm is required", str(ctx.exception))

        bad = dict(BASE)
        bad["vias"] = [{"layer": 7, "x_mm": 1.0, "y_mm": 1.0}]
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(JobError) as ctx:
                load_job(_write(tmp, bad))
        self.assertIn("no z position", str(ctx.exception))

    def test_via_outside_the_grid_is_refused(self):
        bad = dict(BASE)
        bad["vias"] = [{"layer": 0, "x_mm": 100.0, "y_mm": 1.5}]
        bad["ports"] = [{"name": "P1", "type": "via", "via": 0}]
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(JobError) as ctx:
                build(load_job(_write(tmp, bad)))
        self.assertIn("outside the grid", str(ctx.exception))

    def test_via_at_the_domain_edge_is_clamped_to_the_last_row(self):
        # y = 3.0 mm is the top domain edge; the cell row containing it is
        # outside the grid.  The via must weld to the last copper row, not
        # fail with "outside the grid" or build a vertical at a different y.
        job = dict(BASE)
        job["grid"] = {"cell_mm": 0.5, "extent_mm": [0.0, 0.0, 6.0, 3.0]}
        job["vias"] = [{"layer": 0, "x_mm": 1.5, "y_mm": 3.0, "r_mm": 0.1}]
        job["solver"] = {"z0": 50.0, "horizontal": "dense", "n_z": 11}
        with tempfile.TemporaryDirectory() as tmp:
            m = build(load_job(_write(tmp, job)))
        self.assertEqual(m.report["ports"], ["P1", "P2"])

    def test_plane_off_a_via_node_is_refused(self):
        # z = 0.2 mm is not a node of a two-segment via from 0 to 0.5 mm
        # (0.8 of the way).  Silently skipping the weld would model the via
        # as passing through the plane.
        bad = dict(BASE)
        bad["copper_z_mm"] = {"1": 0.2}
        bad["copper"] = {
            "0": [{"x0_mm": 0, "y0_mm": 0, "x1_mm": 6, "y1_mm": 3}],
            "1": [{"x0_mm": 1, "y0_mm": 1, "x1_mm": 3, "y1_mm": 3}],
        }
        bad["vias"] = [{"layer": 0, "x_mm": 2.0, "y_mm": 2.0, "r_mm": 0.1}]
        bad["ports"] = [{"name": "P1", "type": "via", "via": 0}]
        bad["solver"] = {"z0": 50.0, "horizontal": "dense", "n_z": 11,
                         "nseg": 2}
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(JobError) as ctx:
                build(load_job(_write(tmp, bad)))
        self.assertIn("not on a via node", str(ctx.exception))

    def _lumped_job(self, component=None, horizontal="dense"):
        job = {
            "version": 1,
            "stackup": {"layers": [{"h_mm": 0.5, "eps_r": 3.66,
                                    "tan_d": 0.0}],
                        "top": "open", "bottom": "pec"},
            "grid": {"cell_mm": 0.5, "margin_mm": 1.0},
            "copper": {
                "0": [{"x0_mm": 0.0, "y0_mm": 1.25, "x1_mm": 6.0,
                       "y1_mm": 1.75}],
            },
            "ports": [
                {"name": "P1", "type": "line", "layer": 0,
                 "x_mm": 0.0, "y_mm": 1.5},
                {"name": "P2", "type": "line", "layer": 0,
                 "x_mm": 6.0, "y_mm": 1.5},
            ],
            "sweep": {"f_hz": [1e9]},
            "solver": {"z0": 50.0, "horizontal": horizontal, "n_z": 11,
                       "nseg": 2},
        }
        if component is not None:
            job["lumped"] = [component]
        return job

    def test_lumped_shunt_rlc_changes_s_and_is_passive(self):
        # A top-layer shunt component to the reference ground through an
        # internal via.  R, L and C must each load the line, keep the solve
        # reciprocal, and leave the S matrix passive.
        with tempfile.TemporaryDirectory() as tmp:
            base = _write(tmp, self._lumped_job())
            base_out = pathlib.Path(tmp) / "base.s2p"
            run_job(base, out=base_out)
            _, s0, _ = read_touchstone(str(base_out))

        for key, value in (("r_ohm", 50.0), ("l_nh", 1.0), ("c_pf", 1.0)):
            component = {"name": f"{key}", "layer": 0, "x_mm": 3.0,
                         "y_mm": 1.5, "via_r_mm": 0.1}
            component[key] = value
            with tempfile.TemporaryDirectory() as tmp:
                p = _write(tmp, self._lumped_job(component))
                out = pathlib.Path(tmp) / "lumped.s2p"
                rep = run_job(p, out=out)
                _, s, _ = read_touchstone(str(out))
            self.assertEqual(rep["lumped"][0]["name"], key)
            self.assertEqual(rep["lumped"][0]["layer"], 0)
            self.assertGreater(rep["vias"], 0)
            self.assertLess(abs(s[0, 0, 0] - s0[0, 0, 0]), 1.0)
            self.assertLess(abs(s[0, 1, 0] - s0[0, 1, 0]), 1.0)
            self.assertGreater(abs(s[0, 0, 0] - s0[0, 0, 0])
                               + abs(s[0, 1, 0] - s0[0, 1, 0]), 1e-4)
            self.assertLess(abs(s[0, 1, 0] - s[0, 0, 1]), 1e-9)
            column = abs(s[0, 0, 0]) ** 2 + abs(s[0, 1, 0]) ** 2
            self.assertLessEqual(column, 1.0 + 1e-6)
            if key != "r_ohm":
                self.assertAlmostEqual(column, 1.0, delta=1e-3)

    def test_lumped_shunt_dense_and_fft_agree(self):
        component = {"name": "C1", "layer": 0, "x_mm": 3.0, "y_mm": 1.5,
                     "c_pf": 1.0, "via_r_mm": 0.1}
        result = {}
        for horizontal in ("dense", "fft"):
            with tempfile.TemporaryDirectory() as tmp:
                p = _write(tmp, self._lumped_job(component, horizontal))
                out = pathlib.Path(tmp) / f"{horizontal}.s2p"
                rep = run_job(p, out=out)
                _, s, _ = read_touchstone(str(out))
            result[horizontal] = (rep, s)
        self.assertAlmostEqual(
            abs(result["dense"][1][0, 1, 0] - result["fft"][1][0, 1, 0]),
            0.0, delta=1e-7)
        self.assertAlmostEqual(
            abs(result["dense"][1][0, 0, 0] - result["fft"][1][0, 0, 0]),
            0.0, delta=1e-7)
        self.assertEqual(result["fft"][0]["lumped"][0]["name"], "C1")

    def test_lumped_component_validation(self):
        bad = self._lumped_job({"name": "C1", "layer": 1, "x_mm": 3.0,
                                "y_mm": 1.5, "c_pf": 1.0})
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(JobError):
                load_job(_write(tmp, bad))
        bad = self._lumped_job({"name": "C1", "layer": 0, "x_mm": 3.0,
                                "y_mm": 0.0, "c_pf": 1.0})
        with tempfile.TemporaryDirectory() as tmp:
            p = _write(tmp, bad)
            with self.assertRaises(JobError):
                build(load_job(p))
        bad = self._lumped_job({"name": "C1", "layer": 0, "x_mm": 3.0,
                                "y_mm": 1.5})
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(JobError):
                load_job(_write(tmp, bad))

    def _series_job(self, component=None, horizontal="dense", split=True):
        full = {"x0_mm": 0.0, "y0_mm": 1.25, "x1_mm": 6.0, "y1_mm": 1.75}
        left = {"x0_mm": 0.0, "y0_mm": 1.25, "x1_mm": 3.0, "y1_mm": 1.75}
        right = {"x0_mm": 3.5, "y0_mm": 1.25, "x1_mm": 6.0, "y1_mm": 1.75}
        job = {
            "version": 1,
            "stackup": {"layers": [{"h_mm": 0.5, "eps_r": 3.66,
                                    "tan_d": 0.0}],
                        "top": "open", "bottom": "pec"},
            "grid": {"cell_mm": 0.5, "margin_mm": 1.0},
            "copper": {"0": [left, right] if split else [full]},
            "ports": [
                {"name": "P1", "type": "line", "layer": 0,
                 "x_mm": 0.0, "y_mm": 1.5},
                {"name": "P2", "type": "line", "layer": 0,
                 "x_mm": 6.0, "y_mm": 1.5},
            ],
            "sweep": {"f_hz": [1e9]},
            "solver": {"z0": 50.0, "horizontal": horizontal, "n_z": 11,
                       "nseg": 2},
        }
        if component is not None:
            job["lumped"] = [component]
        return job

    @staticmethod
    def _series_component(key, value):
        component = {"type": "series", "name": key, "layer": 0,
                     "x0_mm": 3.0, "y0_mm": 1.5,
                     "x1_mm": 3.5, "y1_mm": 1.5}
        component[key] = value
        return component

    def test_series_short_matches_no_gap(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = _write(tmp, self._series_job(None, "dense", split=False))
            out = pathlib.Path(tmp) / "full.s2p"
            run_job(p, out=out)
            _, s0, _ = read_touchstone(str(out))
        short = self._series_component("r_ohm", 1e-6)
        result = {}
        for horizontal in ("dense", "fft"):
            with tempfile.TemporaryDirectory() as tmp:
                p = _write(tmp, self._series_job(short, horizontal))
                out = pathlib.Path(tmp) / f"{horizontal}.s2p"
                rep = run_job(p, out=out)
                _, s, _ = read_touchstone(str(out))
            result[horizontal] = (rep, s)
        s = result["dense"][1]
        # A 1e-6 ohm series element is a short; the split-and-short line must
        # land on the continuous line to within the one-cell gap/ramp change.
        self.assertLess(abs(s[0, 1, 0] - s0[0, 1, 0]), 0.03)
        self.assertLess(abs(s[0, 0, 0] - s0[0, 0, 0]), 0.03)
        self.assertLess(
            abs(s[0, 1, 0] - result["fft"][1][0, 1, 0]), 1e-7)
        self.assertLess(abs(s[0, 1, 0] - s[0, 0, 1]), 1e-9)
        column = abs(s[0, 0, 0]) ** 2 + abs(s[0, 1, 0]) ** 2
        self.assertAlmostEqual(column, 1.0, delta=1e-3)
        self.assertEqual(result["dense"][0]["ports"], ["P1", "P2"])
        self.assertEqual(result["dense"][0]["series"][0]["name"], "r_ohm")
        self.assertEqual(len(result["dense"][0]["series"][0]["internal"]), 2)

    def test_series_rlc_changes_s_and_is_passive(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = _write(tmp, self._series_job(None, "dense", split=True))
            out = pathlib.Path(tmp) / "open.s2p"
            run_job(p, out=out)
            _, s0, _ = read_touchstone(str(out))
        self.assertLess(abs(s0[0, 1, 0]), 0.1)   # the gap is open
        for key, value in (("r_ohm", 50.0), ("l_nh", 1.0), ("c_pf", 1.0)):
            with tempfile.TemporaryDirectory() as tmp:
                p = _write(tmp, self._series_job(
                    self._series_component(key, value)))
                out = pathlib.Path(tmp) / "series.s2p"
                rep = run_job(p, out=out)
                _, s, _ = read_touchstone(str(out))
            self.assertEqual(rep["series"][0]["name"], key)
            self.assertEqual(len(rep["series"][0]["internal"]), 2)
            self.assertGreater(abs(s[0, 1, 0] - s0[0, 1, 0]), 1e-3)
            self.assertLess(abs(s[0, 1, 0] - s[0, 0, 1]), 1e-9)
            column = abs(s[0, 0, 0]) ** 2 + abs(s[0, 1, 0]) ** 2
            self.assertLessEqual(column, 1.0 + 1e-6)
            if key != "r_ohm":
                self.assertAlmostEqual(column, 1.0, delta=1e-3)

    def test_series_validation(self):
        base = self._series_job(self._series_component("c_pf", 1.0),
                                split=True)
        for bad in (
            {**base, "lumped": [{**base["lumped"][0], "layer": 1}]},
            {**base, "lumped": [{**base["lumped"][0], "y1_mm": 2.0}]},
            {**base, "lumped": [{**base["lumped"][0], "y0_mm": 1.25,
                                 "y1_mm": 1.75}]},
            {**base, "lumped": [{**base["lumped"][0], "x1_mm": 2.5}]},
            {**base, "lumped": [{**base["lumped"][0], "r_ohm": 0.0,
                                 "l_nh": 0.0, "c_pf": 0.0}]},
        ):
            with tempfile.TemporaryDirectory() as tmp:
                with self.assertRaises(JobError):
                    load_job(_write(tmp, bad))
        # A series component on continuous copper cannot have two terminals.
        full = self._series_job(self._series_component("c_pf", 1.0),
                                split=False)
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(JobError):
                build(load_job(_write(tmp, full)))

    def _y_series_job(self, component=None, horizontal="dense", split=True):
        full = {"x0_mm": 1.0, "y0_mm": 0.0, "x1_mm": 1.5, "y1_mm": 6.0}
        lower = {"x0_mm": 1.0, "y0_mm": 0.0, "x1_mm": 1.5, "y1_mm": 2.5}
        upper = {"x0_mm": 1.0, "y0_mm": 3.0, "x1_mm": 1.5, "y1_mm": 6.0}
        job = {
            "version": 1,
            "stackup": {"layers": [{"h_mm": 0.5, "eps_r": 3.66,
                                    "tan_d": 0.0}],
                        "top": "open", "bottom": "pec"},
            "grid": {"cell_mm": 0.25, "margin_mm": 1.0},
            "copper": {"0": [full] if not split else [lower, upper]},
            "vias": [
                {"layer": 0, "x_mm": 1.25, "y_mm": 0.5, "r_mm": 0.1},
                {"layer": 0, "x_mm": 1.25, "y_mm": 5.5, "r_mm": 0.1},
            ],
            "ports": [
                {"name": "P1", "type": "via", "via": 0},
                {"name": "P2", "type": "via", "via": 1},
            ],
            "sweep": {"f_hz": [1e9]},
            "solver": {"z0": 50.0, "horizontal": horizontal, "n_z": 11,
                       "nseg": 2},
        }
        if component is not None:
            job["lumped"] = [component]
        return job

    def test_series_y_oriented_short_matches_no_gap(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = _write(tmp, self._y_series_job(None, "dense", split=False))
            out = pathlib.Path(tmp) / "fully.s2p"
            run_job(p, out=out)
            _, s0, _ = read_touchstone(str(out))
        component = {"type": "series", "name": "Sy", "layer": 0,
                     "x0_mm": 1.25, "y0_mm": 2.5,
                     "x1_mm": 1.25, "y1_mm": 3.0, "r_ohm": 1e-6}
        result = {}
        for horizontal in ("dense", "fft"):
            with tempfile.TemporaryDirectory() as tmp:
                p = _write(tmp, self._y_series_job(component, horizontal))
                out = pathlib.Path(tmp) / f"y_{horizontal}.s2p"
                rep = run_job(p, out=out)
                _, s, _ = read_touchstone(str(out))
            result[horizontal] = (rep, s)
        s = result["dense"][1]
        self.assertLess(abs(s[0, 1, 0] - s0[0, 1, 0]), 0.05)
        self.assertLess(abs(s[0, 1, 0] - result["fft"][1][0, 1, 0]), 1e-7)
        self.assertEqual(result["dense"][0]["series"][0]["axis"], "y")
        self.assertEqual(len(result["dense"][0]["series"][0]["internal"]), 2)
        self.assertLess(abs(s[0, 1, 0] - s[0, 0, 1]), 1e-9)

    @staticmethod
    def _write_sparam(tmp, name, text):
        p = pathlib.Path(tmp) / name
        p.write_text(text, encoding="ascii")
        return p

    def test_sparam_shunt_matches_resistor(self):
        # A 1-port S11 = 0 at 50 ohm is a 50 ohm shunt; the file component
        # must reproduce the existing R/L/C shunt exactly.
        s1p = "# HZ S RI R 50\n1e9 0 0\n"
        sparam = {"type": "sparam", "kind": "shunt", "name": "S1",
                  "layer": 0, "x_mm": 3.0, "y_mm": 1.5,
                  "via_r_mm": 0.1, "file": "shunt.s1p"}
        resistor = {"type": "shunt", "name": "R1", "layer": 0,
                    "x_mm": 3.0, "y_mm": 1.5, "r_ohm": 50.0,
                    "via_r_mm": 0.1}
        out = {}
        for name, component, horizontal in (
                ("sparam", sparam, "dense"),
                ("resistor", resistor, "dense"),
                ("sparam_fft", sparam, "fft")):
            with tempfile.TemporaryDirectory() as tmp:
                self._write_sparam(tmp, "shunt.s1p", s1p)
                p = _write(tmp, self._lumped_job(component, horizontal))
                target = pathlib.Path(tmp) / f"{name}.s2p"
                rep = run_job(p, out=target)
                _, s, _ = read_touchstone(str(target))
            out[name] = (rep, s)
        self.assertLess(abs(out["sparam"][1][0, 0, 0]
                            - out["resistor"][1][0, 0, 0]), 1e-9)
        self.assertLess(abs(out["sparam"][1][0, 1, 0]
                            - out["resistor"][1][0, 1, 0]), 1e-9)
        self.assertLess(abs(out["sparam_fft"][1][0, 1, 0]
                            - out["sparam"][1][0, 1, 0]), 1e-7)
        self.assertEqual(out["sparam"][0]["lumped"][0]["kind"], "shunt")
        self.assertTrue(out["sparam"][0]["lumped"][0]["file"].endswith(
            "shunt.s1p"))

    def test_sparam_series_matches_resistor(self):
        r, z0 = 50.0, 50.0
        s11 = r / (2.0 * z0 + r)
        s21 = 2.0 * z0 / (2.0 * z0 + r)
        # Touchstone v1 default two-port order 21: S11 S21 S12 S22.
        s2p = (f"# HZ S RI R 50\n1e9 {s11:.12e} 0 {s21:.12e} 0 "
               f"{s21:.12e} 0 {s11:.12e} 0\n")
        sparam = {"type": "sparam", "kind": "series", "name": "S1",
                  "layer": 0, "x0_mm": 3.0, "y0_mm": 1.5,
                  "x1_mm": 3.5, "y1_mm": 1.5, "file": "series.s2p"}
        resistor = {"type": "series", "name": "R1", "layer": 0,
                    "x0_mm": 3.0, "y0_mm": 1.5, "x1_mm": 3.5,
                    "y1_mm": 1.5, "r_ohm": 50.0}
        out = {}
        for name, component, horizontal in (
                ("sparam", sparam, "dense"),
                ("resistor", resistor, "dense"),
                ("sparam_fft", sparam, "fft")):
            with tempfile.TemporaryDirectory() as tmp:
                self._write_sparam(tmp, "series.s2p", s2p)
                p = _write(tmp, self._series_job(component, horizontal))
                target = pathlib.Path(tmp) / f"{name}.s2p"
                rep = run_job(p, out=target)
                _, s, _ = read_touchstone(str(target))
            out[name] = (rep, s)
        self.assertLess(abs(out["sparam"][1][0, 1, 0]
                            - out["resistor"][1][0, 1, 0]), 1e-9)
        self.assertLess(abs(out["sparam"][1][0, 0, 0]
                            - out["resistor"][1][0, 0, 0]), 1e-9)
        self.assertLess(abs(out["sparam_fft"][1][0, 1, 0]
                            - out["sparam"][1][0, 1, 0]), 1e-7)
        self.assertEqual(out["sparam"][0]["series"][0]["kind"], "series")
        self.assertTrue(out["sparam"][0]["series"][0]["file"].endswith(
            "series.s2p"))

    def test_sparam_interpolation_and_validation(self):
        s1p = "# HZ S RI R 50\n1e9 0 0\n2e9 0 0\n"
        component = {"type": "sparam", "kind": "shunt", "name": "S1",
                     "layer": 0, "x_mm": 3.0, "y_mm": 1.5,
                     "via_r_mm": 0.1, "file": "shunt.s1p"}
        job = self._lumped_job(component)
        job["sweep"]["f_hz"] = [1.5e9]
        with tempfile.TemporaryDirectory() as tmp:
            self._write_sparam(tmp, "shunt.s1p", s1p)
            p = _write(tmp, job)
            out = pathlib.Path(tmp) / "ok.s2p"
            run_job(p, out=out)
            f, s, _ = read_touchstone(str(out))
        self.assertEqual(f.size, 1)

        # Outside the file range.
        job["sweep"]["f_hz"] = [3e9]
        with tempfile.TemporaryDirectory() as tmp:
            self._write_sparam(tmp, "shunt.s1p", s1p)
            with self.assertRaises(JobError):
                load_job(_write(tmp, job))
        # Wrong port count.
        wrong = {**component, "kind": "series", "x0_mm": 3.0,
                 "y0_mm": 1.5, "x1_mm": 3.5, "y1_mm": 1.5}
        with tempfile.TemporaryDirectory() as tmp:
            self._write_sparam(tmp, "shunt.s1p", s1p)
            with self.assertRaises(JobError):
                load_job(_write(tmp, wrong))
        # Non-passive file.
        with tempfile.TemporaryDirectory() as tmp:
            self._write_sparam(tmp, "shunt.s1p",
                               "# HZ S RI R 50\n1e9 2 0\n")
            with self.assertRaises(JobError):
                load_job(_write(tmp, component))
        # Missing file.
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(JobError):
                load_job(_write(tmp, component))

    def test_signal_via_to_inner_layer(self):
        # A signal via from the top trace (layer 0) to the inner trace
        # (layer 1), with a weld at both ends.  The two-line loop must be
        # reciprocal, passive and carry signal through the via.
        job = {
            "version": 1,
            "stackup": {"layers": [
                {"h_mm": 0.25, "eps_r": 3.66, "tan_d": 0.0},
                {"h_mm": 0.25, "eps_r": 3.66, "tan_d": 0.0}],
                "top": "open", "bottom": "pec"},
            "grid": {"cell_mm": 0.5, "margin_mm": 1.0},
            "copper": {"0": [{"x0_mm": 0.0, "y0_mm": 1.25, "x1_mm": 6.0,
                              "y1_mm": 1.75}],
                       "1": [{"x0_mm": 0.0, "y0_mm": 1.25, "x1_mm": 6.0,
                              "y1_mm": 1.75}]},
            "vias": [{"layer": 0, "to_layer": 1, "x_mm": 4.75, "y_mm": 1.5,
                      "r_mm": 0.1}],
            "ports": [{"name": "P1", "type": "line", "layer": 0,
                       "x_mm": 0.0, "y_mm": 1.5},
                      {"name": "P2", "type": "line", "layer": 1,
                       "x_mm": 0.0, "y_mm": 1.5}],
            "sweep": {"f_hz": [1e9]},
            "solver": {"z0": 50.0, "horizontal": "dense", "n_z": 11,
                       "nseg": 2},
        }
        with tempfile.TemporaryDirectory() as tmp:
            p = pathlib.Path(tmp) / "via.json"
            p.write_text(json.dumps(job), encoding="utf-8")
            out = pathlib.Path(tmp) / "via.s2p"
            rep = run_job(p, out=out)
            _, s, _ = read_touchstone(str(out))
        self.assertEqual(rep["horizontal"], "dense")
        self.assertEqual(rep["vias"], 3)
        s11, s21, s12 = s[0, 0, 0], s[0, 1, 0], s[0, 0, 1]
        self.assertLess(abs(s12 - s21), 1e-9)
        self.assertLess(abs(abs(s11) ** 2 + abs(s21) ** 2 - 1.0), 1e-3)
        # Neutral weld (ADR 0016): the short via transmits, 0.9997 at 1 GHz
        # (legacy weld: 0.19, i.e. 98 % reflected).
        self.assertGreater(abs(s21), 0.99)
        self.assertEqual(rep["weld_charge_max"], 0.0)

    def test_within_grid_rectangle_reports_its_size(self):
        with tempfile.TemporaryDirectory() as tmp:
            m = build(load_job(_write(tmp, BASE)))
            self.assertEqual(m.report["cells"], [12, 10])
            self.assertAlmostEqual(m.report["stack_total_mm"], 0.508)
            self.assertEqual(m.report["eps_r"], 3.66)


if __name__ == "__main__":
    unittest.main()
