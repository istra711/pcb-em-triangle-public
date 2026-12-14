"""Automatic process-pool sizing for independent frequency points."""

from __future__ import annotations

import os
import pathlib
import sys
import unittest
from types import SimpleNamespace
from unittest import mock

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from mom2d.job import _estimate_worker_bytes, resolve_workers  # noqa: E402


def _job():
    return SimpleNamespace(
        cell=0.5e-3,
        margin=0.0,
        extent=(0.0, 0.0, 10e-3, 10e-3),
        copper={0: [{"x0_mm": 0.0, "y0_mm": 0.0,
                     "x1_mm": 10.0, "y1_mm": 10.0}]},
        copper_masks={},
        layers=[{}],
        solver={"horizontal": "fft"},
    )


class WorkerSelection(unittest.TestCase):
    def test_explicit_count_is_capped_by_pending_points(self):
        job = _job()
        self.assertEqual(resolve_workers(job, 8, 3), 3)
        self.assertEqual(resolve_workers(job, 2, 8), 2)
        self.assertEqual(resolve_workers(job, 1, 8), 1)

    def test_triangle_memory_scales_with_unknowns(self):
        small = _job()
        small.solver = {"mesh": "triangle"}
        large = _job()
        large.extent = (0.0, 0.0, 40e-3, 10e-3)
        large.solver = {"mesh": "triangle"}
        small_bytes = _estimate_worker_bytes(small)
        large_bytes = _estimate_worker_bytes(large)
        self.assertLess(small_bytes, 2 * 1024**3)
        self.assertGreater(large_bytes, small_bytes)

    def test_auto_uses_cpu_and_memory_headroom(self):
        job = _job()
        with mock.patch("mom2d.job.os.cpu_count", return_value=8), \
                mock.patch("mom2d.job._available_memory_bytes",
                           return_value=4 * 1024**3), \
                mock.patch("mom2d.job._estimate_worker_bytes",
                           return_value=1 * 1024**3):
            # 75 % of 4 GiB / 1 GiB = 3, below the 7-core CPU cap.
            self.assertEqual(resolve_workers(job, 10, "auto"), 3)

    def test_environment_cap_wins_over_auto(self):
        job = _job()
        with mock.patch("mom2d.job.os.cpu_count", return_value=8), \
                mock.patch("mom2d.job._available_memory_bytes",
                           return_value=None), \
                mock.patch.dict(os.environ, {"MOM2D_MAX_WORKERS": "2"}):
            self.assertEqual(resolve_workers(job, 10, "auto"), 2)

    def test_bad_setting_is_refused(self):
        with self.assertRaises(ValueError):
            resolve_workers(_job(), 4, "many")
        with self.assertRaises(ValueError):
            resolve_workers(_job(), 4, -1)


if __name__ == "__main__":
    unittest.main()
