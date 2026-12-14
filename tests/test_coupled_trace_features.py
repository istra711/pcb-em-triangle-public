"""Two coupled traces: auto patches, subgrid job and local-patch Schur."""

from __future__ import annotations

import pathlib
import sys
import tempfile
import unittest

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from mom2d.job import build, load_job, run_job       # noqa: E402
from mom2d.local_patch import PatchBox, local_patch_s  # noqa: E402
from mom2d.multiport import s_matrix                  # noqa: E402
from mom2d.touchstone import read_touchstone_file    # noqa: E402
from mom2d.gui.state import PortSpec, Project, RectSpec  # noqa: E402


def _coupled(cell: float = 0.5, dense: bool = False) -> Project:
    """Two 1 mm traces, 1 mm gap, 6 mm long, four line ports."""
    p = Project()
    p.cell_mm = cell
    p.margin_mm = 1.0
    p.layers[0].h_mm = 0.508
    p.layers[0].eps_r = 3.66
    p.layers[0].tan_d = 0.0
    p.rects = [
        RectSpec(0, 0.0, 1.0, 6.0, 2.0),
        RectSpec(0, 0.0, 3.0, 6.0, 4.0),
    ]
    p.ports = [
        PortSpec("P1", "line", 0, 0.0, 1.5),
        PortSpec("P2", "line", 0, 6.0, 1.5),
        PortSpec("P3", "line", 0, 0.0, 3.5),
        PortSpec("P4", "line", 0, 6.0, 3.5),
    ]
    p.freqs_hz = [1e9]
    p.solver.update({
        "z0": 50.0, "tol": 1e-9, "maxiter": 2000, "n_z": 11,
        "order": 2, "horizontal": "dense" if dense else "fft",
        "direct_max": 0, "nseg": 2,
    })
    return p


class CoupledTraceFeatures(unittest.TestCase):
    def test_automatic_patches_are_local_and_inside_extent(self):
        p = _coupled()
        patches = p.automatic_patches()
        self.assertTrue(patches)
        x0, y0, x1, y1 = p.target_extent()
        for px0, py0, px1, py1 in patches:
            self.assertGreaterEqual(px0, x0 - 1e-9)
            self.assertGreaterEqual(py0, y0 - 1e-9)
            self.assertLessEqual(px1, x1 + 1e-9)
            self.assertLessEqual(py1, y1 + 1e-9)
        # The patch must not swallow the whole trace: automatic refinement
        # should retain a meaningful uniform interior.
        total = (x1 - x0) * (y1 - y0)
        covered = sum((px1 - px0) * (py1 - py0)
                      for px0, py0, px1, py1 in patches)
        self.assertLess(covered, 0.9 * total)

    def test_coupled_subgrid_job_uses_patches(self):
        p = _coupled()
        patches = p.automatic_patches()
        p.solver["subgrid"] = {"factor": 2, "patches": patches,
                               "auto_patches": True}
        with tempfile.TemporaryDirectory() as tmp:
            tmp = pathlib.Path(tmp)
            path = tmp / "coupled.json"
            p.save_job(path)
            report = run_job(
                path, out=tmp / "out.s2p",
                report_path=tmp / "report.json")
            _, s, _ = read_touchstone_file(tmp / "out.s2p")
            q = load_job(path)
            self.assertTrue(q.solver["subgrid"]["auto_patches"])
        self.assertEqual(report["ports"], ["P1", "P2", "P3", "P4"])
        self.assertLess(report["unknowns"],
                        report["subgrid"]["unknowns_before"])
        self.assertLess(report["residual"][0], 1e-6)
        self.assertEqual(s.shape[-1], 4)
        self.assertLess(abs(s[0, 1, 0]), 1.05)
        self.assertGreater(abs(s[0, 1, 0]), 0.5)

    def test_local_patch_schur_matches_dense_coupled(self):
        p = _coupled(dense=True)
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / "dense.json"
            p.save_job(path)
            model = build(load_job(path), freq_hz=1e9)
        full = s_matrix(model.block, model.ports, z0=50.0, freq_hz=1e9)
        b = model.grid.bbox
        patch = PatchBox(b.x0 + 0.5e-3, b.y0, b.x1 - 0.5e-3, b.y1)
        patched = local_patch_s(model.block, model.space, model.ports,
                                patch, z0=50.0, freq_hz=1e9)
        self.assertEqual(full.s.shape, (4, 4))
        self.assertLess(float(np.abs(patched.s - full.s).max()), 1e-10)


if __name__ == "__main__":
    unittest.main()
