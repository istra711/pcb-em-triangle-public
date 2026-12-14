"""Raster copper masks in the job format, including a small solve."""

from __future__ import annotations

import json
import pathlib
import sys
import tempfile
import unittest

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from mom2d.job import build, load_job, run_job  # noqa: E402
from mom2d.layout import load_mask, save_mask, snap_extent  # noqa: E402
from mom2d.sparams import read_touchstone  # noqa: E402


def _job(path, mask_file, extent=(0.0, 0.0, 3.0, 1.5), cell=0.5):
    return {
        "version": 1,
        "stackup": {
            "layers": [{"h_mm": 0.5, "eps_r": 3.66, "tan_d": 0.0}],
            "top": "open", "bottom": "pec",
        },
        "grid": {"cell_mm": cell, "extent_mm": list(extent)},
        "copper_masks": {
            "0": {"file": mask_file, "cell_mm": cell,
                  "extent_mm": list(extent)},
        },
        "ports": [
            {"name": "P1", "type": "line", "layer": 0,
             "x_mm": extent[0], "y_mm": 0.75},
            {"name": "P2", "type": "line", "layer": 0,
             "x_mm": extent[2], "y_mm": 0.75},
        ],
        "sweep": {"f_hz": [1e9]},
        "solver": {"z0": 50.0, "horizontal": "dense"},
    }


class LayoutMasks(unittest.TestCase):
    def test_mask_roundtrip(self):
        mask = np.zeros((3, 6), dtype=bool)
        mask[1, :] = True
        with tempfile.TemporaryDirectory() as tmp:
            p = pathlib.Path(tmp) / "m.npz"
            save_mask(p, mask, (0.0, 0.0, 3.0, 1.5), 0.5)
            data = load_mask(p)
        self.assertEqual(data.shape, (3, 6))
        self.assertTrue(np.array_equal(data.mask, mask))
        self.assertEqual(data.cell_mm, 0.5)
        self.assertEqual(data.extent_mm, (0.0, 0.0, 3.0, 1.5))

    def test_snap_extent_preserves_lower_left(self):
        ext = snap_extent((-0.25, -0.25, 10.25, 0.25), 0.5, 0.0)
        self.assertEqual(ext, (-0.25, -0.25, 10.25, 0.25))
        # A width that is not a whole number of cells is only expanded at
        # the upper-right corner.
        ext = snap_extent((0.0, 0.0, 10.2, 1.0), 0.5, 0.0)
        self.assertAlmostEqual(ext[0], 0.0)
        self.assertAlmostEqual(ext[2], 10.5)

    def test_mask_job_builds_and_solves(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = pathlib.Path(tmp)
            mask = np.zeros((3, 6), dtype=bool)
            mask[1, :] = True
            save_mask(tmp / "top.npz", mask, (0.0, 0.0, 3.0, 1.5), 0.5)
            job_file = tmp / "job.json"
            job_file.write_text(json.dumps(_job(job_file, "top.npz")),
                                encoding="utf-8")
            job = load_job(job_file)
            self.assertEqual(job.extent, (0.0, 0.0, 0.003, 0.0015))
            model = build(job, freq_hz=1e9)
            self.assertEqual(model.report["cells"], [6, 3])
            self.assertEqual(model.report["ports"], ["P1", "P2"])
            self.assertGreater(model.report["unknowns"], 0)
            out = tmp / "out.s2p"
            rep = run_job(job_file, out=out)
            f, s, _ = read_touchstone(str(out))
            self.assertEqual(s.shape, (1, 2, 2))
            self.assertLess(rep["residual"][0], 1e-6)
            self.assertLess(rep["reciprocity"], 1e-8)

    def test_mask_shape_mismatch_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = pathlib.Path(tmp)
            save_mask(tmp / "top.npz", np.ones((2, 2), dtype=bool),
                      (0.0, 0.0, 3.0, 1.5), 0.5)
            job_file = tmp / "job.json"
            job_file.write_text(json.dumps(_job(job_file, "top.npz")),
                                encoding="utf-8")
            job = load_job(job_file)
            with self.assertRaises(ValueError):
                build(job, freq_hz=1e9)


    def test_mask_plane_takes_part_in_via_weld(self):
        # A copper_masks layer is a copper plane just like a rectangle layer.
        # With copper at the via cell it must weld to the via node; with a
        # clearance there it must be passed through.
        def s11(plane_copper):
            with tempfile.TemporaryDirectory() as tmp:
                tmp = pathlib.Path(tmp)
                extent = (0.0, 0.0, 3.0, 1.5)
                top = np.zeros((3, 6), dtype=bool)
                top[1, :] = True
                plane = np.zeros((3, 6), dtype=bool)
                if plane_copper:
                    plane[0:3, 2:5] = True
                save_mask(tmp / "top.npz", top, extent, 0.5)
                save_mask(tmp / "plane.npz", plane, extent, 0.5)
                spec = {
                    "version": 1,
                    "stackup": {"layers": [{"h_mm": 0.5, "eps_r": 3.66,
                                            "tan_d": 0.0}],
                                "top": "open", "bottom": "pec"},
                    "copper_z_mm": {"1": 0.25},
                    "grid": {"cell_mm": 0.5, "extent_mm": list(extent)},
                    "copper_masks": {
                        "0": {"file": "top.npz", "cell_mm": 0.5,
                              "extent_mm": list(extent)},
                        "1": {"file": "plane.npz", "cell_mm": 0.5,
                              "extent_mm": list(extent)},
                    },
                    "vias": [{"layer": 0, "x_mm": 1.5, "y_mm": 0.75,
                              "r_mm": 0.1}],
                    "ports": [{"name": "P1", "type": "via", "via": 0}],
                    "sweep": {"f_hz": [1e9]},
                    "solver": {"z0": 50.0, "horizontal": "dense",
                               "n_z": 11, "nseg": 2},
                }
                job_file = tmp / "job.json"
                job_file.write_text(json.dumps(spec), encoding="utf-8")
                out = tmp / "out.s1p"
                run_job(job_file, out=out)
                _, s, _ = read_touchstone(str(out))
                return s[0, 0, 0]

        self.assertGreater(abs(s11(False) - s11(True)), 1e-3)


if __name__ == "__main__":
    unittest.main()
